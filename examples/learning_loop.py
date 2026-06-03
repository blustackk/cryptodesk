"""Demonstrate the self-learning loop end to end (offline, no API key).

The desk makes a call, we feed back a (simulated) outcome, it writes a lesson,
and the *next* call on the same symbol recalls that lesson before deciding.

    python examples/learning_loop.py
"""

import tempfile
import os

from cryptodesk import TradingDesk, DeskConfig


def main() -> None:
    # use a throwaway journal so the demo is reproducible
    tmp = os.path.join(tempfile.gettempdir(), "cryptodesk_demo_journal.jsonl")
    if os.path.exists(tmp):
        os.remove(tmp)

    desk = TradingDesk(DeskConfig(debate_rounds=1, journal_path=tmp))

    print("### 1) First decision — empty journal, nothing to recall")
    d1 = desk.decide("BTC/USDT", verbose=True)
    print("->", d1.headline(), "\n")

    print("### 2) Feed back a (simulated) outcome — desk reflects")
    entry = desk.record_outcome(
        d1, pnl_pct=-3.4, pnl_usd=-8.5,
        exit_reason="stopped out on a fakeout", hold_hours=5,
    )
    print("lesson written:\n  ", entry["reflection"], "\n")

    print("### 3) Next decision — the lesson is recalled into the trader's prompt")
    d2 = desk.decide("BTC/USDT", verbose=True)
    print("->", d2.headline())

    print("\n### learning stats:", desk.learning_stats())


if __name__ == "__main__":
    main()
