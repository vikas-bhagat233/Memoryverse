import hashlib
import re


def normalize(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def content_hash(d: dict) -> str:
    key = "|".join(normalize(d.get(k)) for k in ("title", "content", "problem", "error_message", "successful_solution"))
    return hashlib.sha256(key.encode()).hexdigest()


def solution_key(d: dict) -> str:
    """Two solutions are 'the same' if they share a structured rule, else if their normalized text matches."""
    rule = (d.get("solution_data") or {}).get("rule")
    return f"rule:{rule}" if rule else f"text:{normalize(d.get('successful_solution'))}"


def classify_type(d: dict) -> str:
    if d.get("failed_attempts") and not d.get("successful_solution"):
        return "failure"
    if d.get("successful_solution") and (d.get("solution_data") or re.search(r"\bstep|\b1[.)]", d.get("content", ""), re.I)):
        return "procedural"
    if d.get("problem") or d.get("error_message"):
        return "episodic"
    return "semantic"


def relation_for(new: dict, existing: dict, sim: float, dedup_thr: float, conflict_thr: float) -> str | None:
    """merge | contradicts | similar_to | None. Contradiction = same problem area, different structured rule."""
    same = solution_key(new) == solution_key(existing)
    if sim >= dedup_thr and new["memory_type"] == existing["memory_type"] and same:
        return "merge"
    if sim >= conflict_thr:
        r1, r2 = (new.get("solution_data") or {}).get("rule"), (existing.get("solution_data") or {}).get("rule")
        if r1 and r2 and r1 != r2:
            return "contradicts"
        return "similar_to"
    return None
