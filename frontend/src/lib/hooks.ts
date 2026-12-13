import { useCallback, useEffect, useState } from "react";
import { api, errMsg } from "./api";

export function useFetch<T = any>(path: string | null, params?: object) {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(!!path);
  const [error, setError] = useState<string | null>(null);
  const key = path + JSON.stringify(params ?? {});
  const reload = useCallback(() => {
    if (!path) return;
    setLoading(true); setError(null);
    api.get(path, { params }).then((r) => setData(r.data)).catch((e) => setError(errMsg(e))).finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  useEffect(reload, [reload]);
  return { data, loading, error, reload, setData };
}
