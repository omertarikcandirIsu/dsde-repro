import { ReactNode, useMemo, useState } from "react";
import type { Src } from "../lib/api";
import { fmt, NA } from "../lib/format";

export function PageHeader({ title, lead, scope }: { title: string; lead?: ReactNode; scope?: ReactNode }) {
  return (
    <div className="border-b border-line pb-3 mb-4">
      <div className="flex items-baseline justify-between gap-6">
        <h1 className="text-[22px] tracking-tight">{title}</h1>
        {scope && <div className="text-xs text-ink-3 text-right">{scope}</div>}
      </div>
      {lead && <p className="mt-1.5 text-ink-2 max-w-[980px]">{lead}</p>}
    </div>
  );
}

export type TabDef = { id: string; label: string };
export function Tabs({ tabs, active, onChange }: { tabs: TabDef[]; active: string; onChange: (id: string) => void }) {
  return (
    <div role="tablist" className="flex gap-0 border-b border-line mb-5 -mt-1 overflow-x-auto">
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={t.id === active} onClick={() => onChange(t.id)}
          className={`px-3.5 py-2 text-[13px] whitespace-nowrap border-b-2 -mb-px cursor-pointer ${
            t.id === active ? "border-sage text-graphite font-semibold" : "border-transparent text-ink-2 hover:text-graphite"}`}>
          {t.label}
        </button>
      ))}
    </div>
  );
}

export function Section({ title, id, children, aside, sources }:
  { title: string; id?: string; children: ReactNode; aside?: ReactNode; sources?: Src[] }) {
  return (
    <section id={id} className="mb-7">
      <div className="flex items-baseline justify-between gap-4 border-b border-line pb-1 mb-3">
        <h2 className="text-[15px] uppercase tracking-[0.04em]">{title}</h2>
        {aside}
      </div>
      {children}
      {sources && sources.length > 0 && <Sources items={sources} />}
    </section>
  );
}

export function H3({ children }: { children: ReactNode }) {
  return <h3 className="text-[13.5px] mt-4 mb-1.5">{children}</h3>;
}

export function Details({ summary, children, open = false }: { summary: ReactNode; children: ReactNode; open?: boolean }) {
  return (
    <details className="tech border border-line bg-panel my-2" open={open}>
      <summary className="px-3 py-1.5 text-[13px] text-ink-2 hover:text-graphite select-none">
        <span className="chev mr-1.5 text-ink-3">▸</span>{summary}
      </summary>
      <div className="px-3 pb-3 pt-1 border-t border-line">{children}</div>
    </details>
  );
}

export function SourceRef({ s }: { s: Src }) {
  return (
    <span className="mono text-[11.5px] text-ink-3">
      {s.path}{s.ref ? ` @ ${s.ref}` : ""}{s.note ? <span className="font-sans"> — {s.note}</span> : null}
    </span>
  );
}

export function Sources({ items }: { items: Src[] }) {
  if (!items.length) return null;
  return (
    <div className="mt-2 text-[11.5px] text-ink-3 flex flex-wrap gap-x-4 gap-y-0.5">
      <span className="uppercase tracking-wide">Source</span>
      {items.map((s, i) => <SourceRef key={i} s={s} />)}
    </div>
  );
}

type Tone = "neutral" | "ok" | "warn" | "bad" | "sage" | "rose";
const TONES: Record<Tone, string> = {
  neutral: "bg-info-bg text-ink-2", ok: "bg-ok-bg text-ok", warn: "bg-warn-bg text-warn", bad: "bg-bad-bg text-bad",
  sage: "bg-sage text-white", rose: "bg-rose text-white",
};
export function Tag({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`inline-block px-1.5 py-px text-[11px] font-medium leading-4 whitespace-nowrap ${TONES[tone]}`}>{children}</span>;
}

/** Note with a written label (state is never conveyed by colour alone). */
export function Note({ kind = "info", title, children }: { kind?: "info" | "warn" | "limit" | "demo"; title?: string; children: ReactNode }) {
  const label = { info: "Note", warn: "Caution", limit: "Limitation", demo: "Illustrative" }[kind];
  const bar = { info: "border-ink-3", warn: "border-warn", limit: "border-bad", demo: "border-sage" }[kind];
  return (
    <div className={`border-l-[3px] ${bar} bg-panel px-3 py-2 my-2 text-[13px]`}>
      <span className="font-semibold text-graphite mr-1.5">{title ?? label}.</span>
      <span className="text-ink-2">{children}</span>
    </div>
  );
}

export function Loading({ what = "data" }: { what?: string }) {
  return <div className="text-ink-3 text-[13px] py-6">Loading {what}…</div>;
}
export function ErrorBox({ error }: { error?: string }) {
  return <Note kind="warn" title="Data not available">{error ?? "Unknown error"}</Note>;
}
export function NotAvailable({ reason }: { reason?: string }) {
  return <span className="text-ink-3" title={reason}>{NA}</span>;
}

export type Col<T> = {
  key: string; label: ReactNode; num?: boolean; digits?: number; width?: string;
  render?: (row: T) => ReactNode; sort?: (row: T) => number | string | null;
};

/** Scientific table: aligned numbers, N/A for missing values, optional sorting and row limit. */
export function DataTable<T extends Record<string, any>>({ rows, cols, limit, dense, caption, rowKey }:
  { rows: T[]; cols: Col<T>[]; limit?: number; dense?: boolean; caption?: ReactNode; rowKey?: (r: T, i: number) => string }) {
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [asc, setAsc] = useState(true);
  const [all, setAll] = useState(false);
  const sorted = useMemo(() => {
    if (!sortKey) return rows;
    const c = cols.find((x) => x.key === sortKey)!;
    const get = c.sort ?? ((r: T) => r[c.key]);
    return [...rows].sort((a, b) => {
      const va = get(a), vb = get(b);
      if (va === vb) return 0;
      if (va === null || va === undefined) return 1;
      if (vb === null || vb === undefined) return -1;
      return (va < vb ? -1 : 1) * (asc ? 1 : -1);
    });
  }, [rows, cols, sortKey, asc]);
  const shown = limit && !all ? sorted.slice(0, limit) : sorted;
  return (
    <div className="overflow-x-auto">
      {caption && <div className="text-[12px] text-ink-3 mb-1">{caption}</div>}
      <table className={`sci ${dense ? "text-[12px]" : ""}`}>
        <thead>
          <tr>
            {cols.map((c) => (
              <th key={c.key} className={c.num ? "num" : ""} style={{ width: c.width }}>
                <button className="cursor-pointer hover:text-graphite" onClick={() => {
                  if (sortKey === c.key) setAsc(!asc); else { setSortKey(c.key); setAsc(true); }
                }}>
                  {c.label}{sortKey === c.key ? (asc ? " ▲" : " ▼") : ""}
                </button>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {shown.map((r, i) => (
            <tr key={rowKey ? rowKey(r, i) : i}>
              {cols.map((c) => (
                <td key={c.key} className={c.num ? "num" : ""}>
                  {c.render ? c.render(r) : c.num ? fmt(r[c.key], c.digits ?? 3) : (r[c.key] ?? NA)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {limit && rows.length > limit && (
        <button className="mt-1.5 text-[12px] text-sage-dark cursor-pointer" onClick={() => setAll(!all)}>
          {all ? "Show fewer rows" : `Show all ${rows.length} rows`}
        </button>
      )}
    </div>
  );
}

/** Two-column key/value list for compact facts. */
export function KV({ items }: { items: [ReactNode, ReactNode][] }) {
  return (
    <dl className="grid grid-cols-[minmax(150px,max-content)_1fr] gap-x-5 gap-y-1 text-[13px]">
      {items.map(([k, v], i) => (
        <div key={i} className="contents">
          <dt className="text-ink-3">{k}</dt><dd className="m-0">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Swatch({ color, label }: { color: string; label: string }) {
  return <span className="inline-flex items-center gap-1.5 text-[12px] text-ink-2">
    <span className="inline-block w-2.5 h-2.5" style={{ background: color }} />{label}</span>;
}

/** Segmented choice (e.g. theta = 5 / theta = 0). */
export function Segmented<T extends string | number>({ value, options, onChange, label }:
  { value: T; options: { value: T; label: ReactNode }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="inline-flex items-center gap-2 text-[13px]" role="radiogroup" aria-label={label}>
      <span className="text-ink-3">{label}</span>
      <div className="inline-flex border border-graphite-2">
        {options.map((o) => (
          <button key={String(o.value)} role="radio" aria-checked={o.value === value} onClick={() => onChange(o.value)}
            className={`px-3 py-1 cursor-pointer ${o.value === value ? "bg-sage text-white" : "bg-panel text-ink-2 hover:bg-nav"}`}>
            {o.label}
          </button>
        ))}
      </div>
    </div>
  );
}

export function Grid({ cols = 2, children, className = "" }: { cols?: 2 | 3 | 4; children: ReactNode; className?: string }) {
  const c = { 2: "lg:grid-cols-2", 3: "lg:grid-cols-3", 4: "lg:grid-cols-4" }[cols];
  return <div className={`grid grid-cols-1 ${c} gap-x-8 gap-y-4 ${className}`}>{children}</div>;
}

/** Small factual figure (not a KPI card): value, label and the scope it holds for. */
export function Fact({ value, label, scope }: { value: ReactNode; label: ReactNode; scope?: ReactNode }) {
  return (
    <div className="border-l-2 border-line pl-3 py-0.5">
      <div className="text-[19px] font-semibold text-graphite tabular-nums leading-tight">{value}</div>
      <div className="text-[12.5px] text-ink-2 leading-snug">{label}</div>
      {scope && <div className="text-[11.5px] text-ink-3 leading-snug">{scope}</div>}
    </div>
  );
}
