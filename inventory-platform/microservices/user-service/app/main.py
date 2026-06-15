"""
User Service — Authentication & User Management
Port: 8003
JWT tokens with role-based access
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timedelta
from enum import Enum
import os, logging, asyncpg, hashlib, secrets, jwt
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

JWT_SECRET   = os.getenv("JWT_SECRET", "local-dev-jwt-secret-change-in-production")
JWT_ALGO     = "HS256"
TOKEN_EXPIRY = timedelta(hours=8)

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
            CREATE TABLE IF NOT EXISTS users (
                id            SERIAL PRIMARY KEY,
                name          VARCHAR(100) NOT NULL,
                email         VARCHAR(200) NOT NULL UNIQUE,
                password_hash VARCHAR(200) NOT NULL,
                role          VARCHAR(20) NOT NULL DEFAULT 'support'
                                  CHECK (role IN ('admin','operations','warehouse','procurement','support')),
                team          VARCHAR(100),
                is_active     BOOLEAN NOT NULL DEFAULT true,
                last_login    TIMESTAMP,
                created_at    TIMESTAMP DEFAULT NOW()
            );
        """)
        count = await conn.fetchval("SELECT COUNT(*) FROM users")
        if count == 0:
            # Admin password: Admin@123
            ph = _hash("Admin@123")
            await conn.execute(
                "INSERT INTO users (name,email,password_hash,role,team) VALUES ($1,$2,$3,$4,$5)",
                "Admin User", "admin@company.com", ph, "admin", "IT"
            )
            await conn.execute(
                "INSERT INTO users (name,email,password_hash,role,team) VALUES ($1,$2,$3,$4,$5)",
                "Ravi Kumar", "ravi@company.com", _hash("Ravi@123"), "operations", "Operations"
            )
            await conn.execute(
                "INSERT INTO users (name,email,password_hash,role,team) VALUES ($1,$2,$3,$4,$5)",
                "Priya Sharma", "priya@company.com", _hash("Priya@123"), "warehouse", "Warehouse"
            )
    logger.info("✅ User Service DB ready")
    yield
    await db_pool.close()

app = FastAPI(title="User Service", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
security = HTTPBearer()

# ── Helpers ───────────────────────────────────────────────
def _hash(password: str) -> str:
    salt   = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{hashed}"

def _verify(password: str, stored: str) -> bool:
    salt, h = stored.split(":")
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest() == h

def _make_token(user_id: int, role: str) -> str:
    return jwt.encode(
        {"sub": str(user_id), "role": role, "exp": datetime.utcnow() + TOKEN_EXPIRY},
        JWT_SECRET, algorithm=JWT_ALGO
    )

def _decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except jwt.ExpiredSignatureError:
        raise HTTPException(401, "Token expired — please login again")
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid token")

# ── Models ────────────────────────────────────────────────
class LoginReq(BaseModel):
    email:    str
    password: str

class UserCreate(BaseModel):
    name:     str   = Field(..., min_length=2)
    email:    str
    password: str   = Field(..., min_length=8)
    role:     str   = "support"
    team:     Optional[str] = None

async def get_db():
    async with db_pool.acquire() as conn:
        yield conn

async def get_current_user(
    creds: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_db)
):
    payload = _decode_token(creds.credentials)
    user = await db.fetchrow("SELECT * FROM users WHERE id=$1 AND is_active=true", int(payload["sub"]))
    if not user: raise HTTPException(401, "User not found")
    return dict(user)

# ── Routes ────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "healthy", "service": "users"}

@app.post("/auth/login")
async def login(req: LoginReq, db=Depends(get_db)):
    user = await db.fetchrow("SELECT * FROM users WHERE email=$1 AND is_active=true", req.email)
    if not user or not _verify(req.password, user["password_hash"]):
        raise HTTPException(401, "Invalid email or password")
    await db.execute("UPDATE users SET last_login=NOW() WHERE id=$1", user["id"])
    token = _make_token(user["id"], user["role"])
    logger.info(f"Login: {req.email}")
    return {
        "access_token": token,
        "token_type":   "bearer",
        "expires_in":   int(TOKEN_EXPIRY.total_seconds()),
        "user_id":      user["id"],
        "role":         user["role"],
    }

@app.get("/auth/me")
async def get_me(current=Depends(get_current_user)):
    return {k: v for k, v in current.items() if k != "password_hash"}

@app.get("/users")
async def list_users(current=Depends(get_current_user), db=Depends(get_db)):
    if current["role"] != "admin": raise HTTPException(403, "Admin only")
    rows = await db.fetch("SELECT id,name,email,role,team,is_active,last_login,created_at FROM users ORDER BY name")
    return [dict(r) for r in rows]

@app.post("/users", status_code=201)
async def create_user(u: UserCreate, current=Depends(get_current_user), db=Depends(get_db)):
    if current["role"] != "admin": raise HTTPException(403, "Admin only")
    ex = await db.fetchrow("SELECT id FROM users WHERE email=$1", u.email)
    if ex: raise HTTPException(400, "Email already exists")
    valid_roles = ['admin','operations','warehouse','procurement','support']
    if u.role not in valid_roles: raise HTTPException(400, f"Invalid role. Use: {valid_roles}")
    row = await db.fetchrow(
        "INSERT INTO users (name,email,password_hash,role,team) VALUES ($1,$2,$3,$4,$5) RETURNING id,name,email,role,team,is_active",
        u.name, u.email, _hash(u.password), u.role, u.team
    )
    logger.info(f"User created: {u.email}")
    return dict(row)

@app.delete("/users/{uid}")
async def deactivate(uid: int, current=Depends(get_current_user), db=Depends(get_db)):
    if current["role"] != "admin": raise HTTPException(403, "Admin only")
    if uid == current["id"]:       raise HTTPException(400, "Cannot deactivate yourself")
    await db.execute("UPDATE users SET is_active=false WHERE id=$1", uid)
    return {"message": "User deactivated"}
