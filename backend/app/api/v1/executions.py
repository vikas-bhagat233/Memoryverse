import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Principal
from app.dependencies import get_db, get_principal
from app.models import Execution, Task
from app.schemas.common import Page
from app.schemas.execution import ExecutionOut, TaskOut
from app.utils.pagination import paginate

router = APIRouter(tags=["executions"])


@router.get("/tasks", response_model=Page[TaskOut])
def tasks(page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("history:read")
    items, total = paginate(db, select(Task).where(Task.workspace_id == p.workspace_id).order_by(Task.created_at.desc()), page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/tasks/{task_id}", response_model=TaskOut)
def task(task_id: uuid.UUID, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("history:read")
    t = db.get(Task, task_id)
    if not t or t.workspace_id != p.workspace_id:
        raise HTTPException(404, "Task not found")
    return t


@router.get("/executions", response_model=Page[ExecutionOut])
def executions(agent_id: uuid.UUID | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
               p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("history:read")
    st = select(Execution).where(Execution.workspace_id == p.workspace_id).order_by(Execution.created_at.desc())
    if p.agent_id:  # agent-bound API keys only see their own history
        st = st.where(Execution.agent_id == p.agent_id)
    elif agent_id:
        st = st.where(Execution.agent_id == agent_id)
    items, total = paginate(db, st, page, page_size)
    return Page(items=items, total=total, page=page, page_size=page_size)


@router.get("/executions/{execution_id}", response_model=ExecutionOut)
def execution(execution_id: uuid.UUID, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("history:read")
    e = db.get(Execution, execution_id)
    if not e or e.workspace_id != p.workspace_id or (p.agent_id and e.agent_id != p.agent_id):
        raise HTTPException(404, "Execution not found")
    return e
