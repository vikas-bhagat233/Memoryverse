from app.models import Memory, Workspace


def test_benchmark_isolation_and_measured_results(client, auth):
    r = client.post("/api/evaluation/run", json={"repeats": 2}, headers=auth)
    assert r.status_code == 200, r.text
    res = r.json()["results"]
    assert res["measured"] and res["isolation"]["baseline_memory_calls"] == [0, 0] and res["isolation"]["baseline_memories_retrieved"] == [0, 0]
    agg = res["aggregate"]
    assert agg["tool_calls"]["with_memory"] < agg["tool_calls"]["without_memory"]
    assert all(run["baseline"]["success"] and run["with_memory"]["success"] for run in res["runs"])
    assert res["retrieval_effectiveness"] == 1.0
    assert "scripted" in res["strategy_sources"]
    # no contamination of the user's real workspace, temp memories cleaned up
    assert client.get("/api/memories", headers=auth).json()["total"] == 0
    from app.db.session import SessionLocal
    from app.vector.client import get_vector_store
    with SessionLocal() as db:
        assert db.query(Memory).count() == 0
        assert db.query(Workspace).filter(Workspace.is_benchmark == True).count() == 2  # noqa: E712
    assert not any(get_vector_store().rows.values())
    assert client.get(f"/api/evaluation/results/{r.json()['id']}", headers=auth).status_code == 200


def test_unknown_scenario(client, auth):
    assert client.post("/api/evaluation/run", json={"scenario_learn": "nope"}, headers=auth).status_code == 400
