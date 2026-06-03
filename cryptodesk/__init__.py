"""CryptoDesk — a virtual crypto trading desk powered by collaborating LLM agents.

The package wires a small team of specialised agents (technical, derivatives,
sentiment, macro) that each form an opinion on a single crypto asset, lets a
bull and a bear researcher debate those opinions, and finally has a trader and a
risk manager turn the debate into a concrete, risk-checked trade decision.

Inspired by the multi-agent idea popularised by TauricResearch/TradingAgents
(Apache-2.0), but rewritten from scratch and scoped to single-asset crypto
trading. See NOTICE for attribution.
"""

from .pipeline import TradingDesk
from .config import DeskConfig
from .schema import TradeDecision
from .memory import TradeJournal

__all__ = ["TradingDesk", "DeskConfig", "TradeDecision", "TradeJournal"]
__version__ = "0.1.0"
