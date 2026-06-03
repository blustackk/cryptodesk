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
