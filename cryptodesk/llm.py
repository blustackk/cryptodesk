"""A thin, dependency-light LLM client.

Three backends are supported behind one ``complete()`` call:

* ``mock``      — no network, deterministic. Lets the whole desk run in CI / demos
                  without an API key. It reads the indicator block embedded in the
                  prompt and returns a plausible, *self-consistent* JSON opinion.
* ``anthropic`` — Claude models via the official SDK (optional import).
* ``openai``    — any OpenAI-compatible chat endpoint (OpenAI, MiMo, DeepSeek,
                  Together, local vLLM…) over plain HTTP.

Every agent asks the model for JSON; ``complete_json`` centralises the
parse-and-repair so individual agents stay clean.
"""

from __future__ import annotations

import json
import re
import hashlib
from typing import Any

from .config import DeskConfig


class LLM:
    def __init__(self, cfg: DeskConfig):
        self.cfg = cfg
        cfg.require_live_llm()

    # -- public API ---------------------------------------------------------
    def complete(self, system: str, user: str) -> str:
        if self.cfg.provider == "mock":
            return self._mock(system, user)
        if self.cfg.provider == "anthropic":
            return self._anthropic(system, user)
        if self.cfg.provider == "openai":
            return self._openai(system, user)
        raise ValueError(f"unknown provider {self.cfg.provider!r}")

    def complete_json(self, system: str, user: str) -> dict[str, Any]:
        raw = self.complete(system + "\n\nReply with a single JSON object only.", user)
        return _extract_json(raw)

    # -- backends -----------------------------------------------------------
    def _anthropic(self, system: str, user: str) -> str:
        import anthropic  # optional dependency

        client = anthropic.Anthropic(api_key=self.cfg.api_key, base_url=self.cfg.base_url)
        msg = client.messages.create(
            model=self.cfg.model,
            max_tokens=self.cfg.max_tokens,
            temperature=self.cfg.temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(block.text for block in msg.content if block.type == "text")

    def _openai(self, system: str, user: str) -> str:
        import requests  # light dependency

        base = (self.cfg.base_url or "https://api.openai.com/v1").rstrip("/")
        resp = requests.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {self.cfg.api_key}"},
            json={
                "model": self.cfg.model,
                "temperature": self.cfg.temperature,
                "max_tokens": self.cfg.max_tokens,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
            timeout=60,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]

    # -- offline mock -------------------------------------------------------
    def _mock(self, system: str, user: str) -> str:
        """Produce a deterministic opinion derived from the numbers in the prompt.

        This is intentionally simple: it lets ``run_demo.py`` and the test suite
        exercise the full pipeline (analysts → debate → trade → risk) end to end
        without a network call. Replace ``provider`` with a real one for live use.
        """
        nums = [float(x) for x in re.findall(r"-?\d+\.?\d*", user)]
        seed = int(hashlib.sha1(user.encode()).hexdigest(), 16)
        # derive a per-prompt bias so different agents/assets diverge
        bias = (seed % 7) - 3  # pseudo-signal in [-3, 3]
        conviction = round(0.45 + (seed % 50) / 100.0, 2)  # 0.45..0.95

        # Match on the agent's distinctive role intro, not on schema substrings
        # like "bullish|bearish" that appear in every analyst prompt.
        sys_l = system.lower()
        if "head trader" in sys_l:
            action = "long" if bias > 0 else "short" if bias < 0 else "hold"
            return json.dumps({
                "action": action,
                "conviction": conviction,
                "size_pct": round(0.1 + (seed % 15) / 100.0, 2),
                "rationale": "Mock trader: synthesised analyst + debate signal.",
            })
        if "risk manager" in sys_l:
            return json.dumps({
                "approved": conviction >= 0.5,
                "size_pct": round(min(0.2, 0.05 + (seed % 15) / 100.0), 2),
                "risk_notes": "Mock risk check: size clamped, stops applied.",
            })
        if "you are the bull" in sys_l or "you are the bear" in sys_l:
            return json.dumps({"argument": "Mock debate point grounded in the indicator block."})
        if "reviewing your own" in sys_l:
            # reflection is free prose, not JSON
            verdict = "right" if bias >= 0 else "wrong"
            return (f"Mock reflection: the directional call looked {verdict} given the "
                    "outcome. The momentum read carried most weight; sizing was the "
                    "swing factor. Lesson: scale conviction to indicator agreement next time.")

        stance = "bullish" if bias > 0 else "bearish" if bias < 0 else "neutral"
        role = re.search(r"crypto (\w+) (?:analyst|strategist)", system.lower())
        who = role.group(1) if role else "analyst"
        return json.dumps({
            "stance": stance,
            "conviction": conviction,
            "summary": f"Mock {who} read: data leans {stance}.",
            "evidence": [f"mock-derived from {who} indicator block"],
        })


def _extract_json(text: str) -> dict[str, Any]:
    """Best-effort: pull the first balanced JSON object out of a model reply."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    raise ValueError(f"could not parse JSON from model reply: {text[:200]!r}")
