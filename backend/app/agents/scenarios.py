"""Reproducible debugging scenarios with deterministic verification (see services/checks.py).
Two phrasings of the same root cause, in different compose layouts, so reuse requires generalisation."""

SCENARIOS = {
    "docker-db-a": {
        "title": "FastAPI -> PostgreSQL connection refused (service 'db')",
        "agent_type": "coding",
        "task": ("My FastAPI container cannot connect to PostgreSQL in Docker Compose. "
                 'Error: psycopg2.OperationalError: connection to server at "localhost" (127.0.0.1), port 5433 failed: Connection refused'),
        "environment": {"language": "python", "database": "postgresql", "runtime": "docker-compose"},
        "config": {"services": {"db": {"image": "postgres:16", "ports": ["5433:5432"]}, "api": {"image": "python:3.12"}},
                   "env": {"DATABASE_URL": "postgresql://app:changeme@localhost:5433/appdb"}},
    },
    "docker-db-b": {
        "title": "Backend cannot reach postgres container (service 'postgres')",
        "agent_type": "debugging",
        "task": ('Backend service in docker compose fails to reach the postgres database. '
                 'could not connect to server: Connection refused. Is the server running on host "127.0.0.1" and accepting TCP/IP connections on port 5434?'),
        "environment": {"language": "python", "database": "postgresql", "runtime": "docker-compose"},
        "config": {"services": {"postgres": {"image": "postgres:15", "ports": ["5434:5432"]}, "backend": {"image": "python:3.11"}},
                   "env": {"DATABASE_URL": "postgresql://svc:changeme@127.0.0.1:5434/shop"}},
    },
}


def list_scenarios() -> list[dict]:
    return [{"id": k, "title": v["title"], "agent_type": v["agent_type"], "task": v["task"]} for k, v in SCENARIOS.items()]
