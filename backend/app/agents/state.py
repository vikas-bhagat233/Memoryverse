import operator
from typing import Annotated, Any, TypedDict


class AgentState(TypedDict, total=False):
    task: str
    agent_type: str
    scenario_id: str | None
    context: str | None
    memory_enabled: bool
    memory_limit: int
    env: dict
    config: dict
    final_config: dict | None
    retrieved: list[dict]
    events: Annotated[list, operator.add]
    failed_attempts: Annotated[list, operator.add]
    generated_memory_ids: Annotated[list, operator.add]
    tool_calls: int
    retries: int
    input_tokens: int
    output_tokens: int
    memory_calls: int
    success: bool
    strategy_source: str
    reused_memory_id: str | None
    reuse_failed_ids: list[str]
    evidence: list[dict]
    output: dict[str, Any]
    error: str | None
