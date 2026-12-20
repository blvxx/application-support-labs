"""Collect a privacy-conscious FinTech support diagnostic and handover report."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import make_url

MAX_LOG_EVENTS = 20_000
MAX_RESPONSE_BYTES = 1_000_000
MAX_ITERATIONS = 50
SAFE_CORRELATION_ID = re.compile(r"^(?:corr|req|trace)-[A-Za-z0-9._:-]{1,72}$")
SAFE_EVENT_NAME = re.compile(r"^[a-z][a-z0-9_-]{0,30}\\.[a-z][a-z0-9_.-]{0,45}$")
SAFE_LEVELS = {"DEBUG", "INFO", "WARNING", "WARN", "ERROR", "CRITICAL"}

FINANCIAL_P1_CODES = {
    "possible_duplicate_paid_payments",
    "paid_payment_missing_ledger",
    "unpaid_payment_has_ledger",
    "invalid_ledger_journal_lines",
    "unbalanced_ledger_journal",
    "ledger_payment_amount_mismatch",
}


def _safe_base_url(value: str) -> str:
    parsed = urlsplit(value)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.netloc
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("base URL must be an http(s) URL without credentials, query or fragment")
    return value.rstrip("/")


def _request_json(url: str, timeout: float) -> tuple[int, dict]:
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "FintechSupportDiagnostics/1.0",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            status_code = int(response.status)
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        return int(exc.code), {}
    except (URLError, TimeoutError, OSError) as exc:
        raise ConnectionError(type(exc).__name__) from None

    if len(raw) > MAX_RESPONSE_BYTES:
        raise ValueError("API response exceeded the diagnostic size limit")
    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return status_code, {}
    return status_code, payload if isinstance(payload, dict) else {}


def _sanitize_finding(item: dict) -> dict:
    """Keep only operational identifiers and numeric fields; omit customer data."""
    safe: dict[str, object] = {}
    code = item.get("code")
    if isinstance(code, str) and re.fullmatch(r"[a-z0-9_]{1,80}", code):
        safe["code"] = code
    for field in ("payment_id", "amount_minor", "candidate_count", "age_minutes", "threshold_minutes"):
        value = item.get(field)
        if type(value) is int and value >= 0:
            safe[field] = value
    payment_ids = item.get("payment_ids")
    if isinstance(payment_ids, list):
        safe["payment_ids"] = [
            value for value in payment_ids[:20] if type(value) is int and value >= 0
        ]
    currency = item.get("currency")
    if isinstance(currency, str) and re.fullmatch(r"[A-Z]{3}", currency):
        safe["currency"] = currency
    return safe


def probe_api(base_url: str, timeout: float = 3.0, iterations: int = 1) -> dict:
    base = _safe_base_url(base_url)
    checks: dict[str, dict] = {}

    for endpoint, expected in (("/health", "ok"), ("/health/ready", "ready")):
        durations: list[float] = []
        last_status = None
        last_body: dict = {}
        error_type = None
        for _ in range(iterations):
            started = time.perf_counter()
            try:
                last_status, last_body = _request_json(f"{base}{endpoint}", timeout)
            except (ConnectionError, ValueError) as exc:
                error_type = type(exc).__name__
                break
            durations.append((time.perf_counter() - started) * 1000)
        healthy = (
            error_type is None
            and last_status == 200
            and last_body.get("status") == expected
        )
        checks[endpoint] = {
            "status": "healthy" if healthy else "unhealthy",
            "http_status": last_status,
            "iterations": len(durations),
            "latency_ms_median": round(median(durations), 2) if durations else None,
            "latency_ms_max": round(max(durations), 2) if durations else None,
        }
        if error_type:
            checks[endpoint]["error_type"] = error_type

    try:
        status_code, body = _request_json(f"{base}/ops/reconciliation", timeout)
        findings = body.get("findings", [])
        safe_findings = [
            _sanitize_finding(item)
            for item in findings[:200]
            if isinstance(item, dict)
        ] if isinstance(findings, list) else []
        finding_counts = dict(Counter(
            item["code"] for item in safe_findings if "code" in item
        ))
        checks["/ops/reconciliation"] = {
            "status": (
                "healthy"
                if status_code == 200 and body.get("status") == "ok" and not safe_findings
                else "issues_found" if status_code == 200 and body.get("status") == "issues_found"
                else "unhealthy"
            ),
            "http_status": status_code,
            "finding_counts": finding_counts,
            "findings": safe_findings,
        }
    except (ConnectionError, ValueError) as exc:
        checks["/ops/reconciliation"] = {
            "status": "unavailable",
            "error_type": type(exc).__name__,
        }

    return {"status": "healthy" if all(
        item["status"] == "healthy" for item in checks.values()
    ) else "issues_found", "checks": checks}


def summarize_logs(log_path: Path) -> dict:
    levels: Counter[str] = Counter()
    events: Counter[str] = Counter()
    correlation_ids: set[str] = set()
    count = 0
    try:
        with log_path.open(encoding="utf-8") as source:
            for line_number, line in enumerate(source, start=1):
                if not line.strip():
                    continue
                count += 1
                if count > MAX_LOG_EVENTS:
                    raise ValueError("log event limit exceeded")
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    raise ValueError(f"invalid JSON on line {line_number}") from None
                if not isinstance(event, dict):
                    raise ValueError(f"expected a JSON object on line {line_number}")
                raw_level = str(event.get("level", "UNKNOWN")).upper()[:16]
                level = raw_level if raw_level in SAFE_LEVELS else "OTHER"
                raw_event_name = event.get("event", "unknown")
                event_name = (
                    raw_event_name
                    if isinstance(raw_event_name, str)
                    and SAFE_EVENT_NAME.fullmatch(raw_event_name)
                    else "other"
                )
                levels[level] += 1
                events[event_name] += 1
                if level in {"ERROR", "WARNING", "WARN"}:
                    correlation_id = event.get("correlation_id")
                    if (
                        isinstance(correlation_id, str)
                        and SAFE_CORRELATION_ID.fullmatch(correlation_id)
                    ):
                        correlation_ids.add(correlation_id)
    except (OSError, ValueError) as exc:
        return {
            "status": "unavailable",
            "error_type": type(exc).__name__,
        }

    return {
        "status": "available",
        "event_count": count,
        "levels": dict(sorted(levels.items())),
        "top_events": [
            {"event": event, "count": amount}
            for event, amount in events.most_common(10)
        ],
        "correlation_ids": sorted(correlation_ids)[:20],
    }


def inspect_database_read_only(database_url: str, timeout: float = 3.0) -> dict:
    """Count known tables without issuing writes or exposing connection details."""
    try:
        parsed = make_url(database_url)
        if parsed.drivername.startswith("sqlite"):
            database = parsed.database
            if not database or database == ":memory:":
                return {"status": "unavailable", "error_type": "ReadOnlyFileDatabaseRequired"}
            path = Path(database).expanduser().resolve()
            if not path.is_file():
                return {"status": "unavailable", "error_type": "DatabaseFileNotFound"}
            uri = f"file:{quote(path.as_posix())}?mode=ro"
            connection = sqlite3.connect(uri, uri=True, timeout=timeout)
            try:
                connection.execute("PRAGMA query_only = ON")
                connection.execute("SELECT 1").fetchone()
                tables = {
                    row[0] for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
                counts = {}
                for table in ("payments", "webhook_events", "ledger_entries"):
                    if table in tables:
                        counts[table] = int(
                            connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                        )
            finally:
                connection.close()
            return {"status": "available", "engine": "sqlite", "table_counts": counts}

        if not parsed.drivername.startswith("postgresql"):
            return {"status": "unsupported", "error_type": "UnsupportedDatabaseDriver"}

        engine = create_engine(database_url, pool_pre_ping=True, connect_args={"connect_timeout": int(timeout)})
        try:
            with engine.connect() as connection:
                connection.exec_driver_sql("SET TRANSACTION READ ONLY")
                connection.execute(text("SELECT 1"))
                tables = set(inspect(connection).get_table_names())
                counts = {}
                for table in ("payments", "webhook_events", "ledger_entries"):
                    if table in tables:
                        counts[table] = int(
                            connection.execute(text(f'SELECT COUNT(*) FROM "{table}"')).scalar_one()
                        )
            return {"status": "available", "engine": "postgresql", "table_counts": counts}
        finally:
            engine.dispose()
    except Exception as exc:  # Do not leak driver messages, URLs or credentials into reports.
        return {"status": "unavailable", "error_type": type(exc).__name__}


def classify_priority(report: dict) -> dict:
    priority = "P4"
    priority_order = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
    reasons: list[str] = []
    recommendations: list[str] = []

    def raise_priority(candidate: str) -> None:
        nonlocal priority
        if priority_order[candidate] < priority_order[priority]:
            priority = candidate

    api = report.get("api", {})
    for endpoint, check in api.get("checks", {}).items():
        if endpoint in {"/health", "/health/ready"} and check.get("status") != "healthy":
            raise_priority("P1")
            reasons.append(f"API health check failed: {endpoint}")
            recommendations.append("Check process/container status, recent deployment and service logs.")
        if endpoint == "/ops/reconciliation" and check.get("status") in {"unhealthy", "unavailable"}:
            raise_priority("P2")
            reasons.append("Payment reconciliation endpoint is unavailable.")
            recommendations.append("Verify database readiness and inspect API errors before retrying.")

    for finding in api.get("checks", {}).get("/ops/reconciliation", {}).get("findings", []):
        code = finding.get("code")
        if code in FINANCIAL_P1_CODES:
            priority = "P1"
            reasons.append(f"Financial integrity candidate detected: {code}")
        elif code == "stale_pending_payment":
            if priority not in {"P1"}:
                raise_priority("P2")
            reasons.append("A payment remains pending beyond the triage threshold.")
        if code == "possible_duplicate_paid_payments":
            recommendations.append("Compare provider transaction IDs and settlement evidence before any refund or reversal.")
        elif code == "stale_pending_payment":
            recommendations.append("Check provider webhook delivery history; retry only after confirming the original event and current state.")
        elif code in FINANCIAL_P1_CODES:
            recommendations.append("Preserve payment, journal and source-event evidence; request a reviewed corrective/reversal journal.")

    logs = report.get("logs", {})
    levels = logs.get("levels", {})
    error_count = int(levels.get("ERROR", 0))
    warning_count = int(levels.get("WARNING", 0)) + int(levels.get("WARN", 0))
    if error_count:
        if priority not in {"P1"}:
            priority = "P2"
        reasons.append(f"{error_count} ERROR log event(s) found.")
        recommendations.append("Group errors by correlation ID and compare timestamps with the affected API requests.")
    elif warning_count and priority == "P4":
        priority = "P3"
        reasons.append(f"{warning_count} WARNING log event(s) found.")
        recommendations.append("Review warning events and confirm whether retries or upstream degradation are expected.")

    if report.get("database", {}).get("status") == "unavailable":
        raise_priority("P2")
        reasons.append("Configured database diagnostics could not complete.")
        recommendations.append("Verify database reachability and credentials without sharing connection strings.")

    if not reasons:
        reasons.append("No high-priority issue was detected by the configured checks.")
        recommendations.append("Continue normal monitoring and retain this diagnostic snapshot as a baseline.")

    order = {"P1": 1, "P2": 2, "P3": 3, "P4": 4}
    unique_recommendations = list(dict.fromkeys(recommendations))
    return {
        "priority": priority,
        "priority_label": {
            "P1": "Urgent — service or financial-integrity risk",
            "P2": "High — investigate promptly",
            "P3": "Normal — review warnings",
            "P4": "Informational — no issue detected",
        }[priority],
        "reasons": list(dict.fromkeys(reasons)),
        "recommended_actions": unique_recommendations,
        "sort_order": order[priority],
    }


def build_report(
    base_url: str | None,
    database_url: str | None,
    log_path: Path | None,
    timeout: float = 3.0,
    iterations: int = 1,
) -> dict:
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "read-only diagnostic snapshot",
        "automatic_recovery": False,
        "api": probe_api(base_url, timeout, iterations) if base_url else {"status": "not_configured", "checks": {}},
        "database": inspect_database_read_only(database_url, timeout) if database_url else {"status": "not_configured"},
        "logs": summarize_logs(log_path) if log_path else {"status": "not_configured"},
    }
    report["triage"] = classify_priority(report)
    return report


def render_handover(report: dict) -> str:
    triage = report["triage"]
    lines = [
        "# FinTech Support Diagnostic Handover",
        "",
        f"- Generated (UTC): {report['generated_at']}",
        f"- Priority: **{triage['priority']} — {triage['priority_label']}**",
        "- Mode: read-only; no recovery actions performed",
        "",
        "## Summary",
        *[f"- {reason}" for reason in triage["reasons"]],
        "",
        "## Checks",
    ]
    for name, result in report["api"].get("checks", {}).items():
        lines.append(f"- API {name}: {result.get('status')} (HTTP {result.get('http_status', 'n/a')})")
    lines.append(f"- Database: {report['database'].get('status')}")
    lines.append(f"- Logs: {report['logs'].get('status')}")
    if report["database"].get("table_counts"):
        counts = ", ".join(
            f"{table}={count}"
            for table, count in sorted(report["database"]["table_counts"].items())
        )
        lines.append(f"- Read-only row counts: {counts}")
    if report["logs"].get("levels"):
        counts = ", ".join(
            f"{level}={count}"
            for level, count in sorted(report["logs"]["levels"].items())
        )
        lines.append(f"- Log levels: {counts}")
    if report["logs"].get("correlation_ids"):
        lines.append(f"- Correlation IDs to inspect: {', '.join(report['logs']['correlation_ids'])}")
    findings = report["api"].get("checks", {}).get("/ops/reconciliation", {}).get("findings", [])
    if findings:
        lines.extend(["", "## Reconciliation findings"])
        for finding in findings:
            details = ", ".join(
                f"{key}={value}" for key, value in finding.items() if key != "code"
            )
            lines.append(f"- {finding.get('code')}: {details or 'see JSON report'}")
    lines.extend(["", "## Recommended next actions"])
    lines.extend(f"{index}. {action}" for index, action in enumerate(triage["recommended_actions"], start=1))
    lines.extend([
        "",
        "## Evidence boundaries",
        "- Raw log messages, customer references, signatures and database credentials are not included.",
        "- Duplicate and stale-pending signals are candidates, not proof of external payment or webhook behavior.",
        "- Confirm provider-side transaction and delivery records before any refund, replay or ledger correction.",
        "",
    ])
    return "\n".join(lines)


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> int:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Build a read-only FinTech support diagnostic and L2 handover"
    )
    parser.add_argument("--base-url", help="API base URL, e.g. http://localhost:8000")
    parser.add_argument("--database-url", help="Optional PostgreSQL or existing SQLite URL; never printed")
    parser.add_argument(
        "--logfile",
        type=Path,
        default=project_root / "samples" / "payment-api.log",
        help="JSONL log file (default: synthetic sample dataset)",
    )
    parser.add_argument("--no-logs", action="store_true", help="Skip JSONL log analysis")
    parser.add_argument("--timeout", type=float, default=3.0, help="Network/database timeout in seconds (1–15)")
    parser.add_argument("--iterations", type=int, default=1, help="Read-only API health probe repetitions (1–50)")
    parser.add_argument("--json-output", type=Path, help="Write the machine-readable report")
    parser.add_argument("--markdown-output", type=Path, help="Write the L2 handover Markdown")
    parser.add_argument("--strict", action="store_true", help="Exit with code 2 when priority is P1 or P2")
    args = parser.parse_args()

    if not 1 <= args.timeout <= 15:
        parser.error("--timeout must be between 1 and 15 seconds")
    if not 1 <= args.iterations <= MAX_ITERATIONS:
        parser.error(f"--iterations must be between 1 and {MAX_ITERATIONS}")

    try:
        report = build_report(
            base_url=args.base_url,
            database_url=args.database_url,
            log_path=None if args.no_logs else args.logfile,
            timeout=args.timeout,
            iterations=args.iterations,
        )
        markdown = render_handover(report)
        if args.json_output:
            _write_text(args.json_output, json.dumps(report, indent=2, sort_keys=True) + "\n")
        if args.markdown_output:
            _write_text(args.markdown_output, markdown)
        if not args.markdown_output:
            print(markdown, end="")
        return 2 if args.strict and report["triage"]["priority"] in {"P1", "P2"} else 0
    except (OSError, ValueError) as exc:
        print(f"Diagnostic collection failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
