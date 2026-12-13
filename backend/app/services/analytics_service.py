from collections import Counter, defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Agent, Execution, Memory, MemoryFeedback, MemoryRelationship
from app.services.agent_service import agent_stats


def overview(db: Session, ws) -> dict:
    mems = db.scalars(select(Memory).where(Memory.workspace_id == ws, Memory.archived == False)).all()  # noqa: E712
    ex = db.scalars(select(Execution).where(Execution.workspace_id == ws).order_by(Execution.created_at)).all()
    seen, repeated = set(), 0
    for e in ex:  # a failure signature already seen in an earlier execution = a repeated failure
        for sig in e.output.get("failure_signatures", []):
            if sig in seen: repeated += 1
            seen.add(sig)
    growth: Counter = Counter(m.created_at.date().isoformat() for m in mems)
    cum, total = [], 0
    for d in sorted(growth):
        total += growth[d]; cum.append({"date": d, "count": total})
    return {
        "kpis": {"total_memories": len(mems), "connected_agents": db.scalar(select(func.count()).select_from(Agent).where(Agent.workspace_id == ws, Agent.status == "active")) or 0,
                 "verified_memories": sum(m.verification_status == "verified" for m in mems), "memory_reuse_count": sum(m.reuse_count for m in mems),
                 "successful_executions": sum(e.success for e in ex), "total_executions": len(ex), "repeated_failure_count": repeated},
        "memory_growth": cum,
        "recent_activity": [{"type": "execution", "at": e.created_at.isoformat(), "message": f"Execution {'succeeded' if e.success else 'failed'} ({e.tool_calls} tool calls, memory {'on' if e.memory_mode else 'off'})", "id": str(e.id)} for e in ex[-10:]][::-1],
    }


def memory_distribution(db: Session, ws) -> dict:
    mems = db.scalars(select(Memory).where(Memory.workspace_id == ws, Memory.archived == False)).all()  # noqa: E712
    return {"by_type": dict(Counter(m.memory_type for m in mems)), "by_status": dict(Counter(m.verification_status for m in mems))}


def agent_performance(db: Session, ws) -> list[dict]:
    names = {str(a.id): a for a in db.scalars(select(Agent).where(Agent.workspace_id == ws)).all()}
    return [{"agent_id": k, "name": names[k].name, "agent_type": names[k].agent_type, **v} for k, v in agent_stats(db, ws).items()]


def reuse_history(db: Session, ws) -> list[dict]:
    rows = db.execute(select(MemoryFeedback, Memory).join(Memory, Memory.id == MemoryFeedback.memory_id)
                      .where(Memory.workspace_id == ws).order_by(MemoryFeedback.created_at.desc()).limit(50)).all()
    return [{"memory_id": str(m.id), "title": m.title, "agent_id": str(f.agent_id) if f.agent_id else None, "outcome": f.outcome, "at": f.created_at.isoformat()} for f, m in rows]


def network(db: Session, ws, limit: int = 60) -> dict:
    """Nodes/edges built from real DB relationships (contribution, retrieval, similarity, contradiction)."""
    agents = db.scalars(select(Agent).where(Agent.workspace_id == ws)).all()
    mems = db.scalars(select(Memory).where(Memory.workspace_id == ws, Memory.archived == False).order_by(Memory.created_at.desc()).limit(limit)).all()  # noqa: E712
    agent_ids = {str(a.id) for a in agents}
    ids = {str(m.id) for m in mems}
    def _short(s: str, n: int = 58) -> str:
        return s if len(s) <= n else (s[:n - 1].rsplit(" ", 1)[0] or s[:n - 1]) + "…"

    nodes = [{"id": f"a:{a.id}", "kind": "agent", "label": a.name, "agent_type": a.agent_type} for a in agents]
    nodes += [{"id": f"m:{m.id}", "kind": "memory", "label": _short(m.title), "memory_type": m.memory_type, "status": m.verification_status} for m in mems]
    edges = [{"source": f"a:{m.source_agent_id}", "target": f"m:{m.id}", "type": "contributed"} for m in mems if m.source_agent_id and str(m.source_agent_id) in agent_ids]
    pairs = set()
    for e in db.scalars(select(Execution).where(Execution.workspace_id == ws)).all():
        if str(e.agent_id) not in agent_ids:
            continue
        for mid in e.retrieved_memory_ids or []:
            if mid in ids and (e.agent_id, mid) not in pairs:
                pairs.add((e.agent_id, mid)); edges.append({"source": f"a:{e.agent_id}", "target": f"m:{mid}", "type": "retrieved"})
    for r in db.scalars(select(MemoryRelationship)).all():
        if str(r.source_memory_id) in ids and str(r.target_memory_id) in ids:
            edges.append({"source": f"m:{r.source_memory_id}", "target": f"m:{r.target_memory_id}", "type": r.relationship_type})
    return {"nodes": nodes, "edges": edges, "truncated": len(mems) == limit}
