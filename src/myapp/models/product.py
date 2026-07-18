from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal


@dataclass
class Category:
    name: str
    slug: str
    id: int | None = None
    description: str | None = None
    parent_id: int | None = None
    is_active: bool = True


@dataclass
class Product:
    name: str
    price: Decimal
    sku: str
    category_id: int
    description: str = ""
    stock_quantity: int = 0
    is_active: bool = True
    id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime | None = None

    def __post_init__(self) -> None:
        if self.price < 0:
            raise ValueError("price cannot be negative")
        if not self.sku:
            raise ValueError("sku is required")
        if self.stock_quantity < 0:
            raise ValueError("stock_quantity cannot be negative")

    def is_in_stock(self) -> bool:
        return self.stock_quantity > 0

    def reduce_stock(self, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        if quantity > self.stock_quantity:
            raise ValueError("insufficient stock")
        self.stock_quantity -= quantity
        self.updated_at = datetime.now(UTC)

    def add_stock(self, quantity: int) -> None:
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.stock_quantity += quantity
        self.updated_at = datetime.now(UTC)
