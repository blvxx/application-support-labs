# Application Support L2 — Incident Investigation Runbook

> Synthetic training material. No production system, customer or payment data is used.

## Objective

Move from a user-reported symptom to an evidence-backed incident assessment without making unsafe changes or claiming a root cause before it is proven.

## 1. Establish scope and impact

Capture:
- affected service, operation and customer segment;
- first observed time and timezone;
- one or more correlation/request IDs;
- exact error and HTTP status;
- number of affected users/transactions and business impact;
- last known good time and recent deployments/configuration changes.

Separate a single-request failure from a service-wide degradation. Check the incident channel/status page before running deeper queries.

## 2. Build a request timeline

1. Search logs by correlation ID.
2. Follow the request across gateway, application and dependency logs.
3. Compare timestamps, status codes, latency and retry count.
4. Identify the first failing boundary, not merely the last visible error.
5. Preserve source timestamps and timezone; do not silently normalize ambiguous timestamps.

Run the local synthetic example:

~~~bash
python -m unittest discover -s application-support-l2-lab/tests -v
python application-support-l2-lab/src/log_triage.py \
  --input application-support-l2-lab/samples/payment-api.jsonl --slow-ms 1000
python application-support-l2-lab/src/log_triage.py \
  --input application-support-l2-lab/samples/payment-api.jsonl --request-id req-a102 --json
~~~

The parser reports malformed JSONL rows separately, filters by request ID and summarizes 5xx/latency evidence by endpoint. It does not infer a definitive root cause.

## 3. Validate application and dependency behavior

| Signal | Questions |
|---|---|
| HTTP 5xx | Which component generated the response? Is it consistent across instances? |
| HTTP 4xx | Is this expected validation/auth behavior or a regression? |
| Latency | Is time spent in the application, database, network or upstream dependency? |
| Connection pool | Are connections exhausted, leaked, slow to release or blocked by a dependency? |
| Retries | Are retries amplifying load or causing duplicate side effects? |
| Queue/webhook | Is the event accepted, processed, retried, dead-lettered or missing? |

Use the [read-only PostgreSQL investigation pack](../sql/investigation.sql) to inspect state, duplicates, orphan events and audit history. The examples use psycopg-style named placeholders (for example, `%(window_start)s`); bind values through the approved SQL client. Never concatenate untrusted input into SQL.

## 4. Data-integrity checks

- Compare external provider event IDs with internal processing records.
- Check idempotency keys and duplicate delivery behavior.
- Reconcile payment references and status transitions.
- Preserve the original records and timestamps.
- Do not manually edit payment, ledger or webhook rows to make dashboards look consistent.

Any repair, replay, refund, retry or backfill is a controlled change: require an owner, impact assessment, approval, idempotency plan, rollback/compensation plan and post-change reconciliation.

## 5. Hypothesis and confidence

Record each hypothesis with:
- supporting evidence (log line, query result, metric, trace);
- contradicting evidence;
- confidence: low / medium / high;
- next safe test that could falsify it.

A correlation is not causation. Example: pool exhaustion may explain slow upstream requests, but validate database health, connection usage, query duration and deployment history before naming the root cause.

## 6. Escalation package

Include:
- concise impact statement and severity rationale;
- UTC/local time window and affected environment;
- correlation IDs and sanitized evidence;
- timeline with first failure and last known good;
- checks performed and their results;
- current hypothesis and confidence;
- explicit request to the owning team;
- actions intentionally not taken because approval/permissions are required.

## 7. Recovery and closure

1. Obtain confirmation from the service owner that the mitigation is safe.
2. Verify health, error rate and latency after the change.
3. Reconcile affected records and check for duplicate/missing events.
4. Ask the reporter to retry the original operation when appropriate.
5. Record residual risk, follow-up owner and prevention work.
6. Close only when the agreed acceptance criteria are met.

## Safety boundaries

- Use least-privilege, read-only database access for investigation.
- Mask tokens, credentials, personal data and payment details in evidence.
- Never paste secrets into tickets or public repositories.
- Do not disable auth, TLS, rate limits, security controls or idempotency.
- Do not run destructive SQL, production replays or mass retries as a support shortcut.
