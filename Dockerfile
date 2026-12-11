FROM apache/airflow:2.10.3-python3.11

COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir --upgrade-strategy only-if-needed -r /requirements.txt \
        --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.3/constraints-3.11.txt" \
    && pip install --no-cache-dir --no-deps --force-reinstall "sqlalchemy==1.4.54"

RUN python -m venv /home/airflow/dbt_venv \
    && /home/airflow/dbt_venv/bin/pip install --no-cache-dir dbt-core==1.9.4 dbt-postgres==1.9.0

