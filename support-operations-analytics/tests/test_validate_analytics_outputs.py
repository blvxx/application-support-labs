import csv
import tempfile
import unittest
from pathlib import Path

from scripts.validate_analytics_outputs import ValidationError, validate_reports


def write_report(path, headers, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def create_fixture(path):
    write_report(path / "01_weekly_volume_backlog.csv",
        ["week_start", "tickets_created", "tickets_resolved", "cumulative_created", "rolling_4_week_intake"],
        [
            {"week_start": "2026-09-28", "tickets_created": "5", "tickets_resolved": "3", "cumulative_created": "5", "rolling_4_week_intake": "5"},
            {"week_start": "2026-10-05", "tickets_created": "7", "tickets_resolved": "4", "cumulative_created": "12", "rolling_4_week_intake": "6"},
            {"week_start": "2026-10-12", "tickets_created": "7", "tickets_resolved": "5", "cumulative_created": "19", "rolling_4_week_intake": "6.33"},
            {"week_start": "2026-10-19", "tickets_created": "1", "tickets_resolved": "1", "cumulative_created": "20", "rolling_4_week_intake": "5"},
        ])
    write_report(path / "02_sla_performance.csv",
        ["priority", "total_tickets", "responded", "first_response_sla_pct", "resolved", "resolution_sla_pct"],
        [
            {"priority": "P1", "total_tickets": "5", "responded": "5", "first_response_sla_pct": "100", "resolved": "4", "resolution_sla_pct": "100"},
            {"priority": "P2", "total_tickets": "6", "responded": "6", "first_response_sla_pct": "83.33", "resolved": "4", "resolution_sla_pct": "100"},
            {"priority": "P3", "total_tickets": "6", "responded": "6", "first_response_sla_pct": "100", "resolved": "4", "resolution_sla_pct": "75"},
            {"priority": "P4", "total_tickets": "3", "responded": "1", "first_response_sla_pct": "100", "resolved": "1", "resolution_sla_pct": "100"},
        ])
    write_report(path / "03_agent_workload.csv",
        ["agent_name", "team", "assigned_total", "active_queue", "tickets_reopened", "avg_resolution_hours", "median_resolution_hours"],
        [
            {"agent_name": "Alex", "team": "Core Support", "assigned_total": "5", "active_queue": "2", "tickets_reopened": "1", "avg_resolution_hours": "10", "median_resolution_hours": "3"},
            {"agent_name": "Sam", "team": "Core Support", "assigned_total": "5", "active_queue": "2", "tickets_reopened": "1", "avg_resolution_hours": "12", "median_resolution_hours": "5"},
            {"agent_name": "Jordan", "team": "Billing", "assigned_total": "6", "active_queue": "2", "tickets_reopened": "0", "avg_resolution_hours": "14", "median_resolution_hours": "6"},
            {"agent_name": "Casey", "team": "Technical", "assigned_total": "4", "active_queue": "1", "tickets_reopened": "1", "avg_resolution_hours": "8", "median_resolution_hours": "4"},
        ])
    write_report(path / "04_resolution_time_by_priority.csv",
        ["priority", "resolved_count", "avg_hours", "median_hours", "p90_hours"],
        [
            {"priority": "P1", "resolved_count": "4", "avg_hours": "1", "median_hours": "1", "p90_hours": "2"},
            {"priority": "P2", "resolved_count": "4", "avg_hours": "2", "median_hours": "2", "p90_hours": "3"},
            {"priority": "P3", "resolved_count": "4", "avg_hours": "3", "median_hours": "3", "p90_hours": "4"},
            {"priority": "P4", "resolved_count": "1", "avg_hours": "4", "median_hours": "4", "p90_hours": "4"},
        ])
    write_report(path / "05_backlog_age.csv",
        ["priority", "backlog", "under_24h", "age_24_72h", "over_72h", "avg_age_hours"],
        [
            {"priority": "P1", "backlog": "1", "under_24h": "0", "age_24_72h": "0", "over_72h": "1", "avg_age_hours": "10"},
            {"priority": "P2", "backlog": "2", "under_24h": "0", "age_24_72h": "0", "over_72h": "2", "avg_age_hours": "20"},
            {"priority": "P3", "backlog": "2", "under_24h": "0", "age_24_72h": "0", "over_72h": "2", "avg_age_hours": "30"},
            {"priority": "P4", "backlog": "2", "under_24h": "0", "age_24_72h": "0", "over_72h": "2", "avg_age_hours": "40"},
        ])
    write_report(path / "06_data_quality.csv", ["check_name", "failures"],
        [
            {"check_name": "resolved_before_created", "failures": "0"},
            {"check_name": "first_response_before_created", "failures": "0"},
            {"check_name": "resolved_without_first_response", "failures": "0"},
            {"check_name": "resolved_status_without_timestamp", "failures": "0"},
            {"check_name": "active_status_with_timestamp", "failures": "0"},
        ])


class AnalyticsOutputValidationTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.report_dir = Path(self.temp_dir.name)
        create_fixture(self.report_dir)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_valid_report_bundle_passes_reconciliation(self):
        self.assertEqual(validate_reports(self.report_dir), {
            "status": "passed", "reports_checked": 6, "rows_checked": 25,
            "agents": 4, "tickets": 20, "responded": 18, "resolved": 13,
            "active_backlog": 7, "data_quality_failures": 0,
        })

    def test_nonzero_data_quality_result_fails_gate(self):
        path = self.report_dir / "06_data_quality.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        rows[0]["failures"] = "1"
        write_report(path, ["check_name", "failures"], rows)
        with self.assertRaisesRegex(ValidationError, "data-quality checks reported failures"):
            validate_reports(self.report_dir)

    def test_backlog_age_buckets_must_reconcile(self):
        path = self.report_dir / "05_backlog_age.csv"
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        rows[0]["over_72h"] = "0"
        write_report(path,
            ["priority", "backlog", "under_24h", "age_24_72h", "over_72h", "avg_age_hours"],
            rows)
        with self.assertRaisesRegex(ValidationError, "age bands"):
            validate_reports(self.report_dir)

    def test_missing_sql_report_fails_clearly(self):
        (self.report_dir / "06_data_quality.csv").unlink()
        with self.assertRaisesRegex(ValidationError, "missing report"):
            validate_reports(self.report_dir)


if __name__ == "__main__":
    unittest.main()
