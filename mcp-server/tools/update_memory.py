from mcp.server.fastmcp import Context, FastMCP

from client.backend_client import call


def register(mcp: FastMCP):
    @mcp.tool()
    async def update_memory(memory_id: str, fields: dict, ctx: Context) -> dict:
        """Update allowed fields (title, content, problem, error_message, successful_solution, root_cause, environment, tags,
        visibility, archived, expires_at). Version history is preserved; editing content resets 'verified' to 'unverified'."""
        return await call(ctx, "PATCH", f"/api/memories/{memory_id}", json=fields)

    @mcp.tool()
    async def get_memory_details(memory_id: str, ctx: Context) -> dict:
        """Full memory with evidence, reuse history, versions and related memories."""
        return await call(ctx, "GET", f"/api/memories/{memory_id}")
