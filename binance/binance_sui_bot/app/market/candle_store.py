from collections import deque


class CandleStore:
    def __init__(self, maxlen: int = 300):
        self.maxlen = maxlen
        self.data = {
            "1h": deque(maxlen=maxlen),
            "15m": deque(maxlen=maxlen),
        }

    def append(self, timeframe: str, candle: dict) -> None:
        if timeframe not in self.data:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        if self.data[timeframe]:
            last = self.data[timeframe][-1]
            last_open_time = last.get("open_time")
            new_open_time = candle.get("open_time")

            if last_open_time is not None and new_open_time is not None:
                if last_open_time == new_open_time:
                    return

        self.data[timeframe].append(candle)

    def get_candles(self, timeframe: str) -> list[dict]:
        if timeframe not in self.data:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        return list(self.data[timeframe])

    def last_candle(self, timeframe: str) -> dict | None:
        if timeframe not in self.data:
            raise ValueError(f"Unsupported timeframe: {timeframe}")

        if not self.data[timeframe]:
            return None

        return self.data[timeframe][-1]
