#!/usr/bin/env python3
"""Safely probe the local API Health Lab endpoints."""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class ProbeResult:
    endpoint: str
    http_status: int | None
    ok: bool
    detail: str


def validate_base_url(base_url: str, *, allow_remote: bool = False) -> str:
    """Validate a plain HTTP(S) origin and block non-loopback hosts by default."""
    try:
        parsed = urlsplit(base_url)
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"invalid target URL: {exc}") from None

    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("target must be an absolute http:// or https:// URL")
    if parsed.username or parsed.password:
        raise ValueError("credentials must not be embedded in the target URL")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise ValueError("target must be an origin only; path, query and fragment are not allowed")
    if port is not None and not 1 <= port <= 65535:
        raise ValueError("target port must be between 1 and 65535")

    hostname = parsed.hostname.lower()
    is_loopback = hostname == "localhost"
    try:
        is_loopback = is_loopback or ipaddress.ip_address(hostname).is_loopback
    except ValueError:
        pass

    if not allow_remote and not is_loopback:
        raise ValueError(
            "remote targets are blocked by default; use --allow-remote only for systems "
            "you are authorized to test"
        )

    return f"{parsed.scheme}://{parsed.netloc}"


def _request_json(
    url: str, timeout: float
) -> tuple[int | None, dict[str, object] | None, str | None]:
    request = Request(url, headers={"Accept": "application/json"})
    try:
        with urlopen(request, timeout=timeout) as response:
            http_status = response.status
            body = response.read(65_536)
    except HTTPError as exc:
        http_status = exc.code
        body = exc.read(65_536)
    except (TimeoutError, URLError, OSError) as exc:
        return None, None, f"request failed: {exc}"

    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return http_status, None, "response is not valid UTF-8 JSON"

    if not isinstance(payload, dict):
        return http_status, None, "response JSON must be an object"
    return http_status, payload, None


def _check_endpoint(
    base_url: str,
    endpoint: str,
    expected_key: str,
    expected_value: object,
    timeout: float,
) -> ProbeResult:
    http_status, payload, error = _request_json(f"{base_url}{endpoint}", timeout)
    if error:
        return ProbeResult(endpoint, http_status, False, error)
    if http_status != 200:
        detail = f"expected HTTP 200, received {http_status}"
        return ProbeResult(endpoint, http_status, False, detail)
    if payload is None or payload.get(expected_key) != expected_value:
        actual = None if payload is None else payload.get(expected_key)
        return ProbeResult(
            endpoint,
            http_status,
            False,
            f"expected {expected_key}={expected_value!r}, received {actual!r}",
        )
    return ProbeResult(endpoint, http_status, True, f"{expected_key}={expected_value}")


def run_probes(
    base_url: str = "http://127.0.0.1:8000",
    *,
    timeout: float = 3.0,
    allow_remote: bool = False,
) -> list[ProbeResult]:
    """Check liveness, readiness and component diagnostics with bounded requests."""
    if not 0 < timeout <= 30:
        raise ValueError("timeout must be greater than 0 and no more than 30 seconds")
    origin = validate_base_url(base_url, allow_remote=allow_remote)
    return [
        _check_endpoint(origin, "/health/live", "status", "alive", timeout),
        _check_endpoint(origin, "/health/ready", "ready", True, timeout),
        _check_endpoint(origin, "/health/components", "service", "api-health-lab", timeout),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Probe the local API Health Lab service")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000", help="API origin")
    parser.add_argument("--timeout", type=float, default=3.0, help="per-request timeout (0-30 sec)")
    parser.add_argument(
        "--allow-remote",
        action="store_true",
        help="allow a non-loopback host; use only for systems you are authorized to test",
    )
    args = parser.parse_args(argv)

    try:
        results = run_probes(args.base_url, timeout=args.timeout, allow_remote=args.allow_remote)
    except ValueError as exc:
        print(f"Invalid probe target: {exc}", file=sys.stderr)
        return 2

    for result in results:
        label = "PASS" if result.ok else "FAIL"
        status = "no response" if result.http_status is None else f"HTTP {result.http_status}"
        print(f"[{label}] {result.endpoint} · {status} · {result.detail}")

    passed = sum(result.ok for result in results)
    print(f"Summary: {passed}/{len(results)} probes passed")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
