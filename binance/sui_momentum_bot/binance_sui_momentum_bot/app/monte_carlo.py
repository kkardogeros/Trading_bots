import numpy as np
import pandas as pd

from app.strategy import generate_signals
from app.backtest_engine import run_backtest


SIMULATIONS = 1000
START_CAPITAL = 10000


def run_monte_carlo(trade_returns):

    equity_curves = []

    for _ in range(SIMULATIONS):

        shuffled = np.random.permutation(trade_returns)

        equity = START_CAPITAL
        curve = [equity]

        for r in shuffled:
            equity = equity * (1 + r)
            curve.append(equity)

        equity_curves.append(curve)

    return equity_curves


if __name__ == "__main__":

    df = pd.read_csv("data/raw/SUIUSDC_3m.csv")
    df = generate_signals(df)

    trades = run_backtest(df)

    trade_returns = trades["return"].values

    curves = run_monte_carlo(trade_returns)

    final_equities = [c[-1] for c in curves]

    print("Simulations:", SIMULATIONS)
    print("Start capital:", START_CAPITAL)
    print("Mean final equity:", np.mean(final_equities))
    print("Median final equity:", np.median(final_equities))
    print("Worst case:", np.min(final_equities))
    print("Best case:", np.max(final_equities))
