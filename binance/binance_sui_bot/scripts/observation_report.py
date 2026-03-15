import json
from pathlib import Path

JOURNAL_FILE = Path("/root/trading_bots/binance/binance_sui_bot/trade_journal.jsonl")
ROLLING_WINDOW = 20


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


def rolling_metrics(trades, window):
    if not trades:
        return None

    subset = trades[-window:] if len(trades) >= window else trades

    wins = [t for t in subset if t["pnl_pct"] > 0]
    losses = [t for t in subset if t["pnl_pct"] <= 0]

    win_rate = (len(wins) / len(subset)) * 100 if subset else 0
    expectancy = sum(t["pnl_pct"] for t in subset) / len(subset) if subset else 0

    return {
        "window_size": len(subset),
        "win_rate": win_rate,
        "expectancy": expectancy,
        "wins": len(wins),
        "losses": len(losses),
    }


def build_equity_curve(trades):
    equity = 0.0
    curve = []

    for i, trade in enumerate(trades, start=1):
        equity += trade["pnl_pct"]
        curve.append({
            "n": i,
            "close_ts": trade["close_ts"],
            "equity_pct": equity,
            "pnl_pct": trade["pnl_pct"],
            "reason": trade["reason"],
        })

    return curve


def max_drawdown(curve):
    if not curve:
        return 0.0

    peak = curve[0]["equity_pct"]
    max_dd = 0.0

    for point in curve:
        equity = point["equity_pct"]
        if equity > peak:
            peak = equity

        dd = peak - equity
        if dd > max_dd:
            max_dd = dd

    return max_dd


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
    expectancy_pct = total_pnl_pct / len(trades) if trades else 0

    curve = build_equity_curve(trades)
    rolling = rolling_metrics(trades, ROLLING_WINDOW)
    mdd = max_drawdown(curve)

    print("===== OBSERVATION REPORT =====")
    print("Closed trades:", len(trades))
    print("Wins:", len(wins))
    print("Losses:", len(losses))
    print(f"Win rate: {win_rate:.2f}%")
    print(f"Total PnL %: {total_pnl_pct:.2f}%")
    print(f"Total PnL abs: {total_pnl_abs:.4f}")
    print(f"Avg win %: {avg_win_pct:.2f}%")
    print(f"Avg loss %: {avg_loss_pct:.2f}%")
    print(f"Expectancy % / trade: {expectancy_pct:.4f}%")
    print(f"Max drawdown %: {mdd:.2f}%")

    if rolling:
        print("\n===== ROLLING METRICS =====")
        print(f"Window size: {rolling['window_size']}")
        print(f"Rolling win rate: {rolling['win_rate']:.2f}%")
        print(f"Rolling expectancy: {rolling['expectancy']:.4f}%")
        print(f"Rolling wins: {rolling['wins']}")
        print(f"Rolling losses: {rolling['losses']}")

    print("\n===== LAST 10 CLOSED TRADES =====")
    for trade in trades[-10:]:
        print(
            f"{trade['close_ts']} | "
            f"{trade['reason']} | "
            f"entry={trade['entry_price']:.4f} | "
            f"close={trade['close_price']:.4f} | "
            f"pnl_pct={trade['pnl_pct']:.2f}% | "
            f"pnl_abs={trade['pnl_abs']:.4f}"
        )

    print("\n===== EQUITY CURVE (LAST 10 POINTS) =====")
    for point in curve[-10:]:
        print(
            f"#{point['n']} | "
            f"{point['close_ts']} | "
            f"trade_pnl={point['pnl_pct']:.2f}% | "
            f"equity={point['equity_pct']:.2f}% | "
            f"{point['reason']}"
        )


if __name__ == "__main__":
    main()
