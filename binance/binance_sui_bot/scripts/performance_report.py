import json
from pathlib import Path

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
            entry = float(current_open["entry_price"])
            close = float(event["close_price"])
            qty = float(current_open["quantity"])

            pnl_pct = ((close - entry) / entry) * 100
            pnl_abs = (close - entry) * qty

            trades.append({
                "open_ts": current_open.get("ts"),
                "close_ts": event.get("ts"),
                "entry_price": entry,
                "close_price": close,
                "quantity": qty,
                "reason": event.get("reason"),
                "pnl_pct": pnl_pct,
                "pnl_abs": pnl_abs,
            })
            current_open = None

    return trades


def main():
    events = load_events()
    trades = build_completed_trades(events)

    if not trades:
        print("No completed trades yet.")
        return

    wins = [t for t in trades if t["pnl_pct"] > 0]
    losses = [t for t in trades if t["pnl_pct"] <= 0]

    total_pnl_pct = sum(t["pnl_pct"] for t in trades)
    total_pnl_abs = sum(t["pnl_abs"] for t in trades)

    avg_win_pct = sum(t["pnl_pct"] for t in wins) / len(wins) if wins else 0
    avg_loss_pct = sum(t["pnl_pct"] for t in losses) / len(losses) if losses else 0

    win_rate = (len(wins) / len(trades)) * 100 if trades else 0
    expectancy_pct = (win_rate / 100) * avg_win_pct + (1 - win_rate / 100) * avg_loss_pct

    print("===== PERFORMANCE REPORT =====")
    print("Closed trades:", len(trades))
    print("Wins:", len(wins))
    print("Losses:", len(losses))
    print(f"Win rate: {win_rate:.2f}%")
    print(f"Total PnL %: {total_pnl_pct:.2f}%")
    print(f"Total PnL abs: {total_pnl_abs:.4f}")
    print(f"Avg win %: {avg_win_pct:.2f}%")
    print(f"Avg loss %: {avg_loss_pct:.2f}%")
    print(f"Expectancy % per trade: {expectancy_pct:.4f}%")

    print("\nLast 5 closed trades:")
    for trade in trades[-5:]:
        print(
            f"{trade['close_ts']} | "
            f"{trade['reason']} | "
            f"entry={trade['entry_price']:.4f} | "
            f"close={trade['close_price']:.4f} | "
            f"pnl_pct={trade['pnl_pct']:.2f}% | "
            f"pnl_abs={trade['pnl_abs']:.4f}"
        )


if __name__ == "__main__":
    main()
