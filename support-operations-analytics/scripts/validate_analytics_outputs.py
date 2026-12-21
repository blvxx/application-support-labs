#!/usr/bin/env python3
"""Validate the CSV outputs produced by the support analytics SQL queries."""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path
from typing import Any

EXPECTED_HEADERS = {
    "01_weekly_volume_backlog.csv": {"week_start", "tickets_created", "tickets_resolved", "cumulative_created", "rolling_4_week_intake"},
    "02_sla_performance.csv": {"priority", "total_tickets", "responded", "first_response_sla_pct", "resolved", "resolution_sla_pct"},
    "03_agent_workload.csv": {"agent_name", "team", "assigned_total", "active_queue", "tickets_reopened", "avg_resolution_hours", "median_resolution_hours"},
    "04_resolution_time_by_priority.csv": {"priority", "resolved_count", "avg_hours", "median_hours", "p90_hours"},
    "05_backlog_age.csv": {"priority", "backlog", "under_24h", "age_24_72h", "over_72h", "avg_age_hours"},
    "06_data_quality.csv": {"check_name", "failures"},
}


class ValidationError(ValueError):
    """Raised when an analytical output violates an expected invariant."""


def _read_csv(report_dir: Path, filename: str) -> list[dict[str, str]]:
    path = report_dir / filename
    if not path.is_file():
        raise ValidationError(f"missing report: {filename}")
    try:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            missing = EXPECTED_HEADERS[filename] - set(reader.fieldnames or [])
            if missing:
                raise ValidationError(f"{filename} is missing columns: {', '.join(sorted(missing))}")
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        raise ValidationError(f"cannot read {filename}: {type(exc).__name__}") from None
    if not rows:
        raise ValidationError(f"{filename} contains no data rows")
    return rows


def _number(row: dict[str, str], field: str, filename: str, *, integer: bool = False) -> float:
    try:
        value = int(row.get(field, "")) if integer else float(row.get(field, ""))
    except (TypeError, ValueError):
        raise ValidationError(f"{filename}: {field} is not a valid number") from None
    if not math.isfinite(value) or value < 0:
        raise ValidationError(f"{filename}: {field} must be finite and non-negative")
    return float(value)


def validate_reports(report_dir: Path) -> dict[str, Any]:
    report_dir = report_dir.resolve()
    data = {filename: _read_csv(report_dir, filename) for filename in EXPECTED_HEADERS}

    weekly = data["01_weekly_volume_backlog.csv"]
    created = sum(_number(row, "tickets_created", "01_weekly_volume_backlog.csv", integer=True) for row in weekly)
    resolved_weekly = sum(_number(row, "tickets_resolved", "01_weekly_volume_backlog.csv", integer=True) for row in weekly)
    cumulative = _number(weekly[-1], "cumulative_created", "01_weekly_volume_backlog.csv", integer=True)
    if (created, resolved_weekly, cumulative) != (20, 13, 20):
        raise ValidationError("weekly volume totals do not reconcile to the 20-ticket fixture")

    sla = data["02_sla_performance.csv"]
    if len(sla) != 4:
        raise ValidationError("SLA report must contain one row for each of four priorities")
    sla_totals = tuple(sum(_number(row, col, "02_sla_performance.csv", integer=True) for row in sla)
                       for col in ("total_tickets", "responded", "resolved"))
    if sla_totals != (20, 18, 13):
        raise ValidationError("SLA denominators do not reconcile to the fixture")
    for row in sla:
        for field in ("first_response_sla_pct", "resolution_sla_pct"):
            value = row[field]
            if value and not 0 <= float(value) <= 100:
                raise ValidationError(f"02_sla_performance.csv: {field} must be between 0 and 100")

    workload = data["03_agent_workload.csv"]
    if len(workload) != 4:
        raise ValidationError("workload report must contain all four agents")
    assigned = sum(_number(row, "assigned_total", "03_agent_workload.csv", integer=True) for row in workload)
    active = sum(_number(row, "active_queue", "03_agent_workload.csv", integer=True) for row in workload)
    if (assigned, active) != (20, 7):
        raise ValidationError("agent workload does not reconcile to 20 assigned and 7 active tickets")

    resolution = data["04_resolution_time_by_priority.csv"]
    if len(resolution) != 4:
        raise ValidationError("resolution-time report must contain four priorities")
    resolved = sum(_number(row, "resolved_count", "04_resolution_time_by_priority.csv", integer=True) for row in resolution)
    if resolved != 13:
        raise ValidationError("resolution-time counts do not reconcile to 13 resolved tickets")
    for row in resolution:
        average = _number(row, "avg_hours", "04_resolution_time_by_priority.csv")
        median = _number(row, "median_hours", "04_resolution_time_by_priority.csv")
        p90 = _number(row, "p90_hours", "04_resolution_time_by_priority.csv")
        if p90 < median or median < 0 or average < 0:
            raise ValidationError("resolution-time percentiles are inconsistent")

    backlog = data["05_backlog_age.csv"]
    if len(backlog) != 4:
        raise ValidationError("backlog report must contain four priority groups")
    total_backlog = sum(_number(row, "backlog", "05_backlog_age.csv", integer=True) for row in backlog)
    for row in backlog:
        bands = sum(_number(row, field, "05_backlog_age.csv", integer=True)
                    for field in ("under_24h", "age_24_72h", "over_72h"))
        if bands != _number(row, "backlog", "05_backlog_age.csv", integer=True):
            raise ValidationError("backlog age bands do not reconcile to the backlog count")
    if total_backlog != 7:
        raise ValidationError("backlog report does not reconcile to seven active tickets")

    quality = data["06_data_quality.csv"]
    if len(quality) != 5:
        raise ValidationError("data-quality report must contain all five expected checks")
    failures = sum(_number(row, "failures", "06_data_quality.csv", integer=True) for row in quality)
    if failures:
        failed = [row["check_name"] for row in quality if int(row["failures"]) > 0]
        raise ValidationError(f"data-quality checks reported failures: {', '.join(failed)}")

    return {"status": "passed", "reports_checked": len(data),
            "rows_checked": sum(len(rows) for rows in data.values()), "agents": 4,
            "tickets": 20, "responded": 18, "resolved": 13,
            "active_backlog": 7, "data_quality_failures": 0}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = validate_reports(args.report_dir)
    except (OSError, ValidationError) as exc:
        print(f"Analytics validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"ANALYTICS VALIDATION PASSED: {result['reports_checked']} SQL reports · "
          f"{result['rows_checked']} rows · {result['tickets']} tickets · "
          f"{result['data_quality_failures']} data-quality failures")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
