from app.config import settings
from app.exchange.exchange_info import fetch_historical_klines
from app.market.indicators import ema
from app.risk.stops import compute_stop_price


MAX_BREAKOUT_DISTANCE_PCT = 0.01  # 1% above breakout max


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

    # We now require proper reclaim of breakout level:
    # - previous close at/below breakout
    # - current close back above breakout
    if not (prev_close <= breakout_level and last_close >= breakout_level):
        return None

    breakout_distance_pct = (last_close - breakout_level) / breakout_level

    # reject late chase entries
    if breakout_distance_pct > MAX_BREAKOUT_DISTANCE_PCT:
        return None

    return {
        "entry_price": last_close,
        "breakout_level": breakout_level,
        "pullback_low": pullback_low,
        "breakout_distance_pct": breakout_distance_pct,
    }


def simulate_trade(entry_index, candles_15m, entry_price, pullback_low):
    stop_price, stop_type = compute_stop_price(
        entry_price=entry_price,
        pullback_low=pullback_low,
        sl_hard_cap_pct=settings.SL_HARD_CAP_PCT,
        stop_buffer_pct=0.001,
    )

    tp_price = entry_price * (1 + settings.TP_PCT)

    for i in range(entry_index + 1, len(candles_15m)):
        c = candles_15m[i]
        high = float(c["high"])
        low = float(c["low"])

        # conservative assumption: stop checked first
        if low <= stop_price:
            pnl_pct = (stop_price - entry_price) / entry_price
            return {
                "result": "stop_loss",
                "entry_price": entry_price,
                "exit_price": stop_price,
                "stop_price": stop_price,
                "tp_price": tp_price,
                "pnl_pct": pnl_pct,
                "bars_held": i - entry_index,
                "stop_type": stop_type,
            }

        if high >= tp_price:
            pnl_pct = (tp_price - entry_price) / entry_price
            return {
                "result": "take_profit",
                "entry_price": entry_price,
                "exit_price": tp_price,
                "stop_price": stop_price,
                "tp_price": tp_price,
                "pnl_pct": pnl_pct,
                "bars_held": i - entry_index,
                "stop_type": stop_type,
            }

    final_close = float(candles_15m[-1]["close"])
    pnl_pct = (final_close - entry_price) / entry_price

    return {
        "result": "open_exit_end_of_data",
        "entry_price": entry_price,
        "exit_price": final_close,
        "stop_price": stop_price,
        "tp_price": tp_price,
        "pnl_pct": pnl_pct,
        "bars_held": len(candles_15m) - 1 - entry_index,
        "stop_type": stop_type,
    }


def main():
    candles_15m = fetch_historical_klines(settings.SYMBOL, "15m", 1000)
    candles_1h = fetch_historical_klines(settings.SYMBOL, "1h", 1000)

    print("Loaded 15m candles:", len(candles_15m))
    print("Loaded 1h candles:", len(candles_1h))
    print("Max breakout distance %:", MAX_BREAKOUT_DISTANCE_PCT * 100)

    trades = []
    bullish_regimes_v2 = 0
    rejected_for_distance = 0
    rejected_for_no_reclaim = 0

    i = settings.BREAKOUT_LOOKBACK_15M + 2

    while i < len(candles_15m) - 1:
        window_15m = candles_15m[: i + 1]

        h_index = min(len(candles_1h), max(settings.EMA_FAST_1H, i // 4 + 1))
        window_1h = candles_1h[:h_index]

        if len(window_1h) < settings.EMA_FAST_1H:
            i += 1
            continue

        regime_v2_bullish, ema_fast_v2 = evaluate_regime_v2(window_1h)

        if regime_v2_bullish:
            bullish_regimes_v2 += 1
        else:
            i += 1
            continue

        # diagnostics before signal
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

        trade = simulate_trade(
            entry_index=i,
            candles_15m=candles_15m,
            entry_price=signal["entry_price"],
            pullback_low=signal["pullback_low"],
        )

        trade["entry_index"] = i
        trade["ema_fast_v2"] = ema_fast_v2
        trade["breakout_distance_pct"] = signal["breakout_distance_pct"]
        trades.append(trade)

        print(
            f"TRADE #{len(trades)} | "
            f"result={trade['result']} | "
            f"entry={trade['entry_price']:.4f} | "
            f"exit={trade['exit_price']:.4f} | "
            f"pnl_pct={trade['pnl_pct'] * 100:.2f}% | "
            f"bars={trade['bars_held']} | "
            f"distance={trade['breakout_distance_pct'] * 100:.2f}%"
        )

        # avoid overlapping positions
        i += max(1, trade["bars_held"])
        i += 1

    wins = [t for t in trades if t["pnl_pct"] > 0]
    losses = [t for t in trades if t["pnl_pct"] <= 0]

    total_pnl_pct = sum(t["pnl_pct"] for t in trades)

    print("\n===== BACKTEST SUMMARY =====")
    print("Bullish regime count v2:", bullish_regimes_v2)
    print("Rejected for no reclaim:", rejected_for_no_reclaim)
    print("Rejected for breakout distance:", rejected_for_distance)
    print("Trades taken:", len(trades))
    print("Wins:", len(wins))
    print("Losses:", len(losses))
    print("Win rate %:", round((len(wins) / len(trades) * 100), 2) if trades else 0)
    print("Total PnL %:", round(total_pnl_pct * 100, 2))
    print(
        "Avg win %:",
        round((sum(t["pnl_pct"] for t in wins) / len(wins)) * 100, 2) if wins else 0,
    )
    print(
        "Avg loss %:",
        round((sum(t["pnl_pct"] for t in losses) / len(losses)) * 100, 2) if losses else 0,
    )


if __name__ == "__main__":
    main()