from mcp.server.fastmcp import Context, FastMCP

from client.backend_client import call


def register(mcp: FastMCP):
    @mcp.tool()
    async def store_memory(title: str, content: str, ctx: Context, memory_type: str | None = None, problem: str | None = None,
                           solution: str | None = None, environment: dict | None = None, evidence: list[dict] | None = None) -> dict:
        """Store a structured experience. It starts 'unverified'; client-supplied evidence is recorded but cannot self-verify."""
        return await call(ctx, "POST", "/api/memories", json={"title": title, "content": content, "memory_type": memory_type, "problem": problem,
                                                               "successful_solution": solution, "environment": environment or {}, "evidence": evidence or []})

    @mcp.tool()
    async def report_failure(title: str, problem: str, failed_attempts: list[dict], ctx: Context, error_message: str | None = None, environment: dict | None = None) -> dict:
        """Record a failed execution attempt (failure memory) so other agents avoid repeating it."""
        return await call(ctx, "POST", "/api/memories", json={"title": title, "content": f"Failed attempts for: {problem}", "memory_type": "failure", "problem": problem,
                                                               "error_message": error_message, "failed_attempts": failed_attempts, "environment": environment or {}})

    @mcp.tool()
    async def report_success(title: str, problem: str, solution: str, ctx: Context, environment: dict | None = None, evidence: list[dict] | None = None, steps: list[str] | None = None) -> dict:
        """Record a successful strategy (procedural memory). Use validate_memory afterwards to request a deterministic check."""
        body = "Procedure: " + " ".join(f"{i + 1}) {s}" for i, s in enumerate(steps)) if steps else f"Solution for: {problem}"
        return await call(ctx, "POST", "/api/memories", json={"title": title, "content": body, "memory_type": "procedural", "problem": problem,
                                                               "successful_solution": solution, "environment": environment or {}, "evidence": evidence or []})
