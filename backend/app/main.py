import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.router import api_router
from app.config import get_settings
from app.core.exceptions import register_handlers
from app.utils.logging import setup_logging

log = logging.getLogger("memoryverse")


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()  # fails fast if required configuration is missing
    setup_logging()
    if s.database_url.startswith("sqlite"):
        from app.db.init_db import create_all
        create_all()
    if s.vector_backend == "memory" and s.database_url not in ("sqlite://", "sqlite:///:memory:"):
        try:
            from sqlalchemy import select
            from app.db.session import SessionLocal
            from app.models import Memory
            from app.services.memory_service import MemoryService
            with SessionLocal() as db:
                svc = MemoryService(db)
                rows = db.scalars(select(Memory).where(Memory.archived == False)).all()  # noqa: E712
                for m in rows:
                    svc.index(m)
                if rows:
                    db.commit()
                    log.info("Rehydrated %d memories into in-memory vector store", len(rows))
        except Exception:
            log.warning("Skipping in-memory vector rehydration at startup", exc_info=True)
    log.info("MemoryVerse started (env=%s, vector=%s, embeddings=%s)", s.app_env, s.vector_backend, s.embedding_backend)
    yield


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(title=s.app_name, version="1.0.0", description="One Agent Learns. Every Agent Evolves.", lifespan=lifespan)
    cors_kwargs: dict = dict(
        allow_origins=s.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key"],
    )
    if s.cors_origin_regex:
        cors_kwargs["allow_origin_regex"] = s.cors_origin_regex
    app.add_middleware(CORSMiddleware, **cors_kwargs)
    register_handlers(app)
    app.include_router(api_router)

    @app.get("/", tags=["health"])
    def root():
        return {"name": s.app_name, "status": "ok", "docs": "/docs", "health": "/health"}

    @app.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    @app.get("/health/ready", tags=["health"])
    def ready():
        from app.db.session import engine
        from app.vector.client import get_vector_store
        checks = {}
        try:
            with engine.connect() as c: c.execute(text("select 1"))
            checks["postgres"] = "ok"
        except Exception as e: checks["postgres"] = f"error: {type(e).__name__}"
        try: checks["vector_store"] = "ok" if get_vector_store().ping() else "not ready"
        except Exception as e: checks["vector_store"] = f"error: {type(e).__name__}"
        ok = all(v == "ok" for v in checks.values())
        from fastapi.responses import JSONResponse
        return JSONResponse({"status": "ready" if ok else "degraded", **checks}, status_code=200 if ok else 503)

    return app


app = create_app()
