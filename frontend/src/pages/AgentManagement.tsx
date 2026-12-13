import { Plus } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageTitle } from "../components/ui";
import { api, errMsg } from "../lib/api";
import { useFetch } from "../lib/hooks";
import { pct } from "../lib/utils";

export default function AgentManagement() {
  const { data, loading, error, reload } = useFetch<any[]>("/api/agents");
  const [f, setF] = useState({ name: "", agent_type: "coding", model_name: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const act = async (p: Promise<any>) => {
    setErr("");
    setBusy(true);
    try {
      await p;
      reload();
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  const create = (e: FormEvent) => {
    e.preventDefault();
    if (!f.name.trim()) return setErr("Agent name is required");
    act(api.post("/api/agents", { ...f, name: f.name.trim() }).then(() => setF({ ...f, name: "" })));
  };

  return (
    <div>
      <PageTitle title="Agent Management" sub="Create and configure agents that share one memory" />
      <Card className="mb-6">
        <form onSubmit={create} className="grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[1fr_180px_1.2fr_auto]">
          <label className="text-sm font-medium text-slate-200">
            Name
            <input
              required
              className="input mt-1.5"
              placeholder="e.g. Coding Agent A"
              value={f.name}
              onChange={(e) => setF({ ...f, name: e.target.value })}
            />
          </label>
          <label className="text-sm font-medium text-slate-200">
            Type
            <select
              className="input mt-1.5"
              value={f.agent_type}
              onChange={(e) => setF({ ...f, agent_type: e.target.value })}
            >
              {["coding", "debugging", "research", "validation"].map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-200">
            LLM model (OpenRouter id, optional)
            <input
              className="input mt-1.5"
              placeholder="Default (OPENROUTER_MODEL)"
              value={f.model_name}
              onChange={(e) => setF({ ...f, model_name: e.target.value })}
            />
          </label>
          <Button type="submit" loading={busy} className="h-[38px] self-end">
            <Plus className="h-4 w-4" />
            Create agent
          </Button>
        </form>
      </Card>

      {err && <div className="mb-4"><ErrorBox msg={err} /></div>}
      {error && <div className="mb-4"><ErrorBox msg={error} /></div>}
      {loading && <Loading />}
      {data && !data.length && <Empty title="No agents yet" hint="Create one above." />}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {data?.map((a) => {
          const s = a.stats || {};
          return (
            <Card key={a.id} className="flex flex-col justify-between transition-colors hover:border-border-strong">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="text-base font-semibold text-txt">{a.name}</div>
                    <div className="mt-1.5 flex flex-wrap gap-2">
                      <Badge kind="purple">{a.agent_type}</Badge>
                      <Badge kind={a.status === "active" ? "success" : "default"}>{a.status}</Badge>
                    </div>
                  </div>
                </div>
                <div className="mt-2.5 text-xs text-muted">
                  Model: <span className="text-slate-300">{a.model_name || "default (OPENROUTER_MODEL)"}</span>
                </div>
                <dl className="mt-4 grid grid-cols-2 gap-3 rounded-lg border border-border/70 bg-bg/70 p-3 text-sm">
                  <div>
                    <dt className="text-xs text-muted">Tasks</dt>
                    <dd className="font-semibold text-txt">{s.tasks_completed ?? 0}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Success rate</dt>
                    <dd className="font-semibold text-txt">{pct(s.success_rate)}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Memories contributed</dt>
                    <dd className="font-semibold text-txt">{s.memories_contributed ?? 0}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Memories retrieved</dt>
                    <dd className="font-semibold text-txt">{s.memories_retrieved ?? 0}</dd>
                  </div>
                  <div>
                    <dt className="text-xs text-muted">Avg time</dt>
                    <dd className="font-semibold text-txt">
                      {s.avg_execution_time != null ? `${(s.avg_execution_time * 1000).toFixed(0)} ms` : "—"}
                    </dd>
                  </div>
                </dl>
              </div>
              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-border/70 pt-3">
                <Link
                  to={`/app/history?agent=${a.id}`}
                  className="inline-flex items-center justify-center rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-txt transition-colors hover:border-border-strong hover:bg-white/[0.06]"
                >
                  History
                </Link>
                <Button
                  variant="ghost"
                  className="!px-3 !py-1.5 text-xs"
                  onClick={() => act(api.patch(`/api/agents/${a.id}`, { status: a.status === "active" ? "inactive" : "active" }))}
                >
                  {a.status === "active" ? "Deactivate" : "Activate"}
                </Button>
                <Button
                  variant="ghost"
                  className="!px-3 !py-1.5 text-xs"
                  onClick={() => {
                    const m = prompt("LLM model id (blank = default)", a.model_name);
                    if (m !== null) act(api.patch(`/api/agents/${a.id}`, { model_name: m }));
                  }}
                >
                  Edit model
                </Button>
                <Button
                  variant="danger"
                  className="!px-3 !py-1.5 text-xs"
                  onClick={() => confirm(`Delete agent "${a.name}" and its history?`) && act(api.delete(`/api/agents/${a.id}`))}
                >
                  Delete
                </Button>
              </div>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
