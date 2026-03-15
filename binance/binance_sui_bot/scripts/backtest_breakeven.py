from datetime import datetime, UTC

import httpx

from app.config import settings
from app.market.indicators import ema
from app.risk.stops import compute_stop_price


MAX_BREAKOUT_DISTANCE_PCT = 0.01  # same as live logic

INTERVAL_MS = {
    "15m": 15 * 60 * 1000,
    "1h": 60 * 60 * 1000,
}


def fetch_klines_batch(symbol: str, interval: str, limit: int = 1000, end_time: int | None = None):
    url = f"{settings.BINANCE_REST_BASE_URL}/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit,
    }
    if end_time is not None:
        params["endTime"] = end_time

    response = httpx.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json()


def fetch_klines_lookback_days(symbol: str, interval: str, days: int):
    now_ms = int(datetime.now(UTC).timestamp() * 1000)
    start_cutoff = now_ms - days * 24 * 60 * 60 * 1000

    all_rows = []
    end_time = None

    while True:
        batch = fetch_klines_batch(symbol, interval, limit=1000, end_time=end_time)
        if not batch:
            break

        all_rows = batch + all_rows

        first_open_time = int(batch[0][0])
        if first_open_time <= start_cutoff:
            break

        end_time = first_open_time - 1

        if len(batch) < 1000:
            break

    candles = []
    for k in all_rows:
        open_time = int(k[0])
        if open_time < start_cutoff:
            continue

        candles.append({
            "open_time": open_time,
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "timeframe": interval,
            "is_closed": True,
        })

    deduped = {}
    for c in candles:
        deduped[c["open_time"]] = c

    return [deduped[t] for t in sorted(deduped.keys())]


def evaluate_regime_v2(candles_1h):
    closes = [float(c["close"]) for c in candles_1h]
    ema_fast = ema(closes, settings.EMA_FAST_1H)

    if ema_fast is None:
        return False, ema_fast

    last_close = closes[-1]
    is_bullish = last_close >= ema_fast
    return is_bullish, ema_fast


def find_entry_signal(window_15m):
    if len(window_15m) < settings.BREAKOUT_LOOKBACK_15M + 2:
        return None

    closes = [float(c["close"]) for c in window_15m]
    lows = [float(c["low"]) for c in window_15m]

    breakout_lookback = settings.BREAKOUT_LOOKBACK_15M
    breakout_level = max(closes[-(breakout_lookback + 2):-2])

    prev_close = closes[-2]
    last_close = closes[-1]
    pullback_low = lows[-2]

    if not (prev_close <= breakout_level and last_close >= breakout_level):
        return None

    breakout_distance_pct = (last_close - breakout_level) / breakout_level
    if breakout_distance_pct > MAX_BREAKOUT_DISTANCE_PCT:
        return None

    return {
        "entry_price": last_close,
        "breakout_level": breakout_level,
        "pullback_low": pullback_low,
        "breakout_distance_pct": breakout_distance_pct,
    }


def simulate_trade_with_breakeven(entry_index, candles_15m, entry_price, pullback_low):
    stop_price, stop_type = compute_stop_price(
        entry_price=entry_price,
        pullback_low=pullback_low,
        sl_hard_cap_pct=settings.SL_HARD_CAP_PCT,
        stop_buffer_pct=0.001,
    )

    initial_stop_price = stop_price
    tp_price = entry_price * (1 + settings.TP_PCT)

    initial_risk = entry_price - initial_stop_price
    break_even_armed = False

    for i in range(entry_index + 1, len(candles_15m)):
        c = candles_15m[i]
        high = float(c["high"])
        low = float(c["low"])

        # arm break-even after +1R move
        if not break_even_armed and initial_risk > 0:
            if high >= entry_price + initial_risk:
                break_even_armed = True
                stop_price = entry_price

        # conservative order:
        # 1) stop
        # 2) tp
        if low <= stop_price:
            pnl_pct = ((stop_price - entry_price) / entry_price) * 100

            result = "break_even" if break_even_armed and stop_price == entry_price else "stop_loss"

            return {
                "result": result,
                "entry_price": entry_price,
                "exit_price": stop_price,
                "initial_stop_price": initial_stop_price,
                "final_stop_price": stop_price,
                "tp_price": tp_price,
                "pnl_pct": pnl_pct,
                "bars_held": i - entry_index,
                "stop_type": stop_type,
                "break_even_armed": break_even_armed,
            }

        if high >= tp_price:
            pnl_pct = ((tp_price - entry_price) / entry_price) * 100
            return {
                "result": "take_profit",
                "entry_price": entry_price,
                "exit_price": tp_price,
                "initial_stop_price": initial_stop_price,
                "final_stop_price": stop_price,
                "tp_price": tp_price,
                "pnl_pct": pnl_pct,
                "bars_held": i - entry_index,
                "stop_type": stop_type,
                "break_even_armed": break_even_armed,
            }

    final_close = float(candles_15m[-1]["close"])
    pnl_pct = ((final_close - entry_price) / entry_price) * 100

    return {
        "result": "open_exit_end_of_data",
        "entry_price": entry_price,
        "exit_price": final_close,
        "initial_stop_price": initial_stop_price,
        "final_stop_price": stop_price,
        "tp_price": tp_price,
        "pnl_pct": pnl_pct,
        "bars_held": len(candles_15m) - 1 - entry_index,
        "stop_type": stop_type,
        "break_even_armed": break_even_armed,
    }


def main():
    DAYS = 180

    candles_15m = fetch_klines_lookback_days(settings.SYMBOL, "15m", DAYS)
    candles_1h = fetch_klines_lookback_days(settings.SYMBOL, "1h", DAYS)

    print("===== BREAKEVEN BACKTEST =====")
    print("Symbol:", settings.SYMBOL)
    print("Days:", DAYS)
    print("15m candles:", len(candles_15m))
    print("1h candles:", len(candles_1h))

    trades = []
    bullish_regimes_v2 = 0
    rejected_for_no_reclaim = 0
    rejected_for_distance = 0

    i = settings.BREAKOUT_LOOKBACK_15M + 2

    while i < len(candles_15m) - 1:
        window_15m = candles_15m[: i + 1]

        h_index = min(len(candles_1h), max(settings.EMA_FAST_1H, i // 4 + 1))
        window_1h = candles_1h[:h_index]

        if len(window_1h) < settings.EMA_FAST_1H:
            i += 1
            continue

        regime_v2_bullish, _ = evaluate_regime_v2(window_1h)

        if regime_v2_bullish:
            bullish_regimes_v2 += 1
        else:
            i += 1
            continue

        closes = [float(c["close"]) for c in window_15m]
        if len(closes) >= settings.BREAKOUT_LOOKBACK_15M + 2:
            breakout_level = max(closes[-(settings.BREAKOUT_LOOKBACK_15M + 2):-2])
            prev_close = closes[-2]
            last_close = closes[-1]

            if not (prev_close <= breakout_level and last_close >= breakout_level):
                rejected_for_no_reclaim += 1
            else:
                breakout_distance_pct = (last_close - breakout_level) / breakout_level
                if breakout_distance_pct > MAX_BREAKOUT_DISTANCE_PCT:
                    rejected_for_distance += 1

        signal = find_entry_signal(window_15m)
        if not signal:
            i += 1
            continue

        trade = simulate_trade_with_breakeven(
            entry_index=i,
            candles_15m=candles_15m,
            entry_price=signal["entry_price"],
            pullback_low=signal["pullback_low"],
        )

        trades.append(trade)

        i += max(1, trade["bars_held"])
        i += 1

    wins = [t for t in trades if t["pnl_pct"] > 0]
    losses = [t for t in trades if t["pnl_pct"] < 0]
    breakevens = [t for t in trades if t["result"] == "break_even"]
    flats = [t for t in trades if t["pnl_pct"] == 0 and t["result"] != "break_even"]

    total_pnl_pct = sum(t["pnl_pct"] for t in trades)
    avg_win = sum(t["pnl_pct"] for t in wins) / len(wins) if wins else 0
    avg_loss = sum(t["pnl_pct"] for t in losses) / len(losses) if losses else 0
    win_rate = (len(wins) / len(trades) * 100) if trades else 0
    expectancy = (
        sum(t["pnl_pct"] for t in trades) / len(trades)
        if trades else 0
    )

    print("\n===== SUMMARY =====")
    print("Bullish regime count v2:", bullish_regimes_v2)
    print("Rejected for no reclaim:", rejected_for_no_reclaim)
    print("Rejected for breakout distance:", rejected_for_distance)
    print("Trades taken:", len(trades))
    print("Wins:", len(wins))
    print("Losses:", len(losses))
    print("Break-even exits:", len(breakevens))
    print("Flat exits:", len(flats))
    print(f"Win rate %: {win_rate:.2f}")
    print(f"Total PnL %: {total_pnl_pct:.2f}")
    print(f"Avg win %: {avg_win:.2f}")
    print(f"Avg loss %: {avg_loss:.2f}")
    print(f"Expectancy % / trade: {expectancy:.4f}")

    print("\nLast 10 trades:")
    for t in trades[-10:]:
        print(
            f"{t['result']} | "
            f"entry={t['entry_price']:.4f} | "
            f"exit={t['exit_price']:.4f} | "
            f"pnl={t['pnl_pct']:.2f}% | "
            f"bars={t['bars_held']} | "
            f"be_armed={t['break_even_armed']}"
        )


if __name__ == "__main__":
    main()
