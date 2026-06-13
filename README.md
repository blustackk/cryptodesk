# CryptoDesk 🪙🧠

A **virtual crypto trading desk** powered by a small team of collaborating LLM
agents. Instead of one model guessing a call, CryptoDesk mirrors how a real desk
works: specialised analysts each form an independent view, a bull and a bear
researcher **debate** those views, a trader proposes a position, and a risk
manager **gates and sizes** it — producing one auditable, risk-checked decision.

> Scope: **single-asset crypto** (e.g. `BTC/USDT`). Spot or perps.
> Runs fully **offline** out of the box (mock LLM + synthetic data) so you can
> try the whole pipeline with zero setup, then swap in a real model + live data.

---

## How it works

```
            ┌──────────────────────────── data ────────────────────────────┐
            │  OHLCV · funding rate · open interest · crypto news/sentiment  │
            └───────────────────────────────┬───────────────────────────────┘
                                             │
        ┌───────────────┬───────────────┬────┴───────────┬───────────────┐
        ▼               ▼               ▼                ▼               ▼
   Technical       Derivatives      Sentiment          Macro        (independent
   analyst          analyst          analyst          analyst         views)
        └───────────────┴───────┬───────┴────────────────┘
                                ▼
                     🐂 Bull  ⇄  Bear 🐻   debate (N rounds)
                                ▼
                          🎯 Trader  → proposes action / size / conviction
                                ▼
                     🛡️ Risk manager → approve? clamp size? set SL/TP
                                ▼
                         ✅ TradeDecision
```

Each agent is a small, single-responsibility class in `cryptodesk/agents/`, easy
to swap, test, or extend.

| Agent | Reads | Job |
|-------|-------|-----|
| **Technical** | RSI, MACD, Bollinger %B, ATR, returns, volume z, **MA-trend regime**, **RSI/price divergence** | momentum / price-action read |
| **Derivatives** | funding rate, OI change | crowd positioning & squeeze risk *(crypto-specific)* |
| **Sentiment** | crypto news feed (free RSS — CoinTelegraph, Decrypt; no key) | narrative vs price |
| **Macro** | longer-horizon trend & vol regime | risk-on/off backdrop |
| **Bull / Bear** | all analyst views | adversarial debate |
| **Trader** | views + debate + **past lessons** | one position proposal |
| **Risk** | proposal + house limits | approve/reject, size clamp, SL/TP |

The trader also reads **lessons recalled from its own past trades** — see
*Self-learning* below.

---

## Install

```bash
git clone https://github.com/<you>/cryptodesk.git
cd cryptodesk
pip install -e .          # or: pip install -r requirements.txt
```

Python 3.10+. Core install needs only `numpy` (+`requests` for live mode).

## Quick start (offline, no API key)

```bash
python examples/run_demo.py
# or
python -m cryptodesk BTC/USDT --verbose
```

```python
from cryptodesk import TradingDesk, DeskConfig

desk = TradingDesk(DeskConfig(debate_rounds=2))
decision = desk.decide("BTC/USDT", verbose=True)
print(decision.headline())     # e.g. "LONG BTC/USDT @ size 18% (approved, conv 0.71)"
print(decision.to_dict())      # full views + debate + levels as JSON
```

## Going live

Point it at a real LLM and (optionally) a real exchange:

```bash
export CRYPTODESK_PROVIDER=anthropic         # or: openai  (any OpenAI-compatible endpoint)
export CRYPTODESK_MODEL=claude-sonnet-4-6
export CRYPTODESK_API_KEY=sk-...
# OpenAI-compatible custom endpoint (MiMo, DeepSeek, vLLM, …):
# export CRYPTODESK_BASE_URL=https://api.your-provider.com/v1

python -m cryptodesk ETH/USDT --exchange binance --verbose --json
```

`--exchange <ccxt-id>` pulls real OHLCV + funding via [`ccxt`](https://github.com/ccxt/ccxt)
(`pip install ccxt`); omit it to use the built-in synthetic series.

## Self-learning 🧠

The desk improves the way a human trader does — by reviewing its own trades.
After a position closes you feed back the outcome; an LLM writes a short, honest
post-mortem and files it in a journal (`*.jsonl`, git-ignored). Before the next
decision on a symbol, the relevant past lessons are recalled and injected into
the trader's prompt, so the desk stops repeating its own mistakes.

```python
from cryptodesk import TradingDesk

desk = TradingDesk()                       # memory on by default
d = desk.decide("BTC/USDT")
# ... you execute & manage the trade, then on close:
desk.record_outcome(d, pnl_pct=-3.4, pnl_usd=-8.5,
                    exit_reason="stopped out on a fakeout", hold_hours=5)

# the NEXT BTC/USDT call now recalls that lesson before deciding
desk.decide("BTC/USDT", verbose=True)      # logs: "[memory] recalled 1 past lesson(s)"
print(desk.learning_stats())               # {'n': 1, 'wins': 0, 'win_rate': 0.0, ...}
```

Try it offline: `python examples/learning_loop.py`. Disable with
`DeskConfig(use_memory=False)`; relocate the journal with `CRYPTODESK_JOURNAL=...`.

## Configuration

All knobs live in `DeskConfig` (env-overridable):

| Field | Default | Meaning |
|-------|---------|---------|
| `provider` / `model` | `mock` | LLM backend |
| `debate_rounds` | `2` | bull/bear exchanges before the trader decides |
| `max_size_pct` | `0.25` | hard cap on equity fraction per trade |
| `min_conviction` | `0.55` | refuse to trade below this |
| `stop_loss_pct` / `take_profit_pct` | `0.06` / `0.12` | protective levels |
| `allow_short` | `True` | permit short proposals |
| `use_memory` | `True` | self-learning: recall + reflect on closed trades |
| `journal_path` | `cryptodesk_journal.jsonl` | where lessons are stored (git-ignored) |

> ⚠️ The risk manager enforces `max_size_pct`, `min_conviction`, and `allow_short`
> **deterministically in code** — a hallucinated oversize is always clamped.

## Tests

```bash
pip install pytest
pytest -q
```

## Disclaimer

CryptoDesk is a **research and educational** framework. It is **not financial
advice** and ships with no profitability guarantee. Crypto trading carries
substantial risk. Use the offline/paper path to evaluate behaviour before risking
capital, and never commit API keys (`.env` is git-ignored).

## License & attribution

Licensed under **Apache-2.0** (see [`LICENSE`](LICENSE)).

The multi-agent pattern (analysts → debate → trader → risk) was **inspired by**
[TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents)
(Apache-2.0). CryptoDesk is an independent, from-scratch reimplementation scoped
to crypto and shares no source code with it — see [`NOTICE`](NOTICE).
