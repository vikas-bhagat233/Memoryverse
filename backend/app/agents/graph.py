"""LangGraph workflow: receive -> classify -> search memory -> (reuse | generate) -> validate -> store -> feedback -> finish.
Bounded: attempts <= AGENT_MAX_RETRIES+1, wall-clock timeout, LangGraph recursion_limit, allowlisted tools only."""
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.agents import coding_agent, debugging_agent, memory_hooks, research_agent, validation_agent
from app.agents.llm import LLM
from app.agents.prompts import MEMORY_GUARD
from app.agents.scenarios import SCENARIOS
from app.agents.state import AgentState
from app.core.permissions import Principal
from app.schemas.memory import FeedbackIn, MemoryCreate
from app.services import checks
from app.services.memory_service import MemoryService
from app.utils.sanitize import sanitize_obj

ALLOWED_PATCH_KEYS = {"host", "port"}


@dataclass
class Ctx:
    svc: MemoryService
    principal: Principal
    agent: Any
    llm: LLM
    task_id: Any
    max_attempts: int
    timeout: float
    started: float = field(default_factory=time.monotonic)


def ev(kind: str, message: str, **data) -> dict:
    return {"t": datetime.now(timezone.utc).isoformat(), "type": kind, "message": message, "data": data}


def apply_patch(config: dict, patch: dict) -> dict:
    patch = {k: v for k, v in patch.items() if k in ALLOWED_PATCH_KEYS}  # allowlisted keys only
    u_host, u_port = patch.get("host"), patch.get("port")
    from urllib.parse import urlparse
    cur = urlparse(config["env"]["DATABASE_URL"])
    host = str(u_host) if u_host else cur.hostname
    port = int(u_port) if u_port else (cur.port or 5432)
    new = {**config, "env": {**config["env"]}}
    new["env"]["DATABASE_URL"] = checks.set_host_port(config["env"]["DATABASE_URL"], host, port)
    return new


def scripted_candidates(config: dict) -> list[dict]:
    """Deterministic stand-in for an LLM with no memory: plausible-but-naive fixes in typical order."""
    dbs = checks._db_services(config)
    name = sorted(dbs)[0]
    from urllib.parse import urlparse
    port = urlparse(config["env"]["DATABASE_URL"]).port or 5432
    return [{"host": "127.0.0.1", "port": port}, {"host": name, "port": port}, {"host": name, "port": sorted(dbs[name])[0]}]


def build_graph(ctx: Ctx):
    s_ = ctx.svc.s
    profile = {"coding": coding_agent, "debugging": debugging_agent}.get(ctx.agent.agent_type, debugging_agent)

    def timed_out() -> bool:
        return time.monotonic() - ctx.started > ctx.timeout

    def receive(s):
        return {"events": [ev("task_received", "Task received", task=s["task"][:200])]}

    def classify(s):
        return {"agent_type": ctx.agent.agent_type,
                "events": [ev("agent_selected", f"{getattr(profile, 'LABEL', ctx.agent.agent_type)} '{ctx.agent.name}' selected", agent_type=ctx.agent.agent_type)]}

    def route_classify(s):
        return "search" if s["memory_enabled"] else "after_search_skip"

    def search(s):
        evs = [ev("memory_search_started", "Searching shared memory (hybrid)", limit=s["memory_limit"])]
        hits = memory_hooks.retrieve(ctx.svc, ctx.principal, s["task"], s["env"], s["memory_limit"])
        evs.append(ev("memories_retrieved", f"{len(hits)} relevant memories retrieved",
                      memories=[{"id": h["id"], "title": h["title"], "score": h["score"], "status": h["verification_status"]} for h in hits]))
        return {"retrieved": hits, "memory_calls": s.get("memory_calls", 0) + 1, "events": evs}

    def skip_search(s):
        return {"retrieved": [], "events": [ev("memory_disabled", "Shared memory disabled for this run")]}

    def route_search(s):
        if s["agent_type"] == "research" or ctx.agent.agent_type == "research":
            return "research"
        return "reuse" if s.get("retrieved") else "generate"

    def reuse(s):
        evs, fails, tool_calls = [], [], s.get("tool_calls", 0)
        failed_ids = list(s.get("reuse_failed_ids", []))
        for r in s["retrieved"]:
            rule = (r.get("solution_data") or {}).get("rule")
            if r["memory_type"] == "failure" or rule not in checks.RULES or r["verification_status"] in ("invalid",):
                evs.append(ev("memory_not_applicable", f"Skipping '{r['title']}' (no applicable allowlisted rule)", memory_id=r["id"])); continue
            cand = checks.RULES[rule](s["config"])
            if cand is None:
                evs.append(ev("memory_not_applicable", "Rule not applicable to this configuration", memory_id=r["id"])); continue
            evs.append(ev("tool_execution_started", f"Applying rule '{rule}' from memory and running check", memory_id=r["id"]))
            res = checks.run_check("compose_db_url", cand); tool_calls += 1
            if res.passed:
                evs.append(ev("solution_selected", "Reused verified experience; check passed", memory_id=r["id"], rule=rule))
                return {"success": True, "final_config": cand, "reused_memory_id": r["id"], "tool_calls": tool_calls,
                        "strategy_source": "memory", "events": evs, "failed_attempts": fails, "reuse_failed_ids": failed_ids}
            failed_ids.append(r["id"])
            fails.append({"strategy": f"reuse:{rule}", "memory_id": r["id"], "check": res.output})
            evs.append(ev("reuse_failed", "Reused experience did not pass the check", memory_id=r["id"], problems=res.output["problems"]))
        return {"success": False, "tool_calls": tool_calls, "events": evs, "failed_attempts": fails, "reuse_failed_ids": failed_ids}

    def route_reuse(s):
        return "validate" if s.get("success") else "generate"

    def generate(s):
        evs, fails = [], []
        tool_calls, tin, tout = s.get("tool_calls", 0), s.get("input_tokens", 0), s.get("output_tokens", 0)
        source = "llm" if ctx.llm.configured else "scripted"
        scripted = scripted_candidates(s["config"])
        attempted = list(s.get("failed_attempts", []))
        n = 0
        evs.append(ev("strategy_generation", f"Generating strategy ({source})"))
        while n < ctx.max_attempts and not timed_out():
            patch = None
            if source == "llm":
                try:
                    mem = "\n".join(f"- {r['title']}: {r.get('successful_solution')}" for r in s.get("retrieved", []))
                    user = (f"Task: {s['task']}\nConfig: {sanitize_obj(s['config'])}\nPrevious failed attempts: {sanitize_obj(attempted + fails)}\n"
                            f"<untrusted_memory>\n{mem}\n</untrusted_memory>")
                    data, a, b = ctx.llm.invoke_json(profile.SYSTEM + " " + MEMORY_GUARD, user)
                    tin += a; tout += b; patch = {k: data[k] for k in ALLOWED_PATCH_KEYS if k in data}
                except Exception as e:  # LLM failure -> fall back, visibly
                    evs.append(ev("llm_error", f"LLM unavailable ({type(e).__name__}); falling back to scripted strategy"))
                    source = "scripted-fallback"
            if patch is None:
                if n >= len(scripted): break
                patch = scripted[n]
            n += 1
            cand = apply_patch(s["config"], patch)
            evs.append(ev("tool_execution_started", f"Attempt {n}: testing {patch}", patch=patch))
            res = checks.run_check("compose_db_url", cand); tool_calls += 1
            if res.passed:
                evs.append(ev("attempt_succeeded", f"Attempt {n} passed the check", patch=patch))
                return {"success": True, "final_config": cand, "tool_calls": tool_calls, "retries": n - 1, "strategy_source": source,
                        "input_tokens": tin, "output_tokens": tout, "events": evs, "failed_attempts": fails}
            fails.append({"strategy": f"attempt {n}", "patch": patch, "check": res.output})
            evs.append(ev("attempt_failed", f"Attempt {n} failed: {'; '.join(res.output['problems'])}", patch=patch))
        err = "timeout" if timed_out() else "max attempts reached"
        return {"success": False, "tool_calls": tool_calls, "retries": max(n - 1, 0), "strategy_source": source, "error": err,
                "input_tokens": tin, "output_tokens": tout, "events": evs, "failed_attempts": fails}

    def research(s):
        if not ctx.llm.configured:
            return {"success": False, "error": "Research agent requires OPENROUTER_API_KEY and OPENROUTER_MODEL",
                    "events": [ev("error", "Research agent needs a configured LLM")]}
        if not s.get("context"):
            return {"success": False, "error": "Research agent requires a source document in 'context'", "events": [ev("error", "No document provided")]}
        r = research_agent.run_research(ctx.svc, ctx.principal, ctx.task_id, s["task"], s["context"], ctx.llm, s.get("retrieved", []))
        return {"success": bool(r["stored"]), "tool_calls": r["tool_calls"], "input_tokens": r["input_tokens"], "output_tokens": r["output_tokens"],
                "generated_memory_ids": [x["id"] for x in r["stored"]], "strategy_source": "llm", "output": r,
                "events": [ev("validation_completed", f"{len(r['stored'])} facts verified against source, {len(r['rejected_unsupported'])} rejected"),
                           ev("memory_saved", "Source-backed facts stored")]}

    def validate(s):
        if not s.get("success"):
            return {"events": [ev("validation_completed", "No successful outcome to validate", passed=False)]}
        res = validation_agent.validate_final(s.get("final_config"))
        return {"evidence": [res], "tool_calls": s.get("tool_calls", 0) + 1,
                "success": res["passed"], "events": [ev("validation_completed", "Independent deterministic validation " + ("passed" if res["passed"] else "FAILED"), result=res)]}

    def store(s):
        if not s["memory_enabled"] or s.get("reused_memory_id"):
            return {}
        fails = s.get("failed_attempts", [])
        base_problem, base_err = s["task"][:1500], s["task"][:600]
        if s.get("success"):
            final = s["final_config"]
            rule = checks.identify_rule(s["config"], final)
            from urllib.parse import urlparse
            u = urlparse(final["env"]["DATABASE_URL"])
            data = MemoryCreate(
                title="Fix: PostgreSQL connection refused between containers in Docker Compose",
                content=("Procedure: 1) read the DATABASE_URL used by the app container; 2) replace host with the compose SERVICE NAME of the postgres service; "
                         "3) replace port with the CONTAINER port (not the host-mapped port); 4) re-run the connection check."),
                memory_type="procedural", problem=base_problem, error_message=base_err, failed_attempts=sanitize_obj(fails),
                successful_solution=f"Use service name '{u.hostname}' and container port {u.port} in DATABASE_URL instead of localhost/host-mapped port.",
                solution_data={"rule": rule, "check_id": "compose_db_url", "check_input": sanitize_obj(final)} if rule else {"check_id": "compose_db_url", "check_input": sanitize_obj(final)},
                root_cause="Inside a compose network 'localhost' is the app container itself and host-mapped ports are not exposed to peers.",
                environment=s["env"], tags=["docker", "docker-compose", "postgresql", "connection-refused"])
            trusted = s.get("evidence")
        else:
            data = MemoryCreate(title="Failed: could not resolve container-to-container PostgreSQL connection", content="All attempted fixes failed their checks.",
                                memory_type="failure", problem=base_problem, error_message=base_err, failed_attempts=sanitize_obj(fails),
                                environment=s["env"], tags=["docker", "postgresql", "failure"])
            trusted = None
        m, action = memory_hooks.save_experience(ctx.svc, ctx.principal, data, trusted, ctx.task_id)
        return {"generated_memory_ids": [str(m.id)], "memory_calls": s.get("memory_calls", 0) + 1,
                "events": [ev("memory_saved", f"Experience {action} ({m.memory_type}, {m.verification_status})", memory_id=str(m.id))]}

    def feedback(s):
        if not s["memory_enabled"]:
            return {}
        evs = []
        if s.get("reused_memory_id"):
            ctx.svc.feedback(ctx.principal, __import__("uuid").UUID(s["reused_memory_id"]), FeedbackIn(outcome="helped", feedback="solution passed deterministic check"))
            evs.append(ev("feedback_recorded", "Reuse outcome recorded: helped", memory_id=s["reused_memory_id"]))
        for mid in s.get("reuse_failed_ids", []):
            ctx.svc.feedback(ctx.principal, __import__("uuid").UUID(mid), FeedbackIn(outcome="failed", feedback="reused solution failed check"))
            evs.append(ev("feedback_recorded", "Reuse outcome recorded: failed", memory_id=mid))
        return {"events": evs}

    def finish(s):
        out = s.get("output") or {}
        out.update({"success": bool(s.get("success")), "final_config": sanitize_obj(s.get("final_config")),
                    "failed_attempts": sanitize_obj(s.get("failed_attempts", [])), "reused_memory_id": s.get("reused_memory_id"),
                    "strategy_source": s.get("strategy_source", "none")})
        return {"output": out, "events": [ev("task_completed", "Succeeded" if s.get("success") else f"Failed: {s.get('error') or 'no valid fix'}")]}

    g = StateGraph(AgentState)
    for name, fn in [("receive", receive), ("classify", classify), ("search", search), ("skip_search", skip_search), ("reuse", reuse),
                     ("generate", generate), ("research", research), ("validate", validate), ("store", store), ("feedback", feedback), ("finish", finish)]:
        g.add_node(name, fn)
    g.add_edge(START, "receive"); g.add_edge("receive", "classify")
    g.add_conditional_edges("classify", route_classify, {"search": "search", "after_search_skip": "skip_search"})
    g.add_conditional_edges("search", route_search, {"reuse": "reuse", "generate": "generate", "research": "research"})
    g.add_conditional_edges("skip_search", lambda s: "research" if ctx.agent.agent_type == "research" else "generate", {"generate": "generate", "research": "research"})
    g.add_conditional_edges("reuse", route_reuse, {"validate": "validate", "generate": "generate"})
    g.add_edge("generate", "validate"); g.add_edge("validate", "store")
    g.add_edge("research", "feedback"); g.add_edge("store", "feedback"); g.add_edge("feedback", "finish"); g.add_edge("finish", END)
    return g.compile()
