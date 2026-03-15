import pandas as pd
from datetime import datetime, timedelta
from app.telegram_notifier import send_telegram_message

TRADES_FILE = "logs/paper_trades.csv"


def generate_daily_report():
    try:
        df = pd.read_csv(TRADES_FILE)
    except:
        return

    if df.empty:
        return

    df["exit_time"] = pd.to_datetime(df["exit_time"], errors="coerce")

    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)

    daily = df[df["exit_time"].dt.date == yesterday]

    trades = len(daily)
    wins = (daily["net_return"] > 0).sum() if not daily.empty else 0
    losses = (daily["net_return"] <= 0).sum() if not daily.empty else 0
    pnl = daily["net_return"].sum() * 100 if not daily.empty else 0

    message = (
        f"📊 DAILY REPORT\n"
        f"Symbol: SUIUSDC\n"
        f"Trades: {trades}\n"
        f"Wins: {wins}\n"
        f"Losses: {losses}\n"
        f"PnL: {pnl:.2f}%"
    )

    send_telegram_message(message)
