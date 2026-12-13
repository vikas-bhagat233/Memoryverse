import { Maximize2, Minimize2 } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import ReactFlow, { Background, Controls, Edge, MarkerType, MiniMap, Node } from "reactflow";
import "reactflow/dist/style.css";
import MemoryDrawer from "../components/MemoryDrawer";
import { Badge, Card, Empty, ErrorBox, Loading, PageTitle } from "../components/ui";
import { useFetch } from "../lib/hooks";

const EDGE: Record<string, { color: string; label: string; dash?: string }> = {
  contributed: { color: "#22C55E", label: "contributed" },
  retrieved: { color: "#22D3EE", label: "retrieved" },
  similar_to: { color: "#8B5CF6", label: "similar", dash: "5 4" },
  contradicts: { color: "#EF4444", label: "contradicts", dash: "2 3" },
};
const MEM_STYLE: Record<string, string> = {
  semantic: "#6366F1",
  episodic: "#22D3EE",
  procedural: "#8B5CF6",
  failure: "#EF4444",
  working: "#F59E0B",
};

export default function MemoryNetwork() {
  const { data, loading, error, reload } = useFetch("/api/analytics/memory-network", { limit: 60 });
  const [sel, setSel] = useState<string | null>(null);
  const [q, setQ] = useState("");
  const [hide, setHide] = useState<Record<string, boolean>>({});
  const [open, setOpen] = useState<string | null>(null);
  const [isFs, setIsFs] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onFsChange = () => setIsFs(document.fullscreenElement === box.current);
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  const toggleFs = () => {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    else box.current?.requestFullscreen?.().catch(() => {});
  };

  const { nodes, edges } = useMemo(() => {
    if (!data) return { nodes: [] as Node[], edges: [] as Edge[] };
    const ql = q.toLowerCase();
    const edgesRaw = data.edges.filter((e: any) => !hide[e.type]);
    const hot = new Set<string>();
    if (sel) {
      hot.add(sel);
      edgesRaw.forEach((e: any) => {
        if (e.source === sel || e.target === sel) {
          hot.add(e.source);
          hot.add(e.target);
        }
      });
    }
    let ai = 0;
    let mi = 0;
    const nodes: Node[] = data.nodes.map((n: any) => {
      const isAgent = n.kind === "agent";
      const match = !ql || n.label.toLowerCase().includes(ql);
      const dim = (sel && !hot.has(n.id)) || !match;
      const color = isAgent ? "#6366F1" : MEM_STYLE[n.memory_type] || "#94A3B8";
      return {
        id: n.id,
        position: isAgent ? { x: 0, y: 120 * ai++ } : { x: 340 + (mi % 3) * 240, y: 90 * Math.floor(mi++ / 3) },
        data: { label: `${isAgent ? "🤖 " : ""}${n.label}${!isAgent ? ` · ${n.status}` : ""}` },
        style: {
          background: isAgent ? "#1E1B4B" : "#111827",
          color: "#F8FAFC",
          border: `2px ${isAgent ? "solid" : n.status === "verified" ? "solid" : "dashed"} ${color}`,
          borderRadius: isAgent ? 999 : 10,
          fontSize: 12,
          fontWeight: 500,
          width: isAgent ? 165 : 215,
          opacity: dim ? 0.25 : 1,
          padding: "8px 10px",
          boxShadow: "0 4px 14px rgba(0, 0, 0, 0.35)",
        },
      };
    });
    const edges: Edge[] = edgesRaw.map((e: any, i: number) => {
      const s = EDGE[e.type] || EDGE.similar_to;
      const on = !sel || (hot.has(e.source) && hot.has(e.target));
      return {
        id: `e${i}`,
        source: e.source,
        target: e.target,
        label: s.label,
        animated: e.type === "retrieved",
        markerEnd: { type: MarkerType.ArrowClosed, color: s.color },
        style: { stroke: s.color, strokeDasharray: s.dash, strokeWidth: 1.75, opacity: on ? 1 : 0.12 },
        labelStyle: { fill: "#E2E8F0", fontSize: 10, fontWeight: 500 },
        labelBgStyle: { fill: "#0B1120", fillOpacity: 0.92 },
        labelBgPadding: [6, 3] as [number, number],
      };
    });
    return { nodes, edges };
  }, [data, sel, q, hide]);

  if (loading) return <Loading />;
  if (error) return <ErrorBox msg={error} />;

  return (
    <div>
      <PageTitle title="Memory Network" sub="Built from real contribution, retrieval, similarity and conflict records">
        <div className="flex items-center gap-2">
          <input
            aria-label="Search nodes"
            className="input w-56"
            placeholder="Search nodes…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <button
            aria-label={isFs ? "Exit fullscreen" : "Fullscreen"}
            className="rounded-lg border border-border bg-card p-2 text-slate-200 transition-colors hover:border-border-strong hover:bg-white/[0.06]"
            onClick={toggleFs}
          >
            {isFs ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </button>
        </div>
      </PageTitle>

      {!data?.nodes?.length ? (
        <Card>
          <Empty
            title="Nothing to show yet"
            hint="Run Agent A then Agent B in the Playground to create connections."
          />
        </Card>
      ) : (
        <>
          <div className="mb-3 flex flex-wrap items-center gap-3 rounded-xl border border-border bg-card px-4 py-2.5 text-xs">
            {Object.entries(EDGE).map(([k, s]) => (
              <label key={k} className="flex cursor-pointer items-center gap-1.5 font-medium">
                <input type="checkbox" checked={!hide[k]} onChange={() => setHide({ ...hide, [k]: !hide[k] })} />
                <span style={{ color: s.color }}>● {s.label}</span>
              </label>
            ))}
            <span className="text-border-strong">|</span>
            {Object.entries(MEM_STYLE).map(([k, c]) => (
              <span key={k} className="font-medium" style={{ color: c }}>
                ■ {k}
              </span>
            ))}
            <span className="text-muted">dashed border = not verified</span>
            {data.truncated && <Badge kind="unverified">showing latest 60 memories</Badge>}
          </div>

          <div ref={box} className="h-[620px] overflow-hidden rounded-xl border border-border bg-[#060912] shadow-card">
            <ReactFlow
              nodes={nodes}
              edges={edges}
              fitView
              minZoom={0.2}
              onNodeClick={(_, n) => setSel(n.id)}
              onPaneClick={() => setSel(null)}
              onNodeDoubleClick={(_, n) => n.id.startsWith("m:") && setOpen(n.id.slice(2))}
              proOptions={{ hideAttribution: true }}
            >
              <Background color="#1E293B" gap={20} />
              <Controls showInteractive={false} />
              <MiniMap
                pannable
                zoomable
                maskColor="rgba(8, 12, 22, 0.75)"
                nodeColor="#6366F1"
                style={{ background: "#0B1120" }}
              />
            </ReactFlow>
          </div>
          <p className="mt-2.5 text-xs text-muted">
            Click a node to highlight its connections. Double-click a memory node to open details.
          </p>
        </>
      )}

      {open && <MemoryDrawer id={open} onClose={() => setOpen(null)} onChanged={reload} />}
    </div>
  );
}
