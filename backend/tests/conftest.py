import os

os.environ.update({"DATABASE_URL": "sqlite://", "JWT_SECRET": "test-secret-key-for-hs256-at-least-32-bytes!", "VECTOR_BACKEND": "memory",
                   "EMBEDDING_BACKEND": "hash", "OPENROUTER_API_KEY": "", "OPENROUTER_MODEL": ""})
import pytest
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import engine
from app.main import app


@pytest.fixture(autouse=True)
def fresh():
    from app.vector.client import get_vector_store
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine)
    get_vector_store().rows.clear()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def register(client, email="a@example.com"):
    r = client.post("/api/auth/register", json={"name": "A", "email": email, "password": "password123"})
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


@pytest.fixture
def auth(client):
    return register(client)


def make_agent(client, auth, name, typ):
    r = client.post("/api/agents", json={"name": name, "agent_type": typ}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()
