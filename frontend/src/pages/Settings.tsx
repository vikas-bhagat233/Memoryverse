import { Card, ErrorBox, Loading, PageTitle } from "../components/ui";
import { useFetch } from "../lib/hooks";

export default function SettingsPage() {
  const { data, loading, error } = useFetch("/api/settings");
  const ws = useFetch("/api/workspaces/current");

  if (loading || ws.loading) return <Loading />;
  if (error || ws.error) return <ErrorBox msg={(error || ws.error)!} />;

  const rows: [string, string][] = [
    ["Workspace", ws.data?.name || "—"],
    ["LLM configured", String(data.llm_configured)],
    ["LLM model", data.llm_model || "— (agents use the scripted strategy)"],
    ["Vector backend", data.vector_backend],
    ["Embedding backend", `${data.embedding_backend} (${data.embedding_model})`],
    ["Hybrid alpha", String(data.hybrid_alpha)],
    ["Dedup threshold", String(data.dedup_threshold)],
    ["Max retries", String(data.agent_max_retries)],
  ];

  return (
    <div>
      <PageTitle title="Settings" sub="Read-only runtime configuration (edit .env and restart to change)" />
      <Card>
        <dl className="grid gap-4 md:grid-cols-2">
          {rows.map(([k, v]) => (
            <div key={k} className="rounded-lg border border-border/70 bg-bg/70 p-3.5">
              <dt className="text-xs font-medium uppercase tracking-wider text-muted">{k}</dt>
              <dd className="mt-1 font-mono text-sm text-txt">{v}</dd>
            </div>
          ))}
        </dl>
      </Card>
    </div>
  );
}
