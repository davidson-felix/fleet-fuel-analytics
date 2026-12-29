"""Tests for KPI computation, chart rendering, and CLI subcommands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fleet_fuel_analytics.analytics import compute_kpis, format_report_text, render_charts
from fleet_fuel_analytics.cli import main
from fleet_fuel_analytics.generator import FleetDataset

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def test_kpis_reconcile_with_raw_dataset(
    db_path: Path,
    default_dataset: FleetDataset,
) -> None:
    kpis = compute_kpis(db_path)
    expected_quota = round(sum(r.quota_liters for r in default_dataset.fuel_records), 2)
    expected_consumed = round(sum(r.consumed_liters for r in default_dataset.fuel_records), 2)
    expected_overruns = sum(
        1 for r in default_dataset.fuel_records if r.consumed_liters > r.quota_liters
    )
    expected_fuel_spend = round(
        sum(
            b.budget_spent_usd
            for b in default_dataset.budget_records
            if b.expense_category == "Fuel"
        ),
        2,
    )
    expected_alloc = round(sum(b.budget_allocated_usd for b in default_dataset.budget_records), 2)
    expected_spent = round(sum(b.budget_spent_usd for b in default_dataset.budget_records), 2)

    assert kpis.vessel_count == 6
    assert kpis.month_count == 24
    assert kpis.period_start == "2025-01-01"
    assert kpis.period_end == "2026-12-01"
    assert kpis.total_quota_liters == pytest.approx(expected_quota, abs=0.05)
    assert kpis.total_consumed_liters == pytest.approx(expected_consumed, abs=0.05)
    assert kpis.overrun_record_count == expected_overruns
    assert sum(kpis.overruns_by_category.values()) == expected_overruns
    assert kpis.total_fuel_spend_usd == pytest.approx(expected_fuel_spend, abs=0.05)
    assert kpis.total_budget_allocated_usd == pytest.approx(expected_alloc, abs=0.05)
    assert kpis.total_budget_spent_usd == pytest.approx(expected_spent, abs=0.05)
    assert kpis.missing_fuel_budget_rows == 0

    report = format_report_text(kpis)
    assert "MV Horizon" in report
    assert "2025-01-01 to 2026-12-01" in report


def test_render_charts_produces_clean_pngs(db_path: Path, tmp_path: Path) -> None:
    monthly_path, budget_path = render_charts(db_path, tmp_path / "charts")
    for path in (monthly_path, budget_path):
        assert path.is_file()
        data = path.read_bytes()
        assert data.startswith(PNG_SIGNATURE)
        assert len(data) > 10_000


def test_cli_all_build_and_report_json(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    out_dir = tmp_path / "run"
    assert main(["build", "--output-dir", str(out_dir), "--seed", "42"]) == 0
    assert (out_dir / "data" / "fleet_analytics.db").is_file()
    assert (out_dir / "data" / "raw" / "dim_vessels.csv").is_file()

    capsys.readouterr()
    assert main(["report", "--output-dir", str(out_dir), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["vessel_count"] == 6
    assert payload["month_count"] == 24
    assert (out_dir / "kpis.json").is_file()
    assert (out_dir / "charts" / "monthly_fleet_consumption.png").is_file()
    assert (out_dir / "charts" / "budget_vs_actual_by_vessel.png").is_file()

    all_dir = tmp_path / "all_run"
    custom_charts = tmp_path / "custom_charts"
    assert (
        main(
            [
                "all",
                "--output-dir",
                str(all_dir),
                "--charts-dir",
                str(custom_charts),
                "--seed",
                "42",
            ]
        )
        == 0
    )
    assert (custom_charts / "monthly_fleet_consumption.png").is_file()
    assert (custom_charts / "budget_vs_actual_by_vessel.png").is_file()


def test_cli_returns_nonzero_on_invalid_input(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert main(["report", "--output-dir", str(tmp_path / "empty")]) == 1
    assert "error:" in capsys.readouterr().err

    assert main(["build", "--output-dir", str(tmp_path / "bad"), "--months", "0"]) == 1
    assert "error:" in capsys.readouterr().err
