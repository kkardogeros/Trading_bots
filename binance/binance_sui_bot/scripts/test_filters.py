from app.config import settings
from app.exchange.exchange_info import fetch_exchange_info
from app.exchange.filters import extract_symbol_filters

symbol_info = fetch_exchange_info(settings.SYMBOL)
filters = extract_symbol_filters(symbol_info)

print("Symbol:", settings.SYMBOL)
print("step_size:", filters["step_size"])
print("min_qty:", filters["min_qty"])
print("tick_size:", filters["tick_size"])
print("min_notional:", filters["min_notional"])
