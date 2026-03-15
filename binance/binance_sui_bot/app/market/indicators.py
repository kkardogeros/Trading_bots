def ema(values: list[float], period: int) -> float | None:
    if len(values) < period:
        return None

    k = 2 / (period + 1)
    ema_value = sum(values[:period]) / period

    for price in values[period:]:
        ema_value = price * k + ema_value * (1 - k)

    return ema_value


def slope(values: list[float]) -> float | None:
    if len(values) < 2:
        return None

    return values[-1] - values[0]


def average_range(candles: list[dict], lookback: int = 10) -> float | None:
    if len(candles) < lookback:
        return None

    recent = candles[-lookback:]

    ranges = [
        float(c["high"]) - float(c["low"])
        for c in recent
    ]

    return sum(ranges) / len(ranges)
