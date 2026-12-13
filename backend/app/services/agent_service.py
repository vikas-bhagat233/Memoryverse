import uuid

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Agent, Execution, Memory


def get_agent(db: Session, workspace_id: uuid.UUID, agent_id: uuid.UUID) -> Agent:
    a = db.get(Agent, agent_id)
    if not a or a.workspace_id != workspace_id:
        raise HTTPException(404, "Agent not found")
    return a


def agent_stats(db: Session, workspace_id: uuid.UUID) -> dict[str, dict]:
    """Real per-agent statistics computed from execution and memory records."""
    stats: dict[str, dict] = {}
    for a in db.scalars(select(Agent).where(Agent.workspace_id == workspace_id)).all():
        ex = db.scalars(select(Execution).where(Execution.agent_id == a.id)).all()
        n = len(ex)
        retrieved = {m for e in ex for m in (e.retrieved_memory_ids or [])}
        stats[str(a.id)] = {
            "tasks_completed": n, "successful": sum(e.success for e in ex),
            "success_rate": round(sum(e.success for e in ex) / n, 3) if n else None,
            "avg_execution_time": round(sum(e.execution_time for e in ex) / n, 4) if n else None,
            "avg_tool_calls": round(sum(e.tool_calls for e in ex) / n, 2) if n else None,
            "input_tokens": sum(e.input_tokens for e in ex), "output_tokens": sum(e.output_tokens for e in ex),
            "memories_contributed": db.scalar(select(func.count()).select_from(Memory).where(Memory.source_agent_id == a.id)) or 0,
            "memories_retrieved": len(retrieved),
        }
    return stats
