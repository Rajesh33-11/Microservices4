import pytest, hashlib, secrets

def hash_password(password: str) -> str:
    salt   = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{hashed}"

def verify_password(password: str, stored: str) -> bool:
    salt, hashed = stored.split(":")
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest() == hashed

def test_password_hashing():
    password = "MySecurePassword123"
    hashed   = hash_password(password)
    assert ":" in hashed
    assert hashed != password

def test_password_verification():
    password = "TestPassword456"
    hashed   = hash_password(password)
    assert verify_password(password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

def test_jwt_token():
    import jwt
    from datetime import datetime, timedelta
    secret  = "test-secret"
    payload = {"sub": "1", "role": "admin", "exp": datetime.utcnow() + timedelta(hours=1)}
    token   = jwt.encode(payload, secret, algorithm="HS256")
    decoded = jwt.decode(token, secret, algorithms=["HS256"])
    assert decoded["sub"] == "1"
    assert decoded["role"] == "admin"
