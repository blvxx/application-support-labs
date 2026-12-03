-- Application Support L2: PostgreSQL read-only investigation pack
-- Synthetic schema for this lab. Adapt names/types to the target system.
-- Run with a read-only role and a bounded time window.
BEGIN TRANSACTION READ ONLY;

-- 1) Inspect recent payment state transitions for a known external reference.
SELECT payment_id, external_reference, status, amount, currency, created_at, updated_at
FROM payments
WHERE external_reference = %(external_reference)s
  AND created_at >= %(window_start)s
  AND created_at < %(window_end)s
ORDER BY created_at DESC
LIMIT 100;

-- 2) Find duplicate webhook deliveries by provider event ID.
SELECT provider_event_id, COUNT(*) AS delivery_count,
       MIN(received_at) AS first_seen, MAX(received_at) AS last_seen
FROM webhook_events
WHERE received_at >= %(window_start)s
  AND received_at < %(window_end)s
GROUP BY provider_event_id
HAVING COUNT(*) > 1
ORDER BY delivery_count DESC, last_seen DESC
LIMIT 100;

-- 3) Find accepted webhook events without a corresponding payment record.
SELECT w.provider_event_id, w.payment_reference, w.received_at, w.processing_status
FROM webhook_events AS w
LEFT JOIN payments AS p ON p.external_reference = w.payment_reference
WHERE w.received_at >= %(window_start)s
  AND w.received_at < %(window_end)s
  AND p.payment_id IS NULL
ORDER BY w.received_at DESC
LIMIT 100;

-- 4) Compare webhook processing states with payment states.
SELECT w.processing_status, p.status AS payment_status, COUNT(*) AS records
FROM webhook_events AS w
LEFT JOIN payments AS p ON p.external_reference = w.payment_reference
WHERE w.received_at >= %(window_start)s
  AND w.received_at < %(window_end)s
GROUP BY w.processing_status, p.status
ORDER BY records DESC;

-- 5) Reconstruct a compact audit timeline for one payment.
SELECT event_type, actor_type, actor_id, created_at, correlation_id, details
FROM payment_audit_log
WHERE payment_id = %(payment_id)s
ORDER BY created_at ASC
LIMIT 200;

ROLLBACK;
