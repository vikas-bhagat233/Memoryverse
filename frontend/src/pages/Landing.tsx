import { Activity, ArrowRight, Brain, GitMerge, Network, PlugZap, ShieldCheck, Zap } from "lucide-react";
import { Link } from "react-router-dom";
import NeuralNetworkCanvas from "../components/NeuralNetworkCanvas";

const features = [
  [Brain, "Five memory types", "Semantic, episodic, procedural, failure and working memory with versioning and lifecycle controls."],
  [ShieldCheck, "Evidence-backed verification", "Only deterministic, server-run checks can mark a memory verified. LLM opinions never count as proof."],
  [Zap, "Hybrid retrieval", "Weaviate HNSW vectors + BM25, fused with a configurable alpha and a transparent ranking formula."],
  [GitMerge, "Dedup & conflict detection", "Similar experiences merge; contradicting ones are flagged side by side, never silently overwritten."],
  [PlugZap, "MCP interoperability", "Any MCP client can search, store, validate and forget memories with its own scoped API key."],
  [Network, "Measured benchmarks", "Isolated with/without-memory runs. Every number comes from a real execution."],
] as const;

const steps = [
  "Agent searches shared memory before solving",
  "Applies a retrieved fix or generates a new strategy",
  "A deterministic check validates the outcome",
  "The experience (and any failures) is stored and feedback updates ranking",
];

const stack = [
  "React + Vite + TypeScript",
  "Tailwind CSS",
  "React Flow",
  "Recharts",
  "FastAPI",
  "SQLAlchemy + Alembic",
  "PostgreSQL",
  "Weaviate (HNSW + BM25)",
  "Sentence Transformers",
  "LangGraph",
  "OpenRouter",
  "MCP (FastMCP)",
  "Docker Compose",
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-[radial-gradient(ellipse_at_top,#1b1446_0%,#080C16_58%)] text-txt">
      <nav className="sticky top-0 z-30 border-b border-border/60 bg-bg/75 backdrop-blur-md">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5 font-semibold tracking-tight text-txt">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/20 text-primary">
              <Activity className="h-5 w-5" />
            </span>
            <span>MemoryVerse</span>
          </Link>
          <div className="flex items-center gap-4 text-sm text-muted sm:gap-6">
            <a href="#features" className="hidden transition-colors hover:text-txt sm:inline">Features</a>
            <a href="#how" className="hidden transition-colors hover:text-txt sm:inline">How it works</a>
            <a href="#stack" className="hidden transition-colors hover:text-txt md:inline">Stack</a>
            <a href="#mcp" className="hidden transition-colors hover:text-txt md:inline">MCP</a>
            <Link
              to="/login"
              className="rounded-lg bg-primary px-3.5 py-1.5 font-medium text-white shadow-sm shadow-primary/30 transition-colors hover:bg-indigo"
            >
              Sign in
            </Link>
          </div>
        </div>
      </nav>

      <header className="mx-auto grid max-w-6xl items-center gap-10 px-4 pb-16 pt-12 sm:px-6 md:grid-cols-2 md:pb-24 md:pt-16">
        <div className="animate-fadeUp">
          <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-primary/35 bg-primary/10 px-3 py-1 text-xs font-medium text-violet-200">
            <span className="h-2 w-2 rounded-full bg-cyan animate-pulseDot" />
            Shared, verified memory layer for AI agents
          </div>
          <h1 className="text-4xl font-bold leading-[1.12] tracking-tight text-txt md:text-5xl">
            One Agent Learns.
            <br />
            <span className="bg-gradient-to-r from-violet-400 via-primary to-cyan bg-clip-text text-transparent">
              Every Agent Evolves.
            </span>
          </h1>
          <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-300">
            MemoryVerse is a shared intelligence infrastructure that enables autonomous AI agents to learn from
            previous experiences, avoid repeated mistakes and collaborate through persistent, verified memory.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              to="/login?mode=register"
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-2.5 text-sm font-semibold text-white shadow-glow transition-all hover:bg-indigo"
            >
              Get Started
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/login"
              className="inline-flex items-center rounded-lg border border-border-strong bg-card/60 px-5 py-2.5 text-sm font-medium text-txt transition-colors hover:bg-white/[0.08]"
            >
              Explore Demo
            </Link>
          </div>
        </div>
        <div className="glass p-3">
          <NeuralNetworkCanvas className="h-72 w-full sm:h-80" />
        </div>
      </header>

      <section className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
        <div className="grid gap-6 md:grid-cols-2">
          <div className="glass border-bad/25 p-6">
            <h2 className="text-lg font-semibold text-rose-400">The problem</h2>
            <p className="mt-2.5 text-sm leading-relaxed text-slate-300">
              Independent agents rediscover the same fixes, repeat the same failed attempts and burn tokens and tool
              calls, because nothing they learn outlives their run or reaches other agents.
            </p>
          </div>
          <div className="glass border-ok/25 p-6">
            <h2 className="text-lg font-semibold text-emerald-400">The solution</h2>
            <p className="mt-2.5 text-sm leading-relaxed text-slate-300">
              A persistent, searchable, permissioned memory that agents consult before acting and update after acting —
              with failures and verification evidence preserved, and no LLM retraining.
            </p>
          </div>
        </div>
      </section>

      <section id="features" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <h2 className="mb-6 text-2xl font-bold tracking-tight text-txt">Core features</h2>
        <div className="grid gap-4 md:grid-cols-3">
          {features.map(([Icon, title, desc]) => (
            <div key={title} className="glass p-5 transition-colors hover:border-border-strong">
              <div className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-cyan/10 text-cyan">
                <Icon className="h-5 w-5" />
              </div>
              <div className="mt-3.5 font-semibold text-txt">{title}</div>
              <p className="mt-1.5 text-sm leading-relaxed text-slate-300">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <h2 className="mb-6 text-2xl font-bold tracking-tight text-txt">How it works</h2>
        <ol className="grid gap-4 text-sm md:grid-cols-4">
          {steps.map((step, i) => (
            <li key={step} className="glass p-5">
              <div className="font-mono text-sm font-bold text-primary">0{i + 1}</div>
              <p className="mt-2 leading-relaxed text-slate-200">{step}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="stack" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <h2 className="mb-4 text-2xl font-bold tracking-tight text-txt">Technology</h2>
        <div className="flex flex-wrap gap-2.5 text-sm">
          {stack.map((t) => (
            <span
              key={t}
              className="rounded-full border border-border bg-card/80 px-3.5 py-1.5 text-xs font-medium text-slate-200"
            >
              {t}
            </span>
          ))}
        </div>
      </section>

      <section id="mcp" className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="glass p-6 sm:p-8">
          <h2 className="text-xl font-bold tracking-tight text-txt">Connect any agent over MCP</h2>
          <p className="mt-1 text-sm text-muted">
            Forward a scoped workspace or agent API key over streamable HTTP or stdio.
          </p>
          <pre className="code-block mt-4 text-cyan">{`claude mcp add --transport http memoryverse ${(import.meta.env.VITE_MCP_URL || "http://localhost:8001/mcp").trim()} \\\n  --header "X-API-Key: mv_..."`}</pre>
          <Link
            to="/login?mode=register"
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-indigo"
          >
            Create a workspace and get an API key
            <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </section>

      <footer className="mt-8 border-t border-border/80 py-8 text-center text-sm text-muted">
        MemoryVerse — One Agent Learns. Every Agent Evolves. · Built for the AGENT STACK 48 hackathon
      </footer>
    </div>
  );
}
