from pydantic import BaseModel, Field


class BenchmarkIn(BaseModel):
    scenario_learn: str = "docker-db-a"
    scenario_reuse: str = "docker-db-b"
    repeats: int = Field(default=1, ge=1, le=5)
    model_name: str | None = None
