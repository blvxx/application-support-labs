# API Health & Diagnostics — incident exercise

## Goal

Practise the difference between process liveness, traffic readiness and dependency diagnostics. This exercise uses a local FastAPI process and environment-variable simulations. No real database, cache or external service is contacted.

## Endpoint contract

| Endpoint | Healthy result | Purpose |
|---|---|---|
| `GET /health/live` | HTTP 200, `status=alive` | Confirms that the API process is responding. |
| `GET /health/ready` | HTTP 200, `ready=true` | Determines whether the instance should receive traffic. HTTP 503 means not ready. |
| `GET /health/components` | HTTP 200 with component states | Explains the synthetic database/cache status and criticality. |

Database is critical. Cache is optional for this exercise. A degraded database or unavailable cache keeps readiness true but reports a degraded state. An unavailable or unknown database makes readiness false. Liveness remains independent of dependency state.

## 1. Start a healthy service

From the repository root, install the child dependencies and start the API:

```powershell
py -m pip install -r api-health-lab/requirements.txt
py -m uvicorn api_health.main:app --app-dir api-health-lab/src --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
py api-health-lab/scripts/probe.py
```

Expected result: 3/3 probes pass.

## 2. Simulate a database outage

Stop the service with `Ctrl+C`. In the terminal where you will restart it:

```powershell
$env:API_HEALTH_DATABASE_STATUS = "unavailable"
py -m uvicorn api_health.main:app --app-dir api-health-lab/src --host 127.0.0.1 --port 8000
```

Run the probe again in the second terminal:

```powershell
py api-health-lab/scripts/probe.py
```

Expected evidence:

- `/health/live` remains HTTP 200. The application process is alive.
- `/health/ready` returns HTTP 503 and `ready=false`.
- `/health/components` reports the database as unavailable.
- The probe reports 2/3 passing checks and exits with code 1.

This is the key distinction: restarting a process is not a substitute for diagnosing a critical dependency.

## 3. Simulate a non-critical cache outage

Stop the service and restart it with:

```powershell
$env:API_HEALTH_DATABASE_STATUS = "healthy"
$env:API_HEALTH_CACHE_STATUS = "unavailable"
py -m uvicorn api_health.main:app --app-dir api-health-lab/src --host 127.0.0.1 --port 8000
```

Expected result: readiness remains HTTP 200 with `status=degraded`. The cache is reported as unavailable, but it does not block traffic in this exercise.

## 4. Recover and verify

Stop the service, clear the simulation variables and start it again:

```powershell
Remove-Item Env:API_HEALTH_DATABASE_STATUS -ErrorAction SilentlyContinue
Remove-Item Env:API_HEALTH_CACHE_STATUS -ErrorAction SilentlyContinue
py -m uvicorn api_health.main:app --app-dir api-health-lab/src --host 127.0.0.1 --port 8000
```

Run the probe again. All three checks should pass.

## Safe probe behavior

The CLI defaults to `http://127.0.0.1:8000`, permits only loopback hosts by default and uses a 3-second timeout per request. A non-loopback host requires `--allow-remote` and should be used only when there is explicit authorization. The probe performs GET requests only and does not change remote state.

## Suggested ticket / handover

Record:

- **Symptom:** whether users see failures, latency or intermittent behavior.
- **Liveness:** HTTP status and whether the process responds.
- **Readiness:** HTTP status and the `ready` field.
- **Dependency evidence:** component name, state and whether it is critical.
- **Scope:** which instance or environment is affected; do not infer fleet-wide impact from one local process.
- **Next action:** collect authorized database/cache telemetry or escalate to the dependency owner. Do not claim a confirmed root cause from this synthetic exercise.

All results in this runbook are expected lab outcomes, not production incident evidence.
