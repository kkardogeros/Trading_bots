import pandas as pd

from app.strategy import generate_signals
from app.backtest_engine import run_backtest
from app.metrics import compute_metrics


TRAIN_DAYS = 60
TEST_DAYS = 20


def run_window(df, start_idx, train_rows, test_rows):
    train_df = df.iloc[start_idx:start_idx + train_rows].copy()
    test_df = df.iloc[start_idx + train_rows:start_idx + train_rows + test_rows].copy()

    if len(train_df) == 0 or len(test_df) == 0:
        return None

    train_df = generate_signals(train_df)
    test_df = generate_signals(test_df)

    train_trades = run_backtest(train_df)
    test_trades = run_backtest(test_df)

    train_metrics = compute_metrics(train_trades) if len(train_trades) > 0 else {}
    test_metrics = compute_metrics(test_trades) if len(test_trades) > 0 else {}

    return {
        "train_rows": len(train_df),
        "test_rows": len(test_df),
        "train_trades": len(train_trades),
        "test_trades": len(test_trades),
        "train_expectancy": train_metrics.get("expectancy"),
        "test_expectancy": test_metrics.get("expectancy"),
        "train_win_rate": train_metrics.get("win_rate"),
        "test_win_rate": test_metrics.get("win_rate"),
        "train_profit_factor": train_metrics.get("profit_factor"),
        "test_profit_factor": test_metrics.get("profit_factor"),
    }


if __name__ == "__main__":
    df = pd.read_csv("data/raw/SUIUSDC_3m.csv")

    rows_per_day = 480
    train_rows = TRAIN_DAYS * rows_per_day
    test_rows = TEST_DAYS * rows_per_day

    results = []
    start_idx = 0

    while start_idx + train_rows + test_rows <= len(df):
        result = run_window(df, start_idx, train_rows, test_rows)
        if result:
            result["start_idx"] = start_idx
            results.append(result)

        start_idx += test_rows

    results_df = pd.DataFrame(results)
    print(results_df)
