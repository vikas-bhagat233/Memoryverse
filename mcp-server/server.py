"""MemoryVerse MCP server (official Python MCP SDK, FastMCP). 10 tools.
HTTP:  python server.py            -> streamable HTTP at http://HOST:PORT/mcp  (clients send X-API-Key)
stdio: python server.py --stdio    -> for local clients; set MCP_DEFAULT_API_KEY"""
import sys

from mcp.server.fastmcp import FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse

from config import get_settings
from tools import forget_memory, search_memory, store_memory, update_memory, validate_memory

s = get_settings()
# When bound to 0.0.0.0 (Docker / Render), external hostnames (e.g. *.onrender.com) hit the server.
transport_security = (
    TransportSecuritySettings(enable_dns_rebinding_protection=False)
    if s.mcp_host == "0.0.0.0"
    else None
)
mcp = FastMCP(
    "MemoryVerse",
    instructions="Shared, verified experience memory for AI agents. Search before solving; report outcomes after.",
    host=s.mcp_host,
    port=s.mcp_port,
    transport_security=transport_security,
)
for mod in (search_memory, store_memory, validate_memory, update_memory, forget_memory):
    mod.register(mcp)


@mcp.custom_route("/", methods=["GET"])
async def root(_: Request) -> JSONResponse:
    return JSONResponse({"name": "MemoryVerse MCP", "status": "ok", "mcp_endpoint": "/mcp"})


@mcp.custom_route("/health", methods=["GET"])
async def health(_: Request) -> JSONResponse:
    return JSONResponse({"status": "ok"})


if __name__ == "__main__":
    mcp.run(transport="stdio" if "--stdio" in sys.argv else "streamable-http")
