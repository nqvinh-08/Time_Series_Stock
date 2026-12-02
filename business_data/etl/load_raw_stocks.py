import yfinance as yf
import os 
import clickhouse_connect
import pandas as pd
from dotenv import load_dotenv
load_dotenv()

client = clickhouse_connect.get_client(
    host=os.getenv("CH_HOST"),
    port=os.getenv("CH_PORT"),
    username=os.getenv("CH_USER"),
    password=os.getenv("CH_PASSWORD"),
    database=os.getenv("CH_DATABASE")
)
def run_stock():
    # 2. Danh sách cổ phiếu
    symbols = ["AAPL", "MSFT", "NVDA"]

    # 3. ETL Pipeline
    for symbol in symbols:

        print(f"Downloading {symbol}...")

        # EXTRACT
        df = yf.download(
            symbol,
            period="5y",
            interval="1d",
            auto_adjust=False,
            progress=False
        )

        if df.empty:
            print(f"No data for {symbol}")
            continue

        # TRANSFORM 1: Xử lý MultiIndex
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.reset_index()

        # TRANSFORM 2: Chuẩn hóa tên cột
        df = df.rename(columns={
            "Date": "date",
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Adj Close": "adj_close",
            "Volume": "volume"
        })

        df["symbol"] = symbol

        columns = [
            "symbol", "date",
            "open", "high", "low",
            "close", "adj_close", "volume"
        ]

        df = df[columns]

        # TRANSFORM 4: Kiểm tra duplicate
        existing = client.query(
            """
            SELECT date
            FROM stock.raw_stocks
            WHERE symbol = %(symbol)s
            """,
            parameters={"symbol": symbol}
        )

        existing_dates = {
            row[0] for row in existing.result_rows
        }

        # Chỉ giữ lại những ngày chưa tồn tại
        df=df[
                ~df.apply( #dao nguoc boolean
                    lambda row:(
                        row["symbol"],
                        row["datetime"]
                    ) in existing_dates,
                    axis =1 # duyet theo tung dong
                )
        ] # co(True), khong co(false) --> ~ dao nguoc lai

        if df.empty:
            print(f"No new data for {symbol}")
            continue

        # LOAD
        client.insert_df(
            "raw_stocks",
            df
        )

        print(f"Loaded {len(df)} rows for {symbol}")

    print("Loaded bronze/raw!")

if __name__ == "__main__":
    run_stock()   
