from datetime import datetime
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from business_data.forecasting.pipeline import run_forecasting_pipeline

DBT_PROJECT_DIR = "/opt/airflow/project/stock_dbt"

with DAG(
    dag_id="stock_forecast_t1",
    start_date=datetime(2026, 1, 1),
    schedule="0 18 * * 1-5",
    catchup=False,
    default_args={
        "owner": "ml_engineer",
        "retries": 1,
    },
    tags=["stock", "forecasting"],
) as forecast_dag:
    train_and_predict = PythonOperator(
        task_id="run_forecasting_models",
        python_callable=run_forecasting_pipeline,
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
