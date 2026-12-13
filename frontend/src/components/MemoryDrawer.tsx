import { X } from "lucide-react";
import { ReactNode, useEffect, useState } from "react";
import { api, errMsg } from "../lib/api";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";
import { Badge, Button, ErrorBox, Loading } from "./ui";

const Section = ({ t, children }: { t: string; children: ReactNode }) => (
  <section className="mt-5">
    <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-muted">{t}</h3>
    {children}
  </section>
);

export default function MemoryDrawer({ id, onClose, onChanged }: { id: string; onClose: () => void; onChanged: () => void }) {
  const { data, loading, error, reload } = useFetch(`/api/memories/${id}`);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener("keydown", onKey);
    };
  }, [onClose]);

  const act = async (fn: () => Promise<any>, closeAfter = false) => {
    setBusy(true);
    setErr("");
    try {
      await fn();
      onChanged();
      if (closeAfter) onClose();
      else reload();
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  const m = data?.memory;
  const failedAttempts = m?.failed_attempts || [];

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/65 backdrop-blur-sm" onClick={onClose}>
      <aside
        role="dialog"
        aria-label="Memory details"
        className="h-full w-full max-w-xl overflow-y-auto border-l border-border bg-sidebar p-6 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-border pb-4">
          <h2 className="text-lg font-semibold leading-snug text-txt">{m?.title || "Memory"}</h2>
          <button
            aria-label="Close"
            onClick={onClose}
            className="rounded-lg p-1.5 text-muted transition-colors hover:bg-white/5 hover:text-txt"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        {loading && <Loading />}
        {error && <div className="mt-4"><ErrorBox msg={error} /></div>}
        {err && <div className="mt-4"><ErrorBox msg={err} /></div>}
        {m && (
          <>
            <div className="mt-4 flex flex-wrap gap-2">
              <Badge kind="purple">{m.memory_type}</Badge>
              <Badge kind={m.verification_status}>{m.verification_status}</Badge>
              <Badge>conf {m.confidence_score}</Badge>
              <Badge>v{m.version}</Badge>
              {m.archived && <Badge>archived</Badge>}
              {m.contradiction_group_id && <Badge kind="disputed">in conflict group</Badge>}
              {m.vector_sync_status !== "synced" && <Badge kind="unverified">sync: {m.vector_sync_status}</Badge>}
            </div>

            {m.problem && (
              <Section t="Original problem">
                <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-200">{m.problem}</p>
              </Section>
            )}
            {m.successful_solution && (
              <Section t="Successful solution">
                <p className="rounded-lg border border-ok/30 bg-ok/10 p-3 text-sm leading-relaxed text-emerald-200">
                  {m.successful_solution}
                </p>
              </Section>
            )}
            {m.root_cause && (
              <Section t="Root cause">
                <p className="text-sm leading-relaxed text-slate-200">{m.root_cause}</p>
              </Section>
            )}
            <Section t="Content">
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-slate-300">{m.content}</p>
            </Section>
            <Section t={`Failed attempts (${failedAttempts.length})`}>
              {failedAttempts.length ? (
                <ul className="space-y-2 text-xs">
                  {failedAttempts.map((f: any, i: number) => (
                    <li key={i} className="rounded-lg border border-bad/25 bg-bad/10 p-3">
                      <b className="text-rose-200">{f.strategy}</b>{" "}
                      {f.patch && <code className="text-slate-200">{JSON.stringify(f.patch)}</code>}
                      <div className="mt-1 text-slate-300">{(f.check?.problems || []).join("; ")}</div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">None recorded</p>
              )}
            </Section>
            <Section t="Environment">
              <pre className="code-block">{JSON.stringify(m.environment, null, 2)}</pre>
            </Section>
            <Section t="Supporting evidence">
              {data.evidence.length ? (
                <ul className="space-y-2 text-xs">
                  {data.evidence.map((e: any) => (
                    <li key={e.id} className="rounded-lg border border-border bg-bg p-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge kind={e.passed ? "success" : "failed"}>{e.passed ? "passed" : "failed"}</Badge>
                        <Badge kind={e.source === "system_check" ? "info" : "default"}>{e.source}</Badge>
                        <span className="font-mono text-slate-300">{e.check_id}</span>
                      </div>
                      <pre className="mt-2 whitespace-pre-wrap font-mono text-slate-300">{JSON.stringify(e.output)}</pre>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">No evidence attached</p>
              )}
            </Section>
            <Section t={`Reuse history (${m.reuse_count}: ${m.successful_reuse_count} helped, ${m.failed_reuse_count} failed)`}>
              {data.reuse_history.length ? (
                <ul className="space-y-1.5 text-xs text-slate-200">
                  {data.reuse_history.map((r: any, i: number) => (
                    <li key={i} className="flex items-center gap-2">
                      <span className="text-muted">{fmtDate(r.created_at)}</span>
                      <Badge kind={r.outcome === "helped" ? "success" : "failed"}>{r.outcome}</Badge>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">Not reused yet</p>
              )}
            </Section>
            <Section t="Related memories">
              {data.related.length ? (
                <ul className="space-y-1.5 text-xs text-slate-200">
                  {data.related.map((r: any, i: number) => (
                    <li key={i} className="flex items-center gap-2">
                      <Badge kind={r.type === "contradicts" ? "disputed" : "info"}>{r.type}</Badge>
                      <span className="font-mono">{r.memory_id.slice(0, 8)}</span>
                      <span className="text-muted">(sim {r.similarity})</span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-muted">None</p>
              )}
            </Section>
            <Section t="Versions">
              <p className="text-xs text-slate-300">
                {data.versions.length
                  ? data.versions.map((v: any) => `v${v.version} (${fmtDate(v.created_at)})`).join(" · ")
                  : "Only the current version"}
              </p>
            </Section>
            <Section t="Created / updated">
              <p className="text-xs text-muted">
                {fmtDate(m.created_at)} / {fmtDate(m.updated_at)}
              </p>
            </Section>
            <div className="mt-6 flex flex-wrap gap-2 border-t border-border pt-4">
              {m.solution_data?.check_id && (
                <Button
                  variant="ghost"
                  loading={busy}
                  onClick={() => act(() => api.post(`/api/memories/${id}/validate`, { check_id: m.solution_data.check_id }))}
                >
                  Re-run deterministic check
                </Button>
              )}
              <Button
                variant="ghost"
                loading={busy}
                onClick={() => act(() => api.post(`/api/memories/${id}/validate`, { requested_status: "disputed" }))}
              >
                Mark disputed
              </Button>
              <Button
                variant="ghost"
                loading={busy}
                onClick={() => act(() => api.patch(`/api/memories/${id}`, { archived: !m.archived }))}
              >
                {m.archived ? "Unarchive" : "Archive"}
              </Button>
              <Button
                variant="danger"
                loading={busy}
                onClick={() => confirm("Permanently delete this memory and its vector record?") && act(() => api.delete(`/api/memories/${id}`), true)}
              >
                Delete
              </Button>
            </div>
          </>
        )}
      </aside>
    </div>
  );
}
