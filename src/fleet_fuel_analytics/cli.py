"""Command-line interface for generating, loading, and reporting fleet fuel analytics."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from fleet_fuel_analytics.analytics import (
    compute_kpis,
    format_report_text,
    render_charts,
    write_kpi_json,
)
from fleet_fuel_analytics.database import build_database
from fleet_fuel_analytics.generator import (
    DEFAULT_MONTHS,
    DEFAULT_SEED,
    generate_dataset,
    write_csv_exports,
)

DEFAULT_OUTPUT_DIR = Path("output")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fleet-fuel-analytics",
        description="Synthetic maritime fleet fuel consumption and budget analytics CLI.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser(
        "build",
        help="Generate synthetic CSV exports and rebuild the SQLite database.",
    )
    build_parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    build_parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    build_parser.add_argument("--months", type=int, default=DEFAULT_MONTHS)

    report_parser = subparsers.add_parser(
        "report",
        help="Compute KPIs and render PNG charts from an existing SQLite database.",
    )
    report_parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    report_parser.add_argument("--charts-dir", type=Path, default=None)
    report_parser.add_argument("--json", action="store_true", help="Print KPIs as JSON.")

    all_parser = subparsers.add_parser(
        "all",
        help="Run build followed by report in a single command.",
    )
    all_parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    all_parser.add_argument("--charts-dir", type=Path, default=None)
    all_parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    all_parser.add_argument("--months", type=int, default=DEFAULT_MONTHS)
    all_parser.add_argument("--json", action="store_true", help="Print KPIs as JSON.")

    return parser


def _db_path(output_dir: Path) -> Path:
    return output_dir / "data" / "fleet_analytics.db"


def _run_build(output_dir: Path, seed: int, months: int) -> Path:
    dataset = generate_dataset(seed=seed, months=months)
    write_csv_exports(dataset, output_dir / "data" / "raw")
    return build_database(dataset, _db_path(output_dir))


def _run_report(
    output_dir: Path,
    charts_dir: Path | None,
    as_json: bool,
) -> None:
    db_file = _db_path(output_dir)
    kpis = compute_kpis(db_file)
    write_kpi_json(kpis, output_dir / "kpis.json")
    target_charts = charts_dir if charts_dir is not None else output_dir / "charts"
    render_charts(db_file, target_charts)
    if as_json:
        print(json.dumps(kpis.to_dict(), indent=2))
    else:
        print(format_report_text(kpis))


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point returning process exit code."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            db_file = _run_build(args.output_dir, args.seed, args.months)
            print(f"Built database: {db_file}")
        elif args.command == "report":
            _run_report(args.output_dir, args.charts_dir, args.json)
        elif args.command == "all":
            _run_build(args.output_dir, args.seed, args.months)
            _run_report(args.output_dir, args.charts_dir, args.json)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
