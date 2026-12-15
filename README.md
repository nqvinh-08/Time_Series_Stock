# Stock Forecasting T+1

Hệ thống thu thập dữ liệu chứng khoán, xây dựng Data Warehouse bằng ClickHouse + dbt, huấn luyện & backtest các mô hình dự báo lợi suất phiên kế tiếp (**Baseline, ARIMA, XGBoost, Random Forest, RNN, LSTM**), điều phối qua Apache Airflow và trực quan hóa trên FastAPI Web Dashboard.

---

## Project Structure

```text
stock_forecasting/
├── .env.example
├── .dockerignore
├── .gitignore
├── README.md
├── requirements.txt
├── docker-compose.yml                    # ClickHouse, Postgres, API, Web App, Airflow
├── dockerfile.base / api / app / airflow
├── sql/
│   ├── create_table.sql                  # raw_stocks, raw_stocks_info, users
│   ├── create_view.sql                   # v_latest_stock_prices
│   ├── mart_stock_predictions.sql        # Bảng kết quả dự báo backtest & live
│   └── ml_model_runs.sql                 # Metadata ánh xạ model_run_id -> tên mô hình
├── stock_dbt/
│   ├── dbt_project.yml & profiles.yml
│   ├── macros/ema.sql
│   ├── seeds/dim_trading_calendars.csv
│   └── models/
│       ├── sources.yml
│       ├── staging/                      # stg_stocks.sql, stg_stocks_info.sql
│       ├── intermediate/                 # dim_stock_info, int_stock_returns, int_stock_indicators, int_stock_features
│       └── marts/                        # _ml_sources.yml, mart_stock_daily, mart_stock_features, mart_prediction_evaluation, mart_model_comparison
├── business_data/
│   ├── config_db/database_clickhouse.py  # Kết nối ClickHouse dùng biến CH_*
│   ├── etl/                              # load_raw_stocks.py, load_raw_stocks_info.py, pipeline.py
│   ├── schemas/                          # user.py, stock.py, forecast.py
│   ├── services/                         # auth_service.py, stock_service.py, forecast_service.py
│   └── forecasting/
│       ├── config.py                     # 14 đặc trưng chuẩn, cấu hình walk-forward & PyTorch
│       ├── dataset.py                    # Đọc ClickHouse mart_stock_features, build_sequences 3D
│       ├── features.py                   # Bộ tạo 14 chỉ báo kỹ thuật cục bộ cho test offline
│       ├── split.py                      # Chia tập theo thời gian & expanding-window walk-forward
│       ├── repository.py                 # Ghi ml_model_runs & mart_stock_predictions vào ClickHouse
│       ├── pipeline.py                   # Pipeline chạy Baseline, ARIMA, XGBoost, RNN, LSTM & lưu artifact
│       ├── models/                       # baseline.py, statistical.py, ml_models.py, dl_models.py, train_models.py
│       ├── evaluation/                   # metrics.py, backtest.py
│       └── inference/predict.py          # CLI tra cứu dự báo live T+1
├── airflow/dags/
│   ├── stock_dag.py                      # DAG stock_etl (lịch Mon-Fri) & stock_info (@weekly)
│   └── forecast_dag.py                   # DAG stock_forecast_t1 (huấn luyện -> dbt eval -> dbt test)
├── api/
│   ├── main_api.py
│   ├── requirements.txt
│   └── router/
│       ├── stock_router.py               # /register, /login, /oauth-login, /stocks, /symbols
│       └── forecast_router.py            # /forecasts/live, /comparison, /backtest/{symbol}, /run
├── app/
│   ├── main_app.py
│   ├── requirements.txt
│   ├── router/stock_router.py            # Giao diện Web + Proxy bảo vệ bằng cookie JWT
│   ├── views/                            # index.html (Dashboard Chart.js), login.html, register.html
│   └── static/                           # style.css, script.js
├── tests/
│   ├── unit/                             # test_config_and_consistency.py, test_split_and_metrics.py, test_models_offline.py
│   └── integration/test_api_smoke.py
└── docs/                                 # data-dictionary.md, modeling.md, evaluation.md
```

### Giải thích thư mục chính

| Thư mục / File | Nội dung chính |
|---|---|
| `api/` | Backend FastAPI cung cấp REST API (xác thực JWT, lịch sử cổ phiếu, dự báo T+1 và kích hoạt pipeline). |
| `app/` | Giao diện Web FastAPI (Jinja2 HTML + Chart.js) và các route `/proxy/*` đọc JWT từ HttpOnly cookie. |
| `business_data/` | Tầng nghiệp vụ trung tâm: kết nối ClickHouse, ETL `yfinance`, schema Pydantic, services và module forecasting. |
| `airflow/dags/` | DAG `stock_etl`, `stock_info` và `stock_forecast_t1` điều phối ETL → dbt → Forecasting → Evaluation. |
| `stock_dbt/` | Project dbt chuyển dữ liệu ClickHouse qua 3 tầng `staging` → `intermediate` → `marts`. |
| `sql/` | Script DDL khởi tạo database `stock`, bảng `raw_*`, `users`, `ml_model_runs`, `mart_stock_predictions` và view. |
| `artifacts/models/` | Tự động sinh khi chạy pipeline forecasting (`.joblib` cho ML/ARIMA/Baseline, `.pt` cho RNN/LSTM). |
| `tests/` | Unit test (consistency, split, metrics, offline models) và integration smoke test cho API. |
| `docs/` | Tài liệu data dictionary, chiến lược modeling và phương pháp đánh giá. |

### Danh mục bảng và view

Các relation dưới đây được lưu trong database ClickHouse `stock`, trừ khi ghi chú khác. `Grain` mô tả một dòng dữ liệu đại diện cho điều gì; staging là view, các model intermediate/mart được dbt materialize theo cấu hình trong project.

| Tầng | Bảng / view | Grain | Tác dụng |
|---|---|---|---|
| RAW | `raw_stocks` | Một mã cổ phiếu / ngày giao dịch | Lưu giá OHLCV thô được ETL lấy từ nguồn dữ liệu; đầu vào cho staging giá. |
| RAW | `raw_stocks_info` | Một phiên bản thông tin / mã cổ phiếu | Lưu tên công ty, sector, industry, sàn, quốc gia và thông tin doanh nghiệp khác; đầu vào cho dimension thông tin. |
| Auth | `users` | Một tài khoản / username | Lưu thông tin xác thực người dùng, gồm password hash hoặc Google ID để API đăng nhập. |
| Forecasting | `ml_model_runs` | Một lần chạy / `model_run_id` | Lưu tên mô hình, phiên bản feature và hyperparameters để tra cứu nguồn gốc của dự báo. |
| Forecasting | `mart_stock_predictions` | Một dự báo / mã, ngày đích, lần chạy và loại dự báo | Lưu lợi suất và giá đóng cửa dự báo do Python pipeline tạo; gồm dự báo `backtest` và `live`. |
| View | `v_latest_stock_prices` | Một mã cổ phiếu | Trả về bản ghi giá mới nhất của mỗi mã từ `raw_stocks`, tiện cho truy vấn nhanh giá gần nhất. |
| Staging | `stg_stocks` | Một mã / ngày giao dịch | Chuẩn hóa mã, kiểu giá và volume từ `raw_stocks`, đồng thời giữ thời điểm nạp và xử lý. |
| Staging | `stg_stocks_info` | Một bản ghi nguồn / mã cổ phiếu | Chuẩn hóa metadata doanh nghiệp và xử lý các trường nguồn bị thiếu. |
| Seed | `dim_trading_calendars` | Một ngày lịch | Cung cấp cờ ngày giao dịch, số thứ tự phiên, ngày giao dịch trước/sau để xác định đúng return và target T+1. |
| Intermediate | `dim_stock_info` | Một mã cổ phiếu | Chọn và lưu phiên bản thông tin doanh nghiệp mới nhất cho mỗi mã. |
| Intermediate | `int_stock_returns` | Một mã / ngày giao dịch | Tính lợi suất 1, 5, 20 phiên và log-return; kiểm tra lịch để không coi khoảng thiếu phiên là lợi suất một phiên. |
| Intermediate | `int_stock_indicators` | Một mã / ngày giao dịch | Tính các chỉ báo kỹ thuật như MA/EMA, RSI, MACD, Bollinger Bands, volatility và trung bình volume. |
| Intermediate | `int_stock_features` | Một mã / ngày / phiên bản feature | Tập hợp các feature tại thời điểm đóng cửa phiên `t`, gồm return lag và tỷ lệ so với chỉ báo; không chứa nhãn tương lai. |
| Mart | `mart_stock_daily` | Một mã / ngày giao dịch | Bảng phẳng kết hợp giá, return, chỉ báo và thông tin doanh nghiệp để phục vụ dashboard/truy vấn phân tích. |
| Mart | `mart_stock_features` | Một mã / ngày / phiên bản feature | Dataset huấn luyện và inference, bổ sung ngày đích và `target_return_t1`; dòng chưa có target được giữ cho dự báo live. |
| Mart (view) | `mart_prediction_evaluation` | Một dự báo đã có kết quả thực tế | Đối chiếu dự báo với return thực tế, tạo sai số giá/lợi suất và cờ dự báo đúng hướng; bỏ qua khoảng thiếu phiên. |
| Mart | `mart_model_comparison` | Một lần chạy / loại dự báo / mã cổ phiếu | Tổng hợp số lượng dự báo và metric MAE, RMSE, MAPE, R², directional accuracy để so sánh mô hình. |

---

## Workflow khi chạy dự án

### Sơ đồ kiến trúc & luồng dữ liệu

```mermaid
flowchart LR
    U[Người dùng]
    APP[app - FastAPI Web :8000]
    API[api - REST API :8001]
    BUS[business_data - Services & ETL]
    FC[forecasting - Train, Backtest, Predict]
    MODEL[(artifacts/models)]
    CH[(ClickHouse :8123)]
    DBT[stock_dbt - staging → intermediate → marts]
    AF[Apache Airflow :8090]
    YF[yfinance]

    U -->|HTTP + Cookie JWT| APP
    APP -->|Proxy + Bearer JWT| API
    API --> BUS
    AF -->|Lịch ETL định kỳ| YF
    YF -->|OHLCV & Info| BUS
    BUS -->|Insert raw| CH
    AF -->|dbt seed / run / test| DBT
    DBT -->|Transform tables| CH
    CH -->|mart_stock_features| FC
    FC -->|Walk-forward & Live T+1| CH
    FC -->|Lưu .joblib / .pt| MODEL
    CH -->|Stocks & Forecasts| BUS
    BUS -->|JSON| API
```

### Chi tiết từng bước trong Workflow vận hành

Khi toàn bộ hệ thống được khởi chạy, dữ liệu và yêu cầu của người dùng đi qua **4 giai đoạn** tuần tự như sau:

#### Giai đoạn 1: Khởi tạo hạ tầng & Database
1. Container `clickhouse` khởi động và tự động thực thi các file trong `sql/` (được mount vào `/docker-entrypoint-initdb.d`) theo thứ tự:
   - `create_table.sql`: Tạo database `stock` và các bảng `raw_stocks`, `raw_stocks_info`, `users`.
   - `create_view.sql`: Tạo view `v_latest_stock_prices`.
   - `mart_stock_predictions.sql` & `ml_model_runs.sql`: Tạo bảng lưu metadata run và kết quả dự báo `backtest` / `live`.
2. Container `airflow-db` (PostgreSQL 17) khởi động; `airflow-init` migrate metadata DB của Airflow và tạo user Admin.
3. `airflow-webserver`, `airflow-scheduler`, `api`, và `app` khởi động và sẵn sàng nhận lịch / HTTP request.

#### Giai đoạn 2: Thu thập dữ liệu (ETL) & Biến đổi Data Warehouse (`Airflow` + `dbt`)
1. **DAG `stock_info`** (`@weekly`):
   - `load_raw_stocks_info`: Lấy thông tin doanh nghiệp (`AAPL`, `MSFT`, `NVDA`) từ `yfinance` nạp vào `stock.raw_stocks_info`.
   - `dbt run --select stg_stocks_info dim_stock_info mart_stock_daily` & `dbt test`.
2. **DAG `stock_etl`** (`30 21 * * 1-5` UTC — sau giờ đóng cửa thị trường Mỹ):
   - `load_raw_stocks`: Tải giá OHLCV 5 năm gần nhất từ `yfinance`, lọc các ngày chưa có trong `stock.raw_stocks` và insert phần dữ liệu mới.
   - `dbt_seed`: Nạp lịch giao dịch `dim_trading_calendars.csv` vào ClickHouse.
   - `dbt_run`: Xây dựng lần lượt `stg_stocks` → `int_stock_returns` → `int_stock_indicators` → `int_stock_features` → `mart_stock_daily` & `mart_stock_features` (gắn `target_return_t1` là lợi suất phiên $t+1$, giữ dòng phiên mới nhất với `target_return_t1 = NULL` để suy luận live).
   - `dbt_test`: Kiểm tra chất lượng dữ liệu (`not_null`, `unique`).
   - `trigger_forecast_dag`: Tự động kích hoạt DAG `stock_forecast_t1`.

#### Giai đoạn 3: Huấn luyện, Walk-Forward Backtest & Dự báo T+1 (`Airflow` / `API`)
1. **DAG `stock_forecast_t1`** (được `stock_etl` kích hoạt tự động, hoặc chạy thủ công qua Airflow / nút **Chạy dự báo T+1** trên Web / CLI `python -m business_data.forecasting.pipeline`):
   - `run_forecasting_models`: Đọc dữ liệu từ `stock.mart_stock_features` join `stock.int_stock_returns` (lấy `adj_close` làm `base_close`).
   - Tách `train_df` (`target_return_t1 IS NOT NULL`) và `live_df` (phiên mới nhất có `target_return_t1 IS NULL`).
   - Chạy **Walk-Forward Expanding Window** (`WF_MIN_TRAIN_SIZE=180`, `WF_STEP_SIZE=20`, `WF_MAX_FOLDS=6`) cho 5 mô hình mặc định (`baseline_zero`, `arima`, `xgboost`, `rnn`, `lstm`), rồi huấn luyện trên toàn bộ `train_df` để suy luận giá phiên $t+1$:
     $$\widehat{\text{Close}}_{t+1} = \text{Close}_t \times (1 + \hat{r}_{t+1})$$
   - Ghi toàn bộ bản ghi `backtest` và `live` vào `stock.mart_stock_predictions`, ghi `model_run_id` vào `stock.ml_model_runs`, và lưu model artifact vào `artifacts/models/`.
2. `dbt_refresh_evaluation` & `dbt_test_evaluation`:
   - Chạy `dbt run --select mart_prediction_evaluation mart_model_comparison` để đối chiếu dự báo với thực tế và tổng hợp các chỉ số **MAE, RMSE, MAPE, R², Directional Accuracy**.

#### Giai đoạn 4: Phục vụ API & Dashboard người dùng (`api` + `app`)
1. Người dùng truy cập `http://localhost:8000` → nếu chưa có cookie `access_token` sẽ được chuyển sang `/login` (hoặc `/register` / `/login/google`).
2. `app` gọi sang `api` (`/register`, `/login`, `/oauth-login`) → `api` xác thực mật khẩu Argon2 hoặc Google ID với `stock.users` trên ClickHouse và trả về JWT HS256 → `app` lưu JWT vào `HttpOnly` cookie.
3. Khi mở Dashboard (`/`), JavaScript gọi các endpoint `/proxy/*` trên `app`; `app` gắn header `Authorization: Bearer <token>` chuyển tiếp sang `api`:
   - `/symbols`: Lấy danh sách mã cổ phiếu.
   - `/stocks`: Lấy lịch sử giá theo mã và khoảng ngày để vẽ biểu đồ đường.
   - `/forecasts/live`: Hiển thị thẻ giá dự báo phiên T+1 của từng mô hình.
   - `/forecasts/backtest/{symbol}`: Vẽ biểu đồ so sánh giá thực tế và giá dự báo backtest.
   - `/forecasts/comparison`: Hiển thị bảng xếp hạng MAE, RMSE, MAPE, R², Directional Accuracy.
   - `/forecasts/run`: Kích hoạt chạy lại pipeline forecasting ở chế độ nền (`BackgroundTasks`).

---

## Hướng dẫn Build và Chạy dự án

### Bước 1: Clone repo và cấu hình biến môi trường

```bash
git clone https://github.com/nqvinh-08/stockPY.git
cd stockPY
cp .env.example .env
```

Mở file `.env` và điền đầy đủ giá trị thực tế:
- **ClickHouse**: `CH_HOST` (dùng `clickhouse` trong Docker hoặc `localhost` khi chạy local), `CH_PORT=8123`, `CH_USER`, `CH_PASSWORD`, `CH_DATABASE=stock`.
- **Auth & API**: `API_URL` (`http://api:8000` trong Docker hoặc `http://localhost:8001` khi chạy local), `JWT_SECRET` (chuỗi bí mật ngẫu nhiên dài), `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback`.
- **Airflow & Postgres**: `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `AIRFLOW_DB_PASSWORD`, `AIRFLOW_DB_CONN`, `AIRFLOW_SECRET_KEY`, `AIRFLOW_ADMIN_*`.

---

### Cách A: Build và Chạy toàn bộ bằng Docker (Khuyên dùng)

#### 1. Build Base Image dùng chung
`dockerfile.api` và `dockerfile.app` kế thừa từ `stock-python-base`, cần build image nền này trước:

```bash
docker build -f dockerfile.base -t stock-python-base .
```

#### 2. Build và khởi chạy toàn bộ các service
```bash
docker compose up -d --build
```

Lệnh này sẽ lần lượt dựng và khởi chạy: `clickhouse`, `airflow-db`, `airflow-init`, `airflow-webserver`, `airflow-scheduler`, `api` và `app`.

#### 3. Kiểm tra các container đã sẵn sàng
```bash
docker compose ps
curl http://localhost:8001/health
```
Kết quả kỳ vọng từ API `/health`: `{"status":"ok"}`.

#### 4. Chạy pipeline dữ liệu & dự báo lần đầu
Bạn có thể chọn **1 trong 2 cách**:
- **Qua Airflow UI (`http://localhost:8090`)**:
  1. Đăng nhập bằng `AIRFLOW_ADMIN_USERNAME` / `AIRFLOW_ADMIN_PASSWORD` trong `.env`.
  2. Bật (Unpause) và Trigger DAG `stock_info` (lấy thông tin công ty).
  3. Bật và Trigger DAG `stock_etl` (lấy giá 5 năm từ `yfinance` → `dbt seed` → `dbt run` → `dbt test` → tự động trigger `stock_forecast_t1`).
- **Hoặc chạy trực tiếp bằng lệnh trong container `airflow-scheduler`**:
  ```bash
  docker compose exec airflow-scheduler python -m business_data.etl.pipeline
  docker compose exec airflow-scheduler dbt seed --project-dir /opt/airflow/project/stock_dbt --profiles-dir /opt/airflow/project/stock_dbt
  docker compose exec airflow-scheduler dbt run --project-dir /opt/airflow/project/stock_dbt --profiles-dir /opt/airflow/project/stock_dbt
  docker compose exec airflow-scheduler dbt test --project-dir /opt/airflow/project/stock_dbt --profiles-dir /opt/airflow/project/stock_dbt
  docker compose exec airflow-scheduler python -m business_data.forecasting.pipeline
  docker compose exec airflow-scheduler dbt run --select mart_prediction_evaluation mart_model_comparison --project-dir /opt/airflow/project/stock_dbt --profiles-dir /opt/airflow/project/stock_dbt
  ```

#### 5. Sử dụng Web Dashboard
1. Mở trình duyệt truy cập `http://localhost:8000`.
2. Chuyển sang `/register` để tạo tài khoản mới, sau đó đăng nhập tại `/login`.
3. Chọn mã cổ phiếu (`AAPL`, `MSFT`, `NVDA`), chọn mô hình backtest và xem giá dự báo T+1.

#### 6. Dừng hệ thống
```bash
docker compose down          # Dừng container, giữ lại volume dữ liệu ClickHouse & Postgres
# docker compose down -v     # Dừng và xóa toàn bộ volume dữ liệu nếu muốn reset sạch
```

---

### Cách B: Build và Chạy Local (Phát triển không qua Docker cho App/API)

#### 1. Tạo Virtual Environment và cài đặt thư viện
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

#### 2. Khởi chạy ClickHouse và tạo bảng
Nếu dùng ClickHouse qua Docker (đã tự chạy init scripts trong `sql/`):
```bash
docker compose up -d clickhouse
```
Trong `.env` khi chạy local, đặt `CH_HOST=localhost` và `API_URL=http://localhost:8001`.

#### 3. Chạy ETL, dbt và Forecasting pipeline
```bash
python -m business_data.etl.pipeline
dbt seed --project-dir stock_dbt --profiles-dir stock_dbt
dbt run --project-dir stock_dbt --profiles-dir stock_dbt
dbt test --project-dir stock_dbt --profiles-dir stock_dbt
python -m business_data.forecasting.pipeline
dbt run --select mart_prediction_evaluation mart_model_comparison --project-dir stock_dbt --profiles-dir stock_dbt
```

*(Tùy chọn) Tra cứu nhanh dự báo T+1 qua CLI:*
```bash
python -m business_data.forecasting.inference.predict --symbol AAPL
```

#### 4. Khởi động Backend API và Web App
Mở 2 terminal (đều đã `source venv/bin/activate` tại thư mục gốc repo):
- **Terminal 1 (Backend API — cổng 8001)**:
  ```bash
  uvicorn api.main_api:app --host 0.0.0.0 --port 8001 --reload
  ```
- **Terminal 2 (Web App — cổng 8000)**:
  ```bash
  uvicorn app.main_app:app --host 0.0.0.0 --port 8000 --reload
  ```

---

### Chạy kiểm thử (Tests)

```bash
# Chạy với pytest (khi đã cài đầy đủ requirements.txt)
pytest -v

# Hoặc dùng unittest chuẩn của Python
python3 -B -m unittest discover -s tests -v
```

---

### Cổng truy cập các dịch vụ (Endpoints)

| Dịch vụ | URL | Ghi chú |
|---|---|---|
| **Web App Dashboard** | `http://localhost:8000` | Giao diện đăng nhập & biểu đồ dự báo |
| **Backend REST API (Swagger)** | `http://localhost:8001/docs` | Tài liệu API tương tác & endpoint `/health` |
| **Apache Airflow UI** | `http://localhost:8090` | Quản lý & theo dõi DAG ETL / Forecasting |
| **ClickHouse HTTP** | `http://localhost:8123` | Cổng truy vấn HTTP của Data Warehouse |
