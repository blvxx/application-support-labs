# AGENTS.md — Fintech Support & QA Lab

## Project purpose
A local, synthetic payment API and webhook sandbox for support engineering, integration QA, PostgreSQL diagnostics and incident investigation. It does not process real payments or represent a production banking system.

## Read before changing
- `README.md` for setup and supported workflows.
- `src/app/main.py` for API contracts, payment transitions and webhook behavior.
- `tests/` for the expected API, integration and log-analysis behavior.
- `docs/payment-lifecycle.md`, `docs/webhooks.md`, `docs/sql-investigation.md` and `docs/incident-runbook.md` for operational boundaries.
- `.github/workflows/fintech-support-qa-lab.yml` for the checks that CI actually executes.

## Engineering rules
- Use synthetic identifiers, records, secrets and logs only. Never add real customer, cardholder, bank or production data.
- Keep payment amounts in minor currency units; do not use floating-point values for money.
- Keep payment status transitions explicit. Terminal states must not silently transition to another state.
- Verify webhook HMAC signatures over the exact raw request bytes.
- Keep idempotency based on the validated event content and a unique event ID. A retry with the same logical payload must not apply a second state change; reusing an event ID for different values must be rejected.
- Keep payment-state changes, webhook-event persistence and any resulting ledger journal in the same database transaction.
- When a payment becomes paid, create exactly two balanced ledger lines: debit `processor_clearing`, credit `merchant_payable`. Do not create settlement lines for failed payments.
- Keep reconciliation read-only. Report discrepancies with stable finding codes; do not silently repair payment or ledger rows.
- Detect duplicate paid payments as candidates only; require processor transaction IDs and settlement evidence before claiming a duplicate charge.
- Treat old pending payments as webhook-delivery investigation candidates, not proof that a webhook was lost.
- The incident simulator must override `DATABASE_URL`, use a temporary SQLite database, dispose its engine and never perform recovery actions or contact external providers.
- Support diagnostics must remain read-only: API checks use GET only; PostgreSQL starts a READ ONLY transaction; SQLite opens only an existing file in URI mode=ro.
- Never add raw log messages, customer references, signatures, database URLs, credentials or driver error messages to diagnostic output. Extend the allowlist only for clearly non-sensitive operational metadata.
- Keep API probe repetitions capped and limited to health/readiness endpoints. Do not create a high-volume load generator or write traffic.
- Keep priority mapping deterministic and distinguish investigation candidates from confirmed duplicate charges or lost webhooks.
- Generated handover reports must state evidence boundaries and must not assert root cause without corroborating evidence.
- QA scenario templates must use synthetic placeholders, stable IDs and explicit expected behavior; valid webhook examples must never embed a real secret or precomputed signature.
- Keep OpenAPI route contracts explicit, including raw-body webhook schema, signature header and documented error responses; update contract regression tests whenever a route changes.
- Keep Ruff checks active for the QA runner and transport/CLI/contract tests; maintain at least 80% measured coverage for app and scripts in CI. Cover safe CLI opt-in, env-secret loading, output files, stdout mode and sanitized error handling.
- Scenario generation is offline and must not send requests to an API or payment provider.
- The unified QA Runner must implement exactly the catalogue scenario IDs and assert both HTTP responses and persisted state; keep its transport loopback-only, require an explicit write opt-in, use only a local test secret from the environment, and never follow redirects.
- The runner creates synthetic rows and does not clean or reset databases. Documentation and CI must use a disposable lab database; never claim it is safe for production or shared environments.
- Add read-only reconciliation counters only for the operational row counts required by QA evidence; do not expose raw customer references, signatures or secret material.
- Treat the demo ledger as illustrative, not a complete accounting model. Do not claim real accounting, banking or regulatory correctness.
- SQL investigation examples should be read-only. Do not introduce manual state-repair SQL as a normal recovery path.
- Do not log secrets or raw authorization/signature material.
- Keep SQLite tests isolated from PostgreSQL integration checks. Restore FastAPI dependency overrides and dispose test engines during cleanup.
- Update the README and relevant runbooks when API behavior or supported test workflows change.

## Verification
From this directory:
```bash
pip install -r requirements.txt
pytest -q
python scripts/analyze_logs.py
python scripts/analyze_logs.py --level ERROR
python scripts/simulate_financial_incident.py
python scripts/support_diagnostics.py
python scripts/generate_qa_scenarios.py --format json --output reports/qa-scenarios.json
WEBHOOK_SECRET=local-demo-secret-change-me python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write
```

The CI workflow runs the test suite against a PostgreSQL service, runs the isolated incident simulator, and separately builds/runs Docker Compose with read-only API/PostgreSQL diagnostics and uploaded handover artifacts. Report only checks that have actually passed; do not claim production readiness, financial correctness certification or real payment processing.
