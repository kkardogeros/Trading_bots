from app.exchange.filters import round_price, round_quantity


def prepare_entry_order(
    entry_price: float,
    quantity: float,
    tick_size: float,
    step_size: float,
) -> dict:
    return {
        "price": round_price(entry_price, tick_size),
        "quantity": round_quantity(quantity, step_size),
    }


def prepare_oco_prices(
    entry_price: float,
    tp_pct: float,
    stop_price: float,
    tick_size: float,
) -> dict:
    tp_price = round_price(entry_price * (1 + tp_pct), tick_size)
    stop_trigger = round_price(stop_price, tick_size)
    stop_limit = round_price(stop_price * 0.999, tick_size)

    return {
        "tp_price": tp_price,
        "stop_trigger": stop_trigger,
        "stop_limit": stop_limit,
    }
