from mcp.server.fastmcp import Context, FastMCP

from client.backend_client import call


def register(mcp: FastMCP):
    @mcp.tool()
    async def forget_memory(memory_id: str, ctx: Context, hard: bool = True) -> dict:
        """Delete a memory (hard=true, removes the vector record too) or expire it (hard=false). Needs memory:delete permission."""
        return await call(ctx, "DELETE", f"/api/memories/{memory_id}", params={"hard": str(hard).lower()})

    @mcp.tool()
    async def get_agent_history(ctx: Context, limit: int = 20) -> dict:
        """Execution history visible to this API key (agent-bound keys see only their own agent's history)."""
        return await call(ctx, "GET", "/api/executions", params={"page_size": max(1, min(limit, 100))})
