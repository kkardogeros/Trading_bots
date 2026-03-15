import os
import time
import json
import math
import logging
import pandas as pd

from config import (
    SYMBOL,
    INTERVAL,
    KLINES_LIMIT,
    TP_PCT,
    SL_BUFFER,
    MAX_HOLD,
    FEE,
    SLIPPAGE,
    PAPER_POSITION_USD,
    POLL_SECONDS,
    COOLDOWN_CANDLES,
)
from app.binance_client import fetch_recent_klines
from app.strategy import generate_signals

from app.telegram_notifier import send_telegram_message

LOG_PATH = "logs/paper_bot.log"
TRADES_PATH = "logs/paper_trades.csv"
STATUS_PATH = "logs/bot_status.json"
POSITION_PATH = "logs/open_position.json"


def setup_logger():
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    if logger.handlers:
        logger.handlers.clear()

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    file_handler = logging.FileHandler(LOG_PATH)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)


def ensure_trade_log():
    if not os.path.exists(TRADES_PATH):
        pd.DataFrame(columns=[
            "entry_time",
            "exit_time",
            "entry_price",
            "exit_price",
            "qty",
            "gross_return",
            "net_return",
            "pnl_usd",
            "reason"
        ]).to_csv(TRADES_PATH, index=False)


def append_trade(trade: dict):
    df = pd.read_csv(TRADES_PATH)
    df = pd.concat([df, pd.DataFrame([trade])], ignore_index=True)
    df.to_csv(TRADES_PATH, index=False)


def to_jsonable(value):
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, (float, int, str, bool)) or value is None:
        if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
            return None
        return value
    return str(value)


def save_status(status: dict):
    serializable = {k: to_jsonable(v) for k, v in status.items()}
    with open(STATUS_PATH, "w") as f:
        json.dump(serializable, f, indent=2)


def save_position(position: dict | None):
    if position is None:
        if os.path.exists(POSITION_PATH):
            os.remove(POSITION_PATH)
        return

    serializable = {k: to_jsonable(v) for k, v in position.items()}
    with open(POSITION_PATH, "w") as f:
        json.dump(serializable, f, indent=2)


def load_position():
    if not os.path.exists(POSITION_PATH):
        return None

    with open(POSITION_PATH, "r") as f:
        position = json.load(f)

    if position.get("entry_time"):
        position["entry_time"] = pd.to_datetime(position["entry_time"])

    return position


def is_new_closed_candle(df: pd.DataFrame, last_seen_open_time):
    latest_closed = df.iloc[-1]
    candle_time = latest_closed["open_time"]

    if last_seen_open_time is None:
        return True, candle_time

    return candle_time > last_seen_open_time, candle_time


def run_paper_bot():
    setup_logger()
    ensure_trade_log()

    logging.info("Paper bot started")

    send_telegram_message("Paper bot started")

    position = load_position()
    hold_count = 0
    cooldown_remaining = 0
    last_seen_open_time = None

    if position is not None:
        logging.info(
            f"Recovered open position | entry_time={position['entry_time']} "
            f"entry={position['entry_price']:.6f} qty={position['qty']:.6f} "
            f"sl={position['sl']:.6f} tp={position['tp']:.6f}"
        )

    while True:
        try:
            df = fetch_recent_klines(SYMBOL, INTERVAL, KLINES_LIMIT)

            # κρατάμε μόνο κλεισμένα candles
            df = df.iloc[:-1].copy()
            df = generate_signals(df)

            is_new, candle_time = is_new_closed_candle(df, last_seen_open_time)

            if not is_new:
                time.sleep(POLL_SECONDS)
                continue

            last_seen_open_time = candle_time

            current_row = df.iloc[-1]
            prev_row = df.iloc[-2]

            logging.info(
                f"New closed candle: {current_row['open_time']} "
                f"close={current_row['close']} signal={current_row['signal']}"
            )

            if cooldown_remaining > 0:
                cooldown_remaining -= 1
                logging.info(f"Cooldown active | remaining_candles={cooldown_remaining}")

            if position is None and cooldown_remaining == 0:
                # signal στο prev_row, confirmation στο current_row
                if prev_row["signal"] == 1 and current_row["close"] > prev_row["close"]:
                    entry_price = current_row["close"] * (1 + SLIPPAGE)
                    qty = PAPER_POSITION_USD / entry_price
                    sl = prev_row["low"] * (1 - SL_BUFFER)
                    tp = entry_price * (1 + TP_PCT)

                    position = {
                        "entry_time": current_row["open_time"],
                        "entry_price": entry_price,
                        "qty": qty,
                        "sl": sl,
                        "tp": tp,
                    }
                    hold_count = 0
                    save_position(position)

                    logging.info(
                        f"ENTRY | time={position['entry_time']} "
                        f"entry={entry_price:.6f} qty={qty:.6f} "
                        f"sl={sl:.6f} tp={tp:.6f}"
                    )
                    send_telegram_message(
                        f"ENTRY\n"
                        f"Symbol: {SYMBOL}\n"
                        f"Entry: {entry_price:.6f}\n"
                        f"SL: {sl:.6f}\n"
                        f"TP: {tp:.6f}\n"
                        f"Size: {qty:.4f}"
                    )

            elif position is not None:
                hold_count += 1

                high = current_row["high"]
                low = current_row["low"]

                exit_price = None
                exit_reason = None

                if low <= position["sl"]:
                    exit_price = position["sl"]
                    exit_reason = "SL"
                elif high >= position["tp"]:
                    exit_price = position["tp"]
                    exit_reason = "TP"
                elif hold_count >= MAX_HOLD:
                    exit_price = current_row["close"]
                    exit_reason = "TIME"

                if exit_price is not None:
                    exit_price = exit_price * (1 - SLIPPAGE)

                    gross_return = (exit_price - position["entry_price"]) / position["entry_price"]
                    net_return = gross_return - (2 * FEE)
                    pnl_usd = (
                        position["qty"] * (exit_price - position["entry_price"])
                        - (position["qty"] * position["entry_price"] * 2 * FEE)
                    )

                    trade = {
                        "entry_time": position["entry_time"],
                        "exit_time": current_row["open_time"],
                        "entry_price": position["entry_price"],
                        "exit_price": exit_price,
                        "qty": position["qty"],
                        "gross_return": gross_return,
                        "net_return": net_return,
                        "pnl_usd": pnl_usd,
                        "reason": exit_reason,
                    }

                    append_trade(trade)

                    logging.info(
                        f"EXIT | reason={exit_reason} exit={exit_price:.6f} "
                        f"net_return={net_return:.6f} pnl_usd={pnl_usd:.4f}"
                    )
                    send_telegram_message(
                        f"EXIT\n"
                        f"Symbol: {SYMBOL}\n"
                        f"Reason: {exit_reason}\n"
                        f"Exit: {exit_price:.6f}\n"
                        f"Net return: {net_return:.4%}\n"
                        f"PnL USD: {pnl_usd:.2f}"
                    )

                    position = None
                    hold_count = 0
                    cooldown_remaining = COOLDOWN_CANDLES
                    save_position(None)

            status = {
                "symbol": SYMBOL,
                "interval": INTERVAL,
                "last_closed_candle_time": current_row["open_time"],
                "last_closed_candle_close": current_row["close"],
                "signal_on_last_closed_candle": int(current_row["signal"]),
                "position_open": position is not None,
                "cooldown_remaining": cooldown_remaining,
                "hold_count": hold_count,
                "poll_seconds": POLL_SECONDS,
            }

            if position is not None:
                status.update({
                    "entry_time": position["entry_time"],
                    "entry_price": position["entry_price"],
                    "qty": position["qty"],
                    "sl": position["sl"],
                    "tp": position["tp"],
                })

            save_status(status)

            time.sleep(POLL_SECONDS)

        except Exception as e:
            logging.exception(f"Runtime error: {e}")
            send_telegram_message(f"BOT ERROR\n{str(e)}")
            time.sleep(POLL_SECONDS)
