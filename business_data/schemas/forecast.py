from pydantic import BaseModel


class ForecastRecord(BaseModel):
    model_name: str
    model_run_id: str
    symbol: str
    as_of_date: str
    target_date: str
    base_close: float
    predicted_return: float
    predicted_close: float
    created_at: str


class ModelComparisonRecord(BaseModel):
    model_name: str
    model_run_id: str
    symbol: str
    n_predictions: int
    min_target_date: str
    max_target_date: str
    mae: float
    rmse: float
    mape_pct: float
    r2_price: float | None = None
    directional_accuracy_pct: float


class BacktestPoint(BaseModel):
    target_date: str
    actual_close: float
    predicted_close: float
    actual_return: float
    predicted_return: float
    is_direction_correct: int
