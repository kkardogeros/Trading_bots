from datetime import datetime, UTC
import httpx

from app.config import settings
from app.market.indicators import ema
from app.risk.stops import compute_stop_price


MAX_BREAKOUT_DISTANCE_PCT = 0.01
ENTRY_LOOKBACK_5M = 12  # ~1 hour on 5m candles


def fetch_klines_batch(symbol, interval, limit=1000, end_time=None):
    url = f"{settings.BINANCE_REST_BASE_URL}/api/v3/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit,
    }

    if end_time:
        params["endTime"] = end_time

    r = httpx.get(url, params=params, timeout=20)
    r.raise_for_status()
    return r.json()


def fetch_klines_days(symbol, interval, days):
    now_ms = int(datetime.now(UTC).timestamp() * 1000)
    start_cutoff = now_ms - days * 24 * 60 * 60 * 1000

    all_rows = []
    end_time = None

    while True:
        batch = fetch_klines_batch(symbol, interval, 1000, end_time)

        if not batch:
            break

        all_rows = batch + all_rows
        first_time = int(batch[0][0])

        if first_time <= start_cutoff:
            break

        end_time = first_time - 1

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
        })

    deduped = {}
    for c in candles:
        deduped[c["open_time"]] = c

    return [deduped[t] for t in sorted(deduped.keys())]


def evaluate_regime_1h(candles_1h):
    closes = [c["close"] for c in candles_1h]

    ema_fast = ema(closes, settings.EMA_FAST_1H)

    if ema_fast is None:
        return False

    return closes[-1] >= ema_fast


def find_signal_5m(window_5m):
    if len(window_5m) < ENTRY_LOOKBACK_5M + 2:
        return None

    closes = [c["close"] for c in window_5m]
    lows = [c["low"] for c in window_5m]

    breakout_level = max(closes[-(ENTRY_LOOKBACK_5M + 2):-2])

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
        "pullback_low": pullback_low,
    }


def simulate_trade(entry_index, candles_5m, entry_price, pullback_low):
    stop_price, stop_type = compute_stop_price(
        entry_price=entry_price,
        pullback_low=pullback_low,
        sl_hard_cap_pct=settings.SL_HARD_CAP_PCT,
        stop_buffer_pct=0.001,
    )

    tp_price = entry_price * (1 + settings.TP_PCT)

    for i in range(entry_index + 1, len(candles_5m)):
        c = candles_5m[i]
        high = c["high"]
        low = c["low"]

        if low <= stop_price:
            pnl_pct = ((stop_price - entry_price) / entry_price) * 100
            return {
                "result": "stop_loss",
                "pnl_pct": pnl_pct,
                "bars": i - entry_index,
                "stop_type": stop_type,
            }

        if high >= tp_price:
            pnl_pct = ((tp_price - entry_price) / entry_price) * 100
            return {
                "result": "take_profit",
                "pnl_pct": pnl_pct,
                "bars": i - entry_index,
                "stop_type": stop_type,
            }

    return None


def main():
    DAYS = 180

    candles_5m = fetch_klines_days(settings.SYMBOL, "5m", DAYS)
    candles_1h = fetch_klines_days(settings.SYMBOL, "1h", DAYS)

    trades = []
    regime_passes = 0

    i = ENTRY_LOOKBACK_5M + 2

    while i < len(candles_5m) - 1:
        window_5m = candles_5m[:i + 1]

        # 12 x 5m = 1h
        h_index = i // 12

        if h_index < settings.EMA_FAST_1H:
            i += 1
            continue

        if not evaluate_regime_1h(candles_1h[:h_index]):
            i += 1
            continue

        regime_passes += 1

        signal = find_signal_5m(window_5m)

        if not signal:
            i += 1
            continue

        trade = simulate_trade(
            i,
            candles_5m,
            signal["entry_price"],
            signal["pullback_low"],
        )

        if trade:
            trades.append(trade)
            i += trade["bars"]

        i += 1

    wins = [t for t in trades if t["pnl_pct"] > 0]
    losses = [t for t in trades if t["pnl_pct"] < 0]

    total_pnl = sum(t["pnl_pct"] for t in trades)
    win_rate = len(wins) / len(trades) * 100 if trades else 0
    avg_win = sum(t["pnl_pct"] for t in wins) / len(wins) if wins else 0
    avg_loss = sum(t["pnl_pct"] for t in losses) / len(losses) if losses else 0
    expectancy = total_pnl / len(trades) if trades else 0

    print("\n===== FAST ENTRY BACKTEST (1h regime + 5m entry) =====")
    print(f"ENTRY_LOOKBACK_5M: {ENTRY_LOOKBACK_5M}")
    print("Regime passes:", regime_passes)
    print("Trades:", len(trades))
    print("Wins:", len(wins))
    print("Losses:", len(losses))
    print(f"Win rate: {win_rate:.2f}%")
    print(f"Total PnL: {total_pnl:.2f}%")
    print(f"Avg win: {avg_win:.2f}%")
    print(f"Avg loss: {avg_loss:.2f}%")
    print(f"Expectancy / trade: {expectancy:.4f}%")


if __name__ == "__main__":
    main()
