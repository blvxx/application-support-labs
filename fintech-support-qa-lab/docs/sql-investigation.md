# SQL investigation playbook

The examples below target PostgreSQL and the demo schema. Use read-only queries first; do not manually change payment state during an investigation.

## 1. Find a payment by customer reference

```sql
SELECT id, customer_reference, amount_minor, currency, status, created_at
FROM payments
WHERE customer_reference = 'ORDER-1001';
```

## 2. Review recent payments in a non-terminal state

```sql
SELECT id, customer_reference, amount_minor, currency, status, created_at
FROM payments
WHERE status = 'pending'
  AND created_at >= NOW() - INTERVAL '24 hours'
ORDER BY created_at DESC;
```

## 3. Check whether a webhook event was already received

```sql
SELECT event_id, payload_hash, received_at
FROM webhook_events
WHERE event_id = 'evt-1001';
```

An existing event with the same ID should be treated as a retry only when the payload hash matches. A reused event ID with a different hash is a conflict requiring investigation.

## 4. Find payments with repeated customer references

```sql
SELECT customer_reference, COUNT(*) AS payment_count,
       MIN(created_at) AS first_seen, MAX(created_at) AS last_seen
FROM payments
GROUP BY customer_reference
HAVING COUNT(*) > 1
ORDER BY payment_count DESC;
```

This is an investigation signal, not proof of duplicate charging. Compare amount, currency, timestamps and upstream order IDs before escalating.

## 5. Build a status distribution

```sql
SELECT status, COUNT(*) AS payment_count,
       SUM(amount_minor) AS total_amount_minor
FROM payments
GROUP BY status
ORDER BY payment_count DESC;
```

## 6. Reconcile payment states with ledger postings

Find paid payments without ledger entries, and non-paid payments that unexpectedly have entries:

```sql
SELECT p.id, p.customer_reference, p.status, p.amount_minor, p.currency,
       COUNT(le.id) AS ledger_line_count
FROM payments AS p
LEFT JOIN ledger_entries AS le ON le.payment_id = p.id
GROUP BY p.id, p.customer_reference, p.status, p.amount_minor, p.currency
HAVING (p.status = 'paid' AND COUNT(le.id) = 0)
    OR (p.status <> 'paid' AND COUNT(le.id) > 0)
ORDER BY p.id;
```

Check journal balance and line count:

```sql
SELECT payment_id, journal_id,
       COUNT(*) AS line_count,
       SUM(CASE WHEN side = 'debit' THEN amount_minor ELSE 0 END) AS debit_minor,
       SUM(CASE WHEN side = 'credit' THEN amount_minor ELSE 0 END) AS credit_minor
FROM ledger_entries
GROUP BY payment_id, journal_id
HAVING COUNT(*) <> 2
    OR SUM(CASE WHEN side = 'debit' THEN amount_minor ELSE 0 END)
       <> SUM(CASE WHEN side = 'credit' THEN amount_minor ELSE 0 END)
ORDER BY payment_id;
```

Verify that entries match the payment amount and currency:

```sql
SELECT p.id AS payment_id, p.amount_minor, p.currency,
       le.journal_id, le.account_code, le.side,
       le.amount_minor AS ledger_amount_minor, le.currency AS ledger_currency
FROM payments AS p
JOIN ledger_entries AS le ON le.payment_id = p.id
WHERE le.amount_minor <> p.amount_minor
   OR le.currency <> p.currency
ORDER BY p.id, le.id;
```

The API equivalent is the read-only `GET /ops/reconciliation` endpoint. A clean report returns `status: "ok"`; findings return `status: "issues_found"` with machine-readable codes and payment IDs. Neither the endpoint nor these queries perform automatic repair.

## 7. Investigate duplicate-payment and stale-pending candidates

Find multiple paid records with the same order reference, amount and currency:

```sql
SELECT customer_reference, amount_minor, currency,
       COUNT(*) AS paid_payment_count,
       ARRAY_AGG(id ORDER BY id) AS payment_ids,
       MIN(created_at) AS first_paid_record,
       MAX(created_at) AS last_paid_record
FROM payments
WHERE status = 'paid'
GROUP BY customer_reference, amount_minor, currency
HAVING COUNT(*) > 1
ORDER BY paid_payment_count DESC, customer_reference;
```

This detects candidates only. Compare provider-side transaction IDs and settlement statements before deciding whether an external charge was duplicated.

Find pending payments older than the 15-minute triage threshold:

```sql
SELECT id, customer_reference, amount_minor, currency, created_at,
       FLOOR(EXTRACT(EPOCH FROM (NOW() - created_at)) / 60) AS age_minutes
FROM payments
WHERE status = 'pending'
  AND created_at <= NOW() - INTERVAL '15 minutes'
ORDER BY created_at;
```

An old pending record is not proof of a lost webhook. Check the provider's delivery log, event ID and original request details. The simulator intentionally does not generate or replay an external webhook.

The isolated simulator exercises these cases alongside a damaged ledger journal:

```bash
python scripts/simulate_financial_incident.py
python scripts/simulate_financial_incident.py --output reports/financial-incident-report.json
```

It creates and removes a temporary SQLite database and does not use the configured application database.

## Suggested incident notes

Record the customer reference, payment ID, event ID, timestamps with timezone, observed status, query used, relevant log correlation ID, and the next owner/action. Redact secrets and personal/payment-card data.
