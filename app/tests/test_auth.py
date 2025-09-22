from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_register_user(client):
    response = client.post("/auth/register", json={
        "email": "test4@example.com",
        "password": "StrongPass123"
    })
    assert response.status_code == 201
    assert "id" in response.json()
    assert response.json()["email"] == "test4@example.com"


def test_login_user(client):
    response = client.post("/auth/login", data={
        "username": "test3@example.com",
        "password": "StrongPass123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

