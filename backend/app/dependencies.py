import uuid
from datetime import timezone
from typing import Iterator

from fastapi import Depends, Header, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.api_keys import hash_key
from app.core.permissions import ALL_PERMISSIONS, Principal
from app.core.security import decode_access_token
from app.db.base import utcnow
from app.db.session import SessionLocal
from app.models import ApiKey, User, Workspace

bearer = HTTPBearer(auto_error=False)


def get_db() -> Iterator[Session]:
    with SessionLocal() as db:
        yield db


def get_principal(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    x_api_key: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> Principal:
    if x_api_key:
        key = db.scalar(select(ApiKey).where(ApiKey.key_hash == hash_key(x_api_key)))
        exp = key.expires_at.replace(tzinfo=key.expires_at.tzinfo or timezone.utc) if key and key.expires_at else None
        if not key or key.revoked or (exp and exp < utcnow()):
            raise HTTPException(401, "Invalid or expired API key")
        return Principal(workspace_id=key.workspace_id, kind="api_key", agent_id=key.agent_id,
                         permissions=set(key.permissions) & ALL_PERMISSIONS)
    if creds:
        sub = decode_access_token(creds.credentials)
        if sub:
            try:
                uid = uuid.UUID(sub)
            except ValueError:
                uid = None
            if uid:
                user = db.get(User, uid)
                ws = db.scalar(select(Workspace).where(Workspace.owner_id == uid, Workspace.is_benchmark == False)  # noqa: E712
                               .order_by(Workspace.created_at))
                if user and ws:
                    return Principal(workspace_id=ws.id, kind="user", user_id=user.id, permissions=set(ALL_PERMISSIONS))
    raise HTTPException(401, "Not authenticated")
