# Hackathon demo (reproducible)

0. `make env && docker compose up --build -d`; register at http://localhost:5173; **Agent Management** → create *Agent A* (coding) and *Agent B* (debugging).
1. **Problem** (landing page): agents repeat each other's mistakes.
2. **Agent A learns** — Playground → Agent A, scenario "FastAPI → PostgreSQL connection refused (service 'db')", memory on, Execute. Timeline shows two failed attempts (each with the checker's reason), then success, independent validation, and a **verified** memory saved with system-check evidence.
3. **Agent B reuses** — Agent B, scenario "Backend cannot reach postgres container", Execute. Timeline: memory retrieved (different wording/service names) → rule applied → check passes in one call → "Reuse outcome recorded: helped".
4. **Network** — Memory Network: Agent A ─contributed→ memory ←retrieved─ Agent B (real DB edges). Double-click the memory for evidence/versions/reuse history.
5. **MCP** — MCP Integration page: create a key bound to a third agent, then run `python scripts/demo_mcp_client.py` (or connect Claude Code with the shown command) and call `search_memory`.
6. **Benchmark Lab** — run with 3 repeats. Report exactly what it shows (tool calls/failed attempts down; wall-clock may go *up* because retrieval overhead exceeds microsecond-scale checks). Note the `strategy: scripted` badge unless an LLM is configured.
Close: *One Agent Learns. Every Agent Evolves.*
