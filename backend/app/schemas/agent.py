import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AgentType = Literal["coding", "debugging", "research", "validation"]


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    agent_type: AgentType
    model_name: str = ""


class AgentUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    model_name: str | None = None
    status: Literal["active", "inactive"] | None = None


class AgentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    description: str
    agent_type: str
    model_name: str
    status: str
    created_at: datetime


class ExecuteIn(BaseModel):
    task: str = Field(min_length=1, max_length=8000)
    scenario_id: str | None = None
    context: str | None = Field(default=None, max_length=50000)  # source document for research agent
    memory_enabled: bool = True
    memory_limit: int = Field(default=5, ge=1, le=20)
    model_name: str | None = None
