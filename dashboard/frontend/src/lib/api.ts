import { useEffect, useState } from "react";

const cache = new Map<string, Promise<unknown>>();

export async function getJSON<T>(url: string): Promise<T> {
  if (!cache.has(url)) {
    const p = fetch(url).then(async (r) => {
      if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
      return r.json();
    });
    p.catch(() => cache.delete(url));
    cache.set(url, p);
  }
  return cache.get(url) as Promise<T>;
}

export async function postJSON<T>(url: string, body: unknown): Promise<T> {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json();
}

export type Load<T> = { data?: T; error?: string; loading: boolean };

/** Fetch once per URL (memoised for the session); null url = not requested yet (lazy). */
export function useApi<T>(url: string | null): Load<T> {
  const [state, setState] = useState<Load<T>>({ loading: !!url });
  useEffect(() => {
    if (!url) return;
    let live = true;
    setState((s) => ({ ...s, loading: true }));
    getJSON<T>(url).then(
      (data) => live && setState({ data, loading: false }),
      (e) => live && setState({ error: String(e), loading: false }),
    );
    return () => { live = false; };
  }, [url]);
  return state;
}

export type Src = { path: string; ref?: string; note?: string };
export type Row = Record<string, any>;
