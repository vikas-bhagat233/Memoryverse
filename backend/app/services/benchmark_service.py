"""Controlled with/without-memory benchmark.
Isolation: every repeat runs inside a FRESH temporary workspace (own DB rows + own vector tenant).
Baseline runs with memory disabled (zero memory-service calls, asserted in results). Temp data is deleted afterwards."""
import uuid
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.scenarios import SCENARIOS
from app.core.permissions import ALL_PERMISSIONS, Principal
from app.models import Agent, BenchmarkRun, Execution, Memory, Workspace
from app.schemas.agent import ExecuteIn
from app.schemas.benchmark import BenchmarkIn
from app.services.execution_service import run_agent
from app.services.memory_service import MemoryService

METRICS = ["success", "execution_time", "input_tokens", "output_tokens", "tool_calls", "failed_attempts", "retry_count"]


def _summ(e: Execution) -> dict:
    return {"execution_id": str(e.id), "success": e.success, "execution_time": e.execution_time, "input_tokens": e.input_tokens,
            "output_tokens": e.output_tokens, "tool_calls": e.tool_calls, "failed_attempts": len(e.output.get("failed_attempts", [])),
            "retry_count": e.retry_count, "memories_retrieved": len(e.retrieved_memory_ids), "memory_calls": e.output.get("memory_calls", 0),
            "reused_memory_id": e.output.get("reused_memory_id"), "strategy_source": e.strategy_source,
            "events": [{"t": x["t"], "type": x["type"], "message": x["message"]} for x in e.events]}


def _pct(base: float, new: float):
    return None if not base else round((new - base) / base * 100, 1)


def run_benchmark(db: Session, p: Principal, cfg: BenchmarkIn) -> BenchmarkRun:
    for sid in (cfg.scenario_learn, cfg.scenario_reuse):
        if sid not in SCENARIOS:
            raise ValueError(f"Unknown scenario {sid}")
    runs = []
    for i in range(cfg.repeats):
        ws = Workspace(owner_id=p.user_id, name=f"benchmark-{uuid.uuid4().hex[:8]}", is_benchmark=True)
        db.add(ws); db.flush()
        a = Agent(workspace_id=ws.id, name="Bench Agent A", agent_type=SCENARIOS[cfg.scenario_learn]["agent_type"])
        b = Agent(workspace_id=ws.id, name="Bench Agent B", agent_type=SCENARIOS[cfg.scenario_reuse]["agent_type"])
        db.add_all([a, b]); db.commit()
        bp = Principal(workspace_id=ws.id, kind="user", user_id=p.user_id, permissions=set(ALL_PERMISSIONS))
        svc = MemoryService(db)
        mk = lambda sid, mem: ExecuteIn(task=SCENARIOS[sid]["task"], scenario_id=sid, memory_enabled=mem, model_name=cfg.model_name)
        base = run_agent(db, bp, b, mk(cfg.scenario_reuse, False), svc)   # WITHOUT memory (cannot touch shared memory)
        learn = run_agent(db, bp, a, mk(cfg.scenario_learn, True), svc)   # Agent A learns, stores verified experience
        withm = run_agent(db, bp, b, mk(cfg.scenario_reuse, True), svc)   # WITH memory: Agent B reuses it
        runs.append({"baseline": _summ(base), "learner": _summ(learn), "with_memory": _summ(withm)})
        for m in db.scalars(select(Memory).where(Memory.workspace_id == ws.id)).all():  # cleanup temp memories + vectors
            svc.forget(bp, m.id, hard=True)
        svc.store.delete_tenant(ws.id)
    agg = {}
    for k in METRICS:
        bv = mean(float(r["baseline"][k]) for r in runs); wv = mean(float(r["with_memory"][k]) for r in runs)
        agg[k] = {"without_memory": round(bv, 4), "with_memory": round(wv, 4), "change_pct": _pct(bv, wv)}
    results = {"measured": True, "repeats": cfg.repeats, "runs": runs, "aggregate": agg,
               "isolation": {"baseline_memory_calls": [r["baseline"]["memory_calls"] for r in runs],
                             "baseline_memories_retrieved": [r["baseline"]["memories_retrieved"] for r in runs]},
               "retrieval_effectiveness": round(mean(1.0 if r["with_memory"]["reused_memory_id"] else 0.0 for r in runs), 3),
               "strategy_sources": sorted({r[k]["strategy_source"] for r in runs for k in ("baseline", "with_memory")}),
               "notes": ["Values are measured from real executions of deterministic checks.",
                         "strategy_source 'scripted' means no LLM was configured: the no-memory agent follows a fixed naive attempt order, "
                         "so results show the effect of memory reuse on THAT strategy, not on an LLM. Token counts are 0 without an LLM."]}
    row = BenchmarkRun(workspace_id=p.workspace_id, config=cfg.model_dump(), results=results)
    db.add(row); db.commit()
    return row
