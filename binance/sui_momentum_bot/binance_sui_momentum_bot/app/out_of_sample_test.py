import pandas as pd

from app.strategy import generate_signals
from app.backtest_engine import run_backtest
from app.metrics import compute_metrics, max_drawdown, equity_curve


SPLIT_DATE = "2026-02-15"


def run_segment(df, label):
    df = generate_signals(df)
    trades = run_backtest(df)

    metrics = compute_metrics(trades)

    if len(trades) > 0:
        eq = equity_curve(trades)
        dd = max_drawdown(eq)
    else:
        dd = None

    print(f"\n--- {label} ---")
    print("Rows:", len(df))
    print("Signals:", int(df["signal"].sum()))
    print("Trades:", len(trades))
    print("Metrics:", metrics)
    print("Max drawdown:", dd)

    if len(trades) > 0:
        print("\nExit reasons:")
        print(trades["reason"].value_counts())

    return trades, metrics, dd


if __name__ == "__main__":
    df = pd.read_csv("data/raw/SUIUSDC_3m.csv")
    df["open_time"] = pd.to_datetime(df["open_time"])

    train_df = df[df["open_time"] < SPLIT_DATE].copy()
    test_df = df[df["open_time"] >= SPLIT_DATE].copy()

    run_segment(train_df, "TRAIN")
    run_segment(test_df, "TEST")