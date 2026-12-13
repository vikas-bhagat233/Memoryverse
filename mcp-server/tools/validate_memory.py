from mcp.server.fastmcp import Context, FastMCP

from client.backend_client import call


def register(mcp: FastMCP):
    @mcp.tool()
    async def validate_memory(memory_id: str, ctx: Context, check_id: str | None = None, requested_status: str | None = None, evidence: list[dict] | None = None) -> dict:
        """Attach evidence / run an allowlisted deterministic server-side check (e.g. 'compose_db_url').
        Only a passing server-side check can set 'verified'. requested_status may be 'disputed', 'invalid' or 'unverified'."""
        return await call(ctx, "POST", f"/api/memories/{memory_id}/validate", json={"check_id": check_id, "requested_status": requested_status, "evidence": evidence or []})

    @mcp.tool()
    async def record_memory_feedback(memory_id: str, outcome: str, ctx: Context, feedback: str | None = None) -> dict:
        """Report whether a retrieved memory helped ('helped') or not ('failed'); updates ranking feedback."""
        return await call(ctx, "POST", f"/api/memories/{memory_id}/feedback", json={"outcome": outcome, "feedback": feedback})
