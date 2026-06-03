"""Risk manager — the final gate.

It both *reasons* (via the LLM) about the trade's risk and *enforces* hard limits
deterministically in code, so a hallucinated oversize is always clamped.
"""

from __future__ import annotations

import json

from .base import Agent
from ..config import DeskConfig
from ..schema import AnalystView
from ..data.market import MarketSnapshot


class RiskManager(Agent):
    role = "risk"
    system = (
        "You are the risk manager. Given the proposed trade and the analyst views, "
        "decide whether to APPROVE and at what size. Reject crowded/low-conviction "
        'setups. Return JSON: {"approved": bool, "size_pct": 0..1, "risk_notes": str}.'
    )

    def __init__(self, llm, cfg: DeskConfig):
        super().__init__(llm)
        self.cfg = cfg

    def run(self, snap: MarketSnapshot, proposal: dict, views: list[AnalystView]) -> dict:
        user = (
            f"Asset: {snap.symbol}. Proposed: {json.dumps(proposal)}\n"
            f"Funding: {snap.funding_rate:.6f}, ATR14: {snap.technicals()['atr14']}.\n"
            f"Analyst stances: {[v.stance for v in views]}.\n\n"
            f"House limits: max size {self.cfg.max_size_pct:.0%}, "
            f"min conviction {self.cfg.min_conviction}. Approve or reject."
        )
        out = self._ask(user)

        # --- deterministic enforcement (never trust the model with hard limits) ---
        approved = bool(out.get("approved", False))
        size = float(out.get("size_pct", proposal.get("size_pct", 0.0)))
        size = max(0.0, min(size, self.cfg.max_size_pct))

        action = proposal.get("action", "hold")
        conviction = float(proposal.get("conviction", 0.0))
        notes = [out.get("risk_notes", "")]

        if action == "hold":
            approved, size = False, 0.0
            notes.append("action=hold → no position")
        if conviction < self.cfg.min_conviction:
            approved, size = False, 0.0
            notes.append(f"conviction {conviction:.2f} < min {self.cfg.min_conviction}")
        if action == "short" and not self.cfg.allow_short:
            approved, size = False, 0.0
            notes.append("shorting disabled by config")
        if approved and size <= 0:
            approved = False
            notes.append("size clamped to 0")
        if not approved:
            size = 0.0  # a rejected trade carries no size

        return {
            "approved": approved,
            "size_pct": round(size, 4),
            "risk_notes": "; ".join(n for n in notes if n),
        }

    def levels(self, snap: MarketSnapshot, action: str) -> tuple[float | None, float | None, float | None]:
        """Compute entry / stop / target from config distances around last price."""
        if action == "hold":
            return None, None, None
        entry = snap.price
        sl, tp = self.cfg.stop_loss_pct, self.cfg.take_profit_pct
        if action == "long":
            return entry, entry * (1 - sl), entry * (1 + tp)
        return entry, entry * (1 + sl), entry * (1 - tp)
