"""Integration: DummyJSONClient product endpoints - CRUD, pagination, search."""

from __future__ import annotations

import pytest

from shared.assertions.response_assertions import assert_has_keys, assert_status
from shared.fixtures.data_factory import DataFactory

pytestmark = pytest.mark.integration


class TestGetProduct:
    @pytest.mark.live
    def test_get_product_by_id_live(self, dummyjson_client):
        response = dummyjson_client.get_product(1)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["id", "title", "price"])

    @pytest.mark.mocked
    def test_get_product_by_id_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.get_product(1)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["id", "title", "price"])

    @pytest.mark.live
    def test_get_nonexistent_product_returns_404_live(self, dummyjson_client):
        response = dummyjson_client.get_product(999999)
        assert response.status_code == 404


class TestListAndPaginateProducts:
    @pytest.mark.live
    def test_list_products_respects_limit_live(self, dummyjson_client):
        response = dummyjson_client.list_products(limit=5, skip=0)
        assert_status(response, 200)
        body = response.json()
        assert_has_keys(body, ["products", "total", "skip", "limit"])
        assert len(body["products"]) <= 5

    @pytest.mark.mocked
    def test_list_products_respects_limit_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.list_products(limit=5, skip=0)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["products", "total", "skip", "limit"])


class TestSearchProducts:
    @pytest.mark.live
    def test_search_products_by_keyword_live(self, dummyjson_client):
        response = dummyjson_client.search_products("phone")
        assert_status(response, 200)
        assert_has_keys(response.json(), ["products", "total"])

    @pytest.mark.mocked
    def test_search_products_by_keyword_mocked(self, mocked_dummyjson_client):
        response = mocked_dummyjson_client.search_products("phone")
        assert_status(response, 200)
        assert_has_keys(response.json(), ["products", "total"])


class TestCreateUpdateDeleteProduct:
    @pytest.mark.live
    def test_add_product_returns_generated_id_live(self, dummyjson_client, lifecycle):
        product = DataFactory.create_product()
        response = dummyjson_client.add_product(product)
        assert_status(response, 201)
        created = response.json()
        assert_has_keys(created, ["id"])
        lifecycle.register(
            "product", created["id"], lambda pid: dummyjson_client.delete_product(pid)
        )

    @pytest.mark.mocked
    def test_add_product_returns_generated_id_mocked(self, mocked_dummyjson_client, lifecycle):
        product = DataFactory.create_product()
        response = mocked_dummyjson_client.add_product(product)
        assert_status(response, 201)
        created = response.json()
        assert_has_keys(created, ["id"])
        lifecycle.register(
            "product", created["id"], lambda pid: mocked_dummyjson_client.delete_product(pid)
        )

    @pytest.mark.live
    def test_update_product_echoes_changes_live(self, dummyjson_client):
        response = dummyjson_client.update_product(1, {"title": "Updated Title"})
        assert_status(response, 200)
        assert response.json()["title"] == "Updated Title"

    @pytest.mark.live
    def test_delete_product_marks_deleted_live(self, dummyjson_client):
        response = dummyjson_client.delete_product(1)
        assert_status(response, 200)
        assert_has_keys(response.json(), ["id", "isDeleted"])
