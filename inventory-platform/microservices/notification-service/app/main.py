"""
Notification Service — Email Alerts via AWS SES
Port: 8004
Sends: Order notifications, Low stock alerts, Approval emails
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os, logging, boto3
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

AWS_REGION    = os.getenv("AWS_REGION",        "ap-south-1")
FROM_EMAIL    = os.getenv("FROM_EMAIL",         "noreply@inventory.company.com")
PROCUREMENT_EMAIL = os.getenv("PROCUREMENT_EMAIL", "procurement@company.com")
# Local mode: logs emails instead of sending (no SES needed)
LOCAL_MODE    = os.getenv("LOCAL_MODE", "true").lower() == "true"

@asynccontextmanager
async def lifespan(app: FastAPI):
    mode = "LOCAL (log only)" if LOCAL_MODE else "AWS SES"
    logger.info(f"✅ Notification Service started — mode: {mode}")
    yield

app = FastAPI(title="Notification Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Email Templates ───────────────────────────────────────
TEMPLATES = {
    "ORDER_CREATED":   {
        "subject": "✅ Order #{order_id} Received",
        "body":    "Your order #{order_id} has been placed.\nTotal: ₹{amount}\nWe'll update you when it's confirmed."
    },
    "ORDER_CONFIRMED": {
        "subject": "✅ Order #{order_id} Confirmed",
        "body":    "Your order #{order_id} is confirmed and is being processed."
    },
    "ORDER_PROCESSING":{
        "subject": "🔄 Order #{order_id} Being Processed",
        "body":    "Your order #{order_id} is currently being processed at our warehouse."
    },
    "ORDER_SHIPPED":   {
        "subject": "🚚 Order #{order_id} Shipped!",
        "body":    "Your order #{order_id} has been shipped. You'll receive it soon."
    },
    "ORDER_DELIVERED": {
        "subject": "📦 Order #{order_id} Delivered!",
        "body":    "Your order #{order_id} has been delivered. Thank you for using our system!"
    },
    "ORDER_CANCELLED": {
        "subject": "❌ Order #{order_id} Cancelled",
        "body":    "Your order #{order_id} has been cancelled. Contact support if this is unexpected."
    },
    "LOW_STOCK":       {
        "subject": "⚠️ Low Stock Alert: {product_name}",
        "body":    "Product '{product_name}' (SKU: {sku}) is running low.\nCurrent stock: {qty}\nWarehouse: {warehouse}\nPlease reorder soon."
    },
    "APPROVAL_NEEDED": {
        "subject": "🔔 Approval Required — Order #{order_id}",
        "body":    "Order #{order_id} requires your approval. Please review and approve/reject."
    },
}

# ── Models ────────────────────────────────────────────────
class NotifyRequest(BaseModel):
    order_id:   Optional[int]  = None
    user_id:    int
    event:      str
    amount:     Optional[float] = None
    extra:      Optional[dict]  = None

class LowStockAlert(BaseModel):
    product_name: str
    sku:          str
    qty:          int
    warehouse:    str

# ── Core email sender ─────────────────────────────────────
def send_email(to: str, subject: str, body: str) -> bool:
    if LOCAL_MODE:
        # Local dev: just log it
        logger.info(f"\n📧 EMAIL (local mode)\n  To: {to}\n  Subject: {subject}\n  Body: {body[:100]}...")
        return True
    try:
        ses = boto3.client("ses", region_name=AWS_REGION)
        ses.send_email(
            Source=FROM_EMAIL,
            Destination={"ToAddresses": [to]},
            Message={
                "Subject": {"Data": subject},
                "Body": {
                    "Text": {"Data": body},
                    "Html": {"Data": f"<html><body><pre style='font-family:sans-serif'>{body}</pre></body></html>"}
                }
            }
        )
        logger.info(f"Email sent → {to}: {subject}")
        return True
    except Exception as e:
        logger.error(f"SES error: {e}")
        return False

def get_user_email(user_id: int) -> str:
    # In real implementation, call User Service to get email
    # For now, return mock
    emails = {1: "admin@company.com", 2: "ravi@company.com", 3: "priya@company.com"}
    return emails.get(user_id, f"user{user_id}@company.com")

# ── Routes ────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "notification", "mode": "local" if LOCAL_MODE else "ses"}

@app.post("/notify")
async def notify(req: NotifyRequest):
    tmpl = TEMPLATES.get(req.event)
    if not tmpl:
        logger.warning(f"Unknown event: {req.event}")
        return {"message": "Event not handled"}
    to      = get_user_email(req.user_id)
    subject = tmpl["subject"].format(order_id=req.order_id or "", amount=req.amount or "")
    body    = tmpl["body"].format(order_id=req.order_id or "", amount=req.amount or "", **req.extra or {})
    ok = send_email(to, subject, body)
    return {"message": "sent" if ok else "failed", "to": to, "event": req.event}

@app.post("/notify/low-stock")
async def low_stock_alert(alert: LowStockAlert):
    tmpl    = TEMPLATES["LOW_STOCK"]
    subject = tmpl["subject"].format(**alert.dict())
    body    = tmpl["body"].format(**alert.dict())
    ok = send_email(PROCUREMENT_EMAIL, subject, body)
    logger.warning(f"Low stock: {alert.product_name} ({alert.qty} remaining)")
    return {"message": "sent" if ok else "failed", "product": alert.product_name}

@app.post("/notify/approval")
async def approval_needed(order_id: int, approver_email: str):
    tmpl    = TEMPLATES["APPROVAL_NEEDED"]
    subject = tmpl["subject"].format(order_id=order_id)
    body    = tmpl["body"].format(order_id=order_id)
    ok = send_email(approver_email, subject, body)
    return {"message": "sent" if ok else "failed"}
