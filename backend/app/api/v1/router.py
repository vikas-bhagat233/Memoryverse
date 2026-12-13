from fastapi import APIRouter

from app.api.v1 import agents, analytics, auth, benchmark, executions, mcp_admin, memories, settings, workspaces

api_router = APIRouter(prefix="/api")
for m in (auth, workspaces, agents, memories, executions, analytics, benchmark, mcp_admin, settings):
    api_router.include_router(m.router)
