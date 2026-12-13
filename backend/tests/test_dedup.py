from tests.test_memories import M


def test_semantic_merge_same_solution(client, auth):
    base = {**M, "memory_type": "procedural", "successful_solution": "use service name db", "solution_data": {"rule": "r1"}}
    client.post("/api/memories", json=base, headers=auth)
    near = {**base, "content": base["content"] + " ", "title": base["title"] + "!", "tags": ["extra"]}  # different hash, same meaning
    r = client.post("/api/memories", json=near, headers=auth).json()
    assert r["action"] == "merged" and r["memory"]["version"] == 2 and "extra" in r["memory"]["tags"]
    assert client.get("/api/memories", headers=auth).json()["total"] == 1


def test_conflict_flagged_not_overwritten(client, auth):
    a = {**M, "memory_type": "procedural", "successful_solution": "do X", "solution_data": {"rule": "r1"}}
    b = {**a, "title": a["title"] + "!", "successful_solution": "do Y", "solution_data": {"rule": "r2"}}
    client.post("/api/memories", json=a, headers=auth)
    rb = client.post("/api/memories", json=b, headers=auth).json()
    assert rb["action"] == "created"
    assert client.get("/api/memories", headers=auth).json()["total"] == 2
    d = client.get(f"/api/memories/{rb['memory']['id']}", headers=auth).json()
    assert any(r["type"] == "contradicts" for r in d["related"]) and d["memory"]["contradiction_group_id"]


def test_different_environment_is_not_merged(client, auth):
    base = {**M, "memory_type": "procedural", "successful_solution": "s", "solution_data": {"rule": "r1"}}
    client.post("/api/memories", json=base, headers=auth)
    other = {**base, "title": base["title"] + "?", "environment": {"language": "go"}}
    assert client.post("/api/memories", json=other, headers=auth).json()["action"] == "created"
