import numpy as np
import pandas as pd
from business_data.forecasting.config import FEATURE_COLS, TARGET_COL


def build_features_from_ohlcv(ohlcv_df: pd.DataFrame) -> pd.DataFrame:
    """
    Tạo cùng 14 đặc trưng kỹ thuật và target_return_t1 khớp với dbt int_stock_indicators / mart_stock_features.
    Hữu ích cho thử nghiệm cục bộ, notebook EDA và unit test không cần ClickHouse.
    """
    df = ohlcv_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["symbol", "date"]).reset_index(drop=True)

    frames = []
    for _, g in df.groupby("symbol", sort=False):
        g = g.copy().reset_index(drop=True)
        price = (g["adj_close"] if "adj_close" in g.columns else g["close"]).astype(float)
        g["base_close"] = price
        g["return_1d"] = price.pct_change()
        g["return_lag_1"] = g["return_1d"].shift(1)
        g["return_lag_2"] = g["return_1d"].shift(2)
        g["return_lag_3"] = g["return_1d"].shift(3)
        g["return_lag_5"] = g["return_1d"].shift(5)
        g["return_5d"] = price.pct_change(5)

        ma_5 = price.rolling(5).mean()
        ma_20 = price.rolling(20).mean()
        ma_50 = price.rolling(50).mean()

        g["close_to_ma_5"] = (price / ma_5) - 1.0
        g["close_to_ma_20"] = (price / ma_20) - 1.0
        g["close_to_ma_50"] = (price / ma_50) - 1.0

        delta = price.diff()
        gain = delta.clip(lower=0.0)
        loss = (-delta).clip(lower=0.0)
        avg_gain = gain.iloc[1:].ewm(alpha=1.0 / 14.0, adjust=False).mean().reindex(g.index)
        avg_loss = loss.iloc[1:].ewm(alpha=1.0 / 14.0, adjust=False).mean().reindex(g.index)
        denom = avg_gain + avg_loss
        g["rsi_14"] = np.where(
            denom == 0,
            np.nan,
            100.0 * avg_gain / denom,
        )
        g.loc[:13, "rsi_14"] = np.nan

        ema_12 = price.ewm(alpha=2.0 / 13.0, adjust=False).mean()
        ema_26 = price.ewm(alpha=2.0 / 27.0, adjust=False).mean()
        macd_line = ema_12 - ema_26
        macd_signal = macd_line.iloc[25:].ewm(alpha=2.0 / 10.0, adjust=False).mean().reindex(g.index)
        g["macd_hist_pct"] = (macd_line - macd_signal) / price

        g["volatility_20d"] = g["return_1d"].rolling(20).std(ddof=1)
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
