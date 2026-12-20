import json
import subprocess
import sys
from pathlib import Path

from scripts.generate_qa_scenarios import build_catalogue, render_markdown


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = PROJECT_ROOT / "scripts" / "generate_qa_scenarios.py"


def test_catalogue_contains_unique_synthetic_scenarios_without_secrets():
    catalogue = build_catalogue()
    scenarios = catalogue["scenarios"]
    identifiers = [scenario["id"] for scenario in scenarios]

    assert len(scenarios) >= 10
    assert len(identifiers) == len(set(identifiers))
    assert catalogue["secrets_included"] is False
    assert catalogue["scope"] == "synthetic QA templates; no API calls were made"
    assert {scenario["expected_http"] if isinstance(scenario["expected_http"], int) else 200 for scenario in scenarios} >= {
        201, 422, 401, 404, 409, 200
    }
    assert all("real" not in scenario["name"].lower() for scenario in scenarios)


def test_markdown_catalogue_includes_execution_boundaries():
    markdown = render_markdown(build_catalogue())

    assert "Reject invalid webhook signature" in markdown
    assert "Verify idempotent retry burst" in markdown
    assert "no API calls were made" in markdown
    assert "Do not send these scenarios" in markdown


def test_cli_generates_json_and_markdown_files(tmp_path):
    json_output = tmp_path / "qa" / "scenarios.json"
    markdown_output = tmp_path / "qa" / "scenarios.md"

    json_result = subprocess.run(
        [sys.executable, str(SCRIPT), "--format", "json", "--output", str(json_output)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    markdown_result = subprocess.run(
        [sys.executable, str(SCRIPT), "--format", "markdown", "--output", str(markdown_output)],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert json_result.returncode == 0, json_result.stderr
    assert markdown_result.returncode == 0, markdown_result.stderr
    catalogue = json.loads(json_output.read_text(encoding="utf-8"))
    markdown = markdown_output.read_text(encoding="utf-8")
    assert len(catalogue["scenarios"]) >= 10
    assert "| ID | Scenario | Category | Priority | Method | Expected HTTP |" in markdown
