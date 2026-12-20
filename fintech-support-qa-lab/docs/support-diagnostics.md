# Read-only support diagnostics and L2 handover

The support diagnostics CLI combines API health, payment reconciliation, JSONL log metadata and optional database row counts into a machine-readable report and a Markdown handover.

It is intended for local/demo support exercises. It does not change payment state, replay webhooks, repair journals, restart services or issue refunds.

## Run locally

From the `fintech-support-qa-lab` directory:

```bash
python scripts/support_diagnostics.py
```

By default this reads only the bundled synthetic log sample and prints a Markdown triage summary.

To probe the local API, inspect an explicitly supplied database and save both reports:

```bash
python scripts/support_diagnostics.py \
  --base-url http://localhost:8000 \
  --database-url "$DATABASE_URL" \
  --logfile samples/payment-api.log \
  --iterations 5 \
  --json-output reports/support-diagnostics.json \
  --markdown-output reports/l2-handover.md
```

On PowerShell, pass the environment value as `--database-url $env:DATABASE_URL`. Keep credentials in an environment variable or approved secret store; never paste a real connection string into source control, tickets or a shared report.

For a log file from a controlled test environment:

```bash
python scripts/support_diagnostics.py --logfile path/to/sanitized-events.jsonl
```

The `--iterations` option repeats only the API `GET /health` and `GET /health/ready` probes. It is a small read-only availability/latency smoke test, capped at 50 iterations. Reconciliation is fetched once per run.

## What it checks

| Source | Read-only checks |
|---|---|
| API | `GET /health`, `GET /health/ready`, `GET /ops/reconciliation` |
| PostgreSQL | `SET TRANSACTION READ ONLY`, `SELECT 1`, counts for known lab tables when present |
| Existing SQLite file | Opens in URI `mode=ro`, enables `PRAGMA query_only`, counts known lab tables |
| JSONL logs | Counts events, approved severity values, safe event names and correlation IDs |

The tool does not create missing SQLite files. An unsupported database driver is reported as unsupported. Database URLs and driver error messages are never placed in the output.

## Priority mapping

- **P1 — Urgent:** API health/readiness failure, possible duplicate paid payments or financial ledger-integrity findings.
- **P2 — High:** stale pending payment, error log events, unavailable reconciliation or unavailable configured database diagnostics.
- **P3 — Normal:** warning events with no higher-priority finding.
- **P4 — Informational:** no issue detected by the configured sources.

The priority is a triage suggestion, not an automated incident declaration. A duplicate reference is only a candidate until processor transaction IDs and settlement evidence have been compared. A stale pending payment does not prove a webhook was lost.

Use `--strict` to return exit code 2 when the computed priority is P1 or P2. The report is still written before the exit code is returned.

## Privacy and evidence boundaries

- Raw log messages are never copied into reports.
- Customer references and webhook signatures are excluded from reconciliation findings.
- Only allowlisted event names, severity values and correlation IDs are included.
- Database connection strings, usernames, passwords and database error messages are not emitted.
- API checks send GET requests only and do not attach authentication headers or cookies.
- The demo reconciliation endpoint is unauthenticated; use it only in the local synthetic lab.

Treat generated reports as operational evidence: store them in an access-controlled location, verify the target environment and redact any additional environment-specific identifiers before sharing.

## Interpreting the handover

The Markdown report contains:
- Generated timestamp and suggested priority.
- API endpoint status and small-probe latency summary.
- Database engine and counts of known tables, when available.
- Log severity counts and selected correlation IDs.
- Sanitized reconciliation finding codes and payment identifiers.
- Recommended investigation steps and explicit evidence limitations.

No root cause is asserted from a single signal. Confirm upstream provider state, event delivery history and settlement evidence before a recovery decision.
