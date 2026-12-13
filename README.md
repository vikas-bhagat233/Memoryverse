# MemoryVerse
**One Agent Learns. Every Agent Evolves.**

A shared, verified memory layer for autonomous AI agents. Agents search past experiences (including other agents' failures) before acting, a deterministic check validates the outcome, and the experience is stored for the next agent. External agents join through an MCP server.

## Status: what was actually verified

This project was generated and tested in a sandbox **without Docker, Weaviate, PostgreSQL, a GPU or an LLM key**. Be clear about what that means:

| Area | Status |
|---|---|
| Backend logic (auth, memory lifecycle, hybrid search + ranking, dedup/conflicts, validation, agents/LangGraph, benchmark isolation, partial-failure sync) | **28 automated tests pass** (SQLite + in-process vector store + lexical hash embedder) |
| MCP server | **2 unit tests pass** + **real end-to-end run**: backend + MCP server over streamable HTTP + external MCP client (`scripts/demo_mcp_client.py`): Agent A solved a task, a second agent's key retrieved the *verified* memory via `search_memory` |
| Alembic migration | Generated from the models; upgrade/downgrade verified on **SQLite only** |
| Frontend | `tsc` typecheck + `vite build` succeed. **Not clicked through in a browser** |
| Weaviate store (`app/vector/client.py`, `schema.py`) | Written against `weaviate-client` v4 API, **not run against a live Weaviate**. Expect to fix small API details on first run |
| Sentence Transformers (`all-MiniLM-L6-v2`) | Code path written, **not run** here (tests use a lexical hash embedder) |
| OpenRouter / LLM path | Written (LangChain `ChatOpenAI`), **never called**. Without a key agents use a deterministic scripted strategy, labelled `strategy: scripted` everywhere |
| Docker Compose / Dockerfiles | Written, **never built** |

Please run `docker compose up --build` and `make test` yourself and treat the first run as a shakedown.

## Quick start

```bash
# 1. config (Linux/macOS: make env). Windows: copy .env.example to .env and set JWT_SECRET + POSTGRES_PASSWORD (+ same password in DATABASE_URL)
make env
# 2. start everything
docker compose up --build -d          # first build downloads torch(CPU) + the embedding model
# 3. open
#   UI         http://localhost:5173
#   API docs   http://localhost:8000/docs
#   MCP        http://localhost:8001/mcp
```
Register in the UI, then **Agent Management → create two agents** (a *coding* and a *debugging* one). Follow `docs/DEMO_SCRIPT.md`.

Ports: frontend 5173, API 8000, MCP 8001, Weaviate 8080/50051, PostgreSQL **5433** (host). All bound to 127.0.0.1. Weaviate runs with anonymous access: never expose it publicly.

### Local dev without Docker (tests / quick look)
```bash
cd backend && pip install -r requirements-dev.txt
DATABASE_URL=sqlite:///./dev.db JWT_SECRET=dev-secret-dev-secret VECTOR_BACKEND=memory EMBEDDING_BACKEND=hash uvicorn app.main:app --port 8000
cd frontend && npm install && npm run dev
```
`VECTOR_BACKEND=memory` / `EMBEDDING_BACKEND=hash` are for tests/dev only: non-persistent and **not semantic**.

## How it works

```
React UI ──► FastAPI ──► MemoryService ◄── LangGraph agents (coding / debugging / research / validation)
                 ▲            │  ├─ PostgreSQL  (authoritative: records, permissions, lifecycle, evidence)
 MCP server ─────┘ (REST)     │  └─ Weaviate    (AgentMemory: self-provided MiniLM vectors, HNSW cosine, BM25, tenant per workspace)
```
* **One business-logic layer.** The REST API, the agents and the MCP server all go through `MemoryService`. The MCP server is a thin client that forwards the caller's own API key to the backend, so permissions are enforced in one place.
* **Verification is evidence-based.** `verified` can only be set by an allowlisted, server-run deterministic check (`services/checks.py`). Client-reported evidence is stored but cannot self-verify; editing a verified memory resets it to `unverified`. No LLM verdict counts as proof.
* **Ranking** (heuristic, not a probability): `0.50·relevance + 0.30·verification + 0.10·recency + 0.10·reuse-feedback`, each in [0,1]. Permission, validity (archived/expired/invalid) and environment-compatibility filters run first. PostgreSQL decides what is returned; a vector hit that PG doesn't permit is dropped.
* **Dedup & conflicts.** Exact content hash → duplicate. Cosine ≥ `DEDUP_SIMILARITY_THRESHOLD` with the same type, compatible environment and same solution → merged (versioned). Same problem but a different structured rule → both kept and flagged `contradicts` (never overwritten).
* **Safety.** Secrets/emails are redacted before storage. Retrieved memories are marked untrusted and are never executed: agents only apply remediation *rules* from an allowlist (`checks.RULES`), and the result is re-verified by a deterministic check. Retries, attempts and wall-clock are bounded.
* **Partial failures.** If vector indexing fails the memory is stored as `pending` (not searchable) and `POST /api/memories/sync/retry` re-syncs it. Deletion first blocks exposure in PG (`delete_pending`), then removes the vector, then the row.
* **Benchmark isolation.** Every repeat runs in a *fresh temporary workspace* (own rows, own Weaviate tenant). The baseline runs with memory disabled and the result records `baseline_memory_calls` (asserted 0). Temp data is deleted afterwards.

### The demo scenario (deterministic)
Two phrasings of the same Docker Compose problem (app container → PostgreSQL "connection refused", different service names/ports). The "tool" is a static Docker-networking check (`compose_db_url`): inside the compose network use the **service name** and the **container port**, not `localhost`/the host-mapped port. Agent A discovers this through failed attempts; Agent B retrieves the verified procedure and passes in one check.

## Measured benchmark (actual output, with caveats)

`python scripts/run_benchmark.py --repeats 3` in the build sandbox (scripted strategy, no LLM, hash embedder, in-process vector store, SQLite):

| Metric (mean of 3) | Without memory | With memory | Change |
|---|---|---|---|
| Task success | 100% | 100% | 0% |
| Tool calls (incl. validation) | 4.0 | 2.0 | −50% |
| Failed attempts | 2.0 | 0.0 | −100% |
| Retries | 2.0 | 0.0 | −100% |
| Execution time | 11.3 ms | 15.5 ms | **+37%** |
| Tokens | 0 | 0 | n/a (no LLM) |

Read this honestly: the checks run in microseconds, so memory *retrieval overhead outweighs* the saved attempts in wall-clock time here. The saved tool calls and failed attempts are real but come from a **fixed, naive no-memory strategy**, so they show the mechanism works, not how much a real LLM would save. Run it with `OPENROUTER_*` set for LLM-driven numbers (token counts are then recorded).

## API, MCP, docs
* Interactive OpenAPI: `/docs`. Endpoint summary: `docs/API_REFERENCE.md`
* MCP setup & 10 tools: `docs/MCP_INTEGRATION.md`, external client demo: `scripts/demo_mcp_client.py`
* Architecture: `docs/ARCHITECTURE.md`, demo walkthrough: `docs/DEMO_SCRIPT.md`

## Tests
```bash
make test        # backend: 28 tests
make test-mcp    # mcp-server: 2 tests (needs: pip install -r mcp-server/requirements.txt pytest)
cd frontend && npm run build
```
Tested with: Python 3.12, FastAPI 0.168, SQLAlchemy 2.0.x (pinned `<2.1`), Pydantic 2.14, Alembic 1.20, LangGraph 1.3, PyJWT 2.7, `mcp` 1.30 (pinned `<2`: v2 renamed `FastMCP` to `MCPServer`), Node 20 / Vite 5 / React 18 / Tailwind 3.

## Known limitations & deviations from the original spec
* **Not verified live:** Weaviate, Sentence Transformers, OpenRouter, Docker builds, browser behaviour, PostgreSQL migration (see Status).
* **No SSE streaming.** The execute call returns the full event list; the Playground renders it as a timeline after completion (not live).
* **UI primitives are hand-written shadcn-style components**, not generated with the shadcn CLI. Dark theme only (no light theme toggle). Framer Motion isn't used (CSS animation instead).
* **Only tool-verified scenarios execute** (`docker-db-a/b`). Free-form tasks are rejected for coding/debugging agents because there is no sandboxed executor; arbitrary command execution is deliberately not implemented. The Research agent needs an LLM and keeps only claims whose quoted evidence is found verbatim in the supplied document.
* Working memory is LangGraph state only (the `working` type exists in the schema but nothing persists it automatically).
* Contradiction detection is heuristic (different structured `rule` for highly similar problems). Automatic expiry/archiving functions exist (`lifecycle_service`) but are not scheduled; call them from cron/a task runner.
* Analytics date/agent filters are applied client-side over the latest 100 executions. Roles are minimal (workspace owner = full access; API keys get scoped memory/history permissions only).
* No rate limiting. Weaviate has no auth in the compose file.

## Future scope
SSE streaming, sandboxed code execution for the Coding agent, scheduled lifecycle jobs, richer conflict resolution, per-key rate limits, OAuth for MCP, more verified check types.
