"""Pure-numpy technical indicators.

No TA-Lib / pandas-ta dependency on purpose — every function takes a 1-D array
of closes (or OHLC arrays) and returns the latest value plus, where useful, the
full series. Keeps installs painless and the maths auditable.
"""

from __future__ import annotations

import numpy as np


def ema(values: np.ndarray, period: int) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    alpha = 2.0 / (period + 1.0)
    out = np.empty_like(values)
    out[0] = values[0]
    for i in range(1, len(values)):
        out[i] = alpha * values[i] + (1 - alpha) * out[i - 1]
    return out


def rsi(closes: np.ndarray, period: int = 14) -> float:
    closes = np.asarray(closes, dtype=float)
    if len(closes) <= period:
        return 50.0
    delta = np.diff(closes)
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    avg_gain = gain[-period:].mean()
    avg_loss = loss[-period:].mean()
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return float(100.0 - 100.0 / (1.0 + rs))


def sma(closes: np.ndarray, period: int) -> float:
    """Simple moving average of the last `period` closes (latest value)."""
    closes = np.asarray(closes, dtype=float)
    if len(closes) < period:
        return float(closes.mean()) if len(closes) else 0.0
    return float(closes[-period:].mean())


def ma_trend(closes: np.ndarray, fast: int = 20, slow: int = 50) -> dict:
    """Trend regime from moving averages — the dimension that drives the edge
    (short wins in downtrend, long in uptrend). "up"/"down"/"neutral".

    up   : price > SMA_slow AND SMA_fast > SMA_slow (aligned bullish)
    down : price < SMA_slow AND SMA_fast < SMA_slow (aligned bearish)
    neutral: mixed/ranging (let other signals decide)
    """
    closes = np.asarray(closes, dtype=float)
    if len(closes) < slow + 1:
        return {"trend": "neutral", "sma_fast": 0.0, "sma_slow": 0.0}
    price = float(closes[-1])
    sf, ss = sma(closes, fast), sma(closes, slow)
    if price > ss and sf > ss:
        t = "up"
    elif price < ss and sf < ss:
        t = "down"
    else:
        t = "neutral"
    return {"trend": t, "sma_fast": round(sf, 4), "sma_slow": round(ss, 4)}


def rsi_series(closes: np.ndarray, period: int = 14) -> np.ndarray:
    """Rolling RSI — one value per index (same simple-average method as rsi()).

    Indices before `period` get 50.0 (neutral placeholder). Needed for
    divergence detection (RSI at each price swing), which a single rsi() can't do.
    """
    closes = np.asarray(closes, dtype=float)
    n = len(closes)
    out = np.full(n, 50.0)
    if n <= period:
        return out
    delta = np.diff(closes)
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    for i in range(period, n):
        g = gain[i - period:i].mean()
        l = loss[i - period:i].mean()
        out[i] = 100.0 if l == 0 else 100.0 - 100.0 / (1.0 + g / l)
    return out


def _swings(arr: np.ndarray, swing: int = 3) -> tuple[list[int], list[int]]:
    """Indices of local maxima (swing highs) and minima (swing lows): a point is
    an extremum if it's the max/min within +/- `swing` bars."""
    n = len(arr)
    highs, lows = [], []
    for i in range(swing, n - swing):
        w = arr[i - swing:i + swing + 1]
        if arr[i] == w.max():
            highs.append(i)
        elif arr[i] == w.min():
            lows.append(i)
    return highs, lows


def divergence(closes: np.ndarray, period: int = 14, lookback: int = 80,
               swing: int = 3) -> dict:
    """RSI/price divergence over the recent `lookback` window.

    bearish: price HIGHER high but RSI LOWER high  -> upward momentum fading
    bullish: price LOWER  low  but RSI HIGHER low  -> downward momentum fading
    Returns {"signal": "bearish"|"bullish"|"none", "strength": 0..1}. The most
    RECENT qualifying swing wins. Confirmation tool — prone to false signals if
    used alone (trend can persist), so weigh alongside other factors.
    """
    closes = np.asarray(closes, dtype=float)
    if len(closes) < period + 2 * swing + 5:
        return {"signal": "none", "strength": 0.0}
    rs = rsi_series(closes, period)
    seg_c = closes[-lookback:]
    seg_r = rs[-lookback:]
    highs, lows = _swings(seg_c, swing)
    cand = []  # (recency_idx, signal, strength)
    if len(highs) >= 2:
        a, b = highs[-2], highs[-1]
        if seg_c[b] > seg_c[a] and seg_r[b] < seg_r[a]:
            cand.append((b, "bearish", min(1.0, (seg_r[a] - seg_r[b]) / 20.0)))
    if len(lows) >= 2:
        a, b = lows[-2], lows[-1]
        if seg_c[b] < seg_c[a] and seg_r[b] > seg_r[a]:
            cand.append((b, "bullish", min(1.0, (seg_r[b] - seg_r[a]) / 20.0)))
    if not cand:
        return {"signal": "none", "strength": 0.0}
    cand.sort()
    _, sig, strength = cand[-1]
    return {"signal": sig, "strength": round(float(strength), 2)}


def macd(closes: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9) -> dict[str, float]:
    closes = np.asarray(closes, dtype=float)
    macd_line = ema(closes, fast) - ema(closes, slow)
    signal_line = ema(macd_line, signal)
    hist = macd_line - signal_line
    return {
        "macd": float(macd_line[-1]),
        "signal": float(signal_line[-1]),
        "hist": float(hist[-1]),
    }


def bollinger(closes: np.ndarray, period: int = 20, mult: float = 2.0) -> dict[str, float]:
    closes = np.asarray(closes, dtype=float)
    window = closes[-period:]
    mid = window.mean()
    sd = window.std()
    upper, lower = mid + mult * sd, mid - mult * sd
    last = closes[-1]
    pos = (last - lower) / (upper - lower) if upper != lower else 0.5
    return {"upper": float(upper), "mid": float(mid), "lower": float(lower), "pct_b": float(pos)}


def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> float:
    high, low, close = map(lambda a: np.asarray(a, dtype=float), (high, low, close))
    prev_close = np.roll(close, 1)
    prev_close[0] = close[0]
    tr = np.maximum.reduce([high - low, np.abs(high - prev_close), np.abs(low - prev_close)])
    return float(tr[-period:].mean())


def zscore(values: np.ndarray, period: int = 20) -> float:
    values = np.asarray(values, dtype=float)
    window = values[-period:]
    sd = window.std()
    if sd == 0:
        return 0.0
    return float((values[-1] - window.mean()) / sd)


def returns(closes: np.ndarray, periods: int = 1) -> float:
    closes = np.asarray(closes, dtype=float)
    if len(closes) <= periods:
        return 0.0
    return float(closes[-1] / closes[-1 - periods] - 1.0)
