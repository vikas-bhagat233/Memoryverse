# Architecture

**Layers.** `api/v1/*` (thin routers) → `services/*` (business logic) → `models/*` (PostgreSQL) and `vector/*` (Weaviate).
Agents (`agents/graph.py`, LangGraph) call `MemoryService` through `agents/memory_hooks.py`. The MCP server (`mcp-server/`) calls the REST API with the caller's API key.

**Identity & isolation.** `dependencies.get_principal` resolves a JWT (user, full permissions in their workspace) or `X-API-Key` (SHA-256 hashed at rest, scoped permissions, optionally bound to one agent). Workspace and agent identity come only from credentials. Weaviate uses one tenant per workspace; PostgreSQL rows carry `workspace_id` and every query filters on it.

**Memory ingestion** (`MemoryService.store_memory`): redact secrets → classify type → exact-hash dedup → embed → semantic dedup / relationship detection (vector search) → insert (PG) → evidence rows → index (Weaviate; failure ⇒ `pending`) → audit log.

**Retrieval** (`MemoryService.search`): embed query → Weaviate hybrid (alpha configurable, per-request override) over `limit×4` candidates → load PG rows → drop archived/expired/invalid/not-permitted/env-incompatible → rank (`ranking_service`) → top-N → update `last_accessed_at`.

**LangGraph workflow** (`agents/graph.py`): receive → classify → search memory (if enabled) → reuse (apply allowlisted rule from a retrieved memory, run check) | generate (LLM or scripted attempts, each checked) → validate (independent re-check by the Validation agent) → store (verified memory with system-check evidence, or failure memory) → feedback (helped/failed counters) → finish. Bounds: `AGENT_MAX_RETRIES+1` attempts, wall-clock timeout, `recursion_limit=25`.

**Data model.** users, workspaces, agents, tasks, executions, memories (+ memory_versions, memory_feedback, memory_relationships, validation_records), api_keys, audit_logs, benchmark_runs. UUID keys, FKs with cascades, indexes on workspace/created/status. Memory content lives in PG; Weaviate stores the searchable copy under the **same UUID**.

**Not implemented:** SSE streaming, scheduled lifecycle jobs, sandboxed code execution.
