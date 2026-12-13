import { Activity, Eye, EyeOff } from "lucide-react";
import { FormEvent, useEffect, useState } from "react";
import { Link, Navigate, useNavigate, useSearchParams } from "react-router-dom";
import { Button, ErrorBox } from "../components/ui";
import { useAuth } from "../contexts/AuthContext";
import { errMsg } from "../lib/api";

export default function Login() {
  const [sp] = useSearchParams();
  const [mode, setMode] = useState<"login" | "register">(sp.get("mode") === "register" ? "register" : "login");
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const { user, ready, login, register } = useAuth();
  const nav = useNavigate();

  useEffect(() => {
    setMode(sp.get("mode") === "register" ? "register" : "login");
    setErr("");
  }, [sp]);

  if (ready && user) return <Navigate to="/app" replace />;

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setErr("");
    if (mode === "register" && !f.name.trim()) return setErr("Name is required");
    if (!/^\S+@\S+\.\S+$/.test(f.email)) return setErr("Enter a valid email");
    if (f.password.length < 8) return setErr("Password must be at least 8 characters");
    setBusy(true);
    try {
      if (mode === "login") await login(f.email, f.password);
      else await register(f.name.trim(), f.email, f.password);
      nav("/app");
    } catch (e) {
      setErr(errMsg(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-[radial-gradient(ellipse_at_top,#1b1446_0%,#080C16_60%)] p-4">
      <form onSubmit={submit} className="glass w-full max-w-md space-y-5 p-7" noValidate>
        <Link to="/" className="inline-flex items-center gap-2.5 font-semibold tracking-tight text-txt">
          <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/20 text-primary">
            <Activity className="h-5 w-5" />
          </span>
          <span>MemoryVerse</span>
        </Link>
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-txt">
            {mode === "login" ? "Sign in" : "Create your workspace"}
          </h1>
          <p className="mt-1 text-sm text-muted">
            {mode === "login"
              ? "Access your agents, verified memories and benchmarks."
              : "Start sharing verified experience across all of your agents."}
          </p>
        </div>
        {err && <ErrorBox msg={err} />}
        {mode === "register" && (
          <label className="block text-sm font-medium text-slate-200">
            Name
            <input
              className="input mt-1.5"
              placeholder="Ada Lovelace"
              value={f.name}
              onChange={(e) => setF({ ...f, name: e.target.value })}
              autoComplete="name"
            />
          </label>
        )}
        <label className="block text-sm font-medium text-slate-200">
          Email
          <input
            className="input mt-1.5"
            type="email"
            placeholder="you@example.com"
            value={f.email}
            onChange={(e) => setF({ ...f, email: e.target.value })}
            autoComplete="email"
          />
        </label>
        <label className="block text-sm font-medium text-slate-200">
          Password
          <div className="relative mt-1.5">
            <input
              className="input pr-10"
              type={show ? "text" : "password"}
              placeholder="At least 8 characters"
              value={f.password}
              onChange={(e) => setF({ ...f, password: e.target.value })}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
            />
            <button
              type="button"
              aria-label={show ? "Hide password" : "Show password"}
              onClick={() => setShow(!show)}
              className="absolute right-2.5 top-2.5 rounded p-0.5 text-muted transition-colors hover:text-txt"
            >
              {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
        </label>
        <Button type="submit" loading={busy} className="w-full py-2.5">
          {mode === "login" ? "Sign in" : "Create account"}
        </Button>
        <button
          type="button"
          className="w-full text-center text-sm text-muted transition-colors hover:text-txt"
          onClick={() => {
            setMode(mode === "login" ? "register" : "login");
            setErr("");
          }}
        >
          {mode === "login" ? "No account? Register" : "Have an account? Sign in"}
        </button>
      </form>
    </div>
  );
}
