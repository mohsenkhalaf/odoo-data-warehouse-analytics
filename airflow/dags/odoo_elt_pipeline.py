from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    "owner": "mohsen_khalaf",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=3),
}

with DAG(
    dag_id="odoo_elt_pipeline",
    default_args=default_args,
    description="Incremental ELT Pipeline from Odoo ERP to PostgreSQL DWH with dbt",
    schedule_interval="@hourly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["odoo", "elt", "dbt", "dwh"],
) as dag:

    extract_and_load_bronze = BashOperator(
        task_id="extract_and_load_bronze",
        bash_command="python /opt/airflow/ingestion/odoo_extractor.py",
    )

    dbt_run_models = BashOperator(
        task_id="dbt_run_models",
        bash_command="cd /opt/airflow/dbt_odoo_warehouse && /home/airflow/dbt_venv/bin/dbt run --profiles-dir .",
    )

    dbt_test_quality = BashOperator(
        task_id="dbt_test_quality",
        bash_command="cd /opt/airflow/dbt_odoo_warehouse && /home/airflow/dbt_venv/bin/dbt test --profiles-dir .",
    )

    extract_and_load_bronze >> dbt_run_models >> dbt_test_quality
