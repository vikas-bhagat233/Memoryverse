"""External MCP client demo (Stage 5). Requires: pip install "mcp>=1.9,<2" httpx
Run against a live stack:  python scripts/demo_mcp_client.py
Flow: register user -> create Agent A/B -> A solves task (REST) -> B's API key searches memory through MCP."""
import asyncio, json, os, uuid
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

API = os.getenv("API_URL", "http://localhost:8000")
MCP_URL = os.getenv("MCP_URL", "http://localhost:8001/mcp")


async def main():
    async with httpx.AsyncClient(base_url=API, timeout=60) as h:
        email = f"mcp-demo-{uuid.uuid4().hex[:6]}@example.com"
        tok = (await h.post("/api/auth/register", json={"name": "MCP Demo", "email": email, "password": "demo-password-123"})).json()["access_token"]
        auth = {"Authorization": f"Bearer {tok}"}
        a = (await h.post("/api/agents", json={"name": "Agent A", "agent_type": "coding"}, headers=auth)).json()
        b = (await h.post("/api/agents", json={"name": "Agent B (external MCP client)", "agent_type": "debugging"}, headers=auth)).json()
        key = (await h.post("/api/integrations/api-keys", json={"name": "agent-b", "agent_id": b["id"]}, headers=auth)).json()["api_key"]
        sc = (await h.get("/api/agents/scenarios", headers=auth)).json()
        ex = (await h.post(f"/api/agents/{a['id']}/execute", json={"task": sc[0]["task"], "scenario_id": sc[0]["id"]}, headers=auth)).json()
        print(f"Agent A solved: success={ex['success']} tool_calls={ex['tool_calls']} memories={ex['generated_memory_ids']}")

    async with streamablehttp_client(MCP_URL, headers={"X-API-Key": key}) as (r, w, _):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("MCP tools:", sorted(t.name for t in (await s.list_tools()).tools))
            res = await s.call_tool("search_memory", {"query": sc[1]["task"], "limit": 3})
            sc_ = getattr(res, "structuredContent", None)
            hits = sc_["result"] if sc_ and "result" in sc_ else [json.loads(c.text) for c in res.content]
            for hit in hits:
                print(f"search_memory -> {hit['title']} | {hit['verification_status']} | score={hit['score']} | by agent {hit['source_agent_id']}")
            if hits:
                d = await s.call_tool("record_memory_feedback", {"memory_id": hits[0]["memory_id"], "outcome": "helped", "feedback": "demo"})
                print("record_memory_feedback ->", d.content[0].text[:80])
            if hits:
                d = await s.call_tool("get_memory_details", {"memory_id": hits[0]["memory_id"]})
                det = json.loads(d.content[0].text)
                print("get_memory_details -> evidence:", [(e["source"], e["passed"]) for e in det["evidence"]], "| reuse_history:", len(det["reuse_history"]))

asyncio.run(main())
