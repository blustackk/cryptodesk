"""The desk orchestrator.

Wires the flow:  data → analysts → bull/bear debate → trader → risk manager
into one :class:`TradingDesk` whose :meth:`decide` returns a :class:`TradeDecision`.

Deliberately a plain Python loop (no graph framework): the flow is linear and
small, and keeping it explicit makes it trivial to trace, log, or unit-test.
"""

from __future__ import annotations

from .config import DeskConfig
from .llm import LLM
from .schema import TradeDecision
from .data.market import get_snapshot
from .memory import TradeJournal
from . import agents


class TradingDesk:
    def __init__(self, cfg: DeskConfig | None = None):
        self.cfg = cfg or DeskConfig()
        self.llm = LLM(self.cfg)
        self.analysts = [cls(self.llm) for cls in agents.ANALYSTS]
        self.trader = agents.Trader(self.llm)
        self.risk = agents.RiskManager(self.llm, self.cfg)
        self.journal = TradeJournal(self.llm, self.cfg.journal_path) if self.cfg.use_memory else None

    def decide(
        self,
        symbol: str,
        timeframe: str = "1h",
        exchange: str | None = None,
        verbose: bool = False,
    ) -> TradeDecision:
        log = print if verbose else (lambda *a, **k: None)

        snap = get_snapshot(symbol, timeframe, self.cfg.lookback, exchange)
        log(f"[data] {symbol} price={snap.price:.4f} source={snap.source}")

        # 1) analysts form independent views
        views = []
        for a in self.analysts:
            v = a.run(snap)
            views.append(v)
            log(f"[analyst:{v.analyst}] {v.stance} ({v.conviction:.2f}) — {v.summary}")

        # 2) bull/bear debate
        debate = agents.run_debate(self.llm, symbol, views, self.cfg.debate_rounds)
        for t in debate:
            log(f"[debate:{t.side}] {t.argument[:120]}")

        # 3) recall past lessons, then the trader proposes
        memory_context = ""
        if self.journal:
            memory_context = self.journal.recall(symbol)
            if memory_context:
                log(f"[memory] recalled {memory_context.count('- ')} past lesson(s)")
        proposal = self.trader.run(symbol, views, debate, memory_context)
        log(f"[trader] {proposal['action']} conv={proposal['conviction']:.2f} "
            f"size={proposal['size_pct']:.2f}")

        # 4) risk manager gates + sizes + sets levels
        verdict = self.risk.run(snap, proposal, views)
        action = proposal["action"] if verdict["approved"] else "hold"
        entry, sl, tp = self.risk.levels(snap, action)
        log(f"[risk] approved={verdict['approved']} size={verdict['size_pct']:.2f} "
            f"— {verdict['risk_notes']}")

        return TradeDecision(
            symbol=symbol,
            action=action,
            conviction=round(proposal["conviction"], 3),
            size_pct=verdict["size_pct"],
            entry=entry,
            stop_loss=sl,
            take_profit=tp,
            rationale=proposal["rationale"],
            approved=verdict["approved"],
            risk_notes=verdict["risk_notes"],
            analyst_views=views,
            debate=debate,
        )

    def record_outcome(
        self,
        decision: TradeDecision,
        pnl_pct: float,
        pnl_usd: float = 0.0,
        exit_reason: str = "",
        hold_hours: float | None = None,
    ) -> dict | None:
        """Close the loop: reflect on a finished trade and file the lesson so
        future decisions on this (and related) symbols can learn from it.

        Returns the journal entry (with its ``reflection``), or ``None`` if the
        memory subsystem is disabled.
        """
        if not self.journal:
            return None
        return self.journal.record(decision, pnl_pct, pnl_usd, exit_reason, hold_hours)

    def learning_stats(self) -> dict:
        return self.journal.stats() if self.journal else {"n": 0}
