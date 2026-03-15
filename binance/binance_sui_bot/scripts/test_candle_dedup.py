from app.market.candle_store import CandleStore

store = CandleStore()

c1 = {
    "open_time": 1000,
    "open": 1.0,
    "high": 1.1,
    "low": 0.9,
    "close": 1.05,
    "timeframe": "15m",
    "is_closed": True,
}

c2 = {
    "open_time": 1000,
    "open": 1.0,
    "high": 1.1,
    "low": 0.9,
    "close": 1.05,
    "timeframe": "15m",
    "is_closed": True,
}

store.append("15m", c1)
store.append("15m", c2)

candles = store.get_candles("15m")

print("count:", len(candles))
print(candles)
