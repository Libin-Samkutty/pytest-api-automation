from __future__ import annotations

from typing import Any

import httpx


class DummyJSONClient:
    """Typed httpx client for the DummyJSON external provider.

    Extends the surface of the reference test-data-management client with the
    methods this repo's auth-chain/e2e/contract layers need: `refresh`,
    `get_me`, and `carts`.
    """

    def __init__(
        self,
        base_url: str = "https://dummyjson.com",
        timeout: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self._client = httpx.Client(
            base_url=base_url.rstrip("/"), timeout=timeout, transport=transport
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> DummyJSONClient:
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    # --- auth --------------------------------------------------------------------

    def login(self, username: str, password: str, expires_in_mins: int = 60) -> httpx.Response:
        return self._client.post(
            "/auth/login",
            json={"username": username, "password": password, "expiresInMins": expires_in_mins},
        )

    def refresh(self, refresh_token: str, expires_in_mins: int = 60) -> httpx.Response:
        return self._client.post(
            "/auth/refresh",
            json={"refreshToken": refresh_token, "expiresInMins": expires_in_mins},
        )

    def get_me(self, access_token: str) -> httpx.Response:
        return self._client.get("/auth/me", headers={"Authorization": f"Bearer {access_token}"})

    # --- users -------------------------------------------------------------------

    def add_user(self, payload: dict) -> httpx.Response:
        return self._client.post("/users/add", json=payload)

    def get_user(self, user_id: int) -> httpx.Response:
        return self._client.get(f"/users/{user_id}")

    def list_users(self, limit: int = 30, skip: int = 0) -> httpx.Response:
        return self._client.get("/users", params={"limit": limit, "skip": skip})

    def search_users(self, query: str) -> httpx.Response:
        return self._client.get("/users/search", params={"q": query})

    def delete_user(self, user_id: int) -> httpx.Response:
        return self._client.delete(f"/users/{user_id}")

    # --- products ------------------------------------------------------------------

    def get_product(self, product_id: int) -> httpx.Response:
        return self._client.get(f"/products/{product_id}")

    def list_products(self, limit: int = 30, skip: int = 0) -> httpx.Response:
        return self._client.get("/products", params={"limit": limit, "skip": skip})

    def search_products(self, query: str) -> httpx.Response:
        return self._client.get("/products/search", params={"q": query})

    def add_product(self, payload: dict) -> httpx.Response:
        return self._client.post("/products/add", json=payload)

    def update_product(self, product_id: int, payload: dict) -> httpx.Response:
        return self._client.put(f"/products/{product_id}", json=payload)

    def delete_product(self, product_id: int) -> httpx.Response:
        return self._client.delete(f"/products/{product_id}")

    # --- carts -----------------------------------------------------------------------

    def get_cart(self, cart_id: int) -> httpx.Response:
        return self._client.get(f"/carts/{cart_id}")

    def get_user_carts(self, user_id: int) -> httpx.Response:
        return self._client.get(f"/carts/user/{user_id}")

    def add_cart(self, user_id: int, products: list[dict]) -> httpx.Response:
        return self._client.post("/carts/add", json={"userId": user_id, "products": products})
