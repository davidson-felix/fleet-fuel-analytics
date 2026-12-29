# ADR 0001: Embedded SQLite and Deterministic Synthetic Warehouse

## Status

Accepted (`2026-12-29`)

## Context

`fleet-fuel-analytics` needs to demonstrate relational data modeling, SQL window functions, budget variance analysis, and repeatable CLI reporting without requiring contributors or CI runners to provision an external database server or store private operational datasets.

Key constraints:

- Anyone cloning the repository must be able to rebuild the entire analytical warehouse in seconds on Windows, macOS, or Linux with zero external services.
- Every KPI, SQL query result, and chart must remain reproducible across runs and platforms.
- Published outputs must contain zero real vessel, personnel, location, or financial records.

## Decision

1. **Use embedded SQLite (`sqlite3` standard library)** initialized strictly from `sql/schema.sql` with `PRAGMA foreign_keys = ON`, explicit `PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, and `UNIQUE` constraints, and supporting indexes.
2. **Generate 100% synthetic data deterministically** via `fleet_fuel_analytics.generator` using a fixed random seed (`DEFAULT_SEED = 42`) and a bounded 24-month window (`2025-01-01` through `2026-12-01`).
3. **Bundle SQL files into the built wheel** (`sql/schema.sql` and `sql/queries.sql` included under `fleet_fuel_analytics/_sql/`) so both editable installs and standalone wheel installs execute identical DDL and named queries.
4. **Keep the database file out of Git** (`.gitignore` excludes `*.db`) and regenerate it via the CLI (`build` / `all`) or CI smoke job.

## Consequences

### Positive

- Zero infrastructure dependencies; runtime requires only Python 3.11+ and `matplotlib`.
- Strict relational integrity checks catch invalid categories, negative values, or orphaned foreign keys during tests and builds.
- Exact reproducibility allows automated regression tests on KPI totals, SQL rankings, and CLI outputs.

### Trade-offs

- SQLite is single-writer and lacks native concurrent multi-user analytics features; migrating to PostgreSQL or DuckDB would require adapting `strftime` and DDL syntax in `sql/schema.sql` and `sql/queries.sql`.
- Synthetic distributions model simplified seasonality (`1.25x` August-November) and noise rather than real fuel-burn physics or bunker market volatility.
