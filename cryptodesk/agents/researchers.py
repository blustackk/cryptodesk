"""Bull and bear researchers debate the analyst views.

The debate forces the strongest case for each side to surface before the trader
commits, which guards against one loud analyst dominating the decision.
"""

from __future__ import annotations

from .base import Agent
from ..schema import AnalystView, DebateTurn
from ..llm import LLM


def _format_views(views: list[AnalystView]) -> str:
    return "\n".join(
        f"- {v.analyst}: {v.stance} (conv {v.conviction:.2f}) — {v.summary}" for v in views
    )


class BullResearcher(Agent):
    role = "bull"
    system = (
        "You are the BULL researcher. Build the strongest evidence-based case to go "
        "LONG, engaging directly with the bear's last point. No hype, only the "
        'analyst evidence. Return JSON: {"argument": str}.'
    )

    def run(self, symbol: str, views: list[AnalystView], rebut: str) -> str:
        user = (
            f"Asset: {symbol}.\nAnalyst views:\n{_format_views(views)}\n\n"
            f"Bear's last argument: {rebut or '(opening statement)'}\n\n"
            "Make the bull case."
        )
        return self._ask(user).get("argument", "")


class BearResearcher(Agent):
    role = "bear"
    system = (
        "You are the BEAR researcher. Build the strongest evidence-based case to go "
        "SHORT or stay flat, engaging directly with the bull's last point. No fear-"
        'mongering, only the analyst evidence. Return JSON: {"argument": str}.'
    )

    def run(self, symbol: str, views: list[AnalystView], rebut: str) -> str:
        user = (
            f"Asset: {symbol}.\nAnalyst views:\n{_format_views(views)}\n\n"
            f"Bull's last argument: {rebut or '(opening statement)'}\n\n"
            "Make the bear case."
        )
        return self._ask(user).get("argument", "")


def run_debate(llm: LLM, symbol: str, views: list[AnalystView], rounds: int) -> list[DebateTurn]:
    """Alternate bull/bear for ``rounds`` exchanges, each rebutting the last."""
    bull, bear = BullResearcher(llm), BearResearcher(llm)
    turns: list[DebateTurn] = []
    last = ""
    for _ in range(max(1, rounds)):
        b = bull.run(symbol, views, last)
        turns.append(DebateTurn(side="bull", argument=b))
        r = bear.run(symbol, views, b)
        turns.append(DebateTurn(side="bear", argument=r))
        last = r
    return turns
