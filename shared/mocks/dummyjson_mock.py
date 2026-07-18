"""Virtualized DummyJSON.

A lightweight respx-based mock of the DummyJSON endpoints `DummyJSONClient`
calls, so integration/contract tests can run deterministically offline
instead of depending on the live rate-limited public API.
"""

from __future__ import annotations

import json

import httpx
import respx

BASE_URL = "https://dummyjson.com"

MOCK_LOGIN_RESPONSE = {
    "id": 1,
    "username": "emilys",
    "email": "emily.johnson@x.dummyjson.com",
    "firstName": "Emily",
    "lastName": "Johnson",
    "gender": "female",
    "image": "https://dummyjson.com/icon/emilys/128",
    "accessToken": "mock.access.token",
    "refreshToken": "mock.refresh.token",
}

MOCK_ME_RESPONSE = {
    k: v for k, v in MOCK_LOGIN_RESPONSE.items() if k not in ("accessToken", "refreshToken")
}

MOCK_PRODUCT = {
    "id": 1,
    "title": "Essence Mascara Lash Princess",
    "price": 9.99,
    "stock": 99,
    "category": "beauty",
}

MOCK_USER = {"id": 1, "username": "emilys", "email": "emily.johnson@x.dummyjson.com"}


def _echo_with_id(new_id: int):
    def _handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content or b"{}")
        return httpx.Response(201, json={**body, "id": new_id})

    return _handler


def register_routes(router: respx.MockRouter) -> None:
    """Registers request/response pairs mirroring DummyJSON's documented shapes."""
    router.post(path__regex=r"^/auth/login$").mock(
        return_value=httpx.Response(200, json=MOCK_LOGIN_RESPONSE)
    )
    router.post(path__regex=r"^/auth/refresh$").mock(
        return_value=httpx.Response(
            200, json={"accessToken": "mock.access.token.2", "refreshToken": "mock.refresh.token.2"}
        )
    )
    router.get(path__regex=r"^/auth/me$").mock(
        return_value=httpx.Response(200, json=MOCK_ME_RESPONSE)
    )

    router.get(path__regex=r"^/products/\d+$").mock(
        return_value=httpx.Response(200, json=MOCK_PRODUCT)
    )
    router.get(path__regex=r"^/products$").mock(
        return_value=httpx.Response(
            200, json={"products": [MOCK_PRODUCT], "total": 1, "skip": 0, "limit": 30}
        )
    )
    router.get(path__regex=r"^/products/search$").mock(
        return_value=httpx.Response(
            200, json={"products": [MOCK_PRODUCT], "total": 1, "skip": 0, "limit": 30}
        )
    )
    router.post(path__regex=r"^/products/add$").mock(side_effect=_echo_with_id(195))
    router.put(path__regex=r"^/products/\d+$").mock(
        side_effect=lambda request: httpx.Response(
            200,
            json={
                **json.loads(request.content or b"{}"),
                "id": int(request.url.path.rsplit("/", 1)[-1]),
            },
        )
    )
    router.delete(path__regex=r"^/products/\d+$").mock(
        side_effect=lambda request: httpx.Response(
            200,
            json={
                "id": int(request.url.path.rsplit("/", 1)[-1]),
                "isDeleted": True,
                "deletedOn": "2026-07-15T00:00:00.000Z",
            },
        )
    )

    router.get(path__regex=r"^/users/\d+$").mock(return_value=httpx.Response(200, json=MOCK_USER))
    router.get(path__regex=r"^/users$").mock(
        return_value=httpx.Response(
            200, json={"users": [MOCK_USER], "total": 1, "skip": 0, "limit": 30}
        )
    )
    router.get(path__regex=r"^/users/search$").mock(
        return_value=httpx.Response(
            200, json={"users": [MOCK_USER], "total": 1, "skip": 0, "limit": 30}
        )
    )
    router.post(path__regex=r"^/users/add$").mock(side_effect=_echo_with_id(211))
    router.delete(path__regex=r"^/users/\d+$").mock(
        side_effect=lambda request: httpx.Response(
            200,
            json={
                "id": int(request.url.path.rsplit("/", 1)[-1]),
                "isDeleted": True,
                "deletedOn": "2026-07-15T00:00:00.000Z",
            },
        )
    )

    router.get(path__regex=r"^/carts/\d+$").mock(
        return_value=httpx.Response(200, json={"id": 1, "products": [], "total": 0, "userId": 1})
    )
    router.get(path__regex=r"^/carts/user/\d+$").mock(
        return_value=httpx.Response(200, json={"carts": [], "total": 0, "skip": 0, "limit": 30})
    )
    router.post(path__regex=r"^/carts/add$").mock(side_effect=_echo_with_id(42))
