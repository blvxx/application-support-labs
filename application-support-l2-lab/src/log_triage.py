#!/usr/bin/env python3
"""Evidence-first JSONL log triage for synthetic Application Support incidents.

The tool is intentionally read-only: it parses a local file and writes a report
to stdout. It never connects to services or changes application state.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class Event:
    timestamp: str
    level: str
    service: str
    endpoint: str
    status: int | None
    duration_ms: float | None
    request_id: str | None
    message: str


def percentile(values: list[float], percentile_rank: float) -> float | None:
    """Return a documented nearest-rank percentile; None for an empty sample."""
    if not values:
        return None
    if not 0 < percentile_rank <= 100:
        raise ValueError("percentile_rank must be in (0, 100]")
    ordered = sorted(values)
    rank = max(1, math.ceil((percentile_rank / 100) * len(ordered)))
    return round(ordered[rank - 1], 2)


def rate_percent(numerator: int, denominator: int) -> float | None:
    """Return a percentage without inventing a value for a zero denominator."""
    if denominator == 0:
        return None
    return round((numerator / denominator) * 100, 2)


def parse_event(raw: dict[str, Any]) -> Event:
    """Validate and normalize one JSON object; reject malformed field types."""
    status = raw.get("status")
    duration = raw.get("duration_ms")
    if status is not None and (isinstance(status, bool) or not isinstance(status, int)):
        raise ValueError("status must be an integer or null")
    if duration is not None and (
        isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration < 0
    ):
        raise ValueError("duration_ms must be a non-negative number or null")
    for key in ("timestamp", "level", "service", "endpoint", "message"):
        if not isinstance(raw.get(key), str):
            raise ValueError(f"{key} must be a string")
    request_id = raw.get("request_id")
    if request_id is not None and not isinstance(request_id, str):
        raise ValueError("request_id must be a string or null")
    return Event(
        timestamp=raw["timestamp"],
        level=raw["level"].upper(),
        service=raw["service"],
        endpoint=raw["endpoint"],
        status=status,
        duration_ms=float(duration) if duration is not None else None,
        request_id=request_id,
        message=raw["message"],
    )


def load_events(path: Path) -> tuple[list[Event], list[str]]:
    events: list[Event] = []
    issues: list[str] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                if not isinstance(raw, dict):
                    raise ValueError("each JSONL row must be an object")
                events.append(parse_event(raw))
            except (json.JSONDecodeError, ValueError) as exc:
                issues.append(f"line {line_number}: {exc}")
    return events, issues


def analyze(events: Iterable[Event], slow_ms: float, request_id: str | None = None) -> dict[str, Any]:
    rows = list(events)
    if request_id:
        rows = [row for row in rows if row.request_id == request_id]

    statuses = Counter(str(row.status) for row in rows if row.status is not None)
    levels = Counter(row.level for row in rows)
    by_endpoint: dict[str, list[Event]] = defaultdict(list)
    for row in rows:
        by_endpoint[row.endpoint].append(row)

    latencies = [row.duration_ms for row in rows if row.duration_ms is not None]
    status_rows = [row for row in rows if row.status is not None]
    errors = [row for row in status_rows if row.status >= 500]
    slow = [row for row in rows if row.duration_ms is not None and row.duration_ms >= slow_ms]

    endpoint_summary = {}
    for endpoint, endpoint_rows in sorted(by_endpoint.items()):
        durations = [row.duration_ms for row in endpoint_rows if row.duration_ms is not None]
        endpoint_statuses = [row for row in endpoint_rows if row.status is not None]
        endpoint_errors = sum(1 for row in endpoint_statuses if row.status >= 500)
        endpoint_summary[endpoint] = {
            "events": len(endpoint_rows),
            "http_5xx": endpoint_errors,
            "http_5xx_rate_percent": rate_percent(endpoint_errors, len(endpoint_statuses)),
            "slow_events": sum(1 for row in endpoint_rows if row.duration_ms is not None and row.duration_ms >= slow_ms),
            "avg_duration_ms": round(statistics.fmean(durations), 2) if durations else None,
            "p95_duration_ms": percentile(durations, 95),
        }

    evidence = []
    if errors:
        evidence.append(f"{len(errors)} event(s) returned HTTP 5xx")
    if slow:
        evidence.append(f"{len(slow)} event(s) met the slow threshold ({slow_ms:g} ms)")
    if any(row.level in {"ERROR", "CRITICAL"} for row in rows):
        evidence.append("ERROR/CRITICAL log levels are present")
    if not evidence:
        evidence.append("No 5xx, slow-event or ERROR/CRITICAL pattern detected in the selected rows")

    return {
        "filters": {"request_id": request_id, "slow_threshold_ms": slow_ms},
        "summary": {
            "events": len(rows),
            "http_statuses": dict(sorted(statuses.items())),
            "log_levels": dict(sorted(levels.items())),
            "http_5xx": len(errors),
            "http_5xx_rate_percent": rate_percent(len(errors), len(status_rows)),
            "slow_events": len(slow),
            "avg_duration_ms": round(statistics.fmean(latencies), 2) if latencies else None,
            "p95_duration_ms": percentile(latencies, 95),
            "latency_sample_count": len(latencies),
            "http_status_sample_count": len(status_rows),
        },
        "endpoints": endpoint_summary,
        "evidence": evidence,
        "matched_events": [asdict(row) for row in rows],
        "interpretation": "Evidence summary only. Confirm causality with traces, dependency health, deployment history and data checks before declaring root cause. Percentiles and rates are descriptive for this selected sample, not statistically valid SLOs.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="Path to a local JSON Lines log file")
    parser.add_argument("--request-id", help="Limit analysis to one correlation/request ID")
    parser.add_argument("--slow-ms", type=float, default=1000.0, help="Slow request threshold (default: 1000)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    args = parser.parse_args()
    if args.slow_ms < 0:
        parser.error("--slow-ms must be non-negative")
    if not args.input.is_file():
        parser.error(f"input file does not exist: {args.input}")

    events, issues = load_events(args.input)
    report = analyze(events, args.slow_ms, args.request_id)
    report["input_issues"] = issues
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        summary = report["summary"]
        print("APPLICATION SUPPORT — LOG TRIAGE")
        print(f"Events: {summary['events']} | HTTP 5xx: {summary['http_5xx']} ({summary['http_5xx_rate_percent']}%) | Slow: {summary['slow_events']}")
        print(f"Average duration: {summary['avg_duration_ms']} ms | p95: {summary['p95_duration_ms']} ms")
        for item in report["evidence"]:
            print(f"- {item}")
        for issue in issues:
            print(f"INPUT WARNING: {issue}", file=sys.stderr)
        print(report["interpretation"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
