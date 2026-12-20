# Payment lifecycle

## States

- `pending` — payment was created and is awaiting a result.
- `paid` — payment completed successfully.
- `failed` — payment failed.

## Allowed transitions

```text
pending -> paid
pending -> failed
paid    -> (terminal)
failed  -> (terminal)
```

A request that attempts an unsupported transition returns HTTP 409 Conflict. A request for a missing payment returns HTTP 404 Not Found. Invalid request fields return HTTP 422 Unprocessable Entity.

## Demo settlement ledger

When a payment moves from `pending` to `paid`, the same database transaction creates two ledger lines:

| Account | Side | Amount |
|---|---|---|
| `processor_clearing` | Debit | Payment amount |
| `merchant_payable` | Credit | Payment amount |

The two lines share a journal ID, payment ID and currency. Their debit and credit totals must match. A webhook event ID is stored as the source reference when settlement came from a webhook; a direct API status update has no webhook source reference. The unique payment/account constraint prevents a second posting for the same payment.

This is an illustrative settlement posting only. It is not a complete chart of accounts and does not model fees, taxes, refunds, reserves, chargebacks or bank settlement.

## Reconciliation

`GET /ops/reconciliation` performs a read-only comparison of payment states and ledger lines. It reports paid payments without a journal, journals attached to non-paid payments, malformed journal lines, imbalanced debit/credit totals and amount/currency mismatches. It never repairs or changes records.

Run it after a controlled demo payment or during an investigation. Treat any finding as an investigation task: preserve evidence and identify the owning event before making a separately reviewed correction. The demo endpoint has no authentication and must not be exposed as-is in a real environment.

## Support checks

When a customer reports that an order is not paid:

1. Ask for the order/customer reference; do not request card data or secrets.
2. Retrieve the payment using `GET /payments/{payment_id}` when an internal payment ID is known.
3. Compare the payment status and amount with the order record in the relevant system.
4. Check application logs around the event timestamp.
5. Record the observed state, request/correlation identifiers and next action.
6. Escalate discrepancies with evidence; never manually mark a real payment as paid.

All examples in this lab use synthetic data.
