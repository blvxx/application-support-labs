# AGENTS.md — API Health & Diagnostics Lab

## Purpose
Maintain a local FastAPI exercise for health endpoints, dependency-state diagnostics and safe HTTP probes.

## Boundaries and safety
- Keep all source, tests, scripts, docs and dependencies inside `api-health-lab/`.
- Install dependencies only from `api-health-lab/requirements.txt`; never add them to the repository root.
- Use only synthetic dependency states. There is no real database, cache or production service connection.
- The probe CLI must default to loopback targets, use finite timeouts and require explicit opt-in for remote hosts.
- Never add credentials, access tokens, customer data, production endpoints or real operational logs.
- Do not silently write files, change services or call external systems.
- Treat malformed dependency configuration as unknown and fail readiness closed for the critical database.

## API behavior
- Keep liveness independent from dependency readiness.
- Database is the only critical dependency in this exercise; cache degradation must not block readiness.
- Preserve stable response shapes and explicit HTTP status codes.
- Cover healthy, degraded, unavailable and unknown component states with tests.
- Keep endpoint handlers deterministic and avoid timestamps or network calls in test responses.

## Engineering
- Prefer small, typed functions and explicit response models.
- Add regression tests for new endpoints, probe behavior and safety guards.
- Keep CLI output useful to an L1/L2 engineer: target, endpoint, HTTP status and concise outcome.
- Update the runbook and README when endpoint or environment-variable behavior changes.

## Verification
From the repository root:

```powershell
py -m pip install -r api-health-lab/requirements.txt
py -m pytest -q api-health-lab/tests
py -m ruff check api-health-lab/src api-health-lab/scripts api-health-lab/tests
py api-health-lab/scripts/smoke_check.py
```

The dedicated workflow is `.github/workflows/api-health-lab.yml`. Do not claim CI success until that workflow has completed successfully.
