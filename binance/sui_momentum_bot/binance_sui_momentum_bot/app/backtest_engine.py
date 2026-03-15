import pandas as pd

TP_PCT = 0.035
SL_BUFFER = 0.0005
MAX_HOLD = 15

FEE = 0.001
SLIPPAGE = 0.0002


def run_backtest(df, tp_override=None, hold_override=None):

    trades = []

    max_hold = hold_override if hold_override else MAX_HOLD

    position = None
    entry_index = None

    for i in range(len(df)):

        row = df.iloc[i]

        if position is None:
            if row["signal"] == 1 and i+1 < len(df):

                next_row = df.iloc[i+1]

                # momentum confirmation
                if next_row["close"] > row["close"]:

                    entry_price = row["close"] * (1 + SLIPPAGE)

                    sl = row["low"] * (1 - SL_BUFFER)
                    tp = entry_price * (1 + (tp_override if tp_override else TP_PCT))

                    position = {
                    "entry_price": entry_price,
                    "sl": sl,
                    "tp": tp
                    }

                entry_index = i

        else:

            high = row["high"]
            low = row["low"]

            exit_price = None
            exit_reason = None

            if low <= position["sl"]:
                exit_price = position["sl"]
                exit_reason = "SL"

            elif high >= position["tp"]:
                exit_price = position["tp"]
                exit_reason = "TP"

            elif i - entry_index >= max_hold:
                exit_price = row["close"]
                exit_reason = "TIME"

            if exit_price:

                exit_price = exit_price * (1 - SLIPPAGE)

                gross_return = (exit_price - position["entry_price"]) / position["entry_price"]

                net_return = gross_return - (2 * FEE)

                trades.append({
                    "entry_index": entry_index,
                    "exit_index": i,
                    "entry_price": position["entry_price"],
                    "exit_price": exit_price,
                    "return": net_return,
                    "reason": exit_reason
                })

                position = None
                entry_index = None

    trades_df = pd.DataFrame(trades)

    return trades_df
