import pandas as pd
from business_data.forecasting.config import WF_MIN_TRAIN_SIZE, WF_STEP_SIZE, WF_MAX_FOLDS


def time_based_split(
    df: pd.DataFrame,
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Chia train / validation / test thuần theo thứ tự thời gian (không shuffle)."""
    ordered = df.sort_values("as_of_date").reset_index(drop=True)
    n = len(ordered)
    train_end = int(n * train_ratio)
    val_end = int(n * (train_ratio + val_ratio))
    return (
        ordered.iloc[:train_end].copy(),
        ordered.iloc[train_end:val_end].copy(),
        ordered.iloc[val_end:].copy(),
    )


def generate_walk_forward_splits(
    n_rows: int,
    min_train_size: int = WF_MIN_TRAIN_SIZE,
    step_size: int = WF_STEP_SIZE,
    max_folds: int = WF_MAX_FOLDS,
) -> list[tuple[int, int]]:
    """
    Tạo danh sách (train_end, test_end) cho expanding-window walk-forward validation.
    Mỗi fold chỉ huấn luyện trên dữ liệu quá khứ [:train_end] và kiểm thử trên [train_end:test_end].
    """
    if n_rows < min_train_size + step_size:
        return []

    splits: list[tuple[int, int]] = []
    start = min_train_size
    while start < n_rows:
        end = min(start + step_size, n_rows)
        splits.append((start, end))
        start = end

    return splits[-max_folds:]
