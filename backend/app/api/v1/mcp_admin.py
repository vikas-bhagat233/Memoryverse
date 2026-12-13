import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.api_keys import DEFAULT_PERMISSIONS, generate_key
from app.core.permissions import Principal
from app.db.base import utcnow
from app.dependencies import get_db, get_principal
from app.models import Agent, ApiKey

router = APIRouter(prefix="/integrations", tags=["integrations"])

MCP_TOOLS = [
    {"name": "search_memory", "description": "Hybrid (vector + BM25) search of shared experiences.", "inputs": {"query": "str", "memory_type": "str?", "limit": "int", "environment": "object?"}},
    {"name": "store_memory", "description": "Store a structured experience (starts unverified).", "inputs": {"title": "str", "content": "str", "memory_type": "str?", "problem": "str?", "solution": "str?", "environment": "object?", "evidence": "list?"}},
    {"name": "report_failure", "description": "Record a failed attempt as failure memory.", "inputs": {"title": "str", "problem": "str", "failed_attempts": "list", "error_message": "str?", "environment": "object?"}},
    {"name": "report_success", "description": "Record a successful strategy.", "inputs": {"title": "str", "problem": "str", "solution": "str", "environment": "object?", "evidence": "list?"}},
    {"name": "validate_memory", "description": "Run an allowlisted deterministic check or request disputed/invalid status.", "inputs": {"memory_id": "uuid", "check_id": "str?", "requested_status": "str?", "evidence": "list?"}},
    {"name": "update_memory", "description": "Update a memory (versioned).", "inputs": {"memory_id": "uuid", "fields": "object"}},
    {"name": "forget_memory", "description": "Delete (hard) or expire a memory.", "inputs": {"memory_id": "uuid", "hard": "bool"}},
    {"name": "get_agent_history", "description": "Execution history permitted for this key.", "inputs": {"limit": "int"}},
    {"name": "record_memory_feedback", "description": "Report whether a retrieved memory helped.", "inputs": {"memory_id": "uuid", "outcome": "helped|failed", "feedback": "str?"}},
    {"name": "get_memory_details", "description": "Full details, evidence, versions and relations.", "inputs": {"memory_id": "uuid"}},
]


class KeyIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    agent_id: uuid.UUID | None = None
    permissions: list[str] = DEFAULT_PERMISSIONS
    expires_in_days: int | None = Field(default=90, ge=1, le=365)


def _user(p: Principal = Depends(get_principal)) -> Principal:
    if p.kind != "user": raise HTTPException(403, "User credentials required")
    p.require("keys:manage"); return p


@router.get("/mcp/status")
def status(_: Principal = Depends(get_principal)):
    s = get_settings()
    return {"server_url": s.resolved_mcp_url, "transport": ["streamable-http", "stdio"], "auth": "X-API-Key header", "tool_count": len(MCP_TOOLS)}


@router.get("/mcp/tools")
def tools(_: Principal = Depends(get_principal)):
    return MCP_TOOLS


@router.get("/api-keys")
def list_keys(p: Principal = Depends(_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(ApiKey).where(ApiKey.workspace_id == p.workspace_id, ApiKey.revoked == False).order_by(ApiKey.created_at.desc())).all()  # noqa: E712
    return [{"id": str(k.id), "name": k.name, "prefix": k.key_prefix, "agent_id": str(k.agent_id) if k.agent_id else None, "permissions": k.permissions, "expires_at": k.expires_at} for k in rows]


@router.post("/api-keys", status_code=201)
def create_key(body: KeyIn, p: Principal = Depends(_user), db: Session = Depends(get_db)):
    if body.agent_id:
        a = db.get(Agent, body.agent_id)
        if not a or a.workspace_id != p.workspace_id: raise HTTPException(400, "agent_id not in workspace")
    allowed = set(DEFAULT_PERMISSIONS)
    perms = [x for x in body.permissions if x in allowed]  # keys can never get agent:manage / keys:manage
    raw, prefix, h = generate_key()
    k = ApiKey(workspace_id=p.workspace_id, agent_id=body.agent_id, name=body.name, key_prefix=prefix, key_hash=h, permissions=perms,
               expires_at=utcnow() + timedelta(days=body.expires_in_days) if body.expires_in_days else None)
    db.add(k); db.commit()
    return {"id": str(k.id), "name": k.name, "api_key": raw, "note": "Store this key now; it is never shown again."}


@router.delete("/api-keys/{key_id}", status_code=204)
def revoke(key_id: uuid.UUID, p: Principal = Depends(_user), db: Session = Depends(get_db)):
    k = db.get(ApiKey, key_id)
    if not k or k.workspace_id != p.workspace_id: raise HTTPException(404, "Key not found")
    k.revoked = True; db.commit()
