import sys
import pandas as pd
import matplotlib.pyplot as plt

from app.strategy import generate_signals
from app.backtest_engine import run_backtest
from app.metrics import compute_metrics, equity_curve, max_drawdown


symbol = sys.argv[1] if len(sys.argv) > 1 else "SUIUSDC"
file_path = f"data/raw/{symbol}_3m.csv"

df = pd.read_csv(file_path)

df = generate_signals(df)
trades = run_backtest(df)

print("Symbol:", symbol)
print("Total trades:", len(trades))
print(trades.head())

print("Average return:", trades["return"].mean())
print("Win rate:", (trades["return"] > 0).mean())

print()
print("Average win:", trades[trades["return"] > 0]["return"].mean())
print("Average loss:", trades[trades["return"] <= 0]["return"].mean())

print()
print("Exit reasons:")
print(trades["reason"].value_counts())

metrics = compute_metrics(trades)

print("\nPerformance metrics")
print(metrics)

equity = equity_curve(trades)
dd = max_drawdown(equity)

print("Max drawdown:", dd)

plt.plot(equity)
plt.title(f"Equity Curve - {symbol}")
plt.show()
