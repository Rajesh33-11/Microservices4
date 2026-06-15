"""
Inventory Service — Product & Stock Management
Port: 8001
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import os, logging, json, asyncpg
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

# ── DB Config ─────────────────────────────────────────────
def get_db_dsn():
    # Local: env vars; Production: AWS Secrets Manager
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
    # Tables create
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id           SERIAL PRIMARY KEY,
                name         VARCHAR(200) NOT NULL,
                sku          VARCHAR(50)  NOT NULL UNIQUE,
                quantity     INTEGER      NOT NULL DEFAULT 0 CHECK (quantity >= 0),
                price        DECIMAL(10,2) NOT NULL,
                warehouse_id VARCHAR(50)  NOT NULL,
                category     VARCHAR(100),
                description  TEXT,
                created_at   TIMESTAMP DEFAULT NOW(),
                updated_at   TIMESTAMP DEFAULT NOW()
            );
            CREATE TABLE IF NOT EXISTS stock_movements (
                id              SERIAL PRIMARY KEY,
                product_id      INTEGER NOT NULL REFERENCES products(id),
                quantity_change INTEGER NOT NULL,
                reason          VARCHAR(200) NOT NULL,
                new_quantity    INTEGER NOT NULL,
                created_at      TIMESTAMP DEFAULT NOW()
            );
        """)
        # Sample data (only if empty)
        count = await conn.fetchval("SELECT COUNT(*) FROM products")
        if count == 0:
            await conn.execute("""
                INSERT INTO products (name, sku, quantity, price, warehouse_id, category) VALUES
                ('Laptop Dell XPS 15',    'DELL-XPS-001', 50,  89999.00, 'WH-HYD-01', 'Electronics'),
                ('Office Chair Ergo',     'CHAIR-ERG-001', 120, 12500.00,'WH-HYD-01', 'Furniture'),
                ('A4 Paper Ream 500',     'PAPER-A4-001', 500, 350.00,   'WH-HYD-02', 'Stationery'),
                ('USB-C Hub 7-Port',      'USB-HUB-001',  200, 2999.00,  'WH-HYD-01', 'Electronics'),
                ('Whiteboard Marker Set', 'WB-MRK-001',   8,   199.00,   'WH-HYD-02', 'Stationery')
                ON CONFLICT (sku) DO NOTHING;
            """)
    logger.info("✅ Inventory Service DB ready")
    yield
    await db_pool.close()

app = FastAPI(title="Inventory Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Models ────────────────────────────────────────────────
class ProductCreate(BaseModel):
    name:         str   = Field(..., min_length=1)
    sku:          str   = Field(..., min_length=1)
    quantity:     int   = Field(..., ge=0)
    price:        float = Field(..., gt=0)
    warehouse_id: str
    category:     Optional[str] = None
    description:  Optional[str] = None

class ProductUpdate(BaseModel):
    quantity:    Optional[int]   = Field(None, ge=0)
    price:       Optional[float] = Field(None, gt=0)
    description: Optional[str]  = None

class StockAdjust(BaseModel):
    product_id: int
    quantity:   int
    reason:     str

# ── DB Dep ────────────────────────────────────────────────
async def get_db():
    async with db_pool.acquire() as conn:
        yield conn

# ── Routes ────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "inventory"}

@app.get("/products")
async def list_products(
    warehouse_id: Optional[str] = None,
    category:     Optional[str] = None,
    low_stock:    bool = False,
    db=Depends(get_db)
):
    q = "SELECT * FROM products WHERE 1=1"
    p = []
    if warehouse_id: p.append(warehouse_id); q += f" AND warehouse_id=${len(p)}"
    if category:     p.append(category);     q += f" AND category=${len(p)}"
    if low_stock:    q += " AND quantity < 10"
    q += " ORDER BY name"
    rows = await db.fetch(q, *p)
    return [dict(r) for r in rows]

@app.get("/products/{pid}")
async def get_product(pid: int, db=Depends(get_db)):
    row = await db.fetchrow("SELECT * FROM products WHERE id=$1", pid)
    if not row: raise HTTPException(404, "Product not found")
    return dict(row)

@app.post("/products", status_code=201)
async def create_product(p: ProductCreate, db=Depends(get_db)):
    ex = await db.fetchrow("SELECT id FROM products WHERE sku=$1", p.sku)
    if ex: raise HTTPException(400, f"SKU {p.sku} already exists")
    row = await db.fetchrow(
        "INSERT INTO products (name,sku,quantity,price,warehouse_id,category,description) "
        "VALUES ($1,$2,$3,$4,$5,$6,$7) RETURNING *",
        p.name, p.sku, p.quantity, p.price, p.warehouse_id, p.category, p.description
    )
    logger.info(f"Product created: {p.sku}")
    return dict(row)

@app.patch("/products/{pid}")
async def update_product(pid: int, upd: ProductUpdate, db=Depends(get_db)):
    ex = await db.fetchrow("SELECT * FROM products WHERE id=$1", pid)
    if not ex: raise HTTPException(404, "Product not found")
    fields, vals = [], []
    if upd.quantity    is not None: vals.append(upd.quantity);    fields.append(f"quantity=${len(vals)}")
    if upd.price       is not None: vals.append(upd.price);       fields.append(f"price=${len(vals)}")
    if upd.description is not None: vals.append(upd.description); fields.append(f"description=${len(vals)}")
    if not fields: return dict(ex)
    vals.append(pid)
    row = await db.fetchrow(
        f"UPDATE products SET {','.join(fields)},updated_at=NOW() WHERE id=${len(vals)} RETURNING *", *vals
    )
    return dict(row)

@app.post("/stock/adjust")
async def adjust_stock(adj: StockAdjust, db=Depends(get_db)):
    async with db.transaction():
        prod = await db.fetchrow("SELECT * FROM products WHERE id=$1 FOR UPDATE", adj.product_id)
        if not prod: raise HTTPException(404, "Product not found")
        new_qty = prod["quantity"] + adj.quantity
        if new_qty < 0: raise HTTPException(400, "Insufficient stock")
        await db.execute("UPDATE products SET quantity=$1,updated_at=NOW() WHERE id=$2", new_qty, adj.product_id)
        await db.execute(
            "INSERT INTO stock_movements (product_id,quantity_change,reason,new_quantity) VALUES ($1,$2,$3,$4)",
            adj.product_id, adj.quantity, adj.reason, new_qty
        )
    logger.info(f"Stock adjusted: product={adj.product_id} by {adj.quantity}")
    return {"message": "Stock updated", "new_quantity": new_qty}

@app.get("/stock/movements/{pid}")
async def movements(pid: int, limit: int = 50, db=Depends(get_db)):
    rows = await db.fetch(
        "SELECT * FROM stock_movements WHERE product_id=$1 ORDER BY created_at DESC LIMIT $2", pid, limit
    )
    return [dict(r) for r in rows]
