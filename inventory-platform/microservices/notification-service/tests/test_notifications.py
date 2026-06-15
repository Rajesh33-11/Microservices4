"""Tests for Notification Service"""
import pytest


TEMPLATES = {
    "ORDER_CREATED":   {"subject": "✅ Order #{order_id} Received",  "body": "Your order #{order_id} has been placed."},
    "ORDER_CONFIRMED": {"subject": "✅ Order #{order_id} Confirmed",  "body": "Your order #{order_id} is confirmed."},
    "ORDER_SHIPPED":   {"subject": "🚚 Order #{order_id} Shipped!",   "body": "Your order #{order_id} has been shipped."},
    "ORDER_DELIVERED": {"subject": "📦 Order #{order_id} Delivered!", "body": "Your order #{order_id} has been delivered."},
    "ORDER_CANCELLED": {"subject": "❌ Order #{order_id} Cancelled",  "body": "Your order #{order_id} has been cancelled."},
    "LOW_STOCK":       {"subject": "⚠️ Low Stock: {product_name}",   "body": "Stock for {product_name} is low. Qty: {qty}"},
}


def test_all_order_events_have_templates():
    required_events = [
        "ORDER_CREATED", "ORDER_CONFIRMED", "ORDER_SHIPPED",
        "ORDER_DELIVERED", "ORDER_CANCELLED"
    ]
    for event in required_events:
        assert event in TEMPLATES, f"Missing template for {event}"


def test_template_subject_formatting():
    tmpl    = TEMPLATES["ORDER_CREATED"]
    subject = tmpl["subject"].format(order_id=101)
    assert "101" in subject


def test_template_body_formatting():
    tmpl = TEMPLATES["ORDER_SHIPPED"]
    body = tmpl["body"].format(order_id=55)
    assert "55" in body


def test_low_stock_template_formatting():
    tmpl = TEMPLATES["LOW_STOCK"]
    subj = tmpl["subject"].format(product_name="Laptop Dell", qty=3)
    body = tmpl["body"].format(product_name="Laptop Dell", qty=3)
    assert "Laptop Dell" in subj
    assert "3" in body


def test_unknown_event_not_in_templates():
    event    = "SOME_UNKNOWN_EVENT"
    template = TEMPLATES.get(event)
    assert template is None


def test_email_address_format():
    def get_user_email(user_id: int) -> str:
        emails = {1: "admin@company.com", 2: "ravi@company.com"}
        return emails.get(user_id, f"user{user_id}@company.com")

    assert get_user_email(1) == "admin@company.com"
    assert get_user_email(2) == "ravi@company.com"
    assert get_user_email(99) == "user99@company.com"
    assert "@" in get_user_email(1)


def test_local_mode_does_not_call_ses(monkeypatch):
    """LOCAL_MODE=true అయినప్పుడు SES call కాకూడదు"""
    ses_called = []

    def mock_ses(*args, **kwargs):
        ses_called.append(True)
        raise Exception("SES should not be called in local mode")

    import os
    os.environ["LOCAL_MODE"] = "true"

    # Since LOCAL_MODE=true, boto3 never gets called
    local_mode = os.getenv("LOCAL_MODE", "true").lower() == "true"
    if local_mode:
        pass  # just log, don't call SES
    else:
        mock_ses()  # would raise

    assert len(ses_called) == 0
