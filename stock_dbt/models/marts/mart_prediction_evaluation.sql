/*
View: mart_prediction_evaluation
Công dụng: so dự đoán với thực tế, tính sai số giá, sai số lợi suất và đúng/sai hướng cho từng dự đoán.
           Dùng để theo dõi MAE, RMSE, MAPE, R², Directional Accuracy trên Superset
           và làm đầu vào cho mart_model_comparison.
Grain: một dòng cho mỗi (symbol, target_date, model_run_id, prediction_type)
       đã có giá thực tế.
Đầu vào: source ml.mart_stock_predictions, int_stock_returns.
*/

{{ config(materialized='view') }}

select
    p.model_run_id as model_run_id,
    p.symbol as symbol,
    p.as_of_date as as_of_date,
    p.target_date as target_date,
    p.prediction_type as prediction_type,
    p.base_close as base_close,
    p.predicted_return as predicted_return,
    assumeNotNull(r.return_1d) as actual_return,
    p.predicted_close as predicted_close,
    -- quy giá thực tế về cùng mặt bằng với base_close lúc dự đoán
    p.base_close * (1 + assumeNotNull(r.return_1d)) as actual_close,
    abs(predicted_close - actual_close) as abs_error,
    pow(predicted_close - actual_close, 2) as squared_error,
    abs_error / nullIf(actual_close, 0) as abs_pct_error,
    abs(p.predicted_return - actual_return) as abs_return_error,
    pow(p.predicted_return - actual_return, 2) as squared_return_error,
    sign(p.predicted_return) = sign(actual_return) as is_direction_correct
from {{ source('ml', 'mart_stock_predictions') }} as p final
inner join {{ ref('int_stock_returns') }} as r
    on r.symbol = p.symbol
    and r.date = p.target_date
    -- loại trường hợp thiếu phiên giữa as_of_date và target_date
    and r.prev_date = p.as_of_date
where r.return_1d is not null
