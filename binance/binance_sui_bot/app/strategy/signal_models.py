from dataclasses import dataclass


@dataclass
class RegimeResult:
    is_bullish: bool
    ema_fast: float | None
    ema_slow: float | None
    slope_value: float | None
    last_close: float | None


@dataclass
class EntrySignal:
    is_valid: bool
    breakout_level: float | None
    confirmation_close: float | None
    pullback_low: float | None
    reason: str
