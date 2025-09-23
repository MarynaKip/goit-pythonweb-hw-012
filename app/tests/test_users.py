import pytest
from app.database import SessionLocal
from app import models
from app.auth import get_password_hash

@pytest.fixture(scope="module")
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def test_register_and_login(client):
    response = client.post(
        "/auth/register",
        json={"email": "test3@example.com", "password": "testpassword"},
    )
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["email"] == "test3@example.com"

    response = client.post(
        "/auth/login",
        data={"username": "test3@example.com", "password": "testpassword"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
