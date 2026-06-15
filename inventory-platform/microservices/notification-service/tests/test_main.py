import pytest

EMAIL_TEMPLATES = {
    "ORDER_CREATED":   {"subject": "✅ Order #{order_id} Confirmed", "body": "Your order #{order_id} has been placed."},
    "ORDER_SHIPPED":   {"subject": "🚚 Order #{order_id} Shipped",   "body": "Your order #{order_id} has been shipped!"},
    "ORDER_DELIVERED": {"subject": "📦 Order #{order_id} Delivered", "body": "Your order #{order_id} has been delivered."},
}

def test_template_exists():
    assert "ORDER_CREATED" in EMAIL_TEMPLATES
    assert "ORDER_SHIPPED" in EMAIL_TEMPLATES

def test_template_formatting():
    tmpl    = EMAIL_TEMPLATES["ORDER_CREATED"]
    subject = tmpl["subject"].format(order_id=42)
    assert "42" in subject

def test_unknown_event():
    event    = "UNKNOWN_EVENT"
    template = EMAIL_TEMPLATES.get(event)
    assert template is None
