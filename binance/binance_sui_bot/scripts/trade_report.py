import json
from pathlib import Path

JOURNAL_FILE = Path("trade_journal.jsonl")


def load_events():
    if not JOURNAL_FILE.exists():
        print("No journal file found")
        return []

    events = []
    with JOURNAL_FILE.open() as f:
        for line in f:
            events.append(json.loads(line))

    return events


def build_trades(events):
    trades = []
    current = None

    for e in events:
        if e["type"] == "open":
            current = e

        elif e["type"] == "close" and current:
            trade = {
                "entry": current["entry_price"],
                "exit": e["close_price"],
                "qty": current["quantity"],
                "reason": e["reason"],
            }
            trades.append(trade)
            current = None

    return trades


def compute_stats(trades):
    if not trades:
        print("No completed trades")
        return

    pnl_list = []

    for t in trades:
        pnl = (t["exit"] - t["entry"]) * t["qty"]
        pnl_list.append(pnl)

    wins = [p for p in pnl_list if p > 0]
    losses = [p for p in pnl_list if p <= 0]

    total = sum(pnl_list)

    print("Trades:", len(pnl_list))
    print("Total PnL:", round(total, 2))
    print("Win rate:", round(len(wins) / len(pnl_list) * 100, 2), "%")
    print("Avg win:", round(sum(wins) / len(wins), 2) if wins else 0)
    print("Avg loss:", round(sum(losses) / len(losses), 2) if losses else 0)


def main():
    events = load_events()
    trades = build_trades(events)
    compute_stats(trades)


if __name__ == "__main__":
    main()
