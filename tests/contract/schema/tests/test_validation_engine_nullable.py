"""`nullable: true` fields exercised through the actual response-validation
path (`ValidationEngine.validate_response`), not just unit-testing the
private `_openapi_schema_to_jsonschema` normalization method directly.
Synthetic spec, since neither DummyJSON's contract nor its live responses
happen to contain a naturally-nullable field to exercise this against.
"""

from __future__ import annotations

import pytest
from src.validation_engine import ValidationEngine

pytestmark = pytest.mark.schema

NULLABLE_SPEC = {
    "openapi": "3.0.3",
    "paths": {
        "/widgets/{id}": {
            "get": {
                "responses": {
                    "200": {
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["id", "notes"],
                                    "properties": {
                                        "id": {"type": "integer"},
                                        "notes": {"type": "string", "nullable": True},
                                    },
                                }
                            }
                        }
                    }
                }
            }
        }
    },
}


class TestNullableFieldValidation:
    def test_accepts_null_for_nullable_field(self):
        engine = ValidationEngine(NULLABLE_SPEC)
        engine.validate_response("/widgets/{id}", "GET", "200", {"id": 1, "notes": None})

    def test_accepts_string_for_nullable_field(self):
        engine = ValidationEngine(NULLABLE_SPEC)
        engine.validate_response("/widgets/{id}", "GET", "200", {"id": 1, "notes": "hello"})

    def test_rejects_null_for_non_nullable_field(self):
        engine = ValidationEngine(NULLABLE_SPEC)
        with pytest.raises(Exception):  # noqa: B017 - jsonschema.ValidationError
            engine.validate_response("/widgets/{id}", "GET", "200", {"id": None, "notes": None})
