# MCP integration

Server: `mcp-server/server.py` (official Python SDK, `FastMCP`, `mcp>=1.9,<2`). Streamable HTTP at `http://localhost:8001/mcp`; stdio with `python server.py --stdio`.

**Auth.** Create a key in the UI (MCP Integration page) or `POST /api/integrations/api-keys` (optionally bound to an agent). Send it as header `X-API-Key`. The key decides the workspace, agent identity and permissions (`memory:read|write|validate|delete`, `history:read`); client-supplied agent ids are ignored. Keys are stored hashed and shown once.

## Client configs
Claude Code:
```
claude mcp add --transport http memoryverse http://localhost:8001/mcp --header "X-API-Key: mv_..."
```
Generic JSON (clients that support streamable HTTP + headers):
```json
{"mcpServers": {"memoryverse": {"type": "http", "url": "http://localhost:8001/mcp", "headers": {"X-API-Key": "mv_..."}}}}
```
stdio: `MCP_DEFAULT_API_KEY=mv_... BACKEND_URL=http://localhost:8000 python mcp-server/server.py --stdio`

## Tools
`search_memory`, `store_memory`, `report_failure`, `report_success`, `validate_memory`, `update_memory`, `forget_memory`, `get_agent_history`, `record_memory_feedback`, `get_memory_details`.
Notes: results are untrusted reference data; `store_memory` starts `unverified`; `validate_memory` can only reach `verified` through a server-side `check_id` (e.g. `compose_db_url`) — clients may request `disputed`/`invalid`/`unverified`.

## External client demo
`python scripts/demo_mcp_client.py` (needs `pip install "mcp>=1.9,<2" httpx`; stack running). It registers a user, makes two agents, lets Agent A solve a task, then connects over MCP with Agent B's key, lists tools, calls `search_memory`, `record_memory_feedback`, `get_memory_details`.
