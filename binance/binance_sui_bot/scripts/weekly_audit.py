import json
from pathlib import Path
from datetime import datetime, UTC, timedelta

import httpx

from app.config import settings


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


def filter_last_7_days(trades):
    cutoff = datetime.now(UTC) - timedelta(days=7)
    result = []

    for trade in trades:
        close_ts = trade.get("close_ts")
        if not close_ts:
            continue

        close_dt = datetime.fromisoformat(close_ts)
        if close_dt >= cutoff:
            result.append(trade)

    return result


def build_equity_curve(trades):
    equity = 0.0
    curve = []

    for trade in trades:
        equity += trade["pnl_pct"]
        curve.append(equity)

    return curve


def max_drawdown(curve):
    if not curve:
        return 0.0

    peak = curve[0]
    max_dd = 0.0

    for equity in curve:
        if equity > peak:
            peak = equity

        dd = peak - equity
        if dd > max_dd:
            max_dd = dd

    return max_dd


def send_telegram_message(text: str) -> None:
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        return

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": text,
    }

    response = httpx.post(url, json=payload, timeout=10)
    response.raise_for_status()


def main():
    events = load_events()
    trades = build_completed_trades(events)
    weekly_trades = filter_last_7_days(trades)

    if not weekly_trades:
        text = (
            "📆 WEEKLY AUDIT\n"
            f"Symbol: {settings.SYMBOL}\n"
            "Closed trades: 0\n"
            "Wins: 0\n"
            "Losses: 0\n"
            "PnL: 0.00%\n"
            "Expectancy: 0.0000%\n"
            "Max drawdown: 0.00%"
        )
        send_telegram_message(text)
        return

    wins = [t for t in weekly_trades if t["pnl_pct"] > 0]
    losses = [t for t in weekly_trades if t["pnl_pct"] <= 0]

    total_pnl_pct = sum(t["pnl_pct"] for t in weekly_trades)
    win_rate = (len(wins) / len(weekly_trades)) * 100 if weekly_trades else 0
    expectancy = total_pnl_pct / len(weekly_trades) if weekly_trades else 0
    curve = build_equity_curve(weekly_trades)
    mdd = max_drawdown(curve)

    text = (
        "📆 WEEKLY AUDIT\n"
        f"Symbol: {settings.SYMBOL}\n"
        f"Closed trades: {len(weekly_trades)}\n"
        f"Wins: {len(wins)}\n"
        f"Losses: {len(losses)}\n"
        f"Win rate: {win_rate:.2f}%\n"
        f"PnL: {total_pnl_pct:.2f}%\n"
        f"Expectancy: {expectancy:.4f}%\n"
        f"Max drawdown: {mdd:.2f}%"
    )

    send_telegram_message(text)


if __name__ == "__main__":
    main()
