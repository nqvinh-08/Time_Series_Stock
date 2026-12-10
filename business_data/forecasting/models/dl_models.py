import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.preprocessing import StandardScaler

from business_data.forecasting.config import (
    FEATURE_COLS,
    TARGET_COL,
    SEQ_LEN,
    DL_EPOCHS,
    DL_BATCH_SIZE,
    DL_LR,
    DL_HIDDEN_SIZE,
    DL_DROPOUT,
    RANDOM_SEED,
    MAX_ABS_PRED_RETURN,
)
from business_data.forecasting.dataset import build_sequences

torch.set_num_threads(1)
torch.set_num_interop_threads(1)

def _set_seed(seed: int = RANDOM_SEED) -> None:
    np.random.seed(seed)
    torch.manual_seed(seed)


class _SequenceNet(nn.Module):
    def __init__(self, input_size: int, hidden_size: int, cell_type: str, dropout: float):
        super().__init__()
        rnn_cls = nn.LSTM if cell_type == "lstm" else nn.RNN
        self.rnn = rnn_cls(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=2,
            batch_first=True,
            dropout=dropout,
        )
        self.head = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(hidden_size, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.rnn(x)
        return self.head(out[:, -1, :]).squeeze(-1)


class _BaseTorchSequenceModel:
    cell_type: str = "rnn"
    name: str = "rnn"

    def __init__(
        self,
        seq_len: int = SEQ_LEN,
        hidden_size: int = DL_HIDDEN_SIZE,
        epochs: int = DL_EPOCHS,
        batch_size: int = DL_BATCH_SIZE,
        lr: float = DL_LR,
        dropout: float = DL_DROPOUT,
    ):
        self.seq_len = seq_len
        self.hidden_size = hidden_size
        self.epochs = epochs
        self.batch_size = batch_size
        self.lr = lr
        self.dropout = dropout
        self.params = {
            "cell_type": self.cell_type,
            "seq_len": seq_len,
            "hidden_size": hidden_size,
            "epochs": epochs,
            "batch_size": batch_size,
            "lr": lr,
            "dropout": dropout,
        }
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.scaler = StandardScaler()
        self.net: _SequenceNet | None = None
        self._fallback_mean = 0.0

    def fit(self, train_df: pd.DataFrame) -> "_BaseTorchSequenceModel":
        _set_seed(RANDOM_SEED)
        X_raw = train_df[FEATURE_COLS].values.astype(np.float32)
        y_raw = train_df[TARGET_COL].values.astype(np.float32)
        self._fallback_mean = float(np.mean(y_raw)) if len(y_raw) > 0 else 0.0

        if len(train_df) <= self.seq_len + 5:
            self.net = None
            return self

        X_scaled = self.scaler.fit_transform(X_raw)
        X_seq, y_seq = build_sequences(X_scaled, y_raw, self.seq_len)

        dataset = TensorDataset(torch.from_numpy(X_seq), torch.from_numpy(y_seq))
        loader = DataLoader(dataset, batch_size=self.batch_size, shuffle=False)

        self.net = _SequenceNet(
            input_size=len(FEATURE_COLS),
            hidden_size=self.hidden_size,
            cell_type=self.cell_type,
            dropout=self.dropout,
        ).to(self.device)

        optimizer = torch.optim.Adam(self.net.parameters(), lr=self.lr, weight_decay=1e-4)
        criterion = nn.HuberLoss(delta=0.05)

        self.net.train()
        for _ in range(self.epochs):
            for xb, yb in loader:
                xb, yb = xb.to(self.device), yb.to(self.device)
                optimizer.zero_grad()
                loss = criterion(self.net(xb), yb)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(self.net.parameters(), max_norm=1.0)
                optimizer.step()

        return self

    def predict(self, test_df: pd.DataFrame, history_df: pd.DataFrame | None = None) -> np.ndarray:
        if self.net is None or len(test_df) == 0:
            return np.full(len(test_df), self._fallback_mean, dtype=np.float64)

        if history_df is None or len(history_df) < self.seq_len - 1:
            return np.full(len(test_df), self._fallback_mean, dtype=np.float64)

        tail_hist = history_df.tail(self.seq_len - 1)
        combined = pd.concat([tail_hist[FEATURE_COLS], test_df[FEATURE_COLS]], axis=0)
        X_scaled = self.scaler.transform(combined.values.astype(np.float32))
        X_seq, _ = build_sequences(X_scaled, None, self.seq_len)

        self.net.eval()
        with torch.no_grad():
            tensor_x = torch.from_numpy(X_seq).to(self.device)
            preds = self.net(tensor_x).cpu().numpy()

        return np.clip(np.asarray(preds, dtype=np.float64), -MAX_ABS_PRED_RETURN, MAX_ABS_PRED_RETURN)


class RNNReturnModel(_BaseTorchSequenceModel):
    cell_type = "rnn"
    name = "rnn"


class LSTMReturnModel(_BaseTorchSequenceModel):
    cell_type = "lstm"
    name = "lstm"
