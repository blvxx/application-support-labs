# Payment API QA scenario generator

The generator creates a reusable catalogue of positive, negative, webhook-security, state-transition, idempotency and reconciliation test cases.

It does not call the API, create payments, generate signatures or use a real payment secret.

## Generate a catalogue

From the `fintech-support-qa-lab` directory:

```bash
python scripts/generate_qa_scenarios.py
```

By default, Markdown is printed to standard output. Save JSON for tooling:

```bash
python scripts/generate_qa_scenarios.py --format json --output reports/qa-scenarios.json
```

Save Markdown for review or handover:

```bash
python scripts/generate_qa_scenarios.py --format markdown --output reports/qa-scenarios.md
```

## Current scenario groups

The catalogue includes:
- Payment creation baseline.
- Zero, fractional and boolean amount rejection.
- Blank customer-reference and invalid-currency rejection.
- Invalid webhook signature rejection.
- Unknown payment and malformed signed JSON.
- Idempotent webhook retry burst.
- Invalid terminal payment transition.
- Read-only reconciliation.

Each case includes a stable ID, category, priority, method, endpoint, prerequisites, request template, expected HTTP status and expected behavior.

## Using the templates

1. Run the lab locally against synthetic data.
2. Replace placeholders such as `{{PAYMENT_ID}}` with IDs created in that test run.
3. For valid webhook cases, calculate HMAC-SHA256 over the exact raw body bytes with a local test secret. Never store the secret in the scenario catalogue.
4. Verify both the HTTP response and persisted state: payment status, webhook event count and exactly two ledger lines after one successful settlement.
5. Keep negative test assertions explicit: a rejected request must not unexpectedly change payment or ledger records.

The generated catalogue is a test-design aid, not proof that the cases have been executed. Automated execution evidence comes from pytest and the FinTech GitHub Actions workflow.

## Execute the catalogue with the local QA Runner

The unified runner now implements the 12 catalogue IDs and performs the requests, signatures and state assertions automatically. It is separate from the offline generator: generating a catalogue does not execute it.

Start the disposable local Compose stack, then run from this directory:

PowerShell (Windows):

```powershell
docker compose up --build -d
$env:WEBHOOK_SECRET = "local-demo-secret-change-me"
python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write --json-output reports/local-qa-runner.json --markdown-output reports/local-qa-runner.md
```

Bash:

```bash
docker compose up --build -d
export WEBHOOK_SECRET=local-demo-secret-change-me
python scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write --json-output reports/local-qa-runner.json --markdown-output reports/local-qa-runner.md
```

The API container and runner process must use the same local `WEBHOOK_SECRET`. The Compose file supplies the demo value to the container; you must also set it in the shell that launches the runner. In PowerShell, use `$env:WEBHOOK_SECRET = "local-demo-secret-change-me"`; in Bash, use `export WEBHOOK_SECRET=local-demo-secret-change-me`. For a separately started API, set the same environment variable on both processes; do not pass it on the command line. The value is only for this disposable sandbox.

The runner checks all scenario IDs against the catalogue and reports PASS/FAIL per case. It verifies rejected requests leave persisted counts unchanged, invalid webhooks do not settle payments, a ten-request retry burst creates one webhook event and exactly two ledger entries, a paid payment cannot transition to failed, and reconciliation is read-only. Reconciliation counts include payments, webhook events, journals and ledger lines.

Use a disposable local database only. The runner requires `--allow-write`, accepts only literal loopback IPv4/IPv6 addresses, uses plain HTTP, and does not follow redirects. It creates synthetic records and does not delete them. The runner report excludes secrets and raw response bodies. Stop Compose with `docker compose down -v` only when you are ready to remove that disposable database volume.

## Safety boundary

Use only the local synthetic lab. Do not send examples to a real payment provider or production endpoint. Do not use real cardholder data, customer identifiers, event IDs or secrets.
