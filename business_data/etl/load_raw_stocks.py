import logging
from datetime import date, timedelta
import pandas as pd
import yfinance as yf

from business_data.config_db.database_clickhouse import get_client

logger = logging.getLogger(__name__)

DEFAULT_SYMBOLS = ["AAPL", "MSFT", "NVDA"]


def run_stock(symbols: list[str] | None = None, period: str = "5y", reingest_days: int = 30) -> None:
    """Download daily OHLCV data from yfinance and insert new or recent rows into stock.raw_stocks."""
    client = get_client()
    target_symbols = symbols or DEFAULT_SYMBOLS
    cutoff_date = date.today() - timedelta(days=reingest_days)

    for symbol in target_symbols:
        symbol = symbol.upper()
        logger.info("Downloading %s...", symbol)

        df = yf.download(
            symbol,
            period=period,
            interval="1d",
            auto_adjust=False,
            progress=False,
        )

        if df.empty:
            logger.warning("No data for %s", symbol)
            continue

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.reset_index()
        df = df.rename(
            columns={
                "Date": "date",
                "Open": "open",
                "High": "high",
                "Low": "low",
                "Close": "close",
                "Adj Close": "adj_close",
                "Volume": "volume",
            }
        )

        df["symbol"] = symbol
        df["date"] = pd.to_datetime(df["date"]).dt.date

        columns = ["symbol", "date", "open", "high", "low", "close", "adj_close", "volume"]
        df = df[columns].dropna(subset=["date", "open", "high", "low", "close", "adj_close"]).copy()
        df["volume"] = df["volume"].fillna(0).astype("int64")

        existing = client.query(
            """
            SELECT DISTINCT date
            FROM stock.raw_stocks
            WHERE symbol = %(symbol)s
            """,
            parameters={"symbol": symbol},
        )
        existing_dates = {row[0] for row in existing.result_rows}

        df = df[~df["date"].isin(existing_dates) | (df["date"] >= cutoff_date)].copy()
        if df.empty:
            logger.info("No new data for %s", symbol)
            continue

        client.insert_df("stock.raw_stocks", df)
        logger.info("Loaded %d rows for %s", len(df), symbol)

    logger.info("Loaded bronze/raw stocks!")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    run_stock()
