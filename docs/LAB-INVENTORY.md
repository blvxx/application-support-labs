# Lab inventory and verification boundaries

This document is the human-readable view of [lab-inventory.json](../lab-inventory.json). The JSON manifest is the machine-readable source used by [validate_lab_inventory.py](../scripts/validate_lab_inventory.py) and the [Lab inventory integrity workflow](../.github/workflows/lab-inventory.yml).

The repository contains nine local labs: seven with independently scoped CI workflows and two that intentionally use manual review. This is an aggregator, not one deployable application. Do not install every dependency at the repository root or combine the child environments.

## Runnable labs with independent CI

| Lab | Directory | Environment | Local validation | CI workflow(s) |
|---|---|---|---|---|
| Application Support L2 | application-support-l2-lab/ | Python standard library | python -m unittest discover -s application-support-l2-lab/tests -v | .github/workflows/application-support-l2-lab.yml |
| Data Analytics | data-analytics/ | Isolated Python data project; install only data-analytics/requirements.txt | python -m pytest -q data-analytics/tests and run src/analysis.py | .github/workflows/data-analytics.yml |
| Fintech Support & QA | fintech-support-qa-lab/ | Isolated Python/FastAPI project with PostgreSQL CI, temporary SQLite incident simulation, offline scenario catalogue, loopback-only write-opt-in QA runner and read-only diagnostics | python -m pytest -q fintech-support-qa-lab/tests; python fintech-support-qa-lab/scripts/generate_qa_scenarios.py --format json; python fintech-support-qa-lab/scripts/run_qa_scenarios.py --base-url http://127.0.0.1:8000 --allow-write; python fintech-support-qa-lab/scripts/support_diagnostics.py; Docker Compose/API/PostgreSQL diagnostics smoke plus 12-case runner | .github/workflows/fintech-support-qa-lab.yml |
| Help Desk Operations | help-desk-operations-lab/ | Windows PowerShell diagnostics and static HTML simulator | PowerShell parsing/static checks and read-only diagnostic smoke | .github/workflows/help-desk-operations-lab.yml |
| Incident Investigation | incident-lab/ | Python standard library; multiple script entry points | python -m unittest discover -s incident-lab/scripts -p 'test_*.py' -v | .github/workflows/incident-lab.yml, .github/workflows/incident-ops.yml |
| Production Incident Simulator | production-incident-simulator/ | Python standard library | python -m unittest discover -s production-incident-simulator/tests -v | .github/workflows/production-incident-simulator.yml |
| Linux Support Engineering | support-engineering-lab/ | Python standard library | python -m unittest discover -s support-engineering-lab/tests -v | .github/workflows/support-engineering-lab.yml |

Each workflow is path-scoped to its lab and runs only that lab's relevant checks. Some workflows also create synthetic reports or run optional service integration checks; inspect the linked workflow for the exact gate.

## Last successful child CI evidence

Evidence refreshed on 20 December 2026. Each link points to a successful workflow run and the SHA actually tested. Runs on `2fcb4fa` remain code-path equivalent at current main `f4c2b95` because the later commit changed only other labs' workflow files. Incident Investigation has two independently scoped CI entry points.

| Lab / workflow entry point | Successful run | Tested SHA |
|---|---|---|
| Application Support L2 | [9 tests passed · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50628638919) | `2fcb4fa7` |
| Data Analytics | [9 tests passed on Python 3.10 and 3.12 · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50629050621) | `f4c2b95d` |
| Fintech Support & QA | [43 tests + PostgreSQL, 5 API probes, Compose smoke, QA scenarios and handover artifacts passed · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50659976745) | `ef43145` |
| Help Desk Windows Diagnostics | [3 Windows checks passed · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50628638879) | `2fcb4fa7` |
| Incident Investigation — log analyzer workflow | [19 Dec 2026](https://github.com/blvxx/application-support-labs/actions/runs/50516849048) | `a83638f3` |
| Incident Investigation — operations workflow | [23 tests passed on Python 3.11 and 3.12 · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50628638892) | `2fcb4fa7` |
| Production Incident Simulator | [5 tests passed · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50629050600) | `f4c2b95d` |
| Support Engineering Lab | [6 tests passed · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50629050630) | `f4c2b95d` |
| Root lab inventory validator | [Catalogue integrity passed · 20 Dec](https://github.com/blvxx/application-support-labs/actions/runs/50629050606) | `f4c2b95d` |

The root inventory workflow validates catalogue integrity only. It does not execute these child tests. Games Support Casebook and Support Operations Analytics remain manual-review labs and have no automated workflow claimed.

## Labs that require manual review

| Lab | Directory | Environment | Manual validation |
|---|---|---|---|
| Games Support Casebook | games-support-casebook/ | Documentation-only casebook; no runtime dependencies | Review case clarity, reproducible steps and privacy-safe examples in cases.md and priority-and-communication.md. |
| Support Operations Analytics | support-operations-analytics/ | Independent PostgreSQL SQL case study; schema and seed are local to this lab | Run the documented psql schema/seed commands, then review the SQL analysis and data-quality checks. No automated workflow is currently claimed. |

These are intentionally marked as manual-only in the manifest. A documentation casebook or SQL exercise should not be presented as an automated test suite.

## Root-level integrity check

Run the inventory-only check from the repository root:

    python -m unittest discover -s tests/lab_inventory -v
    python scripts/validate_lab_inventory.py

It verifies the manifest schema, unique lab IDs/directories, child directories, child-local dependency/evidence paths, workflow paths and mappings, and the existence of referenced files. It also distinguishes automated labs from manual-review labs.

**This check does not install dependencies, execute child test commands, start Docker/PostgreSQL, run PowerShell, or prove that every child workflow has passed on the current commit.** Those checks remain separate, in each lab's own environment and CI workflow.

## Data and operational boundaries

- All tickets, logs, accounts, payment records and incident examples are synthetic.
- The root inventory records file paths and test commands, not customer data or operational secrets.
- Keep diagnostics read-only unless a lab explicitly documents a disposable write scenario.
- Preserve each lab's own dependencies, test commands, data fixtures and CI boundaries.
- CI success proves only the checks actually executed by that workflow; it does not establish production experience, real customer impact or service-level objectives.

When adding or moving a lab, update both the JSON manifest and this document, then run the root integrity check. Do not add a root-level environment that merges the child projects.
