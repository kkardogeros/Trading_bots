import json
import time
from pathlib import Path

import httpx

from app.config import settings


STATUS_FILE = Path("/root/trading_bots/binance/binance_sui_bot/bot_status.json")


def load_status_text() -> str:
    if not STATUS_FILE.exists():
        return "Bot status unavailable"

    data = json.loads(STATUS_FILE.read_text(encoding="utf-8"))

    lines = [
        "🤖 BOT STATUS",
        f"Symbol: {data.get('symbol')}",
        f"Open position: {data.get('open_position')}",
        f"Trades today: {data.get('trades_today')}",
        f"Last snapshot: {data.get('ts')}",
    ]

    paper_position = data.get("paper_position")
    if paper_position:
        lines.extend([
            "",
            "📍 OPEN PAPER POSITION",
            f"Entry: {paper_position.get('entry_price')}",
            f"Qty: {paper_position.get('quantity')}",
            f"TP: {paper_position.get('tp_price')}",
            f"SL: {paper_position.get('sl_price')}",
        ])

    return "\n".join(lines)


def send_message(chat_id: int, text: str) -> None:
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
    }
    response = httpx.post(url, json=payload, timeout=10)
    response.raise_for_status()


def main():
    offset = None

    while True:
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/getUpdates"
        params = {"timeout": 30}
        if offset is not None:
            params["offset"] = offset

        response = httpx.get(url, params=params, timeout=35)
        response.raise_for_status()
        data = response.json()

        for update in data.get("result", []):
            offset = update["update_id"] + 1

            message = update.get("message", {})
            text = message.get("text", "")
            chat = message.get("chat", {})
            chat_id = chat.get("id")

            if not chat_id:
                continue

            if text.strip().lower() == "/status":
                send_message(chat_id, load_status_text())

        time.sleep(2)


if __name__ == "__main__":
    main()
