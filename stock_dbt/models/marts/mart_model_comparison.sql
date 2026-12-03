/*
Bảng: mart_model_comparison
Công dụng: tổng hợp hiệu năng dự báo phiên t+1 theo từng model_run_id, prediction_type và symbol
           (MAE, RMSE, MAPE, R², Directional Accuracy) để so sánh mô hình trên Superset.
Grain: một dòng cho mỗi (model_run_id, prediction_type, symbol).
Đầu vào: mart_prediction_evaluation.
*/

{{ config(
    materialized='table',
    engine='MergeTree()',
    order_by='(model_run_id, prediction_type, symbol)'
) }}

select
    model_run_id,
    prediction_type,
    symbol,
    count() as n_predictions,
    min(target_date) as min_target_date,
    max(target_date) as max_target_date,
    avg(abs_error) as mae,
    sqrt(avg(squared_error)) as rmse,
    avg(abs_pct_error) as mape,
    1 - avg(squared_error) / nullIf(varPop(actual_close), 0) as r2_price,
    avg(abs_return_error) as return_mae,
    sqrt(avg(squared_return_error)) as return_rmse,
    1 - avg(squared_return_error) / nullIf(varPop(actual_return), 0) as r2_return,
    avg(toFloat64(is_direction_correct)) as directional_accuracy,
    now64(3) as computed_at
from {{ ref('mart_prediction_evaluation') }}
group by
    model_run_id,
    prediction_type,
    symbol
