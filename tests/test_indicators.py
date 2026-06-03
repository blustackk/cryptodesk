"""Unit tests for the indicator maths and the offline pipeline."""

import numpy as np

from cryptodesk.data import indicators as ind
from cryptodesk import TradingDesk, DeskConfig
from cryptodesk.schema import TradeDecision


def test_rsi_bounds():
    rising = np.arange(1, 100, dtype=float)
    falling = rising[::-1]
    assert ind.rsi(rising) > 70
    assert ind.rsi(falling) < 30


def test_rsi_flat_is_neutral_ish():
    flat = np.ones(50)
    # no losses -> rsi saturates high; ensure it returns a float in range
    val = ind.rsi(flat)
    assert 0.0 <= val <= 100.0


def test_macd_keys():
    closes = np.cumsum(np.random.default_rng(0).normal(0, 1, 200)) + 100
    m = ind.macd(closes)
    assert set(m) == {"macd", "signal", "hist"}


def test_bollinger_pct_b_within_unit_ish():
    closes = np.cumsum(np.random.default_rng(1).normal(0, 1, 100)) + 100
    b = ind.bollinger(closes)
    assert b["lower"] <= b["mid"] <= b["upper"]


def test_zscore_zero_on_constant():
    assert ind.zscore(np.ones(30)) == 0.0


def test_pipeline_runs_offline():
    desk = TradingDesk(DeskConfig(provider="mock", debate_rounds=1))
    decision = desk.decide("BTC/USDT")
    assert isinstance(decision, TradeDecision)
    assert decision.action in {"long", "short", "hold"}
    assert 0.0 <= decision.size_pct <= 0.25
    assert len(decision.analyst_views) == 4


def test_risk_blocks_low_conviction():
    # min_conviction high -> nothing should be approved
    desk = TradingDesk(DeskConfig(provider="mock", min_conviction=0.99))
    decision = desk.decide("ETH/USDT")
    assert decision.approved is False
    assert decision.size_pct == 0.0
