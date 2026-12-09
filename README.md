## Project description

    Du an thuc hanh quan ly dlieu stock lam bang python:
    - CRUD API
    - system(docker)
    - auth (JWT)
    - ETL
    - data analysis(find: fromdate --> todate)
    - airflow
    - superset
    
## Tech Stack

    - Backend: Python(FastAPI)
    - Database: ClickHouse
    - Container: Docker, Docker Compose
    - Frontend: HTML, JS
    - Authentication: JWT(cookie)
    - Data Visualization : Apache Superset
    - Orchestration : Apache Airflow

## Project Structure

```
    stock_forecasting/
    ├── .env.example
    ├── .gitignore
    ├── README.md
    ├── requirements.txt
    ├── docker-compose.yml                # ClickHouse, Postgres, API, Web App, Airflow
    ├── dockerfile.base / api / app / airflow
    ├── sql/
    │   ├── create_table.sql              # raw_stocks, raw_stocks_info, users
    │   ├── create_view.sql               # v_latest_stock_prices
    │   ├── mart_stock_predictions.sql    # Bảng kết quả dự báo backtest & live
    │   └── ml_model_runs.sql             # Bảng metadata ánh xạ model_run_id -> tên mô hình
    ├── stock_dbt/
    │   ├── dbt_project.yml & profiles.yml
    │   └── models/
    │       ├── sources.yml
    │       ├── staging/                  # stg_stocks.sql, stg_stock_info.sql
    │       ├── intermediate/             # dim_stock_info, dim_trading_calendars, int_stock_returns, int_stock_features
    │       └── marts/                    # _ml_sources.yml, mart_stock_features, mart_prediction_evaluation,...
    ├── business_data/
    │   ├── config_db/database_clickhouse.py
    │   ├── etl/                          # load_raw_stocks.py, load_raw_stocks_info.py, pipeline.py
    │   ├── schemas/                      # user.py, forecast.py
    │   ├── services/                     # stock_service.py (Argon2 + ClickHouse), forecast_service.py
    │   ├── untils/batch_insert.py
    │   └── forecasting/
    │       ├── config.py                 # 14 đặc trưng chuẩn, cấu hình walk-forward & PyTorch
    │       ├── dataset.py                # Đọc ClickHouse mart_stock_features, build_sequences 3D
    │       ├── features.py               # Bộ tạo 14 chỉ báo kỹ thuật cục bộ cho test offline
    │       ├── split.py                  # Chia tập theo thời gian & expanding-window walk-forward
    │       ├── repository.py             # Ghi ml_model_runs & mart_stock_predictions vào ClickHouse
    │       ├── pipeline.py               # Pipeline chạy đủ Baseline, ARIMA, XGBoost, RNN, LSTM
    │       ├── models/                   # baseline.py, statistical.py, ml_models.py, dl_models.py, train_models.py
    │       ├── evaluation/               # metrics.py, backtest.py
    │       └── inference/predict.py      # CLI tra cứu dự báo live T+1
    ├── airflow/dags/
    │   ├── stock_dag.py                  # DAG stock_etl (@daily) & stock_info (@weekly)
    │   └── forecast_dag.py               # DAG stock_forecast_t1 (huấn luyện -> dbt eval -> dbt test)
    ├── api/
    │   ├── main_api.py
    │   └── router/
    │       ├── stock_router.py           # /register, /login, /oauth-login, /stocks, /symbols
    │       └── forecast_router.py        # /forecasts/live, /comparison, /backtest/{symbol}, /run
    ├── app/
    │   ├── main_app.py
    │   ├── router/stock_router.py        # Proxy bảo vệ bằng cookie JWT
    │   ├── views/                        # index.html (Dashboard Chart.js), login.html, register.html
    │   └── static/                       # style.css, script.js
    ├── tests/
    │   ├── unit/                         # test_split_and_metrics.py, test_models_offline.py
    │   └── integration/test_api_smoke.py
    └── docs/                             # data-dictionary.md, modeling.md, evaluation.md
```

### Sơ đồ luồng hệ thống

```mermaid
flowchart LR
    U[Người dùng]
    APP[app<br/>FastAPI web]
    API[api<br/>REST API]
    BUS[business_data<br/>service, schema, ETL]
    FC[business_data/forecasting<br/>dataset, feature, train, evaluate]
    MODEL[(Model artifact<br/>dự kiến)]
    CH[(ClickHouse)]
    DBT[stock_dbt<br/>staging → intermediate → marts]
    AF[Apache Airflow<br/>ETL và forecast DAG]
    YF[yfinance]

    U -->|HTTP| APP
    APP -->|Gọi nội bộ| API
    API --> BUS
    AF -->|ETL định kỳ| YF
    YF -->|Giá và thông tin công ty| BUS
    BUS -->|Nạp dữ liệu raw| CH
    AF -->|dbt run/test| DBT
    DBT -->|Tạo staging, intermediate, marts| CH
    CH -->|Dataset T+1| BUS
    BUS --> FC
    FC -->|Walk-forward validation| FC
    FC -->|Lưu model và metric| MODEL
    MODEL -->|Inference T+1| FC
    FC -->|Giá dự báo T+1| CH
    CH -->|Trả dữ liệu và dự báo| BUS
    BUS -->|JSON response| API
    API -->|Response| APP
```

### Giải thích thư mục

| Thư mục/file | Nội dung chính |
|---|---|
| `api/` | Backend FastAPI cung cấp REST API, route được khai báo trong `router/`. |
| `api/router/forecast_router.py` | API dự báo T+1: nhận mã cổ phiếu và ngày dự báo, trả giá dự báo cùng metric/model version. Đây là module dự kiến. |
| `app/` | Giao diện web FastAPI: HTML/Jinja-like views, JavaScript và route điều phối request. |
| `business_data/` | Nằm ở tầng logic trung tâm: kết nối ClickHouse, ETL, model, schema, service và tiện ích. |
| `business_data/etl/` | Lấy dữ liệu cổ phiếu và thông tin công ty bằng `yfinance`, chuẩn hóa rồi nạp vào ClickHouse. |
| `business_data/forecasting/` | Pipeline riêng cho forecasting: tạo target T+1, feature, chia dữ liệu theo thời gian, huấn luyện, backtest và inference. |
| `business_data/forecasting/dataset.py` | Dời giá ngày T thành target T+1 và tránh trộn tương lai vào feature của ngày hiện tại. |
| `business_data/forecasting/features.py` | Tạo lag, lợi suất, rolling mean/std, và các chỉ báo kỹ thuật phục vụ mô hình. |
| `business_data/forecasting/models/` | Baseline, mô hình ML và quy trình huấn luyện/lưu model. |
| `business_data/forecasting/evaluation/` | Walk-forward backtesting và metric đánh giá MAE, RMSE, MAPE, R². |
| `business_data/forecasting/inference/` | Tạo dự báo giá T+1 bằng model hiện hành. |
| `business_data/config_db/` | Cấu hình và tạo kết nối tới database ClickHouse. |
| `business_data/models/` | Định nghĩa model dữ liệu dùng trong ứng dụng. |
| `business_data/schemas/` | Pydantic schema kiểm tra và định dạng dữ liệu API. |
| `business_data/services/` | Chứa logic truy vấn dữ liệu, nghiệp vụ cổ phiếu và forecast service. |
| `business_data/untils/` | Các hàm tiện ích, gồm nạp dữ liệu theo batch. Tên thư mục `untils` được giữ để khớp code hiện tại. |
| `airflow/` | Chứa DAG điều phối ETL và forecast. |
| `airflow/dags/stock_dag.py` | Nạp dữ liệu giá và thông tin công ty, sau đó chạy `dbt run` và `dbt test`. |
| `airflow/dags/forecast_dag.py` | Module dự kiến: cập nhật feature, huấn luyện, chạy backtest và lưu dự báo T+1. |
| `stock_dbt/` | Project dbt tạo staging views, intermediate tables và mart tables cho phân tích/dự báo. |
| `stock_dbt/models/staging/` | Làm sạch và chuẩn hóa dữ liệu raw. |
| `stock_dbt/models/intermediate/` | Tạo feature, chỉ báo kỹ thuật và dữ liệu trung gian. |
| `stock_dbt/models/marts/` | Bảng dữ liệu cuối dùng cho dashboard, đánh giá mô hình và dự báo T+1. |
| `sql/` | Các câu lệnh SQL thủ công để tạo bảng, view và mart dự đoán. |
| `data/raw/` | Lưu dữ liệu nguồn thô và snapshot. |
| `data/processed/` | Dataset đã làm sạch và tạo feature, được sinh trong pipeline dự kiến. |
| `artifacts/` | Model đã huấn luyện, scaler, danh sách feature và metadata/model version. |
| `notebooks/` | Exploratory Data Analysis và thử nghiệm mô hình. |
| `reports/` | Kết quả backtest, confusion/error analysis và biểu đồ đánh giá. |
| `tests/unit/` | Unit test cho feature, target T+1, split theo thời gian và metric. |
| `tests/integration/` | Integration test cho ETL, dbt và forecast API. |
| `docs/` | Tài liệu data dictionary, chiến lược modeling và evaluation. |
| `logs/` | File log chạy ETL/dbt. |
| `docker-compose.yml` | Khởi tạo app, API, ClickHouse, PostgreSQL cho Airflow và các service web/scheduler. |
| `dockerfile.*` | Dockerfile riêng cho base image, frontend, backend và Airflow. |


## Features

    ### 1. CRUD và Authentication
        + Đăng ký, đăng nhập và xác thực JWT bằng cookie
        + CRUD dữ liệu cổ phiếu

    ### 2. ETL và Data Warehouse
        + Tải dữ liệu OHLCV và thông tin công ty bằng yfinance
        + Nạp dữ liệu raw vào ClickHouse
        + Chuẩn hóa bằng dbt staging và tạo feature bằng dbt intermediate

    ### 3. Forecasting giá T+1
        + Tạo target là giá giao dịch ngày kế tiếp
        + Tạo lag, lợi suất, rolling feature và chỉ báo kỹ thuật
        + Chia dữ liệu theo thời gian, không shuffle để tránh nhìn trước tương lai
        + So sánh baseline và mô hình machine learning
        + Walk-forward backtesting và lưu MAE, RMSE, MAPE

    ### 4. Orchestration
        + Airflow điều phối ETL/dbt hàng ngày
        + Forecast DAG huấn luyện lại hoặc sinh dự báo T+1 định kỳ

    ### 5. API và Web
        + FastAPI cung cấp dữ liệu lịch sử và dự báo
        + Giao diện HTML/JavaScript hiển thị giá thực tế và giá dự báo

    ### 6. Docker
        + Chạy đồng bộ app, API, ClickHouse và Airflow bằng Docker Compose

## WorkFlow

```text
yfinance
   ↓
Airflow ETL
   ↓
ClickHouse raw tables
   ↓
dbt staging → intermediate → marts
   ↓
Forecast dataset: feature(X_t) → target(Close_t+1)
   ↓
Time-based split → Baseline/ML training → Walk-forward backtesting
   ↓
Model artifact + evaluation metrics
   ↓
Forecast API T+1
   ↓
FastAPI Web App
```

## Installation

    ### 1. Clone project
            git clone https://github.com/nqvinh-08/stockPY.git
            cd stockPY
    ### 2. Cau hinh env
    ### 3. Cach chay etl
            python3 -m business_data.etl.pipeline


    #### Cach chay bang docker:

        # Build base image (required before building app/api/consumer if using dockerfile.base)
            docker build -f dockerfile.base -t stock-python-base .

        ### 1. Run with Docker
            docker compose up --build
            docker compose up -d --build (chay nen)
        ### 2. Stop with Docker
            docker compose down

    #### Cach chay local:
        ### 1. Install dependencies
            pip install -r requirements.txt
        ### 2. Setup virtual environment
            python3 -m venv venv
            source venv/bin/activate (join venv)
        ### 3. lenh chay:
            uvicorn main_app:app --host 0.0.0.0 --port 8000 
            uvicorn main_api:app --host 0.0.0.0 --port 8000 

            Chay port 8002 :
            uvicorn app.main_app:app --host 0.0.0.0 --port 8002 --reload

    ####Các cổng truy cập dịch vụ (Endpoints):
        Web App Frontend: http://localhost:8000
        Backend API Docs (Swagger): http://localhost:8001/docs
        Apache Airflow UI: http://localhost:8080
        Apache Superset BI: http://localhost:8088

### Lay du lieu stock 
    pip install yfinance pandas
    import yfinance 

### Cai dat dbt
    python -m pip install dbt-core dbt-clickhouse
    dbt init stock_dbt

    