"""Fallback classification: DeepDiff buckets that don't match any of
DiffEngine's known shapes (endpoint/method-level, `properties`, `required`,
`enum`) must still produce a SchemaChange - not silently vanish from the
report. Uses small synthetic specs (not the DummyJSON contract pair, which
doesn't happen to exercise these particular unmatched shapes) - mirroring
contract-testing-playwright's own `test_diff_engine.py::BASE_SCHEMA` approach.
"""

from __future__ import annotations

from src.diff_engine import DiffEngine

BASE_SPEC = {
    "info": {"title": "Test API", "description": "old description"},
    "paths": {
        "/pets": {
            "get": {
                "parameters": [
                    {"name": "limit", "in": "query"},
                    {"name": "offset", "in": "query"},
                ],
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string", "minLength": 1},
                                    },
                                }
                            }
                        }
                    }
                },
            }
        }
    },
}


def _clone(spec: dict) -> dict:
    import copy

    return copy.deepcopy(spec)


class TestUnmatchedRemovalDefaultsToBreaking:
    def test_removed_top_level_info_key_is_reported(self):
        new_spec = _clone(BASE_SPEC)
        del new_spec["info"]["title"]

        report = DiffEngine().diff(BASE_SPEC, new_spec)

        assert report.is_breaking
        assert any(c.change_type == "field_removed" for c in report.breaking)

    def test_removed_unrecognized_parameters_array_entry_is_reported(self):
        new_spec = _clone(BASE_SPEC)
        new_spec["paths"]["/pets"]["get"]["parameters"] = [{"name": "limit", "in": "query"}]

        report = DiffEngine().diff(BASE_SPEC, new_spec)

        assert report.is_breaking
        assert any(c.change_type == "iterable_item_removed" for c in report.breaking)


class TestUnmatchedAdditionDefaultsToNonBreaking:
    def test_added_top_level_info_key_is_reported(self):
        new_spec = _clone(BASE_SPEC)
        new_spec["info"]["contact"] = {"name": "API Team"}

        report = DiffEngine().diff(BASE_SPEC, new_spec)

        assert not report.is_breaking
        assert any(c.change_type == "field_added" for c in report.non_breaking)

    def test_added_unrecognized_parameters_array_entry_is_reported(self):
        new_spec = _clone(BASE_SPEC)
        new_spec["paths"]["/pets"]["get"]["parameters"].append({"name": "sort", "in": "query"})

        report = DiffEngine().diff(BASE_SPEC, new_spec)

        assert not report.is_breaking
        assert any(c.change_type == "iterable_item_added" for c in report.non_breaking)


class TestValuesChangedForNonTypeKeys:
    def test_minlength_change_inside_response_schema_is_breaking(self):
        new_spec = _clone(BASE_SPEC)
        schema = new_spec["paths"]["/pets"]["get"]["responses"]["200"]["content"][
            "application/json"
        ]["schema"]
        schema["properties"]["name"]["minLength"] = 5

        report = DiffEngine().diff(BASE_SPEC, new_spec)

        assert report.is_breaking
        change = next(c for c in report.breaking if c.change_type == "value_changed")
        assert "response schema" in change.description

    def test_description_change_outside_request_response_is_non_breaking(self):
        new_spec = _clone(BASE_SPEC)
        new_spec["info"]["description"] = "new description"

        report = DiffEngine().diff(BASE_SPEC, new_spec)

        assert not report.is_breaking
        assert any(c.change_type == "value_changed" for c in report.non_breaking)
