"""Single source of truth for memory business logic. Used by REST API, agents and (via REST) the MCP server."""
import logging
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.permissions import Principal
from app.db.base import utcnow
from app.models import (Agent, AuditLog, Memory, MemoryFeedback, MemoryRelationship, MemoryVersion, ValidationRecord)
from app.schemas.memory import FeedbackIn, MemoryCreate, MemoryOut, MemoryUpdate, SearchIn, ValidateIn
from app.services import checks, dedup_service as dd, ranking_service as rk
from app.utils.pagination import paginate
from app.utils.sanitize import sanitize_obj
from app.vector.client import get_vector_store
from app.vector.embeddings import get_embedder

log = logging.getLogger(__name__)
CONTENT_FIELDS = {"title", "content", "problem", "error_message", "successful_solution", "root_cause"}


def embed_text(m) -> str:
    g = (lambda k: getattr(m, k, None)) if not isinstance(m, dict) else m.get
    return "\n".join(x for x in [g("title"), g("problem"), g("error_message"), g("content"), g("successful_solution"), g("root_cause")] if x)


class MemoryService:
    def __init__(self, db: Session, store=None, embedder=None):
        self.db, self.s = db, get_settings()
        self.store = store or get_vector_store()
        self.embedder = embedder or get_embedder()

    # ---------- helpers ----------
    def _audit(self, p: Principal, action: str, rid) -> None:
        self.db.add(AuditLog(workspace_id=p.workspace_id, actor_id=p.actor, action=action, resource_id=str(rid)))

    def _visible(self, p: Principal, m: Memory) -> bool:
        if m.workspace_id != p.workspace_id:
            return False
        return m.visibility == "workspace" or p.kind == "user" or (p.agent_id is not None and p.agent_id == m.source_agent_id)

    def _resolve_agent(self, p: Principal, requested: uuid.UUID | None) -> uuid.UUID | None:
        if p.agent_id:
            return p.agent_id  # identity from credentials; client value ignored
        if requested:
            a = self.db.get(Agent, requested)
            if not a or a.workspace_id != p.workspace_id:
                raise HTTPException(400, "agent_id does not belong to this workspace")
            return a.id
        return None

    def _props(self, m: Memory) -> dict:
        return {"memory_id": str(m.id), "title": m.title, "content": embed_text(m), "tags": list(m.tags or []),
                "memory_type": m.memory_type, "verification_status": m.verification_status, "archived": bool(m.archived)}

    def index(self, m: Memory) -> bool:
        """Index into the vector store; on failure mark pending (PG stays authoritative; retry via lifecycle)."""
        try:
            vec = self.embedder.embed([embed_text(m)])[0]
            self.store.upsert(m.workspace_id, m.id, vec, self._props(m))
            m.vector_sync_status = "synced"
            return True
        except Exception:
            log.exception("vector indexing failed for %s; marked pending", m.id)
            m.vector_sync_status = "pending"
            return False

    def _snapshot(self, m: Memory) -> None:
        snap = MemoryOut.model_validate(m).model_dump(mode="json")
        self.db.add(MemoryVersion(memory_id=m.id, version=m.version, snapshot=snap))

    def _set_confidence(self, m: Memory) -> None:
        base = {"verified": 0.9, "unverified": 0.5, "disputed": 0.3, "invalid": 0.0}[m.verification_status]
        ok, bad = m.successful_reuse_count or 0, m.failed_reuse_count or 0  # may be None before first flush
        rate = (ok + 1) / (ok + bad + 2)
        m.confidence_score = round(0.7 * base + 0.3 * rate, 3)

    def _add_evidence(self, m: Memory, trusted: list[dict] | None, client: list) -> None:
        for c in trusted or []:
            self.db.add(ValidationRecord(memory_id=m.id, check_id=c["check_id"], passed=c["passed"], source="system_check", output=c["output"]))
        for e in client:
            e = e if isinstance(e, dict) else e.model_dump()
            self.db.add(ValidationRecord(memory_id=m.id, check_id=e.get("kind", "note"), passed=e.get("exit_code") == 0,
                                         source="client_reported", output=sanitize_obj(e)))

    def get_model(self, p: Principal, memory_id: uuid.UUID) -> Memory:
        m = self.db.get(Memory, memory_id)
        if not m or not self._visible(p, m):
            raise HTTPException(404, "Memory not found")
        return m

    # ---------- ingestion ----------
    def store_memory(self, p: Principal, data: MemoryCreate, *, source_task_id=None, trusted_checks: list[dict] | None = None):
        p.require("memory:write")
        d = sanitize_obj(data.model_dump(mode="json"))
        d["memory_type"] = d.get("memory_type") or dd.classify_type(d)
        h = dd.content_hash(d)
        dup = self.db.scalar(select(Memory).where(Memory.workspace_id == p.workspace_id, Memory.content_hash == h, Memory.archived == False))  # noqa: E712
        if dup:
            return dup, "duplicate"
        agent_id = self._resolve_agent(p, data.agent_id)
        vec = self.embedder.embed([embed_text(d)])[0]

        merge_target, related = None, []
        try:
            near = self.store.vector_search(p.workspace_id, vec, limit=5)
        except Exception:
            log.exception("semantic dedup unavailable (vector store error)"); near = []
        for mid, sim in near:
            cand = self.db.get(Memory, uuid.UUID(mid))
            if not cand or cand.workspace_id != p.workspace_id or cand.archived or not rk.env_compatible(cand.environment, d["environment"]):
                continue
            cd = {"memory_type": cand.memory_type, "solution_data": cand.solution_data, "successful_solution": cand.successful_solution}
            rel = dd.relation_for(d, cd, sim, self.s.dedup_similarity_threshold, self.s.conflict_similarity_threshold)
            if rel == "merge":
                merge_target = cand; break
            if rel:
                related.append((cand, sim, rel))

        trusted_ok = bool(trusted_checks) and all(c["passed"] for c in trusted_checks)
        if merge_target:
            m = merge_target
            self._snapshot(m)
            m.tags = sorted(set(m.tags or []) | set(d["tags"]))
            for fa in d["failed_attempts"]:
                if fa not in m.failed_attempts:
                    m.failed_attempts = [*m.failed_attempts, fa]
            m.version += 1
            if trusted_ok:
                m.verification_status = "verified"
            self._add_evidence(m, trusted_checks, data.evidence)
            self._set_confidence(m); self.index(m)
            self._audit(p, "memory.merge", m.id); self.db.commit()
            return m, "merged"

        m = Memory(
            workspace_id=p.workspace_id, source_agent_id=agent_id, source_task_id=source_task_id,
            memory_type=d["memory_type"], title=d["title"], content=d["content"], problem=d["problem"],
            error_message=d["error_message"], attempted_solutions=d["attempted_solutions"], failed_attempts=d["failed_attempts"],
            successful_solution=d["successful_solution"], solution_data=d["solution_data"], root_cause=d["root_cause"],
            environment=d["environment"], tags=d["tags"], source_references=d["source_references"],
            verification_status="verified" if trusted_ok else "unverified", content_hash=h,
            visibility=d["visibility"], expires_at=data.expires_at)
        self._set_confidence(m)
        self.db.add(m); self.db.flush()
        self._add_evidence(m, trusted_checks, data.evidence)
        for cand, sim, rel in related:
            self.db.add(MemoryRelationship(source_memory_id=m.id, target_memory_id=cand.id, relationship_type=rel, similarity=round(sim, 4)))
            if rel == "contradicts":  # never silently overwrite: flag both sides
                gid = cand.contradiction_group_id or uuid.uuid4()
                cand.contradiction_group_id = m.contradiction_group_id = gid
        self.index(m)
        self._audit(p, "memory.create", m.id)
        self.db.commit()
        return m, "created"

    # ---------- retrieval ----------
    def search(self, p: Principal, q: SearchIn) -> list[dict]:
        p.require("memory:read")
        limit = q.limit or self.s.memory_search_limit
        alpha = self.s.memory_hybrid_alpha if q.alpha is None else q.alpha
        vec = self.embedder.embed([dd.normalize(q.query)])[0]
        hits = self.store.hybrid_search(p.workspace_id, dd.normalize(q.query), vec, limit=limit * 4, alpha=alpha, memory_type=q.memory_type)
        now = utcnow(); out = []
        for mid, rel in hits:
            m = self.db.get(Memory, uuid.UUID(mid))
            if not m or not self._visible(p, m) or m.archived or m.verification_status == "invalid":  # PG is authoritative
                continue
            if m.expires_at and m.expires_at.replace(tzinfo=m.expires_at.tzinfo or timezone.utc) < now:
                continue
            if not rk.env_compatible(m.environment, q.environment):
                continue
            comp = rk.score(rel, m.verification_status, m.updated_at, m.successful_reuse_count, m.failed_reuse_count, now)
            out.append({"memory": m, "score": comp["final"], "components": comp})
        out.sort(key=lambda r: -r["score"])
        out = out[:limit]
        for r in out:
            r["memory"].last_accessed_at = now
        self.db.commit()
        return out

    # ---------- read/list ----------
    def list(self, p: Principal, *, q=None, memory_type=None, status=None, agent_id=None, date_from=None, date_to=None,
             sort="created_at", order="desc", include_archived=False, page=1, page_size=20):
        p.require("memory:read")
        st = select(Memory).where(Memory.workspace_id == p.workspace_id)
        if p.kind != "user":
            st = st.where(or_(Memory.visibility == "workspace", Memory.source_agent_id == p.agent_id))
        if not include_archived: st = st.where(Memory.archived == False)  # noqa: E712
        if q: st = st.where(or_(Memory.title.ilike(f"%{q}%"), Memory.content.ilike(f"%{q}%")))
        if memory_type: st = st.where(Memory.memory_type == memory_type)
        if status: st = st.where(Memory.verification_status == status)
        if agent_id: st = st.where(Memory.source_agent_id == agent_id)
        if date_from: st = st.where(Memory.created_at >= date_from)
        if date_to: st = st.where(Memory.created_at <= date_to)
        col = getattr(Memory, sort if sort in ("created_at", "updated_at", "confidence_score", "reuse_count", "title") else "created_at")
        st = st.order_by(col.desc() if order == "desc" else col.asc())
        return paginate(self.db, st, page, page_size)

    # ---------- update / versioning ----------
    def update(self, p: Principal, memory_id: uuid.UUID, data: MemoryUpdate) -> Memory:
        p.require("memory:write")
        m = self.get_model(p, memory_id)
        ch = sanitize_obj(data.model_dump(exclude_unset=True, mode="json"))
        if not ch:
            return m
        self._snapshot(m)
        for k, v in ch.items():
            setattr(m, k, v)
        if CONTENT_FIELDS & ch.keys():
            m.content_hash = dd.content_hash({k: getattr(m, k) for k in ("title", "content", "problem", "error_message", "successful_solution")})
            if m.verification_status == "verified":  # old evidence no longer covers new content
                m.verification_status = "unverified"
        m.version += 1
        self._set_confidence(m); self.index(m)
        self._audit(p, "memory.update", m.id); self.db.commit()
        return m

    # ---------- validation ----------
    def validate(self, p: Principal, memory_id: uuid.UUID, v: ValidateIn) -> tuple[Memory, dict | None]:
        p.require("memory:validate")
        m = self.get_model(p, memory_id)
        result = None
        self._add_evidence(m, None, v.evidence)
        if v.check_id:
            data = v.check_input or (m.solution_data or {}).get("check_input")
            if data is None:
                raise HTTPException(400, "No check_input supplied and memory has no stored check_input")
            try:
                r = checks.run_check(v.check_id, data)
            except ValueError as e:
                raise HTTPException(400, str(e))
            self._add_evidence(m, [r.as_dict()], [])
            m.verification_status = "verified" if r.passed else "disputed"
            result = r.as_dict()
        elif v.requested_status:
            m.verification_status = v.requested_status
        elif not v.evidence:
            raise HTTPException(400, "Provide check_id, requested_status or evidence. 'verified' requires a deterministic check_id.")
        self._set_confidence(m); self.index(m)
        self._audit(p, "memory.validate", m.id); self.db.commit()
        return m, result

    # ---------- feedback ----------
    def feedback(self, p: Principal, memory_id: uuid.UUID, f: FeedbackIn) -> Memory:
        p.require("memory:read")
        m = self.get_model(p, memory_id)
        self.db.add(MemoryFeedback(memory_id=m.id, agent_id=p.agent_id, execution_id=f.execution_id, outcome=f.outcome, feedback=f.feedback))
        m.reuse_count += 1
        if f.outcome == "helped": m.successful_reuse_count += 1
        else: m.failed_reuse_count += 1
        self._set_confidence(m)
        self.db.commit()
        return m

    # ---------- deletion / forgetting ----------
    def forget(self, p: Principal, memory_id: uuid.UUID, hard: bool = True) -> str:
        p.require("memory:delete")
        m = self.get_model(p, memory_id)
        if not hard:
            m.expires_at = utcnow(); m.archived = True
            self.index(m); self._audit(p, "memory.expire", m.id); self.db.commit()
            return "expired"
        m.archived = True; m.vector_sync_status = "delete_pending"  # PG blocks exposure immediately
        self.db.commit()
        try:
            self.store.delete(m.workspace_id, m.id)
        except Exception:
            log.exception("vector delete failed for %s; kept as delete_pending for retry", m.id)
            self._audit(p, "memory.delete_pending", m.id); self.db.commit()
            return "delete_pending"
        self._audit(p, "memory.delete", m.id)
        self.db.delete(m); self.db.commit()
        return "deleted"

    def details(self, p: Principal, memory_id: uuid.UUID) -> dict:
        p.require("memory:read")
        m = self.get_model(p, memory_id)
        evidence = self.db.scalars(select(ValidationRecord).where(ValidationRecord.memory_id == m.id).order_by(ValidationRecord.created_at)).all()
        fb = self.db.scalars(select(MemoryFeedback).where(MemoryFeedback.memory_id == m.id).order_by(MemoryFeedback.created_at.desc())).all()
        versions = self.db.scalars(select(MemoryVersion).where(MemoryVersion.memory_id == m.id).order_by(MemoryVersion.version)).all()
        rels = self.db.scalars(select(MemoryRelationship).where(or_(MemoryRelationship.source_memory_id == m.id, MemoryRelationship.target_memory_id == m.id))).all()
        return {
            "memory": MemoryOut.model_validate(m).model_dump(mode="json"),
            "evidence": [{"id": str(e.id), "check_id": e.check_id, "passed": e.passed, "source": e.source, "output": e.output, "created_at": e.created_at.isoformat()} for e in evidence],
            "reuse_history": [{"agent_id": str(f.agent_id) if f.agent_id else None, "outcome": f.outcome, "feedback": f.feedback, "created_at": f.created_at.isoformat()} for f in fb],
            "versions": [{"version": v.version, "created_at": v.created_at.isoformat()} for v in versions],
            "related": [{"memory_id": str(r.target_memory_id if r.source_memory_id == m.id else r.source_memory_id), "type": r.relationship_type, "similarity": r.similarity} for r in rels],
        }
