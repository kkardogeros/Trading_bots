from app.config import settings
from app.market.indicators import ema, slope
from app.strategy.signal_models import RegimeResult


def evaluate_regime(candles: list[dict]) -> RegimeResult:
    closes = [float(c["close"]) for c in candles]

    ema_fast = ema(closes, settings.EMA_FAST_1H)
    ema_slow = ema(closes, settings.EMA_SLOW_1H)

    if ema_fast is None or ema_slow is None:
        return RegimeResult(False, ema_fast, ema_slow, None, None)

    slope_value = slope(closes[-settings.EMA_FAST_1H:])
    last_close = closes[-1]

    # Regime v2: softer long bias
    is_bullish = last_close >= ema_fast

    return RegimeResult(
        is_bullish=is_bullish,
        ema_fast=ema_fast,
        ema_slow=ema_slow,
        slope_value=slope_value,
        last_close=last_close,
    )
