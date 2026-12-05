# Application Support Engineering Map

This guide is the technical entry point for the Application Support Labs repository. It connects the runnable labs, diagnostic code, SQL checks, runbooks and CI evidence into one investigation path.

## Start with the L2 Engineering Lab

1. Open the [Application Support L2 Engineering Lab](../application-support-l2-lab/README.md).
2. Run the JSONL triage CLI and inspect the unit tests.
3. Read the [incident runbook](../application-support-l2-lab/docs/incident-runbook.md) to follow scope, correlation IDs, dependencies, data integrity and escalation boundaries.
4. Inspect the [PostgreSQL investigation pack](../application-support-l2-lab/sql/investigation.sql), which contains bounded, read-only checks for payment state, duplicate webhooks and orphan events.
5. Explore the [Help Desk Operations Lab](../help-desk-operations-lab/), [Linux Support Engineering Lab](../support-engineering-lab/) and [Fintech Support & QA Lab](../fintech-support-qa-lab/) for adjacent workflows.

## Engineering areas and evidence

| Area | Lab or implementation | What can be inspected |
|---|---|---|
| Incident triage | L2 Engineering Lab | JSONL parsing, severity signals, request correlation, sample incident report and runbook |
| API troubleshooting | Fintech sandbox and L2 scenarios | HTTP status, latency, request IDs and dependency failure patterns |
| Log investigation | `src/log_triage.py` and unit tests | Parsing, malformed input handling, correlation filtering, endpoint summaries, p95 latency and 5xx rate |
| SQL diagnostics | `sql/investigation.sql` and incident labs | Read-only transactions, bounded windows, joins, duplicates and orphan records |
| Linux and networking | Linux Support Engineering Lab | systemd, journalctl, Nginx, DNS, TLS, ports and resource pressure |
| Help Desk workflows | Help Desk Operations Lab | Intake, user communication, safe diagnostics, handover and closure |
| Automation and quality | Python scripts, tests and GitHub Actions | Repeatable checks, regression protection and CI evidence |

## Run the L2 lab locally

Run from the repository root with Python 3.10+:

~~~bash
python -m unittest discover -s application-support-l2-lab/tests -v
python application-support-l2-lab/src/log_triage.py --input application-support-l2-lab/samples/payment-api.jsonl
python application-support-l2-lab/src/log_triage.py --input application-support-l2-lab/samples/payment-api.jsonl --request-id req-a102 --json
~~~

The checked-in synthetic sample contains 7 events, including 3 HTTP 5xx events and 4 events at or above the 1000 ms latency threshold. These counts describe the fixture only, not service performance.

## Investigation principles

- Separate observed facts from hypotheses and unknowns.
- Preserve timestamps, request IDs and the source of each observation.
- Use bounded, read-only queries before proposing changes to data.
- Consider retries, duplicate delivery and idempotency when tracing integrations.
- State what each check proves and what remains unverified.
- Make the next action, owner and recovery verification explicit.

## Scope and limitations

The labs use synthetic incidents, sample logs and local services. They are not presented as customer production incidents, paid deployments or evidence of access to an employer's production environment. CI proves only the checks actually executed by each workflow.