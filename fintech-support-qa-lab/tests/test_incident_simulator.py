import json
import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SIMULATOR = PROJECT_ROOT / "scripts" / "simulate_financial_incident.py"


def test_incident_simulator_uses_isolated_database_and_reports_expected_findings(
    tmp_path,
):
    output_file = tmp_path / "reports" / "incident-report.json"
    environment = os.environ.copy()
    # The simulator must override this value rather than connecting to it.
    unused_database = tmp_path / "must-not-be-used.db"
    environment["DATABASE_URL"] = f"sqlite:///{unused_database.as_posix()}"

    result = subprocess.run(
        [sys.executable, str(SIMULATOR), "--output", str(output_file)],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert not unused_database.exists()
    assert output_file.exists()
    report = json.loads(output_file.read_text(encoding="utf-8"))

    assert report["simulation"] == "synthetic_only"
    assert report["automatic_recovery"] is False
    assert report["report_is_read_only"] is True
    assert report["database"]["engine"] == "SQLite"
    assert report["database"]["scope"] == "temporary database created for this run"

    findings = report["reconciliation"]["findings"]
    finding_codes = {finding["code"] for finding in findings}
    assert "possible_duplicate_paid_payments" in finding_codes
    assert "stale_pending_payment" in finding_codes
    assert "unbalanced_ledger_journal" in finding_codes
    assert "ledger_payment_amount_mismatch" in finding_codes

    assert len(report["scenarios"]) == 3
    assert len(report["recommended_actions"]) == 3
