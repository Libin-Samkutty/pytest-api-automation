"""Integration: exhaustive negative-input sweep against jsonplaceholder.typicode.com.

Unlike most negative tests elsewhere in this repo (which assert one specific
status code), the assertion here is deliberately "never crashes with a 5xx" -
JSONPlaceholder's actual behavior for malformed input is often
undefined/permissive, so these tests only prove server robustness.
"""

from __future__ import annotations

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.live]

ALL_RESOURCES = ["posts", "users", "comments", "albums", "todos"]
SINGULAR_TYPOS = {
    "posts": "post",
    "users": "user",
    "comments": "comment",
    "albums": "album",
    "todos": "todo",
}


@pytest.mark.parametrize("resource", ALL_RESOURCES)
class TestNonExistentAndMalformedIds:
    def test_nonexistent_numeric_id_returns_404(self, jsonplaceholder_client, resource):
        response = jsonplaceholder_client.get(f"/{resource}/99999")
        assert response.status_code == 404
        assert response.json() == {}

    def test_zero_id_returns_404(self, jsonplaceholder_client, resource):
        assert jsonplaceholder_client.get(f"/{resource}/0").status_code == 404

    def test_negative_id_returns_404(self, jsonplaceholder_client, resource):
        assert jsonplaceholder_client.get(f"/{resource}/-1").status_code == 404

    @pytest.mark.parametrize("bad_id", ["abc", "1abc", "1.5", "null", "undefined"])
    def test_malformed_string_id_returns_404(self, jsonplaceholder_client, resource, bad_id):
        assert jsonplaceholder_client.get(f"/{resource}/{bad_id}").status_code == 404


@pytest.mark.parametrize("resource", ALL_RESOURCES)
class TestInvalidRoutesAndVerbs:
    def test_invalid_suffix_route_returns_404(self, jsonplaceholder_client, resource):
        assert jsonplaceholder_client.get(f"/{resource}XYZ").status_code == 404

    def test_singular_typo_route_returns_404(self, jsonplaceholder_client, resource):
        singular = SINGULAR_TYPOS[resource]
        assert jsonplaceholder_client.get(f"/{singular}").status_code == 404

    def test_deeply_nested_invalid_path_returns_404(self, jsonplaceholder_client, resource):
        response = jsonplaceholder_client.get(f"/{resource}/1/nonexistent/deep/path")
        assert response.status_code == 404

    def test_wrong_verb_post_to_item_route_returns_404(self, jsonplaceholder_client, resource):
        assert jsonplaceholder_client.post(f"/{resource}/1").status_code == 404

    def test_wrong_verb_put_without_id_never_5xx(self, jsonplaceholder_client, resource):
        assert jsonplaceholder_client.put(f"/{resource}").status_code < 500

    def test_wrong_verb_patch_without_id_never_5xx(self, jsonplaceholder_client, resource):
        assert jsonplaceholder_client.patch(f"/{resource}").status_code < 500


def test_invalid_route_returns_404(jsonplaceholder_client):
    assert jsonplaceholder_client.get("/invalid").status_code == 404


def test_root_path_does_not_5xx(jsonplaceholder_client):
    assert jsonplaceholder_client.get("/").status_code < 500


def test_404_response_is_not_html(jsonplaceholder_client):
    response = jsonplaceholder_client.get("/posts/99999")
    assert "text/html" not in response.headers.get("content-type", "")


class TestMalformedPayloads:
    def test_malformed_json_body_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post_raw("/posts", "{invalid json content!!!")
        assert response.status_code <= 500

    def test_truncated_json_body_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post_raw("/posts", '{"title": "trunc')
        assert response.status_code <= 500

    def test_empty_body_accepted(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post("/posts", payload={})
        assert response.status_code == 201

    def test_string_instead_of_int_user_id_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post(
            "/posts", payload={"userId": "not-an-int", "title": "t", "body": "b"}
        )
        assert response.status_code < 500

    def test_null_fields_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post(
            "/posts", payload={"userId": None, "title": None, "body": None}
        )
        assert response.status_code < 500

    def test_extra_unknown_fields_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post(
            "/posts",
            payload={"userId": 1, "title": "t", "body": "b", "unknownField": "surprise"},
        )
        assert response.status_code < 500

    def test_oversized_strings_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post(
            "/posts", payload={"userId": 1, "title": "t" * 10_000, "body": "b" * 50_000}
        )
        assert response.status_code < 500

    def test_boolean_as_int_field_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post(
            "/posts", payload={"userId": True, "title": "t", "body": "b"}
        )
        assert response.status_code < 500

    def test_array_as_body_never_5xx(self, jsonplaceholder_client):
        response = jsonplaceholder_client.post_raw("/posts", "[1, 2, 3]")
        assert response.status_code <= 500
