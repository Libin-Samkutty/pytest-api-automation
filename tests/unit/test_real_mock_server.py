"""Unit tests for the real socket-based `MockServer` itself, independent of
any client that might point at it (see
`tests/integration/test_payment_service_live_mock.py` for that)."""

from __future__ import annotations

import httpx
import pytest

from shared.mocks.real_mock_server import MockResponse, MockServer

pytestmark = pytest.mark.unit


@pytest.fixture
def server():
    srv = MockServer()
    srv.start(port=0)
    yield srv
    srv.stop()


class TestMockServer:
    def test_base_url_reflects_assigned_port(self, server):
        assert server.base_url.startswith("http://127.0.0.1:")
        assert server.base_url != "http://127.0.0.1:"

    def test_registered_route_responds(self, server):
        server.register("GET", "/ping", lambda headers, body: MockResponse(200, {"pong": True}))

        response = httpx.get(f"{server.base_url}/ping")

        assert response.status_code == 200
        assert response.json() == {"pong": True}

    def test_unregistered_route_returns_404(self, server):
        response = httpx.get(f"{server.base_url}/missing")
        assert response.status_code == 404

    def test_reset_clears_routes(self, server):
        server.register("GET", "/ping", lambda headers, body: MockResponse(200, {"pong": True}))
        server.reset()

        response = httpx.get(f"{server.base_url}/ping")

        assert response.status_code == 404

    def test_204_response_has_no_body(self, server):
        server.register("DELETE", "/thing", lambda headers, body: MockResponse(204))

        response = httpx.delete(f"{server.base_url}/thing")

        assert response.status_code == 204
        assert response.content == b""

    def test_post_body_is_passed_to_handler(self, server):
        received = {}

        def handler(headers: dict[str, str], body: bytes) -> MockResponse:
            received["body"] = body
            return MockResponse(200, {"ok": True})

        server.register("POST", "/echo", handler)
        httpx.post(f"{server.base_url}/echo", json={"hello": "world"})

        assert received["body"] == b'{"hello":"world"}'

    def test_delay_actually_delays(self, server):
        server.register("GET", "/slow", lambda headers, body: MockResponse(200, {}, delay=0.3))

        with pytest.raises(httpx.TimeoutException):
            httpx.get(f"{server.base_url}/slow", timeout=0.1)
