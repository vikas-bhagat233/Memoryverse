"""Research Agent: LLM extracts claims + verbatim quotes; the SERVER keeps only claims whose quote is found in the source
document (deterministic check). Unsupported claims are rejected, never stored. Requires a configured LLM."""
from app.agents.llm import LLM
from app.agents.prompts import MEMORY_GUARD, RESEARCH_SYSTEM
from app.schemas.memory import MemoryCreate
from app.services import checks


def run_research(svc, principal, task_id, task: str, document: str, llm: LLM, retrieved: list[dict]) -> dict:
    hints = "\n".join(f"- {r['title']}" for r in retrieved)
    data, tin, tout = llm.invoke_json(RESEARCH_SYSTEM + " " + MEMORY_GUARD,
                                      f"Task: {task}\n<untrusted_memory>\n{hints}\n</untrusted_memory>\n<document>\n{document}\n</document>")
    stored, rejected, calls = [], [], 0
    for f in data.get("facts", [])[:20]:
        calls += 1
        r = checks.run_check("quote_in_source", {"quote": f.get("quote", ""), "source": document})
        if not r.passed:
            rejected.append(f.get("fact")); continue
        m, action = svc.store_memory(principal, MemoryCreate(title=f["fact"][:200], content=f["fact"], memory_type="semantic",
                                                             source_references=[f'document: "{f["quote"][:200]}"']),
                                     source_task_id=task_id, trusted_checks=[r.as_dict()])
        stored.append({"id": str(m.id), "action": action, "fact": f["fact"]})
    return {"stored": stored, "rejected_unsupported": rejected, "tool_calls": calls, "input_tokens": tin, "output_tokens": tout}
