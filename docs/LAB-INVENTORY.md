# Lab inventory and verification boundaries

This document is the human-readable view of lab-inventory.json. The JSON manifest is the machine-readable source used by scripts/validate_lab_inventory.py and the Lab inventory integrity workflow.

The repository contains ten local projects, and every project has an independently scoped CI workflow. The Games Support Casebook is documentation-only; its workflow validates content structure, privacy reminders, handover fields and local links rather than a game runtime. This is an aggregator, not one deployable application. Do not install every dependency at the repository root or combine the child environments.

## Projects and labs with independent CI

| Lab | Directory | Environment | Local validation | CI workflow(s) | <!-- PROJECT_FACTORY_ROWS_START -->
|---|---|---|---|---|
| Application Support L2 | application-support-l2-lab/ | Python standard library | python -m unittest discover -s application-support-l2-lab/tests -v | .github/workflows/application-support-l2-lab.yml |
| Data Analytics | data-analytics/ | Isolated Python data project; install only data-analytics/requirements.txt | python -m pytest -q data-analytics/tests and run src/analysis.py | .github/workflows/data-analytics.yml |
| Fintech Support & QA | fintech-support-qa-lab/ | Isolated Python/FastAPI project with PostgreSQL CI, incident simulation, offline scenario catalogue, loopback-only write-opt-in QA runner and read-only diagnostics | pytest, Ruff, coverage, Docker Compose/API/PostgreSQL diagnostics and 12-case runner | .github/workflows/fintech-support-qa-lab.yml |
| Games Support Casebook | games-support-casebook/ | Documentation-only Markdown project with a standard-library structure/privacy/link validator | Validate six cases, seven required sections, handover fields and local links; run unittest checks | .github/workflows/games-support-casebook.yml |
| Help Desk Operations | help-desk-operations-lab/ | Windows PowerShell diagnostics and static HTML simulator | PowerShell parsing/static checks and read-only diagnostic smoke | .github/workflows/help-desk-operations-lab.yml |
| Incident Investigation | incident-lab/ | Python standard library; multiple script entry points | python -m unittest discover -s incident-lab/scripts -p 'test_*.py' -v | .github/workflows/incident-lab.yml, .github/workflows/incident-ops.yml |
| Linux Support Engineering | support-engineering-lab/ | Python standard library | python -m unittest discover -s support-engineering-lab/tests -v | .github/workflows/support-engineering-lab.yml |
| Production Incident Simulator | production-incident-simulator/ | Python standard library | python -m unittest discover -s production-incident-simulator/tests -v | .github/workflows/production-incident-simulator.yml |
| Support Operations Analytics | support-operations-analytics/ | PostgreSQL 16 with standard-library Python validation | Apply schema and seed, run SQL fixture gate and all six reports, validate CSV totals and run unit tests | .github/workflows/support-operations-analytics.yml |

Each workflow is path-scoped to its project and runs only that project's relevant checks. Incident Investigation has two independently scoped CI entry points.

## Last successful child CI evidence

Evidence refreshed on 21 December 2026. Each link points to a successful workflow run and the exact SHA tested. Several established labs still reference earlier successful revisions because later commits changed unrelated projects.

| Lab / workflow entry point | Successful run | Tested SHA |
|---|---|---|
| Application Support L2 | 9 tests passed · 20 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50628638919 | 2fcb4fa7 |
| Data Analytics | 9 tests passed on Python 3.10 and 3.12 · 20 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50629050621 | f4c2b95d |
| Fintech Support & QA | 76 tests passed, 89.17% coverage, Ruff, PostgreSQL and Docker Compose; 12/12 QA Runner scenarios passed · 21 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50722811517 | 1bff378 |
| Games Support Casebook | 6 cases, 10 local links, 3 Markdown files and 7 validator tests passed · 21 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50722811572 | 1bff378 |
| Help Desk Windows Diagnostics | 3 Windows checks passed · 20 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50628638879 | 2fcb4fa7 |
| Incident Investigation — log analyzer workflow | 19 Dec 2026 — https://github.com/blvxx/application-support-labs/actions/runs/50516849048 | a83638f3 |
| Incident Investigation — operations workflow | 23 tests passed on Python 3.11 and 3.12 · 20 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50628638892 | 2fcb4fa7 |
| Production Incident Simulator | 5 tests passed · 20 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50629050600 | f4c2b95d |
| Support Engineering Lab | 6 tests passed · 20 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50629050630 | f4c2b95d |
| Support Operations Analytics | PostgreSQL 16, 6 CSV reports / 25 rows, 4 validator tests and 0 data-quality failures · 21 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50722811527 | 1bff378 |
| API Health & Diagnostics | 18 tests passed, Ruff clean and 3/3 smoke checks · 21 Dec — https://github.com/blvxx/application-support-labs/actions/runs/50745151763 | e2fa5570 |
| Root lab inventory validator | [Catalogue integrity passed · 21 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50745151718) | e2fa5570 | | API Health & Diagnostics | api-health-lab/ | Isolated FastAPI health/readiness service; child-local pytest and Ruff dependencies | install requirements, run pytest, Ruff and the in-process smoke check | .github/workflows/api-health-lab.yml |
<!-- PROJECT_FACTORY_ROWS_END -->

The root inventory workflow validates catalogue integrity only. It does not execute child tests. Each project retains its own CI gate; documentation checks do not imply that a game server or support platform is running.

## Documentation-only project and editorial boundary

The Games Support Casebook is not a runnable game or support platform. Its CI validates Markdown structure, six case IDs, handover fields, privacy reminders and local links. A human editorial review is still useful for tone, policy nuance and scenario realism; the workflow does not claim to verify a live game service.

## Root-level integrity check

Run the inventory-only check from the repository root:

    python -m unittest discover -s tests/lab_inventory -v
    python scripts/validate_lab_inventory.py

It verifies the manifest schema, unique lab IDs/directories, child directories, child-local dependency/evidence paths, workflow paths and mappings, and the existence of referenced files. It also checks that the human-readable inventory includes the project and workflow mappings.

This check does not install dependencies, execute child test commands, start Docker/PostgreSQL, run PowerShell or prove that every child workflow has passed on the current commit. Those checks remain separate, in each project's own environment and CI workflow.

## Data and operational boundaries

- All tickets, logs, accounts, payment records and incident examples are synthetic.
- The root inventory records file paths and test commands, not customer data or operational secrets.
- Keep diagnostics read-only unless a lab explicitly documents a disposable write scenario.
- Preserve each project's own dependencies, test commands, data fixtures and CI boundaries.
- CI success proves only the checks actually executed by that workflow; it does not establish production experience, real customer impact or service-level objectives.

When adding or moving a project, update both the JSON manifest and this document, then run the root integrity check. The [Project Factory](../tools/project_factory/README.md) can generate a standard-library Python, FastAPI or Playwright lab and register both inventories in one operation. Do not add a root-level environment that merges the child projects.
