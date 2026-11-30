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

    project/  
        api/
        │    ├── router/stock_router.py  → định nghĩa API endpoints (/login, /stocks...)
        │    ├── main_api.py                 → khởi động FastAPI, gắn router
        │    └── requirements.txt        # thu vien
        │
        app/
        │    ├── views/                  → HTML templates (Jinja2)
        │    │   ├── login.html
        │    │   ├── register.html
        │    │   └── index.html
        │    ├── static/script.js        → JS chạy trên browser
        │    ├── router/stock_router.py  → nhận request từ browser, gọi sang api
        │    ├── main_app.py                 → khởi động FastAPI, gắn router
        │    └── requirements.txt        # thu vien
        │
        business_data/
        │    ├── config/            # ket noi db
        │    ├── etl/      
        │    │      ├── crawler/     # laydlieu
        │    │      ├── transform/   # lam sach
        │    │      ├── load/        # luu vao db
        │    │      └── pipeline.py  #crawler-->transform-->load
        │    ├── untils/                 
        │    │      └── batch_insert.py
        │    ├── schemas/           
        │    ├── models/            # dinh nghia bang
        │    └── services/          # logic: query db,...
        │
        airflow/
        │    └── dags/                 
        │        └── stock_dag.py
        │
        superset/                    
        │   └── dashboards/          
        │
        ├── data/
        │   ├── raw/                    #du lieu goc
        │   └── dashboard_stock.png     #anh dashboard    
        │
        ├── dockerfile.app/         # cach build app
        ├── dockerfile.api/         # cach build api
        ├── dockerfile.airflow/     # cach build airflow
        ├── docker-compose.yml      # he thong
        └── .env.example/           # bien moi truong


## Features

    ### 1.CRUD API
    ### 2.Authentication(JWT)
        + Register User
        + Login User
        + Tao JWT token
        + Luu vao cookie
        + Het han token
    ### 3.Data Analysis
        + query stock: fromDate --> toDate
    ### 4.Docker System
        + Container he thong
        + chay dong bo API + Database
    ### 5.ETL
        + lay db--> lam sach--> luu vao db
    ### 6.Orchestration & BI Dashboard:
        + Airflow: Điều phối lịch chạy tự động cho luồng ETL theo khung giờ thị trường
        + Apache Superset: Trực quan hóa dữ liệu qua biểu đồ tương tác, theo dõi biến động giá thực tế.
            ![alt text](image.png)

## WorkFlow

    Frontend (FastAPI render Jinja)
            ↓
    Backend API (FastAPI /api)
            ↓
    Business layer (business_data)
            ↓
    ClickHouse / DB --> Superset (Trực quan hóa dữ liệu)
            ↑
           Load
            ↑
        Transform
            ↑
        Crawler
            ↑
        AirFlow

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
    


### REPO TIME SERIES 
    stock/
    ├── api/
    │   ├── router/
    │   │   ├── stock_router.py
    │   │   └── forecast_router.py          # API lấy dự báo
    │   ├── schemas/
    │   │   └── forecast.py                 # Định dạng request/response dự báo
    │   └── main_api.py
    ├── app/
    │   ├── views/
    │   ├── static/
    │   └── main_app.py
    ├── business_data/
    │   ├── config_db/
    │   ├── etl/
    │   │   ├── crawler/
    │   │   ├── clean_data/
    │   │   ├── kafka/
    │   │   ├── store_data/
    │   │   └── pipeline.py
    │   ├── forecasting/
    │   │   ├── dataset.py                  # Tạo dữ liệu theo thứ tự thời gian
    │   │   ├── features.py                 # Lag, lợi suất, rolling features
    │   │   ├── models/
    │   │   │   ├── naive.py                # Mô hình cơ sở
    │   │   │   ├── arima.py
    │   │   │   └── xgboost_model.py
    │   │   ├── training/
    │   │   │   └── train.py
    │   │   ├── evaluation/
    │   │   │   ├── backtest.py             # Walk-forward validation
    │   │   │   └── metrics.py              # MAE, RMSE, MASE...
    │   │   └── inference/
    │   │       └── predict.py
    │   ├── schemas/
    │   ├── services/
    │   │   ├── stock_service.py
    │   │   └── forecast_service.py
    │   └── models/                         # Model dữ liệu/ORM, không phải thuật toán dự báo
    ├── airflow/
    │   └── dags/
    │       ├── stock_dag.py                # ETL hiện tại
    │       └── forecast_dag.py             # Tạo dự báo định kỳ
    ├── data/
    │   ├── raw/                            # Dữ liệu nguồn, bất biến
    │   ├── processed/                      # Dữ liệu sạch/đã chuẩn hóa
    │   └── README.md                       # Mô tả dữ liệu; không commit dữ liệu lớn
    ├── artifacts/                          # Model đã huấn luyện; thường không commit
    ├── notebooks/                          # Khám phá dữ liệu, thử nghiệm
    ├── reports/                            # Kết quả backtest, biểu đồ đánh giá
    ├── sql/
    │   ├── create_table.sql
    │   └── create_view.sql
    ├── tests/
    │   ├── unit/
    │   │   ├── test_features.py
    │   │   └── test_metrics.py
    │   └── integration/
    │       ├── test_etl.py
    │       └── test_forecast_api.py
    ├── docs/
    │   ├── data-dictionary.md
    │   ├── modeling.md
    │   └── evaluation.md
    ├── docker-compose.yml
    └── README.md