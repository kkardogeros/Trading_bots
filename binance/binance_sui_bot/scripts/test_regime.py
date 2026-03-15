from app.strategy.regime import evaluate_regime

candles = []

price = 1.0

for i in range(120):
    candles.append({"close": price})
    price += 0.01

result = evaluate_regime(candles)

print("is_bullish:", result.is_bullish)
print("ema_fast:", result.ema_fast)
print("ema_slow:", result.ema_slow)
print("slope:", result.slope_value)
print("last_close:", result.last_close)
