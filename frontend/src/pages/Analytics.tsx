import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Card, chartTheme, chartTooltip, Empty, ErrorBox, Loading, PageTitle } from "../components/ui";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";

export default function Analytics() {
  const perf = useFetch<any[]>("/api/analytics/agent-performance");
  const ex = useFetch("/api/executions", { page_size: 100 });
  const dist = useFetch("/api/analytics/memory-distribution");
  const reuse = useFetch<any[]>("/api/analytics/reuse-history");
  const [agent, setAgent] = useState("");
  const [days, setDays] = useState(0);

  if (perf.loading || ex.loading) return <Loading />;
  if (perf.error || ex.error) return <ErrorBox msg={(perf.error || ex.error)!} />;

  const cutoff = days ? Date.now() - days * 864e5 : 0;
  const runs = (ex.data?.items || [])
    .filter((e: any) => (!agent || e.agent_id === agent) && new Date(e.created_at).getTime() >= cutoff)
    .slice()
    .reverse();
  const trend = runs.map((e: any, i: number) => ({
    n: i + 1,
    ms: Math.round(e.execution_time * 1000),
    tools: e.tool_calls,
    tokens: e.input_tokens + e.output_tokens,
  }));
  const ok = runs.filter((e: any) => e.success).length;
  const statuses = Object.entries(dist.data?.by_status || {}).map(([name, value]) => ({ name, value }));
  const reusedBy: Record<string, { title: string; n: number }> = {};
  (reuse.data || []).forEach((r) => {
    reusedBy[r.memory_id] ||= { title: r.title, n: 0 };
    reusedBy[r.memory_id].n++;
  });
  const top = Object.values(reusedBy)
    .sort((a, b) => b.n - a.n)
    .slice(0, 5);
  const failures: Record<string, number> = {};
  runs.forEach((e: any) =>
    (e.output?.failure_signatures || []).forEach((s: string) => {
      if (s) failures[s] = (failures[s] || 0) + 1;
    })
  );

  return (
    <div>
      <PageTitle title="Analytics" sub="Computed from execution and memory records">
        <div className="flex flex-wrap gap-2">
          <select aria-label="Agent filter" className="input w-auto" value={agent} onChange={(e) => setAgent(e.target.value)}>
            <option value="">All agents</option>
            {perf.data?.map((a) => (
              <option key={a.agent_id} value={a.agent_id}>
                {a.name}
              </option>
            ))}
          </select>
          <select aria-label="Date range" className="input w-auto" value={days} onChange={(e) => setDays(+e.target.value)}>
            <option value={0}>All time</option>
            <option value={1}>Last 24h</option>
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
          </select>
        </div>
      </PageTitle>

      {!runs.length ? (
        <Card>
          <Empty title="No executions in range" hint="Run agents in the Playground." />
        </Card>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Execution time (ms) per run</h2>
            <ResponsiveContainer width="100%" minWidth={0} height={220}>
              <LineChart data={trend}>
                <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" />
                <XAxis dataKey="n" stroke={chartTheme.axis} fontSize={11} />
                <YAxis stroke={chartTheme.axis} fontSize={11} />
                <Tooltip {...chartTooltip} />
                <Line dataKey="ms" stroke="#8B5CF6" strokeWidth={2.5} dot={{ r: 3.5, fill: "#8B5CF6" }} />
              </LineChart>
            </ResponsiveContainer>
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Tool calls and tokens per run</h2>
            <ResponsiveContainer width="100%" minWidth={0} height={220}>
              <BarChart data={trend}>
                <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" />
                <XAxis dataKey="n" stroke={chartTheme.axis} fontSize={11} />
                <YAxis stroke={chartTheme.axis} fontSize={11} />
                <Tooltip {...chartTooltip} />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#CBD5E1" }} />
                <Bar dataKey="tools" fill="#22D3EE" radius={[4, 4, 0, 0]} />
                <Bar dataKey="tokens" fill="#F59E0B" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Successful vs failed</h2>
            <div className="flex gap-8 py-4">
              <div className="rounded-xl border border-ok/30 bg-ok/10 px-6 py-4 text-center">
                <div className="text-3xl font-bold text-emerald-300">{ok}</div>
                <div className="mt-1 text-xs font-medium uppercase tracking-wider text-muted">successful</div>
              </div>
              <div className="rounded-xl border border-bad/30 bg-bad/10 px-6 py-4 text-center">
                <div className="text-3xl font-bold text-rose-300">{runs.length - ok}</div>
                <div className="mt-1 text-xs font-medium uppercase tracking-wider text-muted">failed</div>
              </div>
            </div>
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Agent comparison</h2>
            <div className="overflow-x-auto">
              <table className="w-full whitespace-nowrap text-sm">
                <thead className="border-b border-border text-xs uppercase tracking-wider text-muted">
                  <tr>
                    <th className="pb-2 pr-3 text-left">Agent</th>
                    <th className="px-2 pb-2 text-center">Runs</th>
                    <th className="px-2 pb-2 text-center">Success</th>
                    <th className="px-2 pb-2 text-center">Avg tools</th>
                    <th className="px-2 pb-2 text-center">Stored</th>
                    <th className="pb-2 pl-2 text-center">Retrieved</th>
                  </tr>
                </thead>
                <tbody>
                  {perf.data
                    ?.filter((a) => !agent || a.agent_id === agent)
                    .map((a) => (
                      <tr key={a.agent_id} className="border-t border-border/70 text-center">
                        <td className="py-2 pr-3 text-left font-medium text-txt">{a.name}</td>
                        <td className="px-2 py-2">{a.tasks_completed}</td>
                        <td className="px-2 py-2">{a.success_rate != null ? Math.round(a.success_rate * 100) + "%" : "—"}</td>
                        <td className="px-2 py-2">{a.avg_tool_calls ?? "—"}</td>
                        <td className="px-2 py-2">{a.memories_contributed}</td>
                        <td className="py-2 pl-2">{a.memories_retrieved}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Validation distribution</h2>
            <div className="flex flex-wrap gap-2">
              {statuses.length ? (
                statuses.map((s) => (
                  <Badge key={s.name} kind={s.name}>
                    {s.name}: {s.value as number}
                  </Badge>
                ))
              ) : (
                <Empty title="No memories" />
              )}
            </div>
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Most reused memories</h2>
            {top.length ? (
              <ul className="divide-y divide-border/60 text-sm">
                {top.map((t) => (
                  <li key={t.title} className="flex items-center justify-between gap-3 py-2 first:pt-0 last:pb-0">
                    <span className="truncate text-slate-200">{t.title}</span>
                    <b className="shrink-0 font-mono text-cyan">{t.n}×</b>
                  </li>
                ))}
              </ul>
            ) : (
              <Empty title="No reuse yet" />
            )}
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Most common failure categories</h2>
            {Object.keys(failures).length ? (
              <ul className="divide-y divide-border/60 text-sm">
                {Object.entries(failures)
                  .sort((a, b) => b[1] - a[1])
                  .slice(0, 5)
                  .map(([k, v]) => (
                    <li key={k} className="flex items-center justify-between gap-3 py-2 first:pt-0 last:pb-0">
                      <span className="truncate text-slate-200">{k}</span>
                      <b className="shrink-0 font-mono text-rose-300">{v}</b>
                    </li>
                  ))}
              </ul>
            ) : (
              <Empty title="No failures recorded" />
            )}
          </Card>

          <Card>
            <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Cross-agent reuse feedback</h2>
            {reuse.data?.length ? (
              <ul className="space-y-2 text-xs text-slate-200">
                {reuse.data.slice(0, 8).map((r, i) => (
                  <li key={i} className="flex items-center justify-between gap-3">
                    <span className="min-w-0 flex-1 truncate" title={r.title}>
                      <span className="text-muted">{fmtDate(r.at)}</span> — {r.title}
                    </span>
                    <span className="shrink-0">
                      <Badge kind={r.outcome === "helped" ? "success" : "failed"}>{r.outcome}</Badge>
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <Empty title="No feedback yet" />
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
