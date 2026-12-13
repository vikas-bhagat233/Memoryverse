import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.permissions import Principal
from app.dependencies import get_db, get_principal
from app.schemas.common import Page
from app.schemas.memory import FeedbackIn, MemoryCreate, MemoryOut, MemoryUpdate, SearchHit, SearchIn, ValidateIn
from app.services import lifecycle_service
from app.services.memory_service import MemoryService

router = APIRouter(prefix="/memories", tags=["memories"])


@router.get("", response_model=Page[MemoryOut])
def list_memories(q: str | None = None, memory_type: str | None = None, status: str | None = None, agent_id: uuid.UUID | None = None,
                  date_from: datetime | None = None, date_to: datetime | None = None, sort: str = "created_at", order: str = "desc",
                  include_archived: bool = False, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                  p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    items, total = MemoryService(db).list(p, q=q, memory_type=memory_type, status=status, agent_id=agent_id, date_from=date_from,
                                          date_to=date_to, sort=sort, order=order, include_archived=include_archived, page=page, page_size=page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.post("", status_code=201)
def create_memory(body: MemoryCreate, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    m, action = MemoryService(db).store_memory(p, body)
    return {"action": action, "memory": MemoryOut.model_validate(m)}


@router.post("/search", response_model=list[SearchHit])
def search(body: SearchIn, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return [SearchHit(memory=MemoryOut.model_validate(r["memory"]), score=r["score"], components=r["components"]) for r in MemoryService(db).search(p, body)]


@router.post("/sync/retry")
def sync_retry(p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("memory:write")
    return lifecycle_service.retry_pending_sync(db, p.workspace_id)


@router.get("/{memory_id}")
def get_memory(memory_id: uuid.UUID, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return MemoryService(db).details(p, memory_id)


@router.patch("/{memory_id}", response_model=MemoryOut)
def update_memory(memory_id: uuid.UUID, body: MemoryUpdate, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return MemoryService(db).update(p, memory_id, body)


@router.delete("/{memory_id}")
def delete_memory(memory_id: uuid.UUID, hard: bool = True, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return {"result": MemoryService(db).forget(p, memory_id, hard)}


@router.post("/{memory_id}/validate")
def validate(memory_id: uuid.UUID, body: ValidateIn, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    m, result = MemoryService(db).validate(p, memory_id, body)
    return {"memory": MemoryOut.model_validate(m), "check_result": result}


@router.post("/{memory_id}/feedback", response_model=MemoryOut)
def feedback(memory_id: uuid.UUID, body: FeedbackIn, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return MemoryService(db).feedback(p, memory_id, body)
