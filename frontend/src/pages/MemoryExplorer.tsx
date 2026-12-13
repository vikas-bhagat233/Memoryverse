import { Calendar, LayoutGrid, List, Search } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import MemoryDrawer from "../components/MemoryDrawer";
import { Badge, Button, Card, Empty, ErrorBox, Loading, PageTitle } from "../components/ui";
import { api, errMsg } from "../lib/api";
import { useFetch } from "../lib/hooks";
import { fmtDate } from "../lib/utils";

const MODES: Record<string, [string, number | null]> = {
  list: ["Filter (substring)", null],
  hybrid: ["Hybrid (vector + BM25)", 0.5],
  semantic: ["Semantic (vector only)", 1],
  bm25: ["Keyword (BM25 only)", 0],
};

export default function MemoryExplorer() {
  const [q, setQ] = useState("");
  const [mode, setMode] = useState("list");
  const [type, setType] = useState("");
  const [status, setStatus] = useState("");
  const [agent, setAgent] = useState("");
  const [sort, setSort] = useState("created_at");
  const [page, setPage] = useState(1);
  const [view, setView] = useState<"grid" | "table">("grid");
  const [open, setOpen] = useState<string | null>(null);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [hits, setHits] = useState<any[] | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  const agents = useFetch<any[]>("/api/agents");
  const list = useFetch("/api/memories", {
    q: mode === "list" && q ? q : undefined,
    memory_type: type || undefined,
    status: status || undefined,
    agent_id: agent || undefined,
    sort,
    page,
    page_size: 12,
    date_from: from || undefined,
    date_to: to ? to + "T23:59:59" : undefined,
  });

  const searching = mode !== "list" && hits !== null;

  const search = async (e?: FormEvent) => {
    e?.preventDefault();
    if (e) setPage(1);
    if (mode === "list" || !q.trim()) return setHits(null);
    setBusy(true);
    setErr("");
    try {
      const res = await api.post("/api/memories/search", {
        query: q,
        memory_type: type || undefined,
        limit: 20,
        alpha: MODES[mode][1],
      });
      setHits(res.data);
    } catch (x) {
      setErr(errMsg(x));
    } finally {
      setBusy(false);
    }
  };

  useEffect(() => {
    if (mode === "list") setHits(null);
  }, [mode]);

  const items: any[] = searching
    ? hits!
        .map((h) => ({ ...h.memory, _score: h.score }))
        .filter((m) => (!status || m.verification_status === status) && (!agent || m.source_agent_id === agent))
    : list.data?.items || [];
  const total = searching ? items.length : list.data?.total || 0;
  const name = (id: string) => agents.data?.find((a) => a.id === id)?.name || (id ? id.slice(0, 8) : "—");

  const renderCard = (m: any) => (
    <button
      key={m.id}
      type="button"
      onClick={() => setOpen(m.id)}
      className="flex flex-col justify-between rounded-xl border border-border bg-card p-5 text-left shadow-card transition-all duration-150 hover:border-primary/70 hover:bg-elevated/70"
    >
      <div>
        <div className="flex items-start justify-between gap-2">
          <div className="font-semibold leading-snug text-txt">{m.title}</div>
          {m._score != null && (
            <span className="shrink-0 rounded-md bg-cyan/15 px-1.5 py-0.5 font-mono text-xs text-cyan">
              {m._score}
            </span>
          )}
        </div>
        <div className="mt-2 flex flex-wrap gap-1.5">
          <Badge kind="purple">{m.memory_type}</Badge>
          <Badge kind={m.verification_status}>{m.verification_status}</Badge>
        </div>
        <p className="mt-3 line-clamp-2 text-sm leading-relaxed text-slate-300">{m.problem || m.content}</p>
      </div>
      <div className="mt-4 border-t border-border/60 pt-3">
        <div className="text-xs text-muted">
          {name(m.source_agent_id)} · conf {m.confidence_score} · reused {m.reuse_count}× · {fmtDate(m.created_at)}
        </div>
        {m.tags?.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1.5">
            {m.tags.slice(0, 4).map((t: string) => (
              <span key={t} className="rounded bg-primary/10 px-1.5 py-0.5 text-xs font-medium text-violet-300">
                #{t}
              </span>
            ))}
          </div>
        )}
      </div>
    </button>
  );

  return (
    <div>
      <PageTitle title="Memory Explorer" sub="Search, filter and manage shared memories" />
      <Card className="mb-5">
        <form onSubmit={search} className="flex flex-wrap items-center gap-2.5">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-muted" />
            <input
              aria-label="Search"
              className="input pl-9"
              placeholder="Search memories…"
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                if (mode === "list") setPage(1);
              }}
            />
          </div>
          <select aria-label="Search mode" className="input w-auto" value={mode} onChange={(e) => setMode(e.target.value)}>
            {Object.entries(MODES).map(([k, [l]]) => (
              <option key={k} value={k}>
                {l}
              </option>
            ))}
          </select>
          <select
            aria-label="Type"
            className="input w-auto"
            value={type}
            onChange={(e) => {
              setType(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All types</option>
            {["semantic", "episodic", "procedural", "failure", "working"].map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <select
            aria-label="Verification"
            className="input w-auto"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Any status</option>
            {["verified", "unverified", "disputed", "invalid"].map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
          <select
            aria-label="Source agent"
            className="input w-auto"
            value={agent}
            onChange={(e) => {
              setAgent(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Any agent</option>
            {agents.data?.map((a) => (
              <option key={a.id} value={a.id}>
                {a.name}
              </option>
            ))}
          </select>
          <select aria-label="Sort" className="input w-auto" value={sort} onChange={(e) => setSort(e.target.value)}>
            {[
              ["created_at", "Newest"],
              ["confidence_score", "Confidence"],
              ["reuse_count", "Most reused"],
              ["title", "Title"],
            ].map(([v, l]) => (
              <option key={v} value={v}>
                {l}
              </option>
            ))}
          </select>
          <div className="relative">
            <input
              aria-label="From date"
              type="date"
              className="input date-input w-auto pr-9"
              value={from}
              onChange={(e) => {
                setFrom(e.target.value);
                setPage(1);
              }}
            />
            <Calendar className="pointer-events-none absolute right-2.5 top-2.5 h-4 w-4 text-slate-300" />
          </div>
          <div className="relative">
            <input
              aria-label="To date"
              type="date"
              className="input date-input w-auto pr-9"
              value={to}
              onChange={(e) => {
                setTo(e.target.value);
                setPage(1);
              }}
            />
            <Calendar className="pointer-events-none absolute right-2.5 top-2.5 h-4 w-4 text-slate-300" />
          </div>
          <Button type="submit" loading={busy}>
            Search
          </Button>
          <div className="flex rounded-lg border border-border bg-bg p-0.5">
            <button
              type="button"
              aria-label="Grid view"
              className={`rounded-md p-2 transition-colors ${view === "grid" ? "bg-primary/25 text-violet-200" : "text-muted hover:text-txt"}`}
              onClick={() => setView("grid")}
            >
              <LayoutGrid className="h-4 w-4" />
            </button>
            <button
              type="button"
              aria-label="Table view"
              className={`rounded-md p-2 transition-colors ${view === "table" ? "bg-primary/25 text-violet-200" : "text-muted hover:text-txt"}`}
              onClick={() => setView("table")}
            >
              <List className="h-4 w-4" />
            </button>
          </div>
        </form>
      </Card>

      {err && <div className="mb-4"><ErrorBox msg={err} /></div>}
      {list.error && <div className="mb-4"><ErrorBox msg={list.error} /></div>}
      {(list.loading || busy) && <Loading />}
      {!list.loading && !busy && !items.length && (
        <Card>
          <Empty
            title={searching ? "No matching memories" : "No memories yet"}
            hint="Run an agent in the Playground, or store one over MCP."
          />
        </Card>
      )}

      {view === "grid" ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">{items.map(renderCard)}</div>
      ) : (
        items.length > 0 && (
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  {["Title", "Type", "Status", "Agent", "Conf.", "Reuse", "Created"].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.map((m) => (
                  <tr
                    key={m.id}
                    tabIndex={0}
                    onKeyDown={(e) => e.key === "Enter" && setOpen(m.id)}
                    onClick={() => setOpen(m.id)}
                    className="cursor-pointer"
                  >
                    <td className="font-medium text-txt">{m.title}</td>
                    <td>{m.memory_type}</td>
                    <td>
                      <Badge kind={m.verification_status}>{m.verification_status}</Badge>
                    </td>
                    <td>{name(m.source_agent_id)}</td>
                    <td className="font-mono text-xs">{m.confidence_score}</td>
                    <td className="font-mono text-xs">{m.reuse_count}</td>
                    <td className="text-xs text-muted">{fmtDate(m.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      )}

      {!searching && total > 12 && (
        <div className="mt-5 flex items-center justify-center gap-3 text-sm text-muted">
          <Button variant="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>
            Prev
          </Button>
          <span>
            Page <strong className="text-txt">{page}</strong> of {Math.ceil(total / 12)}
          </span>
          <Button variant="ghost" disabled={page >= Math.ceil(total / 12)} onClick={() => setPage(page + 1)}>
            Next
          </Button>
        </div>
      )}

      {open && (
        <MemoryDrawer
          id={open}
          onClose={() => setOpen(null)}
          onChanged={() => {
            if (searching) search();
            else list.reload();
          }}
        />
      )}
    </div>
  );
}
