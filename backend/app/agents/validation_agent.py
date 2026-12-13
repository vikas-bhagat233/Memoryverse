"""Memory Validation Agent: deterministic. Independently re-runs the allowlisted check on the final result.
Only system-produced check results become trusted evidence; no LLM verdict is ever treated as proof."""
from app.services import checks


def validate_final(config: dict | None) -> dict | None:
    if not config:
        return None
    return checks.run_check("compose_db_url", config).as_dict()
