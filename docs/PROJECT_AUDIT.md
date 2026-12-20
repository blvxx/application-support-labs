# Application Support Labs — project audit

**Audit date:** 2026-12-20

## Current shape

A collection of nine local support/operations labs: L2 diagnostics, data analytics, a fintech API sandbox, a game-support casebook, help-desk workflows, incident investigation, production incident simulation, Linux support and support-operations analytics. The root is an aggregator; child environments and dependencies are intentionally independent.

**Latest reviewed main:** `f4c2b95dd703037fedbd11e7468e00b56cfff81d` (20 December 2026). All seven automated child labs have successful current-main or unchanged-path CI evidence. The two documentation/SQL manual-review labs remain explicitly non-automated.

## Verification refresh — 20 December 2026

- Application Support L2: 9/9 tests passed (run 50628638919).
- Data Analytics: 9/9 tests passed on Python 3.10 and 3.12 (run 50629050621).
- Fintech Support QA: 15/15 tests passed and the PostgreSQL-backed Compose smoke passed (run 50628638961).
- Help Desk Windows Diagnostics: 3/3 PowerShell checks passed (run 50628638879).
- Incident Operations: 23/23 tests passed on both Python 3.11 and 3.12 (run 50628638892).
- Production Incident Simulator: 5/5 tests passed (run 50629050600).
- Linux Support Engineering: 6/6 tests passed (run 50629050630).
- Lab inventory validator passed on the same latest main SHA `f4c2b95` (run 50629050606).
- Incident Log Analyzer remains covered by successful run 50516849048 on `a83638f`; later commits changed other workflow files and did not alter its source or owning workflow.

JUnit artifacts for the child runs were inspected: all reported zero failures and zero errors. All samples, logs and payment cases are synthetic; the PostgreSQL/Compose checks run in disposable CI services.

## Strengths

- Wide coverage of realistic L1/L2 support tasks and technical handover.
- Mix of executable tools, SQL, synthetic logs, runbooks and communication templates.
- Runnable labs and documentation/manual-review casebooks are explicitly distinguished.
- The L2 lab combines correlation IDs, log evidence, PostgreSQL diagnostics and incident reporting.
- A machine-readable lab catalogue, path validator, focused tests and root integrity workflow now protect inventory consistency. The validator rejects boolean/float schema versions and malformed enum field types, and reports symlink-resolution failures instead of aborting.
- The human-readable inventory records the latest verified successful run, tested SHA and code-path equivalence check for each automated lab; the 20 December evidence refresh covers all seven automated labs.
- Seven labs have their own CI workflows; two manual-review labs do not claim automated CI.
- Privacy and synthetic-data boundaries are documented in the root README and agent instructions.

## Gaps and risks

1. **Workflow evidence is manually maintained.** The 20 December refresh verifies all seven automated labs, with exact run IDs and tested SHAs in `docs/LAB-INVENTORY.md`. The root validator checks catalogue structure, not the freshness of GitHub Actions links; automate read-only run/SHA discovery next.
2. **No aggregate root test command is intentional.** The labs use different Python versions, PostgreSQL/Docker, PowerShell and manual SQL/documentation review. A root command that merges all dependencies would weaken isolation rather than improve it.
3. **Runbook consistency is uneven.** Continue standardizing symptoms, scope, safe commands, expected output, escalation, rollback and evidence.
4. **Sample p95/5xx/SLA figures must remain clearly illustrative, not production SLO claims.**
5. **Read-only diagnostics and safe recovery boundaries must be preserved in every script/runbook.**
6. **Cross-project links and summary counts can drift.** The human-readable inventory is now checked against the manifest; broader README and external-link review remains a separate curation task.

## Priority

Deepen the flagship L2 and incident labs, add failure-injection coverage to the fintech sandbox, and verify read-only behavior in the Help Desk scripts. Do not increase the number of small casebooks until the flagship labs have stronger, reproducible evidence.
