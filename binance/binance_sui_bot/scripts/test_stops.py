from app.risk.stops import compute_stop_price

entry_price = 1.20
pullback_low = 1.19
sl_hard_cap_pct = 0.012
stop_buffer_pct = 0.001

stop_price, stop_type = compute_stop_price(
    entry_price=entry_price,
    pullback_low=pullback_low,
    sl_hard_cap_pct=sl_hard_cap_pct,
    stop_buffer_pct=stop_buffer_pct,
)

print("stop_price:", stop_price)
print("stop_type:", stop_type)
