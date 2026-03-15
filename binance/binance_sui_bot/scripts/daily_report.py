import json
from pathlib import Path
from datetime import datetime, UTC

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
            trade = {
                "open_ts": current_open.get("ts"),
                "close_ts": event.get("ts"),
                "entry_price": current_open.get("entry_price"),
                "close_price": event.get("close_price"),
                "quantity": current_open.get("quantity"),
                "reason": event.get("reason"),
            }
            trades.append(trade)
            current_open = None

    return trades


def filter_today_trades(trades):
    today = datetime.now(UTC).date()
    today_trades = []

    for trade in trades:
        close_ts = trade.get("close_ts")
        if not close_ts:
            continue

        close_dt = datetime.fromisoformat(close_ts)
        if close_dt.date() == today:
            today_trades.append(trade)

    return today_trades


def compute_report(trades):
    if not trades:
        return (
            "📊 DAILY REPORT\n"
            f"Symbol: {settings.SYMBOL}\n"
            "Trades: 0\n"
            "Wins: 0\n"
            "Losses: 0\n"
            "PnL: 0.00%"
        )

    pnl_list = []
    wins = 0
    losses = 0

    for trade in trades:
        entry = float(trade["entry_price"])
        close = float(trade["close_price"])
        pnl_pct = ((close - entry) / entry) * 100
        pnl_list.append(pnl_pct)

        if pnl_pct > 0:
            wins += 1
        else:
            losses += 1

    total_pnl = sum(pnl_list)

    return (
        "📊 DAILY REPORT\n"
        f"Symbol: {settings.SYMBOL}\n"
        f"Trades: {len(trades)}\n"
        f"Wins: {wins}\n"
        f"Losses: {losses}\n"
        f"PnL: {total_pnl:.2f}%"
    )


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
    today_trades = filter_today_trades(trades)
    report = compute_report(today_trades)
    send_telegram_message(report)


if __name__ == "__main__":
    main()
