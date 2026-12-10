import importlib.util
import unittest

HAS_ML_DEPS = all(
    importlib.util.find_spec(pkg) is not None
    for pkg in ("numpy", "pandas", "sklearn")
)


class TestModelsOffline(unittest.TestCase):
    @unittest.skipUnless(HAS_ML_DEPS, "numpy/pandas/sklearn required")
    def test_features_and_baseline_and_rf_offline(self):
        import numpy as np
        import pandas as pd
        from business_data.forecasting.features import build_features_from_ohlcv
        from business_data.forecasting.models.baseline import (
            MovingAverageBaselineModel,
            NaiveBaselineModel,
        )
        from business_data.forecasting.models.ml_models import RandomForestReturnModel

        rng = np.random.default_rng(42)
        n = 140
        dates = pd.date_range("2024-01-01", periods=n, freq="B")
        prices = 100.0 * np.cumprod(1.0 + rng.normal(0.0005, 0.01, size=n))
        ohlcv = pd.DataFrame(
            {
                "symbol": ["AAPL"] * n,
                "date": dates,
                "open": prices,
                "high": prices * 1.01,
                "low": prices * 0.99,
                "close": prices,
                "adj_close": prices,
                "volume": rng.integers(1_000_000, 5_000_000, size=n),
            }
        )

        feat_df = build_features_from_ohlcv(ohlcv)
        self.assertGreater(len(feat_df), 50)
        train_df = feat_df.iloc[:-10].copy()
        test_df = feat_df.iloc[-10:-1].copy()

        naive = NaiveBaselineModel().fit(train_df)
        self.assertTrue(np.allclose(naive.predict(test_df), 0.0))

        ma5 = MovingAverageBaselineModel().fit(train_df)
        self.assertEqual(len(ma5.predict(test_df, history_df=train_df)), len(test_df))

        rf = RandomForestReturnModel(n_estimators=10).fit(train_df)
        preds = rf.predict(test_df)
        self.assertEqual(len(preds), len(test_df))


if __name__ == "__main__":
    unittest.main()
