"""Environment-based configuration, validated at startup."""
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_name: str = "MemoryVerse"
    app_env: str = "development"
    database_url: str = ""
    weaviate_url: str = "http://localhost:8080"
    weaviate_api_key: str = ""
    weaviate_grpc_port: int = 50051
    vector_backend: str = "weaviate"  # weaviate | memory (in-process; tests/dev only)
    openrouter_api_key: str = ""
    openrouter_model: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_backend: str = "sentence-transformers"  # | hash (lexical, tests only)
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    frontend_url: str = "http://localhost:5173"
    cors_origin_regex: str = ""
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8001
    mcp_public_url: str = ""
    memory_search_limit: int = 5
    memory_hybrid_alpha: float = 0.5
    dedup_similarity_threshold: float = 0.92
    conflict_similarity_threshold: float = 0.80
    agent_max_retries: int = 3
    agent_timeout_seconds: int = 60

    @property
    def cors_origins(self) -> list[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_url.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]

    @property
    def resolved_mcp_url(self) -> str:
        if self.mcp_public_url.strip():
            u = self.mcp_public_url.strip().rstrip("/")
            if "://" not in u:
                u = f"https://{u}"
            return u if u.endswith("/mcp") else f"{u}/mcp"
        return f"http://{self.mcp_host}:{self.mcp_port}/mcp"

    @model_validator(mode="after")
    def _validate(self):
        self.database_url = self.database_url.strip()
        if self.database_url.startswith("postgres://"):
            self.database_url = "postgresql+psycopg2://" + self.database_url[len("postgres://"):]
        elif self.database_url.startswith("postgresql://"):
            self.database_url = "postgresql+psycopg2://" + self.database_url[len("postgresql://"):]

        self.weaviate_url = self.weaviate_url.strip()
        self.weaviate_api_key = self.weaviate_api_key.strip()
        self.openrouter_api_key = self.openrouter_api_key.strip()
        self.openrouter_model = self.openrouter_model.strip()
        self.jwt_secret = self.jwt_secret.strip()
        self.frontend_url = self.frontend_url.strip()
        self.cors_origin_regex = self.cors_origin_regex.strip()

        problems = []
        if not self.database_url:
            problems.append("DATABASE_URL is required")
        if len(self.jwt_secret) < 16:
            problems.append("JWT_SECRET is required (min 16 chars)")
        if self.vector_backend not in ("weaviate", "memory"):
            problems.append("VECTOR_BACKEND must be 'weaviate' or 'memory'")
        if not 0.0 <= self.memory_hybrid_alpha <= 1.0:
            problems.append("MEMORY_HYBRID_ALPHA must be within [0,1]")
        if problems:
            raise ValueError("; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
