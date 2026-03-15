from app.market.indicators import ema, slope, average_range

prices = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
candles = [
    {"high": 1.2, "low": 1.0},
    {"high": 1.3, "low": 1.1},
    {"high": 1.4, "low": 1.2},
    {"high": 1.5, "low": 1.3},
    {"high": 1.6, "low": 1.4},
    {"high": 1.7, "low": 1.5},
    {"high": 1.8, "low": 1.6},
    {"high": 1.9, "low": 1.7},
    {"high": 2.0, "low": 1.8},
    {"high": 2.1, "low": 1.9},
]

print("ema(5):", ema(prices, 5))
print("slope:", slope(prices))
print("avg_range:", average_range(candles, 10))
