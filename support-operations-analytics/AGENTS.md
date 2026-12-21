# AGENTS.md — Support Operations Analytics

## Project purpose
A PostgreSQL-first support operations analytics case study using a small synthetic ticket dataset. It demonstrates SQL design, metric definitions, report validation and data-quality controls.

## Read before changing
- README.md for setup and run commands.
- docs/metric-dictionary.md for metric grain, denominators and caveats.
- sql/schema.sql and sql/seed.sql for the data model and controlled fixture.
- sql/01_*.sql through sql/06_*.sql for report queries.
- sql/07_quality_gate.sql and scripts/validate_analytics_outputs.py for regression checks.
- .github/workflows/support-operations-analytics.yml for automated PostgreSQL validation.

## Data and metric rules
- Keep the data synthetic. Never add real customer identifiers, ticket text, contact details or employee performance records.
- Use timestamptz and UTC timestamps in the fixture.
- Keep SLA targets illustrative and make denominators explicit. A missing first response or unresolved ticket is not silently treated as a measured breach; document the exclusion.
- Always show sample counts next to percentages.
- Backlog means unresolved at query execution. Do not describe the current snapshot query as a historical trend.
- Agent workload is context, not an individual productivity score. Consider complexity, shifts, reopen effort and assignment history before interpreting it.
- Average, median and p90 resolution metrics include resolved tickets only.
- Keep SQL report outputs deterministic where practical. Do not claim that a time-sensitive snapshot has a stable age value.
- Quality assertions must fail loudly when fixture totals or timestamp/state invariants change; update both the metric dictionary and expected assertions when deliberately changing the seed.
- Do not use SELECT * in new reporting queries unless the output is intentionally exploratory and the column contract is documented.

## Verification
From this directory, using PostgreSQL 14 or newer:
1. Apply sql/schema.sql.
2. Apply sql/seed.sql.
3. Run sql/07_quality_gate.sql.
4. Execute all report queries 01–06 and save their CSV output.
5. Run python scripts/validate_analytics_outputs.py --report-dir reports.
6. Run python -m unittest discover -s tests -v.

CI performs these checks against a disposable PostgreSQL 16 service and uploads the six CSV reports. Do not report the lab as automated until that workflow has passed.
