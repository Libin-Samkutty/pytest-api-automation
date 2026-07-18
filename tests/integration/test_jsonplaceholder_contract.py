"""Integration: list/collection contract checks against jsonplaceholder.typicode.com -
field consistency across every item in a collection, and idempotency of repeated
calls. Distinct from `test_jsonplaceholder_negative.py`'s malformed-input sweep.
"""

from __future__ import annotations

import pytest

from shared.assertions.response_assertions import assert_matches_schema, assert_status
from shared.schemas.jsonplaceholder_schemas import RESOURCE_SCHEMAS

pytestmark = [pytest.mark.integration, pytest.mark.live]

ALL_RESOURCES = ["posts", "users", "comments", "albums", "todos"]
MAX_RESPONSE_TIME_MS = 800

TYPE_CHECKS = [
    ("posts", "userId", int),
    ("posts", "id", int),
    ("todos", "completed", bool),
    ("todos", "userId", int),
    ("albums", "userId", int),
    ("comments", "postId", int),
]


@pytest.mark.parametrize("resource", ALL_RESOURCES)
class TestResponseShapeAndSchema:
    def test_list_endpoint_returns_nonempty_array(self, jsonplaceholder_client, resource):
        response = jsonplaceholder_client.get(f"/{resource}")
        assert_status(response, 200)
        body = response.json()
        assert isinstance(body, list)
        assert len(body) > 0
        assert all(isinstance(item, dict) for item in body)

    def test_single_item_matches_strict_schema(self, jsonplaceholder_client, resource):
        response = jsonplaceholder_client.get(f"/{resource}/1")
        assert_status(response, 200)
        assert_matches_schema(response.json(), RESOURCE_SCHEMAS[resource])

    def test_all_list_items_share_identical_keys(self, jsonplaceholder_client, resource):
        items = jsonplaceholder_client.get(f"/{resource}").json()
        expected_keys = set(items[0].keys())
        for item in items[1:]:
            assert set(item.keys()) == expected_keys

    def test_single_item_keys_match_list_item_keys(self, jsonplaceholder_client, resource):
        list_items = jsonplaceholder_client.get(f"/{resource}").json()
        single_item = jsonplaceholder_client.get(f"/{resource}/1").json()
        assert set(single_item.keys()) == set(list_items[0].keys())

    def test_every_item_has_positive_int_id(self, jsonplaceholder_client, resource):
        items = jsonplaceholder_client.get(f"/{resource}").json()
        for item in items:
            assert isinstance(item["id"], int)
            assert item["id"] > 0

    def test_list_count_is_stable_across_calls(self, jsonplaceholder_client, resource):
        first = jsonplaceholder_client.get(f"/{resource}").json()
        second = jsonplaceholder_client.get(f"/{resource}").json()
        assert len(first) == len(second)

    def test_single_item_data_is_stable_across_calls(self, jsonplaceholder_client, resource):
        first = jsonplaceholder_client.get(f"/{resource}/1").json()
        second = jsonplaceholder_client.get(f"/{resource}/1").json()
        assert first == second

    def test_list_content_type_is_json(self, jsonplaceholder_client, resource):
        response = jsonplaceholder_client.get(f"/{resource}")
        assert "application/json" in response.headers.get("content-type", "")

    def test_single_content_type_is_json(self, jsonplaceholder_client, resource):
        response = jsonplaceholder_client.get(f"/{resource}/1")
        assert "application/json" in response.headers.get("content-type", "")

    def test_list_response_time_under_threshold(self, jsonplaceholder_client, resource):
        jsonplaceholder_client.get(f"/{resource}")
        assert jsonplaceholder_client.last_response_time_ms < MAX_RESPONSE_TIME_MS

    def test_single_response_time_under_threshold(self, jsonplaceholder_client, resource):
        jsonplaceholder_client.get(f"/{resource}/1")
        assert jsonplaceholder_client.last_response_time_ms < MAX_RESPONSE_TIME_MS


@pytest.mark.parametrize("resource,field,expected_type", TYPE_CHECKS)
def test_field_type_is_consistent_across_every_item(
    jsonplaceholder_client, resource, field, expected_type
):
    items = jsonplaceholder_client.get(f"/{resource}").json()
    for item in items:
        assert isinstance(item[field], expected_type), (
            f"{resource}[{item.get('id')}].{field} was {type(item[field])!r}, "
            f"expected {expected_type!r}"
        )
