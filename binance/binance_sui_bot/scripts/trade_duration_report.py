import json
from pathlib import Path
from datetime import datetime


JOURNAL_FILE = Path("/root/trading_bots/binance/binance_sui_bot/trade_journal.jsonl")


def load_events():
    if not JOURNAL_FILE.exists():
        return []

    events = []
    with JOURNAL_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    return events


def build_completed_trades(events):
    trades = []
    current_open = None

    for event in events:
        if event.get("type") == "open":
            current_open = event

        elif event.get("type") == "close" and current_open:
            open_ts = datetime.fromisoformat(current_open["ts"])
            close_ts = datetime.fromisoformat(event["ts"])

            entry = float(current_open["entry_price"])
            close = float(event["close_price"])
            pnl_pct = ((close - entry) / entry) * 100

            duration_minutes = (close_ts - open_ts).total_seconds() / 60

            trades.append({
                "open_ts": current_open["ts"],
                "close_ts": event["ts"],
                "reason": event.get("reason"),
                "entry_price": entry,
                "close_price": close,
                "pnl_pct": pnl_pct,
                "duration_minutes": duration_minutes,
            })
            current_open = None

    return trades


def avg(values):
    return sum(values) / len(values) if values else 0


def main():
    events = load_events()
    trades = build_completed_trades(events)

    if not trades:
        print("No completed trades yet.")
        return

    wins = [t for t in trades if t["pnl_pct"] > 0]
    losses = [t for t in trades if t["pnl_pct"] <= 0]

    win_durations = [t["duration_minutes"] for t in wins]
    loss_durations = [t["duration_minutes"] for t in losses]
    all_durations = [t["duration_minutes"] for t in trades]

    print("===== TRADE DURATION REPORT =====")
    print("Closed trades:", len(trades))
    print(f"Avg duration all: {avg(all_durations):.2f} min")
    print(f"Avg duration wins: {avg(win_durations):.2f} min")
    print(f"Avg duration losses: {avg(loss_durations):.2f} min")
    print(f"Shortest trade: {min(all_durations):.2f} min")
    print(f"Longest trade: {max(all_durations):.2f} min")

    print("\n===== LAST 10 CLOSED TRADES =====")
    for trade in trades[-10:]:
        print(
            f"{trade['close_ts']} | "
            f"{trade['reason']} | "
            f"pnl={trade['pnl_pct']:.2f}% | "
            f"duration={trade['duration_minutes']:.2f} min"
        )


if __name__ == "__main__":
    main()
