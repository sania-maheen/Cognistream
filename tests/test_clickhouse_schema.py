"""Tests for Milestone 7: ClickHouse DDL schema and Docker Compose configuration."""

from pathlib import Path


def test_clickhouse_ddl_defines_time_series_tables():
    ddl = Path("sql/01_init_clickhouse.sql").read_text(encoding="utf-8")
    assert "CREATE DATABASE IF NOT EXISTS cognistream;" in ddl
    assert "CREATE TABLE IF NOT EXISTS cognistream.developer_events" in ddl
    assert "ENGINE = ReplacingMergeTree(ingested_at)" in ddl
    assert "PARTITION BY toYYYYMM(event_timestamp)" in ddl
    assert "ORDER BY (team_id, developer_id, event_timestamp, event_id)" in ddl
    assert "CREATE TABLE IF NOT EXISTS cognistream.ingestion_runs" in ddl


def test_docker_compose_defines_clickhouse_service():
    compose = Path("docker-compose.yml").read_text(encoding="utf-8")
    assert "clickhouse:" in compose
    assert "8123:8123" in compose
    assert "01_init_clickhouse.sql" in compose
