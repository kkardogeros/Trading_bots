from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    # APP
    APP_ENV: str
    APP_NAME: str
    LOG_LEVEL: str
    TZ: str

    # BINANCE
    BINANCE_API_KEY: str
    BINANCE_API_SECRET: str
    BINANCE_REST_BASE_URL: str
    BINANCE_WS_MARKET_URL: str
    BINANCE_WS_API_URL: str

    # SYMBOL
    SYMBOL: str
    BASE_ASSET: str
    QUOTE_ASSET: str

    # STRATEGY
    EMA_FAST_1H: int
    EMA_SLOW_1H: int
    BREAKOUT_LOOKBACK_15M: int
    TP_PCT: float
    SL_HARD_CAP_PCT: float
    RISK_PER_TRADE_PCT: float
    MAX_NOTIONAL_CAP: float

    # LIMITS
    MAX_OPEN_POSITIONS: int
    MAX_TRADES_PER_DAY: int
    COOLDOWN_AFTER_STOP_MIN: int
    HEARTBEAT_INTERVAL_SEC: int
    MAX_DAILY_LOSS_PCT: float

    TELEGRAM_BOT_TOKEN: str | None = None
    TELEGRAM_CHAT_ID: str | None = None

    # DATABASE
    DATABASE_URL: str

    KILL_SWITCH: bool
    STARTUP_RECONCILIATION_ENABLED: bool


settings = Settings()
