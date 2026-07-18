from __future__ import annotations

from pathlib import Path
from typing import Any

import jsonschema
import yaml
from openapi_spec_validator import validate as validate_openapi_spec
from prance import ResolvingParser

from .contract_manager import ContractManager

_STRIPPED_KEYS = {"discriminator", "readOnly", "writeOnly", "xml", "externalDocs", "example"}


class ValidationEngine:
    """Validates real response bodies against an OpenAPI spec's response schemas."""

    def __init__(self, spec: dict[str, Any]) -> None:
        self.spec = spec

    @classmethod
    def from_file(cls, path: str | Path) -> ValidationEngine:
        parser = ResolvingParser(str(path), strict=False)
        return cls(parser.specification)

    @classmethod
    def from_contract(
        cls, api_name: str, version: str, contracts_dir: str | Path = "contracts"
    ) -> ValidationEngine:
        return cls(ContractManager(contracts_dir).load_spec(api_name, version))

    def get_response_schema(self, path: str, method: str, status_code: str | int) -> dict[str, Any]:
        responses = self.spec["paths"][path][method.lower()]["responses"]
        response = responses.get(str(status_code)) or responses.get("default")
        if response is None:
            raise KeyError(f"no '{status_code}' response defined for {method.upper()} {path}")
        return response["content"]["application/json"]["schema"]

    def validate_response(self, path: str, method: str, status_code: str | int, body: Any) -> None:
        schema = self._openapi_schema_to_jsonschema(
            self.get_response_schema(path, method, status_code)
        )
        jsonschema.validate(instance=body, schema=schema)

    def _openapi_schema_to_jsonschema(self, schema: Any) -> Any:
        if not isinstance(schema, dict):
            return schema

        result = {k: v for k, v in schema.items() if k not in _STRIPPED_KEYS}

        if result.pop("nullable", False) and "type" in result:
            result["type"] = [result["type"], "null"]

        if "properties" in result:
            result["properties"] = {
                key: self._openapi_schema_to_jsonschema(value)
                for key, value in result["properties"].items()
            }
        if "items" in result:
            result["items"] = self._openapi_schema_to_jsonschema(result["items"])
        for key in ("allOf", "anyOf", "oneOf"):
            if key in result:
                result[key] = [self._openapi_schema_to_jsonschema(s) for s in result[key]]
        if isinstance(result.get("additionalProperties"), dict):
            result["additionalProperties"] = self._openapi_schema_to_jsonschema(
                result["additionalProperties"]
            )
        return result

    @staticmethod
    def validate_spec_file(path: str | Path) -> None:
        with open(path, encoding="utf-8") as f:
            spec = yaml.safe_load(f)
        validate_openapi_spec(spec)
