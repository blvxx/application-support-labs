"""Safe HTTP probe tests using an ephemeral loopback-only test server."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest

from scripts.probe import run_probes, validate_base_url


class ProbeHandler(BaseHTTPRequestHandler):
    readiness_status = 200

    def do_GET(self) -> None:
        responses = {
            "/health/live": (200, {"status": "alive", "service": "api-health-lab"}),
            "/health/ready": (
                self.readiness_status,
                {
                    "status": "ready" if self.readiness_status == 200 else "not_ready",
                    "ready": self.readiness_status == 200,
                    "service": "api-health-lab",
                },
            ),
            "/health/components": (
                200,
                {
                    "service": "api-health-lab",
                    "status": "healthy",
                    "components": {},
                },
            ),
        }
        code, payload = responses.get(self.path, (404, {"detail": "not found"}))
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string: str, *args: object) -> None:
        return


@pytest.fixture
def local_api():
    ProbeHandler.readiness_status = 200
    server = ThreadingHTTPServer(("127.0.0.1", 0), ProbeHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_port}"
    try:
        yield base_url
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_all_probes_pass_against_healthy_local_service(local_api: str) -> None:
    results = run_probes(local_api)

    assert len(results) == 3
    assert all(result.ok for result in results)
    assert [result.endpoint for result in results] == [
        "/health/live",
        "/health/ready",
        "/health/components",
    ]


def test_readiness_http_503_is_reported_as_failed_probe(local_api: str) -> None:
    ProbeHandler.readiness_status = 503

    results = run_probes(local_api)

    readiness = next(result for result in results if result.endpoint == "/health/ready")
    assert readiness.ok is False
    assert readiness.http_status == 503
    assert "expected HTTP 200" in readiness.detail


def test_remote_targets_are_blocked_without_explicit_opt_in() -> None:
    with pytest.raises(ValueError, match="remote targets are blocked"):
        validate_base_url("https://example.com")


def test_remote_target_can_be_explicitly_allowed() -> None:
    assert validate_base_url("https://example.com", allow_remote=True) == "https://example.com"


@pytest.mark.parametrize(
    "target",
    [
        "ftp://127.0.0.1:8000",
        "127.0.0.1:8000",
        "http://user:password@127.0.0.1:8000",
        "http://127.0.0.1:8000/health",
        "http://127.0.0.1:8000?debug=true",
    ],
)
def test_invalid_or_ambiguous_targets_are_rejected(target: str) -> None:
    with pytest.raises(ValueError):
        validate_base_url(target)


def test_probe_timeout_must_be_bounded() -> None:
    with pytest.raises(ValueError, match="timeout must be"):
        run_probes(timeout=31)
