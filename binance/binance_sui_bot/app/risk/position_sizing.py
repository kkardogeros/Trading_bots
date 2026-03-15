from app.utils.rounding import round_down_to_step


def compute_position_size(
    capital_usdc: float,
    entry_price: float,
    stop_price: float,
    risk_per_trade_pct: float,
    step_size: float,
    min_qty: float,
) -> float:

    risk_amount = capital_usdc * risk_per_trade_pct

    risk_per_unit = entry_price - stop_price

    if risk_per_unit <= 0:
        return 0.0

    raw_qty = risk_amount / risk_per_unit

    qty = round_down_to_step(raw_qty, step_size)

    if qty < min_qty:
        return 0.0

    return qty
