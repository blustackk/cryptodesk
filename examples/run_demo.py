"""End-to-end demo — runs offline with the mock provider (no API key needed).

    python examples/run_demo.py

Swap to a live LLM by exporting:
    CRYPTODESK_PROVIDER=anthropic CRYPTODESK_MODEL=claude-sonnet-4-6 CRYPTODESK_API_KEY=...
"""

from cryptodesk import TradingDesk, DeskConfig


def main() -> None:
    cfg = DeskConfig(debate_rounds=2)
    desk = TradingDesk(cfg)

    for symbol in ["BTC/USDT", "ETH/USDT", "SOL/USDT"]:
        print("=" * 64)
        decision = desk.decide(symbol, timeframe="1h", verbose=True)
        print("-" * 64)
        print(decision.headline())
        if decision.entry:
            print(f"entry={decision.entry:.2f}  SL={decision.stop_loss:.2f}  TP={decision.take_profit:.2f}")
        print()


if __name__ == "__main__":
    main()
