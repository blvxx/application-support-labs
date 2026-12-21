# Client demo walkthrough

This guide explains how to demonstrate the engineering approach behind the API & Webhook Reliability Audit using the local synthetic lab.

> **Evidence boundary:** this is a demonstration of a locally implemented API and webhook contract. It is not a live integration with Stripe, a bank, a CRM, an e-commerce platform, or another external provider. All records and secrets must remain synthetic.

## What the walkthrough demonstrates

- A service accepts a synthetic payment record.
- A signed webhook can transition the record through the demo lifecycle.
- A repeated event is handled idempotently.
- Reusing an event ID for different data is rejected.
- Invalid signatures and invalid state transitions are rejected.
- Reconciliation reports discrepancies without silently repairing data.
- The QA Runner checks HTTP behavior and persisted state, not only status codes.

The same testing pattern can be adapted to a CRM, lead, or order-status integration after the real client's contract and sandbox are reviewed.

## 1. Start an isolated local environment

Run all commands from the fintech-support-qa-lab directory. Use Docker Compose's disposable local database. Do not point the runner at a shared, staging, or production database.

PowerShell:

    docker compose up --build -d

    # The API container and the QA Runner must use the same local-only demo secret.
    $env:WEBHOOK_SECRET = "local-demo-secret-change-me"

    # Wait until the API reports database readiness.
    Invoke-RestMethod http://127.0.0.1:8000/health/ready

Bash:

    docker compose up --build -d
    export WEBHOOK_SECRET=local-demo-secret-change-me
    curl --fail http://127.0.0.1:8000/health/ready

The example secret is only for the disposable lab. Never reuse it in a real environment.

## 2. Run the complete QA scenario set

PowerShell:

    python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write --json-output reports/demo-qa-runner.json --markdown-output reports/demo-qa-runner.md

Bash:

    python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write --json-output reports/demo-qa-runner.json --markdown-output reports/demo-qa-runner.md

The runner executes the 12 catalogue scenarios against the local API. It creates synthetic rows and does not clean or reset the database. Review the JSON and Markdown reports for per-scenario PASS/FAIL evidence.

The runner is intentionally constrained to literal loopback addresses over plain HTTP, requires the explicit --allow-write option, reads the test secret from the environment, and does not follow redirects. Use only a disposable local lab database.

## 3. Generate a support handover

The diagnostics CLI performs read-only API checks and can summarize the bundled synthetic log sample.

PowerShell:

    python scripts/support_diagnostics.py --base-url http://127.0.0.1:8000 --logfile samples/payment-api.log --iterations 5 --json-output reports/demo-diagnostics.json --markdown-output reports/demo-handover.md

Bash:

    python scripts/support_diagnostics.py --base-url http://127.0.0.1:8000 --logfile samples/payment-api.log --iterations 5 --json-output reports/demo-diagnostics.json --markdown-output reports/demo-handover.md

This diagnostic command sends GET requests only. It does not repair records, replay webhooks, or change payment state. The API's reconciliation endpoint is unauthenticated in this demo and must stay local; do not expose the demo service to a public network.

## 4. Explain the evidence

Use the generated artifacts to show:

| Evidence | What it demonstrates | What it does not prove |
|---|---|---|
| QA Runner JSON/Markdown | Scenario-level HTTP and persisted-state assertions | Compatibility with an external provider |
| Diagnostics JSON | Health/readiness and configured read-only checks | Root cause when upstream evidence is missing |
| Handover Markdown | A structured support summary and next checks | That the suggested priority is a formal incident declaration |
| CI workflow | The checks executed by the recorded GitHub Actions run | Production readiness, customer impact, or a commercial deployment |

For a concise explanation, walk through one successful event, the same event delivered again, an invalid signature, and the reconciliation result. Use the existing Postman collection when you want to show the request/response interaction manually.



### Interpreting the bundled synthetic log sample

The bundled sample log intentionally includes one `ERROR` event and one `WARNING`. The diagnostics rules can therefore recommend P2 even when the API health, readiness, reconciliation, and database checks are healthy. This is a triage signal from the synthetic fixture, not evidence of a live service outage. See [the recorded sample CI evidence](sample-ci-evidence.md) before presenting this output to a client.

## 5. Stop and clean up

Only after saving the synthetic evidence you intend to keep:

    docker compose down -v

This removes the Compose database volume and its contents. Do not run this command against a non-disposable environment.

## Demo checklist

- [ ] State clearly that the environment and all records are synthetic.
- [ ] Show the API contract before running requests.
- [ ] Show that the same logical event is not applied twice.
- [ ] Show a rejected request that leaves persisted state unchanged.
- [ ] Show the read-only diagnostics and reconciliation evidence.
- [ ] Explain which findings would require provider-side delivery logs or client-side evidence.
- [ ] Do not claim that this demo is an external-provider integration or a production deployment.
