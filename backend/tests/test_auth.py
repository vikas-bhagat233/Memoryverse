from tests.conftest import register


def test_register_login_me(client):
    h = register(client)
    assert client.get("/api/auth/me", headers=h).json()["email"] == "a@example.com"
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"}).status_code == 200
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "wrong-password"}).status_code == 401


def test_requires_auth(client):
    assert client.get("/api/memories").status_code == 401
    assert client.get("/api/memories", headers={"X-API-Key": "mv_bogus"}).status_code == 401


def test_duplicate_email_and_validation(client):
    register(client)
    assert client.post("/api/auth/register", json={"name": "A", "email": "a@example.com", "password": "password123"}).status_code == 409
    assert client.post("/api/auth/register", json={"name": "A", "email": "bad", "password": "x"}).status_code == 422


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/health/ready").status_code == 200
