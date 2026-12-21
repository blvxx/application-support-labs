#!/usr/bin/env python3
"""Run the API Health Lab smoke check without starting a network listener."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from fastapi.testclient import TestClient  # noqa: E402

from api_health.main import app  # noqa: E402


def main() -> int:
    with TestClient(app) as client:
        live = client.get("/health/live")
        ready = client.get("/health/ready")
        components = client.get("/health/components")

    checks = {
        "liveness": live.status_code == 200 and live.json().get("status") == "alive",
        "readiness": ready.status_code == 200 and ready.json().get("ready") is True,
        "components": components.status_code == 200
        and components.json().get("service") == "api-health-lab",
    }
    for name, passed in checks.items():
        print(f"[{'PASS' if passed else 'FAIL'}] {name}")

    print(f"Summary: {sum(checks.values())}/{len(checks)} smoke checks passed")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
