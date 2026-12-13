import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ExecutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    task_id: uuid.UUID
    agent_id: uuid.UUID
    output: dict
    success: bool
    execution_time: float
    input_tokens: int
    output_tokens: int
    tool_calls: int
    retry_count: int
    error_message: str | None
    memory_mode: bool
    model_name: str
    strategy_source: str
    retrieved_memory_ids: list
    generated_memory_ids: list
    events: list
    created_at: datetime


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    agent_id: uuid.UUID
    input: str
    status: str
    created_at: datetime
    completed_at: datetime | None
