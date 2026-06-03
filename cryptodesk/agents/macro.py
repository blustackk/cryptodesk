"""Macro analyst — the broader regime the asset trades inside.

Without paid macro feeds we derive a light regime proxy from the asset's own
longer-horizon return and volatility, and let the model reason about how a
risk-on / risk-off backdrop should temper a single-name view.
"""

from __future__ import annotations

from .base import Agent
from ..schema import AnalystView
from ..data.market import MarketSnapshot
from ..data import indicators as ind


class MacroAnalyst(Agent):
    role = "macro"
    system = (
        "You are a crypto macro strategist. Given a coin's longer-horizon trend and "
        "realised volatility as a regime proxy, judge whether the broad backdrop is "
        "risk-on or risk-off and how much that should temper a single-name bet. "
        'Return JSON: {"stance": "bullish|bearish|neutral", "conviction": 0..1, '
        '"summary": str, "evidence": [str]}.'
    )

    def run(self, snap: MarketSnapshot) -> AnalystView:
        trend = ind.returns(snap.closes, min(len(snap.closes) - 1, 168))  # ~1 week on 1h
        vol = ind.zscore(snap.closes)
        user = (
            f"Asset: {snap.symbol}. ~1-week trend: {trend:+.2%}. "
            f"Price z-score (regime proxy): {vol:+.2f}.\n\n"
            "Is the backdrop supportive of adding risk here, or does it argue for "
            "caution / smaller size?"
        )
        out = self._ask(user)
        return AnalystView(
            analyst=self.role,
            stance=out.get("stance", "neutral"),
            conviction=float(out.get("conviction", 0.5)),
            summary=out.get("summary", ""),
            evidence=out.get("evidence", []),
        )
