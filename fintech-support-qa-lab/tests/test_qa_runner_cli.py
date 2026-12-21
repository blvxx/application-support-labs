from __future__ import annotations

import json

import pytest

import scripts.run_qa_scenarios as runner


def _report(status="PASS", passed=1, failed=0):
    return {
        "run_id": "qa-test-run",
        "base_url": "http://127.0.0.1:8000",
        "duration_ms": 12.5,
        "summary": {
            "status": status,
            "total": passed + failed,
            "passed": passed,
            "failed": failed,
        },
        "cases": [
            {
                "id": "PAY-001",
                "name": "Create a valid payment",
                "status": status,
                "http_statuses": [201],
                "payment_ids": [123],
                "checks": ["created one synthetic payment"],
                **({"error_type": "AssertionError"} if failed else {}),
            }
        ],
    }


def test_cli_requires_explicit_write_opt_in(monkeypatch):
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")

    with pytest.raises(SystemExit) as error:
        runner.main(["--base-url", "http://127.0.0.1:8000"])

    assert error.value.code == 2


def test_cli_requires_secret_from_environment(monkeypatch):
    monkeypatch.delenv("WEBHOOK_SECRET", raising=False)

    with pytest.raises(SystemExit) as error:
        runner.main([
            "--base-url", "http://127.0.0.1:8000",
            "--allow-write",
        ])

    assert error.value.code == 2


def test_cli_writes_json_and_markdown_reports(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")
    calls = []

    def fake_run(**kwargs):
        calls.append(kwargs)
        return _report()

    monkeypatch.setattr(runner, "run_scenario_suite", fake_run)
    json_path = tmp_path / "nested" / "report.json"
    markdown_path = tmp_path / "nested" / "report.md"

    result = runner.main([
        "--base-url", "http://127.0.0.1:8000",
        "--allow-write",
        "--timeout", "2.5",
        "--json-output", str(json_path),
        "--markdown-output", str(markdown_path),
    ])

    assert result == 0
    assert calls == [{
        "base_url": "http://127.0.0.1:8000",
        "webhook_secret": "test-secret",
        "timeout": 2.5,
    }]
    report_text = json_path.read_text(encoding="utf-8")
    markdown = markdown_path.read_text(encoding="utf-8")
    assert json.loads(report_text)["summary"]["passed"] == 1
    assert "PAY-001" in markdown
    assert "123" in markdown
    assert "test-secret" not in report_text + markdown
    assert "QA Runner: 1/1 passed; 0 failed." in capsys.readouterr().out


def test_cli_prints_markdown_when_output_paths_are_omitted(monkeypatch, capsys):
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")
    monkeypatch.setattr(runner, "run_scenario_suite", lambda **kwargs: _report())

    result = runner.main([
        "--base-url", "http://127.0.0.1:8000",
        "--allow-write",
    ])

    output = capsys.readouterr().out
    assert result == 0
    assert "# FinTech Local Support QA Runner" in output
    assert "| PAY-001 |" in output
    assert "Synthetic payment IDs: 123" in output


def test_cli_returns_one_for_scenario_failures(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")
    monkeypatch.setattr(
        runner,
        "run_scenario_suite",
        lambda **kwargs: _report(status="FAIL", passed=0, failed=1),
    )

    result = runner.main([
        "--base-url", "http://127.0.0.1:8000",
        "--allow-write",
        "--json-output", str(tmp_path / "failed.json"),
    ])

    assert result == 1
    markdown = runner.render_markdown(_report(status="FAIL", passed=0, failed=1))
    assert "Execution error type" in markdown
    assert "AssertionError" in markdown
    assert "QA Runner: 0/1 passed; 1 failed." in capsys.readouterr().out


@pytest.mark.parametrize("exception", [OSError("private path"), ValueError("private value"), runner.RunnerError("private transport")])
def test_cli_safely_reports_operational_errors_without_details(monkeypatch, capsys, exception):
    monkeypatch.setenv("WEBHOOK_SECRET", "test-secret")

    def fail(**kwargs):
        raise exception

    monkeypatch.setattr(runner, "run_scenario_suite", fail)
    result = runner.main([
        "--base-url", "http://127.0.0.1:8000",
        "--allow-write",
    ])

    output = capsys.readouterr()
    assert result == 2
    assert "QA Runner stopped safely" in output.err
    assert type(exception).__name__ in output.err
    assert "private" not in output.err
