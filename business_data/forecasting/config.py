from pathlib import Path

FEATURE_COLS = [
    "return_1d",
    "return_lag_1",
    "return_lag_2",
    "return_lag_3",
    "return_lag_5",
    "return_5d",
    "close_to_ma_5",
    "close_to_ma_20",
    "close_to_ma_50",
    "rsi_14",
    "macd_hist_pct",
    "volatility_20d",
    "volume_ratio_20d",
    "day_of_week",
]

TARGET_COL = "target_return_t1"
DEFAULT_FEATURE_VERSION = "v1"
RETURNS_CLOSE_COL = "adj_close"

# Walk-Forward Expanding Window configuration
WF_MIN_TRAIN_SIZE = 180
WF_STEP_SIZE = 20
WF_MAX_FOLDS = 6

# Deep Learning (RNN / LSTM) configuration
SEQ_LEN = 20
DL_EPOCHS = 30
DL_BATCH_SIZE = 64
DL_LR = 1e-3
DL_HIDDEN_SIZE = 32
DL_DROPOUT = 0.2
RANDOM_SEED = 42

# Return clipping bounds to avoid extreme numerical outliers
MAX_ABS_PRED_RETURN = 0.20

ARTIFACTS_DIR = Path("artifacts/models")
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
