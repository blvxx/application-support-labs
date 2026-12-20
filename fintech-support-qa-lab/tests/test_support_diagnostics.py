import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from scripts import support_diagnostics as diagnostics


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "scripts" / "support_diagnostics.py"


class FakeResponse:
    def __init__(self, payload, status=200):
        self.payload = json.dumps(payload).encode("utf-8")
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self, size=-1):
        return self.payload[:size]


def test_log_summary_does_not_copy_raw_messages_or_customer_data(tmp_path):
    log_file = tmp_path / "events.jsonl"
    log_file.write_text(
        json.dumps(
            {
                "level": "ERROR",
                "event": "webhook.delivery_failed",
                "correlation_id": "corr-safe-17",
                "customer_reference": "PRIVATE-ORDER-456",
                "message": "token=super-secret-value customer@example.test",
            }
        )
        + "\n",
        encoding="utf-8",
    )

    summary = diagnostics.summarize_logs(log_file)
    rendered = json.dumps(summary)

    assert summary["status"] == "available"
    assert summary["event_count"] == 1
    assert summary["levels"] == {"ERROR": 1}
    assert summary["correlation_ids"] == ["corr-safe-17"]
    assert "super-secret-value" not in rendered
    assert "customer@example.test" not in rendered
    assert "PRIVATE-ORDER-456" not in rendered


def test_log_summary_reports_invalid_json_without_echoing_input(tmp_path):
    log_file = tmp_path / "broken.jsonl"
    log_file.write_text('{"message":"secret-value"}\nnot-json\n', encoding="utf-8")

    result = diagnostics.summarize_logs(log_file)

    assert result == {"status": "unavailable", "error_type": "ValueError"}
    assert "secret-value" not in json.dumps(result)


def test_api_probe_repeats_only_read_requests_and_sanitizes_findings(monkeypatch):
    responses = [
        {"status": "ok"},
        {"status": "ok"},
        {"status": "ready", "database": "ok"},
        {"status": "ready", "database": "ok"},
        {
            "status": "issues_found",
            "findings": [
                {
                    "code": "possible_duplicate_paid_payments",
                    "customer_reference": "PRIVATE-ORDER-456",
                    "payment_ids": [10, 11],
                    "amount_minor": 259900,
                    "currency": "RUB",
                }
            ],
        },
    ]
    requested = []

    def fake_urlopen(request, timeout):
        requested.append((request.method, request.full_url, timeout))
        return FakeResponse(responses.pop(0))

    monkeypatch.setattr(diagnostics, "urlopen", fake_urlopen)

    result = diagnostics.probe_api("http://localhost:8000", timeout=2, iterations=2)
    rendered = json.dumps(result)

    assert len(requested) == 5
    assert {method for method, _url, _timeout in requested} == {"GET"}
    assert result["checks"]["/health"]["iterations"] == 2
    assert result["checks"]["/health/ready"]["iterations"] == 2
    finding = result["checks"]["/ops/reconciliation"]["findings"][0]
    assert finding["payment_ids"] == [10, 11]
    assert "customer_reference" not in finding
    assert "PRIVATE-ORDER-456" not in rendered


def test_api_probe_rejects_urls_with_credentials_or_query():
    import pytest

    with pytest.raises(ValueError):
        diagnostics.probe_api("https://user:password@example.test")
    with pytest.raises(ValueError):
        diagnostics.probe_api("https://example.test?access_token=secret")


def test_sqlite_database_inspection_is_read_only(tmp_path):
    database_path = tmp_path / "fintech.sqlite"
    with sqlite3.connect(database_path) as connection:
        connection.execute("CREATE TABLE payments (id INTEGER PRIMARY KEY)")
        connection.execute("CREATE TABLE webhook_events (id INTEGER PRIMARY KEY)")
        connection.execute("CREATE TABLE ledger_entries (id INTEGER PRIMARY KEY)")
        connection.execute("INSERT INTO payments (id) VALUES (1), (2)")
        connection.commit()

    result = diagnostics.inspect_database_read_only(f"sqlite:///{database_path}")

    assert result == {
        "status": "available",
        "engine": "sqlite",
        "table_counts": {
            "payments": 2,
            "webhook_events": 0,
            "ledger_entries": 0,
        },
    }
    # The file remains openable for writes after inspection; no write was issued.
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM payments").fetchone()[0] == 2


def test_sqlite_inspection_does_not_create_missing_database(tmp_path):
    database_path = tmp_path / "must-not-be-created.sqlite"

    result = diagnostics.inspect_database_read_only(f"sqlite:///{database_path}")

    assert result["status"] == "unavailable"
    assert not database_path.exists()


def test_priority_classification_escalates_to_highest_severity():
    report = {
        "api": {
            "checks": {
                "/health": {"status": "healthy"},
                "/health/ready": {"status": "healthy"},
                "/ops/reconciliation": {
                    "status": "issues_found",
                    "findings": [{"code": "stale_pending_payment", "payment_id": 25}],
                },
            }
        },
        "database": {"status": "available"},
        "logs": {"status": "available", "levels": {"WARNING": 1, "ERROR": 1}},
    }

    triage = diagnostics.classify_priority(report)

    assert triage["priority"] == "P2"
    assert triage["sort_order"] == 2


def test_financial_integrity_finding_is_p1():
    report = {
        "api": {
            "checks": {
                "/ops/reconciliation": {
                    "status": "issues_found",
                    "findings": [{"code": "unbalanced_ledger_journal", "payment_id": 7}],
                }
            }
        },
        "database": {"status": "available"},
        "logs": {"levels": {}},
    }

    assert diagnostics.classify_priority(report)["priority"] == "P1"


def test_handover_contains_evidence_without_secrets():
    report = {
        "generated_at": "2026-12-20T12:00:00+00:00",
        "api": {
            "checks": {
                "/health": {"status": "healthy", "http_status": 200},
                "/health/ready": {"status": "healthy", "http_status": 200},
                "/ops/reconciliation": {
                    "status": "issues_found",
                    "http_status": 200,
                    "findings": [
                        {
                            "code": "possible_duplicate_paid_payments",
                            "payment_ids": [7, 8],
                            "amount_minor": 159900,
                            "currency": "RUB",
                        }
                    ],
                },
            }
        },
        "database": {"status": "available", "table_counts": {"payments": 8}},
        "logs": {
            "status": "available",
            "levels": {"ERROR": 1},
            "correlation_ids": ["corr-safe"],
        },
    }
    report["triage"] = diagnostics.classify_priority(report)

    markdown = diagnostics.render_handover(report)

    assert "Priority: **P1" in markdown
    assert "possible_duplicate_paid_payments" in markdown
    assert "payment_ids=\[7, 8\]" not in markdown
    assert "customer references" in markdown


def test_cli_writes_json_and_markdown_reports(tmp_path):
    json_output = tmp_path / "reports" / "diagnostics.json"
    markdown_output = tmp_path / "reports" / "handover.md"
    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--json-output",
            str(json_output),
            "--markdown-output",
            str(markdown_output),
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    report = json.loads(json_output.read_text(encoding="utf-8"))
    markdown = markdown_output.read_text(encoding="utf-8")
    assert report["scope"] == "read-only diagnostic snapshot"
    assert report["automatic_recovery"] is False
    assert report["logs"]["event_count"] == 6
    assert "FinTech Support Diagnostic Handover" in markdown
    assert "Payment not found" not in markdown
