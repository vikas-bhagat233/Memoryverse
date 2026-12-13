"""Export one workspace's memories to JSON: python scripts/export_memories.py <workspace_uuid> [out.json]"""
import _bootstrap  # noqa: F401
import json, sys, uuid
from sqlalchemy import select
from app.db.session import SessionLocal
from app.models import Memory
from app.schemas.memory import MemoryOut

ws = uuid.UUID(sys.argv[1]); out = sys.argv[2] if len(sys.argv) > 2 else "memories_export.json"
with SessionLocal() as db:
    rows = [MemoryOut.model_validate(m).model_dump(mode="json") for m in db.scalars(select(Memory).where(Memory.workspace_id == ws))]
json.dump(rows, open(out, "w"), indent=2); print(f"wrote {len(rows)} memories to {out}")
