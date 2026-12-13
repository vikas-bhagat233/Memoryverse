import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, new_id, utcnow


class Memory(Base):
    """PostgreSQL is the authoritative record; Weaviate holds the searchable vector copy (same UUID)."""
    __tablename__ = "memories"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    workspace_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)
    source_agent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True, index=True)
    source_task_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
    memory_type: Mapped[str] = mapped_column(String(16), index=True)  # semantic|episodic|procedural|failure|working
    title: Mapped[str] = mapped_column(String(300))
    content: Mapped[str] = mapped_column(Text)
    problem: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempted_solutions: Mapped[list] = mapped_column(JSON, default=list)
    failed_attempts: Mapped[list] = mapped_column(JSON, default=list)
    successful_solution: Mapped[str | None] = mapped_column(Text, nullable=True)
    solution_data: Mapped[dict] = mapped_column(JSON, default=dict)  # structured, e.g. {"rule": ..., "check_id": ...}
    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    environment: Mapped[dict] = mapped_column(JSON, default=dict)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    source_references: Mapped[list] = mapped_column(JSON, default=list)
    verification_status: Mapped[str] = mapped_column(String(16), default="unverified", index=True)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.5)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)
    vector_sync_status: Mapped[str] = mapped_column(String(16), default="pending")  # synced|pending|delete_pending
    visibility: Mapped[str] = mapped_column(String(16), default="workspace")  # workspace|private
    version: Mapped[int] = mapped_column(Integer, default=1)
    archived: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    contradiction_group_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    reuse_count: Mapped[int] = mapped_column(Integer, default=0)
    successful_reuse_count: Mapped[int] = mapped_column(Integer, default=0)
    failed_reuse_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    __table_args__ = (Index("ix_mem_ws_hash", "workspace_id", "content_hash"),)


class MemoryVersion(Base):
    __tablename__ = "memory_versions"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    memory_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("memories.id", ondelete="CASCADE"), index=True)
    version: Mapped[int] = mapped_column(Integer)
    snapshot: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    __table_args__ = (UniqueConstraint("memory_id", "version", name="uq_memver"),)


class MemoryFeedback(Base):
    __tablename__ = "memory_feedback"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    memory_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("memories.id", ondelete="CASCADE"), index=True)
    agent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("agents.id", ondelete="SET NULL"), nullable=True)
    execution_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, ForeignKey("executions.id", ondelete="SET NULL"), nullable=True)
    outcome: Mapped[str] = mapped_column(String(16))  # helped|failed
    feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MemoryRelationship(Base):
    __tablename__ = "memory_relationships"
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=new_id)
    source_memory_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("memories.id", ondelete="CASCADE"), index=True)
    target_memory_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("memories.id", ondelete="CASCADE"), index=True)
    relationship_type: Mapped[str] = mapped_column(String(24))  # similar_to|contradicts
    similarity: Mapped[float] = mapped_column(Float, default=0.0)
