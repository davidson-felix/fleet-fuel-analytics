"""Tests for SQLite schema constraints, loading, and named queries."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from fleet_fuel_analytics.database import (
    build_database,
    execute_query,
    list_queries,
    parse_named_queries,
    resolve_sql_path,
)
from fleet_fuel_analytics.generator import FleetDataset


def test_resolve_sql_assets() -> None:
    assert resolve_sql_path("schema.sql").is_file()
    assert resolve_sql_path("queries.sql").is_file()
    with pytest.raises(FileNotFoundError, match=r"missing\.sql"):
        resolve_sql_path("missing.sql")


def test_parse_named_queries_ignores_preamble() -> None:
    sample = """
    -- header comment
    -- name: alpha
    SELECT 1 AS val;

    -- name: beta
    SELECT 2 AS val;
    """
    parsed = parse_named_queries(sample)
    assert parsed == {"alpha": "SELECT 1 AS val;", "beta": "SELECT 2 AS val;"}


def test_build_database_replaces_existing_file(
    tmp_path: Path,
    default_dataset: FleetDataset,
) -> None:
    target = tmp_path / "rebuild.db"
    build_database(default_dataset, target)
    build_database(default_dataset, target)
    conn = sqlite3.connect(target)
    try:
        assert conn.execute("SELECT COUNT(*) FROM dim_vessels").fetchone() == (6,)
        assert conn.execute("SELECT COUNT(*) FROM fact_fuel_consumption").fetchone() == (144,)
        assert conn.execute("SELECT COUNT(*) FROM fact_budget").fetchone() == (576,)
    finally:
        conn.close()


@pytest.mark.parametrize(
    ("sql", "params"),
    [
        (
            "INSERT INTO dim_vessels VALUES (?, ?, ?, ?)",
            ("V99", "Bad Class", "Frigate", 100_000),
        ),
        (
            "INSERT INTO dim_vessels VALUES (?, ?, ?, ?)",
            ("V98", "Zero Tank", "Cargo Vessel", 0),
        ),
        (
            "INSERT INTO fact_fuel_consumption "
            "(vessel_id, period_month, operation_category, quota_liters, consumed_liters) "
            "VALUES (?, ?, ?, ?, ?)",
            ("V99", "2025-01-01", "Transit", 1000.0, 900.0),
        ),
        (
            "INSERT INTO fact_fuel_consumption "
            "(vessel_id, period_month, operation_category, quota_liters, consumed_liters) "
            "VALUES (?, ?, ?, ?, ?)",
            ("V01", "2025-01-01", "Transit", 1000.0, 900.0),
        ),
        (
            "INSERT INTO fact_fuel_consumption "
            "(vessel_id, period_month, operation_category, quota_liters, consumed_liters) "
            "VALUES (?, ?, ?, ?, ?)",
            ("V01", "2025-01-15", "Transit", 1000.0, 900.0),
        ),
        (
            "INSERT INTO fact_budget "
            "(vessel_id, period_month, expense_category, budget_allocated_usd, budget_spent_usd) "
            "VALUES (?, ?, ?, ?, ?)",
            ("V01", "2025-01-01", "Fuel", -1.0, 100.0),
        ),
    ],
)
def test_schema_constraints_enforced(
    db_path: Path,
    sql: str,
    params: tuple[object, ...],
) -> None:
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, params)
    finally:
        conn.close()


def test_all_named_queries_execute_cleanly(db_path: Path) -> None:
    names = list_queries()
    assert len(names) == 12
    for name in names:
        rows = execute_query(db_path, name)
        if name == "missing_fuel_budget_records":
            assert rows == []
        else:
            assert len(rows) > 0, f"expected rows from query {name}"


def test_execute_query_error_cases(tmp_path: Path, db_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        execute_query(tmp_path / "does_not_exist.db", "vessel_fuel_summary")
    with pytest.raises(KeyError, match="no_such_query"):
        execute_query(db_path, "no_such_query")
