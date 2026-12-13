import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.agents.scenarios import list_scenarios
from app.core.permissions import Principal
from app.dependencies import get_db, get_principal
from app.models import Agent, AuditLog
from app.schemas.agent import AgentCreate, AgentOut, AgentUpdate, ExecuteIn
from app.schemas.execution import ExecutionOut
from app.services.agent_service import agent_stats, get_agent
from app.services.execution_service import run_agent

router = APIRouter(prefix="/agents", tags=["agents"])


@router.get("/scenarios")
def scenarios(_: Principal = Depends(get_principal)):
    return list_scenarios()


@router.get("")
def list_agents(p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("memory:read")
    stats = agent_stats(db, p.workspace_id)
    rows = db.scalars(select(Agent).where(Agent.workspace_id == p.workspace_id).order_by(Agent.created_at)).all()
    return [{**AgentOut.model_validate(a).model_dump(mode="json"), "stats": stats.get(str(a.id), {})} for a in rows]


@router.post("", response_model=AgentOut, status_code=201)
def create_agent(body: AgentCreate, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("agent:manage")
    a = Agent(workspace_id=p.workspace_id, **body.model_dump())
    db.add(a)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An agent with this name already exists in this workspace")
    db.add(AuditLog(workspace_id=p.workspace_id, actor_id=p.actor, action="agent.create", resource_id=str(a.id)))
    db.commit()
    return a


@router.get("/{agent_id}", response_model=AgentOut)
def read_agent(agent_id: uuid.UUID, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    return get_agent(db, p.workspace_id, agent_id)


@router.patch("/{agent_id}", response_model=AgentOut)
def patch_agent(agent_id: uuid.UUID, body: AgentUpdate, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("agent:manage")
    a = get_agent(db, p.workspace_id, agent_id)
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(a, k, v)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "An agent with this name already exists in this workspace")
    return a


@router.delete("/{agent_id}", status_code=204)
def delete_agent(agent_id: uuid.UUID, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("agent:manage")
    db.delete(get_agent(db, p.workspace_id, agent_id)); db.commit()


@router.post("/{agent_id}/execute", response_model=ExecutionOut)
def execute(agent_id: uuid.UUID, body: ExecuteIn, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("agent:execute")
    a = get_agent(db, p.workspace_id, agent_id)
    if a.status != "active":
        raise HTTPException(409, "Agent is inactive")
    return run_agent(db, p, a, body)
