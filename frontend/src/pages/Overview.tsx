import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Card, chartTheme, chartTooltip, Empty, ErrorBox, Loading, PageTitle, Stat } from "../components/ui";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";

export default function Overview() {
  const ov = useFetch("/api/analytics/overview");
  const dist = useFetch("/api/analytics/memory-distribution");
  const perf = useFetch<any[]>("/api/analytics/agent-performance");
  const reuse = useFetch<any[]>("/api/analytics/reuse-history");

  if (ov.loading || dist.loading || perf.loading) return <Loading />;
  const firstErr = ov.error || dist.error || perf.error;
  if (firstErr) return <ErrorBox msg={firstErr} />;
  if (!ov.data) return <Empty title="No overview data available" />;

  const k = ov.data.kpis;
  const types = Object.entries(dist.data?.by_type || {}).map(([name, value]) => ({ name, value: Number(value) }));
  const perAgent = (perf.data || [])
    .filter((a) => a.tasks_completed > 0)
    .map((a) => ({ name: a.name, success: Math.round((a.success_rate || 0) * 100) }));

  const byDay: Record<string, number> = {};
  (reuse.data || []).forEach((r) => {
    const d = r.at.slice(0, 10);
    byDay[d] = (byDay[d] || 0) + 1;
  });
  const reuseTrend = Object.entries(byDay)
    .sort()
    .map(([date, count]) => ({ date, count }));
  const agents = perf.data || [];

  return (
    <div>
      <PageTitle title="Overview" sub="Live statistics from your workspace records" />
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 xl:grid-cols-6">
        <Stat label="Total memories" value={k.total_memories} />
        <Stat label="Connected agents" value={k.connected_agents} />
        <Stat label="Verified" value={k.verified_memories} />
        <Stat label="Memory reuse" value={k.memory_reuse_count} />
        <Stat label="Successful runs" value={`${k.successful_executions}/${k.total_executions}`} />
        <Stat label="Repeated failures" value={k.repeated_failure_count} hint="same failure seen before" />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Memory growth</h2>
          {ov.data.memory_growth.length ? (
            <ResponsiveContainer width="100%" minWidth={0} height={220}>
              <LineChart data={ov.data.memory_growth}>
                <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" />
                <XAxis dataKey="date" stroke={chartTheme.axis} fontSize={11} />
                <YAxis allowDecimals={false} stroke={chartTheme.axis} fontSize={11} />
                <Tooltip {...chartTooltip} />
                <Line dataKey="count" stroke="#8B5CF6" strokeWidth={2.5} dot={{ r: 4, fill: "#8B5CF6" }} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <Empty title="No memories yet" hint="Run an agent in the Playground." />
          )}
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Memory types</h2>
          {types.length ? (
            <ResponsiveContainer width="100%" minWidth={0} height={220}>
              <PieChart>
                <Pie data={types} dataKey="value" nameKey="name" outerRadius={76} innerRadius={36} paddingAngle={2}>
                  {types.map((_, i) => (
                    <Cell key={i} fill={chartTheme.colors[i % chartTheme.colors.length]} />
                  ))}
                </Pie>
                <Tooltip {...chartTooltip} />
                <Legend wrapperStyle={{ fontSize: "12px", color: "#CBD5E1" }} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <Empty title="No data" />
          )}
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Agent success rate (%)</h2>
          {perAgent.length ? (
            <ResponsiveContainer width="100%" minWidth={0} height={220}>
              <BarChart data={perAgent}>
                <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" />
                <XAxis dataKey="name" stroke={chartTheme.axis} fontSize={11} />
                <YAxis domain={[0, 100]} stroke={chartTheme.axis} fontSize={11} />
                <Tooltip {...chartTooltip} />
                <Bar dataKey="success" fill="#22C55E" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <Empty title="No executions yet" />
          )}
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Memory reuse feedback per day</h2>
          {reuseTrend.length ? (
            <ResponsiveContainer width="100%" minWidth={0} height={220}>
              <BarChart data={reuseTrend}>
                <CartesianGrid stroke={chartTheme.grid} strokeDasharray="3 3" />
                <XAxis dataKey="date" stroke={chartTheme.axis} fontSize={11} />
                <YAxis allowDecimals={false} stroke={chartTheme.axis} fontSize={11} />
                <Tooltip {...chartTooltip} />
                <Bar dataKey="count" fill="#22D3EE" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <Empty title="No reuse yet" hint="Reuse is recorded when an agent applies a retrieved memory." />
          )}
        </Card>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Agents ↔ shared memory</h2>
          {agents.length ? (
            <div className="flex flex-wrap items-center justify-center gap-6 py-4">
              {agents.map((a) => (
                <div key={a.agent_id} className="rounded-xl border border-border/80 bg-bg/70 px-4 py-3 text-center text-xs">
                  <div className="mx-auto h-3 w-3 animate-pulseDot rounded-full bg-cyan" />
                  <div className="mt-1.5 font-semibold text-txt">{a.name}</div>
                  <div className="mt-0.5 text-muted">
                    +{a.memories_contributed} stored · {a.memories_retrieved} retrieved
                  </div>
                </div>
              ))}
              <div className="rounded-full border border-primary/40 bg-primary/15 px-5 py-3 text-sm font-semibold text-violet-200 shadow-glow">
                MemoryVerse · {k.total_memories}
              </div>
            </div>
          ) : (
            <Empty title="No agents" />
          )}
        </Card>

        <Card>
          <h2 className="mb-4 text-sm font-semibold tracking-tight text-txt">Recent activity</h2>
          {ov.data.recent_activity.length ? (
            <ul className="divide-y divide-border/60 text-sm">
              {ov.data.recent_activity.map((a: any) => (
                <li key={a.id} className="flex items-center justify-between gap-3 py-2.5 first:pt-0 last:pb-0">
                  <span className="text-slate-200">{a.message}</span>
                  <span className="shrink-0 text-xs text-muted">{fmtDate(a.at)}</span>
                </li>
              ))}
            </ul>
          ) : (
            <Empty title="No activity yet" />
          )}
        </Card>
      </div>
    </div>
  );
}
