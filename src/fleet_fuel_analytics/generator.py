"""Deterministic synthetic dataset generator for commercial maritime fleet operations."""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path

DEFAULT_SEED = 42
DEFAULT_START_YEAR = 2025
DEFAULT_START_MONTH = 1
DEFAULT_MONTHS = 24

# August through November carry higher charter demand and rougher sea states.
PEAK_MONTHS: frozenset[int] = frozenset({8, 9, 10, 11})
PEAK_MULTIPLIER = 1.25
OVERRUN_PROBABILITY = 0.12
BASE_FUEL_PRICE_USD_PER_LITER = 1.25

OPERATION_CATEGORIES: tuple[str, ...] = ("Transit", "Maintenance", "Training")
OPERATION_WEIGHTS: tuple[float, ...] = (0.55, 0.20, 0.25)

NON_FUEL_EXPENSE_MULTIPLIERS: dict[str, float] = {
    "Maintenance": 1.40,
    "Supplies": 0.80,
    "Crew Overtime": 0.50,
}


@dataclass(frozen=True)
class Vessel:
    """Static metadata for a fleet vessel."""

    vessel_id: str
    vessel_name: str
    vessel_class: str
    tank_capacity_liters: int


@dataclass(frozen=True)
class FuelRecord:
    """Monthly fuel allocation and consumption observation for one vessel."""

    vessel_id: str
    period_month: str
    operation_category: str
    quota_liters: float
    consumed_liters: float


@dataclass(frozen=True)
class BudgetRecord:
    """Monthly allocated versus executed USD budget for one vessel and expense line."""

    vessel_id: str
    period_month: str
    expense_category: str
    budget_allocated_usd: float
    budget_spent_usd: float


@dataclass(frozen=True)
class FleetDataset:
    """Complete immutable snapshot ready for CSV export or SQLite ingestion."""

    vessels: tuple[Vessel, ...]
    fuel_records: tuple[FuelRecord, ...]
    budget_records: tuple[BudgetRecord, ...]


DEFAULT_VESSELS: tuple[Vessel, ...] = (
    Vessel("V01", "MV Horizon", "Cargo Vessel", 850_000),
    Vessel("V02", "MV Meridian", "Cargo Vessel", 850_000),
    Vessel("V03", "MV Vanguard", "Cargo Vessel", 820_000),
    Vessel("V04", "MV Crest", "Support Vessel", 480_000),
    Vessel("V05", "MV Beacon", "Support Vessel", 460_000),
    Vessel("V06", "MV Tide", "Support Vessel", 460_000),
)

_CLASS_BASE_LITERS: dict[str, float] = {
    "Cargo Vessel": 42_000.0,
    "Support Vessel": 24_000.0,
}

_CLASS_BASE_NON_FUEL_USD: dict[str, float] = {
    "Cargo Vessel": 18_000.0,
    "Support Vessel": 11_000.0,
}


def _period_months(start_year: int, start_month: int, months: int) -> list[tuple[int, int, str]]:
    if not 1 <= start_month <= 12:
        raise ValueError(f"start_month must be in 1..12, got {start_month}")
    if months < 1:
        raise ValueError(f"months must be >= 1, got {months}")
    if start_year < 1:
        raise ValueError(f"start_year must be >= 1, got {start_year}")

    periods: list[tuple[int, int, str]] = []
    for offset in range(months):
        total = (start_year * 12) + (start_month - 1) + offset
        year, month_idx = divmod(total, 12)
        month = month_idx + 1
        periods.append((year, month, f"{year:04d}-{month:02d}-01"))
    return periods


def _positive_gauss(rng: random.Random, mean: float, sigma: float, floor: float) -> float:
    return max(floor, rng.gauss(mean, sigma))


def generate_dataset(
    *,
    seed: int = DEFAULT_SEED,
    start_year: int = DEFAULT_START_YEAR,
    start_month: int = DEFAULT_START_MONTH,
    months: int = DEFAULT_MONTHS,
    vessels: tuple[Vessel, ...] = DEFAULT_VESSELS,
) -> FleetDataset:
    """Generate a reproducible synthetic fleet fuel and budget dataset."""
    if seed < 0:
        raise ValueError(f"seed must be non-negative, got {seed}")
    if not vessels:
        raise ValueError("vessels must not be empty")

    rng = random.Random(seed)
    periods = _period_months(start_year, start_month, months)

    monthly_fuel_price = {
        label: BASE_FUEL_PRICE_USD_PER_LITER * _positive_gauss(rng, 1.0, 0.02, 0.85)
        for _, _, label in periods
    }

    fuel_records: list[FuelRecord] = []
    budget_records: list[BudgetRecord] = []

    for vessel in vessels:
        base_liters = _CLASS_BASE_LITERS[vessel.vessel_class]
        base_non_fuel = _CLASS_BASE_NON_FUEL_USD[vessel.vessel_class]

        for _, month_num, period_label in periods:
            season = PEAK_MULTIPLIER if month_num in PEAK_MONTHS else 1.0
            op_category = rng.choices(OPERATION_CATEGORIES, weights=OPERATION_WEIGHTS, k=1)[0]

            # Quotas reflect planned baseline demand before weather/dispatch variance hits.
            quota = round(base_liters * season * _positive_gauss(rng, 1.0, 0.03, 0.80), 2)
            if rng.random() < OVERRUN_PROBABILITY:
                factor = rng.uniform(1.03, 1.18)
            else:
                factor = rng.uniform(0.75, 1.00)
            consumed = round(quota * factor * _positive_gauss(rng, 1.0, 0.04, 0.70), 2)

            fuel_records.append(
                FuelRecord(
                    vessel_id=vessel.vessel_id,
                    period_month=period_label,
                    operation_category=op_category,
                    quota_liters=quota,
                    consumed_liters=consumed,
                )
            )

            fuel_spent = round(consumed * monthly_fuel_price[period_label], 2)
            fuel_allocated = round(fuel_spent * rng.uniform(0.92, 1.05), 2)
            budget_records.append(
                BudgetRecord(
                    vessel_id=vessel.vessel_id,
                    period_month=period_label,
                    expense_category="Fuel",
                    budget_allocated_usd=fuel_allocated,
                    budget_spent_usd=fuel_spent,
                )
            )

            for expense_cat, multiplier in NON_FUEL_EXPENSE_MULTIPLIERS.items():
                allocated = round(
                    base_non_fuel * multiplier * _positive_gauss(rng, 1.0, 0.10, 0.50),
                    2,
                )
                spent = round(allocated * rng.uniform(0.80, 1.15), 2)
                budget_records.append(
                    BudgetRecord(
                        vessel_id=vessel.vessel_id,
                        period_month=period_label,
                        expense_category=expense_cat,
                        budget_allocated_usd=allocated,
                        budget_spent_usd=spent,
                    )
                )

    return FleetDataset(
        vessels=tuple(vessels),
        fuel_records=tuple(fuel_records),
        budget_records=tuple(budget_records),
    )


def write_csv_exports(dataset: FleetDataset, output_dir: Path) -> tuple[Path, Path, Path]:
    """Write normalized CSV snapshots with UTF-8 encoding and Unix newlines."""
    output_dir.mkdir(parents=True, exist_ok=True)
    vessels_path = output_dir / "dim_vessels.csv"
    fuel_path = output_dir / "fact_fuel_consumption.csv"
    budget_path = output_dir / "fact_budget.csv"

    with vessels_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["vessel_id", "vessel_name", "vessel_class", "tank_capacity_liters"])
        for v in dataset.vessels:
            writer.writerow([v.vessel_id, v.vessel_name, v.vessel_class, v.tank_capacity_liters])

    with fuel_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "vessel_id",
                "period_month",
                "operation_category",
                "quota_liters",
                "consumed_liters",
            ]
        )
        for r in dataset.fuel_records:
            writer.writerow(
                [
                    r.vessel_id,
                    r.period_month,
                    r.operation_category,
                    f"{r.quota_liters:.2f}",
                    f"{r.consumed_liters:.2f}",
                ]
            )

    with budget_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(
            [
                "vessel_id",
                "period_month",
                "expense_category",
                "budget_allocated_usd",
                "budget_spent_usd",
            ]
        )
        for b in dataset.budget_records:
            writer.writerow(
                [
                    b.vessel_id,
                    b.period_month,
                    b.expense_category,
                    f"{b.budget_allocated_usd:.2f}",
                    f"{b.budget_spent_usd:.2f}",
                ]
            )

    return vessels_path, fuel_path, budget_path
