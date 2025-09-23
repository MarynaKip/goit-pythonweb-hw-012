from app.auth.dependencies import redis_client
from app.models import User
from app.database import SessionLocal
from datetime import datetime, timedelta

def test_get_user_from_cache(db):
    user = User(email="cached@example.com", role="user", hashed_password="hashed")
    db.add(user)
    db.commit()
    db.refresh(user)

    redis_client.set(f"user:{user.id}", '{"id":%d,"email":"%s","role":"user"}' % (user.id, user.email))
    
    from app.auth.dependencies import get_user_from_cache
    cached_user = get_user_from_cache(user.id, db)
    assert cached_user.email == "cached@example.com"

def test_request_reset_password(client, db):
    client.post("/auth/register", json={"email": "reset@example.com", "password": "pw"})
    resp = client.post("/auth/request-password-reset?email=reset@example.com")
    assert resp.status_code == 200

def test_require_admin_allows_only_admin(db):
    user = User(email="user@example.com", role="user", hashed_password="hashed")
    admin = User(email="admin@example.com", role="admin", hashed_password="hashed")
    db.add_all([user, admin])
    db.commit()
    db.refresh(user)
    db.refresh(admin)

    from app.auth import require_admin
    from fastapi import HTTPException
    import pytest
    with pytest.raises(HTTPException):
        require_admin(user)

    assert require_admin(admin) == admin

