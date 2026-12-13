from app.config import Settings


def test_database_url_normalization():
    s1 = Settings(database_url="postgres://u:p@host:5432/db", jwt_secret="a" * 32)
    assert s1.database_url == "postgresql+psycopg2://u:p@host:5432/db"

    s2 = Settings(database_url="postgresql://u:p@host:5432/db", jwt_secret="a" * 32)
    assert s2.database_url == "postgresql+psycopg2://u:p@host:5432/db"

    s3 = Settings(database_url="sqlite:///./dev.db", jwt_secret="a" * 32)
    assert s3.database_url == "sqlite:///./dev.db"


def test_cors_origins_and_mcp_public_url():
    s = Settings(
        database_url="sqlite://",
        jwt_secret="a" * 32,
        frontend_url=" https://app.vercel.app/ , https://app.netlify.app/ ",
        mcp_public_url="memoryverse-mcp.onrender.com/",
    )
    assert s.cors_origins == ["https://app.vercel.app", "https://app.netlify.app"]
    assert s.resolved_mcp_url == "https://memoryverse-mcp.onrender.com/mcp"


def test_root_and_health_endpoints(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    h = client.get("/health")
    assert h.status_code == 200
    assert h.json() == {"status": "ok"}
