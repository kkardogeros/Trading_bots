import httpx

from app.config import settings


def fetch_exchange_info(symbol: str) -> dict:
    url = f"{settings.BINANCE_REST_BASE_URL}/api/v3/exchangeInfo"

    response = httpx.get(url, timeout=10)
    response.raise_for_status()

    data = response.json()

    for s in data["symbols"]:
        if s["symbol"] == symbol:
            return s

    raise ValueError(f"Symbol {symbol} not found in exchangeInfo")

def fetch_latest_closed_kline(symbol: str, interval: str) -> dict:
    url = f"{settings.BINANCE_REST_BASE_URL}/api/v3/klines"

    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": 2,
    }

    response = httpx.get(url, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()

    if len(data) < 2:
        raise ValueError(f"Not enough klines returned for {symbol} {interval}")

    k = data[-2]

    return {
        "open_time": int(k[0]),
        "open": float(k[1]),
        "high": float(k[2]),
        "low": float(k[3]),
        "close": float(k[4]),
        "timeframe": interval,
        "is_closed": True,
    }

def fetch_historical_klines(symbol: str, interval: str, limit: int = 200) -> list:
    url = f"{settings.BINANCE_REST_BASE_URL}/api/v3/klines"

    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit,
    }

    response = httpx.get(url, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()

    candles = []

    for k in data:
        candles.append({
            "open_time": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "timeframe": interval,
            "is_closed": True,
        })

    return candles
