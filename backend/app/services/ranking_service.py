"""Initial heuristic ranking (NOT a calibrated probability):
Final = 0.50*Relevance + 0.30*Verification + 0.10*Recency + 0.10*SuccessfulReuse"""
from datetime import datetime, timezone

W = {"relevance": 0.50, "verification": 0.30, "recency": 0.10, "reuse": 0.10}
VERIFICATION = {"verified": 1.0, "unverified": 0.35, "disputed": 0.10, "invalid": 0.0}
STRICT_ENV_KEYS = ("language", "database", "runtime")
HALF_LIFE_DAYS = 30.0


def _clamp(x: float) -> float:
    return max(0.0, min(1.0, x))


def env_compatible(a: dict, b: dict) -> bool:
    """Mandatory compatibility filter: shared strict keys must agree (case-insensitive)."""
    for k in STRICT_ENV_KEYS:
        if k in (a or {}) and k in (b or {}) and str(a[k]).lower() != str(b[k]).lower():
            return False
    return True


def score(relevance: float, status: str, updated_at: datetime, success: int, failed: int, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    if updated_at.tzinfo is None:
        updated_at = updated_at.replace(tzinfo=timezone.utc)
    age_days = max((now - updated_at).total_seconds() / 86400, 0.0)
    comp = {
        "relevance": _clamp(relevance),
        "verification": VERIFICATION.get(status, 0.0),
        "recency": _clamp(0.5 ** (age_days / HALF_LIFE_DAYS)),
        "reuse": _clamp((success + 1) / (success + failed + 2)),  # Laplace-smoothed; 0.5 with no feedback
    }
    comp["final"] = round(sum(W[k] * comp[k] for k in W), 4)
    return {k: round(v, 4) for k, v in comp.items()}
