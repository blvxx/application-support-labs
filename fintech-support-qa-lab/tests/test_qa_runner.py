import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import Base, WEBHOOK_SECRET, app, get_db
from scripts.generate_qa_scenarios import SCENARIOS
from scripts.run_qa_scenarios import ApiResponse, run_scenario_suite, validate_base_url


@pytest.fixture
def isolated_api():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = testing_session()
        try:
            yield db
        finally:
            db.close()

    previous = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    if previous is None:
        app.dependency_overrides.pop(get_db, None)
    else:
        app.dependency_overrides[get_db] = previous
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_runner_executes_all_catalogue_scenarios_and_verifies_state(isolated_api):
    def transport(host, port, method, path, body, headers, timeout):
        response = isolated_api.request(method, path, content=body, headers=headers)
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        return ApiResponse(
            status_code=response.status_code,
            payload=payload if isinstance(payload, dict) else {},
        )

    report = run_scenario_suite(
        "http://127.0.0.1:8000",
        webhook_secret=WEBHOOK_SECRET,
        requester=transport,
    )

    catalogue_ids = {item["id"] for item in SCENARIOS}
    result_ids = {item["id"] for item in report["cases"]}
    assert result_ids == catalogue_ids
    assert report["summary"] == {
        "total": 12,
        "passed": 12,
        "failed": 0,
        "status": "PASS",
    }
    assert all(item["status"] == "PASS" for item in report["cases"])
    assert report["safety"]["loopback_only"] is True
    assert report["safety"]["secrets_in_report"] is False
    assert report["safety"]["raw_response_bodies_in_report"] is False


@pytest.mark.parametrize(
    "value",
    [
        "https://127.0.0.1:8000",
        "http://example.com:8000",
        "http://localhost:8000",
        "http://127.0.0.1:8000/api",
        "http://user:pass@127.0.0.1:8000",
        "http://127.0.0.1:8000?debug=true",
    ],
)
def test_runner_rejects_non_loopback_or_ambiguous_urls(value):
    with pytest.raises(ValueError):
        validate_base_url(value)


def test_runner_accepts_literal_ipv4_and_ipv6_loopback():
    assert validate_base_url("http://127.0.0.1:8000")[0:2] == ("127.0.0.1", 8000)
    assert validate_base_url("http://[::1]:8000")[0:2] == ("::1", 8000)


def test_runner_report_does_not_expose_secret_or_raw_response_payload(isolated_api):
    def transport(host, port, method, path, body, headers, timeout):
        response = isolated_api.request(method, path, content=body, headers=headers)
        try:
            payload = response.json()
        except ValueError:
            payload = {}
        return ApiResponse(response.status_code, payload if isinstance(payload, dict) else {})

    report = run_scenario_suite(
        "http://127.0.0.1:8000",
        webhook_secret=WEBHOOK_SECRET,
        requester=transport,
    )
    rendered = json.dumps(report, ensure_ascii=False)
    assert WEBHOOK_SECRET not in rendered
    assert "customer_reference" not in rendered
    assert "X-Signature" not in rendered
