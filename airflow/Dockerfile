FROM apache/airflow:2.10.3-python3.12

USER airflow
RUN pip install --no-cache-dir \
    "polars>=1.14.0,<2.0.0" \
    "pandas>=2.2.0,<3.0.0" \
    "pyarrow>=18.0.0,<21.0.0" \
    "clickhouse-connect>=0.8.0,<1.0.0" \
    "fastapi>=0.115.0,<1.0.0" \
    "httpx>=0.27.0,<1.0.0" \
    "pydantic>=2.9.0,<3.0.0" \
    "pydantic-settings>=2.6.0,<3.0.0" \
    "python-dotenv>=1.0.1,<2.0.0"
