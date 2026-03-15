from typing import List

from app.config import settings
from app.strategy.signal_models import EntrySignal, RegimeResult


MAX_BREAKOUT_DISTANCE_PCT = 0.01  # 1% above breakout max


def evaluate_entry(candles: List[dict], regime: RegimeResult) -> EntrySignal:
    if not regime.is_bullish:
        return EntrySignal(False, None, None, None, "regime_not_bullish")

    if len(candles) < settings.BREAKOUT_LOOKBACK_15M + 2:
        return EntrySignal(False, None, None, None, "not_enough_candles")

    closes = [float(c["close"]) for c in candles]
    lows = [float(c["low"]) for c in candles]

    breakout_lookback = settings.BREAKOUT_LOOKBACK_15M
    breakout_level = max(closes[-(breakout_lookback + 2):-2])

    prev_close = closes[-2]
    last_close = closes[-1]
    pullback_low = lows[-2]

    # improved reclaim logic:
    # previous close at/below breakout, current close reclaims breakout
    if not (prev_close <= breakout_level and last_close >= breakout_level):
        return EntrySignal(
            False,
            breakout_level,
            last_close,
            pullback_low,
            f"no_reclaim prev_close={prev_close} breakout_level={breakout_level} last_close={last_close}",
        )

    breakout_distance_pct = (last_close - breakout_level) / breakout_level

    if breakout_distance_pct > MAX_BREAKOUT_DISTANCE_PCT:
        return EntrySignal(
            False,
            breakout_level,
            last_close,
            pullback_low,
            f"breakout_too_extended distance_pct={breakout_distance_pct}",
        )

    return EntrySignal(
        is_valid=True,
        breakout_level=breakout_level,
        confirmation_close=last_close,
        pullback_low=pullback_low,
        reason="breakout_reclaim_confirmation",
    )
