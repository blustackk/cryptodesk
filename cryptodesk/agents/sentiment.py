"""Sentiment analyst — reads the news/social feed."""

from __future__ import annotations

from .base import Agent
from ..schema import AnalystView
from ..data.market import MarketSnapshot
from ..data.news import get_news


class SentimentAnalyst(Agent):
    role = "sentiment"
    system = (
        "You are a crypto sentiment analyst. Weigh recent headlines and their "
        "sentiment labels. Distinguish durable narrative shifts from noise, and "
        "flag when sentiment looks over-extended (a contrarian signal). "
        'Return JSON: {"stance": "bullish|bearish|neutral", "conviction": 0..1, '
        '"summary": str, "evidence": [str]}.'
    )

    def run(self, snap: MarketSnapshot) -> AnalystView:
        news = get_news(snap.symbol)
        feed = "\n".join(f"- [{n.sentiment}] {n.title} ({n.source})" for n in news)
        user = (
            f"Asset: {snap.symbol}. Recent headlines:\n{feed}\n\n"
            "What is the net narrative? Is sentiment confirming price or diverging?"
        )
        out = self._ask(user)
        return AnalystView(
            analyst=self.role,
            stance=out.get("stance", "neutral"),
            conviction=float(out.get("conviction", 0.5)),
            summary=out.get("summary", ""),
            evidence=out.get("evidence", [n.title for n in news[:3]]),
        )
