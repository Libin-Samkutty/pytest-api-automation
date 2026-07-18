from __future__ import annotations

from typing import Any

import httpx


class GoRESTClient:
    """Typed httpx client for the GoREST public API (https://gorest.co.in).

    Unlike `DummyJSONClient`, GoREST performs *real* persistence (writes
    actually stick) and authenticates via a Bearer token issued out-of-band
    (no login call - the token is supplied at construction time), rather than
    DummyJSON's session/JWT login flow.
    """

    def __init__(
        self,
        base_url: str,
        token: str,
        timeout: float = 30.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"), headers=headers, timeout=timeout, transport=transport
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> GoRESTClient:
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    # --- users -------------------------------------------------------------------

    def create_user(self, payload: dict) -> httpx.Response:
        return self._client.post("/users", json=payload)

    def get_user(self, user_id: int) -> httpx.Response:
        return self._client.get(f"/users/{user_id}")

    def delete_user(self, user_id: int) -> httpx.Response:
        return self._client.delete(f"/users/{user_id}")

    # --- posts ---------------------------------------------------------------------

    def create_post(self, user_id: int, payload: dict) -> httpx.Response:
        return self._client.post(f"/users/{user_id}/posts", json=payload)

    def get_post(self, post_id: int) -> httpx.Response:
        return self._client.get(f"/posts/{post_id}")

    def delete_post(self, post_id: int) -> httpx.Response:
        return self._client.delete(f"/posts/{post_id}")

    # --- comments ------------------------------------------------------------------

    def create_comment(self, post_id: int, payload: dict) -> httpx.Response:
        return self._client.post(f"/posts/{post_id}/comments", json=payload)

    def delete_comment(self, comment_id: int) -> httpx.Response:
        return self._client.delete(f"/comments/{comment_id}")
