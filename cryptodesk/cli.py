"""Command-line entry point.

    python -m cryptodesk BTC/USDT --timeframe 1h --verbose
    python -m cryptodesk ETH/USDT --exchange binance --provider anthropic
"""

from __future__ import annotations

import argparse
import json
import sys

from .config import DeskConfig
from .pipeline import TradingDesk


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cryptodesk", description="Multi-agent crypto trade decisions.")
    p.add_argument("symbol", help="e.g. BTC/USDT")
    p.add_argument("--timeframe", default="1h")
    p.add_argument("--exchange", default=None, help="ccxt exchange id for live data (else synthetic)")
    p.add_argument("--provider", default=None, help="mock | anthropic | openai")
    p.add_argument("--model", default=None)
    p.add_argument("--debate-rounds", type=int, default=None)
    p.add_argument("--max-size", type=float, default=None, help="max fraction of equity")
    p.add_argument("--json", action="store_true", help="print full decision as JSON")
    p.add_argument("--verbose", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    cfg = DeskConfig()
    if args.provider:
        cfg.provider = args.provider
    if args.model:
        cfg.model = args.model
    if args.debate_rounds is not None:
        cfg.debate_rounds = args.debate_rounds
    if args.max_size is not None:
        cfg.max_size_pct = args.max_size

    desk = TradingDesk(cfg)
    decision = desk.decide(args.symbol, args.timeframe, args.exchange, verbose=args.verbose)

    print()
    print(decision.headline())
    if decision.entry:
        print(f"  entry={decision.entry:.4f}  SL={decision.stop_loss:.4f}  TP={decision.take_profit:.4f}")
    print(f"  rationale: {decision.rationale}")
    if decision.risk_notes:
        print(f"  risk: {decision.risk_notes}")

    if args.json:
        print(json.dumps(decision.to_dict(), indent=2, default=lambda o: getattr(o, "__dict__", str(o))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
