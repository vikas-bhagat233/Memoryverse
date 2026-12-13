import axios from "axios";

export const API_BASE_URL = (import.meta.env.VITE_API_URL || "").trim().replace(/\/+$/, "");

export const api = axios.create({ baseURL: API_BASE_URL || "/", timeout: 120000 });
api.interceptors.request.use((c) => {
  const t = localStorage.getItem("mv_token");
  if (t) c.headers.Authorization = `Bearer ${t}`;
  return c;
});
api.interceptors.response.use((r) => r, (e) => {
  if (e.response?.status === 401 && !location.pathname.startsWith("/login") && location.pathname !== "/") {
    localStorage.removeItem("mv_token"); location.href = "/login";
  }
  return Promise.reject(e);
});
export const errMsg = (e: any): string =>
  typeof e?.response?.data?.detail === "string" ? e.response.data.detail
  : Array.isArray(e?.response?.data?.detail) ? e.response.data.detail.map((d: any) => d.msg).join("; ")
  : e?.message || "Request failed";
