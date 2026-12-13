"""Pre/post hooks between agents and the shared memory service."""
from app.core.permissions import Principal
from app.schemas.memory import MemoryCreate, SearchIn
from app.services.memory_service import MemoryService


def retrieve(svc: MemoryService, p: Principal, query: str, env: dict, limit: int) -> list[dict]:
    hits = svc.search(p, SearchIn(query=query, limit=limit, environment=env))
    return [{"id": str(h["memory"].id), "title": h["memory"].title, "score": h["score"], "components": h["components"],
             "verification_status": h["memory"].verification_status, "source_agent_id": str(h["memory"].source_agent_id) if h["memory"].source_agent_id else None,
             "environment": h["memory"].environment, "solution_data": h["memory"].solution_data,
             "successful_solution": h["memory"].successful_solution, "memory_type": h["memory"].memory_type} for h in hits]


def save_experience(svc: MemoryService, p: Principal, data: MemoryCreate, trusted_checks, task_id):
    return svc.store_memory(p, data, source_task_id=task_id, trusted_checks=trusted_checks)
