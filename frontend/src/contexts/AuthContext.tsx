import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import { api } from "../lib/api";

type User = { id: string; name: string; email: string; workspace_id: string };
const Ctx = createContext<{
  user: User | null;
  ready: boolean;
  login: (e: string, p: string) => Promise<void>;
  register: (n: string, e: string, p: string) => Promise<void>;
  logout: () => void;
}>(null as any);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);

  const load = () =>
    api
      .get("/api/auth/me")
      .then((r) => setUser(r.data))
      .catch(() => {
        localStorage.removeItem("mv_token");
        setUser(null);
      })
      .finally(() => setReady(true));

  useEffect(() => {
    if (localStorage.getItem("mv_token")) {
      load();
    } else {
      setReady(true);
    }
  }, []);

  const store = async (p: Promise<any>) => {
    const r = await p;
    localStorage.setItem("mv_token", r.data.access_token);
    await load();
  };

  return (
    <Ctx.Provider
      value={{
        user,
        ready,
        login: (email, password) => store(api.post("/api/auth/login", { email, password })),
        register: (name, email, password) => store(api.post("/api/auth/register", { name, email, password })),
        logout: () => {
          localStorage.removeItem("mv_token");
          setUser(null);
          location.href = "/";
        },
      }}
    >
      {children}
    </Ctx.Provider>
  );
}
