import {
  Activity,
  BarChart3,
  Beaker,
  Bot,
  Brain,
  FlaskConical,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  PlugZap,
  Settings,
  X,
} from "lucide-react";
import { useState } from "react";
import { NavLink, Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";
import { cn } from "../../lib/utils";
import { Loading } from "../ui";

const NAV = [
  ["/app", "Overview", LayoutDashboard],
  ["/app/agents", "Agent Management", Bot],
  ["/app/memories", "Memory Explorer", Brain],
  ["/app/network", "Memory Network", Network],
  ["/app/playground", "Agent Playground", FlaskConical],
  ["/app/history", "Execution History", History],
  ["/app/analytics", "Analytics", BarChart3],
  ["/app/benchmark", "Benchmark Lab", Beaker],
  ["/app/mcp", "MCP Integration", PlugZap],
  ["/app/settings", "Settings", Settings],
] as const;

export default function AppShell() {
  const { user, ready, logout } = useAuth();
  const [open, setOpen] = useState(true);
  const [mobileOpen, setMobileOpen] = useState(false);

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg">
        <Loading />
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  const renderLinks = (expanded: boolean, onNavigate?: () => void) => (
    <nav className="mt-3 space-y-1 px-2.5">
      {NAV.map(([to, label, Icon]) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/app"}
          title={label}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors duration-150",
              isActive
                ? "border border-primary/30 bg-primary/15 text-violet-200 shadow-sm"
                : "border border-transparent text-muted hover:bg-white/[0.05] hover:text-txt"
            )
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          {expanded && <span className="truncate">{label}</span>}
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-bg text-txt">
      {/* Desktop sidebar */}
      <aside
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 border-r border-border bg-sidebar transition-all duration-200 md:flex md:flex-col",
          open ? "w-64" : "w-[68px]"
        )}
        aria-label="Primary"
      >
        <div className="flex h-16 items-center gap-2.5 border-b border-border/70 px-4">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-primary/20 text-primary">
            <Activity className="h-5 w-5" />
          </div>
          {open && <span className="text-base font-semibold tracking-tight text-txt">MemoryVerse</span>}
        </div>
        <div className="flex-1 overflow-y-auto pb-4">{renderLinks(open)}</div>
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden" role="dialog" aria-label="Navigation menu">
          <div className="fixed inset-0 bg-black/70 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-64 flex-col border-r border-border bg-sidebar">
            <div className="flex h-16 items-center justify-between border-b border-border/70 px-4">
              <div className="flex items-center gap-2.5">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/20 text-primary">
                  <Activity className="h-5 w-5" />
                </div>
                <span className="text-base font-semibold tracking-tight text-txt">MemoryVerse</span>
              </div>
              <button
                aria-label="Close navigation"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-muted hover:bg-white/5 hover:text-txt"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto pb-4">{renderLinks(true, () => setMobileOpen(false))}</div>
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-border bg-bg/85 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-2">
            <button
              onClick={() => setOpen(!open)}
              aria-label="Toggle sidebar"
              className="hidden rounded-lg p-2 text-muted transition-colors hover:bg-white/5 hover:text-txt md:inline-flex"
            >
              <Menu className="h-5 w-5" />
            </button>
            <button
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
              className="inline-flex rounded-lg p-2 text-muted transition-colors hover:bg-white/5 hover:text-txt md:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
          </div>
          <div className="flex items-center gap-4 text-sm">
            <span className="hidden text-muted sm:inline">{user.email}</span>
            <button
              onClick={logout}
              className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-1.5 text-xs font-medium text-slate-200 transition-colors hover:border-border-strong hover:bg-white/5 hover:text-txt"
            >
              <LogOut className="h-3.5 w-3.5" />
              Sign out
            </button>
          </div>
        </header>
        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
