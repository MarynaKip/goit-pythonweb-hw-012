import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.auth.dependencies import redis_client
from app.models import User, Contact

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c

@pytest.fixture(scope="function")
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.fixture(autouse=True)
def clear_cache():
    redis_client.flushdb()
    yield
    redis_client.flushdb()

@pytest.fixture(autouse=True)
def clear_db(db):
    db.query(Contact).delete()
    db.query(User).delete()
    db.commit()
