"""Market data access.

A :class:`MarketSnapshot` is the single bundle every analyst reads from. It is
provider-agnostic: by default we synthesise a realistic random-walk series so the
desk runs with zero setup, but if ``ccxt`` is installed and an exchange id is
given, :func:`get_snapshot` pulls real OHLCV + funding instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib

import numpy as np

from . import indicators as ind


@dataclass
class MarketSnapshot:
    symbol: str
    timeframe: str
    closes: np.ndarray
    highs: np.ndarray
    lows: np.ndarray
    volumes: np.ndarray
    funding_rate: float          # current perp funding (fraction per 8h)
    open_interest_change: float  # OI delta over lookback, fraction
    source: str = "synthetic"

    @property
    def price(self) -> float:
        return float(self.closes[-1])

    def technicals(self) -> dict[str, float | str]:
        """Condensed indicator block the agents reason over."""
        div = ind.divergence(self.closes)
        mat = ind.ma_trend(self.closes)
        return {
            "price": round(self.price, 4),
            "rsi14": round(ind.rsi(self.closes), 2),
            "macd_hist": round(ind.macd(self.closes)["hist"], 4),
            "pct_b": round(ind.bollinger(self.closes)["pct_b"], 3),
            "atr14": round(ind.atr(self.highs, self.lows, self.closes), 4),
            "ret_24": round(ind.returns(self.closes, 24), 4),
            "ret_72": round(ind.returns(self.closes, 72), 4),
            "vol_z": round(ind.zscore(self.volumes), 2),
            # Moving-average trend regime (price vs SMA20/SMA50): "up"/"down"/
            # "neutral". The dimension that drives the edge (short in down, long in up).
            "ma_trend": mat["trend"],
            "sma20": mat["sma_fast"],
            "sma50": mat["sma_slow"],
            # RSI/price divergence: "bearish" = fading upward momentum (short bias),
            # "bullish" = fading downward momentum (long bias), "none". Confirmation tool.
            "divergence": div["signal"],
            "div_strength": div["strength"],
        }


def _synthetic_series(symbol: str, n: int) -> tuple[np.ndarray, ...]:
    """Deterministic per-symbol random walk so demos are reproducible."""
    seed = int(hashlib.sha1(symbol.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    drift = (seed % 7 - 3) * 0.0004           # mild per-symbol trend
    shocks = rng.normal(drift, 0.02, size=n)
    closes = 100.0 * np.exp(np.cumsum(shocks))
    highs = closes * (1 + np.abs(rng.normal(0, 0.006, n)))
    lows = closes * (1 - np.abs(rng.normal(0, 0.006, n)))
    volumes = np.abs(rng.normal(1_000, 250, n))
    return closes, highs, lows, volumes


def get_snapshot(
    symbol: str,
    timeframe: str = "1h",
    lookback: int = 200,
    exchange: str | None = None,
) -> MarketSnapshot:
    """Return a snapshot for ``symbol``.

    If ``exchange`` is given and ``ccxt`` is importable, fetch live data;
    otherwise fall back to a reproducible synthetic series.
    """
    if exchange:
        try:
            return _ccxt_snapshot(symbol, timeframe, lookback, exchange)
        except Exception as exc:  # pragma: no cover - network/optional dep
            print(f"[market] live fetch failed ({exc}); using synthetic data")

    closes, highs, lows, volumes = _synthetic_series(symbol, lookback)
    seed = int(hashlib.sha1(symbol.encode()).hexdigest()[8:12], 16)
    return MarketSnapshot(
        symbol=symbol,
        timeframe=timeframe,
        closes=closes,
        highs=highs,
        lows=lows,
        volumes=volumes,
        funding_rate=(seed % 200 - 100) / 1_000_000.0,  # ±0.01%
        open_interest_change=(seed % 40 - 20) / 100.0,   # ±20%
        source="synthetic",
    )


def _ccxt_snapshot(symbol: str, timeframe: str, lookback: int, exchange: str) -> MarketSnapshot:  # pragma: no cover
    import ccxt

    ex = getattr(ccxt, exchange)()
    ohlcv = ex.fetch_ohlcv(symbol, timeframe=timeframe, limit=lookback)
    arr = np.array(ohlcv, dtype=float)  # [ts, o, h, l, c, v]
    funding = 0.0
    try:
        funding = float(ex.fetch_funding_rate(symbol).get("fundingRate") or 0.0)
    except Exception:
        pass
    return MarketSnapshot(
        symbol=symbol,
        timeframe=timeframe,
        closes=arr[:, 4],
        highs=arr[:, 2],
        lows=arr[:, 3],
        volumes=arr[:, 5],
        funding_rate=funding,
        open_interest_change=0.0,
        source=exchange,
    )
