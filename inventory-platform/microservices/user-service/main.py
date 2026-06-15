"""
User Service — FastAPI
Authentication, Authorization, User Management
JWT tokens వాడతాం
"""
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime, timedelta
from enum import Enum
import os, logging, json, boto3, asyncpg, hashlib, secrets, jwt
from contextlib import asynccontextmanager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

JWT_SECRET   = os.getenv("JWT_SECRET", "change-this-in-production")
JWT_ALGO     = "HS256"
TOKEN_EXPIRY = timedelta(hours=8)   # Business hours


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
    )
    logger.info("✅ User service DB connected")
    yield
    await db_pool.close()


app = FastAPI(title="User Service", version="1.0.0", lifespan=lifespan)
security = HTTPBearer()


# -----------------------------------------------
# Models
# -----------------------------------------------
class UserRole(str, Enum):
    ADMIN       = "admin"
    OPERATIONS  = "operations"
    WAREHOUSE   = "warehouse"
    PROCUREMENT = "procurement"
    SUPPORT     = "support"


class UserCreate(BaseModel):
    name:     str       = Field(..., min_length=2)
    email:    EmailStr
    password: str       = Field(..., min_length=8)
    role:     UserRole  = UserRole.SUPPORT
    team:     Optional[str] = None


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    expires_in:   int
    user_id:      int
    role:         str


class User(BaseModel):
    id:         int
    name:       str
    email:      str
    role:       UserRole
    team:       Optional[str]
    is_active:  bool
    created_at: datetime


# -----------------------------------------------
# Helpers
# -----------------------------------------------
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{hashed}"


def verify_password(password: str, stored: str) -> bool:
    salt, hashed = stored.split(":")
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest() == hashed


def create_token(user_id: int, role: str) -> str:
    payload = {
        "sub": str(user_id),
        "role": role,
        "exp": datetime.utcnow() + TOKEN_EXPIRY,
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


# -----------------------------------------------
# Dependencies
# -----------------------------------------------
async def get_db():
    async with db_pool.acquire() as conn:
        yield conn


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db=Depends(get_db)
):
    payload = decode_token(credentials.credentials)
    user = await db.fetchrow("SELECT * FROM users WHERE id = $1 AND is_active = true", int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="User not found or inactive")
    return dict(user)


def require_role(*roles: UserRole):
    async def checker(current_user=Depends(get_current_user)):
        if current_user["role"] not in roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return checker


# -----------------------------------------------
# Routes
# -----------------------------------------------
@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/auth/login", response_model=TokenResponse)
async def login(request: LoginRequest, db=Depends(get_db)):
    """Login — JWT token వస్తుంది"""
    user = await db.fetchrow(
        "SELECT * FROM users WHERE email = $1 AND is_active = true", request.email
    )
    if not user or not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_token(user["id"], user["role"])
    await db.execute(
        "UPDATE users SET last_login = NOW() WHERE id = $1", user["id"]
    )
    logger.info(f"User logged in: {user['email']}")
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": int(TOKEN_EXPIRY.total_seconds()),
        "user_id": user["id"],
        "role": user["role"],
    }


@app.post("/auth/logout")
async def logout(current_user=Depends(get_current_user)):
    """Logout (client side token delete చేయాలి)"""
    logger.info(f"User logged out: {current_user['email']}")
    return {"message": "Logged out successfully"}


@app.get("/auth/me", response_model=User)
async def get_me(current_user=Depends(get_current_user)):
    """Current user details"""
    return current_user


@app.post("/users", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    db=Depends(get_db),
    _=Depends(require_role(UserRole.ADMIN))
):
    """New user create చేయడం — Admin only"""
    existing = await db.fetchrow("SELECT id FROM users WHERE email = $1", user.email)
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    row = await db.fetchrow(
        """INSERT INTO users (name, email, password_hash, role, team)
           VALUES ($1, $2, $3, $4, $5) RETURNING *""",
        user.name, user.email, hash_password(user.password), user.role, user.team
    )
    logger.info(f"User created: {user.email}, role={user.role}")
    return dict(row)


@app.get("/users", response_model=List[User])
async def list_users(
    db=Depends(get_db),
    _=Depends(require_role(UserRole.ADMIN))
):
    """All users — Admin only"""
    rows = await db.fetch("SELECT * FROM users ORDER BY name")
    return [dict(r) for r in rows]


@app.delete("/users/{user_id}")
async def deactivate_user(
    user_id: int,
    db=Depends(get_db),
    _=Depends(require_role(UserRole.ADMIN))
):
    """User deactivate చేయడం (delete కాదు)"""
    await db.execute("UPDATE users SET is_active = false WHERE id = $1", user_id)
    return {"message": "User deactivated"}
