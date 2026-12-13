"""Optional bootstrap: create tables (SQLite dev) or seed a demo workspace."""
from sqlalchemy import select

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Agent, User, Workspace


def create_all() -> None:
    Base.metadata.create_all(engine)


def seed_demo(email="demo@memoryverse.dev", password="demo-password-123") -> None:
    """Creates a demo user, workspace and two agents. Idempotent. Labeled demo data."""
    with SessionLocal() as db:
        if db.scalar(select(User).where(User.email == email)):
            return
        u = User(name="Demo User", email=email, password_hash=hash_password(password))
        db.add(u); db.flush()
        w = Workspace(owner_id=u.id, name="Demo Workspace"); db.add(w); db.flush()
        db.add_all([
            Agent(workspace_id=w.id, name="Agent A (Coding)", agent_type="coding", description="[demo]"),
            Agent(workspace_id=w.id, name="Agent B (Debugging)", agent_type="debugging", description="[demo]"),
        ])
        db.commit()
