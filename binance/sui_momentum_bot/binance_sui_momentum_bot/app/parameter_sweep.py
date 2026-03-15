import pandas as pd

from app.strategy import generate_signals
from app.backtest_engine import run_backtest

TP_VALUES = [0.015, 0.02, 0.025, 0.03, 0.035]
HOLD_VALUES = [10, 15, 20, 25, 30, 35]


def run_sweep(df):

    results = []

    for tp in TP_VALUES:
        for hold in HOLD_VALUES:

            trades = run_backtest(df, tp_override=tp, hold_override=hold)

            if len(trades) == 0:
                continue

            expectancy = trades["return"].mean()
            win_rate = (trades["return"] > 0).mean()

            results.append({
                "tp": tp,
                "hold": hold,
                "trades": len(trades),
                "win_rate": win_rate,
                "expectancy": expectancy
            })

    return pd.DataFrame(results)


if __name__ == "__main__":

    df = pd.read_csv("data/raw/SUIUSDC_3m.csv")

    df = generate_signals(df)

    results = run_sweep(df)

    print(results.sort_values("expectancy", ascending=False))
