import json
import tempfile
import unittest
from pathlib import Path

from src.incident_simulator import build_report, correlate_logs


ALERT = {
    "alert_id": "INC-1",
    "alert_name": "ApiErrorsHigh",
    "service": "payments",
    "environment": "test",
    "severity": "high",
    "starts_at": "2026-11-24T10:00:00Z",
    "summary": "5xx rate high",
}


class IncidentSimulatorTests(unittest.TestCase):
    def setUp(self):
        self.logs = [
            {
                "timestamp": "2026-11-24T09:59:00Z",
                "service": "payments",
                "level": "ERROR",
                "request_id": "req-1",
                "message": "Database connection pool exhausted",
            },
            {
                "timestamp": "2026-11-24T10:01:00Z",
                "service": "notifications",
                "level": "ERROR",
                "request_id": "req-2",
                "message": "Connection refused",
            },
        ]

    def test_correlates_only_same_service_and_time_window(self):
        evidence = correlate_logs(ALERT, self.logs, window_minutes=2)
        self.assertEqual(len(evidence), 1)
        self.assertEqual(evidence[0]["request_id"], "req-1")

    def test_classifies_database_pool_pattern_and_keeps_read_only_boundary(self):
        report = build_report(ALERT, self.logs, window_minutes=2)
        self.assertEqual(report["probable_cause"], "Probable database connection-pool exhaustion")
        self.assertIn("req-1", report["matched_request_ids"])
        self.assertIn("No remediation", report["automation_boundary"])

    def test_no_evidence_returns_safe_fallback(self):
        report = build_report(ALERT, [], window_minutes=2)
        self.assertEqual(report["correlated_log_count"], 0)
        self.assertEqual(report["probable_cause"], "Insufficient correlated log evidence")

    def test_invalid_timestamp_is_rejected(self):
        bad_alert = {**ALERT, "starts_at": "not-a-date"}
        with self.assertRaises(ValueError):
            build_report(bad_alert, self.logs)

    def test_jsonl_loader_rejects_malformed_line(self):
        from src.incident_simulator import load_jsonl
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text('{"ok": true}\nnot-json\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_jsonl(path)

    def test_correlation_includes_window_boundaries_and_sorts_timeline(self):
        logs = [
            {
                "timestamp": "2026-11-24T10:02:00Z",
                "service": "payments",
                "level": "ERROR",
                "request_id": "latest-boundary",
                "message": "Pool acquisition timed out",
            },
            {
                "timestamp": "2026-11-24T09:58:00Z",
                "service": "payments",
                "level": "WARN",
                "request_id": "earliest-boundary",
                "message": "Request started",
            },
            {
                "timestamp": "2026-11-24T10:02:01Z",
                "service": "payments",
                "level": "ERROR",
                "request_id": "outside-window",
                "message": "Connection pool exhausted",
            },
        ]

        evidence = correlate_logs(ALERT, logs, window_minutes=2)

        self.assertEqual(
            [row["request_id"] for row in evidence],
            ["earliest-boundary", "latest-boundary"],
        )

    def test_correlation_normalizes_offset_timestamps_to_utc(self):
        alert = {**ALERT, "starts_at": "2026-11-24T12:00:00+02:00"}
        logs = [
            {
                "timestamp": "2026-11-24T10:00:00Z",
                "service": "payments",
                "level": "INFO",
                "request_id": "same-instant",
                "message": "Request accepted",
            }
        ]

        evidence = correlate_logs(alert, logs, window_minutes=0)

        self.assertEqual(len(evidence), 1)
        self.assertEqual(
            evidence[0]["_parsed_timestamp"].isoformat(),
            "2026-11-24T10:00:00+00:00",
        )

    def test_upstream_connectivity_pattern_is_classified(self):
        logs = [
            {
                "timestamp": "2026-11-24T10:00:00Z",
                "service": "payments",
                "level": "ERROR",
                "request_id": "upstream-1",
                "message": "Upstream connection refused by dependency",
            }
        ]

        report = build_report(ALERT, logs)

        self.assertEqual(
            report["probable_cause"],
            "Probable upstream dependency connectivity failure",
        )
        self.assertEqual(report["matched_request_ids"], ["upstream-1"])

    def test_duplicate_event_pattern_is_classified(self):
        logs = [
            {
                "timestamp": "2026-11-24T10:00:00Z",
                "service": "payments",
                "level": "WARN",
                "request_id": "duplicate-1",
                "message": "Duplicate event detected for idempotency key",
            }
        ]

        report = build_report(ALERT, logs)

        self.assertEqual(
            report["probable_cause"],
            "Possible duplicate-event or idempotency conflict",
        )
        self.assertIn("duplicate-1", report["matched_request_ids"])

    def test_unknown_evidence_returns_generic_read_only_checks(self):
        logs = [
            {
                "timestamp": "2026-11-24T10:00:00Z",
                "service": "payments",
                "level": "INFO",
                "request_id": "unclassified-1",
                "message": "A payment request entered processing",
            }
        ]

        report = build_report(ALERT, logs)

        self.assertEqual(report["probable_cause"], "No known failure pattern identified")
        self.assertTrue(report["next_read_only_checks"])

    def test_core_api_rejects_negative_or_non_integer_windows(self):
        for invalid_window in (-1, True, 1.5):
            with self.subTest(window=invalid_window):
                with self.assertRaisesRegex(ValueError, "non-negative integer"):
                    correlate_logs(ALERT, self.logs, window_minutes=invalid_window)

    def test_report_contains_expected_machine_readable_fields(self):
        report = build_report(ALERT, self.logs, window_minutes=2)

        self.assertEqual(
            set(report),
            {
                "incident_id",
                "alert_name",
                "service",
                "environment",
                "severity",
                "started_at",
                "summary",
                "correlation_window_minutes",
                "correlated_log_count",
                "log_level_counts",
                "probable_cause",
                "matched_request_ids",
                "timeline",
                "next_read_only_checks",
                "confidence_note",
                "automation_boundary",
            },
        )
        self.assertEqual(
            report["automation_boundary"],
            "No remediation or configuration changes were executed.",
        )


if __name__ == "__main__":
    unittest.main()
