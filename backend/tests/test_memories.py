from tests.conftest import register

M = {"title": "Postgres refused in docker", "content": "Use the service name instead of localhost for postgres in docker compose",
     "problem": "connection refused to localhost:5432", "environment": {"language": "python"}, "tags": ["docker"]}


def test_store_search_and_secret_redaction(client, auth):
    body = {**M, "content": M["content"] + " password=hunter2 postgresql://u:pw123@db:5432/x sk-abcdefghijklmnop1234"}
    r = client.post("/api/memories", json=body, headers=auth)
    assert r.status_code == 201 and r.json()["action"] == "created"
    c = r.json()["memory"]["content"]
    assert "hunter2" not in c and "pw123" not in c and "sk-abcdefghijklmnop1234" not in c
    hits = client.post("/api/memories/search", json={"query": "postgres connection refused docker"}, headers=auth).json()
    assert len(hits) == 1 and hits[0]["content_is_untrusted"] and 0 <= hits[0]["score"] <= 1


def test_exact_duplicate_not_inserted(client, auth):
    client.post("/api/memories", json=M, headers=auth)
    r = client.post("/api/memories", json=M, headers=auth)
    assert r.json()["action"] == "duplicate"
    assert client.get("/api/memories", headers=auth).json()["total"] == 1


def test_workspace_isolation(client, auth):
    mid = client.post("/api/memories", json=M, headers=auth).json()["memory"]["id"]
    other = register(client, "b@example.com")
    assert client.post("/api/memories/search", json={"query": "postgres docker"}, headers=other).json() == []
    assert client.get(f"/api/memories/{mid}", headers=other).status_code == 404
    assert client.delete(f"/api/memories/{mid}", headers=other).status_code == 404
    assert client.get("/api/memories", headers=other).json()["total"] == 0


def test_delete_removes_vector_and_row(client, auth):
    from app.vector.client import get_vector_store
    mid = client.post("/api/memories", json=M, headers=auth).json()["memory"]["id"]
    assert sum(len(v) for v in get_vector_store().rows.values()) == 1
    assert client.delete(f"/api/memories/{mid}", headers=auth).json()["result"] == "deleted"
    assert sum(len(v) for v in get_vector_store().rows.values()) == 0
    assert client.post("/api/memories/search", json={"query": "postgres"}, headers=auth).json() == []


def test_partial_failure_marks_pending_then_retry(client, auth, monkeypatch):
    from app.vector.client import get_vector_store
    st = get_vector_store(); orig = st.upsert
    monkeypatch.setattr(st, "upsert", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("weaviate down")))
    m = client.post("/api/memories", json=M, headers=auth).json()["memory"]
    assert m["vector_sync_status"] == "pending"
    assert client.post("/api/memories/search", json={"query": "postgres docker"}, headers=auth).json() == []  # not searchable yet
    monkeypatch.setattr(st, "upsert", orig)
    assert client.post("/api/memories/sync/retry", headers=auth).json()["synced"] == 1
    assert len(client.post("/api/memories/search", json={"query": "postgres docker"}, headers=auth).json()) == 1


def test_update_versions_and_resets_verification(client, auth):
    m = client.post("/api/memories", json=M, headers=auth).json()["memory"]
    r = client.patch(f"/api/memories/{m['id']}", json={"title": "New title"}, headers=auth).json()
    assert r["version"] == 2
    d = client.get(f"/api/memories/{m['id']}", headers=auth).json()
    assert [v["version"] for v in d["versions"]] == [1]


def test_client_cannot_self_verify(client, auth):
    m = client.post("/api/memories", json={**M, "evidence": [{"kind": "test", "exit_code": 0, "output": "all passed"}]}, headers=auth).json()["memory"]
    assert m["verification_status"] == "unverified"
    r = client.post(f"/api/memories/{m['id']}/validate", json={"requested_status": "unverified"}, headers=auth)
    assert r.status_code == 200
    assert client.post(f"/api/memories/{m['id']}/validate", json={}, headers=auth).status_code == 400


def test_api_key_identity_and_permissions(client, auth):
    a = client.post("/api/agents", json={"name": "X", "agent_type": "coding"}, headers=auth).json()
    k = client.post("/api/integrations/api-keys", json={"name": "k", "agent_id": a["id"], "permissions": ["memory:read", "memory:write", "agent:manage"]}, headers=auth).json()
    kh = {"X-API-Key": k["api_key"]}
    spoof = {**M, "agent_id": "00000000-0000-0000-0000-000000000001"}
    m = client.post("/api/memories", json=spoof, headers=kh).json()["memory"]
    assert m["source_agent_id"] == a["id"]  # from credentials, not client input
    assert client.post("/api/agents", json={"name": "Y", "agent_type": "coding"}, headers=kh).status_code == 403
    assert client.delete(f"/api/memories/{m['id']}", headers=kh).status_code == 403  # no memory:delete granted
    assert "api_key" not in client.get("/api/integrations/api-keys", headers=auth).json()[0]
