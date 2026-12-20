"""Generate a deterministic, synthetic payment API negative-test catalogue."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


SCENARIOS = [
    {
        "id": "PAY-001",
        "name": "Create a valid payment",
        "category": "baseline",
        "priority": "P3",
        "method": "POST",
        "endpoint": "/payments",
        "prerequisites": ["API and database are ready."],
        "request": {
            "customer_reference": "QA-ORDER-001",
            "amount_minor": 12500,
            "currency": "RUB",
        },
        "expected_http": 201,
        "expected_behavior": "Create one pending payment and return its generated ID.",
    },
    {
        "id": "PAY-002",
        "name": "Reject zero amount",
        "category": "validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/payments",
        "prerequisites": [],
        "request": {
            "customer_reference": "QA-ORDER-ZERO",
            "amount_minor": 0,
            "currency": "RUB",
        },
        "expected_http": 422,
        "expected_behavior": "Reject the amount; do not create a payment.",
    },
    {
        "id": "PAY-003",
        "name": "Reject fractional amount",
        "category": "validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/payments",
        "prerequisites": [],
        "request": {
            "customer_reference": "QA-ORDER-FRACTION",
            "amount_minor": 125.5,
            "currency": "RUB",
        },
        "expected_http": 422,
        "expected_behavior": "Reject non-integer minor currency units.",
    },
    {
        "id": "PAY-004",
        "name": "Reject boolean amount",
        "category": "validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/payments",
        "prerequisites": [],
        "request": {
            "customer_reference": "QA-ORDER-BOOL",
            "amount_minor": True,
            "currency": "RUB",
        },
        "expected_http": 422,
        "expected_behavior": "Reject booleans instead of coercing True to 1.",
    },
    {
        "id": "PAY-005",
        "name": "Reject blank customer reference",
        "category": "validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/payments",
        "prerequisites": [],
        "request": {
            "customer_reference": "   ",
            "amount_minor": 12500,
            "currency": "RUB",
        },
        "expected_http": 422,
        "expected_behavior": "Trim the value, reject the empty reference and create no payment.",
    },
    {
        "id": "PAY-006",
        "name": "Reject unsupported currency format",
        "category": "validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/payments",
        "prerequisites": [],
        "request": {
            "customer_reference": "QA-ORDER-CURRENCY",
            "amount_minor": 12500,
            "currency": "rub",
        },
        "expected_http": 422,
        "expected_behavior": "Reject a currency code that is not three uppercase letters.",
    },
    {
        "id": "WH-001",
        "name": "Reject invalid webhook signature",
        "category": "webhook-security",
        "priority": "P1",
        "method": "POST",
        "endpoint": "/webhooks/payment-status",
        "prerequisites": ["Create a pending payment and substitute its ID."],
        "request": {
            "headers": {"X-Signature": "sha256=invalid"},
            "body": {
                "event_id": "evt-qa-invalid-signature",
                "payment_id": "{{PAYMENT_ID}}",
                "status": "paid",
            },
        },
        "expected_http": 401,
        "expected_behavior": "Reject the webhook; payment remains pending and no ledger lines are created.",
    },
    {
        "id": "WH-002",
        "name": "Reject unknown payment",
        "category": "webhook-validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/webhooks/payment-status",
        "prerequisites": [
            "Use a payment ID that does not exist.",
            "Sign the exact raw JSON body with the local WEBHOOK_SECRET.",
        ],
        "request": {
            "headers": {"X-Signature": "sha256=<HMAC_OF_EXACT_RAW_BODY>"},
            "body": {
                "event_id": "evt-qa-unknown-payment",
                "payment_id": 999999,
                "status": "paid",
            },
        },
        "expected_http": 404,
        "expected_behavior": "Return Payment not found; do not create webhook or ledger records.",
    },
    {
        "id": "WH-003",
        "name": "Reject malformed signed JSON",
        "category": "webhook-validation",
        "priority": "P2",
        "method": "POST",
        "endpoint": "/webhooks/payment-status",
        "prerequisites": [
            "Sign the exact malformed raw bytes with the local WEBHOOK_SECRET.",
        ],
        "request": {
            "headers": {"X-Signature": "sha256=<HMAC_OF_EXACT_RAW_BODY>"},
            "raw_body": "{\"event_id\":",
        },
        "expected_http": 422,
        "expected_behavior": "Reject invalid JSON without changing any payment state.",
    },
    {
        "id": "WH-004",
        "name": "Verify idempotent retry burst",
        "category": "idempotency",
        "priority": "P1",
        "method": "POST",
        "endpoint": "/webhooks/payment-status",
        "prerequisites": [
            "Create one pending payment.",
            "Use one stable event ID and sign the exact request bytes.",
        ],
        "request": {
            "headers": {"X-Signature": "sha256=<HMAC_OF_EXACT_RAW_BODY>"},
            "body": {
                "event_id": "evt-qa-retry-burst",
                "payment_id": "{{PAYMENT_ID}}",
                "status": "paid",
            },
            "repeat_count": 10,
        },
        "expected_http": [200],
        "expected_behavior": "First delivery is accepted; subsequent deliveries return duplicate=true. Exactly two ledger lines exist.",
    },
    {
        "id": "PAY-007",
        "name": "Reject transition from paid to failed",
        "category": "state-transition",
        "priority": "P2",
        "method": "PATCH",
        "endpoint": "/payments/{{PAYMENT_ID}}/status",
        "prerequisites": ["Create a payment and transition it to paid."],
        "request": {"status": "failed"},
        "expected_http": 409,
        "expected_behavior": "Preserve the terminal paid state and its original ledger journal.",
    },
    {
        "id": "OPS-001",
        "name": "Reconciliation is read-only",
        "category": "reconciliation",
        "priority": "P1",
        "method": "GET",
        "endpoint": "/ops/reconciliation",
        "prerequisites": ["Create and settle one valid payment."],
        "request": None,
        "expected_http": 200,
        "expected_behavior": "Return a report without modifying payment, webhook or ledger rows.",
    },
]


def build_catalogue() -> dict:
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scope": "synthetic QA templates; no API calls were made",
        "secrets_included": False,
        "scenarios": SCENARIOS,
    }


def render_markdown(catalogue: dict) -> str:
    lines = [
        "# FinTech Payment API — QA Scenario Catalogue",
        "",
        f"- Generated (UTC): {catalogue['generated_at']}",
        "- Scope: synthetic templates; no API calls were made",
        "- Secrets included: no",
        "",
        "| ID | Scenario | Category | Priority | Method | Expected HTTP |",
        "|---|---|---|---|---|---:|",
    ]
    for item in catalogue["scenarios"]:
        expected = item["expected_http"]
        if isinstance(expected, list):
            expected = ", ".join(str(value) for value in expected)
        lines.append(
            f"| {item['id']} | {item['name']} | {item['category']} | "
            f"{item['priority']} | {item['method']} | {expected} |"
        )
    for item in catalogue["scenarios"]:
        lines.extend(
            [
                "",
                f"## {item['id']} — {item['name']}",
                "",
                f"**Endpoint:** `{item['method']} {item['endpoint']}`",
                "",
                f"**Expected HTTP:** `{item['expected_http']}`",
                "",
                "**Prerequisites:**",
            ]
        )
        prerequisites = item["prerequisites"] or ["None."]
        lines.extend(f"- {step}" for step in prerequisites)
        lines.extend(["", "**Request template:**", "", "```json"])
        lines.append(json.dumps(item["request"], indent=2, ensure_ascii=False))
        lines.extend(
            [
                "```",
                "",
                f"**Expected behavior:** {item['expected_behavior']}",
            ]
        )
    lines.extend(["", "## Execution boundaries", ""])
    lines.append(
        "Use synthetic IDs and a local test secret only. Do not send these scenarios "
        "to a real payment provider or production system. Webhook signatures must be "
        "computed over the exact raw body bytes."
    )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate synthetic negative/positive payment API QA scenario templates"
    )
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument("--output", type=Path, help="Output file; omit to print to stdout")
    args = parser.parse_args()

    try:
        catalogue = build_catalogue()
        rendered = (
            json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n"
            if args.format == "json"
            else render_markdown(catalogue)
        )
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rendered, encoding="utf-8")
            print(f"Generated {len(catalogue['scenarios'])} scenarios in {args.output}")
        else:
            print(rendered, end="")
        return 0
    except OSError as exc:
        print(f"Scenario generation failed: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
