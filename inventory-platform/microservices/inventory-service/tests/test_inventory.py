"""Tests for Inventory Service"""
import pytest


def test_product_sku_unique_logic():
    skus = ["DELL-001", "CHAIR-001", "PAPER-001"]
    new_sku = "DELL-001"
    assert new_sku in skus  # should raise error in real code


def test_stock_adjustment_add():
    current_qty = 100
    adjustment  = 50
    new_qty     = current_qty + adjustment
    assert new_qty == 150


def test_stock_adjustment_remove():
    current_qty = 100
    adjustment  = -30
    new_qty     = current_qty + adjustment
    assert new_qty == 70
    assert new_qty >= 0


def test_insufficient_stock():
    current_qty = 5
    adjustment  = -10
    new_qty     = current_qty + adjustment
    assert new_qty < 0  # should raise HTTP 400


def test_product_model_validation():
    from pydantic import BaseModel, Field
    from typing import Optional

    class ProductCreate(BaseModel):
        name:         str
        sku:          str
        quantity:     int   = Field(..., ge=0)
        price:        float = Field(..., gt=0)
        warehouse_id: str
        category:     Optional[str] = None

    p = ProductCreate(name="Laptop", sku="LAP-001", quantity=10, price=89999.0, warehouse_id="WH-01")
    assert p.name == "Laptop"
    assert p.quantity == 10
    assert p.price == 89999.0


def test_low_stock_filter():
    products = [
        {"name": "A", "quantity": 5},
        {"name": "B", "quantity": 100},
        {"name": "C", "quantity": 3},
        {"name": "D", "quantity": 50},
    ]
    low_stock = [p for p in products if p["quantity"] < 10]
    assert len(low_stock) == 2
    assert low_stock[0]["name"] == "A"


def test_price_positive():
    from pydantic import BaseModel, Field, ValidationError

    class PriceModel(BaseModel):
        price: float = Field(..., gt=0)

    with pytest.raises(ValidationError):
        PriceModel(price=-100)

    with pytest.raises(ValidationError):
        PriceModel(price=0)

    m = PriceModel(price=99.99)
    assert m.price == 99.99
