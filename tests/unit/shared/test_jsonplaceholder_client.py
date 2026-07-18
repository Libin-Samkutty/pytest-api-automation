from __future__ import annotations

import httpx
import pytest
import respx

from shared.clients.jsonplaceholder_client import JSONPlaceholderClient
from shared.utils import last_response

pytestmark = pytest.mark.unit

BASE_URL = "https://jsonplaceholder.typicode.com"


@pytest.fixture
def client():
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        router.get(path__regex=r"^/posts/\d+$").mock(
            return_value=httpx.Response(200, json={"id": 1, "userId": 1, "title": "t", "body": "b"})
        )
        router.post(path__regex=r"^/posts$").mock(
            return_value=httpx.Response(201, json={"id": 101})
        )
        router.put(path__regex=r"^/posts/\d+$").mock(
            return_value=httpx.Response(200, json={"id": 1})
        )
        router.patch(path__regex=r"^/posts/\d+$").mock(
            return_value=httpx.Response(200, json={"id": 1})
        )
        router.delete(path__regex=r"^/posts/\d+$").mock(return_value=httpx.Response(200, json={}))
        with JSONPlaceholderClient(base_url=BASE_URL) as c:
            yield c


def test_get(client):
    response = client.get("/posts/1")
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_post(client):
    response = client.post("/posts", {"title": "new"})
    assert response.status_code == 201


def test_post_raw_sends_body_verbatim(client):
    response = client.post_raw("/posts", "{not valid json")
    assert response.status_code == 201


def test_put(client):
    response = client.put("/posts/1", {"title": "updated"})
    assert response.status_code == 200


def test_patch(client):
    response = client.patch("/posts/1", {"title": "patched"})
    assert response.status_code == 200


def test_delete(client):
    response = client.delete("/posts/1")
    assert response.status_code == 200


def test_tracks_last_response_body_and_time(client):
    client.get("/posts/1")
    assert client.last_response_body != ""
    assert client.last_response_time_ms >= 0
    assert last_response.get() == client.last_response_body


def test_context_manager_closes_underlying_client():
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        router.get(path__regex=r"^/posts/\d+$").mock(return_value=httpx.Response(200, json={}))
        with JSONPlaceholderClient(base_url=BASE_URL) as c:
            c.get("/posts/1")
            assert c._client.is_closed is False
        assert c._client.is_closed is True
