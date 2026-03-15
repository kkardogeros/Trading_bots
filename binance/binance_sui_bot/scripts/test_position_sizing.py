from app.risk.position_sizing import compute_position_size

capital = 650
entry_price = 1.20
stop_price = 1.185   # ~1.25% risk
risk_pct = 0.01

step_size = 0.1
min_qty = 0.1

qty = compute_position_size(
    capital,
    entry_price,
    stop_price,
    risk_pct,
    step_size,
    min_qty,
)

print("position_size:", qty)
print("notional:", qty * entry_price)
