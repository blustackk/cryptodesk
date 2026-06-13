"""Crypto news / sentiment feed.

Pulls recent headlines from free, **no-key** RSS feeds (CoinTelegraph, Decrypt)
and falls back to a small synthetic headline set when offline or on any error,
so the sentiment analyst always has something to chew on.

RSS gives no sentiment label, so we attach a light keyword-based guess; the
sentiment *agent* still makes the real call from the raw headlines.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from xml.etree import ElementTree as ET

# Free, no-key crypto news RSS feeds.
RSS_FEEDS = [
    ("CoinTelegraph", "https://cointelegraph.com/rss"),
    ("Decrypt", "https://decrypt.co/feed"),
]

# Ticker -> common name, so a feed item about "Bitcoin" matches symbol "BTC".
_COIN_NAMES = {
    "BTC": "bitcoin", "ETH": "ethereum", "SOL": "solana", "XRP": "xrp",
    "BNB": "bnb", "DOGE": "dogecoin", "ADA": "cardano", "AVAX": "avalanche",
    "LINK": "chainlink", "MATIC": "polygon", "DOT": "polkadot",
}

_POS = ("surge", "rally", "soar", "jump", "gain", "bullish", "inflow", "record high",
        "breakout", "adopt", "upgrade", "approval", "partnership", "all-time high")
_NEG = ("crash", "plunge", "drop", "fall", "hack", "exploit", "lawsuit", "ban",
        "bearish", "sell-off", "selloff", "liquidation", "dump", "outflow", "scam", "halt")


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


def _guess_sentiment(text: str) -> str:
    t = text.lower()
    pos = sum(w in t for w in _POS)
    neg = sum(w in t for w in _NEG)
    if pos > neg:
        return "POSITIVE"
    if neg > pos:
        return "NEGATIVE"
    return "NEUTRAL"


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", "", s or "").strip()


def _live_news(base: str, limit: int) -> list[NewsItem]:
    import requests  # light dependency, only needed in live mode

    headers = {"User-Agent": "Mozilla/5.0 (CryptoDesk news fetcher)"}
    collected: list[NewsItem] = []
    for source_name, url in RSS_FEEDS:
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()
            root = ET.fromstring(resp.content)
        except Exception:
            continue  # one feed down shouldn't sink the rest
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            if not title:
                continue
            body = _strip_html(item.findtext("description") or "")[:280]
            collected.append(NewsItem(
                title=title,
                body=body,
                sentiment=_guess_sentiment(f"{title} {body}"),
                source=source_name,
            ))

    if not collected:
        raise ValueError("no RSS items fetched")

    # Prefer headlines that mention the asset; if too few, keep the general feed
    # (broad market narrative still informs single-asset sentiment).
    aliases = {base.lower(), _COIN_NAMES.get(base, base).lower()}
    relevant = [n for n in collected
                if any(a in f"{n.title} {n.body}".lower() for a in aliases)]
    chosen = relevant if len(relevant) >= 2 else collected
    return chosen[:limit]


def _synthetic_news(base: str, limit: int) -> list[NewsItem]:
    seed = int(hashlib.sha1(base.encode()).hexdigest()[:6], 16)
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
