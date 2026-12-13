import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

MemoryType = Literal["semantic", "episodic", "procedural", "failure", "working"]
Verification = Literal["verified", "unverified", "disputed", "invalid"]


class Evidence(BaseModel):
    kind: str = "note"
    command: str | None = None
    exit_code: int | None = None
    output: str | None = None


class MemoryCreate(BaseModel):
    title: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=20000)
    memory_type: MemoryType | None = None
    problem: str | None = None
    error_message: str | None = None
    attempted_solutions: list[Any] = []
    failed_attempts: list[Any] = []
    successful_solution: str | None = None
    solution_data: dict[str, Any] = {}
    root_cause: str | None = None
    environment: dict[str, Any] = {}
    tags: list[str] = []
    source_references: list[str] = []
    evidence: list[Evidence] = []  # client-reported; cannot by itself verify a memory
    visibility: Literal["workspace", "private"] = "workspace"
    expires_at: datetime | None = None
    agent_id: uuid.UUID | None = None  # honoured only for user principals, validated against workspace


class MemoryUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    problem: str | None = None
    error_message: str | None = None
    successful_solution: str | None = None
    root_cause: str | None = None
    environment: dict[str, Any] | None = None
    tags: list[str] | None = None
    visibility: Literal["workspace", "private"] | None = None
    archived: bool | None = None
    expires_at: datetime | None = None


class MemoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    workspace_id: uuid.UUID
    source_agent_id: uuid.UUID | None
    source_task_id: uuid.UUID | None
    memory_type: str
    title: str
    content: str
    problem: str | None
    error_message: str | None
    attempted_solutions: list
    failed_attempts: list
    successful_solution: str | None
    solution_data: dict
    root_cause: str | None
    environment: dict
    tags: list
    source_references: list
    verification_status: str
    confidence_score: float
    vector_sync_status: str
    visibility: str
    version: int
    archived: bool
    contradiction_group_id: uuid.UUID | None
    reuse_count: int
    successful_reuse_count: int
    failed_reuse_count: int
    created_at: datetime
    updated_at: datetime
    last_accessed_at: datetime | None
    expires_at: datetime | None


class SearchIn(BaseModel):
    query: str = Field(min_length=1, max_length=4000)
    memory_type: MemoryType | None = None
    limit: int = Field(default=5, ge=1, le=50)
    environment: dict[str, Any] = {}
    alpha: float | None = Field(default=None, ge=0, le=1)


class SearchHit(BaseModel):
    memory: MemoryOut
    score: float
    components: dict[str, float]
    content_is_untrusted: bool = True


class ValidateIn(BaseModel):
    check_id: str | None = None  # allowlisted server-side deterministic check
    check_input: dict[str, Any] | None = None  # defaults to memory.solution_data.check_input
    requested_status: Literal["disputed", "invalid", "unverified"] | None = None
    evidence: list[Evidence] = []
    note: str | None = None


class FeedbackIn(BaseModel):
    outcome: Literal["helped", "failed"]
    feedback: str | None = None
    execution_id: uuid.UUID | None = None
