from app.market.candle_store import CandleStore

store = CandleStore(maxlen=3)

store.append("15m", {"close": 1.0})
store.append("15m", {"close": 1.1})
store.append("15m", {"close": 1.2})
store.append("15m", {"close": 1.3})

print(store.get_candles("15m"))
print(store.last_candle("15m"))
