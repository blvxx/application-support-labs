"""Execute the synthetic payment QA suite against a loopback-only local API."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import http.client
import ipaddress
import json
import math
import os
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable
from urllib.parse import urlsplit

MAX_RESPONSE_BYTES = 512_000
MAX_TIMEOUT_SECONDS = 30.0
SNAPSHOT_FIELDS = (
    "payments_checked",
    "journals_checked",
    "ledger_entries_checked",
    "webhook_events_checked",
)


class RunnerError(RuntimeError):
    """Raised when a safe run cannot be started or continued."""


@dataclass(frozen=True)
class ApiResponse:
    status_code: int
    payload: dict


Requester = Callable[
    [str, int, str, str, bytes | None, dict[str, str], float],
    ApiResponse,
]


@dataclass
class CaseEvidence:
    send: Callable[[str, str, bytes | None, dict[str, str] | None], ApiResponse]
    http_statuses: list[int] = field(default_factory=list)
    checks: list[str] = field(default_factory=list)
    payment_ids: list[int] = field(default_factory=list)

    def request(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> ApiResponse:
        response = self.send(method, path, body, headers or {})
        self.http_statuses.append(response.status_code)
        return response

    def expect_status(self, response: ApiResponse, expected: int, label: str) -> None:
        if response.status_code != expected:
            raise AssertionError(f"{label}: expected HTTP {expected}, got {response.status_code}")
        self.checks.append(f"{label}: HTTP {expected}")

    def check(self, condition: bool, message: str) -> None:
        if not condition:
            raise AssertionError(message)
        self.checks.append(message)


def validate_base_url(value: str) -> tuple[str, int, str]:
    """Accept only a plain HTTP URL with a literal IPv4/IPv6 loopback address."""
    try:
        parsed = urlsplit(value)
        parsed_port = parsed.port
        port = 80 if parsed_port is None else parsed_port
    except ValueError:
        raise ValueError("base URL has an invalid port") from None

    if (
        parsed.scheme != "http"
        or not parsed.netloc
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("use a plain local HTTP URL without credentials, path, query or fragment")

    host = parsed.hostname
    if not host:
        raise ValueError("base URL must contain a loopback IP address")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        raise ValueError("use a literal loopback IP address such as 127.0.0.1 or ::1") from None
    if not address.is_loopback:
        raise ValueError("remote hosts are blocked; the QA runner only accepts loopback IPs")
    if not 1 <= port <= 65535:
        raise ValueError("base URL port is out of range")

    display_host = f"[{host}]" if address.version == 6 else host
    return host, port, f"http://{display_host}:{port}"


def request_api(
    host: str,
    port: int,
    method: str,
    path: str,
    body: bytes | None,
    headers: dict[str, str],
    timeout: float,
) -> ApiResponse:
    """Send one HTTP request; http.client does not follow redirects."""
    connection = http.client.HTTPConnection(host, port, timeout=timeout)
    request_headers = {
        "Accept": "application/json",
        "User-Agent": "FintechLocalQARunner/1.0",
    }
    request_headers.update(headers)
    try:
        connection.request(method, path, body=body, headers=request_headers)
        response = connection.getresponse()
        raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise RunnerError("API response exceeded the configured size limit")
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            payload = {}
        return ApiResponse(
            status_code=int(response.status),
            payload=payload if isinstance(payload, dict) else {},
        )
    except RunnerError:
        raise
    except (OSError, TimeoutError, http.client.HTTPException) as exc:
        raise RunnerError(f"local API request failed ({type(exc).__name__})") from None
    finally:
        connection.close()


def _snapshot(context: CaseEvidence) -> dict[str, int]:
    response = context.request("GET", "/ops/reconciliation")
    context.expect_status(response, 200, "read-only state snapshot")
    snapshot: dict[str, int] = {}
    for field_name in SNAPSHOT_FIELDS:
        value = response.payload.get(field_name)
        if type(value) is not int or value < 0:
            raise AssertionError(f"reconciliation snapshot is missing {field_name}")
        snapshot[field_name] = value
    return snapshot


def _create_payment(context: CaseEvidence, run_key: str, label: str) -> int:
    reference = f"QA-{run_key}-{label}"
    response = context.request(
        "POST",
        "/payments",
        json.dumps(
            {"customer_reference": reference, "amount_minor": 12500, "currency": "RUB"},
            separators=(",", ":"),
        ).encode("utf-8"),
        {"Content-Type": "application/json"},
    )
    context.expect_status(response, 201, "create synthetic payment")
    payment_id = response.payload.get("id")
    if type(payment_id) is not int or payment_id <= 0:
        raise AssertionError("payment creation did not return a valid ID")
    context.payment_ids.append(payment_id)
    return payment_id


def _payment_status(context: CaseEvidence, payment_id: int, expected: str) -> None:
    response = context.request("GET", f"/payments/{payment_id}")
    context.expect_status(response, 200, "read payment state")
    context.check(
        response.payload.get("status") == expected,
        f"payment state is {expected}",
    )


def _signed_headers(body: bytes, secret: str) -> dict[str, str]:
    digest = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return {
        "Content-Type": "application/json",
        "X-Signature": f"sha256={digest}",
    }


def _execute_case(
    results: list[dict],
    identifier: str,
    name: str,
    send: Callable[[str, str, bytes | None, dict[str, str] | None], ApiResponse],
    action: Callable[[CaseEvidence], None],
) -> None:
    context = CaseEvidence(send=send)
    result = {
        "id": identifier,
        "name": name,
        "status": "FAIL",
        "http_statuses": context.http_statuses,
        "payment_ids": context.payment_ids,
        "checks": context.checks,
    }
    try:
        action(context)
        result["status"] = "PASS"
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        context.checks.append(f"Execution stopped ({type(exc).__name__}).")
    results.append(result)


def run_scenario_suite(
    base_url: str,
    webhook_secret: str,
    timeout: float = 5.0,
    requester: Requester | None = None,
) -> dict:
    if not webhook_secret:
        raise ValueError("the local WEBHOOK_SECRET environment variable is required")
    if not math.isfinite(timeout) or not 0 < timeout <= MAX_TIMEOUT_SECONDS:
        raise ValueError(f"timeout must be between 0 and {MAX_TIMEOUT_SECONDS:g} seconds")

    host, port, safe_base_url = validate_base_url(base_url)
    transport = requester or request_api

    def send(
        method: str,
        path: str,
        body: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> ApiResponse:
        return transport(host, port, method, path, body, headers or {}, timeout)

    # Read-only preflight: refuse to write if the local service is not ready.
    health = send("GET", "/health")
    ready = send("GET", "/health/ready")
    if health.status_code != 200 or health.payload.get("status") != "ok":
        raise RunnerError("local API health preflight failed; no QA writes were sent")
    if ready.status_code != 200 or ready.payload.get("status") != "ready":
        raise RunnerError("local API readiness preflight failed; no QA writes were sent")

    started = datetime.now(timezone.utc)
    run_key = uuid.uuid4().hex[:12]
    results: list[dict] = []

    def baseline(context: CaseEvidence) -> None:
        before = _snapshot(context)
        payment_id = _create_payment(context, run_key, "BASELINE")
        _payment_status(context, payment_id, "pending")
        after = _snapshot(context)
        context.check(
            after["payments_checked"] == before["payments_checked"] + 1,
            "exactly one payment was persisted",
        )
        context.check(
            after["ledger_entries_checked"] == before["ledger_entries_checked"],
            "no ledger entries were created for a pending payment",
        )

    _execute_case(results, "PAY-001", "Create a valid payment", send, baseline)

    invalid_payloads = [
        (
            "PAY-002",
            "Reject zero amount",
            {"customer_reference": f"QA-{run_key}-ZERO", "amount_minor": 0, "currency": "RUB"},
        ),
        (
            "PAY-003",
            "Reject fractional amount",
            {"customer_reference": f"QA-{run_key}-FRACTION", "amount_minor": 125.5, "currency": "RUB"},
        ),
        (
            "PAY-004",
            "Reject boolean amount",
            {"customer_reference": f"QA-{run_key}-BOOL", "amount_minor": True, "currency": "RUB"},
        ),
        (
            "PAY-005",
            "Reject blank customer reference",
            {"customer_reference": "   ", "amount_minor": 12500, "currency": "RUB"},
        ),
        (
            "PAY-006",
            "Reject unsupported currency format",
            {"customer_reference": f"QA-{run_key}-CURRENCY", "amount_minor": 12500, "currency": "rub"},
        ),
    ]

    for identifier, name, payload in invalid_payloads:
        def invalid_payment(context: CaseEvidence, current_payload: dict = payload) -> None:
            before = _snapshot(context)
            response = context.request(
                "POST",
                "/payments",
                json.dumps(current_payload, separators=(",", ":")).encode("utf-8"),
                {"Content-Type": "application/json"},
            )
            after = _snapshot(context)
            context.expect_status(response, 422, "validation rejection")
            context.check(after == before, "rejected request did not change persisted row counts")

        _execute_case(results, identifier, name, send, invalid_payment)

    def invalid_signature(context: CaseEvidence) -> None:
        payment_id = _create_payment(context, run_key, "BAD-SIGNATURE")
        before = _snapshot(context)
        body = json.dumps(
            {"event_id": f"evt-qa-{run_key}-bad-signature", "payment_id": payment_id, "status": "paid"},
            separators=(",", ":"),
        ).encode("utf-8")
        response = context.request(
            "POST",
            "/webhooks/payment-status",
            body,
            {"Content-Type": "application/json", "X-Signature": "sha256=" + ("0" * 64)},
        )
        _payment_status(context, payment_id, "pending")
        after = _snapshot(context)
        context.expect_status(response, 401, "invalid signature rejection")
        context.check(after == before, "invalid signature created no webhook or ledger rows")

    _execute_case(
        results, "WH-001", "Reject invalid webhook signature", send, invalid_signature
    )

    def unknown_payment(context: CaseEvidence) -> None:
        before = _snapshot(context)
        body = json.dumps(
            {
                "event_id": f"evt-qa-{run_key}-unknown",
                "payment_id": 2147483647,
                "status": "paid",
            },
            separators=(",", ":"),
        ).encode("utf-8")
        response = context.request(
            "POST",
            "/webhooks/payment-status",
            body,
            _signed_headers(body, webhook_secret),
        )
        after = _snapshot(context)
        context.expect_status(response, 404, "unknown payment rejection")
        context.check(after == before, "unknown payment created no webhook or ledger rows")

    _execute_case(results, "WH-002", "Reject unknown payment", send, unknown_payment)

    def malformed_webhook(context: CaseEvidence) -> None:
        before = _snapshot(context)
        body = b'{"event_id":'
        response = context.request(
            "POST",
            "/webhooks/payment-status",
            body,
            _signed_headers(body, webhook_secret),
        )
        after = _snapshot(context)
        context.expect_status(response, 422, "malformed signed JSON rejection")
        context.check(after == before, "malformed payload did not change persisted row counts")

    _execute_case(
        results, "WH-003", "Reject malformed signed JSON", send, malformed_webhook
    )

    def retry_burst(context: CaseEvidence) -> None:
        payment_id = _create_payment(context, run_key, "RETRY-BURST")
        before = _snapshot(context)
        body = json.dumps(
            {
                "event_id": f"evt-qa-{run_key}-retry",
                "payment_id": payment_id,
                "status": "paid",
            },
            separators=(",", ":"),
        ).encode("utf-8")
        headers = _signed_headers(body, webhook_secret)

        for attempt in range(10):
            response = context.request("POST", "/webhooks/payment-status", body, headers)
            context.expect_status(response, 200, f"webhook delivery {attempt + 1}")
            context.check(
                response.payload.get("status") == "accepted",
                f"webhook delivery {attempt + 1} was accepted",
            )
            context.check(
                response.payload.get("duplicate") is (attempt > 0),
                f"webhook delivery {attempt + 1} has the expected duplicate flag",
            )

        _payment_status(context, payment_id, "paid")
        after = _snapshot(context)
        context.check(
            after["ledger_entries_checked"] == before["ledger_entries_checked"] + 2,
            "one successful settlement created exactly two ledger lines",
        )
        context.check(
            after["journals_checked"] == before["journals_checked"] + 1,
            "retry burst created exactly one ledger journal",
        )
        context.check(
            after["webhook_events_checked"] == before["webhook_events_checked"] + 1,
            "retry burst persisted exactly one webhook event",
        )
        context.check(
            after["payments_checked"] == before["payments_checked"],
            "retry burst did not create additional payments",
        )

    _execute_case(
        results, "WH-004", "Verify idempotent retry burst", send, retry_burst
    )

    def terminal_transition(context: CaseEvidence) -> None:
        payment_id = _create_payment(context, run_key, "TERMINAL-STATE")
        paid = context.request(
            "PATCH",
            f"/payments/{payment_id}/status",
            b'{"status":"paid"}',
            {"Content-Type": "application/json"},
        )
        context.expect_status(paid, 200, "settle payment before transition check")
        _payment_status(context, payment_id, "paid")
        before_invalid = _snapshot(context)
        invalid = context.request(
            "PATCH",
            f"/payments/{payment_id}/status",
            b'{"status":"failed"}',
            {"Content-Type": "application/json"},
        )
        _payment_status(context, payment_id, "paid")
        after_invalid = _snapshot(context)
        context.expect_status(invalid, 409, "terminal transition rejection")
        context.check(
            after_invalid == before_invalid,
            "rejected transition preserved payment and ledger state",
        )
        context.check(
            before_invalid["ledger_entries_checked"] >= 2,
            "settled payment retained its ledger lines",
        )

    _execute_case(
        results,
        "PAY-007",
        "Reject transition from paid to failed",
        send,
        terminal_transition,
    )

    def reconciliation_read_only(context: CaseEvidence) -> None:
        before = _snapshot(context)
        response = context.request("GET", "/ops/reconciliation")
        after = _snapshot(context)
        context.expect_status(response, 200, "reconciliation endpoint")
        context.check(
            response.payload.get("status") in {"ok", "issues_found"},
            "reconciliation returned a recognised status",
        )
        context.check(after == before, "reconciliation did not change persisted row counts")

    _execute_case(
        results,
        "OPS-001",
        "Reconciliation is read-only",
        send,
        reconciliation_read_only,
    )

    finished = datetime.now(timezone.utc)
    passed = sum(case["status"] == "PASS" for case in results)
    failed = len(results) - passed
    return {
        "schema_version": 1,
        "run_id": run_key,
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "duration_ms": round((finished - started).total_seconds() * 1000, 2),
        "base_url": safe_base_url,
        "preflight": {"health": "passed", "readiness": "passed"},
        "safety": {
            "loopback_only": True,
            "explicit_write_opt_in": True,
            "synthetic_data_only": True,
            "secrets_in_report": False,
            "raw_response_bodies_in_report": False,
        },
        "summary": {
            "total": len(results),
            "passed": passed,
            "failed": failed,
            "status": "PASS" if failed == 0 else "FAIL",
        },
        "cases": results,
    }


def render_markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# FinTech Local Support QA Runner",
        "",
        f"- Run ID: {report['run_id']}",
        f"- Target: {report['base_url']}",
        f"- Duration: {report['duration_ms']} ms",
        f"- Result: **{summary['status']}** ({summary['passed']}/{summary['total']} passed)",
        "- Scope: synthetic local API only; no production requests",
        "- Report contains no webhook secret or raw response body",
        "",
        "| ID | Scenario | Result | HTTP statuses |",
        "|---|---|---|---|",
    ]
    for case in report["cases"]:
        statuses = ", ".join(str(value) for value in case["http_statuses"]) or "—"
        lines.append(
            f"| {case['id']} | {case['name']} | **{case['status']}** | {statuses} |"
        )
    for case in report["cases"]:
        lines.extend(["", f"## {case['id']} — {case['name']}", ""])
        lines.append(f"**Result:** {case['status']}")
        if case.get("error_type"):
            lines.append(f"**Execution error type:** {case['error_type']}")
        lines.append("")
        lines.extend(f"- {item}" for item in case["checks"])
        if case["payment_ids"]:
            lines.append(f"- Synthetic payment IDs: {', '.join(map(str, case['payment_ids']))}")
    lines.extend(
        [
            "",
            "## Execution boundaries",
            "",
            "The runner requires an explicit --allow-write flag and only accepts a literal "
            "loopback IP over plain HTTP. It creates synthetic payments and changes their "
            "states in the target database. Run it only against a disposable local lab "
            "database. It never follows redirects, calls a payment provider, deletes records "
            "or performs recovery actions.",
            "",
        ]
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Execute the synthetic payment QA suite against a loopback-only local API"
    )
    parser.add_argument(
        "--base-url",
        required=True,
        help="Local API URL, for example http://127.0.0.1:8000",
    )
    parser.add_argument(
        "--allow-write",
        action="store_true",
        help="Explicitly allow synthetic POST/PATCH/webhook requests to the local test database",
    )
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--secret-env", default="WEBHOOK_SECRET")
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--markdown-output", type=Path)
    args = parser.parse_args(argv)

    if not args.allow_write:
        parser.error("this runner writes synthetic records; pass --allow-write to continue")
    secret = os.environ.get(args.secret_env)
    if not secret:
        parser.error(
            f"environment variable {args.secret_env} is required; "
            "secret values are never accepted as CLI arguments"
        )

    try:
        report = run_scenario_suite(
            base_url=args.base_url,
            webhook_secret=secret,
            timeout=args.timeout,
        )
        markdown = render_markdown(report)
        if args.json_output:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            args.json_output.write_text(
                json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
        if args.markdown_output:
            args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
            args.markdown_output.write_text(markdown, encoding="utf-8")
        if not args.json_output and not args.markdown_output:
            print(markdown, end="")
        else:
            print(
                f"QA Runner: {report['summary']['passed']}/{report['summary']['total']} "
                f"passed; {report['summary']['failed']} failed."
            )
        return 0 if report["summary"]["failed"] == 0 else 1
    except (OSError, ValueError, RunnerError) as exc:
        print(
            f"QA Runner stopped safely ({type(exc).__name__}); no additional details were logged.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
