# Incident troubleshooting runbook

This runbook uses synthetic demo data. Never run the example SQL against production without following the organization's access and change-control procedures.

## 1. API is up, but database readiness fails

**Symptoms**
- `GET /health` returns `200`.
- `GET /health/ready` returns `503 Database unavailable`.
- Payment requests may fail because persistence is unavailable.

**Checks**
```bash
docker compose ps
docker compose logs --tail=100 api
docker compose logs --tail=100 db
docker compose exec db pg_isready -U lab -d fintech_lab
```

**Response**
1. Check whether the database container is healthy.
2. Inspect database logs for authentication, disk, startup, or connection errors.
3. Confirm the API's `DATABASE_URL` points to host `db` on port `5432` from inside Compose.
4. Restore database availability before retrying failed writes.
5. Verify `GET /health/ready` returns `200` and then perform a controlled payment read/write check.

Do not delete the database volume as a first-line troubleshooting step.

## 2. Webhook returns 401

**Likely cause:** missing or invalid HMAC signature.

**Checks**
- Confirm sender and API use the same `WEBHOOK_SECRET`.
- Sign the exact raw request body bytes, not a re-serialized JSON object.
- Use SHA-256 HMAC and send `X-Signature: sha256=<hex_digest>`.
- Check that a proxy or client has not modified the request body.

**Expected result:** a valid signature is accepted; an invalid signature is rejected without changing payment status.

## 3. Webhook returns 409

**Possible causes**
- The event ID was reused with a different payload.
- The requested payment status transition is not allowed.
- A payment is already in a terminal state (`paid` or `failed`).

**Checks**
```sql
SELECT id, customer_reference, status, created_at
FROM payments
WHERE id = :payment_id;

SELECT event_id, payload_hash, received_at
FROM webhook_events
WHERE event_id = :event_id;
```

Compare the event ID and payload hash with the sender's delivery record. Do not manually change payment state to bypass transition validation.

## 4. Payment is not found (404)

**Checks**
```sql
SELECT id, customer_reference, amount_minor, currency, status, created_at
FROM payments
WHERE id = :payment_id;

SELECT id, customer_reference, status, created_at
FROM payments
WHERE customer_reference = :customer_reference;
```

Confirm the environment, payment ID, and customer reference. A payment created in a local SQLite environment will not automatically exist in the PostgreSQL Compose environment.

## 5. Safe recovery checklist

- Capture timestamp, endpoint, HTTP status, correlation/event ID, and sanitized error details.
- Establish scope: one payment, one customer, or all requests.
- Check API process health and database readiness separately.
- Preserve logs and database evidence before attempting recovery.
- Retry only after confirming whether the original operation committed; use the webhook event ID to avoid duplicate processing.
- Record root cause, mitigation, verification, and follow-up actions.

## 6. Payment and ledger records do not reconcile

**Symptoms**
- A payment is marked `paid` but has no journal.
- A non-paid payment has ledger lines.
- Debit and credit totals differ.
- Ledger lines use an unexpected amount or currency.

**Checks**
1. Run `GET /ops/reconciliation` and record the finding codes and payment IDs.
2. Run the read-only queries in [sql-investigation.md](./sql-investigation.md) to inspect payment and ledger rows.
3. Confirm whether the payment was updated through the API or a signed webhook; compare the webhook event ID where present.
4. Preserve the journal ID, source event ID, timestamps and relevant sanitized application logs.

**Response**
- Do not manually mark a payment as paid or insert ledger rows to silence a finding.
- Do not delete one side of an unbalanced journal.
- Escalate with evidence and request a separately reviewed correction or replay procedure.
- After an approved correction, rerun reconciliation and verify the payment and both journal lines.

The reconciliation endpoint is intentionally read-only. It is unauthenticated in this local demo and must be protected or removed before any non-demo deployment.

## 7. Simulate duplicate payments, delayed webhooks and ledger damage

Run the isolated exercise from the project directory:

```bash
python scripts/simulate_financial_incident.py
```

The simulator uses a temporary SQLite database, overrides the shell's `DATABASE_URL` before importing the application and removes the temporary database at exit. It does not call external payment providers, send webhook requests or touch the configured application database.

**Scenarios**
- Two paid records with the same customer reference, amount and currency. This is a duplicate-payment candidate, not confirmation of two external charges.
- A payment still pending after the 15-minute threshold. This may indicate delayed or missing event delivery, but provider delivery logs are required to establish what happened.
- An intentionally damaged ledger debit line. This validates detection of an unbalanced journal and payment/ledger amount mismatch.

**Recommended handling**
1. Preserve the generated JSON report and all referenced payment IDs.
2. For duplicate candidates, compare processor transaction IDs, order ID, timestamps and settlement evidence before any refund or reversal.
3. For stale pending payments, inspect provider delivery attempts and verify the original event. Retry only after confirming current state, using the original event ID.
4. For ledger differences, preserve original rows and source-event references. Use a separately reviewed corrective/reversal journal if a correction is approved; do not edit or delete the original lines.
5. Rerun read-only reconciliation after an approved recovery and document the verification evidence.

The simulator only generates evidence and recommendations. It never performs recovery actions.

## Operational note

`/health` is a process-level check. `/health/ready` executes `SELECT 1` against the configured database and is the readiness signal for database-dependent operations.
