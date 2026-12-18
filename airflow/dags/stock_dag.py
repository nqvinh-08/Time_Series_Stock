import pendulum
from datetime import datetime
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.operators.trigger_dagrun import TriggerDagRunOperator
from business_data.etl.load_raw_stocks import run_stock
from business_data.etl.load_raw_stocks_info import run_stock_info

DBT_PROJECT_DIR = "/opt/airflow/project/stock_dbt"

with DAG(
    dag_id="stock_etl",
    start_date=pendulum.datetime(
        2026, 1, 1,
        tz="America/New_York"
    ),
    schedule="0 17 * * 1-5", #17:00 New York, từ thứ 2 đến thứ 6.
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

    dbt_seed = BashOperator(
        task_id="dbt_seed",
        bash_command=f"""
            dbt seed \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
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

    trigger_forecast = TriggerDagRunOperator(
        task_id="trigger_forecast_dag",
        trigger_dag_id="stock_forecast_t1",
        wait_for_completion=False,
    )

    stock_task >> dbt_seed >> dbt_run >> dbt_test >> trigger_forecast


with DAG(
    dag_id="stock_info",
    start_date=pendulum.datetime(
        2026, 1, 1,
        tz="America/New_York"
    ),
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
            --select stg_stocks_info dim_stock_info mart_stock_daily \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    dbt_test_info = BashOperator(
        task_id="dbt_test",
        bash_command=f"""
            dbt test \
            --select stg_stocks_info dim_stock_info mart_stock_daily \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    stock_info_task >> dbt_run_info >> dbt_test_info
