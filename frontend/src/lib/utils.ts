export const cn = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(" ");

export const fmtDate = (s?: string | null) => {
  if (!s) return "—";
  // Treat naive ISO timestamps from SQLite as UTC so all timestamps render consistently in local time
  const normalized = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}/.test(s) && !/(Z|[+-]\d{2}:?\d{2})$/i.test(s) ? `${s}Z` : s;
  const d = new Date(normalized);
  return Number.isNaN(d.getTime()) ? s : d.toLocaleString();
};

export const pct = (v?: number | null) => (v == null ? "—" : `${Math.round(v * 100)}%`);
