"""Typed containers passed between agents.

Keeping these as plain dataclasses (instead of dicts) gives every agent a stable
contract to read from and makes the final decision easy to serialise to JSON.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Literal

Stance = Literal["bullish", "bearish", "neutral"]
Action = Literal["long", "short", "hold"]


@dataclass
class AnalystView:
    """One analyst's read on the asset."""

    analyst: str
    stance: Stance
    conviction: float  # 0..1
    summary: str
    evidence: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class DebateTurn:
    side: Literal["bull", "bear"]
    argument: str


@dataclass
class TradeDecision:
    """Final, risk-checked output of the desk."""

    symbol: str
    action: Action
    conviction: float            # 0..1, post-risk
    size_pct: float              # fraction of equity to deploy, 0..1
    entry: float | None
    stop_loss: float | None
    take_profit: float | None
    rationale: str
    approved: bool
    risk_notes: str = ""
    analyst_views: list[AnalystView] = field(default_factory=list)
    debate: list[DebateTurn] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        return d

    def headline(self) -> str:
        verb = {"long": "LONG", "short": "SHORT", "hold": "HOLD"}[self.action]
        gate = "approved" if self.approved else "REJECTED"
        return f"{verb} {self.symbol} @ size {self.size_pct:.0%} ({gate}, conv {self.conviction:.2f})"
