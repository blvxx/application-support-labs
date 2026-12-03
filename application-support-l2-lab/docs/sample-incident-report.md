# Sample Incident Report — Payment API Degradation

> Synthetic incident report for portfolio demonstration. All services, timestamps, request IDs and records are fictional.

## Executive summary

A synthetic payment API sample contains intermittent HTTP 503/504 responses and elevated request latency. The health endpoint remains successful. The available sample is sufficient to demonstrate triage and escalation, but not to prove a production root cause or calculate a reliable service SLO.

## Scope and evidence

- Input: `samples/payment-api.jsonl`
- Observed events: 7
- HTTP 5xx: 3 of 7 events with an HTTP status (42.86% in this tiny sample)
- Slow events: 4 at or above the 1000 ms investigation threshold
- p95 latency: 2200 ms using nearest-rank percentile over 7 latency observations
- Health endpoint: one successful HTTP 200 event
- Relevant request IDs: `req-a102`, `req-a103`, `req-a106`

These percentages and percentiles describe only the checked-in sample. They are not statistically meaningful service-level indicators and must not be presented as production metrics.

## Timeline

| Timestamp (UTC) | Evidence | Interpretation |
|---|---|---|
| 10:00:00–10:00:01 | Two successful payment API responses | Baseline success exists in the sample |
| 10:00:02 | HTTP 503, 1810 ms; message mentions connection pool exhaustion | Dependency/pool investigation lead |
| 10:00:03 | HTTP 504, 2200 ms; upstream timeout message | Upstream latency/timeout investigation lead |
| 10:00:04 | Webhook endpoint returns 202, 1105 ms | Accepted does not prove downstream processing completed |
| 10:00:05 | Health endpoint returns 200, 8 ms | Health check does not cover all business dependencies |
| 10:00:06 | HTTP 503, 1940 ms; pool exhaustion message | Repeated failure pattern in the synthetic sample |

## Hypotheses

1. **Connection pool saturation or slow connection release — medium confidence as a lead.** Supported by two log messages and payment endpoint 5xx events. Not confirmed without pool metrics, database connection state and query timing.
2. **Upstream dependency latency — medium confidence as a lead.** Supported by a 504 timeout message. Not confirmed without upstream traces and dependency telemetry.
3. **Webhook processing delay — low confidence.** HTTP 202 means accepted, not necessarily completed. Need event processing status, queue depth and downstream acknowledgement.

## Next safe checks

1. Correlate each request ID across gateway, application and dependency logs.
2. Compare deployment/configuration change history against the incident window.
3. Inspect connection pool utilization, wait time, active/idle connections and database query latency.
4. Use the read-only SQL pack to compare webhook event IDs, payment references and status transitions.
5. Check queue depth, retry count, dead-letter events and idempotency behavior.
6. Ask the owning service team to confirm mitigation options before replay, retry or data repair.

## Escalation request

Please validate whether the payment API connection pool or upstream dependency was saturated during the supplied window. Confirm the affected boundary, safe mitigation and monitoring needed to verify recovery. No database mutation, event replay or retry is proposed by this report.

## Closure criteria

- Error rate and p95 latency return to the service owner's agreed operating range over a representative observation window.
- The original payment operation succeeds through the same user/API path.
- Webhook processing and payment records reconcile without duplicate side effects.
- Residual risk and preventive follow-up have named owners.

## What this report deliberately does not claim

- No definitive root cause is assigned.
- No real customers, payments, production services or outage impact are represented.
- No SLO breach is asserted from seven synthetic log rows.
- No recovery or production remediation is claimed.
