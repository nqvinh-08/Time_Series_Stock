from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from business_data.etl.load_raw_stocks import run_stock
from business_data.etl.load_raw_stocks_info import run_stock_info

DBT_PROJECT_DIR = "/opt/airflow/project/stock_dbt"

with DAG(
    dag_id="stock_etl",
    start_date=datetime(2026, 1, 1),
    schedule="@daily", #*/1 * * * * : 1 phuts
    catchup=False,
    # Nếu một task lỗi thì các task còn lại không tự động chạy lại
    default_args={
        "owner": "data_engineer",
        "retries": 2,
    },
    tags=["stock"]
) as dag:
    # Task 1: Lấy và nạp dữ liệu giá cổ phiếu
    stock_task = PythonOperator(
        task_id="load_raw_stocks",
        python_callable=run_stock,
    )

    # Task 2: Lấy và nạp thông tin doanh nghiệp
    stock_info_task = PythonOperator(
        task_id="load_raw_stocks_info",
        python_callable=run_stock_info,
    )
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"""
            dbt run \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"""
            dbt test \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    # Hai task Raw chạy song song
    [stock_task, stock_info_task] >> dbt_run

    # Chạy test sau khi dbt run thành công
    dbt_run >> dbt_test