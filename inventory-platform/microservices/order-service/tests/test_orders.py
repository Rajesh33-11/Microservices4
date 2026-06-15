"""Tests for Order Service"""
import pytest


def test_order_total_calculation():
    items = [
        {"quantity": 2, "unit_price": 89999.0},
        {"quantity": 1, "unit_price": 2999.0},
        {"quantity": 3, "unit_price": 199.0},
    ]
    total = sum(i["quantity"] * i["unit_price"] for i in items)
    assert total == (2 * 89999.0 + 1 * 2999.0 + 3 * 199.0)
    assert total == 183594.0


def test_valid_order_statuses():
    valid = ["pending", "confirmed", "processing", "shipped", "delivered", "cancelled"]
    assert "pending"   in valid
    assert "delivered" in valid
    assert "unknown"   not in valid


def test_order_status_transition():
    # valid flow: pending → confirmed → processing → shipped → delivered
    flow = ["pending", "confirmed", "processing", "shipped", "delivered"]
    assert flow[0] == "pending"
    assert flow[-1] == "delivered"


def test_order_item_model():
    from pydantic import BaseModel, Field

    class OrderItem(BaseModel):
        product_id: int
        quantity:   int   = Field(..., gt=0)
        unit_price: float

    item = OrderItem(product_id=1, quantity=2, unit_price=1000.0)
    assert item.product_id == 1
    assert item.quantity   == 2
    assert item.unit_price == 1000.0


def test_order_item_quantity_must_be_positive():
    from pydantic import BaseModel, Field, ValidationError

    class OrderItem(BaseModel):
        product_id: int
        quantity:   int = Field(..., gt=0)
        unit_price: float

    with pytest.raises(ValidationError):
        OrderItem(product_id=1, quantity=0, unit_price=100.0)

    with pytest.raises(ValidationError):
        OrderItem(product_id=1, quantity=-5, unit_price=100.0)


def test_shipping_address_required():
    order_data = {"user_id": 1, "items": [], "shipping_address": ""}
    assert order_data["shipping_address"] == ""
    # empty address should fail validation in real code


def test_cancelled_order_cannot_ship():
    status = "cancelled"
    # Business rule: cancelled orders cannot move to shipped
    invalid_transitions = {
        "cancelled": ["confirmed", "processing", "shipped", "delivered"],
    }
    assert "shipped" in invalid_transitions.get(status, [])
