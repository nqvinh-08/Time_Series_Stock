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
    schedule="@daily",
    catchup=False,
    default_args={
        "owner": "data_engineer",
        "retries": 2,
    },
    tags=["stock"],
) as stock_etl_dag:
    stock_task = PythonOperator(
        task_id="load_raw_stocks",
        python_callable=run_stock,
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

    stock_task >> dbt_run >> dbt_test


with DAG(
    dag_id="stock_info",
    start_date=datetime(2026, 1, 1),
    schedule="@weekly",
    catchup=False,
    default_args={
        "owner": "data_engineer",
        "retries": 2,
    },
    tags=["stock_info"],
) as stock_info_dag:
    stock_info_task = PythonOperator(
        task_id="load_raw_stocks_info",
        python_callable=run_stock_info,
    )

    dbt_run_info = BashOperator(
        task_id="dbt_run",
        bash_command=f"""
            dbt run \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    dbt_test_info = BashOperator(
        task_id="dbt_test",
        bash_command=f"""
            dbt test \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    stock_info_task >> dbt_run_info >> dbt_test_info
