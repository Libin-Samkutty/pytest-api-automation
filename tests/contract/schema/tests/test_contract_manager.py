"""ContractManager.get_schema_component - dual OpenAPI 3.x / Swagger 2.x
schema lookup, ported from contract-testing-playwright's
`tests/conftest.py::get_schema_component()`.
"""

from __future__ import annotations

import pytest
from src.contract_manager import ContractManager

OPENAPI_3_SPEC = {
    "openapi": "3.0.3",
    "components": {
        "schemas": {"Pet": {"type": "object", "properties": {"name": {"type": "string"}}}}
    },
}

SWAGGER_2_SPEC = {
    "swagger": "2.0",
    "definitions": {"Pet": {"type": "object", "properties": {"name": {"type": "string"}}}},
}


class TestGetSchemaComponent:
    def test_finds_schema_in_openapi3_components(self):
        manager = ContractManager()
        schema = manager.get_schema_component(OPENAPI_3_SPEC, "Pet")
        assert schema["type"] == "object"

    def test_finds_schema_in_swagger2_definitions(self):
        manager = ContractManager()
        schema = manager.get_schema_component(SWAGGER_2_SPEC, "Pet")
        assert schema["type"] == "object"

    def test_raises_keyerror_listing_available_schemas(self):
        manager = ContractManager()
        with pytest.raises(KeyError, match="Pet"):
            manager.get_schema_component(OPENAPI_3_SPEC, "Nonexistent")
