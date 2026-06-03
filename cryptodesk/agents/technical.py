"""Technical analyst — reads price action and momentum indicators."""

from __future__ import annotations

import json

from .base import Agent
from ..schema import AnalystView
from ..data.market import MarketSnapshot


class TechnicalAnalyst(Agent):
    role = "technical"
    system = (
        "You are a crypto technical analyst. Judge short-to-medium term direction "
        "from price action and momentum (RSI, MACD histogram, Bollinger %B, ATR, "
        "recent returns, volume z-score). Be decisive but honest about ambiguity. "
        'Return JSON: {"stance": "bullish|bearish|neutral", "conviction": 0..1, '
        '"summary": str, "evidence": [str]}.'
    )

    def run(self, snap: MarketSnapshot) -> AnalystView:
        tech = snap.technicals()
        user = (
            f"Asset: {snap.symbol} ({snap.timeframe}). Indicator block:\n"
            f"{json.dumps(tech, indent=2)}\n\n"
            "Interpret these: is momentum building, exhausting, or rangebound? "
            "What does %B and RSI say about positioning?"
        )
        out = self._ask(user)
        return AnalystView(
            analyst=self.role,
            stance=out.get("stance", "neutral"),
            conviction=float(out.get("conviction", 0.5)),
            summary=out.get("summary", ""),
            evidence=out.get("evidence", []),
        )
