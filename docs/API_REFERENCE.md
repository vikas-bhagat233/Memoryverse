# API reference (summary — full schema at `/docs`)

Auth: `Authorization: Bearer <jwt>` or `X-API-Key: mv_...`. All memory/agent/history routes are workspace-scoped.

| Area | Endpoints |
|---|---|
| Health | `GET /health`, `GET /health/ready` |
| Auth | `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me` |
| Agents | `GET/POST /api/agents`, `GET/PATCH/DELETE /api/agents/{id}`, `POST /api/agents/{id}/execute`, `GET /api/agents/scenarios` |
| Memories | `GET/POST /api/memories`, `POST /api/memories/search`, `GET/PATCH/DELETE /api/memories/{id}` (`?hard=false` expires), `POST /api/memories/{id}/validate`, `POST /api/memories/{id}/feedback`, `POST /api/memories/sync/retry` |
| Tasks / executions | `GET /api/tasks`, `/api/tasks/{id}`, `/api/executions`, `/api/executions/{id}` |
| Analytics | `/api/analytics/overview`, `memory-distribution`, `agent-performance`, `memory-network`, `reuse-history` |
| Evaluation | `POST /api/evaluation/run`, `GET /api/evaluation/results`, `GET /api/evaluation/results/{id}` |
| Integrations | `GET /api/integrations/mcp/status`, `/mcp/tools`, `GET/POST /api/integrations/api-keys`, `DELETE /api/integrations/api-keys/{id}` |
| Misc | `GET /api/settings`, `GET /api/workspaces/current` |

Search body: `{query, memory_type?, limit, environment?, alpha?}` (alpha: 1 = vector only, 0 = BM25 only). Each hit has `score` and `components` (relevance, verification, recency, reuse).
