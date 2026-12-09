import logging
from business_data.forecasting.pipeline import run_forecasting_pipeline

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_forecasting_pipeline()
