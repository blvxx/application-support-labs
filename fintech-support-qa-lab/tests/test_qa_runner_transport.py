from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from scripts.run_qa_scenarios import (
    MAX_RESPONSE_BYTES,
    ApiResponse,
    RunnerError,
    request_api,
    run_scenario_suite,
    validate_base_url,
)


class _Handler(BaseHTTPRequestHandler):
    requested_paths: list[str] = []

    def do_GET(self):
        type(self).requested_paths.append(self.path)
        if self.path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "http://203.0.113.1/should-not-be-requested")
            self.end_headers()
            return
        if self.path == "/oversized":
            body = b"x" * (MAX_RESPONSE_BYTES + 1)
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path == "/not-json":
            body = b"not-json"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = b'{"detail":"simulated"}'
        self.send_response(500)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        return


@pytest.fixture
def local_http_server():
    _Handler.requested_paths = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_address
    finally:
        server.shutdown()
        thread.join(timeout=2)
        server.server_close()


def test_transport_does_not_follow_redirects(local_http_server):
    host, port = local_http_server
    response = request_api(host, port, "GET", "/redirect", None, {}, 2.0)
    assert response.status_code == 302
    assert _Handler.requested_paths == ["/redirect"]


def test_transport_rejects_oversized_response(local_http_server):
    host, port = local_http_server
    with pytest.raises(RunnerError, match="size limit"):
        request_api(host, port, "GET", "/oversized", None, {}, 2.0)


def test_transport_converts_invalid_json_to_empty_payload(local_http_server):
    host, port = local_http_server
    response = request_api(host, port, "GET", "/not-json", None, {}, 2.0)
    assert response == ApiResponse(status_code=200, payload={})


def test_transport_preserves_http_error_status_without_exposing_body(local_http_server):
    host, port = local_http_server
    response = request_api(host, port, "GET", "/server-error", None, {}, 2.0)
    assert response.status_code == 500
    assert response.payload == {"detail": "simulated"}


@pytest.mark.parametrize("value", ["http://127.0.0.1:0", "http://127.0.0.1:65536"])
def test_base_url_rejects_invalid_port(value):
    with pytest.raises(ValueError):
        validate_base_url(value)


@pytest.mark.parametrize("timeout", [float("nan"), float("inf"), float("-inf"), 0, -1, 31])
def test_runner_rejects_non_finite_or_excessive_timeout(timeout):
    called = False

    def transport(*args):
        nonlocal called
        called = True
        return ApiResponse(200, {"status": "ok"})

    with pytest.raises(ValueError):
        run_scenario_suite(
            "http://127.0.0.1:8000",
            webhook_secret="local-test-secret",
            timeout=timeout,
            requester=transport,
        )
    assert called is False


def test_failed_preflight_sends_no_write_requests():
    methods = []

    def transport(host, port, method, path, body, headers, timeout):
        methods.append(method)
        return ApiResponse(503, {"status": "unavailable"})

    with pytest.raises(RunnerError, match="health preflight"):
        run_scenario_suite(
            "http://127.0.0.1:8000",
            webhook_secret="local-test-secret",
            requester=transport,
        )
    assert methods == ["GET", "GET"]
    assert all(method == "GET" for method in methods)
