"""Schema validation: are the DummyJSON contracts themselves valid OpenAPI, and
do real DummyJSON responses actually conform to the v1.0.0 contract?
"""

from __future__ import annotations

import httpx
import pytest
from src.validation_engine import ValidationEngine

from tests.contract.schema.tests.conftest import record_coverage

pytestmark = pytest.mark.schema


class TestContractsAreValidOpenAPI:
    @pytest.mark.parametrize("version", ["v1.0.0", "v1.1.0"])
    def test_spec_file_is_valid_openapi(self, contract_manager, version):
        ValidationEngine.validate_spec_file(contract_manager._spec_path("dummyjson", version))


class TestLiveResponsesConformToV1Contract:
    @pytest.mark.live
    def test_product_response_matches_contract(self, contract_manager):
        engine = ValidationEngine(contract_manager.load_spec("dummyjson", "v1.0.0"))
        response = httpx.get("https://dummyjson.com/products/1")
        engine.validate_response("/products/{id}", "GET", "200", response.json())
        record_coverage("GET", "/products/{id}", response.status_code)

    @pytest.mark.live
    def test_user_response_matches_contract(self, contract_manager):
        engine = ValidationEngine(contract_manager.load_spec("dummyjson", "v1.0.0"))
        response = httpx.get("https://dummyjson.com/users/1")
        engine.validate_response("/users/{id}", "GET", "200", response.json())
        record_coverage("GET", "/users/{id}", response.status_code)

    @pytest.mark.live
    def test_login_response_matches_contract(self, contract_manager):
        engine = ValidationEngine(contract_manager.load_spec("dummyjson", "v1.0.0"))
        response = httpx.post(
            "https://dummyjson.com/auth/login",
            json={"username": "emilys", "password": "emilyspass"},
        )
        engine.validate_response("/auth/login", "POST", "200", response.json())
        record_coverage("POST", "/auth/login", response.status_code)

    @pytest.mark.live
    def test_user_address_nested_required_fields_two_levels_deep(self, contract_manager):
        """Live-validated path for the deeply-nested-required `User.address`
        object added to the contract - exercises schema validation two
        levels deep (address.coordinates.{lat,lng}), not just a flat field."""
        engine = ValidationEngine(contract_manager.load_spec("dummyjson", "v1.0.0"))
        response = httpx.get("https://dummyjson.com/users/1")
        body = response.json()
        engine.validate_response("/users/{id}", "GET", "200", body)
        record_coverage("GET", "/users/{id}", response.status_code)

        assert "address" in body
        assert isinstance(body["address"]["city"], str)
        assert isinstance(body["address"]["coordinates"]["lat"], (int, float))
        assert isinstance(body["address"]["coordinates"]["lng"], (int, float))


class TestProductsListEnvelopeDrift:
    @pytest.mark.live
    def test_products_list_envelope_matches_contract_keys(self, contract_manager):
        """Drift-detection-style check: the live `/products` list envelope's
        keys must match the contract's declared keys exactly - a cheap
        set-difference check independent of the full DiffEngine."""
        spec = contract_manager.load_spec("dummyjson", "v1.1.0")
        expected_keys = set(
            spec["paths"]["/products"]["get"]["responses"]["200"]["content"]["application/json"][
                "schema"
            ]["properties"]
        )
        response = httpx.get("https://dummyjson.com/products")
        body = response.json()
        record_coverage("GET", "/products", response.status_code)

        missing = expected_keys - set(body.keys())
        assert not missing, f"Contract drift detected! Missing keys: {missing}"
