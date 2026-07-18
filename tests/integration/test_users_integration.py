"""Integration: DummyJSONClient user endpoints - CRUD, pagination, search.

DummyJSON simulates writes (add/delete don't actually persist), so these
assert against its documented simulated-response shape, not real durability.
"""

from __future__ import annotations

import pytest

from shared.assertions.response_assertions import assert_has_keys, assert_status
from shared.fixtures.data_factory import DataFactory

pytestmark = pytest.mark.integration


class TestGetUser:
    @pytest.mark.live
    def test_get_user_by_id_live(self, dummyjson_client):
        response = dummyjson_client.get_user(1)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["id", "username", "email"])

    @pytest.mark.mocked
    def test_get_user_by_id_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.get_user(1)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["id", "username", "email"])

    @pytest.mark.live
    def test_get_nonexistent_user_returns_404_live(self, dummyjson_client):
        response = dummyjson_client.get_user(999999)
        assert response.status_code == 404


class TestListAndPaginateUsers:
    @pytest.mark.live
    def test_list_users_respects_limit_live(self, dummyjson_client):
        response = dummyjson_client.list_users(limit=5, skip=0)
        assert_status(response, 200)
        body = response.json()
        assert_has_keys(body, ["users", "total", "skip", "limit"])
        assert len(body["users"]) <= 5

    @pytest.mark.mocked
    def test_list_users_respects_limit_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.list_users(limit=5, skip=0)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["users", "total", "skip", "limit"])


class TestSearchUsers:
    @pytest.mark.live
    def test_search_users_by_name_live(self, dummyjson_client):
        response = dummyjson_client.search_users("emily")
        assert_status(response, 200)
        assert_has_keys(response.json(), ["users", "total"])

    @pytest.mark.mocked
    def test_search_users_by_name_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.search_users("emily")
        assert_status(response, 200)
        assert_has_keys(response.json(), ["users", "total"])


class TestCreateAndDeleteUser:
    @pytest.mark.live
    def test_add_user_returns_generated_id_live(self, dummyjson_client, lifecycle):
        user_data = DataFactory.create_user()
        payload = {
            "username": user_data.username,
            "email": user_data.email,
            "firstName": user_data.first_name,
            "lastName": user_data.last_name,
        }
        response = dummyjson_client.add_user(payload)
        assert_status(response, 201)
        created = response.json()
        assert_has_keys(created, ["id"])
        lifecycle.register("user", created["id"], lambda uid: dummyjson_client.delete_user(uid))

    @pytest.mark.mocked
    def test_add_user_returns_generated_id_mocked(self, mocked_dummyjson_client, lifecycle):
        user_data = DataFactory.create_user()
        response = mocked_dummyjson_client.add_user(
            {"username": user_data.username, "email": user_data.email}
        )
        assert_status(response, 201)
        created = response.json()
        assert_has_keys(created, ["id"])
        lifecycle.register(
            "user", created["id"], lambda uid: mocked_dummyjson_client.delete_user(uid)
        )

    @pytest.mark.live
    def test_delete_user_marks_deleted_live(self, dummyjson_client):
        response = dummyjson_client.delete_user(1)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["id", "isDeleted"])
