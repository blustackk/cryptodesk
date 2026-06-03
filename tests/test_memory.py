"""Tests for the self-learning journal (runs offline with the mock provider)."""

from cryptodesk import TradingDesk, DeskConfig, TradeJournal
from cryptodesk.llm import LLM
from cryptodesk.schema import TradeDecision


def _fake_decision(symbol="BTC/USDT", action="long"):
    return TradeDecision(
        symbol=symbol, action=action, conviction=0.7, size_pct=0.1,
        entry=100.0, stop_loss=94.0, take_profit=112.0,
        rationale="momentum + supportive funding", approved=True,
    )


def test_record_recall_roundtrip(tmp_path):
    path = tmp_path / "journal.jsonl"
    journal = TradeJournal(LLM(DeskConfig(provider="mock")), str(path))

    entry = journal.record(_fake_decision(), pnl_pct=4.2, pnl_usd=12.6,
                           exit_reason="take-profit", hold_hours=8)
    assert entry["reflection"]                       # a lesson was written
    assert path.exists()

    recalled = journal.recall("BTC/USDT")
    assert "BTC/USDT" in recalled
    assert "WIN" in recalled                         # +4.2% tagged as a win


def test_stats(tmp_path):
    journal = TradeJournal(LLM(DeskConfig(provider="mock")), str(tmp_path / "j.jsonl"))
    journal.record(_fake_decision(), pnl_pct=5.0, pnl_usd=10.0)
    journal.record(_fake_decision("ETH/USDT"), pnl_pct=-3.0, pnl_usd=-6.0)
    s = journal.stats()
    assert s["n"] == 2
    assert s["wins"] == 1
    assert s["win_rate"] == 50.0
    assert s["total_pnl_usd"] == 4.0


def test_recall_empty_when_no_journal(tmp_path):
    journal = TradeJournal(LLM(DeskConfig(provider="mock")), str(tmp_path / "empty.jsonl"))
    assert journal.recall("BTC/USDT") == ""


def test_desk_record_outcome_feeds_back(tmp_path):
    cfg = DeskConfig(provider="mock", debate_rounds=1, journal_path=str(tmp_path / "d.jsonl"))
    desk = TradingDesk(cfg)

    decision = desk.decide("SOL/USDT")
    entry = desk.record_outcome(decision, pnl_pct=2.5, pnl_usd=5.0, exit_reason="manual")
    assert entry is not None and entry["reflection"]

    # the next decision should now be able to recall the lesson
    assert "SOL/USDT" in desk.journal.recall("SOL/USDT")
    assert desk.learning_stats()["n"] == 1


def test_memory_can_be_disabled(tmp_path):
    cfg = DeskConfig(provider="mock", use_memory=False)
    desk = TradingDesk(cfg)
    assert desk.journal is None
    assert desk.record_outcome(_fake_decision(), pnl_pct=1.0) is None
