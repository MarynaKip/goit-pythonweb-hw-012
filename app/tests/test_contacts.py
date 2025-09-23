def test_create_contact(client):
    client.post("/auth/register", json={"email": "contact@example.com", "password": "pw"})
    login_resp = client.post("/auth/login", data={"username": "contact@example.com", "password": "pw"})
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    resp = client.post(
        "/contacts/",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "John",
            "last_name": "Doe",
            "email": "johndoe@example.com",
            "phone": "1234567890",
            "birthday": "1990-01-01",
            "additional_data": "Friend",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["first_name"] == "John"
    assert data["last_name"] == "Doe"
