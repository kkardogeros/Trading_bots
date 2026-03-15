from app.execution.order_manager import prepare_entry_order, prepare_oco_prices
from app.risk.position_sizing import compute_position_size
from app.risk.stops import compute_stop_price


def build_trade_plan(
    capital_usdc: float,
    entry_price: float,
    pullback_low: float,
    risk_per_trade_pct: float,
    sl_hard_cap_pct: float,
    stop_buffer_pct: float,
    tp_pct: float,
    tick_size: float,
    step_size: float,
    min_qty: float,
) -> dict:
    stop_price, stop_type = compute_stop_price(
        entry_price=entry_price,
        pullback_low=pullback_low,
        sl_hard_cap_pct=sl_hard_cap_pct,
        stop_buffer_pct=stop_buffer_pct,
    )

    quantity = compute_position_size(
        capital_usdc=capital_usdc,
        entry_price=entry_price,
        stop_price=stop_price,
        risk_per_trade_pct=risk_per_trade_pct,
        step_size=step_size,
        min_qty=min_qty,
    )

    entry_order = prepare_entry_order(
        entry_price=entry_price,
        quantity=quantity,
        tick_size=tick_size,
        step_size=step_size,
    )

    oco_prices = prepare_oco_prices(
        entry_price=entry_order["price"],
        tp_pct=tp_pct,
        stop_price=stop_price,
        tick_size=tick_size,
    )

    return {
        "entry_price_raw": entry_price,
        "pullback_low": pullback_low,
        "stop_price": stop_price,
        "stop_type": stop_type,
        "quantity": quantity,
        "entry_order": entry_order,
        "oco_prices": oco_prices,
    }
