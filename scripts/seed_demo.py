"""Seeds a DEMO user/workspace/two agents (labelled [demo]). No fake memories or statistics are created.
Usage (from repo root, with .env loaded):  python scripts/seed_demo.py"""
import _bootstrap  # noqa: F401
from app.db.init_db import create_all, seed_demo
from app.config import get_settings

if get_settings().database_url.startswith("sqlite"):
    create_all()
seed_demo()
print("Demo user: demo@memoryverse.dev / demo-password-123  (change or delete outside local demos)")
