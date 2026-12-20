"""Run isolated, synthetic FinTech incident scenarios and emit a JSON report.

The simulator always uses a temporary SQLite database. It never connects to the
configured application database, sends webhooks, or performs recovery actions.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path


def build_report() -> dict[str, object]:
    project_root = Path(__file__).resolve().parents[1]
    source_root = project_root / "src"
    if str(source_root) not in sys.path:
        sys.path.insert(0, str(source_root))

    previous_database_url = os.environ.get("DATABASE_URL")
    simulation_engine = None
    try:
        with tempfile.TemporaryDirectory(prefix="fintech-incident-sim-") as temp_dir:
            database_path = Path(temp_dir) / "incident-simulation.sqlite"
            # Set the database URL before importing the application module. This
            # deliberately bypasses DATABASE_URL from the user's shell or .env.
            os.environ["DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"

            from app.main import (  # noqa: PLC0415
                LedgerEntry,
                Payment,
                PaymentStatus,
                SessionLocal,
                build_reconciliation_report,
                engine,
                post_payment_ledger,
            )
            simulation_engine = engine

            try:
                now = datetime.now(timezone.utc)
                with SessionLocal() as db:
                    # Two paid records share an order identity, amount and currency.
                    # This is a duplicate-payment candidate, not proof of two external charges.
                    duplicate_ids: list[int] = []
                    for _ in range(2):
                        payment = Payment(
                            customer_reference="SIM-ORDER-DUPLICATE",
                            amount_minor=259900,
                            currency="RUB",
                            status=PaymentStatus.paid.value,
                        )
                        db.add(payment)
                        db.flush()
                        post_payment_ledger(db, payment)
                        duplicate_ids.append(payment.id)

                    # An old payment remains pending. No webhook delivery record is
                    # seeded; verify provider history before concluding it was lost.
                    stale_payment = Payment(
                        customer_reference="SIM-ORDER-WEBHOOK-DELAYED",
                        amount_minor=12500,
                        currency="RUB",
                        status=PaymentStatus.pending.value,
                        created_at=now - timedelta(minutes=45),
                    )
                    db.add(stale_payment)

                    # Corrupt only this disposable database to exercise ledger checks.
                    damaged_payment = Payment(
                        customer_reference="SIM-ORDER-LEDGER-MISMATCH",
                        amount_minor=450000,
                        currency="RUB",
                        status=PaymentStatus.paid.value,
                    )
                    db.add(damaged_payment)
                    db.flush()
                    post_payment_ledger(db, damaged_payment, source_event_id="sim-ledger-event")
                    db.flush()
                    debit = (
                        db.query(LedgerEntry)
                        .filter_by(payment_id=damaged_payment.id, side="debit")
                        .one()
                    )
                    debit.amount_minor += 500
                    db.commit()

                    findings = build_reconciliation_report(db)

                    output = {
                        "simulation": "synthetic_only",
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                        "database": {
                            "engine": "SQLite",
                            "scope": "temporary database created for this run",
                            "cleanup": "database directory removed automatically at exit",
                        },
                        "automatic_recovery": False,
                        "scenarios": [
                            {
                                "id": "duplicate-paid-payment",
                                "payment_ids": duplicate_ids,
                                "expected_finding": "possible_duplicate_paid_payments",
                                "interpretation": (
                                    "Candidate only. Confirm both processor-side transaction "
                                    "IDs and settlement records before treating this as a "
                                    "duplicate charge."
                                ),
                            },
                            {
                                "id": "delayed-or-missing-webhook",
                                "payment_id": stale_payment.id,
                                "expected_finding": "stale_pending_payment",
                                "interpretation": (
                                    "A stale pending state does not prove a lost webhook. "
                                    "Check provider delivery history and the original event."
                                ),
                            },
                            {
                                "id": "ledger-corruption",
                                "payment_id": damaged_payment.id,
                                "expected_findings": [
                                    "unbalanced_ledger_journal",
                                    "ledger_payment_amount_mismatch",
                                ],
                                "interpretation": (
                                    "Synthetic ledger corruption was introduced in the "
                                    "temporary database to validate discrepancy detection."
                                ),
                            },
                        ],
                        "reconciliation": findings,
                        "recommended_actions": [
                            {
                                "finding": "possible_duplicate_paid_payments",
                                "action": (
                                    "Compare processor transaction IDs, order ID, amount, "
                                    "currency and settlement statements. Do not issue a "
                                    "refund or reversal until the duplicate is confirmed "
                                    "and approved."
                                ),
                            },
                            {
                                "finding": "stale_pending_payment",
                                "action": (
                                    "Check provider webhook delivery attempts and status. "
                                    "After verifying the original event and payment state, "
                                    "request a controlled retry using the original event ID."
                                ),
                            },
                            {
                                "finding": "unbalanced_ledger_journal",
                                "action": (
                                    "Preserve the journal and source-event evidence. Escalate "
                                    "for an approved corrective/reversal journal; do not edit "
                                    "or delete the original ledger lines."
                                ),
                            },
                        ],
                        "report_is_read_only": True,
                    }

                return output
            finally:
                simulation_engine.dispose()
    finally:
        if previous_database_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = previous_database_url


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Simulate synthetic payment incidents using a temporary SQLite database"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional path for the JSON report (defaults to standard output)",
    )
    args = parser.parse_args()

    try:
        report = build_report()
        rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
            print(f"Incident simulation report written to {args.output}")
        else:
            print(rendered, end="")
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Incident simulation failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
