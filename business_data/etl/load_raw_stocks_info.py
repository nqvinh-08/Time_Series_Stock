import logging
import pandas as pd
import yfinance as yf

from business_data.config_db.database_clickhouse import get_client

logger = logging.getLogger(__name__)

DEFAULT_SYMBOLS = ["AAPL", "MSFT", "NVDA"]


def run_stock_info(symbols: list[str] | None = None) -> None:
    """Download company metadata from yfinance and insert into stock.raw_stocks_info."""
    client = get_client()
    target_symbols = symbols or DEFAULT_SYMBOLS
    data = []

    for symbol in target_symbols:
        symbol = symbol.upper()
        logger.info("Downloading info for %s...", symbol)

        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info or {}
            if not info:
                logger.warning("No info for %s", symbol)
                continue

            row = {
                "symbol": symbol,
                "company_name": str(info.get("longName") or info.get("shortName") or ""),
                "sector": str(info.get("sector") or ""),
                "industry": str(info.get("industry") or ""),
                "country": str(info.get("country") or ""),
                "exchange": str(info.get("exchange") or ""),
                "currency": str(info.get("currency") or ""),
                "website": str(info.get("website") or ""),
                "market_cap": float(info.get("marketCap") or 0.0),
                "description": str(info.get("longBusinessSummary") or ""),
            }
            data.append(row)
        except Exception as exc:
            logger.error("Error downloading %s: %s", symbol, exc)
            continue

    df = pd.DataFrame(data)
    if df.empty:
        logger.warning("No info downloaded for any symbol.")
        return

    client.insert_df("stock.raw_stocks_info", df)
    logger.info("Loaded info for %d symbols.", len(df))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    run_stock_info()