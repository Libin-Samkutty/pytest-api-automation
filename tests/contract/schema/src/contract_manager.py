from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml
from prance import ResolvingParser

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}


class ContractManager:
    """Loads and resolves versioned OpenAPI contracts from `contracts/<api>/<version>.yaml`."""

    def __init__(self, contracts_dir: str | Path = "contracts") -> None:
        self.contracts_dir = Path(contracts_dir)

    def load_spec(self, api_name: str, version: str) -> dict[str, Any]:
        """Loads the spec with all `$ref`s fully resolved (via prance)."""
        parser = ResolvingParser(str(self._spec_path(api_name, version)), strict=False)
        return parser.specification

    def load_spec_raw(self, api_name: str, version: str) -> dict[str, Any]:
        """Loads the spec as-authored, without resolving `$ref`s."""
        with open(self._spec_path(api_name, version), encoding="utf-8") as f:
            return yaml.safe_load(f)

    def list_versions(self, api_name: str) -> list[str]:
        directory = self.contracts_dir / api_name
        versions = [p.stem for p in directory.glob("*.yaml")] + [
            p.stem for p in directory.glob("*.yml")
        ]
        return sorted(set(versions), key=self._semver_key)

    def get_latest_version(self, api_name: str) -> str | None:
        versions = self.list_versions(api_name)
        return versions[-1] if versions else None

    def get_previous_version(self, api_name: str, current: str) -> str | None:
        versions = self.list_versions(api_name)
        if current not in versions:
            return None
        index = versions.index(current)
        return versions[index - 1] if index > 0 else None

    def list_endpoints(self, spec: dict[str, Any]) -> list[tuple[str, str]]:
        return [
            (method.upper(), path)
            for path, methods in spec.get("paths", {}).items()
            for method in methods
            if method.lower() in _HTTP_METHODS
        ]

    def list_response_codes(self, spec: dict[str, Any], path: str, method: str) -> list[str]:
        return list(spec["paths"][path][method.lower()].get("responses", {}))

    def get_schema_component(self, spec: dict[str, Any], component_name: str) -> dict[str, Any]:
        """Look up a named schema component, supporting both OpenAPI 3.x
        (`components.schemas`) and Swagger 2.x (`definitions`)."""
        schemas = spec.get("components", {}).get("schemas", {})
        if component_name in schemas:
            return schemas[component_name]
        definitions = spec.get("definitions", {})
        if component_name in definitions:
            return definitions[component_name]
        available = list(schemas.keys()) + list(definitions.keys())
        raise KeyError(f"Schema '{component_name}' not found. Available: {available}")

    def _spec_path(self, api_name: str, version: str) -> Path:
        base = self.contracts_dir / api_name
        for ext in (".yaml", ".yml", ".json"):
            candidate = base / f"{version}{ext}"
            if candidate.exists():
                return candidate
        raise FileNotFoundError(
            f"no contract found for '{api_name}' version '{version}' under {base}"
        )

    @staticmethod
    def _semver_key(version: str) -> tuple[int, ...]:
        return tuple(int(part) for part in re.findall(r"\d+", version))
