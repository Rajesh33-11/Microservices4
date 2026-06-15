"""
Order Service — FastAPI
Order creation, tracking, status management
"""
from fastapi import FastAPI, HTTPException, Depends, status, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import os, logging, json, boto3, asyncpg, httpx
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

INVENTORY_SERVICE_URL  = os.getenv("INVENTORY_SERVICE_URL",  "http://inventory-service:8000")
NOTIFICATION_SERVICE_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://notification-service:8000")


def get_db_config():
    client = boto3.client("secretsmanager", region_name=os.getenv("AWS_REGION", "ap-south-1"))
    return json.loads(
        client.get_secret_value(SecretId=os.getenv("DB_SECRET_NAME"))["SecretString"]
    )


db_pool = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_pool
    cfg = get_db_config()
    db_pool = await asyncpg.create_pool(
        host=cfg["host"], port=cfg["port"],
        database=cfg["dbname"], user=cfg["username"], password=cfg["password"],
        min_size=2, max_size=10,
    )
    logger.info("✅ Order service DB connected")
    yield
    await db_pool.close()


app = FastAPI(title="Order Service", version="1.0.0", lifespan=lifespan)


# -----------------------------------------------
# Models
# -----------------------------------------------
class OrderStatus(str, Enum):
    PENDING   = "pending"
    CONFIRMED = "confirmed"
    PROCESSING= "processing"
    SHIPPED   = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class OrderItem(BaseModel):
    product_id: int
    quantity:   int = Field(..., gt=0)
    unit_price: float


class OrderCreate(BaseModel):
    user_id:          int
    items:            List[OrderItem]
    shipping_address: str
    notes:            Optional[str] = None


class Order(BaseModel):
    id:               int
    user_id:          int
    status:           OrderStatus
    total_amount:     float
    shipping_address: str
    notes:            Optional[str]
    created_at:       datetime
    updated_at:       datetime


# -----------------------------------------------
# Dependencies
# -----------------------------------------------
async def get_db():
    async with db_pool.acquire() as conn:
        yield conn


# -----------------------------------------------
# Background Tasks
# -----------------------------------------------
async def send_order_notification(order_id: int, user_id: int, event: str):
    """Order notification — Notification service కి పంపడం"""
    async with httpx.AsyncClient() as client:
        try:
            await client.post(
                f"{NOTIFICATION_SERVICE_URL}/notify",
                json={"order_id": order_id, "user_id": user_id, "event": event},
                timeout=5.0
            )
        except Exception as e:
            logger.error(f"Notification failed for order {order_id}: {e}")


async def reserve_inventory(product_id: int, quantity: int, order_id: int):
    """Inventory service లో stock reserve చేయడం"""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{INVENTORY_SERVICE_URL}/stock/adjust",
            json={
                "product_id": product_id,
                "quantity": -quantity,
                "reason": f"Reserved for order #{order_id}"
            },
            timeout=10.0
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=400, detail=f"Stock reservation failed: {resp.text}")


# -----------------------------------------------
# Routes
# -----------------------------------------------
@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/orders", response_model=Order, status_code=status.HTTP_201_CREATED)
async def create_order(
    order: OrderCreate,
    background_tasks: BackgroundTasks,
    db=Depends(get_db)
):
    """New order create చేయడం"""
    total = sum(item.quantity * item.unit_price for item in order.items)

    async with db.transaction():
        # Order create
        order_row = await db.fetchrow(
            """INSERT INTO orders (user_id, status, total_amount, shipping_address, notes)
               VALUES ($1, $2, $3, $4, $5) RETURNING *""",
            order.user_id, OrderStatus.PENDING, total,
            order.shipping_address, order.notes
        )
        order_id = order_row["id"]

        # Order items insert
        for item in order.items:
            await db.execute(
                """INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                   VALUES ($1, $2, $3, $4)""",
                order_id, item.product_id, item.quantity, item.unit_price
            )

        # Inventory reserve (background లో)
        for item in order.items:
            background_tasks.add_task(reserve_inventory, item.product_id, item.quantity, order_id)

        # Notification పంపడం (background లో)
        background_tasks.add_task(send_order_notification, order_id, order.user_id, "ORDER_CREATED")

    logger.info(f"Order created: #{order_id}, total=₹{total}")
    return dict(order_row)


@app.get("/orders/{order_id}", response_model=Order)
async def get_order(order_id: int, db=Depends(get_db)):
    row = await db.fetchrow("SELECT * FROM orders WHERE id = $1", order_id)
    if not row:
        raise HTTPException(status_code=404, detail="Order not found")
    return dict(row)


@app.get("/orders/user/{user_id}", response_model=List[Order])
async def get_user_orders(user_id: int, status: Optional[OrderStatus] = None, db=Depends(get_db)):
    """User orders చూడడం"""
    if status:
        rows = await db.fetch(
            "SELECT * FROM orders WHERE user_id = $1 AND status = $2 ORDER BY created_at DESC",
            user_id, status
        )
    else:
        rows = await db.fetch(
            "SELECT * FROM orders WHERE user_id = $1 ORDER BY created_at DESC",
            user_id
        )
    return [dict(r) for r in rows]


@app.patch("/orders/{order_id}/status")
async def update_order_status(
    order_id: int,
    new_status: OrderStatus,
    background_tasks: BackgroundTasks,
    db=Depends(get_db)
):
    """Order status update చేయడం"""
    order = await db.fetchrow("SELECT * FROM orders WHERE id = $1", order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    await db.execute(
        "UPDATE orders SET status = $1, updated_at = NOW() WHERE id = $2",
        new_status, order_id
    )
    background_tasks.add_task(
        send_order_notification, order_id, order["user_id"], f"ORDER_{new_status.upper()}"
    )
    return {"message": f"Order status updated to {new_status}"}
