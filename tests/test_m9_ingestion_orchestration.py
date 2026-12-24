"""Tests for M9 (Mid-Review): mock API endpoints, HTTP extraction, daily DAG, and idempotent load."""

import importlib.util
import sys
import types
from pathlib import Path

from fastapi.testclient import TestClient

from backend.ingestion.mock_api import mock_api_app
from backend.ingestion.mock_client import fetch_source_events
from backend.ingestion.pipeline import collect_and_validate_events
from tests.test_database_loader import InMemoryClickHouseStub


def _install_airflow_stubs():
    airflow_mod = types.ModuleType("airflow")
    operators_mod = types.ModuleType("airflow.operators")
    python_mod = types.ModuleType("airflow.operators.python")

    class FakeDAG:
        def __init__(self, dag_id, **kwargs):
            self.dag_id = dag_id
            self.kwargs = kwargs

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class FakePythonOperator:
        def __init__(self, task_id, python_callable, op_kwargs=None, **kwargs):
            self.task_id = task_id
            self.python_callable = python_callable
            self.op_kwargs = op_kwargs or {}
            self.downstream = []

        def __rshift__(self, other):
            self.downstream.append(other)
            return other

        def __rrshift__(self, other):
            if isinstance(other, list):
                for item in other:
                    item.downstream.append(self)
            return self

    airflow_mod.DAG = FakeDAG
    python_mod.PythonOperator = FakePythonOperator
    sys.modules["airflow"] = airflow_mod
    sys.modules["airflow.operators"] = operators_mod
    sys.modules["airflow.operators.python"] = python_mod


def test_mock_api_endpoints_and_consistent_developer_ids():
    client = TestClient(mock_api_app)
    devs_by_source = {}
    for source in ("github", "jira", "slack", "vscode"):
        resp = client.get(f"/mock/{source}/events?num_workdays=3")
        assert resp.status_code == 200
        body = resp.json()
        assert body["source"] == source
        assert body["count"] == len(body["events"]) > 0
        devs_by_source[source] = {e["developer_id"] for e in body["events"]}

    assert (
        devs_by_source["github"]
        == devs_by_source["jira"]
        == devs_by_source["slack"]
        == devs_by_source["vscode"]
    )
    assert len(devs_by_source["github"]) == 9

    fetched = fetch_source_events("github", num_workdays=2)
    assert len(fetched) > 0
    validated = collect_and_validate_events(num_workdays=2)
    assert len(validated) > 300


def test_daily_pipeline_dag_enforced_order_and_idempotency(tmp_path):
    _install_airflow_stubs()
    dag_path = Path("airflow/dags/cognistream_daily_pipeline_dag.py")
    spec = importlib.util.spec_from_file_location("cognistream_daily_pipeline_dag", dag_path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)

    assert mod.dag.dag_id == "cognistream_daily_pipeline_dag"
    assert mod.dag.kwargs["schedule"] == "@daily"
    assert mod.t_merge in mod.t_github.downstream
    assert mod.t_clean in mod.t_merge.downstream
    assert mod.t_load in mod.t_clean.downstream
    assert mod.t_verify in mod.t_load.downstream

    fresh_data = tmp_path / "fresh_data"
    for source in ("github", "jira", "slack", "vscode"):
        mod.extract_source_task(source=source, num_workdays=2, base_dir=fresh_data)

    merged = mod.validate_and_merge_raw_task(base_dir=fresh_data)
    cleaned = mod.clean_with_polars_task(base_dir=fresh_data)
    assert cleaned["cleaned_rows"] == merged["total_events"]

    stub = InMemoryClickHouseStub()
    first = mod.load_clickhouse_task(base_dir=fresh_data, client=stub)
    assert first["records_loaded"] == cleaned["cleaned_rows"]
    assert first["status"] == "success"

    second = mod.load_clickhouse_task(base_dir=fresh_data, client=stub)
    assert second["records_loaded"] == 0
    assert second["duplicates_skipped"] == cleaned["cleaned_rows"]
    assert second["status"] == "no_new_records"
