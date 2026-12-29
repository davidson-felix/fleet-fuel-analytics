"""Tests for synthetic maritime fleet dataset generation."""

from __future__ import annotations

import csv
import statistics
from pathlib import Path

import pytest

from fleet_fuel_analytics.generator import (
    DEFAULT_VESSELS,
    PEAK_MONTHS,
    FleetDataset,
    generate_dataset,
    write_csv_exports,
)


def test_generator_is_deterministic_for_same_seed(default_dataset: FleetDataset) -> None:
    repeated = generate_dataset(seed=42)
    assert repeated == default_dataset


def test_generator_changes_output_for_different_seed(default_dataset: FleetDataset) -> None:
    other = generate_dataset(seed=99)
    assert other.fuel_records != default_dataset.fuel_records
    assert other.budget_records != default_dataset.budget_records


def test_dataset_dimensions_and_date_range(default_dataset: FleetDataset) -> None:
    assert len(default_dataset.vessels) == 6
    assert len(default_dataset.fuel_records) == 6 * 24
    assert len(default_dataset.budget_records) == 6 * 24 * 4

    periods = sorted({r.period_month for r in default_dataset.fuel_records})
    assert len(periods) == 24
    assert periods[0] == "2025-01-01"
    assert periods[-1] == "2026-12-01"
    assert all(p.startswith(("2025", "2026")) for p in periods)


def test_peak_season_quotas_exceed_off_peak_quotas(default_dataset: FleetDataset) -> None:
    peak_quotas = [
        r.quota_liters
        for r in default_dataset.fuel_records
        if int(r.period_month[5:7]) in PEAK_MONTHS
    ]
    off_peak_quotas = [
        r.quota_liters
        for r in default_dataset.fuel_records
        if int(r.period_month[5:7]) not in PEAK_MONTHS
    ]
    ratio = statistics.mean(peak_quotas) / statistics.mean(off_peak_quotas)
    assert 1.15 <= ratio <= 1.35


@pytest.mark.parametrize(
    ("kwargs", "error_fragment"),
    [
        ({"seed": -1}, "seed"),
        ({"months": 0}, "months"),
        ({"start_month": 0}, "start_month"),
        ({"start_month": 13}, "start_month"),
        ({"start_year": 0}, "start_year"),
        ({"vessels": ()}, "vessels"),
    ],
)
def test_generator_rejects_invalid_parameters(
    kwargs: dict[str, object],
    error_fragment: str,
) -> None:
    with pytest.raises(ValueError, match=error_fragment):
        generate_dataset(**kwargs)  # type: ignore[arg-type]


def test_csv_exports_match_dataset_row_counts(
    tmp_path: Path,
    default_dataset: FleetDataset,
) -> None:
    vessels_csv, fuel_csv, budget_csv = write_csv_exports(default_dataset, tmp_path / "raw")
    for path, expected_rows in [
        (vessels_csv, len(DEFAULT_VESSELS)),
        (fuel_csv, len(default_dataset.fuel_records)),
        (budget_csv, len(default_dataset.budget_records)),
    ]:
        with path.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))
        assert len(rows) == expected_rows + 1
