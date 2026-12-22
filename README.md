# Application Support Engineering Labs — Diagnostics, Incident Analysis & Automation

[Русская версия](./README.ru.md)

> **Engineering context:** part of the [blvxx Independent Engineering lab](https://blvxx.github.io/portfolio/). This repository focuses on runnable support-engineering labs, diagnostic code, runbooks, synthetic incidents and CI evidence. [Current work](https://blvxx.github.io/portfolio/now.html) · [Project map](https://blvxx.github.io/portfolio/).

**Incident diagnostics · Linux / Windows · API / SQL · Log analysis · Safe recovery · Automation**

This repository explores application-support engineering through Windows/Linux troubleshooting, ticket workflows, identity and access checks, API/SQL diagnostics, incident investigation, safe recovery and clear technical handovers. Each lab is designed to be inspected and, where applicable, executed locally. Start with the [Application Support L2 engineering case study](https://blvxx.github.io/portfolio/case-studies.html#support) for the architecture, runnable triage CLI and evidence boundaries.

[GitHub profile](https://github.com/blvxx) · [Email](mailto:blvx8x@gmail.com) · [Telegram](https://t.me/blvlxx)

## Core support capabilities

- **Help Desk / Service Desk:** user communication, ticket intake, prioritisation, troubleshooting, escalation, handover and closure notes.
- **Windows & identity:** Windows workstation support, Active Directory account/access administration, permissions and endpoint diagnostics.
- **Linux:** systemd, journalctl, process/service diagnostics, permissions and networking.
- **Logs and troubleshooting:** filtering, timeline reconstruction, correlation IDs, evidence capture and incident triage.
- **SQL and data diagnostics:** PostgreSQL queries, joins, aggregation, reconciliation and consistency checks.
- **Web and infrastructure:** HTTP, REST, Postman, DNS, TLS, TCP/IP, Nginx and application connectivity.
- **Automation:** Python scripts, PowerShell diagnostics, log triage, reconciliation and repetitive checks.

## Start here: Application Support L2 Engineering Lab

[Open the L2 lab](./application-support-l2-lab/) · [Engineering map](./docs/application-support-engineering-map.md)

A focused engineering case study covering API failure analysis, correlation-ID log triage, PostgreSQL data-integrity checks, safe escalation and incident recovery. Includes a standard-library Python CLI, unit tests, synthetic JSONL evidence, read-only SQL, a sample RCA report, p95 latency and HTTP 5xx-rate calculations, and a detailed runbook. All metrics are sample-only, not production SLOs.

## API Health & Diagnostics Lab

[Open the API Health Lab](./api-health-lab/)

A local FastAPI exercise for distinguishing liveness from readiness, diagnosing critical and optional dependencies, and safely probing HTTP endpoints.

Evidence includes:
- Liveness, readiness and component-health endpoints with stable response models.
- Synthetic database/cache outage states controlled through environment variables.
- A bounded HTTP probe CLI that defaults to loopback targets and requires explicit opt-in for remote hosts.
- API contract tests, local HTTP transport tests, Ruff checks and a deterministic smoke check.
- A diagnostic runbook with incident simulation and L1/L2 handover evidence.

The lab makes no real database or cache connections; all dependency states are simulated.

## Selected projects

### 1. Help Desk & Service Desk Operations Lab

[Open project](./help-desk-operations-lab/)

A practical casebook for L1/L2 IT support, with eight ticket simulations and a safe Windows diagnostics script.

Evidence includes:
- Account lockout, access permissions, VPN, DNS/network, application launch, printer, email sync and workstation performance cases.
- Ticket intake, internal-note, user-response, escalation and closure templates.
- Triage checklist, illustrative priority matrix and clear L1/L2 escalation boundaries.
- PowerShell script for local read-only Windows, disk, adapter, DNS and TCP checks.

The source projects, tests, runbooks and supporting documentation are included in this repository. The project folders preserve their original paths so their local run commands and relative documentation links continue to work.

### 2. Linux Support Engineering Lab

[Open project](./support-engineering-lab/)

A troubleshooting casebook with 10 documented scenarios covering service failures, disk/inode pressure, Nginx 502/504, DNS, TLS, OOM, PostgreSQL pool exhaustion, permissions and port conflicts.

Evidence includes:
- systemd and journalctl diagnostic playbooks.
- Python log triage CLI with severity-ranked findings and source-line evidence.
- Synthetic sample logs and unit tests.
- Incident report and handover templates.

### 3. Incident Investigation Lab

[Open project](./incident-lab/)

A simulated payment-webhook incident from first report through investigation, root-cause analysis and recovery.

Evidence includes:
- Incident timeline, logs and HTTP request/response examples.
- SQL reconciliation and duplicate detection.
- Python diagnostic utilities and test coverage.
- Recovery and reconciliation runbooks.

### 4. Fintech Support & QA Lab

[Open project](./fintech-support-qa-lab/)

A support-oriented FastAPI payment/webhook sandbox focused on operational diagnosis, read-only investigations, incident simulation and L2 handover. The dedicated [QA Engineering FinTech platform](https://github.com/blvxx/qa-engineering-labs/tree/main/fintech-qa-platform) is the canonical home for the deeper regression, browser and integration-test evidence.

Evidence includes:
- Health/readiness checks and PostgreSQL integration.
- HMAC webhook verification and idempotent event processing.
- Atomic double-entry demo ledger and read-only payment reconciliation.
- Isolated synthetic incident simulator for duplicate-payment candidates, stale pending payments and ledger corruption, with a JSON evidence report and safe recovery recommendations.
- Read-only support diagnostics CLI with API/PostgreSQL/log checks, priority classification and Markdown L2 handover.
- Offline QA scenario generator plus a loopback-only local Runner that executes all 12 cases and verifies HTTP responses, persisted payment/webhook state and ledger idempotency.
- SQL investigation playbook, Postman collection, Docker Compose and downloadable CI evidence artifacts.

### 5. Support Operations Analytics

[Open project](./support-operations-analytics/)

An automated PostgreSQL case study over synthetic SaaS support tickets. GitHub Actions runs all six SQL reports, checks ticket/SLA/backlog totals and data quality, tests the CSV validator, and uploads report artifacts.

Topics:
- Ticket volume and category trends.
- First-response and resolution SLA.
- Backlog age and workload distribution.
- Data-quality checks and metric caveats.

### 6. Delivery and UAT Simulation

[Open documentation](./docs/delivery-simulation/)

A fictional support-operations automation delivery package with product brief, prioritised backlog, change request, review record, UAT handover and incident retrospective. All stakeholders and approvals are simulated, not real client work.

### 7. FinTech Service Diagnostics

[Open project](https://github.com/blvxx/qa-engineering-labs/tree/main/fintech-qa-platform)

A complementary payment/ledger sandbox with service health checks, PostgreSQL, Docker Compose, metrics and controlled dependency-outage/recovery testing.

[CI workflow](https://github.com/blvxx/qa-engineering-labs/actions/workflows/fintech-qa-platform.yml)

### 8. Production Incident Simulator — Alert to RCA

[Open project](./production-incident-simulator/)

A compact, provider-neutral first-response exercise that correlates a synthetic monitoring alert with JSON Lines logs, identifies a probable failure pattern and proposes read-only checks. Unlike the payment-specific Incident Investigation Lab, it demonstrates the short alert-to-RCA triage step.

Evidence includes:
- Alert and log correlation by service and timestamp.
- Severity summary, matched request IDs and probable-cause hypothesis.
- Incident triage runbook and sample RCA report.
- Python unit tests and GitHub Actions validation.

[Successful CI workflow](https://github.com/blvxx/application-support-labs/actions/workflows/production-incident-simulator.yml)

### 9. Games Support Casebook

[Open casebook](./games-support-casebook/)

A simulated player-support casebook covering purchase issues, account security, login problems, connectivity, moderation and escalation.

Evidence includes:
- Player-facing first responses and safe evidence collection.
- Account-security boundaries and escalation rules.
- Internal ticket notes and concise handover examples.
- Prioritisation and communication guidance.

All players, products, tickets and incidents are fictional practice scenarios, not real customer support records. A standard-library validator and path-scoped CI check case structure, handover fields, privacy boundaries, the case index and relative Markdown links; qualitative editorial review remains separate.

## Incident investigation map

![Incident investigation flow](./docs/incident-investigation-flow.svg)

The diagram summarizes the lab workflow; detailed commands, synthetic evidence and runbooks remain in the individual case folders.

## Incident-handling workflow

1. Confirm the symptom, time window, affected users and business impact.
2. Check service health, recent changes, logs and dependencies.
3. Reproduce the issue where safe and collect relevant evidence.
4. Use SQL and API checks to validate application state.
5. Assign severity, identify the next responsible team and communicate status.
6. Verify recovery and data consistency.
7. Document root cause, corrective action and preventive follow-up.

## Example operational checks

| Area | Example investigation |
|---|---|
| Application unavailable | Process/service status, recent deployment, logs, port binding and dependency health |
| Slow or failed API | HTTP status, latency, request ID, upstream response and timeout behavior |
| Data mismatch | SQL reconciliation, duplicate/missing records and timestamp boundaries |
| Queue or webhook issue | Delivery attempts, retry behavior, idempotency and downstream availability |
| Elevated errors | Metric trend, log correlation, affected endpoint and time-to-recovery |

These are troubleshooting patterns and lab exercises. They do not imply access to a particular employer's production environment.

## Business value

Reliable application support reduces time spent on repeated investigation, makes incidents easier to reproduce and improves communication between support, engineering and operations.

The [AI Support Triage Agent](https://github.com/blvxx/python-backend-projects/tree/main/ai-support-triage-agent) implements a retrieval-grounded support-triage prototype with evidence validation and mandatory human review. The [QA & Commercial Problem-Solving Casebook](https://github.com/blvxx/qa-engineering-labs/blob/main/qa-commercial-casebook.md) describes the concept, boundaries and proposed pilot metrics.

No production SLA improvement or customer savings are claimed without operational measurements.

## Scope and transparency

This portfolio contains independent practice projects, synthetic incident data and fictional delivery scenarios. They are not presented as real customer incidents, paid client deployments or employer production records. CI evidence proves only the checks included in each workflow.

---

**Artem Kalinin** · [GitHub](https://github.com/blvxx)

## Lab catalogue and CI boundaries

The repository contains ten projects, each with a path-scoped GitHub Actions workflow. See [the full lab inventory](docs/LAB-INVENTORY.md) and its machine-readable source (`lab-inventory.json`) for exact commands, evidence and tested SHAs. The root inventory check validates metadata only; each project retains its own environment and CI gate.

## Project Factory

Create an isolated standard-library Python, FastAPI or Playwright lab with source, tests, a path-scoped CI workflow and automatic registration in both root inventories.

```powershell
py tools/project_factory/create_project.py --list-templates
py tools/project_factory/create_project.py --slug api-contract-lab --title "API Contract Lab" --description "A synthetic REST API for practicing request validation and contract tests." --template fastapi-lab --dry-run
```

Preview first with `--dry-run`, then create and inspect the generated diff. See [Project Factory instructions](./tools/project_factory/README.md). Optional dependencies stay inside each child project; the generator does not push commits.

## Archived lab

The early standalone synthetic e-commerce analytics exercise is preserved under [`archive/legacy-data-analytics/`](./archive/legacy-data-analytics/). The maintained analytics portfolio is [Data Analytics Projects & Dashboards](https://github.com/blvxx/Data-Analytics-Projects-Dashboards).
