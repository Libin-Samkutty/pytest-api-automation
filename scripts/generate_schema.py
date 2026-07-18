#!/usr/bin/env python3
"""CLI: bootstrap an OpenAPI/JSON-Schema contract from a live URL's JSON
response in one command, wrapping the genson-based inference already in
tests/contract/schema/src/schema_generator.py::infer_schema.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

import httpx
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.contract.schema.src.schema_generator import infer_schema  # noqa: E402


def fetch_response(url: str) -> object:
    try:
        response = httpx.get(url, timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        print(f"ERROR: Failed to fetch {url}: {exc}", file=sys.stderr)
        sys.exit(1)
    try:
        return response.json()
    except json.JSONDecodeError:
        print(f"ERROR: Response from {url} is not valid JSON", file=sys.stderr)
        sys.exit(1)


def schema_to_openapi(schema: dict, url: str, title: str = "Auto-Generated API Spec") -> dict:
    parsed = urlparse(url)
    path = parsed.path or "/"
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    path_parts = [p for p in path.strip("/").split("/") if p]
    schema_name = "".join(p.capitalize() for p in path_parts) if path_parts else "Root"
    return {
        "openapi": "3.0.3",
        "info": {"title": title, "version": "1.0.0", "description": f"Auto-generated from {url}"},
        "servers": [{"url": base_url}],
        "paths": {
            path: {
                "get": {
                    "operationId": f"get{schema_name}",
                    "summary": f"Get {schema_name}",
                    "responses": {
                        "200": {
                            "description": "Successful response",
                            "content": {"application/json": {"schema": schema}},
                        }
                    },
                }
            }
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Auto-generate an OpenAPI/JSON Schema contract from a live URL"
    )
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--title", default="Auto-Generated API Spec")
    parser.add_argument(
        "--raw-schema",
        action="store_true",
        help="Save the raw JSON Schema instead of an OpenAPI wrapper",
    )
    args = parser.parse_args()

    body = fetch_response(args.url)
    schema = infer_schema(body)
    document = schema if args.raw_schema else schema_to_openapi(schema, args.url, args.title)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        if output_path.suffix in (".yaml", ".yml"):
            yaml.dump(document, f, default_flow_style=False, sort_keys=False)
        else:
            json.dump(document, f, indent=2)

    print(f"Schema saved to {args.output}")


if __name__ == "__main__":
    main()
