"""Consumer contract: HealthSaaSApp's expectations of DummyJSON's product endpoints."""

from __future__ import annotations

import httpx
import pytest
from pact import match

from tests.contract.pact.consumer.patterns import JSON_CONTENT_TYPE

pytestmark = pytest.mark.contract


def _json_content_type_header():
    return match.regex("application/json", regex=JSON_CONTENT_TYPE)


# Full nested product shape - `reviews`/`tags`/`images` demonstrate
# `match.each_like()` nested inside the outer `match.each_like()`, and
# `dimensions`/`meta` are plain nested objects (no matcher wrapper needed
# since their fields are all scalars already wrapped individually).
_DEEP_PRODUCT_SHAPE = {
    "id": match.integer(1),
    "title": match.string("iPhone 9"),
    "description": match.string("An apple mobile which is nothing like apple"),
    "category": match.string("smartphones"),
    "price": match.decimal(549.0),
    "discountPercentage": match.like(12.96),
    "rating": match.decimal(4.69),
    "stock": match.integer(94),
    "tags": match.each_like("smartphone"),
    "sku": match.string("RCH45Q1A"),
    "weight": match.integer(2),
    "dimensions": {
        "width": match.decimal(6.62),
        "height": match.decimal(10.01),
        "depth": match.decimal(6.65),
    },
    "warrantyInformation": match.string("1 month warranty"),
    "shippingInformation": match.string("Ships in 1 month"),
    "availabilityStatus": match.string("Low Stock"),
    "reviews": match.each_like(
        {
            "rating": match.integer(5),
            "comment": match.string("Great product!"),
            "date": match.string("2024-05-23T08:56:21.618Z"),
            "reviewerName": match.string("John Doe"),
            "reviewerEmail": match.string("john.doe@x.dummyjson.com"),
        }
    ),
    "returnPolicy": match.string("30 days return policy"),
    "minimumOrderQuantity": match.integer(1),
    "meta": {
        "createdAt": match.string("2024-05-23T08:56:21.618Z"),
        "updatedAt": match.string("2024-05-23T08:56:21.618Z"),
        "barcode": match.string("2517819903837"),
        "qrCode": match.string("https://assets.dummyjson.com/public/qr-code.png"),
    },
    "images": match.each_like("https://cdn.dummyjson.com/products/images/smartphones/1.png"),
    "thumbnail": match.string(
        "https://cdn.dummyjson.com/products/images/smartphones/thumbnail.png"
    ),
}


class TestListProductsContract:
    def test_list_products(self, pact):
        expected = {
            "products": match.each_like(_DEEP_PRODUCT_SHAPE),
            "total": match.integer(100),
            "skip": match.integer(0),
            "limit": match.integer(30),
        }
        (
            pact.upon_receiving("a request for the product list")
            .given("products exist")
            .with_request("GET", "/products")
            .will_respond_with(200)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.get(f"{srv.url}/products")
            assert response.status_code == 200
            assert "products" in response.json()

    def test_list_products_with_pagination(self, pact):
        """Pact's `query` matcher is always string-typed, even though the
        calling code passes numeric params - HTTP query strings are text."""
        product_shape = {
            "id": match.integer(11),
            "title": match.string("Product Name"),
            "price": match.decimal(99.99),
            "rating": match.decimal(4.5),
            "thumbnail": match.string("https://cdn.dummyjson.com/products/images/1/thumbnail.png"),
        }
        expected = {
            "products": match.each_like(product_shape),
            "total": match.integer(194),
            "skip": match.integer(10),
            "limit": match.integer(10),
        }
        (
            pact.upon_receiving("a request for products with pagination")
            .given("products exist")
            .with_request("GET", "/products")
            .with_query_parameters({"limit": "10", "skip": "10"})
            .will_respond_with(200)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.get(f"{srv.url}/products", params={"limit": 10, "skip": 10})
            assert response.status_code == 200
            body = response.json()
            assert body["skip"] == 10
            assert body["limit"] == 10


class TestGetProductContract:
    def test_get_product_by_id(self, pact):
        expected = {
            "id": match.integer(1),
            "title": match.string("iPhone 9"),
            "price": match.decimal(549.0),
        }
        (
            pact.upon_receiving("a request for product 1")
            .given("a product with id 1 exists")
            .with_request("GET", "/products/1")
            .will_respond_with(200)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.get(f"{srv.url}/products/1")
            assert response.status_code == 200

    def test_get_nonexistent_product(self, pact):
        (
            pact.upon_receiving("a request for a product that doesn't exist")
            .given("no product with id 99999 exists")
            .with_request("GET", "/products/99999")
            .will_respond_with(404)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(
                {"message": match.like("Product with id '99999' not found")},
                content_type="application/json",
            )
        )

        with pact.serve() as srv:
            response = httpx.get(f"{srv.url}/products/99999")
            assert response.status_code == 404


class TestAddProductContract:
    def test_add_product(self, pact):
        request_body = {"title": match.string("New Product"), "price": match.decimal(19.99)}
        expected = {
            "id": match.integer(195),
            "title": match.string("New Product"),
            "price": match.decimal(19.99),
        }
        (
            pact.upon_receiving("a request to add a product")
            .given("product creation is enabled")
            .with_request("POST", "/products/add")
            .with_body(request_body, content_type="application/json")
            .will_respond_with(201)
            .with_header("Content-Type", _json_content_type_header(), part="Response")
            .with_body(expected, content_type="application/json")
        )

        with pact.serve() as srv:
            response = httpx.post(
                f"{srv.url}/products/add", json={"title": "New Product", "price": 19.99}
            )
            assert response.status_code == 201
