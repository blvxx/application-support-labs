# Sample CI evidence — synthetic API/webhook lab

This page records one verified CI demonstration run for the local Fintech Support & QA Lab. All records, event identifiers, logs, and secrets in this environment are synthetic.

## Run references

- Commit: [e2225e5 — Add API webhook audit service and pilot materials](https://github.com/blvxx/application-support-labs/commit/e2225e54f7ef5735f705b0dc53640c6a35ab5962)
- Project workflow: [Fintech Support QA Lab — successful run](https://github.com/blvxx/application-support-labs/actions/runs/50748555202)
- Repository catalogue check: [Lab inventory integrity — successful run](https://github.com/blvxx/application-support-labs/actions/runs/50748555250)
- Run date: 21 December 2026 (UTC)

## Automated test suite

The uploaded JUnit report records:

| Measure | Result |
|---|---:|
| Tests | 76 |
| Failures | 0 |
| Errors | 0 |
| Skipped | 0 |

This confirms the tests executed by this workflow for this revision. It does not imply that every project in the repository or any production environment was tested.

## Local HTTP QA Runner

The Docker Compose smoke job ran the unified QA Runner against the loopback-only demo API and PostgreSQL.

| Measure | Result |
|---|---:|
| Scenarios | 12 |
| Passed | 12 |
| Failed | 0 |
| Runner result | PASS |
| Execution target | http://127.0.0.1:8000 |
| Data | Synthetic local records only |

The scenario set includes valid payment creation, invalid amount and currency inputs, invalid webhook signatures, unknown payments, malformed signed JSON, idempotent retry bursts, terminal-state protection, and read-only reconciliation.

The runner checks both HTTP responses and persisted state. In particular, the retry-burst scenario verifies that repeated delivery does not create multiple event records or duplicate ledger postings.

## Read-only diagnostics

The uploaded diagnostics JSON recorded:

- /health: HTTP 200, healthy.
- /health/ready: HTTP 200, healthy.
- /ops/reconciliation: HTTP 200, healthy, no findings in this run.
- PostgreSQL connection: available.
- Diagnostic table snapshot: one synthetic payment, zero webhook events, and zero ledger entries at the time diagnostics ran.

The table snapshot was generated before the QA Runner created its own scenario records. It is not a result count for the completed QA run.

## Important interpretation of the handover priority

The sample handover report recommends **P2 — High** because the bundled synthetic log fixture contains one ERROR event. The fixture also contains one WARNING and four INFO events.

That priority is a deterministic triage recommendation based on the configured log rules. It is **not** evidence that the demo API or PostgreSQL was unavailable: the health, readiness, reconciliation, and database checks above were healthy.

When presenting the report, explain this explicitly. Do not describe the synthetic fixture as a real incident or use it to claim an actual service outage.

## What this evidence supports

It supports the following portfolio statements:

- The project has an automated test suite with 76 passing tests in this recorded workflow run.
- The local QA Runner completed 12 synthetic scenarios successfully.
- The workflow exercised a PostgreSQL-backed Docker Compose environment.
- The diagnostics tool generated a privacy-conscious report and handover from synthetic evidence.

## What this evidence does not support

It does not prove:

- Integration with Stripe, a bank, a CRM, an e-commerce platform, or another external provider.
- A paid customer engagement or commercial deployment.
- Production readiness, a production SLA, or measurable customer savings.
- Financial accounting correctness, PCI DSS compliance, or security certification.
- That an external sender will retry, order, or sign events in the same way as this local demo.

Use this evidence as a reproducible engineering demonstration, not as a substitute for a client-specific staging assessment.
