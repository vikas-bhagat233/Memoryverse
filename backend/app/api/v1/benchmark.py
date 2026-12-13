import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import Principal
from app.dependencies import get_db, get_principal
from app.models import BenchmarkRun
from app.schemas.benchmark import BenchmarkIn
from app.services.benchmark_service import run_benchmark

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


def _out(r: BenchmarkRun) -> dict:
    return {"id": str(r.id), "created_at": r.created_at, "config": r.config, "results": r.results}


@router.post("/run")
def run(body: BenchmarkIn, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("agent:execute")
    try:
        return _out(run_benchmark(db, p, body))
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/results")
def results(p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("history:read")
    rows = db.scalars(select(BenchmarkRun).where(BenchmarkRun.workspace_id == p.workspace_id).order_by(BenchmarkRun.created_at.desc()).limit(50)).all()
    return [{"id": str(r.id), "created_at": r.created_at, "config": r.config, "aggregate": r.results.get("aggregate")} for r in rows]


@router.get("/results/{rid}")
def result(rid: uuid.UUID, p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    p.require("history:read")
    r = db.get(BenchmarkRun, rid)
    if not r or r.workspace_id != p.workspace_id:
        raise HTTPException(404, "Result not found")
    return _out(r)
