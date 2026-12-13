import dataclasses
import time

from sqlalchemy.orm import Session

from app.agents.graph import Ctx, build_graph
from app.agents.llm import LLM
from app.agents.scenarios import SCENARIOS
from app.config import get_settings
from app.core.permissions import Principal
from app.db.base import utcnow
from app.models import Agent, Execution, Task
from app.schemas.agent import ExecuteIn
from app.services.memory_service import MemoryService
from app.utils.sanitize import sanitize_obj


def run_agent(db: Session, p: Principal, agent: Agent, req: ExecuteIn, svc: MemoryService | None = None) -> Execution:
    s = get_settings()
    ap = dataclasses.replace(p, agent_id=agent.id)  # acts as this agent: contributions/feedback are attributed to it
    svc = svc or MemoryService(db)
    task = Task(workspace_id=p.workspace_id, agent_id=agent.id, input=sanitize_obj(req.task), status="running")
    db.add(task); db.commit()
    scenario = SCENARIOS.get(req.scenario_id) if req.scenario_id else None
    llm = LLM(req.model_name or agent.model_name or None)
    ctx = Ctx(svc=svc, principal=ap, agent=agent, llm=llm, task_id=task.id, max_attempts=s.agent_max_retries + 1, timeout=s.agent_timeout_seconds)
    init = {"task": req.task, "agent_type": agent.agent_type, "scenario_id": req.scenario_id, "context": req.context,
            "memory_enabled": req.memory_enabled, "memory_limit": req.memory_limit,
            "env": scenario["environment"] if scenario else {}, "config": scenario["config"] if scenario else {},
            "events": [], "failed_attempts": [], "generated_memory_ids": [], "tool_calls": 0, "retries": 0,
            "input_tokens": 0, "output_tokens": 0, "memory_calls": 0, "retrieved": [], "reuse_failed_ids": []}
    t0 = time.perf_counter(); error = None
    try:
        if not scenario and agent.agent_type != "research":
            raise ValueError("Select a scenario (tool-verified tasks). Free-form tasks without a verifiable tool are not executed.")
        out = build_graph(ctx).invoke(init, {"recursion_limit": 25})
    except Exception as e:  # recorded, not hidden
        out, error = {**init, "success": False}, f"{type(e).__name__}: {e}"
        out["events"] = init["events"] + [{"t": utcnow().isoformat(), "type": "error", "message": error, "data": {}}]
    elapsed = time.perf_counter() - t0
    ex = Execution(
        task_id=task.id, agent_id=agent.id, workspace_id=p.workspace_id, output=sanitize_obj(out.get("output", {})), success=bool(out.get("success")),
        execution_time=round(elapsed, 4), input_tokens=out.get("input_tokens", 0), output_tokens=out.get("output_tokens", 0),
        tool_calls=out.get("tool_calls", 0), retry_count=out.get("retries", 0), error_message=error or out.get("error"),
        memory_mode=req.memory_enabled, model_name=llm.model if llm.configured else "", strategy_source=out.get("strategy_source", "none"),
        retrieved_memory_ids=[r["id"] for r in out.get("retrieved", [])], generated_memory_ids=out.get("generated_memory_ids", []),
        events=out.get("events", []))
    ex.output = {**ex.output, "retrieved": out.get("retrieved", []), "evidence": out.get("evidence", []), "memory_calls": out.get("memory_calls", 0),
                 "failure_signatures": sorted({"; ".join(fa.get("check", {}).get("problems", [])) for fa in out.get("failed_attempts", [])})}
    task.status = "completed" if ex.success else "failed"; task.completed_at = utcnow()
    db.add(ex); db.commit()
    return ex
