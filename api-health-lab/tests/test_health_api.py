"""API contract and dependency-failure tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

import pytest

from api_health.main import app

@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("API_HEALTH_DATABASE_STATUS", raising=False)
    monkeypatch.delenv("API_HEALTH_CACHE_STATUS", raising=False)
    with TestClient(app) as test_client:
        yield test_client


def test_liveness_is_independent_of_dependency_failure(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_HEALTH_DATABASE_STATUS", "unavailable")

    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "alive", "service": "api-health-lab"}


def test_readiness_is_ready_when_critical_dependency_is_healthy(client: TestClient) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "service": "api-health-lab",
        "status": "ready",
        "ready": True,
        "components": {"database": "healthy", "cache": "healthy"},
    }


def test_degraded_database_keeps_service_ready_but_reports_degraded(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_HEALTH_DATABASE_STATUS", "degraded")

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["ready"] is True


def test_unavailable_database_makes_service_not_ready(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_HEALTH_DATABASE_STATUS", "unavailable")

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["ready"] is False
    assert response.json()["components"]["database"] == "unavailable"


def test_unavailable_cache_degrades_but_does_not_block_readiness(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_HEALTH_CACHE_STATUS", "unavailable")

    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["ready"] is True


def test_unknown_database_configuration_fails_readiness_closed(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_HEALTH_DATABASE_STATUS", "typo-value")

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["components"]["database"] == "unknown"


def test_component_endpoint_explains_criticality_and_overall_state(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("API_HEALTH_CACHE_STATUS", "degraded")

    response = client.get("/health/components")
    payload = response.json()

    assert response.status_code == 200
    assert payload["status"] == "degraded"
    assert payload["components"]["database"] == {"status": "healthy", "critical": True}
    assert payload["components"]["cache"] == {"status": "degraded", "critical": False}


def test_openapi_documents_health_endpoints(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert {"/health/live", "/health/ready", "/health/components"}.issubset(
        response.json()["paths"]
    )
