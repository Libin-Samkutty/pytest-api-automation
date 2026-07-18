"""Real socket-based HTTP mock server.

Unlike `shared/mocks/dummyjson_mock.py` (an in-process `respx` intercept -
no actual socket, no actual network stack), this spins up a genuine
`http.server.HTTPServer` on a background thread bound to a real OS-assigned
port. That makes it possible to test behavior an in-process mock can't
reproduce - real TCP connection latency, and a client's own `timeout`
actually elapsing against a slow real response - while still being fully
offline/deterministic (no dependency on a live third-party service).

Kept alongside the `respx`-based mock, not a replacement for it: `respx` is
the right tool for "assert my client builds the right request" tests; this
is for "assert my client behaves correctly under real network conditions"
tests.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any
from urllib.parse import urlparse


@dataclass
class MockResponse:
    status: int
    body: dict[str, Any] | None = None
    delay: float = 0.0


MockHandler = Callable[[dict[str, str], bytes], MockResponse]


@dataclass
class _Route:
    method: str
    path: str
    handler: MockHandler


class MockServer:
    """`register`/`reset`/`start`/`stop` + `.base_url`, mirroring the
    register-a-handler-per-route contract used elsewhere in this repo's mock
    tooling. Exact-path matching; query string is stripped before matching.
    """

    def __init__(self) -> None:
        self._routes: list[_Route] = []
        self._server: HTTPServer | None = None
        self._thread: threading.Thread | None = None

    def register(self, method: str, path: str, handler: MockHandler) -> None:
        self._routes.append(_Route(method.upper(), path, handler))

    def reset(self) -> None:
        self._routes.clear()

    def start(self, port: int = 0) -> None:
        routes = self._routes

        class _Handler(BaseHTTPRequestHandler):
            def _dispatch(self, method: str) -> None:
                path = urlparse(self.path).path
                length = int(self.headers.get("Content-Length", 0) or 0)
                body = self.rfile.read(length) if length else b""
                route = next((r for r in routes if r.method == method and r.path == path), None)

                if route is None:
                    payload = json.dumps({"error": "Mock route not found"}).encode()
                    self.send_response(404)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(payload)
                    return

                result = route.handler(dict(self.headers), body)
                if result.delay:
                    time.sleep(result.delay)

                if result.status == 204:
                    self.send_response(204)
                    self.end_headers()
                    return

                payload = json.dumps(result.body or {}).encode()
                self.send_response(result.status)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload)

            def do_GET(self) -> None:
                self._dispatch("GET")

            def do_POST(self) -> None:
                self._dispatch("POST")

            def do_PUT(self) -> None:
                self._dispatch("PUT")

            def do_PATCH(self) -> None:
                self._dispatch("PATCH")

            def do_DELETE(self) -> None:
                self._dispatch("DELETE")

            def log_message(self, format: str, *args: Any) -> None:
                pass

        self._server = HTTPServer(("127.0.0.1", port), _Handler)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

    @property
    def base_url(self) -> str:
        if not self._server:
            return ""
        return f"http://127.0.0.1:{self._server.server_port}"
