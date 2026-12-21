# Fintech Support & QA Lab

A practical sandbox for demonstrating API testing, SQL investigation, incident troubleshooting, webhook integrations and technical documentation.

> This is a learning/demo project. It does not process real payments, connect to a bank, or contain real customer data.

## Scope

- FastAPI service for a minimal payment lifecycle.
- SQLAlchemy persistence; SQLite for local tests and PostgreSQL in Docker.
- Balanced two-line demo settlement ledger, posted atomically with the paid transition.
- Read-only payment/ledger reconciliation endpoint with machine-readable discrepancy findings.
- Isolated financial incident simulator for duplicate-payment candidates, stale pending payments and ledger corruption.
- Read-only support diagnostics CLI with API/PostgreSQL/log checks, priority classification and Markdown L2 handover.
- Data-driven QA scenario generator plus a local QA Runner that executes all 12 cases and verifies HTTP responses, payment states, webhook idempotency and ledger persistence.
- Automated API, OpenAPI contract, QA Runner transport and CLI tests with pytest and FastAPI TestClient; Ruff and pytest-cov checks are part of CI.
- HMAC-SHA256 webhook signature validation.
- Idempotent webhook processing with event-ID uniqueness and canonical payload-hash conflict detection; harmless JSON whitespace/key-order differences do not create false conflicts.
- Strict minor-unit integer validation and normalized customer/event identifiers.
- SQL investigation playbook with practical support queries.
- Synthetic JSONL logs and a Python CLI for filtering by correlation ID or severity.
- GitHub Actions CI for automated tests, including a live PostgreSQL API integration check and a Docker Compose build/start/health/payment smoke test.

## Quick start (local)

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --app-dir src
```

For local webhook testing, set `WEBHOOK_SECRET` to a private test value before starting the API. The built-in default is for local demonstration only and must not be used in a real environment.

Open Swagger UI at http://127.0.0.1:8000/docs.

## Run tests

```bash
pytest -q
```

## CI evidence

[Fintech Support QA Lab — successful GitHub Actions run](https://github.com/blvxx/application-support-labs/actions/runs/50722811517)  
Verified revision: `1bff378` · **76 tests passed**, with **89.17% total coverage** (CI minimum: 80%). The QA Runner itself is at 95% coverage. Ruff, PostgreSQL integration and Docker Compose smoke passed; the Compose job executed **12/12 scenarios** over local HTTP against PostgreSQL, including retry idempotency and ledger assertions. CI uploaded coverage, JUnit, scenario, incident-simulator and L2 handover artifacts. One non-blocking upstream Starlette/AnyIO deprecation warning remains.

## Client-facing audit pack

The lab also includes materials for a scoped **API & Webhook Reliability Audit** service. These materials describe an engineering review of one integration flow in a staging/sandbox environment; they do not present this demo as a production payment product.

- [Service offer (English)](docs/service-offer.en.md)
- [Описание услуги (русский)](docs/service-offer.ru.md)
- [Client demo walkthrough](docs/demo-walkthrough.md)
- [Verified sample CI evidence](docs/sample-ci-evidence.md)
- [Audit report template](docs/audit-report-template.md)
- [Internal first-pilot readiness plan (Russian)](docs/commercial-readiness-plan.ru.md)

## Simulate a financial incident

Run the incident simulator from this directory:

```bash
python scripts/simulate_financial_incident.py
```

Save the JSON evidence report:

```bash
python scripts/simulate_financial_incident.py --output reports/financial-incident-report.json
```

The simulator always overrides `DATABASE_URL` and uses a temporary SQLite database that is removed at exit. It never uses the application's configured database, sends real webhooks or performs recovery actions. Scenarios, finding codes and safe investigation steps are documented in [docs/financial-incident-simulation.md](docs/financial-incident-simulation.md).

## Collect support diagnostics and create an L2 handover

Run the read-only diagnostics CLI:

```bash
python scripts/support_diagnostics.py
```

To probe a local API, inspect a database and save both JSON and Markdown handover reports:

```bash
python scripts/support_diagnostics.py \
  --base-url http://localhost:8000 \
  --database-url "$DATABASE_URL" \
  --logfile samples/payment-api.log \
  --iterations 5 \
  --json-output reports/support-diagnostics.json \
  --markdown-output reports/l2-handover.md
```

The CLI sends GET requests only, performs PostgreSQL checks in a read-only transaction, opens existing SQLite files in read-only mode and never copies raw log messages, customer references or credentials into reports. Up to 50 repeated health/readiness probes provide a small read-only availability/latency smoke test. Priority mapping and privacy boundaries are documented in [docs/support-diagnostics.md](docs/support-diagnostics.md).

The same diagnostic CLI runs in the Docker Compose CI job; CI uploads JSON and Markdown handover artifacts alongside the test reports.

## Generate a QA scenario catalogue

Generate reusable positive and negative payment/webhook test templates:

```bash
python scripts/generate_qa_scenarios.py
python scripts/generate_qa_scenarios.py --format json --output reports/qa-scenarios.json
python scripts/generate_qa_scenarios.py --format markdown --output reports/qa-scenarios.md
```

The catalogue includes validation, signature, unknown-payment, malformed-payload, terminal-state, retry-burst and reconciliation cases. It does not call the API or contain a real webhook secret. Follow [docs/qa-scenario-generator.md](docs/qa-scenario-generator.md) to execute the templates safely.

## Execute the complete local QA suite

The scenario generator above creates templates only. The unified runner executes all 12 scenarios against a local API and writes per-case PASS/FAIL evidence. It checks both HTTP results and persisted row counts, including exactly two ledger lines and one webhook event after a ten-delivery retry burst.

Start the stack from this directory:

```bash
docker compose up --build -d
```

Run the suite from the same directory. The Compose API container has a local-only demo secret configured. The process launching the runner must receive the same value too.

PowerShell (Windows):

```powershell
$env:WEBHOOK_SECRET = "local-demo-secret-change-me"
python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write --json-output reports/local-qa-runner.json --markdown-output reports/local-qa-runner.md
```

Bash:

```bash
export WEBHOOK_SECRET=local-demo-secret-change-me
python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write --json-output reports/local-qa-runner.json --markdown-output reports/local-qa-runner.md
```

The value above is deliberately a demo secret for this disposable sandbox; the API container and runner process must use the same local test value. Do not reuse it for any real integration.

The runner is intentionally limited to literal loopback IPs over plain HTTP, requires the explicit `--allow-write` opt-in, reads `WEBHOOK_SECRET` from the environment, and never follows redirects. It creates synthetic payments and changes states; it does not delete rows or reset the database. Use only a disposable local lab database, never an existing or production database. After reviewing any evidence you need, stop the stack with `docker compose down -v`; this removes the Compose database volume and its contents.

For API contract and state verification in CI, pytest runs the same runner against an isolated FastAPI test database. Docker Compose CI also executes the runner over real local HTTP and PostgreSQL.

## Analyze the synthetic logs

From the project root:

```bash
python scripts/analyze_logs.py
python scripts/analyze_logs.py --level ERROR
python scripts/analyze_logs.py --correlation-id corr-a81
```

The sample dataset is in `samples/payment-api.log`. It contains synthetic events only.

## Run with PostgreSQL

```bash
docker compose up --build
```

The API is available at http://localhost:8000 and PostgreSQL is exposed on port 5432.

## Postman collection

Import `postman/fintech-support-qa-lab.postman_collection.json` into Postman. Set the collection variables `baseUrl` (default `http://localhost:8000`) and `webhook_secret` to the same value as the API `WEBHOOK_SECRET`. Run the requests in order: health check, create payment, retrieve payment, signed webhook, read-only reconciliation, then the invalid-transition check. The webhook pre-request script calculates the HMAC-SHA256 signature and generates a fresh event ID for each run.

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Process health check |
| GET | `/health/ready` | Database readiness check (`SELECT 1`) |
| POST | `/payments` | Create a demo payment |
| GET | `/payments/{payment_id}` | Retrieve payment |
| PATCH | `/payments/{payment_id}/status` | Change payment status |
| POST | `/webhooks/payment-status` | Receive signed, idempotent payment events |
| GET | `/ops/reconciliation` | Read-only payment/ledger consistency report |

Webhook details are documented in [docs/webhooks.md](docs/webhooks.md). Ledger semantics and reconciliation are covered in [docs/payment-lifecycle.md](docs/payment-lifecycle.md). The [financial incident simulation](docs/financial-incident-simulation.md) describes the isolated scenarios and safe handling. Read-only SQL support queries are in [docs/sql-investigation.md](docs/sql-investigation.md), and incident diagnosis/recovery steps are in [docs/incident-runbook.md](docs/incident-runbook.md).

## Project structure

```
src/app/       FastAPI application, payment persistence and settlement ledger
tests/         API, webhook, diagnostics, QA scenario, incident and log analyzer tests
docs/          Support, diagnostics, QA scenario and integration documentation
samples/       Synthetic application logs
scripts/       Log analysis CLI
```

## Roadmap

- [x] Initial API and automated tests
- [x] Webhook HMAC signature validation
- [x] Idempotent webhook processing, canonical payload hashing and event conflict detection
- [x] Strict input validation for money amounts and normalized identifiers
- [x] Atomic double-entry demo settlement journal for successful payments
- [x] Read-only payment/ledger reconciliation and discrepancy detection
- [x] Duplicate-paid and stale-pending incident candidate detection
- [x] Isolated financial incident simulator with JSON report and safe recovery recommendations
- [x] Read-only API/PostgreSQL/log diagnostics and L2 handover CLI
- [x] Data-driven QA scenario catalogue generator (JSON/Markdown)
- [x] Small repeated GET health/readiness smoke checks and negative webhook/retry-burst tests
- [x] SQL investigation playbook
- [x] Synthetic incident logs and analysis CLI
- [x] PostgreSQL API and signed-webhook integration test in CI
- [x] Database readiness endpoint and outage handling test
- [x] Docker Compose build and API smoke test in CI
- [ ] Local Docker Compose smoke test
- [x] Postman collection with signed webhook request

## Support diagnostic scope

The support diagnostics CLI is read-only. It sends GET requests to the API, uses a read-only PostgreSQL transaction or SQLite URI mode `ro`, summarizes approved log metadata and emits a privacy-conscious handover. It does not contain a recovery command. Use it only with an environment you are authorized to inspect; do not expose the demo reconciliation endpoint outside a controlled local environment. Details are in [docs/support-diagnostics.md](docs/support-diagnostics.md).

## Ledger and reconciliation scope

The demo posts a balanced `processor_clearing` debit and `merchant_payable` credit when a payment becomes `paid`. Both lines are stored in the same transaction as the payment transition and, for webhook-driven changes, the webhook event. The reconciliation endpoint detects missing, unexpected, malformed, unbalanced or amount/currency-mismatched ledger lines. It never repairs records automatically.

These postings are illustrative, not a complete accounting model. The reconciliation endpoint is unauthenticated in this local demo and must not be exposed as-is outside a controlled learning environment.

## Transparency

All records are generated locally for demonstration. No production systems, real payments or personal data are used.
