# Airflow

Apache Airflow Docker Compose configuration and daily pipeline DAG for CogniStream.

## Services (defined in `docker-compose.yml`)
- `postgres`: Metadata backend for Airflow `LocalExecutor`.
- `airflow-init`: Runs `airflow db migrate` and creates the `admin` / `admin` user.
- `airflow-webserver`: Exposes the Airflow UI at `http://localhost:8080`.
- `airflow-scheduler`: Runs `cognistream_daily_pipeline_dag` on a `@daily` schedule.
