# Application Support L2 Engineering Lab

> A reproducible, synthetic case study for Application Support / Production Support engineering. It demonstrates investigation methods and engineering artifacts; it is not a production deployment or a claim of commercial experience with this exact system.

## Scenario

A payment API begins returning intermittent 503/504 responses. Some requests are slow, while health checks remain green. The task is to correlate request evidence, identify the failing boundary, validate data consistency and prepare a safe escalation.

## What is included

| Artifact | Engineering evidence |
|---|---|
| [JSONL log triage CLI](./src/log_triage.py) | Typed parsing, correlation-ID filtering, endpoint-level error/latency summaries, p95 latency, HTTP 5xx rate and malformed-row reporting |
| [Unit tests](./tests/test_log_triage.py) | Valid/invalid input, error classification, filtering and empty-input behavior |
| [Synthetic logs](./samples/payment-api.jsonl) | Mixed success, 5xx, slow request and healthy endpoint events |
| [PostgreSQL investigation pack](./sql/investigation.sql) | Payment state, duplicate webhooks, orphan events and audit timeline queries |
| [L2 incident runbook](./docs/incident-runbook.md) | Scope, timeline, dependency analysis, data integrity, escalation and recovery |\n| [Sample incident report](./docs/sample-incident-report.md) | Evidence table, timeline, competing hypotheses, confidence, escalation request and closure criteria |

## Run locally

Requires Python 3.10+; the CLI and tests use only the standard library.

~~~bash
python -m unittest discover -s application-support-l2-lab/tests -v
python application-support-l2-lab/src/log_triage.py --input application-support-l2-lab/samples/payment-api.jsonl
python application-support-l2-lab/src/log_triage.py --input application-support-l2-lab/samples/payment-api.jsonl --request-id req-a102 --json
~~~

## Expected observations

With the default 1000 ms threshold, the synthetic dataset contains 3 HTTP 5xx events and 4 slow events. The sample includes a pool-exhaustion message and an upstream timeout; these are investigation leads, not proof of root cause. The health endpoint remains successful, illustrating why a green health check does not necessarily mean every business operation is healthy.

The checked-in sample produces a descriptive HTTP 5xx rate of 42.86% and nearest-rank p95 latency of 2200 ms. Both values are explicitly sample-only and must not be interpreted as production SLOs.\n\n## Design choices

- **Evidence before diagnosis:** the tool reports observed patterns and explicitly avoids asserting causality.
- **Safe by default:** local file input only; no network calls, database writes or production credentials.
- **Robust parsing:** malformed JSONL rows are reported without discarding valid neighboring events.
- **Correlation-first:** request ID filtering supports tracing a single transaction through multiple services.\n- **Operational metrics:** p95 uses the documented nearest-rank method; error rate reports its denominator and returns null for an empty status sample.
- **Bounded SQL:** sample queries use time windows and limits and are intended for a read-only role.
- **Human-owned changes:** replay, retry, repair and rollback require service-owner approval.

## Limitations and next steps

This is a focused support lab, not a full observability platform. It does not parse distributed traces, calculate statistically meaningful SLOs from a large time series, connect to a real PostgreSQL instance or automatically remediate incidents. Those are deliberate scope boundaries.

**Skills:** Python · JSONL · HTTP · REST API · PostgreSQL · SQL · correlation IDs · incident triage · RCA · idempotency · read-only investigation · escalation.
