"""CLI benchmark runner: python scripts/run_benchmark.py [--repeats 3]. Prints measured results as JSON."""
import _bootstrap  # noqa: F401
import argparse, json
from app.config import get_settings
from app.core.permissions import ALL_PERMISSIONS, Principal
from app.db.init_db import create_all
from app.db.session import SessionLocal
from app.models import User, Workspace
from app.core.security import hash_password
from app.schemas.benchmark import BenchmarkIn
from app.services.benchmark_service import run_benchmark

ap = argparse.ArgumentParser(); ap.add_argument("--repeats", type=int, default=3); a = ap.parse_args()
if get_settings().database_url.startswith("sqlite"):
    create_all()
with SessionLocal() as db:
    u = User(name="bench-cli", email=f"bench-{__import__('uuid').uuid4().hex[:6]}@local", password_hash=hash_password("x" * 12)); db.add(u); db.flush()
    w = Workspace(owner_id=u.id, name="bench-cli"); db.add(w); db.commit()
    p = Principal(workspace_id=w.id, kind="user", user_id=u.id, permissions=set(ALL_PERMISSIONS))
    r = run_benchmark(db, p, BenchmarkIn(repeats=a.repeats))
    out = {k: v for k, v in r.results.items() if k != "runs"}
    print(json.dumps(out, indent=2))
