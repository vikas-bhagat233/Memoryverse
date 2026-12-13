import { ButtonHTMLAttributes, ReactNode } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "../../lib/utils";

export const Card = ({ className, children }: { className?: string; children: ReactNode }) => (
  <div className={cn("min-w-0 rounded-xl border border-border bg-card p-5 shadow-card", className)}>
    {children}
  </div>
);

export function Button({
  variant = "primary",
  loading,
  className,
  children,
  ...p
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "ghost" | "danger"; loading?: boolean }) {
  const v = {
    primary: "bg-primary hover:bg-indigo text-white shadow-sm shadow-primary/25",
    ghost: "border border-border bg-transparent hover:border-border-strong hover:bg-white/[0.06] text-txt",
    danger: "bg-bad/90 hover:bg-bad text-white shadow-sm shadow-bad/20",
  }[variant];
  return (
    <button
      {...p}
      disabled={p.disabled || loading}
      className={cn(
        "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all duration-150 disabled:cursor-not-allowed disabled:opacity-50",
        v,
        className
      )}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
}

const tone: Record<string, string> = {
  verified: "border border-ok/30 bg-ok/15 text-emerald-300",
  unverified: "border border-warn/30 bg-warn/15 text-amber-300",
  disputed: "border border-bad/30 bg-bad/15 text-rose-300",
  invalid: "border border-bad/40 bg-bad/25 text-rose-200",
  success: "border border-ok/30 bg-ok/15 text-emerald-300",
  failed: "border border-bad/30 bg-bad/15 text-rose-300",
  info: "border border-cyan/30 bg-cyan/15 text-cyan",
  default: "border border-border bg-white/[0.06] text-slate-300",
  purple: "border border-primary/35 bg-primary/20 text-violet-200",
};

export const Badge = ({ kind = "default", children }: { kind?: string; children: ReactNode }) => (
  <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium tracking-tight", tone[kind] || tone.default)}>
    {children}
  </span>
);

export const Stat = ({ label, value, hint }: { label: string; value: ReactNode; hint?: string }) => (
  <Card className="p-4">
    <div className="text-xs font-medium uppercase tracking-wider text-muted">{label}</div>
    <div className="mt-1.5 text-2xl font-bold tracking-tight text-txt">{value}</div>
    {hint && <div className="mt-1 text-xs text-muted">{hint}</div>}
  </Card>
);

export const Empty = ({ title, hint }: { title: string; hint?: string }) => (
  <div className="py-10 text-center">
    <div className="font-medium text-slate-200">{title}</div>
    {hint && <div className="mt-1 text-sm text-muted">{hint}</div>}
  </div>
);

export const Loading = () => (
  <div className="flex items-center justify-center gap-2.5 py-12 text-sm text-muted">
    <Loader2 className="h-4 w-4 animate-spin text-primary" />
    <span>Loading…</span>
  </div>
);

export const ErrorBox = ({ msg }: { msg: string }) => (
  <div role="alert" className="rounded-lg border border-bad/45 bg-bad/15 px-3.5 py-2.5 text-sm text-rose-200">
    {msg}
  </div>
);

export const PageTitle = ({ title, sub, children }: { title: string; sub?: string; children?: ReactNode }) => (
  <div className="mb-6 flex flex-wrap items-end justify-between gap-4 border-b border-border/60 pb-4">
    <div>
      <h1 className="text-2xl font-bold tracking-tight text-txt">{title}</h1>
      {sub && <p className="mt-1 text-sm text-muted">{sub}</p>}
    </div>
    {children}
  </div>
);

export const chartTheme = {
  grid: "#1F2A3C",
  axis: "#94A3B8",
  colors: ["#8B5CF6", "#22D3EE", "#22C55E", "#F59E0B", "#EF4444", "#6366F1"],
};

export const chartTooltip = {
  contentStyle: {
    backgroundColor: "#0B1120",
    border: "1px solid #36465E",
    borderRadius: "10px",
    boxShadow: "0 10px 28px rgba(0,0,0,0.5)",
    color: "#F8FAFC",
    fontSize: "12px",
  },
  labelStyle: { color: "#F8FAFC", fontWeight: 600, marginBottom: "4px" },
  itemStyle: { color: "#E2E8F0" },
  cursor: { fill: "rgba(139, 92, 246, 0.1)" },
};
