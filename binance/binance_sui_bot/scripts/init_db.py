from datetime import UTC, datetime

from app.config import settings
from app.db import get_db_session, init_db
from app.logger import setup_logger
from app.models import BotState


def upsert_bot_state_defaults() -> None:
    defaults = {
        "kill_switch": str(settings.KILL_SWITCH).lower(),
        "last_1h_close_processed": "",
        "last_15m_close_processed": "",
        "market_ws_status": "idle",
        "user_ws_status": "idle",
        "startup_reconciliation_required": str(settings.STARTUP_RECONCILIATION_ENABLED).lower(),
    }

    now = datetime.now(UTC)

    with get_db_session() as session:
        for key, value in defaults.items():
            existing = session.get(BotState, key)
            if existing:
                continue
            session.add(BotState(key=key, value=value, updated_at=now))


def main() -> None:
    logger = setup_logger(settings.LOG_LEVEL)
    logger.info("Initializing database...")
    init_db()
    upsert_bot_state_defaults()
    logger.info("Database initialized successfully.")


if __name__ == "__main__":
    main()
