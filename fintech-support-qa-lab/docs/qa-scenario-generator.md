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

## Safety boundary

Use only the local synthetic lab. Do not send examples to a real payment provider or production endpoint. Do not use real cardholder data, customer identifiers, event IDs or secrets.
