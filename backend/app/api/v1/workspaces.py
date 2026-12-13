from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.permissions import Principal
from app.dependencies import get_db, get_principal
from app.models import Workspace

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.get("/current")
def current(p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    w = db.get(Workspace, p.workspace_id)
    return {"id": str(w.id), "name": w.name, "created_at": w.created_at}
