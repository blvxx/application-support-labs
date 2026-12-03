import json
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from log_triage import Event, analyze, load_events, parse_event, percentile, rate_percent


def event(status=200, duration=120, request_id="req-1", level="INFO", endpoint="/v1/payments"):
    return Event("2026-12-03T10:00:00Z", level, "payments-api", endpoint, status, duration, request_id, "synthetic event")


class ParseEventTests(unittest.TestCase):
    def test_normalizes_level_and_numeric_duration(self):
        row = parse_event({
            "timestamp": "2026-12-03T10:00:00Z", "level": "error",
            "service": "api", "endpoint": "/health", "status": 503,
            "duration_ms": 125.5, "request_id": "r-1", "message": "failed"
        })
        self.assertEqual(row.level, "ERROR")
        self.assertEqual(row.duration_ms, 125.5)

    def test_rejects_boolean_status(self):
        with self.assertRaisesRegex(ValueError, "status"):
            parse_event({"timestamp":"t","level":"info","service":"s","endpoint":"/","status":True,"duration_ms":1,"message":"m"})

    def test_rejects_negative_latency(self):
        with self.assertRaisesRegex(ValueError, "duration_ms"):
            parse_event({"timestamp":"t","level":"info","service":"s","endpoint":"/","status":200,"duration_ms":-1,"message":"m"})


class AnalyzeTests(unittest.TestCase):
    def test_detects_5xx_and_slow_events_per_endpoint(self):
        report = analyze([event(), event(503, 1800, "req-2", "ERROR"), event(504, 2200, "req-3")], 1000)
        self.assertEqual(report["summary"]["http_5xx"], 2)
        self.assertEqual(report["summary"]["slow_events"], 2)
        self.assertEqual(report["endpoints"]["/v1/payments"]["http_5xx"], 2)

    def test_filters_by_request_id(self):
        report = analyze([event(200, 80, "a"), event(502, 1500, "b")], 1000, "a")
        self.assertEqual(report["summary"]["events"], 1)
        self.assertEqual(report["summary"]["http_5xx"], 0)

    def test_empty_input_is_safe(self):
        report = analyze([], 1000)
        self.assertEqual(report["summary"]["events"], 0)
        self.assertIsNone(report["summary"]["avg_duration_ms"])

    def test_reports_nearest_rank_p95_and_5xx_rate(self):
        report = analyze([event(200, 100), event(503, 2000), event(504, 3000)], 1000)
        self.assertEqual(report["summary"]["p95_duration_ms"], 3000)
        self.assertEqual(report["summary"]["http_5xx_rate_percent"], 66.67)
        self.assertEqual(report["summary"]["latency_sample_count"], 3)

    def test_percentile_and_rate_handle_empty_samples(self):
        self.assertIsNone(percentile([], 95))
        self.assertIsNone(rate_percent(0, 0))
        self.assertEqual(percentile([10, 20, 30, 40], 95), 40)


class JsonlTests(unittest.TestCase):
    def test_keeps_valid_rows_and_reports_malformed_lines(self):
        valid = {"timestamp":"t","level":"info","service":"api","endpoint":"/","status":200,"duration_ms":1,"message":"ok"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "events.jsonl"
            path.write_text(json.dumps(valid) + "\n{broken\n", encoding="utf-8")
            events, issues = load_events(path)
        self.assertEqual(len(events), 1)
        self.assertEqual(len(issues), 1)
        self.assertIn("line 2", issues[0])


if __name__ == "__main__":
    unittest.main()
