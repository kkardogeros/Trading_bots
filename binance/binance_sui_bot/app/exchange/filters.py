from app.utils.rounding import round_down_to_step


def extract_symbol_filters(symbol_info: dict) -> dict:
    filters = {}

    for f in symbol_info["filters"]:

        if f["filterType"] == "LOT_SIZE":
            filters["step_size"] = float(f["stepSize"])
            filters["min_qty"] = float(f["minQty"])

        elif f["filterType"] == "PRICE_FILTER":
            filters["tick_size"] = float(f["tickSize"])

        elif f["filterType"] == "MIN_NOTIONAL":
            filters["min_notional"] = float(f["minNotional"])

        elif f["filterType"] == "NOTIONAL":
            filters["min_notional"] = float(f["minNotional"])

    return filters


def round_price(price: float, tick_size: float) -> float:
    return round_down_to_step(price, tick_size)


def round_quantity(qty: float, step_size: float) -> float:
    return round_down_to_step(qty, step_size)
