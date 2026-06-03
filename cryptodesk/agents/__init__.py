"""The agent roster.

Analysts form independent views; researchers debate them; the trader proposes a
position; the risk manager gates it. Each is a small, single-responsibility class
so they are easy to swap, test, or extend.
"""

from .base import Agent
from .technical import TechnicalAnalyst
from .derivatives import DerivativesAnalyst
from .sentiment import SentimentAnalyst
from .macro import MacroAnalyst
from .researchers import BullResearcher, BearResearcher, run_debate
from .trader import Trader
from .risk import RiskManager

ANALYSTS = [TechnicalAnalyst, DerivativesAnalyst, SentimentAnalyst, MacroAnalyst]

__all__ = [
    "Agent",
    "TechnicalAnalyst",
    "DerivativesAnalyst",
    "SentimentAnalyst",
    "MacroAnalyst",
    "BullResearcher",
    "BearResearcher",
    "run_debate",
    "Trader",
    "RiskManager",
    "ANALYSTS",
]
