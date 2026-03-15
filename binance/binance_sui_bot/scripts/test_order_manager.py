from app.execution.order_manager import prepare_entry_order, prepare_oco_prices

entry = prepare_entry_order(
    entry_price=1.23456,
    quantity=433.37,
    tick_size=0.0001,
    step_size=0.1,
)

oco = prepare_oco_prices(
    entry_price=1.23456,
    tp_pct=0.035,
    stop_price=1.2187,
    tick_size=0.0001,
)

print("entry:", entry)
print("oco:", oco)
