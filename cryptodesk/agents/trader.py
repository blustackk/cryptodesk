"""Trader — turns analysts + debate into a concrete position proposal."""

from __future__ import annotations

import json

from .base import Agent
from ..schema import AnalystView, DebateTurn


class Trader(Agent):
    role = "trader"
    system = (
        "You are the head trader. Weigh the analyst views and the bull/bear debate "
        "into ONE decision for this asset. Prefer HOLD when the case is muddled. "
        'Return JSON: {"action": "long|short|hold", "conviction": 0..1, '
        '"size_pct": 0..1, "rationale": str}. size_pct is the fraction of equity to '
        "risk before risk-manager review."
    )

    def run(
        self,
        symbol: str,
        views: list[AnalystView],
        debate: list[DebateTurn],
        memory_context: str = "",
    ) -> dict:
        view_block = json.dumps([v.to_dict() for v in views], indent=2)
        debate_block = "\n".join(f"[{t.side}] {t.argument}" for t in debate)
        memory_block = (
            f"\nLessons from your own past trades (weigh these, don't ignore them):\n"
            f"{memory_context}\n" if memory_context else ""
        )
        user = (
            f"Asset: {symbol}.\nAnalyst views:\n{view_block}\n\n"
            f"Debate transcript:\n{debate_block}\n"
            f"{memory_block}\n"
            "Decide the position now."
        )
        out = self._ask(user)
        return {
            "action": out.get("action", "hold"),
            "conviction": float(out.get("conviction", 0.5)),
            "size_pct": float(out.get("size_pct", 0.1)),
            "rationale": out.get("rationale", ""),
        }
