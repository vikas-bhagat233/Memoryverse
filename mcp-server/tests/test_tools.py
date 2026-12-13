import asyncio
import os

os.environ["MCP_DEFAULT_API_KEY"] = "mv_test"
import httpx
import pytest

import client.backend_client as bc
from server import mcp


def test_ten_tools_registered():
    names = {t.name for t in asyncio.run(mcp.list_tools())}
    assert names == {"search_memory", "store_memory", "report_failure", "report_success", "validate_memory", "update_memory",
                     "forget_memory", "get_agent_history", "record_memory_feedback", "get_memory_details"}


def test_forwards_caller_key_and_surfaces_errors(monkeypatch):
    seen = {}
    def handler(req: httpx.Request):
        seen["key"] = req.headers.get("x-api-key")
        return httpx.Response(403, json={"detail": "Missing permission: memory:delete"})
    real = httpx.AsyncClient
    monkeypatch.setattr(bc.httpx, "AsyncClient", lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    with pytest.raises(Exception) as e:
        asyncio.run(mcp.call_tool("forget_memory", {"memory_id": "00000000-0000-0000-0000-000000000000"}))
    assert seen["key"] == "mv_test" and "memory:delete" in str(e.value)
