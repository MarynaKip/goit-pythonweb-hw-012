from fastapi.testclient import TestClient
from app.main import app
from unittest.mock import patch

client = TestClient(app)


def create_and_login(email: str, password: str = "StrongPass123"):
    # реєстрація
    client.post("/auth/register", json={
        "email": email,
        "password": password
    })
    # логін
    login = client.post("/auth/login", data={
        "username": email,
        "password": password
    })
    assert login.status_code == 200, f"Login failed: {login.text}"
    return login.json()["access_token"]


def test_get_current_user():
    token = create_and_login("test5@example.com")

    response = client.get("/me", headers={
        "Authorization": f"Bearer {token}"
    })

    assert response.status_code == 200
    assert response.json()["email"] == "test5@example.com"


# def test_update_avatar():
#     token = create_and_login("test6@example.com")

#     # створимо фейкову картинку, якщо її нема
#     with open("app/tests/test_avatar.png", "wb") as f:
#         f.write(b"\x89PNG\r\n\x1a\n")  # мінімальний PNG-хедер

#     with open("app/tests/test_avatar.png", "rb") as f:
#         response = client.post(
#             "/auth/avatar",
#             headers={"Authorization": f"Bearer {token}"},
#             files={"file": ("test_avatar.png", f, "image/png")}
#         )

#     assert response.status_code == 200, response.text
#     assert "avatar_url" in response.json()

def test_update_avatar():
    token = create_and_login("test6@example.com")

    # Створюємо фейкову картинку
    avatar_path = "app/tests/test_avatar.png"
    with open(avatar_path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")  # мінімальний PNG-хедер

    # Мокаємо cloudinary.uploader.upload
    with patch("app.routers.auth.cloudinary.uploader.upload") as mock_upload:
        mock_upload.return_value = {"secure_url": "https://res.cloudinary.com/fake_avatar.png"}

        with open(avatar_path, "rb") as f:
            response = client.post(
                "/auth/avatar",
                headers={"Authorization": f"Bearer {token}"},
                files={"file": ("test_avatar.png", f, "image/png")}
            )

    assert response.status_code == 200, response.text
    assert response.json()["avatar_url"] == "https://res.cloudinary.com/fake_avatar.png"
