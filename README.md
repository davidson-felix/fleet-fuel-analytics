# Fleet Fuel Analytics

[![CI](https://github.com/davidson-felix/fleet-fuel-analytics/actions/workflows/ci.yml/badge.svg)](https://github.com/davidson-felix/fleet-fuel-analytics/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-4b5563?style=flat-square)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-374151?style=flat-square)
![SQLite](https://img.shields.io/badge/database-SQLite-1f2937?style=flat-square)

A reproducible Python and SQLite pipeline for analyzing fuel consumption, quota overruns, seasonal demand, and budget variance across a synthetic 6-vessel commercial maritime fleet over 24 months (`2025-01-01` through `2026-12-01`).

All vessel identifiers, consumption figures, fuel prices, and budgets are **100% synthetic** and deterministically generated from a fixed random seed (`seed=42`). No real operational, financial, or personal records exist in this repository.

## Architecture

```text
+----------------------------------------------------------------------+
|                cli.py (argparse: build | report | all)               |
|             --output-dir | --charts-dir | --seed | --months          |
+----------------------------------+-----------------------------------+
                                   |
          +------------------------+------------------------+
          v                        v                        v
+-------------------+    +-------------------+    +--------------------+
|   generator.py    |    |    database.py    |    |    analytics.py    |
|  Typed dataclasses|    |  SQLite builder   |    |  KPI computation   |
|  Fixed seed (42)  |    |  PRAGMA FK = ON   |    |  kpis.json export  |
|  24 mo (2025-2026)|    |  Named SQL loader |    |  Agg PNG charts    |
+---------+---------+    +----+---------+----+    +---------+----------+
          |                   |         |                   |
          v                   v         v                   v
  data/raw/*.csv        sql/schema.sql  sql/queries.sql  docs/screenshots/*.png
                        data/fleet_analytics.db          (2 headless charts)
```

### Package Layout

| Path | Responsibility |
| --- | --- |
| `pyproject.toml` | PEP 621 package metadata (`hatchling`), CLI entry point, `ruff`, `mypy`, `pytest`, and coverage settings |
| `src/fleet_fuel_analytics/generator.py` | Deterministic generator (`Vessel`, `FuelRecord`, `BudgetRecord`, `FleetDataset`) and CSV exporter |
| `src/fleet_fuel_analytics/database.py` | Schema bootstrap (`PRAGMA foreign_keys = ON`), transactional bulk loads, and named query execution |
| `src/fleet_fuel_analytics/analytics.py` | KPI aggregation, text/JSON report formatting, and headless `Agg` PNG chart rendering |
| `src/fleet_fuel_analytics/cli.py` | CLI commands (`build`, `report`, `all`) and error handling |
| `sql/schema.sql` | Normalized 3-table SQLite DDL with `PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, `UNIQUE`, and indexes |
| `sql/queries.sql` | 12 named analytical SQL queries (`-- name: <id>`) bundled into the wheel under `_sql/` |
| `notebooks/fleet_fuel_analysis.ipynb` | Reproducible notebook importing `fleet_fuel_analytics` directly |
| `tests/` | 26 `pytest` tests covering determinism, validation errors, SQLite constraints, SQL results, KPI math, charts, and CLI |

## Synthetic Fleet Model & Key Findings

With default parameters (`seed=42`, `2025-01-01` through `2026-12-01`, illustrative base diesel cost `$1.25/L`):

- **Fleet:** 3 Cargo Vessels (`MV Horizon`, `MV Meridian`, `MV Vanguard`) and 3 Support Vessels (`MV Crest`, `MV Beacon`, `MV Tide`).
- **Seasonality:** `1.25x` demand multiplier applied in August through November of both years.
- **Total fuel consumed:** `4,661,560.72 L` vs allocated quota `5,147,338.45 L` (`-9.44%`).
- **Quota overruns:** `26` vessel-month records (`Transit`: `14`, `Training`: `8`, `Maintenance`: `4`).
- **Total fuel spend:** `$5,824,978.88`.
- **Total budget (allocated vs spent):** `$11,361,942.13` vs `$11,276,656.87` (`-0.75%`).
- **Highest-consumption vessel:** `MV Meridian` (`V02`, `988,400.90 L`).
- **Peak fleet month:** `2025-10-01` (`244,506.27 L`).
- **Data integrity check (`missing_fuel_budget_records`):** `0` missing rows.

| ID | Vessel | Class | Quota (L) | Consumed (L) | Overruns | Allocated (USD) | Spent (USD) | Budget Variance |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `V02` | MV Meridian | Cargo Vessel | 1,086,572.73 | 988,400.90 | 6 | 2,387,449.94 | 2,365,402.31 | `-0.92%` |
| `V01` | MV Horizon | Cargo Vessel | 1,092,955.69 | 982,005.56 | 5 | 2,369,190.85 | 2,372,473.29 | `+0.14%` |
| `V03` | MV Vanguard | Cargo Vessel | 1,096,358.41 | 970,793.79 | 1 | 2,349,903.72 | 2,290,723.16 | `-2.52%` |
| `V05` | MV Beacon | Support Vessel | 619,807.29 | 576,726.86 | 3 | 1,436,448.85 | 1,414,994.92 | `-1.49%` |
| `V06` | MV Tide | Support Vessel | 631,380.50 | 576,240.53 | 5 | 1,408,432.10 | 1,415,216.67 | `+0.48%` |
| `V04` | MV Crest | Support Vessel | 620,263.83 | 567,393.08 | 6 | 1,410,516.67 | 1,417,846.52 | `+0.52%` |

### Charts

![Monthly fleet fuel consumption versus quota from Jan 2025 through Dec 2026 with Aug-Nov peak season shading](docs/screenshots/monthly_fleet_consumption.png)

![Total allocated versus executed budget in USD by vessel across 24 months with variance annotations](docs/screenshots/budget_vs_actual_by_vessel.png)

## Analytical SQL Queries (`sql/queries.sql`)

| Query Name | SQL Technique | Purpose |
| --- | --- | --- |
| `vessel_fuel_summary` | `INNER JOIN`, `GROUP BY` | Totals, monthly average, quota variance %, and overrun count per vessel |
| `monthly_fleet_totals` | `GROUP BY`, `CASE WHEN` | Fleet-wide monthly consumption vs quota and overrun vessel count |
| `overruns_by_operation_category` | `GROUP BY`, conditional sum | Overrun frequency and rate by operation category (`Transit`, `Maintenance`, `Training`) |
| `quota_status_detail` | `INNER JOIN`, `CASE WHEN` | Vessel-month classification (`Overrun`, `Near Limit`, `Within Quota`) |
| `missing_fuel_budget_records` | `LEFT JOIN ... IS NULL` | Referential completeness audit between fuel logs and fuel budgets |
| `vessel_budget_variance` | `CTE`, `INNER JOIN` | Allocated vs executed total USD budget and variance per vessel |
| `budget_by_expense_category` | `GROUP BY` | Budget variance aggregated across `Fuel`, `Maintenance`, `Supplies`, and `Crew Overtime` |
| `peak_month_per_vessel` | `CTE`, `ROW_NUMBER()` | Single highest-consumption month for each vessel |
| `fuel_spend_rank` | `CTE`, `RANK()` | Fleet ranking by total fuel expenditure |
| `monthly_mom_delta` | `CTE`, `LAG()` | Month-over-month fleet consumption change |
| `quarterly_fleet_totals` | `strftime` grouping | Quarterly consumption vs quota totals |
| `high_consumption_vessels` | `HAVING`, scalar subquery | Vessels exceeding the fleet-wide monthly average |

## Installation & Usage

Requires Python **3.11+**. The only runtime dependency is `matplotlib>=3.8` (`sqlite3`, `csv`, `random`, and `argparse` come from the standard library).

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
# .\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

### CLI Commands

```bash
# Run full pipeline (generate CSVs, build SQLite DB, write kpis.json, render charts)
fleet-fuel-analytics all --output-dir output --charts-dir output/charts --seed 42 --months 24

# Print KPIs as JSON instead of formatted text
fleet-fuel-analytics all --output-dir output --json

# Run stages independently
fleet-fuel-analytics build --output-dir output --seed 42 --months 24
fleet-fuel-analytics report --output-dir output --charts-dir output/charts
```

Running `all` writes:

- `output/data/raw/dim_vessels.csv`
- `output/data/raw/fact_fuel_consumption.csv`
- `output/data/raw/fact_budget.csv`
- `output/data/fleet_analytics.db`
- `output/kpis.json`
- `output/charts/monthly_fleet_consumption.png`
- `output/charts/budget_vs_actual_by_vessel.png`

## Verification

```bash
ruff check .
ruff format --check .
mypy src tests
pytest --cov=fleet_fuel_analytics --cov-fail-under=85
```

Verified baseline results:

- `ruff check .`: `All checks passed!`
- `ruff format --check .`: `11 files already formatted`
- `mypy src tests`: `Success: no issues found in 10 source files` (`strict = true`)
- `pytest --cov=fleet_fuel_analytics --cov-fail-under=85`: **26 passed**, **98.12%** branch coverage

## Governance & Compliance

- **License:** MIT — see [`LICENSE`](LICENSE).
- **Changelog:** Release history — see [`CHANGELOG.md`](CHANGELOG.md).
- **Contributing:** Setup, verification checks, and conventions — see [`CONTRIBUTING.md`](CONTRIBUTING.md).
- **Architecture Decision Record:** Embedded SQLite and deterministic synthetic warehouse — see [`docs/adr/0001-sqlite-synthetic-warehouse.md`](docs/adr/0001-sqlite-synthetic-warehouse.md).
- **Third-Party Notices:** Inventory of all 11 runtime dependencies (100% permissive) and 14 dev/tooling-only dependencies — see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
- **Security Reporting:** Report vulnerabilities exclusively through GitHub Private Vulnerability Reporting — see [`SECURITY.md`](SECURITY.md).
- **Continuous Integration:** GitHub Actions runs parallel `ruff`/`mypy`, `pytest` coverage, and wheel build + CLI smoke checks on `ubuntu-latest` with least-privilege `contents: read` permissions. Dependabot checks `pip` and `github-actions` weekly.
