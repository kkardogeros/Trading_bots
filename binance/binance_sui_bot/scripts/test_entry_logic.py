from app.strategy.entry_logic import evaluate_entry
from app.strategy.signal_models import RegimeResult

candles = [
    {"close": 1.00, "low": 0.99},
    {"close": 1.01, "low": 1.00},
    {"close": 1.02, "low": 1.01},
    {"close": 1.03, "low": 1.02},
    {"close": 1.04, "low": 1.03},
    {"close": 1.05, "low": 1.04},
    {"close": 1.06, "low": 1.05},
    {"close": 1.07, "low": 1.06},
    {"close": 1.08, "low": 1.07},
    {"close": 1.09, "low": 1.08},
    {"close": 1.10, "low": 1.09},
    {"close": 1.11, "low": 1.10},
    {"close": 1.12, "low": 1.11},
    {"close": 1.11, "low": 1.10},
    {"close": 1.13, "low": 1.11},
]

regime = RegimeResult(
    is_bullish=True,
    ema_fast=1.10,
    ema_slow=1.05,
    slope_value=0.05,
    last_close=1.13,
)

signal = evaluate_entry(candles, regime)

print("valid:", signal.is_valid)
print("breakout_level:", signal.breakout_level)
print("confirmation:", signal.confirmation_close)
print("pullback_low:", signal.pullback_low)
print("reason:", signal.reason)
