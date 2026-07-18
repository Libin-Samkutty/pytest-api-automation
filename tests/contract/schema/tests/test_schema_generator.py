"""Smoke test for `infer_schema()` + `scripts/generate_schema.py::schema_to_openapi`
so the schema-generator CLI stops being dead code (it previously had no test
exercising it at all, per PENDING-API-AUTOMATION.md)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from src.schema_generator import infer_schema

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from scripts.generate_schema import schema_to_openapi  # noqa: E402

pytestmark = pytest.mark.schema


class TestInferSchema:
    def test_infers_object_schema_from_dict(self):
        schema = infer_schema({"id": 1, "title": "iPhone", "price": 549.0})
        assert schema["type"] == "object"
        assert schema["properties"]["id"]["type"] == "integer"
        assert schema["properties"]["title"]["type"] == "string"

    def test_infers_array_schema_from_list(self):
        schema = infer_schema([{"id": 1}, {"id": 2}])
        assert schema["type"] == "array"
        assert schema["items"]["properties"]["id"]["type"] == "integer"


class TestSchemaToOpenAPI:
    def test_wraps_inferred_schema_in_minimal_openapi_document(self):
        schema = infer_schema({"id": 1})
        document = schema_to_openapi(schema, "https://dummyjson.com/products/1")

        assert document["openapi"] == "3.0.3"
        assert document["servers"][0]["url"] == "https://dummyjson.com"
        assert "/products/1" in document["paths"]
        response_schema = document["paths"]["/products/1"]["get"]["responses"]["200"]["content"][
            "application/json"
        ]["schema"]
        assert response_schema == schema
