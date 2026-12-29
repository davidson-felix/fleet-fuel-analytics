# Changelog

All notable changes to `fleet-fuel-analytics` are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-29

### Added

- Deterministic synthetic maritime fleet data generator (`fleet_fuel_analytics.generator`, default seed `42`, 24-month window `2025-01-01` through `2026-12-01`) covering 6 vessels, August-November `1.25x` seasonal peaks, quota overruns, and USD budgets.
- Normalized 3-table SQLite schema (`sql/schema.sql`) enforcing `PRIMARY KEY`, `FOREIGN KEY`, `CHECK`, and `UNIQUE` constraints with supporting indexes.
- 12 named analytical SQL queries (`sql/queries.sql`) using CTEs, `CASE WHEN`, `ROW_NUMBER()`, `RANK()`, `LAG()`, `HAVING`, and `LEFT JOIN`.
- Headless KPI computation, JSON/text reporting, and two publication-grade PNG charts (`docs/screenshots/monthly_fleet_consumption.png`, `docs/screenshots/budget_vs_actual_by_vessel.png`) via `matplotlib` `Agg`.
- `argparse` CLI (`fleet-fuel-analytics` / `python -m fleet_fuel_analytics`) with `build`, `report`, and `all` subcommands.
- Reproducible Jupyter notebook (`notebooks/fleet_fuel_analysis.ipynb`) importing the package directly.
- `pytest` suite (26 tests, 98.12% branch coverage), `ruff`, `mypy --strict`, GitHub Actions CI, Dependabot, security policy, and third-party license notices.
