# AGENTS.md — Application Support Engineering Labs

## Repository role
This is an aggregator of independent support, incident, data and QA case studies. Do not treat the repository root as one deployable application or create a shared dependency set without a concrete reason.

## First reads
Read root README.md and README.ru.md, then the README/docs inside the selected child project. Check root docs/ and the relevant child CI workflow before changing anything.

## Child project map
- application-support-l2-lab/: Python L2 diagnostic CLI, synthetic JSONL evidence, SQL and tests.
- data-analytics/: independent PostgreSQL/Python workflow and optional dashboard.
- fintech-support-qa-lab/: local FastAPI payment/webhook sandbox with PostgreSQL, Docker Compose, Postman and tests.
- games-support-casebook/: documented game-support ticket scenarios and communication.
- help-desk-operations-lab/: L1/L2 ticket simulations, templates, triage checklist and safe Windows diagnostics.
- incident-lab/: synthetic payment/webhook incident, evidence, SQL and recovery runbooks.
- production-incident-simulator/: isolated incident workflow with source, data and tests.
- support-engineering-lab/: Linux support casebook, log triage scripts and tests.
- support-operations-analytics/: SQL analysis of a synthetic support dataset.
- docs/: cross-lab engineering map and delivery simulation.

## Rules
- Work within one child directory per task unless a cross-lab change is requested.
- Read local README, requirements, tests and runbook before editing a child.
- Use synthetic logs, tickets, account IDs and datasets only. Never add real customer tickets, credentials, personal data or production logs.
- SQL diagnostics should be read-only unless a lab explicitly documents a disposable write scenario.
- PowerShell/bash scripts must state what they inspect and must not silently kill processes, change services, alter permissions or delete data.
- Incident timelines must distinguish observations, hypotheses and confirmed facts.
- Do not claim real production incidents, customer impact or operational SLOs; sample metrics are illustrative.
- Update parent README only when a child capability or supported workflow actually changes.

## Verification
Use the tests and commands inside the selected child. Root-level CI may not run every lab. Report exactly which project and checks were executed; never imply that the entire monorepo was tested after running one child suite.
