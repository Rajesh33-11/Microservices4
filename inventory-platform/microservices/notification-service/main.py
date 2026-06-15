"""
Notification Service — FastAPI
Email notifications via AWS SES
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from enum import Enum
import os, logging, boto3
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

AWS_REGION    = os.getenv("AWS_REGION", "ap-south-1")
FROM_EMAIL    = os.getenv("FROM_EMAIL", "noreply@inventory.company.com")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("✅ Notification service started")
    yield


app = FastAPI(title="Notification Service", version="1.0.0", lifespan=lifespan)


class NotificationEvent(str, Enum):
    ORDER_CREATED   = "ORDER_CREATED"
    ORDER_CONFIRMED = "ORDER_CONFIRMED"
    ORDER_SHIPPED   = "ORDER_SHIPPED"
    ORDER_DELIVERED = "ORDER_DELIVERED"
    ORDER_CANCELLED = "ORDER_CANCELLED"
    LOW_STOCK       = "LOW_STOCK"
    APPROVAL_NEEDED = "APPROVAL_NEEDED"


class NotifyRequest(BaseModel):
    order_id:   Optional[int] = None
    user_id:    int
    event:      str
    extra_data: Optional[dict] = None


# Email templates
EMAIL_TEMPLATES = {
    "ORDER_CREATED": {
        "subject": "✅ Order #{order_id} Confirmed",
        "body":    "Your order #{order_id} has been placed successfully. We will process it shortly."
    },
    "ORDER_SHIPPED": {
        "subject": "🚚 Order #{order_id} Shipped",
        "body":    "Your order #{order_id} has been shipped and is on its way!"
    },
    "ORDER_DELIVERED": {
        "subject": "📦 Order #{order_id} Delivered",
        "body":    "Your order #{order_id} has been delivered. Thank you!"
    },
    "ORDER_CANCELLED": {
        "subject": "❌ Order #{order_id} Cancelled",
        "body":    "Your order #{order_id} has been cancelled."
    },
    "LOW_STOCK": {
        "subject": "⚠️ Low Stock Alert",
        "body":    "Stock is running low. Please review and reorder."
    },
    "APPROVAL_NEEDED": {
        "subject": "🔔 Approval Required",
        "body":    "Order #{order_id} requires your approval."
    },
}


def get_user_email(user_id: int) -> str:
    """
    Real implementation: DB నుండి user email తీసుకోవాలి.
    ఇక్కడ simplified గా ఉంది.
    """
    return f"user{user_id}@company.com"


def send_email_ses(to_email: str, subject: str, body: str):
    """AWS SES తో email పంపడం"""
    ses = boto3.client("ses", region_name=AWS_REGION)
    try:
        ses.send_email(
            Source=FROM_EMAIL,
            Destination={"ToAddresses": [to_email]},
            Message={
                "Subject": {"Data": subject, "Charset": "UTF-8"},
                "Body": {
                    "Text": {"Data": body, "Charset": "UTF-8"},
                    "Html": {
                        "Data": f"<html><body><p>{body}</p></body></html>",
                        "Charset": "UTF-8"
                    }
                }
            }
        )
        logger.info(f"Email sent to {to_email}: {subject}")
        return True
    except Exception as e:
        logger.error(f"SES error: {e}")
        return False


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/notify")
async def notify(request: NotifyRequest):
    """Notification పంపడం"""
    template = EMAIL_TEMPLATES.get(request.event)
    if not template:
        logger.warning(f"Unknown event: {request.event}")
        return {"message": "Event not handled"}

    to_email = get_user_email(request.user_id)
    subject  = template["subject"].format(order_id=request.order_id or "")
    body     = template["body"].format(order_id=request.order_id or "")

    success = send_email_ses(to_email, subject, body)

    return {
        "message": "Notification sent" if success else "Notification failed",
        "to":      to_email,
        "event":   request.event
    }


@app.post("/notify/low-stock")
async def notify_low_stock(product_name: str, current_qty: int, warehouse_id: str):
    """Low stock alert — Procurement team కి"""
    procurement_email = os.getenv("PROCUREMENT_EMAIL", "procurement@company.com")
    subject = f"⚠️ Low Stock: {product_name}"
    body = (
        f"Product '{product_name}' is running low.\n"
        f"Current quantity: {current_qty}\n"
        f"Warehouse: {warehouse_id}\n"
        f"Please reorder soon."
    )
    send_email_ses(procurement_email, subject, body)
    return {"message": "Low stock alert sent"}
