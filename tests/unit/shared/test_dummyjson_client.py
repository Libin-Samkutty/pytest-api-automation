from __future__ import annotations

import pytest

pytestmark = pytest.mark.unit


def test_login_returns_tokens(mocked_dummyjson_client):
    response = mocked_dummyjson_client.login("emilys", "emilyspass")
    assert response.status_code == 200
    assert "accessToken" in response.json()


def test_refresh_returns_new_tokens(mocked_dummyjson_client):
    response = mocked_dummyjson_client.refresh("some.refresh.token")
    assert response.status_code == 200
    assert response.json()["accessToken"] == "mock.access.token.2"


def test_get_me_returns_profile_without_tokens(mocked_dummyjson_client):
    response = mocked_dummyjson_client.get_me("some.access.token")
    body = response.json()
    assert response.status_code == 200
    assert "accessToken" not in body
    assert body["username"] == "emilys"


def test_get_product(mocked_dummyjson_client):
    response = mocked_dummyjson_client.get_product(1)
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_list_products(mocked_dummyjson_client):
    response = mocked_dummyjson_client.list_products(limit=10, skip=0)
    assert response.status_code == 200
    assert "products" in response.json()


def test_search_products(mocked_dummyjson_client):
    response = mocked_dummyjson_client.search_products("mascara")
    assert response.status_code == 200
    assert "products" in response.json()


def test_add_product_echoes_payload_with_new_id(mocked_dummyjson_client):
    response = mocked_dummyjson_client.add_product({"title": "New Thing"})
    body = response.json()
    assert response.status_code == 201
    assert body["title"] == "New Thing"
    assert body["id"] == 195


def test_update_product(mocked_dummyjson_client):
    response = mocked_dummyjson_client.update_product(7, {"title": "Updated"})
    body = response.json()
    assert response.status_code == 200
    assert body["id"] == 7
    assert body["title"] == "Updated"


def test_delete_product(mocked_dummyjson_client):
    response = mocked_dummyjson_client.delete_product(7)
    body = response.json()
    assert response.status_code == 200
    assert body["id"] == 7
    assert body["isDeleted"] is True


def test_get_user(mocked_dummyjson_client):
    response = mocked_dummyjson_client.get_user(1)
    assert response.status_code == 200
    assert response.json()["username"] == "emilys"


def test_list_users(mocked_dummyjson_client):
    response = mocked_dummyjson_client.list_users(limit=5, skip=0)
    assert response.status_code == 200
    assert "users" in response.json()


def test_search_users(mocked_dummyjson_client):
    response = mocked_dummyjson_client.search_users("emily")
    assert response.status_code == 200
    assert "users" in response.json()


def test_add_user_echoes_payload_with_new_id(mocked_dummyjson_client):
    response = mocked_dummyjson_client.add_user({"username": "newbie"})
    body = response.json()
    assert response.status_code == 201
    assert body["username"] == "newbie"
    assert body["id"] == 211


def test_delete_user(mocked_dummyjson_client):
    response = mocked_dummyjson_client.delete_user(1)
    body = response.json()
    assert response.status_code == 200
    assert body["isDeleted"] is True


def test_get_cart(mocked_dummyjson_client):
    response = mocked_dummyjson_client.get_cart(1)
    assert response.status_code == 200
    assert response.json()["id"] == 1


def test_get_user_carts(mocked_dummyjson_client):
    response = mocked_dummyjson_client.get_user_carts(1)
    assert response.status_code == 200
    assert "carts" in response.json()


def test_add_cart(mocked_dummyjson_client):
    response = mocked_dummyjson_client.add_cart(1, [{"id": 1, "quantity": 2}])
    body = response.json()
    assert response.status_code == 201
    assert body["id"] == 42


def test_context_manager_closes_underlying_client():
    from shared.clients.dummyjson_client import DummyJSONClient

    with DummyJSONClient(base_url="http://test") as client:
        assert client._client.is_closed is False
    assert client._client.is_closed is True
