import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Button, Card, chartTheme, chartTooltip, Empty, ErrorBox, PageTitle } from "../components/ui";
import { api, errMsg } from "../lib/api";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";

const LABEL: Record<string, string> = {
  success: "Task success",
  execution_time: "Execution time (s)",
  input_tokens: "Input tokens",
  output_tokens: "Output tokens",
  tool_calls: "Tool calls",
  failed_attempts: "Failed attempts",
  retry_count: "Retries",
};

export default function BenchmarkLab() {
  const scen = useFetch<any[]>("/api/agents/scenarios");
  const past = useFetch<any[]>("/api/evaluation/results");
  const [learn, setLearn] = useState("docker-db-a");
  const [reuse, setReuse] = useState("docker-db-b");
  const [rep, setRep] = useState(3);
  const [busy, setBusy] = useState(false);
  const [loadingId, setLoadingId] = useState<string | null>(null);
  const [err, setErr] = useState("");
  const [res, setRes] = useState<any>(null);

  const run = async () => {
    setBusy(true);
    setErr("");
    try {
      const r = (await api.post("/api/evaluation/run", { scenario_learn: learn, scenario_reuse: reuse, repeats: rep })).data;
      setRes(r);
      past.reload();
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  const open = async (id: string) => {
    setLoadingId(id);
    setErr("");
    try {
      setRes((await api.get(`/api/evaluation/results/${id}`)).data);
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setLoadingId(null);
    }
  };

  const R = res?.results;
  const agg = R?.aggregate;
  const chart =
    agg &&
    ["tool_calls", "failed_attempts", "retry_count"].map((k) => ({
      metric: LABEL[k],
      "Without memory": agg[k].without_memory,
      "With memory": agg[k].with_memory,
    }));

  return (
    <div>
      <PageTitle
        title="Benchmark Lab"
        sub="Controlled comparison. Each repeat runs in a fresh isolated workspace; the baseline cannot touch shared memory."
      />
      <Card className="mb-5">
        <div className="grid items-end gap-3 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_110px_auto]">
          <label className="text-sm font-medium text-slate-200">
            Agent A learns
            <select className="input mt-1.5" value={learn} onChange={(e) => setLearn(e.target.value)}>
              {scen.data?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-200">
            Agent B task (compared)
            <select className="input mt-1.5" value={reuse} onChange={(e) => setReuse(e.target.value)}>
              {scen.data?.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          </label>
          <label className="text-sm font-medium text-slate-200">
            Repeats
            <input
              type="number"
              min={1}
              max={5}
              className="input mt-1.5"
              value={rep}
              onChange={(e) => setRep(Math.max(1, Math.min(5, +e.target.value || 1)))}
            />
          </label>
          <Button loading={busy} onClick={run} className="h-[38px] self-end">
            Run benchmark
          </Button>
        </div>
      </Card>

      {err && <div className="mb-4"><ErrorBox msg={err} /></div>}

      {!R ? (
        <Card>
          <Empty title="No result selected" hint="Run a benchmark or open a past result below." />
        </Card>
      ) : (
        <>
          <div className="mb-4 flex flex-wrap items-center gap-2 text-xs">
            <Badge kind="success">measured · {fmtDate(res.created_at)}</Badge>
            <Badge>repeats: {R.repeats}</Badge>
            <Badge kind={R.strategy_sources.includes("llm") ? "info" : "unverified"}>
              strategy: {R.strategy_sources.join(", ")}
            </Badge>
            <Badge kind="info">retrieval effectiveness {Math.round(R.retrieval_effectiveness * 100)}%</Badge>
            <Badge kind={R.isolation.baseline_memory_calls.every((x: number) => x === 0) ? "success" : "failed"}>
              baseline memory calls: {R.isolation.baseline_memory_calls.join(",")}
            </Badge>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {[
              ["Without memory", "without_memory", "border-bad/40"],
              ["With shared memory", "with_memory", "border-ok/40"],
            ].map(([t, k, c]) => (
              <Card key={k} className={c}>
                <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">{t}</h2>
                <dl className="grid grid-cols-2 gap-3.5 text-sm">
                  {Object.keys(LABEL).map((m) => (
                    <div key={m}>
                      <dt className="text-xs text-muted">{LABEL[m]}</dt>
                      <dd className="mt-0.5 font-semibold text-txt">
                        {agg[m][k]}
                        {k === "with_memory" && agg[m].change_pct != null && agg[m].change_pct !== 0 && (
                          <span
                            className={`ml-2 inline-block whitespace-nowrap text-xs font-medium ${
                              (agg[m].change_pct < 0) !== (m === "success") ? "text-emerald-300" : "text-rose-300"
                            }`}
                          >
                            {agg[m].change_pct > 0 ? "+" : ""}
                            {agg[m].change_pct}%
                          </span>
                        )}
                      </dd>
                    </div>
                  ))}
                </dl>
              </Card>
            ))}
          </div>

          <Card className="mt-4">
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Comparison</h2>
            <ResponsiveContainer width="100%" minWidth={0} height={240}>
              <BarChart data={chart}>
                <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" />
                <XAxis dataKey="metric" stroke={chartTheme.axis} fontSize={11} />
                <YAxis stroke={chartTheme.axis} fontSize={11} />
                <Tooltip {...chartTooltip} />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#CBD5E1" }} />
                <Bar dataKey="Without memory" fill="#EF4444" radius={[6, 6, 0, 0]} />
                <Bar dataKey="With memory" fill="#22C55E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>

          <Card className="mt-4">
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Individual runs and timelines</h2>
            <div className="space-y-2.5">
              {R.runs.map((r: any, i: number) => (
                <details key={i} className="rounded-lg border border-border/80 bg-bg p-3.5 text-sm">
                  <summary className="cursor-pointer font-medium text-slate-100">
                    Run {i + 1}: baseline {r.baseline.tool_calls} tool calls (
                    {(r.baseline.execution_time * 1000).toFixed(0)} ms) → with memory {r.with_memory.tool_calls} (
                    {(r.with_memory.execution_time * 1000).toFixed(0)} ms)
                  </summary>
                  <div className="mt-3 grid gap-4 border-t border-border/70 pt-3 md:grid-cols-2">
                    {[
                      ["Without memory", r.baseline],
                      ["With memory", r.with_memory],
                    ].map(([t, x]: any) => (
                      <div key={t}>
                        <b className="text-xs uppercase tracking-wider text-slate-200">{t}</b>
                        <ol className="mt-1.5 space-y-1 font-mono text-xs text-slate-300">
                          {x.events.map((e: any, j: number) => (
                            <li key={j}>
                              <span className="text-cyan">{e.type}</span>: {e.message}
                            </li>
                          ))}
                        </ol>
                      </div>
                    ))}
                  </div>
                </details>
              ))}
            </div>
          </Card>

          <Card className="mt-4">
            <h2 className="mb-2 text-sm font-semibold tracking-tight text-txt">Notes</h2>
            <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">
              {R.notes.map((n: string) => (
                <li key={n}>{n}</li>
              ))}
              <li>
                Percent change is (with − without) / without; for failure/tool-call metrics a decrease is an
                improvement.
              </li>
            </ul>
          </Card>
        </>
      )}

      <Card className="mt-4">
        <h2 className="mb-3 text-sm font-semibold tracking-tight text-txt">Past results</h2>
        {past.data?.length ? (
          <ul className="divide-y divide-border/60 text-sm">
            {past.data.map((p) => (
              <li key={p.id} className="flex flex-wrap items-center justify-between gap-2 py-2 first:pt-0 last:pb-0">
                <button
                  className="font-medium text-violet-300 hover:text-violet-200 hover:underline disabled:opacity-50"
                  disabled={loadingId === p.id}
                  onClick={() => open(p.id)}
                >
                  {loadingId === p.id ? "Loading…" : fmtDate(p.created_at)}
                </button>
                <span className="font-mono text-xs text-muted">
                  {p.config.scenario_learn} → {p.config.scenario_reuse} ×{p.config.repeats}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <Empty title="None yet" />
        )}
      </Card>
    </div>
  );
}
