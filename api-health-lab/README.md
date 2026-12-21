# API Health & Diagnostics Lab

A synthetic FastAPI service for practising application health checks, dependency diagnostics and safe HTTP probing. It demonstrates how liveness differs from readiness and how a critical dependency failure should be reported without misclassifying the application process as dead.

> This is a local practice project. It does not connect to a real database, cache or external monitoring platform. Dependency states are controlled through environment variables and all responses are synthetic.

## What it demonstrates

- **Liveness:** confirms that the application process can answer requests.
- **Readiness:** reports whether the service should receive traffic, based on a critical database dependency.
- **Dependency diagnostics:** exposes database and cache states separately.
- **Failure simulation:** reproduces healthy, degraded, unavailable and invalid configuration states without infrastructure.
- **Safe probe CLI:** checks a running local API, uses a finite timeout and blocks remote targets unless explicitly allowed.
- **Automated verification:** pytest API tests, local HTTP probe tests, Ruff and a deterministic smoke check.

## Requirements

Python 3.12 or newer is recommended. Dependencies are isolated in this directory.

From the repository root:

```powershell
py -m venv api-health-lab/.venv
api-health-lab/.venv/Scripts/Activate.ps1
py -m pip install -r api-health-lab/requirements.txt
```

## Run tests and checks

```powershell
py -m pytest -q api-health-lab/tests
py -m ruff check api-health-lab/src api-health-lab/scripts api-health-lab/tests
py api-health-lab/scripts/smoke_check.py
```

## Run the API locally

Start the service from the repository root:

```powershell
py -m uvicorn api_health.main:app --app-dir api-health-lab/src --host 127.0.0.1 --port 8000
```

In a second terminal, probe the local service:

```powershell
py api-health-lab/scripts/probe.py
```

The probe checks `/health/live`, `/health/ready` and `/health/components`. Its default target is `http://127.0.0.1:8000`; remote hosts are blocked unless `--allow-remote` is supplied.

## Simulate a dependency incident

Read [the diagnostic runbook](docs/diagnostic-runbook.md) for a step-by-step exercise. Set `API_HEALTH_DATABASE_STATUS=unavailable`, restart the service and observe:

- `/health/live` still returns HTTP 200 because the process is alive.
- `/health/ready` returns HTTP 503 because the critical database is unavailable.
- `/health/components` returns the component-level diagnosis.
- The probe CLI reports readiness failure and exits with code 1.

A degraded cache does not make the service unready; it changes the overall state to `degraded`. An unknown database state fails readiness closed.

## Project structure

- `src/api_health/main.py` — FastAPI app and deterministic dependency-state evaluation.
- `scripts/probe.py` — bounded HTTP probe CLI; loopback-only by default.
- `scripts/smoke_check.py` — in-process API smoke check.
- `tests/test_health_api.py` — endpoint behavior and failure-state tests.
- `tests/test_probe.py` — CLI transport, target-guard and HTTP failure tests.
- `docs/diagnostic-runbook.md` — incident exercise and expected evidence.
- `AGENTS.md` — engineering and safety rules.

## CI

The path-scoped workflow installs only this lab's requirements, runs Ruff, executes the test suite and performs the in-process smoke check on Python 3.12. The root inventory workflow validates catalogue metadata separately.

All example statuses and service responses are synthetic. CI success proves only the checks actually executed by this project workflow.
