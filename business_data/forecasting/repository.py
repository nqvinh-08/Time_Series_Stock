import json
import uuid
import pandas as pd
from business_data.config_db.database_clickhouse import get_client

PREDICTION_COLUMNS = [
    "model_run_id",
    "symbol",
    "as_of_date",
    "target_date",
    "prediction_type",
    "base_close",
    "predicted_return",
    "predicted_close",
]


def register_model_run(
    model_run_id: uuid.UUID,
    model_name: str,
    feature_version: str,
    hyperparams: dict,
) -> None:
    client = get_client()
    client.insert(
        "stock.ml_model_runs",
        [[model_run_id, model_name, feature_version, json.dumps(hyperparams)]],
        column_names=["model_run_id", "model_name", "feature_version", "hyperparams_json"],
    )


def insert_predictions(df: pd.DataFrame) -> int:
    if df.empty:
        return 0

    client = get_client()
    clean_df = df[PREDICTION_COLUMNS].dropna().copy()
    if clean_df.empty:
        return 0

    rows = [
        [
            r.model_run_id if isinstance(r.model_run_id, uuid.UUID) else uuid.UUID(str(r.model_run_id)),
            str(r.symbol),
            r.as_of_date,
            r.target_date,
            str(r.prediction_type),
            float(r.base_close),
            float(r.predicted_return),
            float(r.predicted_close),
        ]
        for r in clean_df.itertuples(index=False)
    ]

    client.insert("stock.mart_stock_predictions", rows, column_names=PREDICTION_COLUMNS)
    return len(rows)
