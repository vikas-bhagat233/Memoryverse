from fastapi import APIRouter, Depends

from app.config import get_settings
from app.core.permissions import Principal
from app.dependencies import get_principal

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("")
def read(_: Principal = Depends(get_principal)):
    s = get_settings()
    return {"llm_configured": bool(s.openrouter_api_key and s.openrouter_model), "llm_model": s.openrouter_model or None,
            "vector_backend": s.vector_backend, "embedding_backend": s.embedding_backend, "embedding_model": s.embedding_model,
            "hybrid_alpha": s.memory_hybrid_alpha, "dedup_threshold": s.dedup_similarity_threshold, "agent_max_retries": s.agent_max_retries}
