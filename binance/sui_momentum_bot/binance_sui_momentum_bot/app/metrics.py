import pandas as pd
import numpy as np


def compute_metrics(trades: pd.DataFrame):

    if len(trades) == 0:
        return {}

    total_trades = len(trades)

    wins = trades[trades["return"] > 0]
    losses = trades[trades["return"] <= 0]

    win_rate = len(wins) / total_trades

    avg_win = wins["return"].mean()
    avg_loss = losses["return"].mean()

    gross_profit = wins["return"].sum()
    gross_loss = losses["return"].sum()

    profit_factor = abs(gross_profit / gross_loss) if gross_loss != 0 else np.nan

    expectancy = trades["return"].mean()

    return {
        "total_trades": total_trades,
        "win_rate": win_rate,
        "avg_win": avg_win,
        "avg_loss": avg_loss,
        "profit_factor": profit_factor,
        "expectancy": expectancy
    }


def equity_curve(trades: pd.DataFrame):

    equity = [1.0]

    for r in trades["return"]:
        equity.append(equity[-1] * (1 + r))

    equity = pd.Series(equity[1:])

    return equity


def max_drawdown(equity):

    peak = equity.expanding().max()
    drawdown = (equity - peak) / peak

    return drawdown.min()