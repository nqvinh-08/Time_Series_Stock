import numpy as np
import pandas as pd
from business_data.forecasting.config import FEATURE_COLS, TARGET_COL


def build_features_from_ohlcv(ohlcv_df: pd.DataFrame) -> pd.DataFrame:
    """
    Tạo cùng 14 đặc trưng kỹ thuật và target_return_t1 giống dbt mart_stock_features.
    Hữu ích cho thử nghiệm cục bộ, notebook EDA và unit test không cần ClickHouse.
    """
    df = ohlcv_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)

    frames = []
    for symbol, g in df.groupby("symbol", sort=False):
        g = g.copy().reset_index(drop=True)
        g["base_close"] = g["close"].astype(float)
        g["return_1d"] = g["close"].pct_change()
        g["return_lag_1"] = g["return_1d"].shift(1)
        g["return_lag_2"] = g["return_1d"].shift(2)
        g["return_lag_3"] = g["return_1d"].shift(3)
        g["return_lag_5"] = g["return_1d"].shift(5)
        g["return_5d"] = g["close"].pct_change(5)

        ma_5 = g["close"].rolling(5).mean()
        ma_12 = g["close"].rolling(12).mean()
        ma_20 = g["close"].rolling(20).mean()
        ma_26 = g["close"].rolling(26).mean()
        ma_50 = g["close"].rolling(50).mean()

        g["close_to_ma_5"] = (g["close"] / ma_5) - 1.0
        g["close_to_ma_20"] = (g["close"] / ma_20) - 1.0
        g["close_to_ma_50"] = (g["close"] / ma_50) - 1.0

        gain = g["return_1d"].clip(lower=0.0)
        loss = (-g["return_1d"]).clip(lower=0.0)
        avg_gain = gain.rolling(14).mean()
        avg_loss = loss.rolling(14).mean()
        rs = avg_gain / avg_loss.replace(0, np.nan)
        g["rsi_14"] = np.where(
            avg_loss == 0,
            np.where(avg_gain == 0, 50.0, 100.0),
            100.0 - (100.0 / (1.0 + rs)),
        )

        macd_line = ma_12 - ma_26
        macd_signal = macd_line.rolling(9).mean()
        g["macd_hist_pct"] = (macd_line - macd_signal) / g["close"]

        g["volatility_20d"] = g["return_1d"].rolling(20).std(ddof=0)
        g["volume_ratio_20d"] = g["volume"].astype(float) / g["volume"].rolling(20).mean().replace(0, np.nan)
        g["day_of_week"] = g["date"].dt.dayofweek + 1

        g["as_of_date"] = g["date"].dt.date
        next_date = g["date"].shift(-1)
        next_bday = g["date"] + pd.offsets.BDay(1)
        g["target_date"] = next_date.fillna(next_bday).dt.date
        g[TARGET_COL] = g["return_1d"].shift(-1)

        g = g.dropna(subset=FEATURE_COLS + ["base_close"]).reset_index(drop=True)
        frames.append(g)

    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
