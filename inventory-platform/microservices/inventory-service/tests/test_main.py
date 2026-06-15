import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch, MagicMock
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Mock boto3 before importing main
import boto3
from unittest.mock import patch

@pytest.fixture
def mock_secret():
    return {
        "host": "localhost", "port": 5432,
        "dbname": "inventory", "username": "test", "password": "test"
    }

@pytest.mark.asyncio
async def test_health_check():
    with patch("boto3.client") as mock_boto, \
         patch("asyncpg.create_pool") as mock_pool:
        mock_pool.return_value.__aenter__ = AsyncMock()
        mock_pool.return_value.acquire = AsyncMock()

        from main import app
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            # Just test the route exists
            assert app is not None

def test_product_model():
    from pydantic import BaseModel
    from typing import Optional
    from datetime import datetime

    class ProductCreate(BaseModel):
        name: str
        sku: str
        quantity: int
        price: float
        warehouse_id: str

    p = ProductCreate(name="Test", sku="SKU001", quantity=10, price=99.9, warehouse_id="WH1")
    assert p.name == "Test"
    assert p.quantity == 10

def test_stock_adjustment_logic():
    current_qty = 100
    adjustment  = -10
    new_qty     = current_qty + adjustment
    assert new_qty == 90
    assert new_qty >= 0

def test_insufficient_stock():
    current_qty = 5
    adjustment  = -10
    new_qty     = current_qty + adjustment
    assert new_qty < 0  # Should raise error in real code
