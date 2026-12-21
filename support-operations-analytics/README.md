# Support Operations Analytics — SQL Case Study

A SQL-first operational analytics case study for a SaaS support team. The project uses a small **synthetic** dataset to answer questions about ticket volume, SLA performance, backlog, customer impact and agent workload.

## Business questions
- How is ticket volume and backlog changing week over week?
- What share of tickets meets the first-response SLA and resolution SLA?
- Which priority, channel or issue category contributes most to SLA breaches?
- Which agents have the highest workload, and how should workload be interpreted alongside ticket complexity?
- How long do tickets take to resolve across priorities?

## Dataset & assumptions
All included records are fictional and designed for demonstration. Timestamps are ISO-8601 UTC. SLA targets are defined in the SQL as first response within 60 minutes for P1/P2 and 240 minutes for P3/P4; resolution targets are 8, 24, 72 and 120 hours by priority. This is a simplified case—not a real company's policy or performance.

## SQL skills
- Relational schema and constraints
- JOINs, CTEs, conditional aggregation, date truncation
- Window functions (rolling averages, ranking)
- Percentiles and SLA calculations
- Backlog snapshots by day and ticket age buckets
- Data quality checks and metric definitions

## Files
- `sql/schema.sql` — tables and relationships
- `sql/seed.sql` — synthetic ticket and agent records
- `sql/01_weekly_volume_backlog.sql`
- `sql/02_sla_performance.sql`
- `sql/03_agent_workload.sql`
- `sql/04_resolution_time_by_priority.sql`
- `sql/05_backlog_age.sql`
- `sql/06_data_quality.sql`
- `sql/07_quality_gate.sql` — fixture chronology, state and control-total assertions
- `scripts/validate_analytics_outputs.py` — CSV report reconciliation and quality gate
- `tests/test_validate_analytics_outputs.py` — validator unit tests
- `docs/metric-dictionary.md` — metric grain, denominators, and caveats
- `AGENTS.md` — project-specific engineering and data rules

## Run
Requires PostgreSQL 14+.

```bash
psql -v ON_ERROR_STOP=1 -d support_analytics -f sql/schema.sql
psql -v ON_ERROR_STOP=1 -d support_analytics -f sql/seed.sql
psql -v ON_ERROR_STOP=1 -d support_analytics -f sql/07_quality_gate.sql

# Save every report as a CSV file.
New-Item -ItemType Directory -Force reports | Out-Null
psql --csv -v ON_ERROR_STOP=1 -d support_analytics -f sql/01_weekly_volume_backlog.sql -o reports/01_weekly_volume_backlog.csv
psql --csv -v ON_ERROR_STOP=1 -d support_analytics -f sql/02_sla_performance.sql -o reports/02_sla_performance.csv
psql --csv -v ON_ERROR_STOP=1 -d support_analytics -f sql/03_agent_workload.sql -o reports/03_agent_workload.csv
psql --csv -v ON_ERROR_STOP=1 -d support_analytics -f sql/04_resolution_time_by_priority.sql -o reports/04_resolution_time_by_priority.csv
psql --csv -v ON_ERROR_STOP=1 -d support_analytics -f sql/05_backlog_age.sql -o reports/05_backlog_age.csv
psql --csv -v ON_ERROR_STOP=1 -d support_analytics -f sql/06_data_quality.sql -o reports/06_data_quality.csv

python scripts/validate_analytics_outputs.py --report-dir reports
python -m unittest discover -s tests -v
```

## Automated verification

A dedicated GitHub Actions workflow provisions an isolated PostgreSQL 16 service, loads the synthetic fixture, executes the quality gate and all six SQL reports, validates report totals/denominators/data-quality checks, tests the CSV validator, and uploads CSV evidence. The workflow is path-scoped to this project. The root inventory check validates metadata only; it does not replace this database workflow.

[Metric dictionary](docs/metric-dictionary.md) explains the report grain, SLA denominators, backlog snapshot boundary and limits of agent workload interpretation.

[Successful PostgreSQL CI run](https://github.com/blvxx/application-support-labs/actions/runs/50721285457) · Tested revision: `7b4a557`. PostgreSQL 16 loaded the synthetic fixture (4 agents, 20 tickets, 13 resolved, 18 first responses), executed all six SQL reports, reconciled 25 CSV rows and reported zero data-quality failures. All four Python validator tests passed; the six CSV reports were uploaded as a workflow artifact.

## Metric definitions
- **First-response SLA met**: first response timestamp minus creation timestamp is within the priority target.
- **Resolution SLA met**: resolved timestamp minus creation timestamp is within priority target.
- **Backlog**: tickets without a resolved timestamp at the snapshot cutoff. Queries use current fixture timestamps; for historical backlog trend reporting, a ticket-event history or daily snapshot table would be required.
- **Agent workload**: assigned tickets and median resolution time; not a productivity score without context for ticket complexity, shift hours and reopened work.

## Limitations
The dataset is intentionally small and synthetic; results must not be presented as real operational benchmarks. SQL assumes timestamps are stored as `timestamptz`. SLA rules are illustrative and are not universal. The project is intended to show analytical reasoning, query design and metric caveats.

