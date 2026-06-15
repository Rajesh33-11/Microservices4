"""
Order Service — Create, Track, Update Orders
Port: 8002
Communicates with: Inventory Service, Notification Service
"""
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import os, logging, asyncpg, httpx
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

INVENTORY_URL    = os.getenv("INVENTORY_SERVICE_URL",    "http://localhost:8001")
NOTIFICATION_URL = os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8004")

def get_db_dsn():
    return (
        f"postgresql://{os.getenv('DB_USER','inventoryadmin')}"
        f":{os.getenv('DB_PASSWORD','localdevpassword')}"
        f"@{os.getenv('DB_HOST','localhost')}"
        f":{os.getenv('DB_PORT','5432')}"
        f"/{os.getenv('DB_NAME','inventory')}"
    )

db_pool = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_pool
    db_pool = await asyncpg.create_pool(get_db_dsn(), min_size=2, max_size=10)
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id               SERIAL PRIMARY KEY,
                user_id          INTEGER NOT NULL,
                status           VARCHAR(20) NOT NULL DEFAULT 'pending'
                                     CHECK (status IN ('pending','confirmed','processing','shipped','delivered','cancelled')),
                total_amount     DECIMAL(12,2) NOT NULL,
                shipping_address TEXT NOT NULL,
                notes            TEXT,
                created_at       TIMESTAMP DEFAULT NOW(),
                updated_at       TIMESTAMP DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS order_items (
                id         SERIAL PRIMARY KEY,
                order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
                product_id INTEGER NOT NULL,
                quantity   INTEGER NOT NULL,
                unit_price DECIMAL(10,2) NOT NULL
            );
        """)
        # Sample data
        count = await conn.fetchval("SELECT COUNT(*) FROM orders")
        if count == 0:
            oid = await conn.fetchval(
                "INSERT INTO orders (user_id,status,total_amount,shipping_address) VALUES (1,'delivered',12500,'Banjara Hills, Hyderabad') RETURNING id"
            )
            await conn.execute("INSERT INTO order_items (order_id,product_id,quantity,unit_price) VALUES ($1,1,1,89999)", oid)
            oid2 = await conn.fetchval(
                "INSERT INTO orders (user_id,status,total_amount,shipping_address) VALUES (2,'pending',5998,'Gachibowli, Hyderabad') RETURNING id"
            )
            await conn.execute("INSERT INTO order_items (order_id,product_id,quantity,unit_price) VALUES ($1,4,2,2999)", oid2)
    logger.info("✅ Order Service DB ready")
    yield
    await db_pool.close()

app = FastAPI(title="Order Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Models ────────────────────────────────────────────────
class OrderStatus(str, Enum):
    PENDING    = "pending"
    CONFIRMED  = "confirmed"
    PROCESSING = "processing"
    SHIPPED    = "shipped"
    DELIVERED  = "delivered"
    CANCELLED  = "cancelled"

class OrderItem(BaseModel):
    product_id: int
    quantity:   int   = Field(..., gt=0)
    unit_price: float

class OrderCreate(BaseModel):
    user_id:          int
    items:            List[OrderItem]
    shipping_address: str
    notes:            Optional[str] = None

async def get_db():
    async with db_pool.acquire() as conn:
        yield conn

# ── Background tasks ──────────────────────────────────────
async def notify(order_id: int, user_id: int, event: str):
    try:
        async with httpx.AsyncClient(timeout=5) as c:
            await c.post(f"{NOTIFICATION_URL}/notify",
                json={"order_id": order_id, "user_id": user_id, "event": event})
    except Exception as e:
        logger.warning(f"Notify failed: {e}")

async def reserve_stock(product_id: int, qty: int, order_id: int):
    try:
        async with httpx.AsyncClient(timeout=10) as c:
            await c.post(f"{INVENTORY_URL}/stock/adjust",
                json={"product_id": product_id, "quantity": -qty, "reason": f"Reserved for order #{order_id}"})
    except Exception as e:
        logger.warning(f"Stock reserve failed: {e}")

# ── Routes ────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "orders"}

@app.get("/orders")
async def list_orders(status: Optional[str] = None, db=Depends(get_db)):
    if status:
        rows = await db.fetch("SELECT * FROM orders WHERE status=$1 ORDER BY created_at DESC", status)
    else:
        rows = await db.fetch("SELECT * FROM orders ORDER BY created_at DESC")
    return [dict(r) for r in rows]

@app.get("/orders/{oid}")
async def get_order(oid: int, db=Depends(get_db)):
    order = await db.fetchrow("SELECT * FROM orders WHERE id=$1", oid)
    if not order: raise HTTPException(404, "Order not found")
    items = await db.fetch("SELECT * FROM order_items WHERE order_id=$1", oid)
    return {**dict(order), "items": [dict(i) for i in items]}

@app.get("/orders/user/{uid}")
async def user_orders(uid: int, db=Depends(get_db)):
    rows = await db.fetch("SELECT * FROM orders WHERE user_id=$1 ORDER BY created_at DESC", uid)
    return [dict(r) for r in rows]

@app.post("/orders", status_code=201)
async def create_order(order: OrderCreate, bg: BackgroundTasks, db=Depends(get_db)):
    total = sum(i.quantity * i.unit_price for i in order.items)
    async with db.transaction():
        oid = await db.fetchval(
            "INSERT INTO orders (user_id,status,total_amount,shipping_address,notes) "
            "VALUES ($1,'pending',$2,$3,$4) RETURNING id",
            order.user_id, total, order.shipping_address, order.notes
        )
        for item in order.items:
            await db.execute(
                "INSERT INTO order_items (order_id,product_id,quantity,unit_price) VALUES ($1,$2,$3,$4)",
                oid, item.product_id, item.quantity, item.unit_price
            )
    for item in order.items:
        bg.add_task(reserve_stock, item.product_id, item.quantity, oid)
    bg.add_task(notify, oid, order.user_id, "ORDER_CREATED")
    logger.info(f"Order created: #{oid} total=₹{total}")
    return {"id": oid, "status": "pending", "total_amount": total, "message": "Order created!"}

@app.patch("/orders/{oid}/status")
async def update_status(oid: int, new_status: OrderStatus, bg: BackgroundTasks, db=Depends(get_db)):
    order = await db.fetchrow("SELECT * FROM orders WHERE id=$1", oid)
    if not order: raise HTTPException(404, "Order not found")
    await db.execute("UPDATE orders SET status=$1,updated_at=NOW() WHERE id=$2", new_status, oid)
    bg.add_task(notify, oid, order["user_id"], f"ORDER_{new_status.upper()}")
    logger.info(f"Order #{oid} status → {new_status}")
    return {"message": f"Order updated to {new_status}"}
