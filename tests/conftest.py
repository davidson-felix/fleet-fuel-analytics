"""Shared pytest fixtures for fleet-fuel-analytics tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from fleet_fuel_analytics import DEFAULT_SEED, FleetDataset, build_database, generate_dataset


@pytest.fixture(scope="session")
def default_dataset() -> FleetDataset:
    """Return the canonical 24-month synthetic dataset."""
    return generate_dataset(seed=DEFAULT_SEED)


@pytest.fixture
def db_path(tmp_path: Path, default_dataset: FleetDataset) -> Path:
    """Build an isolated SQLite database for each test."""
    target = tmp_path / "fleet_analytics.db"
    return build_database(default_dataset, target)
