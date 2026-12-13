import os
from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    backend_url: str = "http://localhost:8000"
    mcp_host: str = "127.0.0.1"
    mcp_port: int = 8001
    # Used ONLY for stdio (no HTTP headers). For streamable HTTP each client sends its own X-API-Key.
    mcp_default_api_key: str = ""

    @model_validator(mode="after")
    def _normalize(self):
        self.backend_url = self.backend_url.strip().rstrip("/")
        if self.backend_url and "://" not in self.backend_url:
            self.backend_url = f"https://{self.backend_url}"
        # On Render and similar PaaS hosts, PORT is injected by the platform and traffic only routes there.
        render_port = os.getenv("PORT")
        if render_port and render_port.isdigit():
            self.mcp_port = int(render_port)
            if self.mcp_host in ("127.0.0.1", "localhost"):
                self.mcp_host = "0.0.0.0"
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
