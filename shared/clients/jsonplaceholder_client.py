from __future__ import annotations

from typing import Any

import httpx

from shared.utils import last_response


class JSONPlaceholderClient:
    """Typed httpx client for jsonplaceholder.typicode.com.

    Tracks the last response's raw body/elapsed time so tests (and, in the
    future, a `pytest_runtest_logreport` hook) can attach it to a failure
    report - mirrors the source repo's Playwright-based `APIClient`'s
    `last_response_body`/`last_response_time_ms` instance state.
    """

    def __init__(
        self,
        base_url: str = "https://jsonplaceholder.typicode.com",
        timeout: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"), timeout=timeout, transport=transport
        )
        self.last_response_body: str = ""
        self.last_response_time_ms: float = 0.0

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> JSONPlaceholderClient:
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    def _track(self, response: httpx.Response) -> httpx.Response:
        self.last_response_body = response.text
        self.last_response_time_ms = response.elapsed.total_seconds() * 1000
        last_response.record(response.text)
        return response

    def get(self, endpoint: str, **kwargs) -> httpx.Response:
        return self._track(self._client.get(endpoint, **kwargs))

    def post(self, endpoint: str, payload: dict | None = None) -> httpx.Response:
        return self._track(self._client.post(endpoint, json=payload))

    def post_raw(self, endpoint: str, body: str) -> httpx.Response:
        """Send a syntactically-broken/raw string body, bypassing JSON encoding -
        the mechanism malformed-payload negative tests rely on."""
        response = self._client.post(
            endpoint, content=body, headers={"Content-Type": "application/json"}
        )
        return self._track(response)

    def put(self, endpoint: str, payload: dict | None = None) -> httpx.Response:
        return self._track(self._client.put(endpoint, json=payload))

    def patch(self, endpoint: str, payload: dict | None = None) -> httpx.Response:
        return self._track(self._client.patch(endpoint, json=payload))

    def delete(self, endpoint: str) -> httpx.Response:
        return self._track(self._client.delete(endpoint))
