"""Runtime configuration for a desk session.

All knobs live here so a caller can tune behaviour without touching agent code.
Values can be overridden from the environment (handy for CI / notebooks).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env_float(key: str, default: float) -> float:
    try:
        return float(os.environ[key])
    except (KeyError, ValueError):
        return default


@dataclass
class DeskConfig:
    # --- LLM ---
    provider: str = field(default_factory=lambda: os.environ.get("CRYPTODESK_PROVIDER", "mock"))
    # provider ∈ {"mock", "anthropic", "openai"}  ("openai" = any OpenAI-compatible endpoint)
    model: str = field(default_factory=lambda: os.environ.get("CRYPTODESK_MODEL", "claude-sonnet-4-6"))
    api_key: str | None = field(default_factory=lambda: os.environ.get("CRYPTODESK_API_KEY"))
    base_url: str | None = field(default_factory=lambda: os.environ.get("CRYPTODESK_BASE_URL"))
    temperature: float = 0.4
    max_tokens: int = 1024

    # --- Debate ---
    debate_rounds: int = 2          # how many bull/bear exchanges before the trader decides

    # --- Risk limits (the risk manager enforces these) ---
    max_size_pct: float = field(default_factory=lambda: _env_float("CRYPTODESK_MAX_SIZE", 0.25))
    min_conviction: float = 0.55    # below this the desk refuses to trade
    stop_loss_pct: float = 0.06     # default protective stop distance
    take_profit_pct: float = 0.12   # default target distance
    allow_short: bool = True

    # --- Data ---
    lookback: int = 200             # candles of history to pull for indicators

    # --- Self-learning (reflection journal) ---
    use_memory: bool = True         # recall past lessons + reflect on closed trades
    journal_path: str = field(default_factory=lambda: os.environ.get(
        "CRYPTODESK_JOURNAL", "cryptodesk_journal.jsonl"))

    def require_live_llm(self) -> None:
        if self.provider != "mock" and not self.api_key:
            raise RuntimeError(
                f"provider={self.provider!r} needs an API key. "
                "Set CRYPTODESK_API_KEY or pass api_key=..."
            )
