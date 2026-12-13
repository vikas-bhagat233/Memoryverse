from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.dependencies import get_db, get_principal
from app.core.permissions import Principal
from app.models import User, Workspace
from app.schemas.auth import LoginIn, MeOut, RegisterIn, TokenOut

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenOut, status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(409, "Email already registered")
    u = User(name=body.name, email=body.email.lower(), password_hash=hash_password(body.password))
    db.add(u); db.flush()
    db.add(Workspace(owner_id=u.id, name=f"{body.name}'s workspace")); db.commit()
    return TokenOut(access_token=create_access_token(str(u.id)))


@router.post("/login", response_model=TokenOut)
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == body.email.lower()))
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return TokenOut(access_token=create_access_token(str(u.id)))


@router.get("/me", response_model=MeOut)
def me(p: Principal = Depends(get_principal), db: Session = Depends(get_db)):
    if p.kind != "user":
        raise HTTPException(403, "User credentials required")
    u = db.get(User, p.user_id)
    return MeOut(id=u.id, name=u.name, email=u.email, workspace_id=p.workspace_id)
