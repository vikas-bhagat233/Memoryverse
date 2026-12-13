import { Play } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageTitle } from "../components/ui";
import { api, errMsg } from "../lib/api";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";

export default function AgentPlayground() {
  const agents = useFetch<any[]>("/api/agents");
  const scen = useFetch<any[]>("/api/agents/scenarios");
  const [agent, setAgent] = useState("");
  const [sid, setSid] = useState("");
  const [task, setTask] = useState("");
  const [model, setModel] = useState("");
  const [mem, setMem] = useState(true);
  const [limit, setLimit] = useState(5);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [ex, setEx] = useState<any>(null);

  const pick = (id: string) => {
    setSid(id);
    const s = scen.data?.find((x) => x.id === id);
    if (s) {
      setTask(s.task);
      const a = agents.data?.find((x) => x.agent_type === s.agent_type && x.status === "active");
      if (a && !agent) setAgent(a.id);
    }
  };

  const run = async () => {
    setBusy(true);
    setErr("");
    setEx(null);
    try {
      const res = await api.post(`/api/agents/${agent}/execute`, {
        task,
        scenario_id: sid || null,
        memory_enabled: mem,
        memory_limit: limit,
        model_name: model || null,
      });
      setEx(res.data);
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  const retrieved = ex?.output?.retrieved || [];

  return (
    <div>
      <PageTitle
        title="Agent Playground"
        sub="Run a tool-verified task and watch the observable workflow (no hidden reasoning is shown)"
      />
      <div className="grid gap-4 lg:grid-cols-[320px_1fr_340px]">
        <Card className="space-y-4 self-start">
          <label className="block text-sm font-medium text-slate-200">
            Agent
            <select className="input mt-1.5" value={agent} onChange={(e) => setAgent(e.target.value)}>
              <option value="">Select…</option>
              {agents.data
                ?.filter((a) => a.status === "active")
                .map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.agent_type})
                  </option>
                ))}
            </select>
          </label>
          <label className="block text-sm font-medium text-slate-200">
            Scenario
            <select className="input mt-1.5" value={sid} onChange={(e) => pick(e.target.value)}>
              <option value="">Custom (research only)…</option>
              {scen.data?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          </label>
          <label className="block text-sm font-medium text-slate-200">
            Task
            <textarea className="input mt-1.5 h-32 resize-y" value={task} onChange={(e) => setTask(e.target.value)} />
          </label>
          <label className="block text-sm font-medium text-slate-200">
            LLM model (optional)
            <input
              className="input mt-1.5"
              placeholder="default from server"
              value={model}
              onChange={(e) => setModel(e.target.value)}
            />
          </label>
          <label className="flex cursor-pointer items-center gap-2.5 text-sm font-medium text-slate-200">
            <input type="checkbox" className="h-4 w-4 rounded" checked={mem} onChange={(e) => setMem(e.target.checked)} />
            Use shared memory
          </label>
          <label className="block text-sm font-medium text-slate-200">
            Memories to retrieve: <span className="font-semibold text-primary">{limit}</span>
            <input
              type="range"
              min={1}
              max={10}
              value={limit}
              onChange={(e) => setLimit(+e.target.value)}
              className="mt-2 w-full cursor-pointer"
            />
          </label>
          <Button className="w-full" loading={busy} disabled={!agent || !task} onClick={run}>
            <Play className="h-4 w-4" />
            Execute
          </Button>
          {err && <ErrorBox msg={err} />}
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Workflow timeline</h2>
          {!ex && !busy && (
            <Empty title="No run yet" hint="Pick a scenario, then execute. Run Agent A first, then a second agent." />
          )}
          {busy && <Loading />}
          {ex && (
            <>
              <div className="mb-4 flex flex-wrap gap-2">
                <Badge kind={ex.success ? "success" : "failed"}>{ex.success ? "Succeeded" : "Failed"}</Badge>
                <Badge kind="info">strategy: {ex.strategy_source}</Badge>
                {ex.error_message && <Badge kind="failed">{ex.error_message}</Badge>}
              </div>
              <ol className="space-y-3 border-l-2 border-border pl-4">
                {ex.events.map((e: any, i: number) => (
                  <li key={i} className="relative text-sm">
                    <span
                      className={`absolute -left-[22px] top-1.5 h-2.5 w-2.5 rounded-full ring-2 ring-card ${
                        /fail|error/.test(e.type)
                          ? "bg-bad"
                          : /succe|saved|selected|completed/.test(e.type)
                            ? "bg-ok"
                            : "bg-cyan"
                      }`}
                    />
                    <span className="font-mono text-xs text-muted">
                      {e.type} · {new Date(e.t).toLocaleTimeString()}
                    </span>
                    <div className="mt-0.5 text-slate-100">{e.message}</div>
                  </li>
                ))}
              </ol>
              {ex.output?.final_config && (
                <pre className="code-block mt-4 text-emerald-300">
                  {JSON.stringify(ex.output.final_config.env, null, 2)}
                </pre>
              )}
            </>
          )}
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Retrieved memories</h2>
          {!retrieved.length ? (
            <Empty title={ex ? (mem ? "Nothing relevant retrieved" : "Memory disabled") : "No memories yet"} />
          ) : (
            <ul className="space-y-3">
              {retrieved.map((r: any) => (
                <li key={r.id} className="rounded-lg border border-border/80 bg-bg p-3.5 text-sm">
                  <div className="font-semibold text-txt">{r.title}</div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    <Badge kind={r.verification_status}>{r.verification_status}</Badge>
                    <Badge kind="info">score {r.score}</Badge>
                  </div>
                  <div className="mt-2 font-mono text-xs text-muted">
                    rel {r.components.relevance} · verif {r.components.verification} · recency {r.components.recency} ·
                    reuse {r.components.reuse}
                  </div>
                  <div className="mt-1 text-xs text-muted">
                    env: {Object.values(r.environment || {}).join(", ") || "—"}
                  </div>
                  {r.successful_solution && (
                    <p className="mt-2 rounded border border-ok/25 bg-ok/10 p-2 text-xs text-emerald-200">
                      {r.successful_solution}
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
          {ex?.output?.evidence?.[0] && (
            <div className="mt-4 text-xs">
              <div className="mb-1.5 font-medium text-muted">Validation evidence (server check)</div>
              <pre className="code-block">{JSON.stringify(ex.output.evidence[0], null, 2)}</pre>
            </div>
          )}
        </Card>
      </div>

      {ex && (
        <Card className="mt-4">
          <div className="grid grid-cols-2 gap-4 text-sm md:grid-cols-4 lg:grid-cols-8">
            {[
              ["Time", `${(ex.execution_time * 1000).toFixed(0)} ms`],
              ["Input tokens", ex.input_tokens],
              ["Output tokens", ex.output_tokens],
              ["Tool calls", ex.tool_calls],
              ["Retries", ex.retry_count],
              ["Memories retrieved", retrieved.length],
              ["Failed attempts", ex.output?.failed_attempts?.length ?? 0],
              ["Outcome", ex.success ? "success" : "failed"],
            ].map(([k, v]) => (
              <div key={k as string}>
                <div className="text-xs text-muted">{k}</div>
                <div className="mt-0.5 font-semibold text-txt">{v}</div>
              </div>
            ))}
          </div>
          <p className="mt-3 text-xs text-muted">
            Executed {fmtDate(ex.created_at)}. Tokens are 0 when no LLM is configured (scripted strategy).
          </p>
        </Card>
      )}
    </div>
  );
}
