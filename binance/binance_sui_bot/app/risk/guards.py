from datetime import datetime, timedelta, UTC


def cooldown_active(last_stop_time: datetime | None, cooldown_minutes: int) -> bool:
    if last_stop_time is None:
        return False

    return datetime.now(UTC) < last_stop_time + timedelta(minutes=cooldown_minutes)


def daily_trade_limit_reached(trades_today: int, max_trades: int) -> bool:
    return trades_today >= max_trades


def max_open_positions_reached(open_positions: int, max_positions: int) -> bool:
    return open_positions >= max_positions
