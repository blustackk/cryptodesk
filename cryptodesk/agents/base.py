"""Shared agent plumbing."""

from __future__ import annotations

from ..llm import LLM


class Agent:
    """Base class: holds the LLM handle and a role name.

    Subclasses implement :meth:`run` and supply a ``system`` prompt describing
    their mandate. The shared :meth:`_ask` keeps JSON handling in one place.
    """

    role: str = "agent"
    system: str = "You are a financial analysis agent."

    def __init__(self, llm: LLM):
        self.llm = llm

    def _ask(self, user: str) -> dict:
        return self.llm.complete_json(self.system, user)

    def run(self, *args, **kwargs):  # pragma: no cover - interface
        raise NotImplementedError
