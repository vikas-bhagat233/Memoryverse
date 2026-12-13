import uuid
from dataclasses import dataclass, field

from fastapi import HTTPException

ALL_PERMISSIONS = {"memory:read", "memory:write", "memory:validate", "memory:delete", "history:read",
                   "agent:manage", "agent:execute", "keys:manage"}


@dataclass
class Principal:
    """Who is calling. Agent identity and workspace come from credentials, never from client input."""
    workspace_id: uuid.UUID
    kind: str  # user | api_key
    user_id: uuid.UUID | None = None
    agent_id: uuid.UUID | None = None
    permissions: set[str] = field(default_factory=set)

    @property
    def actor(self) -> str:
        return str(self.agent_id or self.user_id or "unknown")

    def require(self, perm: str) -> None:
        if perm not in self.permissions:
            raise HTTPException(403, f"Missing permission: {perm}")
