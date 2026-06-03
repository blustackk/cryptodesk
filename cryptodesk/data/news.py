"""Crypto news / sentiment feed.

Uses CryptoCompare's free ``data-api`` news endpoint when reachable (no key
required) and falls back to a small synthetic headline set otherwise, so the
sentiment analyst always has something to chew on.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib

CCDATA_NEWS = "https://data-api.cryptocompare.com/news/v1/article/list"


@dataclass
class NewsItem:
    title: str
    body: str
    sentiment: str  # POSITIVE | NEGATIVE | NEUTRAL
    source: str


def get_news(symbol: str, limit: int = 6) -> list[NewsItem]:
    base = symbol.split("/")[0].split("-")[0].upper()  # BTC/USDT -> BTC
    try:
        return _live_news(base, limit)
    except Exception:
        return _synthetic_news(base, limit)


def _live_news(base: str, limit: int) -> list[NewsItem]:
    import requests

    resp = requests.get(
        CCDATA_NEWS,
        params={"lang": "EN", "categories": base, "limit": limit},
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json().get("Data", [])
    items = []
    for art in data[:limit]:
        items.append(
            NewsItem(
                title=art.get("TITLE", ""),
                body=(art.get("BODY", "") or "")[:280],
                sentiment=(art.get("SENTIMENT", "NEUTRAL") or "NEUTRAL").upper(),
                source=art.get("SOURCE_DATA", {}).get("NAME", "ccdata"),
            )
        )
    if not items:
        raise ValueError("empty news payload")
    return items


def _synthetic_news(base: str, limit: int) -> list[NewsItem]:
    seed = int(hashlib.sha1(base.encode()).hexdigest()[:6], 16)
    moods = ["POSITIVE", "NEUTRAL", "NEGATIVE"]
    templates = [
        ("{b} sees inflows as ETF chatter resumes", "POSITIVE"),
        ("Whales accumulate {b} amid quiet tape", "POSITIVE"),
        ("{b} consolidates below key resistance", "NEUTRAL"),
        ("Funding flips negative for {b} perps", "NEGATIVE"),
        ("Regulatory headlines weigh on {b}", "NEGATIVE"),
        ("Analysts split on {b} short-term direction", "NEUTRAL"),
    ]
    out = []
    for i in range(min(limit, len(templates))):
        title, mood = templates[(seed + i) % len(templates)]
        out.append(NewsItem(title=title.format(b=base), body="(synthetic sample headline)",
                            sentiment=mood, source="synthetic"))
    return out
