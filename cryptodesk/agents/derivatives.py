"""Derivatives analyst — funding rate and open-interest positioning.

This perspective has no equivalent in equities-focused frameworks: in crypto
perps, funding and OI reveal crowd positioning that often precedes squeezes.
"""

from __future__ import annotations

from .base import Agent
from ..schema import AnalystView
from ..data.market import MarketSnapshot


class DerivativesAnalyst(Agent):
    role = "derivatives"
    system = (
        "You are a crypto derivatives analyst. From perpetual funding rate and "
        "open-interest change, infer crowd positioning and squeeze risk. Persistently "
        "positive funding = crowded longs (downside squeeze risk) and vice versa. "
        'Return JSON: {"stance": "bullish|bearish|neutral", "conviction": 0..1, '
        '"summary": str, "evidence": [str]}.'
    )

    def run(self, snap: MarketSnapshot) -> AnalystView:
        user = (
            f"Asset: {snap.symbol}. Funding rate (per 8h): {snap.funding_rate:.6f}. "
            f"Open-interest change over lookback: {snap.open_interest_change:+.2%}. "
            f"Last price: {snap.price:.4f}.\n\n"
            "Are longs or shorts crowded? Does positioning argue for continuation "
            "or mean-reversion / squeeze?"
        )
        out = self._ask(user)
        return AnalystView(
            analyst=self.role,
            stance=out.get("stance", "neutral"),
            conviction=float(out.get("conviction", 0.5)),
            summary=out.get("summary", ""),
            evidence=out.get("evidence", []),
        )
