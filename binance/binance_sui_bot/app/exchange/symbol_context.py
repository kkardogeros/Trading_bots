from app.config import settings
from app.exchange.exchange_info import fetch_exchange_info
from app.exchange.filters import extract_symbol_filters


class SymbolContext:

    def __init__(self):
        symbol_info = fetch_exchange_info(settings.SYMBOL)

        self.symbol = symbol_info["symbol"]
        self.base_asset = symbol_info["baseAsset"]
        self.quote_asset = symbol_info["quoteAsset"]

        filters = extract_symbol_filters(symbol_info)

        self.step_size = filters["step_size"]
        self.min_qty = filters["min_qty"]
        self.tick_size = filters["tick_size"]
        self.min_notional = filters["min_notional"]

    def __repr__(self):
        return (
            f"SymbolContext("
            f"symbol={self.symbol}, "
            f"step_size={self.step_size}, "
            f"tick_size={self.tick_size}, "
            f"min_notional={self.min_notional})"
        )
