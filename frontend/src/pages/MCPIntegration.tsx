import { Check, Copy } from "lucide-react";
import { FormEvent, useState } from "react";
import { Badge, Button, Card, ErrorBox, PageTitle } from "../components/ui";
import { API_BASE_URL, api, errMsg } from "../lib/api";
import { useFetch } from "../lib/hooks";

const Code = ({ text }: { text: string }) => {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    let ok = false;
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        ok = true;
      }
    } catch {
      ok = false;
    }
    if (!ok) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        ok = document.execCommand("copy");
      } finally {
        document.body.removeChild(ta);
      }
    }
    if (ok) {
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    }
  };
  return (
    <div className="flex items-start gap-2 rounded-lg border border-border/80 bg-[#060912] p-3">
      <pre className="min-w-0 flex-1 select-all overflow-x-auto font-mono text-xs leading-relaxed text-cyan">{text}</pre>
      <button
        type="button"
        aria-label={copied ? "Copied" : "Copy"}
        className="shrink-0 rounded-md border border-border bg-card p-1.5 text-muted transition-colors hover:border-border-strong hover:text-txt"
        onClick={copy}
      >
        {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
      </button>
    </div>
  );
};

export default function MCPIntegration() {
  const st = useFetch("/api/integrations/mcp/status");
  const tools = useFetch<any[]>("/api/integrations/mcp/tools");
  const keys = useFetch<any[]>("/api/integrations/api-keys");
  const agents = useFetch<any[]>("/api/agents");
  const [name, setName] = useState("");
  const [agent, setAgent] = useState("");
  const [newKey, setNewKey] = useState("");
  const [err, setErr] = useState("");
  const [test, setTest] = useState<any>(null);
  const [q, setQ] = useState("postgres connection refused docker");

  const url = st.data?.server_url || "http://localhost:8001/mcp";
  const k = newKey || "mv_YOUR_KEY";

  const create = async (e: FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      setNewKey((await api.post("/api/integrations/api-keys", { name: name.trim(), agent_id: agent || null })).data.api_key);
      setName("");
      keys.reload();
    } catch (x) {
      setErr(errMsg(x));
    }
  };

  const revoke = async (id: string) => {
    setErr("");
    try {
      await api.delete(`/api/integrations/api-keys/${id}`);
      keys.reload();
    } catch (x) {
      setErr(errMsg(x));
    }
  };

  const ping = async () => {
    try {
      const r = await fetch(`${API_BASE_URL}/health/ready`);
      const data = await r.json();
      setTest({ backend: data, http: r.status });
    } catch (e) {
      setTest({ error: String(e) });
    }
  };

  const trySearch = async () => {
    try {
      setTest((await api.post("/api/memories/search", { query: q, limit: 3 })).data);
    } catch (e) {
      setTest({ error: errMsg(e) });
    }
  };

  return (
    <div>
      <PageTitle title="MCP Integration" sub="Let external agents share this memory over the Model Context Protocol" />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-3 text-sm font-semibold tracking-tight text-txt">Server</h2>
          <dl className="space-y-1.5 text-sm text-slate-200">
            <div>
              <span className="text-muted">URL:</span> <code className="font-mono text-cyan">{url}</code>
            </div>
            <div>
              <span className="text-muted">Transports:</span> {st.data?.transport?.join(", ") || "—"}
            </div>
            <div>
              <span className="text-muted">Auth:</span> {st.data?.auth || "—"}
            </div>
            <div>
              <span className="text-muted">Tools:</span> {st.data?.tool_count ?? "—"}
            </div>
          </dl>
          <div className="mt-4 flex gap-2">
            <Button variant="ghost" onClick={ping}>
              Test backend connection
            </Button>
          </div>
          {test && <pre className="code-block mt-3 max-h-48 overflow-auto">{JSON.stringify(test, null, 2)}</pre>}
          <p className="mt-3 text-xs leading-relaxed text-muted">
            The MCP server forwards each client's API key to this backend, so identity and permissions are enforced
            here. Use <code className="text-slate-300">scripts/demo_mcp_client.py</code> to test the MCP transport
            itself.
          </p>
        </Card>

        <Card>
          <h2 className="mb-3 text-sm font-semibold tracking-tight text-txt">API keys</h2>
          <form onSubmit={create} className="flex flex-wrap gap-2">
            <input
              required
              className="input min-w-[160px] flex-1"
              placeholder="Key name"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
            <select aria-label="Bind to agent" className="input w-auto" value={agent} onChange={(e) => setAgent(e.target.value)}>
              <option value="">Not bound to an agent</option>
              {agents.data?.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.name}
                </option>
              ))}
            </select>
            <Button type="submit">Create</Button>
          </form>
          {err && <div className="mt-3"><ErrorBox msg={err} /></div>}
          {newKey && (
            <div className="mt-3">
              <div className="mb-1.5 text-xs font-medium text-amber-300">Copy now — this key is never shown again.</div>
              <Code text={newKey} />
            </div>
          )}
          <ul className="mt-4 divide-y divide-border/60 text-sm">
            {keys.data?.map((x) => (
              <li key={x.id} className="flex items-center justify-between gap-2 py-2 first:pt-0 last:pb-0">
                <span className="flex flex-wrap items-center gap-2 text-slate-200">
                  <span className="font-medium text-txt">{x.name}</span>
                  <code className="font-mono text-xs text-muted">{x.prefix}…</code>
                  {x.agent_id && <Badge kind="purple">agent-bound</Badge>}
                </span>
                <button
                  type="button"
                  className="text-xs font-medium text-rose-400 transition-colors hover:text-rose-300 hover:underline"
                  onClick={() => confirm(`Revoke API key "${x.name}"?`) && revoke(x.id)}
                >
                  Revoke
                </button>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card className="mt-4">
        <h2 className="mb-3 text-sm font-semibold tracking-tight text-txt">Client configuration</h2>
        <div className="space-y-4">
          <div>
            <div className="mb-1.5 text-xs font-medium text-muted">Claude Code</div>
            <Code text={`claude mcp add --transport http memoryverse ${url} --header "X-API-Key: ${k}"`} />
          </div>
          <div>
            <div className="mb-1.5 text-xs font-medium text-muted">
              Generic JSON config (clients supporting streamable HTTP + headers)
            </div>
            <Code
              text={JSON.stringify(
                { mcpServers: { memoryverse: { type: "http", url, headers: { "X-API-Key": k } } } },
                null,
                2
              )}
            />
          </div>
          <div>
            <div className="mb-1.5 text-xs font-medium text-muted">stdio (local)</div>
            <Code text={`MCP_DEFAULT_API_KEY=${k} BACKEND_URL=${API_BASE_URL || "http://localhost:8000"} python mcp-server/server.py --stdio`} />
          </div>
        </div>
      </Card>

      <Card className="mt-4">
        <h2 className="mb-3 text-sm font-semibold tracking-tight text-txt">Tools</h2>
        <div className="grid gap-3 md:grid-cols-2">
          {tools.data?.map((t) => (
            <div key={t.name} className="rounded-lg border border-border/80 bg-bg p-3.5 text-sm">
              <code className="font-mono font-semibold text-violet-300">{t.name}</code>
              <p className="mt-1 text-slate-300">{t.description}</p>
              <pre className="mt-2 overflow-x-auto font-mono text-xs text-muted">{JSON.stringify(t.inputs)}</pre>
            </div>
          ))}
        </div>
      </Card>

      <Card className="mt-4">
        <h2 className="mb-3 text-sm font-semibold tracking-tight text-txt">Try search_memory</h2>
        <div className="flex flex-wrap gap-2 sm:flex-nowrap">
          <input className="input" value={q} onChange={(e) => setQ(e.target.value)} />
          <Button onClick={trySearch}>Search</Button>
        </div>
        <p className="mt-2 text-xs text-muted">Calls the same backend endpoint the MCP tool uses (runs as you).</p>
      </Card>
    </div>
  );
}
