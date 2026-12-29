"""KPI aggregation and headless matplotlib chart rendering for fleet fuel analytics."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.patches import Patch

from fleet_fuel_analytics.database import execute_query

_SLATE_DARK = "#1E293B"
_SLATE_MUTED = "#64748B"
_NAVY = "#0F3D5E"
_TEAL = "#0E7490"
_AMBER = "#B45309"
_PEAK_BAND = "#F1F5F9"
_GRID = "#E2E8F0"


@dataclass(frozen=True)
class VesselSummary:
    """Consolidated fuel and budget metrics for one vessel."""

    vessel_id: str
    vessel_name: str
    vessel_class: str
    total_quota_liters: float
    total_consumed_liters: float
    avg_monthly_liters: float
    quota_variance_pct: float
    overrun_months: int
    budget_allocated_usd: float
    budget_spent_usd: float
    budget_variance_pct: float


@dataclass(frozen=True)
class FleetKPIs:
    """Headline metrics derived directly from the SQLite database."""

    vessel_count: int
    month_count: int
    period_start: str
    period_end: str
    total_quota_liters: float
    total_consumed_liters: float
    quota_variance_pct: float
    overrun_record_count: int
    overruns_by_category: dict[str, int]
    total_fuel_spend_usd: float
    total_budget_allocated_usd: float
    total_budget_spent_usd: float
    budget_variance_pct: float
    peak_vessel_id: str
    peak_vessel_name: str
    peak_month: str
    peak_month_liters: float
    missing_fuel_budget_rows: int
    vessels: tuple[VesselSummary, ...]

    def to_dict(self) -> dict[str, Any]:
        """Serialize KPI structure to JSON-compatible dict."""
        return asdict(self)


def _pct_variance(actual: float, baseline: float) -> float:
    if baseline == 0.0:
        return 0.0
    return round((actual - baseline) * 100.0 / baseline, 2)


def compute_kpis(db_path: Path) -> FleetKPIs:
    """Compute fleet and per-vessel KPIs from SQLite using named queries."""
    fuel_rows = execute_query(db_path, "vessel_fuel_summary")
    budget_rows = execute_query(db_path, "vessel_budget_variance")
    monthly_rows = execute_query(db_path, "monthly_fleet_totals")
    category_rows = execute_query(db_path, "overruns_by_operation_category")
    expense_rows = execute_query(db_path, "budget_by_expense_category")
    missing_rows = execute_query(db_path, "missing_fuel_budget_records")

    budget_by_vessel = {str(row["vessel_id"]): row for row in budget_rows}

    vessels: list[VesselSummary] = []
    for row in fuel_rows:
        vid = str(row["vessel_id"])
        b_row = budget_by_vessel[vid]
        vessels.append(
            VesselSummary(
                vessel_id=vid,
                vessel_name=str(row["vessel_name"]),
                vessel_class=str(row["vessel_class"]),
                total_quota_liters=float(row["total_quota_liters"]),
                total_consumed_liters=float(row["total_consumed_liters"]),
                avg_monthly_liters=float(row["avg_monthly_liters"]),
                quota_variance_pct=float(row["quota_variance_pct"]),
                overrun_months=int(row["overrun_months"]),
                budget_allocated_usd=float(b_row["allocated_usd"]),
                budget_spent_usd=float(b_row["spent_usd"]),
                budget_variance_pct=float(b_row["variance_pct"]),
            )
        )

    total_quota = round(sum(v.total_quota_liters for v in vessels), 2)
    total_consumed = round(sum(v.total_consumed_liters for v in vessels), 2)
    total_allocated = round(sum(v.budget_allocated_usd for v in vessels), 2)
    total_spent = round(sum(v.budget_spent_usd for v in vessels), 2)

    fuel_expense = next(
        (float(row["spent_usd"]) for row in expense_rows if row["expense_category"] == "Fuel"),
        0.0,
    )
    overruns_by_cat = {
        str(row["operation_category"]): int(row["overrun_count"]) for row in category_rows
    }

    peak_vessel = max(vessels, key=lambda v: v.total_consumed_liters)
    peak_month_row = max(monthly_rows, key=lambda r: float(r["total_consumed_liters"]))

    return FleetKPIs(
        vessel_count=len(vessels),
        month_count=len(monthly_rows),
        period_start=str(monthly_rows[0]["period_month"]),
        period_end=str(monthly_rows[-1]["period_month"]),
        total_quota_liters=total_quota,
        total_consumed_liters=total_consumed,
        quota_variance_pct=_pct_variance(total_consumed, total_quota),
        overrun_record_count=sum(overruns_by_cat.values()),
        overruns_by_category=overruns_by_cat,
        total_fuel_spend_usd=round(fuel_expense, 2),
        total_budget_allocated_usd=total_allocated,
        total_budget_spent_usd=total_spent,
        budget_variance_pct=_pct_variance(total_spent, total_allocated),
        peak_vessel_id=peak_vessel.vessel_id,
        peak_vessel_name=peak_vessel.vessel_name,
        peak_month=str(peak_month_row["period_month"]),
        peak_month_liters=round(float(peak_month_row["total_consumed_liters"]), 2),
        missing_fuel_budget_rows=len(missing_rows),
        vessels=tuple(vessels),
    )


def format_report_text(kpis: FleetKPIs) -> str:
    """Format a sober plain-text KPI report for terminal output."""
    lines = [
        f"Period: {kpis.period_start} to {kpis.period_end} ({kpis.month_count} months)",
        f"Vessels: {kpis.vessel_count}",
        f"Total Fuel Consumed: {kpis.total_consumed_liters:,.2f} L",
        f"Total Fuel Quota: {kpis.total_quota_liters:,.2f} L ({kpis.quota_variance_pct:+.2f}%)",
        f"Quota Overruns: {kpis.overrun_record_count} ({kpis.overruns_by_category})",
        f"Total Fuel Spend: ${kpis.total_fuel_spend_usd:,.2f}",
        (
            f"Total Budget (Allocated vs Spent): ${kpis.total_budget_allocated_usd:,.2f} vs "
            f"${kpis.total_budget_spent_usd:,.2f} ({kpis.budget_variance_pct:+.2f}%)"
        ),
        f"Highest-Consumption Vessel: {kpis.peak_vessel_name} ({kpis.peak_vessel_id})",
        f"Peak Fleet Month: {kpis.peak_month} ({kpis.peak_month_liters:,.2f} L)",
        f"Missing Fuel Budget Rows: {kpis.missing_fuel_budget_rows}",
        "",
        "Vessel Summary:",
        f"{'ID':<4} {'Vessel':<14} {'Class':<15} {'Consumed (L)':>13} {'Budget Var':>11}",
    ]
    for v in kpis.vessels:
        lines.append(
            f"{v.vessel_id:<4} {v.vessel_name:<14} {v.vessel_class:<15} "
            f"{v.total_consumed_liters:>13,.0f} {v.budget_variance_pct:>+10.2f}%"
        )
    return "\n".join(lines)


def write_kpi_json(kpis: FleetKPIs, output_path: Path) -> Path:
    """Persist computed KPIs as deterministic formatted JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(kpis.to_dict(), indent=2) + "\n", encoding="utf-8")
    return output_path


def _style_axis(ax: Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(_GRID)
    ax.spines["bottom"].set_color(_GRID)
    ax.tick_params(colors=_SLATE_DARK, labelsize=9)
    ax.grid(axis="y", color=_GRID, linestyle="-", linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)


def render_charts(db_path: Path, charts_dir: Path) -> tuple[Path, Path]:
    """Render two publication-grade PNG charts with stripped PNG metadata."""
    charts_dir.mkdir(parents=True, exist_ok=True)
    monthly = execute_query(db_path, "monthly_fleet_totals")
    by_vessel = execute_query(db_path, "vessel_budget_variance")

    monthly_path = charts_dir / "monthly_fleet_consumption.png"
    budget_path = charts_dir / "budget_vs_actual_by_vessel.png"

    _render_monthly_chart(monthly, monthly_path)
    _render_budget_chart(by_vessel, budget_path)
    return monthly_path, budget_path


def _render_monthly_chart(monthly_rows: list[dict[str, Any]], output_path: Path) -> None:
    dates = [datetime.strptime(str(r["period_month"]), "%Y-%m-%d") for r in monthly_rows]
    consumed_k = [float(r["total_consumed_liters"]) / 1000.0 for r in monthly_rows]
    quota_k = [float(r["total_quota_liters"]) / 1000.0 for r in monthly_rows]

    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    years = sorted({d.year for d in dates})
    for year in years:
        start = float(mdates.date2num(datetime(year, 7, 17)))  # type: ignore[no-untyped-call]
        end = float(mdates.date2num(datetime(year, 11, 15)))  # type: ignore[no-untyped-call]
        ax.axvspan(start, end, color=_PEAK_BAND, zorder=0)

    ax.plot(
        dates,
        quota_k,
        color=_SLATE_MUTED,
        linestyle="--",
        linewidth=1.5,
        label="Monthly Quota",
        zorder=2,
    )
    ax.plot(
        dates,
        consumed_k,
        color=_NAVY,
        linewidth=2.2,
        marker="o",
        markersize=4,
        label="Actual Consumption",
        zorder=3,
    )

    _style_axis(ax)
    ax.set_ylim(min(consumed_k) * 0.94, max(max(quota_k), max(consumed_k)) * 1.14)
    ax.set_title(
        "Monthly Fleet Fuel Consumption vs. Quota",
        loc="left",
        fontsize=12,
        fontweight="bold",
        color=_SLATE_DARK,
        pad=14,
    )
    ax.set_ylabel("Thousand Liters (kL)", fontsize=9.5, color=_SLATE_DARK)
    tick_dates = [dates[i] for i in range(0, len(dates), 2)]
    if dates[-1] not in tick_dates:
        tick_dates.append(dates[-1])
    ax.set_xticks([float(mdates.date2num(d)) for d in tick_dates])  # type: ignore[no-untyped-call]
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))  # type: ignore[no-untyped-call]
    fig.autofmt_xdate(rotation=25, ha="right")

    handles, labels = ax.get_legend_handles_labels()
    handles.append(Patch(facecolor=_PEAK_BAND, edgecolor=_GRID, label="Peak Season (Aug-Nov)"))
    labels.append("Peak Season (Aug-Nov)")
    ax.legend(handles=handles, labels=labels, frameon=False, loc="upper left", ncol=3, fontsize=8.8)

    fig.tight_layout()
    fig.savefig(output_path, format="png", dpi=150, metadata={"Software": None})
    plt.close(fig)


def _render_budget_chart(vessel_rows: list[dict[str, Any]], output_path: Path) -> None:
    ordered = sorted(vessel_rows, key=lambda r: str(r["vessel_id"]))
    labels = [f"{r['vessel_id']}\n{r['vessel_name']}" for r in ordered]
    allocated_m = [float(r["allocated_usd"]) / 1_000_000.0 for r in ordered]
    spent_m = [float(r["spent_usd"]) / 1_000_000.0 for r in ordered]
    variances = [float(r["variance_pct"]) for r in ordered]

    x_positions = list(range(len(ordered)))
    width = 0.36

    fig, ax = plt.subplots(figsize=(10.5, 4.6), dpi=150)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    ax.bar(
        [x - width / 2 for x in x_positions],
        allocated_m,
        width=width,
        color=_SLATE_MUTED,
        label="Allocated Budget",
        zorder=2,
    )
    ax.bar(
        [x + width / 2 for x in x_positions],
        spent_m,
        width=width,
        color=_TEAL,
        label="Executed Spend",
        zorder=3,
    )

    top = max(max(allocated_m), max(spent_m))
    ax.set_ylim(0, top * 1.18)
    for x, alloc, spent, var_pct in zip(x_positions, allocated_m, spent_m, variances, strict=True):
        y = max(alloc, spent) + (top * 0.025)
        color = _AMBER if var_pct > 0 else _SLATE_DARK
        ax.text(
            x,
            y,
            f"{var_pct:+.1f}%",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=color,
        )

    _style_axis(ax)
    ax.set_xticks(x_positions)
    ax.set_xticklabels(labels)
    ax.set_title(
        "Total Budget Allocated vs. Executed Spend by Vessel (24 Months)",
        loc="left",
        fontsize=12,
        fontweight="bold",
        color=_SLATE_DARK,
        pad=14,
    )
    ax.set_ylabel("Million USD ($M)", fontsize=9.5, color=_SLATE_DARK)
    ax.legend(frameon=False, loc="upper right", ncol=2, fontsize=9)

    fig.tight_layout()
    fig.savefig(output_path, format="png", dpi=150, metadata={"Software": None})
    plt.close(fig)
