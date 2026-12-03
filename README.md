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

> Cấu trúc mục tiêu của dự án dự báo giá cổ phiếu ngày T+1. Các mục ghi `[dự kiến]` chưa có trong mã nguồn hiện tại.

```text
stock_forecasting/
├── api/                         # Backend REST API FastAPI
│   ├── main_api.py              # Tạo app và đăng ký router
│   └── router/
│       ├── stock_router.py      # CRUD cổ phiếu và dữ liệu người dùng
│       └── forecast_router.py   # [Dự kiến] Endpoint dự báo T+1
├── app/                         # Web frontend FastAPI
│   ├── main_app.py              # Tạo app web và đăng ký route
│   ├── router/
│   │   └── stock_router.py      # Route render trang và gọi API
│   ├── views/
│   │   ├── index.html           # Trang dashboard chính
│   │   ├── login.html           # Trang đăng nhập
│   │   └── register.html        # Trang đăng ký
│   └── static/
│       └── script.js            # JavaScript phía trình duyệt
├── business_data/               # Tầng dữ liệu và logic nghiệp vụ
│   ├── config_db/
│   │   └── database_clickhouse.py
│   ├── etl/
│   │   ├── load_raw_stocks.py   # Tải dữ liệu OHLCV cổ phiếu
│   │   └── load_raw_stocks_info.py
│   ├── forecasting/             # [Dự kiến] Pipeline dự báo T+1
│   │   ├── dataset.py           # Tạo cặp feature và target T+1
│   │   ├── features.py          # Lag, return, rolling và chỉ báo kỹ thuật
│   │   ├── split.py             # Chia train/validation/test theo thời gian
│   │   ├── models/
│   │   │   ├── baseline.py      # Baseline: Last Value, Moving Average
│   │   │   ├── ml_models.py     # Random Forest, XGBoost hoặc LightGBM
│   │   │   └── train_models.py  # Huấn luyện và lưu model
│   │   ├── evaluation/
│   │   │   ├── backtest.py      # Walk-forward validation
│   │   │   └── metrics.py       # MAE, RMSE, MAPE, R²
│   │   └── inference/
│   │       └── predict.py       # Dự báo giá T+1
│   ├── models/                  # Model dữ liệu người dùng/cổ phiếu
│   ├── schemas/                 # Schema Pydantic và forecast response
│   ├── services/                # Query, nghiệp vụ và forecast service
│   └── untils/
│       └── batch_insert.py      # Hàm hỗ trợ nạp dữ liệu theo batch
├── airflow/
│   └── dags/
│       ├── stock_dag.py         # Điều phối ETL và chạy dbt
│       └── forecast_dag.py      # [Dự kiến] Huấn luyện, đánh giá và dự báo
├── stock_dbt/                   # Project dbt transform data trong ClickHouse
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── models/
│   │   ├── sources.yml
│   │   ├── staging/             # Chuẩn hóa dữ liệu raw
│   │   ├── intermediate/        # Tạo feature và chỉ báo trung gian
│   │   └── marts/               # Dataset phục vụ dashboard và forecasting
│   ├── macros/
│   ├── tests/
│   ├── seeds/
│   └── target/                  # Artifact sinh ra khi chạy dbt
├── sql/
│   ├── create_table.sql         # Định nghĩa bảng gốc
│   ├── create_view.sql          # Định nghĩa view
│   └── mart_stock_predictions.sql
├── data/
│   ├── raw/                     # Dữ liệu nguồn bất biến
│   └── processed/               # [Dự kiến] Dataset đã làm sạch và tạo feature
├── artifacts/                   # [Dự kiến] Model, scaler và metadata đã huấn luyện
├── notebooks/                   # [Dự kiến] EDA và thử nghiệm mô hình
├── reports/                     # [Dự kiến] Backtest, biểu đồ và kết quả đánh giá
├── tests/
│   ├── unit/                    # [Dự kiến] Test feature và metrics
│   └── integration/             # [Dự kiến] Test ETL và forecast API
├── docs/
│   ├── data-dictionary.md       # [Dự kiến] Mô tả dữ liệu
│   ├── modeling.md              # [Dự kiến] Target, feature và chiến lược train
│   └── evaluation.md            # [Dự kiến] Walk-forward và tiêu chí đánh giá
├── logs/                        # Log ETL và dbt
├── docker-compose.yml           # Khởi tạo toàn bộ hệ thống
├── dockerfile.base              # Base image Python
├── dockerfile.app               # Build frontend FastAPI
├── dockerfile.api               # Build backend FastAPI
├── dockerfile.airflow           # Build Airflow
└── requirements.txt             # Dependencies Python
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

    