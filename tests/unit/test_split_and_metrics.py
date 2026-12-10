import importlib.util
import unittest

HAS_PANDAS = importlib.util.find_spec("pandas") is not None
HAS_NUMPY = importlib.util.find_spec("numpy") is not None


class TestSplitAndMetrics(unittest.TestCase):
    @unittest.skipUnless(HAS_PANDAS, "pandas is required")
    def test_time_based_split_preserves_order_and_sizes(self):
        import pandas as pd
        from business_data.forecasting.split import time_based_split

        dates = pd.date_range("2025-01-01", periods=100, freq="B").date
        df = pd.DataFrame({"as_of_date": list(reversed(dates)), "val": range(100)})
        train, val, test = time_based_split(df, train_ratio=0.7, val_ratio=0.15)

        self.assertEqual(len(train), 70)
        self.assertEqual(len(val), 15)
        self.assertEqual(len(test), 15)
        self.assertLess(train["as_of_date"].max(), val["as_of_date"].min())
        self.assertLess(val["as_of_date"].max(), test["as_of_date"].min())

    @unittest.skipUnless(HAS_PANDAS, "pandas is required")
    def test_generate_walk_forward_splits(self):
        from business_data.forecasting.split import generate_walk_forward_splits

        self.assertEqual(generate_walk_forward_splits(190, min_train_size=180, step_size=20), [])
        splits = generate_walk_forward_splits(300, min_train_size=180, step_size=20, max_folds=4)
        self.assertEqual(len(splits), 4)
        self.assertEqual(splits[-1], (280, 300))
        for train_end, test_end in splits:
            self.assertLess(train_end, test_end)

    @unittest.skipUnless(HAS_NUMPY, "numpy is required")
    def test_compute_metrics(self):
        import numpy as np
        from business_data.forecasting.evaluation.metrics import compute_metrics

        actual_close = np.array([100.0, 102.0, 101.0])
        predicted_close = np.array([100.0, 102.0, 101.0])
        actual_ret = np.array([0.01, 0.02, -0.01])
        pred_ret = np.array([0.01, 0.02, -0.01])

        m = compute_metrics(actual_close, predicted_close, actual_ret, pred_ret)
        self.assertEqual(m["n_predictions"], 3)
        self.assertAlmostEqual(m["mae"], 0.0)
        self.assertAlmostEqual(m["rmse"], 0.0)
        self.assertAlmostEqual(m["directional_accuracy"], 1.0)


if __name__ == "__main__":
    unittest.main()
