from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator

DBT_PROJECT_DIR = "/opt/airflow/project/stock_dbt"


def _run_forecasting(model_names=None, **_context):
    from business_data.forecasting.pipeline import run_forecasting_pipeline

    return run_forecasting_pipeline(model_names=model_names)


with DAG(
    dag_id="stock_forecast_t1",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    default_args={
        "owner": "ml_engineer",
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
        "execution_timeout": timedelta(minutes=20),
    },
    tags=["stock", "forecasting"],
) as forecast_dag:
    train_and_predict = PythonOperator(
        task_id="run_forecasting_models",
        python_callable=_run_forecasting,
        op_kwargs={
            "model_names": ["baseline_zero", "arima", "xgboost", "rnn", "lstm"],
        },
    )

    dbt_refresh_eval = BashOperator(
        task_id="dbt_refresh_evaluation",
        bash_command=f"""
            dbt run \
            --select mart_prediction_evaluation mart_model_comparison \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    dbt_test_eval = BashOperator(
        task_id="dbt_test_evaluation",
        bash_command=f"""
            dbt test \
            --select mart_prediction_evaluation mart_model_comparison \
            --project-dir {DBT_PROJECT_DIR} \
            --profiles-dir {DBT_PROJECT_DIR}
        """,
    )

    train_and_predict >> dbt_refresh_eval >> dbt_test_eval