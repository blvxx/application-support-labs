# Financial incident simulation

This exercise creates synthetic payment incidents and checks whether the existing reconciliation logic detects them. It is designed for support and QA practice, not for processing real payments.

## Run the simulator

From the `fintech-support-qa-lab` directory:

```bash
python scripts/simulate_financial_incident.py
```

To save the JSON report:

```bash
python scripts/simulate_financial_incident.py --output reports/financial-incident-report.json
```

The simulator overrides `DATABASE_URL` before importing the application and creates a temporary SQLite database. That database is removed automatically when the run finishes. It does not use the database configured in the shell, does not send webhooks, and does not change any running application data.

## Included scenarios

### 1. Possible duplicate payment

Two paid payment records share the same customer reference, amount and currency.

Finding: `possible_duplicate_paid_payments`.

This is a candidate, not proof of a duplicate external charge. A customer reference may be reused by an upstream system. Compare provider transaction IDs, order ID, timestamps and settlement statements before escalating or considering a refund.

### 2. Delayed or missing webhook

A payment remains in `pending` for more than 15 minutes. No corresponding webhook is delivered in this synthetic scenario.

Finding: `stale_pending_payment`.

A stale local status does not prove that the provider sent a webhook or that delivery was lost. Check the provider's delivery history, delivery attempts, event ID and original request details. The age threshold is a triage signal, not a financial-state decision.

### 3. Ledger discrepancy

A successful payment has a deliberately modified debit line in the temporary database.

Expected findings:
- `unbalanced_ledger_journal`
- `ledger_payment_amount_mismatch`

The corruption exists only in the disposable simulation database and is deleted at the end of the run.

## Safe investigation and recovery

1. Preserve the report, timestamps, payment IDs, event IDs and journal IDs.
2. Confirm the affected environment and identify the system of record for payment status.
3. For possible duplicates, compare processor-side transaction IDs and settlement evidence. Do not refund based only on a matching customer reference.
4. For stale pending payments, inspect provider webhook delivery records. Retry only after confirming the original event and current payment state; reuse the original event ID so idempotency is preserved.
5. For ledger differences, preserve original rows and investigate the source event. Any correction should be reviewed and represented by an approved corrective or reversal journal; do not edit or delete the original lines.
6. Re-run read-only reconciliation after an independently approved correction.

The simulator only generates evidence and recommendations. It never marks payments paid or failed, replays a webhook, issues a refund, writes a repair journal or changes the live application's database.

## Finding contract

The reconciliation endpoint may return:
- `possible_duplicate_paid_payments`: payment IDs, customer reference, amount and currency for matching paid records.
- `stale_pending_payment`: payment ID, customer reference, age and the configured 15-minute threshold.
- Existing ledger findings such as `unbalanced_ledger_journal` and `ledger_payment_amount_mismatch`.

These are investigation signals. A clean report does not establish that an external processor, bank or settlement account agrees with the demo database.

## Limitations

This lab does not model a complete payment gateway, refunds, chargebacks, fees, bank settlement, customer identity or regulated accounting. The reconciliation endpoint is unauthenticated and is suitable only for this local synthetic exercise; do not expose it directly in a real environment.
