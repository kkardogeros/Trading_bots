from datetime import UTC, datetime, timedelta

from app.risk.guards import (
    cooldown_active,
    daily_trade_limit_reached,
    max_open_positions_reached,
)

last_stop_time = datetime.now(UTC) - timedelta(minutes=60)

print("cooldown_active:", cooldown_active(last_stop_time, 180))
print("daily_trade_limit_reached:", daily_trade_limit_reached(2, 2))
print("max_open_positions_reached:", max_open_positions_reached(1, 1))

