"""
Inventory Service — FastAPI
Products, Stock, Warehouse management
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import os
import logging
import boto3
import json
import asyncpg
from contextlib import asynccontextmanager

# -----------------------------------------------
# Logging Setup
# -----------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# -----------------------------------------------
# Config — Secrets Manager నుండి తీసుకోవడం
# -----------------------------------------------
def get_db_config():
    secret_name = os.getenv("DB_SECRET_NAME", "prod/inventory/db-credentials")
    region      = os.getenv("AWS_REGION", "ap-south-1")

    client = boto3.client("secretsmanager", region_name=region)
    secret = json.loads(
        client.get_secret_value(SecretId=secret_name)["SecretString"]
    )
    return secret


# -----------------------------------------------
# Database Connection Pool
# -----------------------------------------------
db_pool = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_pool
    cfg = get_db_config()
    db_pool = await asyncpg.create_pool(
        host=cfg["host"],
        port=cfg["port"],
        database=cfg["dbname"],
        user=cfg["username"],
        password=cfg["password"],
        min_size=2,
        max_size=10,
    )
    logger.info("✅ Database connected")
    yield
    await db_pool.close()
    logger.info("Database pool closed")


# -----------------------------------------------
# FastAPI App
# -----------------------------------------------
app = FastAPI(
    title="Inventory Service",
    description="Product, stock, warehouse management",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# -----------------------------------------------
# Models
# -----------------------------------------------
class ProductCreate(BaseModel):
    name:         str             = Field(..., min_length=1, max_length=200)
    sku:          str             = Field(..., min_length=1, max_length=50)
    quantity:     int             = Field(..., ge=0)
    price:        float           = Field(..., gt=0)
    warehouse_id: str
    category:     Optional[str]   = None
    description:  Optional[str]   = None


class ProductUpdate(BaseModel):
    quantity:    Optional[int]   = Field(None, ge=0)
    price:       Optional[float] = Field(None, gt=0)
    description: Optional[str]  = None


class Product(BaseModel):
    id:           int
    name:         str
    sku:          str
    quantity:     int
    price:        float
    warehouse_id: str
    category:     Optional[str]
    description:  Optional[str]
    created_at:   datetime
    updated_at:   datetime


class StockAdjustment(BaseModel):
    product_id: int
    quantity:   int   = Field(..., description="Positive = add, Negative = remove")
    reason:     str


# -----------------------------------------------
# DB Dependency
# -----------------------------------------------
async def get_db():
    async with db_pool.acquire() as conn:
        yield conn


# -----------------------------------------------
# Routes
# -----------------------------------------------
@app.get("/health")
async def health_check():
    """Kubernetes liveness/readiness probe"""
    try:
        async with db_pool.acquire() as conn:
            await conn.fetchval("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"DB error: {e}")


@app.get("/products", response_model=List[Product])
async def list_products(
    warehouse_id: Optional[str] = None,
    category:     Optional[str] = None,
    low_stock:    bool          = False,
    db=Depends(get_db)
):
    """అన్ని products list చేయడం"""
    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if warehouse_id:
        params.append(warehouse_id)
        query += f" AND warehouse_id = ${len(params)}"
    if category:
        params.append(category)
        query += f" AND category = ${len(params)}"
    if low_stock:
        query += " AND quantity < 10"

    query += " ORDER BY name"
    rows = await db.fetch(query, *params)
    return [dict(r) for r in rows]


@app.get("/products/{product_id}", response_model=Product)
async def get_product(product_id: int, db=Depends(get_db)):
    row = await db.fetchrow("SELECT * FROM products WHERE id = $1", product_id)
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return dict(row)


@app.post("/products", response_model=Product, status_code=status.HTTP_201_CREATED)
async def create_product(product: ProductCreate, db=Depends(get_db)):
    """New product add చేయడం"""
    # SKU unique check
    existing = await db.fetchrow("SELECT id FROM products WHERE sku = $1", product.sku)
    if existing:
        raise HTTPException(status_code=400, detail=f"SKU {product.sku} already exists")

    row = await db.fetchrow(
        """
        INSERT INTO products (name, sku, quantity, price, warehouse_id, category, description)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING *
        """,
        product.name, product.sku, product.quantity,
        product.price, product.warehouse_id, product.category, product.description
    )
    logger.info(f"Product created: {product.sku}")
    return dict(row)


@app.patch("/products/{product_id}", response_model=Product)
async def update_product(product_id: int, update: ProductUpdate, db=Depends(get_db)):
    """Product details update చేయడం"""
    existing = await db.fetchrow("SELECT * FROM products WHERE id = $1", product_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Product not found")

    fields, values = [], []
    if update.quantity is not None:
        fields.append(f"quantity = ${len(values)+1}"); values.append(update.quantity)
    if update.price is not None:
        fields.append(f"price = ${len(values)+1}"); values.append(update.price)
    if update.description is not None:
        fields.append(f"description = ${len(values)+1}"); values.append(update.description)

    if not fields:
        return dict(existing)

    values.append(product_id)
    query = f"UPDATE products SET {', '.join(fields)}, updated_at = NOW() WHERE id = ${len(values)} RETURNING *"
    row = await db.fetchrow(query, *values)
    logger.info(f"Product updated: {product_id}")
    return dict(row)


@app.post("/stock/adjust")
async def adjust_stock(adjustment: StockAdjustment, db=Depends(get_db)):
    """Stock adjust చేయడం (receive/ship/damage)"""
    async with db.transaction():
        product = await db.fetchrow(
            "SELECT * FROM products WHERE id = $1 FOR UPDATE",
            adjustment.product_id
        )
        if not product:
            raise HTTPException(status_code=404, detail="Product not found")

        new_qty = product["quantity"] + adjustment.quantity
        if new_qty < 0:
            raise HTTPException(status_code=400, detail="Insufficient stock")

        await db.execute(
            "UPDATE products SET quantity = $1, updated_at = NOW() WHERE id = $2",
            new_qty, adjustment.product_id
        )
        await db.execute(
            """INSERT INTO stock_movements (product_id, quantity_change, reason, new_quantity)
               VALUES ($1, $2, $3, $4)""",
            adjustment.product_id, adjustment.quantity, adjustment.reason, new_qty
        )

    logger.info(f"Stock adjusted: product={adjustment.product_id}, qty={adjustment.quantity}")
    return {"message": "Stock updated", "new_quantity": new_qty}


@app.get("/stock/movements/{product_id}")
async def stock_history(product_id: int, limit: int = 50, db=Depends(get_db)):
    """Stock movement history"""
    rows = await db.fetch(
        "SELECT * FROM stock_movements WHERE product_id = $1 ORDER BY created_at DESC LIMIT $2",
        product_id, limit
    )
    return [dict(r) for r in rows]
