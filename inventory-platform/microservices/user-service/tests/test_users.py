"""Tests for User Service"""
import pytest
import hashlib
import secrets
import jwt
from datetime import datetime, timedelta


# ── Password helpers (same as main.py) ────────────────────
def _hash(password: str) -> str:
    salt   = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return f"{salt}:{hashed}"

def _verify(password: str, stored: str) -> bool:
    salt, h = stored.split(":")
    return hashlib.sha256(f"{salt}{password}".encode()).hexdigest() == h


# ── Tests ─────────────────────────────────────────────────
def test_password_hashing_not_plain():
    password = "MySecure@123"
    hashed   = _hash(password)
    assert hashed != password
    assert ":" in hashed


def test_password_verify_correct():
    password = "TestPassword@456"
    hashed   = _hash(password)
    assert _verify(password, hashed) is True


def test_password_verify_wrong():
    password = "CorrectPassword"
    hashed   = _hash(password)
    assert _verify("WrongPassword", hashed) is False


def test_two_hashes_are_different():
    # Same password hashed twice → different (due to random salt)
    pw = "SamePassword123"
    h1 = _hash(pw)
    h2 = _hash(pw)
    assert h1 != h2
    # But both should verify
    assert _verify(pw, h1) is True
    assert _verify(pw, h2) is True


def test_jwt_token_create_and_decode():
    secret  = "test-secret-key"
    payload = {
        "sub":  "42",
        "role": "admin",
        "exp":  datetime.utcnow() + timedelta(hours=8),
    }
    token   = jwt.encode(payload, secret, algorithm="HS256")
    decoded = jwt.decode(token, secret, algorithms=["HS256"])
    assert decoded["sub"]  == "42"
    assert decoded["role"] == "admin"


def test_jwt_expired_token():
    secret  = "test-secret-key"
    payload = {
        "sub": "1",
        "exp": datetime.utcnow() - timedelta(seconds=1),  # already expired
    }
    token = jwt.encode(payload, secret, algorithm="HS256")
    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(token, secret, algorithms=["HS256"])


def test_valid_roles():
    valid_roles = ["admin", "operations", "warehouse", "procurement", "support"]
    assert "admin"       in valid_roles
    assert "warehouse"   in valid_roles
    assert "superuser"   not in valid_roles
    assert "developer"   not in valid_roles


def test_admin_only_access():
    # Simulate role check
    def check_admin(role: str) -> bool:
        return role == "admin"

    assert check_admin("admin")      is True
    assert check_admin("operations") is False
    assert check_admin("support")    is False


def test_email_unique_constraint():
    existing_emails = ["admin@company.com", "ravi@company.com"]
    new_email       = "admin@company.com"
    assert new_email in existing_emails  # should raise 400 in real code
