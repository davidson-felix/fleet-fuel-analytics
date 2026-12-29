"""Synthetic maritime fleet fuel consumption and budget variance analytics."""

from fleet_fuel_analytics.analytics import FleetKPIs, VesselSummary, compute_kpis, render_charts
from fleet_fuel_analytics.database import build_database, execute_query, list_queries
from fleet_fuel_analytics.generator import (
    DEFAULT_MONTHS,
    DEFAULT_SEED,
    DEFAULT_START_MONTH,
    DEFAULT_START_YEAR,
    BudgetRecord,
    FleetDataset,
    FuelRecord,
    Vessel,
    generate_dataset,
    write_csv_exports,
)

__version__ = "1.0.0"

__all__ = [
    "DEFAULT_MONTHS",
    "DEFAULT_SEED",
    "DEFAULT_START_MONTH",
    "DEFAULT_START_YEAR",
    "BudgetRecord",
    "FleetDataset",
    "FleetKPIs",
    "FuelRecord",
    "Vessel",
    "VesselSummary",
    "__version__",
    "build_database",
    "compute_kpis",
    "execute_query",
    "generate_dataset",
    "list_queries",
    "render_charts",
    "write_csv_exports",
]
