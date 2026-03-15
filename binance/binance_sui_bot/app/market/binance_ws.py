import json
import websockets
import asyncio

from app.config import settings


class BinanceMarketWS:

    def __init__(self, symbol: str, on_candle, on_reconnect=None):
        self.symbol = symbol.lower()
        self.on_candle = on_candle
        self.on_reconnect = on_reconnect
        self.ws_base_url = "wss://stream.binance.com:9443"

    async def connect(self):

        stream = f"{self.symbol}@kline_15m/{self.symbol}@kline_1h"
        url = f"{self.ws_base_url}/stream?streams={stream}"

        while True:

            try:

                async with websockets.connect(
                    url,
                    ping_interval=20,
                    ping_timeout=60,
                ) as ws:

                    async for message in ws:
                        data = json.loads(message)
                        await self.handle_message(data)

            except Exception as e:

                print(f"WebSocket reconnect after error: {e}")

                if self.on_reconnect:
                    try:
                        await self.on_reconnect()
                    except Exception as reconnect_error:
                        print(f"Reconnect handler failed: {reconnect_error}")

                await asyncio.sleep(5)

    async def handle_message(self, data: dict):

        payload = data.get("data", data)

        if "k" not in payload:
            return

        k = payload["k"]

        candle = {
            "timeframe": k["i"],
            "open": float(k["o"]),
            "high": float(k["h"]),
            "low": float(k["l"]),
            "close": float(k["c"]),
            "is_closed": k["x"],
        }

        await self.on_candle(candle)