from __future__ import annotations

from decimal import Decimal

import pytest

from myapp.models.product import Product

pytestmark = pytest.mark.unit


def _product(**overrides) -> Product:
    defaults = dict(name="Widget", price=Decimal("9.99"), sku="WID-1", category_id=1)
    defaults.update(overrides)
    return Product(**defaults)


def test_defaults():
    product = _product()
    assert product.stock_quantity == 0
    assert product.is_active is True
    assert product.is_in_stock() is False


def test_negative_price_raises():
    with pytest.raises(ValueError, match="price"):
        _product(price=Decimal("-1"))


def test_empty_sku_raises():
    with pytest.raises(ValueError, match="sku"):
        _product(sku="")


def test_negative_stock_quantity_raises():
    with pytest.raises(ValueError, match="stock_quantity"):
        _product(stock_quantity=-1)


def test_add_stock_increases_quantity():
    product = _product(stock_quantity=5)
    product.add_stock(3)
    assert product.stock_quantity == 8
    assert product.is_in_stock() is True


def test_reduce_stock_decreases_quantity():
    product = _product(stock_quantity=5)
    product.reduce_stock(2)
    assert product.stock_quantity == 3


def test_reduce_stock_below_zero_raises():
    product = _product(stock_quantity=1)
    with pytest.raises(ValueError, match="insufficient stock"):
        product.reduce_stock(2)


@pytest.mark.parametrize("method_name", ["add_stock", "reduce_stock"])
def test_non_positive_quantity_raises(method_name):
    product = _product(stock_quantity=5)
    with pytest.raises(ValueError, match="positive"):
        getattr(product, method_name)(0)
