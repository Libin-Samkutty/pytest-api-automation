"""genson-based JSON Schema inference from real response bodies.

Useful for bootstrapping a first-draft schema from a live example before
hand-refining it into a full OpenAPI contract.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from genson import SchemaBuilder

_MAX_ARRAY_SAMPLE = 20


def infer_schema(response_body: Any) -> dict[str, Any]:
    builder = SchemaBuilder()
    if isinstance(response_body, list):
        for item in response_body[:_MAX_ARRAY_SAMPLE]:
            builder.add_object(item)
        return {"type": "array", "items": builder.to_schema()}
    builder.add_object(response_body)
    return builder.to_schema()


def infer_and_save(response_body: Any, output_path: str | Path) -> dict[str, Any]:
    schema = infer_schema(response_body)
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(schema, indent=2), encoding="utf-8")
    return schema
