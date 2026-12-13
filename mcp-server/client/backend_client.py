"""Thin HTTP client to the MemoryVerse backend. All business logic and authorization live in the backend;
the MCP server only forwards the caller's own API key, so identity/workspace come from credentials."""
import httpx
from mcp.server.fastmcp import Context

from config import get_settings


def api_key_from(ctx: Context) -> str:
    try:
        req = getattr(ctx.request_context, "request", None)
    except ValueError:  # no active request (e.g. direct invocation in tests)
        req = None
    key = req.headers.get("x-api-key") if req is not None else None
    key = key or get_settings().mcp_default_api_key
    if not key:
        raise ValueError("Missing X-API-Key header (or MCP_DEFAULT_API_KEY for stdio)")
    return key


async def call(ctx: Context, method: str, path: str, *, json=None, params=None):
    async with httpx.AsyncClient(base_url=get_settings().backend_url, timeout=30) as c:
        r = await c.request(method, path, json=json, params=params, headers={"X-API-Key": api_key_from(ctx)})
    if r.status_code >= 400:
        try: detail = r.json().get("detail", r.text)
        except Exception: detail = r.text
        raise ValueError(f"MemoryVerse API {r.status_code}: {detail}")
    return r.json() if r.content else {"ok": True}
