from business_data.config_db.database_clickhouse import get_client


def get_latest_live_forecasts(symbol: str | None = None) -> list[dict]:
    """Lấy dự báo live mới nhất (t+1) của từng mô hình theo mã cổ phiếu."""
    client = get_client()
    where_symbol = "AND p.symbol = %(symbol)s" if symbol else ""
    params = {"symbol": symbol.upper()} if symbol else {}

    query = f"""
    SELECT
        r.model_name,
        toString(p.model_run_id) AS model_run_id,
        p.symbol,
        toString(p.as_of_date) AS as_of_date,
        toString(p.target_date) AS target_date,
        round(p.base_close, 4) AS base_close,
        round(p.predicted_return, 6) AS predicted_return,
        round(p.predicted_close, 4) AS predicted_close,
        toString(p.created_at) AS created_at
    FROM stock.mart_stock_predictions AS p FINAL
    INNER JOIN stock.ml_model_runs AS r
        ON r.model_run_id = p.model_run_id
    WHERE p.prediction_type = 'live'
      {where_symbol}
    ORDER BY p.target_date DESC, r.created_at DESC
    LIMIT 1 BY p.symbol, r.model_name
    """
    df = client.query_df(query, parameters=params)
    return df.to_dict(orient="records") if not df.empty else []


def get_model_comparison(
    symbol: str | None = None,
    prediction_type: str = "backtest",
) -> list[dict]:
    """Đọc bảng tổng hợp hiệu năng mô hình từ dbt mart_model_comparison."""
    client = get_client()
    where_symbol = "AND c.symbol = %(symbol)s" if symbol else ""
    params: dict = {"prediction_type": prediction_type}
    if symbol:
        params["symbol"] = symbol.upper()

    query = f"""
    SELECT
        r.model_name,
        toString(c.model_run_id) AS model_run_id,
        c.symbol,
        c.n_predictions,
        toString(c.min_target_date) AS min_target_date,
        toString(c.max_target_date) AS max_target_date,
        round(c.mae, 4) AS mae,
        round(c.rmse, 4) AS rmse,
        round(c.mape * 100, 2) AS mape_pct,
        round(c.r2_price, 4) AS r2_price,
        round(c.return_mae, 6) AS return_mae,
        round(c.return_rmse, 6) AS return_rmse,
        round(c.directional_accuracy * 100, 2) AS directional_accuracy_pct
    FROM stock.mart_model_comparison AS c
    INNER JOIN stock.ml_model_runs AS r
        ON r.model_run_id = c.model_run_id
    WHERE c.prediction_type = %(prediction_type)s
      {where_symbol}
    ORDER BY r.created_at DESC, c.rmse ASC
    LIMIT 1 BY c.symbol, r.model_name
    """
    df = client.query_df(query, parameters=params)
    return df.to_dict(orient="records") if not df.empty else []


def get_backtest_series(symbol: str, model_name: str = "xgboost") -> list[dict]:
    """Trả chuỗi giá thực tế và giá dự báo backtest để vẽ biểu đồ trên Web."""
    client = get_client()
    query = """
    WITH latest_run AS (
        SELECT model_run_id
        FROM stock.ml_model_runs
        WHERE model_name = %(model_name)s
        ORDER BY created_at DESC
        LIMIT 1
    )
    SELECT
        toString(e.target_date) AS target_date,
        round(e.actual_close, 4) AS actual_close,
        round(e.predicted_close, 4) AS predicted_close,
        round(e.actual_return, 6) AS actual_return,
        round(e.predicted_return, 6) AS predicted_return,
        toInt32(e.is_direction_correct) AS is_direction_correct
    FROM stock.mart_prediction_evaluation AS e
    WHERE e.symbol = %(symbol)s
      AND e.prediction_type = 'backtest'
      AND e.model_run_id IN (SELECT model_run_id FROM latest_run)
    ORDER BY e.target_date ASC
    """
    df = client.query_df(
        query,
        parameters={"symbol": symbol.upper(), "model_name": model_name},
    )
    return df.to_dict(orient="records") if not df.empty else []
