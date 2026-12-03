# Recruiter Guide — Application Support / Production Support

This page is the fastest route through the portfolio. It maps role expectations to concrete evidence and gives a reviewer a short, repeatable demo path.

## Positioning

**Target:** Application Support Engineer · Production Support Engineer · Technical Support Engineer L2 · Support Engineer

**Core proposition:** investigate application incidents across the API, logs, database and infrastructure boundary; preserve evidence; communicate impact; and hand over a safe, testable next action.

This portfolio demonstrates engineering practices through source code, tests, SQL, runbooks and synthetic incidents. It does not claim that lab scenarios were production work.

## Five-minute review path

1. **Start with the [Application Support L2 Engineering Lab](../application-support-l2-lab/README.md).** Run the JSONL triage CLI and inspect the tests.
2. **Read the [incident runbook](../application-support-l2-lab/docs/incident-runbook.md).** Check how scope, correlation IDs, dependencies, data integrity and escalation fit together.
3. **Inspect the [PostgreSQL investigation pack](../application-support-l2-lab/sql/investigation.sql).** Review bounded, read-only queries for payment state, duplicate webhooks and orphan events.
4. **Open the [interactive Help Desk simulator](../help-desk-operations-lab/ticket-simulator/).** Follow an L1 ticket through safe checks and escalation.
5. **Compare the [Linux Support Engineering Lab](../support-engineering-lab/) and [Fintech Support & QA Lab](../fintech-support-qa-lab/).** These provide broader operating-system, API, database and integration evidence.

## Competency-to-evidence map

| Competency | Evidence | What a reviewer can verify |
|---|---|---|
| Incident triage and ownership | L2 incident runbook, sample incident report, production incident simulator | Impact framing, timeline, severity reasoning, competing hypotheses, escalation package |
| API troubleshooting | Fintech sandbox, L2 JSONL scenario | HTTP status, latency, request IDs, dependency failure patterns |
| Log investigation | src/log_triage.py and unit tests | Parsing, malformed input handling, correlation filtering, endpoint summaries, p95 latency and 5xx rate |
| SQL diagnostics | sql/investigation.sql, incident lab | Read-only transaction, bounded windows, joins, duplicates, orphan records |
| Linux and networking | Linux Support Engineering Lab | systemd, journalctl, Nginx, DNS, TLS, ports, resource pressure |
| Help Desk operations | Help Desk Operations Lab | Intake, user communication, safe diagnostics, handover and closure |
| Automation and quality | Python scripts, tests and GitHub Actions | Repeatable checks, regression protection, CI evidence |
| Operational communication | Incident runbooks, ticket templates, UAT simulation | Evidence-based status, clear ownership, risks and next steps |

## Local demo commands

Run from the repository root with Python 3.10+:

~~~bash
python -m unittest discover -s application-support-l2-lab/tests -v
python application-support-l2-lab/src/log_triage.py --input application-support-l2-lab/samples/payment-api.jsonl
python application-support-l2-lab/src/log_triage.py --input application-support-l2-lab/samples/payment-api.jsonl --request-id req-a102 --json
~~~

Expected synthetic sample: 7 events, 3 HTTP 5xx events and 4 events at or above the 1000 ms latency threshold. These counts describe the checked-in sample only, not service performance.

## How to discuss the level honestly

The strongest evidence is the ability to investigate beyond the UI: follow a request ID, distinguish an observed symptom from a root-cause hypothesis, check data consistency with read-only SQL, understand retry/idempotency risks, and produce a handover that another engineer can act on.

A portfolio cannot establish independent production ownership, on-call maturity, architecture authority or real incident impact by itself. Those should be discussed using only verifiable work history and interview examples.

## Suggested interview walkthrough

Pick one synthetic incident and explain:
1. What is known, what is unknown and how impact is bounded.
2. Which evidence would be collected first and why.
3. How the request is followed across service boundaries.
4. Which SQL checks are safe and what they can/cannot prove.
5. Which hypothesis is most likely, what could disprove it and who owns the next action.
6. How recovery and data consistency are verified before closure.
