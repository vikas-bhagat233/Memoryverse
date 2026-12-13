from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.permissions import Principal
from app.dependencies import get_db, get_principal
from app.services import analytics_service as an

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _p(p: Principal = Depends(get_principal)) -> Principal:
    p.require("history:read"); return p


@router.get("/overview")
def overview(p: Principal = Depends(_p), db: Session = Depends(get_db)): return an.overview(db, p.workspace_id)
@router.get("/memory-distribution")
def dist(p: Principal = Depends(_p), db: Session = Depends(get_db)): return an.memory_distribution(db, p.workspace_id)
@router.get("/agent-performance")
def perf(p: Principal = Depends(_p), db: Session = Depends(get_db)): return an.agent_performance(db, p.workspace_id)
@router.get("/memory-network")
def net(limit: int = 60, p: Principal = Depends(_p), db: Session = Depends(get_db)): return an.network(db, p.workspace_id, min(limit, 200))
@router.get("/reuse-history")
def reuse(p: Principal = Depends(_p), db: Session = Depends(get_db)): return an.reuse_history(db, p.workspace_id)
