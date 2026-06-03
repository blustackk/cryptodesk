"""Self-learning trade journal (reflection + recall).

The desk gets better over time the same way a human trader does: after each
position closes, an LLM writes a short, honest post-mortem ("the call was right
but I trailed the exit too tight…") and files it in a journal. Before the next
decision on a symbol, the relevant past lessons are recalled and injected into
the trader's prompt, so the desk stops repeating its own mistakes.

This is a single-asset reimplementation of the reflection idea from
TradingAgents — the journal schema (one *directional* decision + outcome) and
the recall logic are written for this project; no code is shared with any other.

Usage
-----
    desk = TradingDesk()
    decision = desk.decide("BTC/USDT")
    ...                                   # you execute & manage the trade
    desk.record_outcome(decision, pnl_pct=+4.1, pnl_usd=12.3,
                         exit_reason="take-profit hit", hold_hours=8)
    # next BTC/USDT decision now sees that lesson
"""

from __future__ import annotations

import json
import os

from .llm import LLM
from .schema import TradeDecision

_REVIEWER_SYSTEM = (
    "You are a trading analyst reviewing your OWN past decision now that the "
    "outcome is known. Write EXACTLY 2-4 sentences of prose (no bullets, no "
    "headers). Cover, in order: (1) was the directional call right? cite the PnL; "
    "(2) which part of the thesis held up or failed; (3) ONE concrete, reusable "
    "lesson for similar setups. Be dense and specific — a future analyst will read "
    "this, so every word must earn its place."
)


class TradeJournal:
    """Append-only journal of closed trades, each annotated with an LLM lesson."""

    def __init__(self, llm: LLM, path: str = "cryptodesk_journal.jsonl"):
        self.llm = llm
        self.path = path

    # -- write side ---------------------------------------------------------
    def record(
        self,
        decision: TradeDecision,
        pnl_pct: float,
        pnl_usd: float = 0.0,
        exit_reason: str = "",
        hold_hours: float | None = None,
    ) -> dict:
        """Reflect on a closed trade and append the entry to the journal."""
        entry = {
            "symbol": decision.symbol,
            "action": decision.action,
            "conviction": decision.conviction,
            "size_pct": decision.size_pct,
            "entry": decision.entry,
            "rationale": decision.rationale,
            "pnl_pct": round(pnl_pct, 3),
            "pnl_usd": round(pnl_usd, 2),
            "exit_reason": exit_reason,
            "hold_hours": hold_hours,
        }
        entry["reflection"] = self._reflect(entry)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def _reflect(self, e: dict) -> str:
        user = (
            f"Asset: {e['symbol']} | call: {e['action'].upper()} "
            f"(conviction {e['conviction']}, size {e['size_pct']:.0%})\n"
            f"Entry thesis: {e['rationale']}\n"
            f"Outcome: PnL {e['pnl_pct']:+.2f}% (${e['pnl_usd']:+.2f}) | "
            f"exit: {e['exit_reason']} | held {e['hold_hours']}h"
        )
        try:
            return self.llm.complete(_REVIEWER_SYSTEM, user).strip()
        except Exception as exc:  # never let journaling crash a session
            return f"(reflection failed: {exc})"

    # -- read side ----------------------------------------------------------
    def _load(self) -> list[dict]:
        if not os.path.exists(self.path):
            return []
        out = []
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return out

    @staticmethod
    def _tag(t: dict) -> str:
        pnl = t.get("pnl_pct", 0.0)
        return ("WIN" if pnl > 0 else "LOSS") + f" {pnl:+.1f}%"

    def recall(self, symbol: str, n_same: int = 3, n_cross: int = 3) -> str:
        """Format the most relevant lessons (same symbol first, then cross-symbol)
        for injection into a prompt. Empty string when the journal is empty."""
        trades = self._load()
        if not trades:
            return ""
        same = [t for t in reversed(trades) if t.get("symbol") == symbol][:n_same]
        cross = [t for t in reversed(trades) if t.get("symbol") != symbol][:n_cross]
        parts: list[str] = []
        if same:
            parts.append(f"Past lessons on {symbol}:")
            parts += [f"- [{self._tag(t)}] {t.get('reflection', '')}" for t in same]
        if cross:
            parts.append("Recent lessons on other assets:")
            parts += [f"- [{t.get('symbol')} {self._tag(t)}] {t.get('reflection', '')}" for t in cross]
        return "\n".join(parts)

    def stats(self) -> dict:
        trades = self._load()
        if not trades:
            return {"n": 0, "win_rate": 0.0, "total_pnl_usd": 0.0}
        wins = [t for t in trades if t.get("pnl_pct", 0.0) > 0]
        return {
            "n": len(trades),
            "wins": len(wins),
            "win_rate": round(len(wins) / len(trades) * 100, 1),
            "total_pnl_usd": round(sum(t.get("pnl_usd", 0.0) for t in trades), 2),
        }
