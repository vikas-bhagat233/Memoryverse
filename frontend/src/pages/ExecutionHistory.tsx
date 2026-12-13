import { X } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageTitle } from "../components/ui";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";

export default function ExecutionHistory() {
  const [sp] = useSearchParams();
  const [page, setPage] = useState(1);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState<any>(null);

  const { data, loading, error } = useFetch("/api/executions", {
    page,
    page_size: 15,
    agent_id: sp.get("agent") || undefined,
  });
  const tasks = useFetch("/api/tasks", { page_size: 100 });
  const agents = useFetch<any[]>("/api/agents");

  const task = (id: string) => tasks.data?.items?.find((t: any) => t.id === id)?.input || "";
  const agent = (id: string) => agents.data?.find((a) => a.id === id)?.name || id.slice(0, 8);
  const rows = (data?.items || []).filter(
    (e: any) => !q || (task(e.task_id) + agent(e.agent_id) + e.id).toLowerCase().includes(q.toLowerCase())
  );

  return (
    <div>
      <PageTitle title="Execution History" sub="Click any row to inspect tool calls, validation evidence and events">
        <input
          aria-label="Search executions"
          className="input w-64"
          placeholder="Search task, agent, id…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </PageTitle>

      {error && <div className="mb-4"><ErrorBox msg={error} /></div>}
      {loading && <Loading />}
      {!loading && data && !rows.length && (
        <Card>
          <Empty title="No executions" hint="Run an agent in the Playground to see execution history." />
        </Card>
      )}

      {rows.length > 0 && (
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                {["ID", "Agent", "Task", "Model / Strategy", "Status", "Time", "Tokens", "Memory", "Created"].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((e: any) => (
                <tr
                  key={e.id}
                  tabIndex={0}
                  onKeyDown={(k) => k.key === "Enter" && setSel(e)}
                  onClick={() => setSel(e)}
                  className={`cursor-pointer ${sel?.id === e.id ? "bg-primary/10" : ""}`}
                >
                  <td className="whitespace-nowrap font-mono text-xs text-cyan">{e.id.slice(0, 8)}</td>
                  <td className="whitespace-nowrap font-medium text-txt">{agent(e.agent_id)}</td>
                  <td className="max-w-[240px] truncate text-slate-300" title={task(e.task_id)}>
                    {task(e.task_id) || "—"}
                  </td>
                  <td className="whitespace-nowrap text-xs text-slate-300">{e.model_name || e.strategy_source}</td>
                  <td className="whitespace-nowrap">
                    <Badge kind={e.success ? "success" : "failed"}>{e.success ? "success" : "failed"}</Badge>
                  </td>
                  <td className="whitespace-nowrap font-mono text-xs">{(e.execution_time * 1000).toFixed(0)} ms</td>
                  <td className="whitespace-nowrap font-mono text-xs">{e.input_tokens + e.output_tokens}</td>
                  <td className="whitespace-nowrap">
                    <Badge kind={e.memory_mode ? "info" : "default"}>{e.memory_mode ? "on" : "off"}</Badge>
                  </td>
                  <td className="whitespace-nowrap text-xs text-muted">{fmtDate(e.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {data && data.total > 15 && (
        <div className="mt-5 flex items-center justify-center gap-3 text-sm text-muted">
          <Button variant="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Prev
          </Button>
          <span>
            Page <strong className="text-txt">{page}</strong>
          </span>
          <Button variant="ghost" disabled={page * 15 >= data.total} onClick={() => setPage(page + 1)}>
            Next
          </Button>
        </div>
      )}

      {sel && (
        <Card className="mt-6">
          <div className="flex items-center justify-between border-b border-border pb-3">
            <h2 className="font-semibold text-txt">Execution {sel.id.slice(0, 8)}</h2>
            <button
              aria-label="Close execution details"
              onClick={() => setSel(null)}
              className="rounded-lg p-1 text-muted transition-colors hover:bg-white/5 hover:text-txt"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Task input</h3>
          <p className="mt-1 text-sm text-slate-200">{task(sel.task_id) || "—"}</p>
          <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Tool calls / metrics</h3>
          <p className="mt-1 text-sm text-slate-200">
            {sel.tool_calls} tool calls · {sel.retry_count} retries · {sel.output?.failed_attempts?.length ?? 0} failed
            attempts · strategy <span className="font-mono text-cyan">{sel.strategy_source}</span>
          </p>
          {sel.error_message && (
            <>
              <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Errors</h3>
              <p className="mt-1 text-sm text-rose-300">{sel.error_message}</p>
            </>
          )}
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">Retrieved memories</h3>
              <p className="mt-1 font-mono text-xs text-slate-200">
                {sel.retrieved_memory_ids.length
                  ? sel.retrieved_memory_ids.map((i: string) => i.slice(0, 8)).join(", ")
                  : "none"}
              </p>
            </div>
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">Generated memories</h3>
              <p className="mt-1 font-mono text-xs text-slate-200">
                {sel.generated_memory_ids.length
                  ? sel.generated_memory_ids.map((i: string) => i.slice(0, 8)).join(", ")
                  : "none"}
              </p>
            </div>
          </div>
          <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Validation results</h3>
          <pre className="code-block mt-1.5">{JSON.stringify(sel.output?.evidence ?? [], null, 2)}</pre>
          <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Final output</h3>
          <pre className="code-block mt-1.5">
            {JSON.stringify(
              {
                success: sel.output?.success,
                final_config: sel.output?.final_config,
                failed_attempts: sel.output?.failed_attempts,
              },
              null,
              2
            )}
          </pre>
          <h3 className="mt-4 text-xs font-semibold uppercase tracking-wider text-muted">Events</h3>
          <ol className="mt-1.5 space-y-1 font-mono text-xs text-slate-300">
            {sel.events.map((e: any, i: number) => (
              <li key={i}>
                <span className="text-cyan">{e.type}</span> — {e.message}
              </li>
            ))}
          </ol>
        </Card>
      )}
    </div>
  );
}
