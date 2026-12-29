"""SQLite database builder and named-query executor backed by sql/schema.sql and sql/queries.sql."""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

from fleet_fuel_analytics.generator import FleetDataset

_QUERY_HEADER_RE = re.compile(r"^\s*--\s*name:\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*$")


def resolve_sql_path(filename: str) -> Path:
    """Locate SQL asset in either editable repo root or wheel force-include path."""
    pkg_dir = Path(__file__).resolve().parent
    bundled = pkg_dir / "_sql" / filename
    if bundled.is_file():
        return bundled
    repo_sql = pkg_dir.parents[1] / "sql" / filename
    if repo_sql.is_file():
        return repo_sql
    raise FileNotFoundError(f"SQL asset not found: {filename}")


def load_sql(filename: str) -> str:
    """Read a SQL asset file as UTF-8 text."""
    return resolve_sql_path(filename).read_text(encoding="utf-8")


def parse_named_queries(sql_text: str) -> dict[str, str]:
    """Split a `-- name: <id>` annotated SQL file into executable query blocks."""
    queries: dict[str, str] = {}
    current_name: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        if current_name is not None:
            statement = "\n".join(buffer).strip()
            if statement:
                queries[current_name] = statement

    for line in sql_text.splitlines():
        match = _QUERY_HEADER_RE.match(line)
        if match:
            flush()
            current_name = match.group(1)
            buffer = []
        elif current_name is not None:
            buffer.append(line)

    flush()
    return queries


def list_queries() -> list[str]:
    """Return sorted query names declared in sql/queries.sql."""
    return sorted(parse_named_queries(load_sql("queries.sql")).keys())


def build_database(dataset: FleetDataset, db_path: Path) -> Path:
    """Create a fresh SQLite database from schema.sql and load dataset transactionally."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    schema_sql = load_sql("schema.sql")
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)
        # executescript commits implicitly; re-assert FK enforcement before loading rows.
        conn.execute("PRAGMA foreign_keys = ON;")
        with conn:
            conn.executemany(
                """
                INSERT INTO dim_vessels (
                    vessel_id, vessel_name, vessel_class, tank_capacity_liters
                ) VALUES (?, ?, ?, ?)
                """,
                [
                    (v.vessel_id, v.vessel_name, v.vessel_class, v.tank_capacity_liters)
                    for v in dataset.vessels
                ],
            )
            conn.executemany(
                """
                INSERT INTO fact_fuel_consumption (
                    vessel_id, period_month, operation_category, quota_liters, consumed_liters
                ) VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        r.vessel_id,
                        r.period_month,
                        r.operation_category,
                        r.quota_liters,
                        r.consumed_liters,
                    )
                    for r in dataset.fuel_records
                ],
            )
            conn.executemany(
                """
                INSERT INTO fact_budget (
                    vessel_id, period_month, expense_category,
                    budget_allocated_usd, budget_spent_usd
                ) VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        b.vessel_id,
                        b.period_month,
                        b.expense_category,
                        b.budget_allocated_usd,
                        b.budget_spent_usd,
                    )
                    for b in dataset.budget_records
                ],
            )
    finally:
        conn.close()

    return db_path


def execute_query(
    db_path: Path,
    query_name: str,
    params: tuple[Any, ...] = (),
) -> list[dict[str, Any]]:
    """Run one named SQL query read-only and return row dictionaries."""
    if not db_path.is_file():
        raise FileNotFoundError(f"Database file not found: {db_path}")

    queries = parse_named_queries(load_sql("queries.sql"))
    if query_name not in queries:
        available = ", ".join(sorted(queries))
        raise KeyError(f"Unknown query '{query_name}'. Available: {available}")

    uri = f"file:{db_path.resolve().as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(queries[query_name], params).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
