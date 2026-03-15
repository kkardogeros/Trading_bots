import pandas as pd
import numpy as np

LOOKBACK = 20
MIN_BODY_PCT = 1.0
VOLUME_MULTIPLIER = 2.0
CLOSE_NEAR_HIGH = 0.75

EMA_PERIOD = 50


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()

    # EMA trend filter
    df["ema50"] = df["close"].ewm(span=EMA_PERIOD).mean()

    # candle body %
    df["body_pct"] = (df["close"] - df["open"]).abs() / df["open"] * 100

    # breakout reference
    df["highest_high_20"] = df["high"].shift(1).rolling(LOOKBACK).max()

    # avg volume
    df["avg_volume_20"] = df["volume"].shift(1).rolling(LOOKBACK).mean()

    # breakout condition
    breakout = df["close"] > df["highest_high_20"]

    # body expansion
    body_condition = df["body_pct"] >= MIN_BODY_PCT

    # volume expansion
    volume_condition = df["volume"] >= VOLUME_MULTIPLIER * df["avg_volume_20"]

    # close near high
    candle_range = df["high"] - df["low"]
    close_position = (df["close"] - df["low"]) / candle_range.replace(0, np.nan)
    close_condition = close_position >= CLOSE_NEAR_HIGH

    # trend filter
    trend_condition = df["close"] > df["ema50"]

    df["signal"] = (
        breakout &
        body_condition &
        volume_condition &
        close_condition &
        trend_condition
    ).astype(int)

    return df