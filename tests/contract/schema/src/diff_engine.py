"""OpenAPI schema-drift / breaking-change detection.

Diffs two *resolved* OpenAPI spec dicts (see `ContractManager.load_spec`, which
resolves `$ref`s via prance before this ever sees them) and classifies each
structural difference as breaking or non-breaking:

- endpoint/method removed -> BREAKING
- response schema field removed -> BREAKING (a consumer parsing that field breaks)
- request schema field removed -> NON_BREAKING (the server accepts less, i.e. is
  more permissive - existing consumers who still send it are unaffected)
- new endpoint/method, new optional field -> NON_BREAKING
- new required *request* field -> BREAKING (existing consumers don't send it)
- a field's type changed anywhere -> BREAKING
- an enum value removed -> BREAKING; enum value added -> NON_BREAKING
- a required field made optional -> NON_BREAKING (loosening a constraint)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from deepdiff import DeepDiff

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "options", "head"}
_PATH_KEY_RE = re.compile(r"\['([^']*)'\]|\[(\d+)\]")


class ChangeCategory(StrEnum):
    BREAKING = "breaking"
    NON_BREAKING = "non-breaking"


@dataclass
class SchemaChange:
    category: ChangeCategory
    change_type: str
    path: str
    description: str
    old_value: Any = None
    new_value: Any = None


@dataclass
class DiffReport:
    breaking: list[SchemaChange] = field(default_factory=list)
    non_breaking: list[SchemaChange] = field(default_factory=list)

    @property
    def score(self) -> int:
        """100, minus 15 per breaking change, floored at 0."""
        return max(0, 100 - len(self.breaking) * 15)

    @property
    def is_breaking(self) -> bool:
        return len(self.breaking) > 0

    @property
    def should_fail_pipeline(self) -> bool:
        """Three or more breaking changes is treated as too risky to auto-pass."""
        return len(self.breaking) >= 3

    def summary(self) -> str:
        lines = [
            f"Schema diff: {len(self.breaking)} breaking, {len(self.non_breaking)} "
            f"non-breaking (score {self.score}/100)"
        ]
        for change in self.breaking:
            lines.append(f"  [BREAKING] {change.change_type}: {change.description} ({change.path})")
        for change in self.non_breaking:
            lines.append(
                f"  [non-breaking] {change.change_type}: {change.description} ({change.path})"
            )
        return "\n".join(lines)


def _parse_path(path_str: str) -> list[str | int]:
    keys: list[str | int] = []
    for match in _PATH_KEY_RE.finditer(path_str):
        if match.group(1) is not None:
            keys.append(match.group(1))
        else:
            keys.append(int(match.group(2)))
    return keys


def _context(keys: list[str | int]) -> str:
    if "requestBody" in keys:
        return "request"
    if "responses" in keys:
        return "response"
    return "unknown"


def _is_endpoint_level(keys: list[str | int]) -> bool:
    return len(keys) == 2 and keys[0] == "paths"


def _is_method_level(keys: list[str | int]) -> bool:
    return len(keys) == 3 and keys[0] == "paths" and keys[2] in _HTTP_METHODS


def _human_path(keys: list[str | int]) -> str:
    return " -> ".join(str(k) for k in keys)


class DiffEngine:
    def diff(self, old_spec: dict, new_spec: dict) -> DiffReport:
        """Diffs two specs, assuming `$ref`s are already resolved (e.g. via
        `ContractManager.load_spec`). `components` is dropped before diffing:
        once refs are resolved, every schema under `components` is also
        inlined under the `paths` that use it, so diffing both would count
        the same real-world change twice.
        """
        old_paths_only = {k: v for k, v in old_spec.items() if k != "components"}
        new_paths_only = {k: v for k, v in new_spec.items() if k != "components"}
        delta = DeepDiff(old_paths_only, new_paths_only, ignore_order=True, verbose_level=2)
        report = DiffReport()

        removed_properties: set[tuple[tuple, str]] = set()

        for path_str, value in delta.get("dictionary_item_removed", {}).items():
            keys = _parse_path(path_str)

            if len(keys) >= 2 and keys[-2] == "properties":
                field_name = keys[-1]
                removed_properties.add((tuple(keys[:-2]), field_name))
                context = _context(keys)
                category = (
                    ChangeCategory.NON_BREAKING if context == "request" else ChangeCategory.BREAKING
                )
                is_non_breaking = category == ChangeCategory.NON_BREAKING
                bucket = report.non_breaking if is_non_breaking else report.breaking
                bucket.append(
                    SchemaChange(
                        category=category,
                        change_type=f"{context}_field_removed",
                        path=path_str,
                        description=f"Field '{field_name}' removed from {context} schema",
                        old_value=value,
                    )
                )
            elif _is_endpoint_level(keys):
                report.breaking.append(
                    SchemaChange(
                        category=ChangeCategory.BREAKING,
                        change_type="endpoint_removed",
                        path=path_str,
                        description=f"Endpoint '{keys[1]}' removed",
                        old_value=value,
                    )
                )
            elif _is_method_level(keys):
                report.breaking.append(
                    SchemaChange(
                        category=ChangeCategory.BREAKING,
                        change_type="method_removed",
                        path=path_str,
                        description=f"Method '{str(keys[2]).upper()} {keys[1]}' removed",
                        old_value=value,
                    )
                )
            else:
                # Unmatched removal (e.g. a top-level `info` key, an
                # unrecognized nested structure) defaults to breaking - safer
                # to over-report than to silently drop it from the diff.
                report.breaking.append(
                    SchemaChange(
                        category=ChangeCategory.BREAKING,
                        change_type="field_removed",
                        path=path_str,
                        description=f"Removed: {_human_path(keys)}",
                        old_value=value,
                    )
                )

        for path_str, value in delta.get("dictionary_item_added", {}).items():
            keys = _parse_path(path_str)

            if _is_endpoint_level(keys):
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="endpoint_added",
                        path=path_str,
                        description=f"Endpoint '{keys[1]}' added",
                        new_value=value,
                    )
                )
            elif _is_method_level(keys):
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="method_added",
                        path=path_str,
                        description=f"Method '{str(keys[2]).upper()} {keys[1]}' added",
                        new_value=value,
                    )
                )
            elif len(keys) >= 2 and keys[-2] == "properties":
                context = _context(keys)
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="field_added",
                        path=path_str,
                        description=f"Field '{keys[-1]}' added to {context} schema",
                        new_value=value,
                    )
                )
            else:
                # Unmatched addition (e.g. a new top-level `info` sub-key)
                # defaults to non-breaking, mirroring the removal fallback's
                # symmetric default-to-safe stance.
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="field_added",
                        path=path_str,
                        description=f"Added: {_human_path(keys)}",
                        new_value=value,
                    )
                )

        for path_str, value in delta.get("iterable_item_removed", {}).items():
            keys = _parse_path(path_str)

            if len(keys) >= 2 and keys[-2] == "required":
                schema_path = tuple(keys[:-2])
                if (schema_path, value) in removed_properties:
                    continue  # already counted as a field removal above
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="required_field_made_optional",
                        path=path_str,
                        description=f"Field '{value}' is no longer required",
                        old_value=value,
                    )
                )
            elif len(keys) >= 2 and keys[-2] == "enum":
                report.breaking.append(
                    SchemaChange(
                        category=ChangeCategory.BREAKING,
                        change_type="enum_value_removed",
                        path=path_str,
                        description=f"Enum value '{value}' removed",
                        old_value=value,
                    )
                )
            else:
                # Unmatched iterable removal (e.g. a `parameters` array entry
                # that isn't a `required`/`enum` list) defaults to breaking.
                report.breaking.append(
                    SchemaChange(
                        category=ChangeCategory.BREAKING,
                        change_type="iterable_item_removed",
                        path=path_str,
                        description=f"Item removed: {_human_path(keys)}",
                        old_value=value,
                    )
                )

        for path_str, value in delta.get("iterable_item_added", {}).items():
            keys = _parse_path(path_str)

            if len(keys) >= 2 and keys[-2] == "required":
                context = _context(keys)
                category = (
                    ChangeCategory.BREAKING if context == "request" else ChangeCategory.NON_BREAKING
                )
                bucket = (
                    report.breaking if category == ChangeCategory.BREAKING else report.non_breaking
                )
                bucket.append(
                    SchemaChange(
                        category=category,
                        change_type="new_required_field",
                        path=path_str,
                        description=f"Field '{value}' is now required in {context} schema",
                        new_value=value,
                    )
                )
            elif len(keys) >= 2 and keys[-2] == "enum":
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="enum_value_added",
                        path=path_str,
                        description=f"Enum value '{value}' added",
                        new_value=value,
                    )
                )
            else:
                # Unmatched iterable addition defaults to non-breaking.
                report.non_breaking.append(
                    SchemaChange(
                        category=ChangeCategory.NON_BREAKING,
                        change_type="iterable_item_added",
                        path=path_str,
                        description=f"Item added: {_human_path(keys)}",
                        new_value=value,
                    )
                )

        for path_str, change in delta.get("type_changes", {}).items():
            report.breaking.append(
                SchemaChange(
                    category=ChangeCategory.BREAKING,
                    change_type="type_changed",
                    path=path_str,
                    description=(
                        f"Type changed from {change.get('old_type')} to {change.get('new_type')}"
                    ),
                    old_value=change.get("old_value"),
                    new_value=change.get("new_value"),
                )
            )

        for path_str, change in delta.get("values_changed", {}).items():
            keys = _parse_path(path_str)
            if keys and keys[-1] == "type":
                report.breaking.append(
                    SchemaChange(
                        category=ChangeCategory.BREAKING,
                        change_type="type_changed",
                        path=path_str,
                        description=(
                            f"Type changed from '{change['old_value']}' to '{change['new_value']}'"
                        ),
                        old_value=change["old_value"],
                        new_value=change["new_value"],
                    )
                )
            else:
                # A non-"type" key change (format/pattern/minLength/etc.)
                # inside a request/response schema tightens or alters the
                # contract -> breaking; anywhere else (e.g. a `description`
                # field) -> non-breaking.
                context = _context(keys)
                key_name = keys[-1] if keys else path_str
                category = (
                    ChangeCategory.BREAKING
                    if context in ("request", "response")
                    else ChangeCategory.NON_BREAKING
                )
                bucket = (
                    report.breaking if category == ChangeCategory.BREAKING else report.non_breaking
                )
                suffix = f" in {context} schema" if context != "unknown" else ""
                bucket.append(
                    SchemaChange(
                        category=category,
                        change_type="value_changed",
                        path=path_str,
                        description=f"Value changed at key '{key_name}'{suffix}",
                        old_value=change.get("old_value"),
                        new_value=change.get("new_value"),
                    )
                )

        return report
