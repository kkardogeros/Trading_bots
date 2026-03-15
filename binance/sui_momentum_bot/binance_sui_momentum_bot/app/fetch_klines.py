import requests
import pandas as pd
import time

BASE_URL = "https://api.binance.com/api/v3/klines"

SYMBOL = "SUIUSDC"
INTERVAL = "3m"
LIMIT = 1000


def fetch_klines(symbol, interval, end_time=None):
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": LIMIT
    }

    if end_time:
        params["endTime"] = end_time

    response = requests.get(BASE_URL, params=params)
    response.raise_for_status()
    return response.json()


def download_full_history():

    all_rows = []
    end_time = None

    while True:

        data = fetch_klines(SYMBOL, INTERVAL, end_time)

        if not data:
            break

        all_rows = data + all_rows

        print("Downloaded candles:", len(all_rows))

        # πάμε πιο πίσω στον χρόνο
        end_time = data[0][0] - 1

        time.sleep(0.2)

        if len(data) < LIMIT:
            break

        # safety stop ~1 έτος
        if len(all_rows) > 60000:
            break

    df = pd.DataFrame(all_rows, columns=[
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "close_time",
        "quote_asset_volume",
        "number_of_trades",
        "taker_buy_base",
        "taker_buy_quote",
        "ignore"
    ])

    df = df[[
        "open_time",
        "open",
        "high",
        "low",
        "close",
        "volume"
    ]]

    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")

    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = df[col].astype(float)

    return df


if __name__ == "__main__":

    df = download_full_history()

    path = "data/raw/SUIUSDC_3m.csv"

    df.to_csv(path, index=False)

    print("Saved dataset:", path)
    print("Total candles:", len(df))