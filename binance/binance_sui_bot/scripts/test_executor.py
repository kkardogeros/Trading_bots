from app.execution.executor import build_trade_plan

plan = build_trade_plan(
    capital_usdc=650,
    entry_price=1.23456,
    pullback_low=1.2200,
    risk_per_trade_pct=0.01,
    sl_hard_cap_pct=0.012,
    stop_buffer_pct=0.001,
    tp_pct=0.035,
    tick_size=0.0001,
    step_size=0.1,
    min_qty=0.1,
)

print(plan)
