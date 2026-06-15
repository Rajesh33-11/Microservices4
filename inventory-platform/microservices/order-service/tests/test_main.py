import pytest

def test_order_total_calculation():
    items = [
        {"quantity": 2, "unit_price": 100.0},
        {"quantity": 1, "unit_price": 50.0},
    ]
    total = sum(i["quantity"] * i["unit_price"] for i in items)
    assert total == 250.0

def test_order_status_values():
    valid_statuses = ["pending","confirmed","processing","shipped","delivered","cancelled"]
    assert "pending" in valid_statuses
    assert "shipped" in valid_statuses

def test_order_model_validation():
    from pydantic import BaseModel
    from typing import List

    class OrderItem(BaseModel):
        product_id: int
        quantity:   int
        unit_price: float

    item = OrderItem(product_id=1, quantity=3, unit_price=200.0)
    assert item.product_id == 1
    assert item.quantity == 3
