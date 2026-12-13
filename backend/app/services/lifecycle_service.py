"""Lifecycle automation: expiry, archiving of stale/low-value memories, and vector re-sync after partial failures."""
import logging
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.models import Memory
from app.services.memory_service import MemoryService

log = logging.getLogger(__name__)


def expire_due(db: Session) -> int:
    rows = db.scalars(select(Memory).where(Memory.expires_at.is_not(None), Memory.expires_at < utcnow(), Memory.archived == False)).all()  # noqa: E712
    svc = MemoryService(db)
    for m in rows:
        m.archived = True; svc.index(m)
    db.commit()
    return len(rows)


def archive_stale(db: Session, days: int = 180) -> int:
    """Archive unverified memories never accessed within `days`. Verified memories are kept."""
    cutoff = utcnow() - timedelta(days=days)
    rows = db.scalars(select(Memory).where(Memory.archived == False, Memory.verification_status != "verified", Memory.updated_at < cutoff)).all()  # noqa: E712
    svc = MemoryService(db)
    archived = 0
    for m in rows:
        if not m.last_accessed_at or m.last_accessed_at.replace(tzinfo=m.last_accessed_at.tzinfo or utcnow().tzinfo) < cutoff:
            m.archived = True; svc.index(m); archived += 1
    db.commit()
    return archived


def retry_pending_sync(db: Session, workspace_id=None) -> dict:
    svc = MemoryService(db)
    q = select(Memory).where(Memory.vector_sync_status.in_(["pending", "delete_pending"]))
    if workspace_id: q = q.where(Memory.workspace_id == workspace_id)
    synced = deleted = failed = 0
    for m in db.scalars(q).all():
        if m.vector_sync_status == "delete_pending":
            try:
                svc.store.delete(m.workspace_id, m.id); db.delete(m); deleted += 1
            except Exception:
                failed += 1
        elif svc.index(m):
            synced += 1
        else:
            failed += 1
    db.commit()
    return {"synced": synced, "deleted": deleted, "failed": failed}
