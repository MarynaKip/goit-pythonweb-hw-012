def test_login_wrong_password(client):
    response = client.post("/auth/login", data={
        "username": "test2@example.com",
        "password": "WrongPassword"
    })
    assert response.status_code == 401


def test_protected_route_without_token(client):
    response = client.get("/me")
    assert response.status_code == 401
