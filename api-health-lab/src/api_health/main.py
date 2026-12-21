"""Synthetic health and readiness endpoints for the API Health Lab."""

from __future__ import annotations

import os
from typing import Literal

from fastapi import FastAPI, Response
from pydantic import BaseModel

ComponentState = Literal["healthy", "degraded", "unavailable", "unknown"]
OverallState = Literal["healthy", "degraded", "unavailable"]
ReadinessState = Literal["ready", "degraded", "not_ready"]

COMPONENTS = ("database", "cache")
VALID_COMPONENT_STATES = {"healthy", "degraded", "unavailable"}


class LivenessResponse(BaseModel):
    status: Literal["alive"]
    service: str


class ComponentReport(BaseModel):
    status: ComponentState
    critical: bool


class ComponentsResponse(BaseModel):
    service: str
    status: OverallState
    components: dict[str, ComponentReport]


class ReadinessResponse(BaseModel):
    service: str
    status: ReadinessState
    ready: bool
    components: dict[str, ComponentState]


app = FastAPI(
    title="API Health & Diagnostics Lab",
    version="1.0.0",
    description="Synthetic liveness, readiness and dependency-state diagnostics.",
)


def read_component_state(name: str) -> ComponentState:
    """Read a simulated dependency state; invalid values fail closed as unknown."""
    raw_value = os.getenv(f"API_HEALTH_{name.upper()}_STATUS", "healthy")
    value = raw_value.strip().lower()
    if value in VALID_COMPONENT_STATES:
        return value  # type: ignore[return-value]
    return "unknown"


def get_component_states() -> dict[str, ComponentState]:
    """Return a fresh snapshot so tests and local incident exercises can change state."""
    return {name: read_component_state(name) for name in COMPONENTS}


def evaluate_overall_state(components: dict[str, ComponentState]) -> OverallState:
    """Map dependency states to a simple overall health state."""
    if components["database"] in {"unavailable", "unknown"}:
        return "unavailable"
    if any(value != "healthy" for value in components.values()):
        return "degraded"
    return "healthy"


@app.get("/health/live", response_model=LivenessResponse, tags=["health"])
def liveness() -> LivenessResponse:
    """Report that the application process is able to serve requests."""
    return LivenessResponse(status="alive", service="api-health-lab")


@app.get("/health/components", response_model=ComponentsResponse, tags=["health"])
def component_health() -> ComponentsResponse:
    """Report dependency states without making network calls to those dependencies."""
    states = get_component_states()
    return ComponentsResponse(
        service="api-health-lab",
        status=evaluate_overall_state(states),
        components={
            "database": ComponentReport(status=states["database"], critical=True),
            "cache": ComponentReport(status=states["cache"], critical=False),
        },
    )


@app.get("/health/ready", response_model=ReadinessResponse, tags=["health"])
def readiness(response: Response) -> ReadinessResponse:
    """Return 503 only when the critical database dependency is unavailable or unknown."""
    states = get_component_states()
    ready = states["database"] in {"healthy", "degraded"}
    overall_state = evaluate_overall_state(states)

    if not ready:
        response.status_code = 503
        readiness_state: ReadinessState = "not_ready"
    elif overall_state == "degraded":
        readiness_state = "degraded"
    else:
        readiness_state = "ready"

    return ReadinessResponse(
        service="api-health-lab",
        status=readiness_state,
        ready=ready,
        components=states,
    )
