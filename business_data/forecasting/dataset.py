import numpy as np
import pandas as pd
from business_data.forecasting.config import (
    FEATURE_COLS,
    TARGET_COL,
    DEFAULT_FEATURE_VERSION,
    RETURNS_CLOSE_COL,
)


def load_feature_dataset(
    symbols: list[str] | None = None,
    feature_version: str = DEFAULT_FEATURE_VERSION,
) -> pd.DataFrame:
    """
    Đọc mart_stock_features và JOIN int_stock_returns để lấy base_close tại ngày t.
    """
    from business_data.config_db.database_clickhouse import get_client

    client = get_client()
    feature_select = ",\n        ".join([f"f.{col}" for col in FEATURE_COLS])

    where_clauses = ["f.feature_version = %(feature_version)s"]
    params: dict = {"feature_version": feature_version}

    if symbols:
        where_clauses.append("f.symbol IN %(symbols)s")
        params["symbols"] = tuple(s.upper() for s in symbols)

    query = f"""
    SELECT
        f.symbol,
        f.date AS as_of_date,
        f.target_date,
        f.feature_version,
        toFloat64(r.{RETURNS_CLOSE_COL}) AS base_close,
        {feature_select},
        f.{TARGET_COL}
    FROM stock.mart_stock_features AS f
    INNER JOIN stock.int_stock_returns AS r
        ON r.symbol = f.symbol
       AND r.date = f.date
    WHERE {' AND '.join(where_clauses)}
    ORDER BY f.symbol, f.date
    """

    df = client.query_df(query, parameters=params)
    if df.empty:
        return df

    df["as_of_date"] = pd.to_datetime(df["as_of_date"]).dt.date
    df["target_date"] = pd.to_datetime(df["target_date"]).dt.date

    for col in FEATURE_COLS + ["base_close", TARGET_COL]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=FEATURE_COLS + ["base_close"]).reset_index(drop=True)
    return df


def split_train_and_live(symbol_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Tách dữ liệu một mã cổ phiếu thành:
    - train_df: các phiên đã có target_return_t1 (cho training & walk-forward backtest).
    - live_df: phiên giao dịch mới nhất chưa có target (cho dự báo live T+1).
    """
    symbol_df = symbol_df.sort_values("as_of_date").reset_index(drop=True)
    train_df = symbol_df[symbol_df[TARGET_COL].notna()].copy().reset_index(drop=True)
    live_df = symbol_df[symbol_df[TARGET_COL].isna()].tail(1).copy().reset_index(drop=True)
    return train_df, live_df


def build_sequences(
    X_scaled: np.ndarray,
    y: np.ndarray | None,
    seq_len: int,
) -> tuple[np.ndarray, np.ndarray | None]:
    """
    Biến đổi ma trận 2D (N, F) thành tensor chuỗi 3D (N - seq_len + 1, seq_len, F) cho RNN/LSTM.
    Mẫu kết thúc tại bước t dự báo y[t] = target_return_t1.
    """
    X_seq, y_seq = [], []
    for i in range(seq_len - 1, len(X_scaled)):
        X_seq.append(X_scaled[i - seq_len + 1 : i + 1])
        if y is not None:
            y_seq.append(y[i])

    X_arr = np.asarray(X_seq, dtype=np.float32)
    y_arr = np.asarray(y_seq, dtype=np.float32) if y is not None else None
    return X_arr, y_arr
