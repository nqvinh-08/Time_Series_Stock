import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class TestConfigAndConsistency(unittest.TestCase):
    def test_forecasting_config_uses_adj_close_matching_dbt(self):
        from business_data.forecasting.config import RETURNS_CLOSE_COL

        int_returns_sql = (ROOT / "stock_dbt/models/intermediate/int_stock_returns.sql").read_text()
        self.assertEqual(RETURNS_CLOSE_COL, "adj_close")
        self.assertIn("adj_close", int_returns_sql)

    def test_dbt_staging_columns_exist_in_raw_ddl(self):
        ddl = (ROOT / "sql/create_table.sql").read_text()
        stg_stocks = (ROOT / "stock_dbt/models/staging/stg_stocks.sql").read_text()
        stg_info = (ROOT / "stock_dbt/models/staging/stg_stocks_info.sql").read_text()

        self.assertIn("ingested_at", ddl)
        self.assertIn("ingested_at", stg_stocks)
        self.assertNotIn("loaded_at AS raw_loaded_at", stg_stocks)

        for col in ("exchange", "website", "description", "updated_at"):
            self.assertIn(col, ddl)
            self.assertIn(col, stg_info)
        self.assertNotIn("loaded_at as raw_loaded_at", stg_info)

    def test_app_router_does_not_call_nonexistent_api_prefix(self):
        app_router = (ROOT / "app/router/stock_router.py").read_text()
        self.assertNotIn("{API_URL}/api/", app_router)

    def test_dockerfiles_reference_existing_requirements(self):
        for name in ("api", "app"):
            dockerfile = (ROOT / f"dockerfile.{name}").read_text()
            match = re.search(r"COPY\s+(\S+requirements\.txt)", dockerfile)
            self.assertIsNotNone(match)
            req_path = ROOT / match.group(1)
            self.assertTrue(req_path.exists(), f"Missing {req_path}")


if __name__ == "__main__":
    unittest.main()
