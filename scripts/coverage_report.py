#!/usr/bin/env python3
"""Endpoint/response-code coverage report for the OpenAPI contract-schema
test suite - how much of a contract's declared surface did the test run
actually exercise, tracked via `record_coverage()` calls
(tests/contract/schema/tests/conftest.py) into `coverage_data.json`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

_HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options"}


def extract_endpoints(spec: dict[str, Any]) -> list[dict[str, Any]]:
    endpoints = []
    for path, methods in spec.get("paths", {}).items():
        for method, operation in methods.items():
            if method.lower() not in _HTTP_METHODS:
                continue
            endpoints.append(
                {
                    "path": path,
                    "method": method.upper(),
                    "operation_id": operation.get("operationId"),
                    "summary": operation.get("summary"),
                    "response_codes": list(operation.get("responses", {})),
                }
            )
    return endpoints


def calculate_coverage(
    endpoints: list[dict[str, Any]], covered: list[dict[str, Any]]
) -> dict[str, Any]:
    covered_pairs = {(c["method"].upper(), c["path"]) for c in covered}
    covered_response_pairs = {
        (c["method"].upper(), c["path"], c["status_code"]) for c in covered
    }

    total_endpoints = len(endpoints)
    covered_endpoints = sum(1 for e in endpoints if (e["method"], e["path"]) in covered_pairs)

    total_response_codes = sum(len(e["response_codes"]) for e in endpoints)
    covered_response_codes = sum(
        1
        for e in endpoints
        for code in e["response_codes"]
        if (e["method"], e["path"], str(code)) in covered_response_pairs
    )

    uncovered_endpoints = [
        f"{e['method']} {e['path']}"
        for e in endpoints
        if (e["method"], e["path"]) not in covered_pairs
    ]
    uncovered_responses = [
        f"{e['method']} {e['path']} -> {code}"
        for e in endpoints
        for code in e["response_codes"]
        if (e["method"], e["path"], str(code)) not in covered_response_pairs
    ]

    endpoint_coverage_pct = (covered_endpoints / total_endpoints * 100) if total_endpoints else 0.0
    return {
        "total_endpoints": total_endpoints,
        "covered_endpoints": covered_endpoints,
        "endpoint_coverage_pct": endpoint_coverage_pct,
        "total_response_codes": total_response_codes,
        "covered_response_codes": covered_response_codes,
        "response_coverage_pct": (
            (covered_response_codes / total_response_codes * 100) if total_response_codes else 0.0
        ),
        "uncovered_endpoints": uncovered_endpoints,
        "uncovered_responses": uncovered_responses,
    }


def _grade(pct: float) -> str:
    if pct >= 80:
        return "GOOD"
    if pct >= 50:
        return "MODERATE"
    return "LOW"


def print_report(coverage: dict[str, Any]) -> None:
    ep_pct = coverage["endpoint_coverage_pct"]
    resp_pct = coverage["response_coverage_pct"]
    print(
        f"Endpoint coverage:      {coverage['covered_endpoints']}/{coverage['total_endpoints']} "
        f"({ep_pct:.1f}%) - {_grade(ep_pct)}"
    )
    print(
        f"Response-code coverage: {coverage['covered_response_codes']}/"
        f"{coverage['total_response_codes']} ({resp_pct:.1f}%) - {_grade(resp_pct)}"
    )
    if coverage["uncovered_endpoints"]:
        print("\nUncovered endpoints:")
        for endpoint in coverage["uncovered_endpoints"]:
            print(f"  - {endpoint}")
    if coverage["uncovered_responses"]:
        print("\nUncovered response codes:")
        for response in coverage["uncovered_responses"]:
            print(f"  - {response}")


def auto_discover_coverage(spec: dict[str, Any], tests_dir: Path) -> list[dict[str, Any]]:
    """Alternative to manual `record_coverage()` calls: scans test file
    contents for literal path-string occurrences (normalizing `{param}`
    braces away) to guess which endpoints are likely covered."""
    discovered = []
    test_sources = {
        str(path): path.read_text(encoding="utf-8") for path in tests_dir.rglob("test_*.py")
    }
    for path, methods in spec.get("paths", {}).items():
        normalized_path = path.split("{")[0].rstrip("/")
        for method in methods:
            if method.lower() not in _HTTP_METHODS:
                continue
            for source_file, content in test_sources.items():
                if normalized_path and normalized_path in content:
                    discovered.append(
                        {
                            "method": method.upper(),
                            "path": path,
                            "status_code": "200",
                            "source": source_file,
                        }
                    )
                    break
    return discovered


def main() -> None:
    parser = argparse.ArgumentParser(description="Endpoint/response-code coverage report")
    parser.add_argument("--spec", required=True, help="Path to the OpenAPI contract YAML file")
    parser.add_argument(
        "--results", help="Path to coverage_data.json produced by record_coverage()"
    )
    parser.add_argument(
        "--auto-discover", action="store_true", help="Guess coverage by scanning test file sources"
    )
    parser.add_argument("--output", help="Save the coverage report as JSON to this path")
    args = parser.parse_args()

    with open(args.spec, encoding="utf-8") as f:
        spec = yaml.safe_load(f)

    endpoints = extract_endpoints(spec)

    if args.auto_discover:
        covered = auto_discover_coverage(spec, Path("tests"))
    elif args.results:
        with open(args.results, encoding="utf-8") as f:
            covered = json.load(f)
    else:
        print("ERROR: pass either --results or --auto-discover", file=sys.stderr)
        sys.exit(2)

    coverage = calculate_coverage(endpoints, covered)
    print_report(coverage)

    if args.output:
        Path(args.output).write_text(json.dumps(coverage, indent=2), encoding="utf-8")

    if coverage["endpoint_coverage_pct"] < 20:
        print("\nEndpoint coverage below 20% - failing.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
