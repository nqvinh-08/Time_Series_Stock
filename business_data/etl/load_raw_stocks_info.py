import yfinance as yf 
import pandas as pd
import clickhouse_connect
import os
from dotenv import load_dotenv
load_dotenv()

client = clickhouse_connect.get_client(
    host=os.getenv("CH_HOST"),
    port=os.getenv("CH_PORT"),
    username=os.getenv("CH_USER"),
    password=os.getenv("CH_PASSWORD"),
    database=os.getenv("CH_DATABASE")
)
def run_stock_info():
    # 2. Danh sách cổ phiếu
    symbols = ["AAPL", "MSFT", "NVDA"]

    data = []
    # 3. ETL Pipeline
    for symbol in symbols:

        print(f"Downloading {symbol}...")

        try:
            # EXTRACT: Lấy thông tin cổ phiếu từ Yahoo Finance
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}

            if not info:
                print(f"No info for {symbol}")
                continue
            # TRANSFORM: Chuẩn hóa dữ liệu
            row = {
                "symbol": symbol,
                "company_name": info.get("longName") or info.get("shortName"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "country": info.get("country"),
                "exchange": info.get("exchange"),
                "currency": info.get("currency"),
                "website": info.get("website"),
                "market_cap": info.get("marketCap"),
                "description": info.get("longBusinessSummary")
            }
            data.append(row)
            print(f"Extracted info for {symbol}")

        except Exception as e:
            print(f"Error downloading {symbol}: {e}")
            continue

    df = pd.DataFrame(data)
    if df.empty:
        print(f"No info for {symbol}")
    else: 
        #LOAD
        client.insert_df(
            "raw_stocks_info",
            df
        )
        print(f"Loaded info for {symbol}")

    print("Loaded info for all symbols.")
if __name__ == "__main__":
    run_stock_info()