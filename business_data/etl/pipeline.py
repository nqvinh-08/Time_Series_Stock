import logging
from business_data.etl.load_raw_stocks import run_stock
from business_data.etl.load_raw_stocks_info import run_stock_info

logger = logging.getLogger(__name__)


def run_etl_pipeline(symbols: list[str] | None = None) -> None:
    """Run both stock OHLCV and company info ETL jobs."""
    logger.info("Starting full ETL pipeline...")
    run_stock(symbols=symbols)
    run_stock_info(symbols=symbols)
    logger.info("Completed full ETL pipeline.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
    run_etl_pipeline()
