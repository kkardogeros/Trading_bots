from app.config import settings
from app.exchange.exchange_info import fetch_exchange_info

info = fetch_exchange_info(settings.SYMBOL)

print("Symbol:", info["symbol"])
print("Base asset:", info["baseAsset"])
print("Quote asset:", info["quoteAsset"])
print("Status:", info["status"])
