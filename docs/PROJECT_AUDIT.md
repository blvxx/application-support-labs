# Application Support Labs — project audit

**Audit date:** 2026-12-18

## Current shape

A collection of nine local support/operations labs: L2 diagnostics, data analytics, a fintech API sandbox, a game-support casebook, help-desk workflows, incident investigation, production incident simulation, Linux support and support-operations analytics. The root is an aggregator; child environments and dependencies are intentionally independent.

## Strengths

- Wide coverage of realistic L1/L2 support tasks and technical handover.
- Mix of executable tools, SQL, synthetic logs, runbooks and communication templates.
- Runnable labs and documentation/manual-review casebooks are explicitly distinguished.
- The L2 lab combines correlation IDs, log evidence, PostgreSQL diagnostics and incident reporting.
- A machine-readable lab catalogue, path validator, focused tests and root integrity workflow now protect inventory consistency.
- Seven labs have their own CI workflows; two manual-review labs do not claim automated CI.
- Privacy and synthetic-data boundaries are documented in the root README and agent instructions.

## Gaps and risks

1. **Workflow evidence can age.** The root inventory verifies that workflow files and evidence paths exist and are mapped, but it does not prove that every child workflow passed on the current main commit. Per-lab CI status should be reviewed separately.
2. **No aggregate root test command is intentional.** The labs use different Python versions, PostgreSQL/Docker, PowerShell and manual SQL/documentation review. A root command that merges all dependencies would weaken isolation rather than improve it.
3. **Runbook consistency is uneven.** Continue standardizing symptoms, scope, safe commands, expected output, escalation, rollback and evidence.
4. **Sample p95/5xx/SLA figures must remain clearly illustrative, not production SLO claims.**
5. **Read-only diagnostics and safe recovery boundaries must be preserved in every script/runbook.**
6. **Cross-project links and summary counts can drift.** The human-readable inventory is now checked against the manifest; broader README and external-link review remains a separate curation task.

## Priority

Deepen the flagship L2 and incident labs, add failure-injection coverage to the fintech sandbox, and verify read-only behavior in the Help Desk scripts. Do not increase the number of small casebooks until the flagship labs have stronger, reproducible evidence.
