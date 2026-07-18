from __future__ import annotations

import httpx
import pytest
import respx

from shared.clients.gorest_client import GoRESTClient

pytestmark = pytest.mark.unit

BASE_URL = "https://gorest.co.in/public/v2"


@pytest.fixture
def client():
    with respx.mock(base_url=BASE_URL, assert_all_called=False) as router:
        router.post(path__regex=r"^/users$").mock(
            return_value=httpx.Response(201, json={"id": 1, "name": "Alice"})
        )
        router.get(path__regex=r"^/users/\d+$").mock(
            return_value=httpx.Response(200, json={"id": 1, "name": "Alice"})
        )
        router.delete(path__regex=r"^/users/\d+$").mock(return_value=httpx.Response(204))
        router.post(path__regex=r"^/users/\d+/posts$").mock(
            return_value=httpx.Response(201, json={"id": 10, "title": "hi"})
        )
        router.get(path__regex=r"^/posts/\d+$").mock(
            return_value=httpx.Response(200, json={"id": 10, "title": "hi"})
        )
        router.delete(path__regex=r"^/posts/\d+$").mock(return_value=httpx.Response(204))
        router.post(path__regex=r"^/posts/\d+/comments$").mock(
            return_value=httpx.Response(201, json={"id": 100, "body": "nice"})
        )
        router.delete(path__regex=r"^/comments/\d+$").mock(return_value=httpx.Response(204))
        with GoRESTClient(base_url=BASE_URL, token="test-token") as c:
            yield c, router


def test_create_user_sends_bearer_token(client):
    gorest, router = client
    response = gorest.create_user({"name": "Alice"})
    assert response.status_code == 201
    assert router.calls.last.request.headers["Authorization"] == "Bearer test-token"


def test_get_user(client):
    gorest, _ = client
    response = gorest.get_user(1)
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_delete_user(client):
    gorest, _ = client
    response = gorest.delete_user(1)
    assert response.status_code == 204


def test_create_post_targets_nested_user_route(client):
    gorest, router = client
    response = gorest.create_post(1, {"title": "hi"})
    assert response.status_code == 201
    assert "/users/1/posts" in str(router.calls.last.request.url)


def test_get_post(client):
    gorest, _ = client
    response = gorest.get_post(10)
    assert response.status_code == 200


def test_delete_post(client):
    gorest, _ = client
    response = gorest.delete_post(10)
    assert response.status_code == 204


def test_create_comment_targets_nested_post_route(client):
    gorest, router = client
    response = gorest.create_comment(10, {"body": "nice"})
    assert response.status_code == 201
    assert "/posts/10/comments" in str(router.calls.last.request.url)


def test_delete_comment(client):
    gorest, _ = client
    response = gorest.delete_comment(100)
    assert response.status_code == 204


def test_context_manager_closes_underlying_client():
    with GoRESTClient(base_url=BASE_URL, token="t") as c:
        assert c._client.is_closed is False
    assert c._client.is_closed is True
