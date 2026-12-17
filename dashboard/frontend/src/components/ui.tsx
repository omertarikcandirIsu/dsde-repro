import { ReactNode, useEffect, useMemo, useState } from "react";
import type { Src } from "../lib/api";
import { fmt, NA } from "../lib/format";

export function PageHeader({ title, lead, scope }: { title: string; lead?: ReactNode; scope?: ReactNode }) {
  return (
    <div className="border-b-2 border-graphite pb-3 mb-4">
      <div className="flex items-baseline justify-between gap-6">
        <h1 className="text-[26px] tracking-tight leading-tight">{title}</h1>
        {scope && <div className="text-[12.5px] text-ink-2 text-right">{scope}</div>}
      </div>
      {lead && <p className="mt-2 text-[14.5px] text-ink-2 max-w-[1000px]">{lead}</p>}
    </div>
  );
}

export type TabDef = { id: string; label: string };
export function Tabs({ tabs, active, onChange }: { tabs: TabDef[]; active: string; onChange: (id: string) => void }) {
  return (
    <div role="tablist" className="flex gap-1 border-b-2 border-sage mb-6 -mt-1 overflow-x-auto">
      {tabs.map((t) => (
        <button key={t.id} role="tab" aria-selected={t.id === active} onClick={() => onChange(t.id)}
          className={`px-3 py-2 text-[13px] whitespace-nowrap cursor-pointer ${
            t.id === active ? "bg-sage text-white font-semibold" : "bg-nav text-graphite hover:bg-nav-2"}`}>
          {t.label}
        </button>
      ))}
    </div>
  );
}

export type Hue = "graphite" | "sage" | "rose" | "blue";
const BAR: Record<Hue, string> = { graphite: "border-graphite", sage: "border-sage", rose: "border-rose", blue: "border-blue" };

export function Section({ title, id, children, aside, sources, tone = "graphite" }:
  { title: string; id?: string; children: ReactNode; aside?: ReactNode; sources?: Src[]; tone?: Hue }) {
  return (
    <section id={id} className="mb-8">
      <div className={`flex items-baseline justify-between gap-4 border-l-4 ${BAR[tone]} pl-2.5 mb-3`}>
        <h2 className="text-[17px] tracking-tight">{title}</h2>
        {aside}
      </div>
      {children}
      {sources && sources.length > 0 && <Sources items={sources} />}
    </section>
  );
}

export function H3({ children, tone }: { children: ReactNode; tone?: Hue }) {
  return <h3 className={`text-[14.5px] mt-5 mb-2 ${tone ? `border-l-[3px] ${BAR[tone]} pl-2` : ""}`}>{children}</h3>;
}

const HEAD: Record<Hue, string> = {
  graphite: "bg-[#e8e9e4] border-graphite", sage: "bg-sage-bg border-sage", rose: "bg-rose-bg border-rose", blue: "bg-blue-bg border-blue",
};

/**
 * Progressive disclosure panel (native <details>: one click or Enter/Space toggles it, several can be open,
 * the header and its summary stay visible when closed).
 */
export function Disclosure({ title, summary, children, open = false, tone = "blue", id }:
  { title: ReactNode; summary?: ReactNode; children: ReactNode; open?: boolean; tone?: Hue; id?: string }) {
  return (
    <details className={`disc border border-line bg-panel my-2`} open={open} id={id}>
      <summary className={`flex items-baseline gap-3 px-3 py-2 border-l-4 ${HEAD[tone]} select-none`}>
        <span className="chev text-ink-2 text-[12px] w-3 shrink-0">▶</span>
        <span className="font-semibold text-graphite text-[13.5px] shrink-0">{title}</span>
        {summary && <span className="text-[12.5px] text-ink-2 min-w-0">{summary}</span>}
      </summary>
      <div className="px-3 pb-3 pt-2 overflow-x-auto">{children}</div>
    </details>
  );
}

/** Older name kept for the UI-1 call sites. */
export function Details({ summary, children, open = false, tone = "blue" }: { summary: ReactNode; children: ReactNode; open?: boolean; tone?: Hue }) {
  return <Disclosure title={summary} open={open} tone={tone}>{children}</Disclosure>;
}

export function SourceRef({ s }: { s: Src }) {
  return (
    <span className="mono text-[11.5px] text-ink-2 break-all">
      {s.path}{s.ref ? ` @ ${s.ref}` : ""}{s.note ? <span className="font-sans"> — {s.note}</span> : null}
    </span>
  );
}

/** Source paths behind one expandable "Source details" line. */
export function Sources({ items }: { items: Src[] }) {
  if (!items.length) return null;
  return (
    <details className="disc mt-2 text-[12px]">
      <summary className="inline-flex items-baseline gap-1.5 text-ink-2 hover:text-graphite select-none">
        <span className="chev text-[10px]">▶</span>
        <span className="font-semibold uppercase tracking-wide text-[11px]">Source details</span>
        <span className="text-ink-3">({items.length})</span>
      </summary>
      <ul className="list-none m-0 mt-1 pl-4 border-l-2 border-blue space-y-0.5">
        {items.map((s, i) => <li key={i}><SourceRef s={s} /></li>)}
      </ul>
    </details>
  );
}

type Tone = "neutral" | "ok" | "warn" | "bad" | "sage" | "rose" | "blue";
const TONES: Record<Tone, string> = {
  neutral: "bg-info-bg text-ink-2", ok: "bg-ok-bg text-ok", warn: "bg-warn-bg text-warn", bad: "bg-bad-bg text-bad",
  sage: "bg-sage text-white", rose: "bg-rose-dark text-white", blue: "bg-blue text-graphite",
};
export function Tag({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`inline-block px-1.5 py-px text-[11px] font-medium leading-4 whitespace-nowrap ${TONES[tone]}`}>{children}</span>;
}

/** Note with a written label (state is never conveyed by colour alone). */
export function Note({ kind = "info", title, children }: { kind?: "info" | "warn" | "limit" | "demo"; title?: string; children: ReactNode }) {
  const label = { info: "Note", warn: "Caution", limit: "Limitation", demo: "Illustrative Example" }[kind];
  const bar = { info: "border-blue bg-blue-bg", warn: "border-warn bg-warn-bg", limit: "border-bad bg-bad-bg", demo: "border-blue-dark bg-blue-bg" }[kind];
  return (
    <div className={`border-l-4 ${bar} px-3 py-2 my-2 text-[13.5px]`}>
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
/** Download rows as CSV or JSON (client side; the rows the table holds, all pages). */
/** CSV text of the rows: union of keys as header, missing values as empty cells (never 0). */
export function toCsv(rows: Record<string, any>[]): string {
  const set = new Set<string>();
  rows.forEach((r) => Object.keys(r).forEach((k) => set.add(k)));
  const keys = [...set];
  const cell = (v: any) => { if (v === null || v === undefined) return ""; const t = typeof v === "object" ? JSON.stringify(v) : String(v);
    return /[",\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t; };
  return [keys.join(","), ...rows.map((r) => keys.map((k) => cell(r[k])).join(","))].join("\n");
}

export function exportRows(rows: Record<string, any>[], name: string, kind: "csv" | "json") {
  const text = kind === "json" ? JSON.stringify(rows, null, 1) : toCsv(rows);
  const type = kind === "json" ? "application/json" : "text/csv";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([text], { type })); a.download = `${name}.${kind}`; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

export function ExportButtons({ rows, name }: { rows: Record<string, any>[]; name: string }) {
  return <span className="inline-flex gap-2 text-[12px]">
    <span className="text-ink-3">Export</span>
    <button className="text-sage-dark font-semibold cursor-pointer hover:underline" onClick={() => exportRows(rows, name, "csv")}>CSV</button>
    <button className="text-sage-dark font-semibold cursor-pointer hover:underline" onClick={() => exportRows(rows, name, "json")}>JSON</button>
  </span>;
}

export function DataTable<T extends Record<string, any>>({ rows, cols, limit, dense, caption, rowKey, tone, rowClass, pageSize, exportName, onRowClick }:
  { rows: T[]; cols: Col<T>[]; limit?: number; dense?: boolean; caption?: ReactNode; rowKey?: (r: T, i: number) => string;
    tone?: "rose" | "blue"; rowClass?: (r: T) => string | undefined; pageSize?: number; exportName?: string; onRowClick?: (r: T) => void }) {
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [asc, setAsc] = useState(true);
  const [all, setAll] = useState(false);
  const [page, setPage] = useState(0);
  useEffect(() => setPage(0), [rows]);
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
  const pages = pageSize ? Math.max(1, Math.ceil(sorted.length / pageSize)) : 1;
  const shown = pageSize ? sorted.slice(page * pageSize, (page + 1) * pageSize) : limit && !all ? sorted.slice(0, limit) : sorted;
  return (
    <div className="overflow-x-auto">
      {(caption || exportName) && <div className="flex items-baseline justify-between gap-4 mb-1">
        <div className="text-[12.5px] text-ink-2">{caption}</div>
        {exportName && <ExportButtons rows={sorted} name={exportName} />}
      </div>}
      <table className={`sci ${tone ?? ""} ${dense ? "text-[12px]" : ""}`}>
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
            <tr key={rowKey ? rowKey(r, i) : i} className={`${rowClass?.(r) ?? ""} ${onRowClick ? "cursor-pointer hover:bg-sage-bg" : ""}`}
              onClick={onRowClick ? () => onRowClick(r) : undefined}>
              {cols.map((c) => (
                <td key={c.key} className={c.num ? "num" : ""}>
                  {c.render ? c.render(r) : c.num ? fmt(r[c.key], c.digits ?? 3) : (r[c.key] ?? NA)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {pageSize && rows.length > pageSize && (
        <div className="mt-1.5 flex items-center gap-3 text-[12.5px] text-ink-2">
          <button disabled={page === 0} className="text-sage-dark font-semibold disabled:text-ink-3 cursor-pointer" onClick={() => setPage(page - 1)}>‹ Previous</button>
          <span className="tabular-nums">Rows {page * pageSize + 1}–{Math.min(sorted.length, (page + 1) * pageSize)} of {sorted.length}</span>
          <button disabled={page >= pages - 1} className="text-sage-dark font-semibold disabled:text-ink-3 cursor-pointer" onClick={() => setPage(page + 1)}>Next ›</button>
        </div>
      )}
      {!pageSize && limit && rows.length > limit && (
        <button className="mt-1.5 text-[12.5px] text-sage-dark font-semibold cursor-pointer" onClick={() => setAll(!all)}>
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
          <dt className="text-ink-2">{k}</dt><dd className="m-0">{v}</dd>
        </div>
      ))}
    </dl>
  );
}

export function Swatch({ color, label, line, dashed }: { color: string; label: string; line?: boolean; dashed?: boolean }) {
  return <span className="inline-flex items-center gap-1.5 text-[12.5px] text-ink-2">
    {line ? <svg width="22" height="8"><line x1="1" y1="4" x2="21" y2="4" stroke={color} strokeWidth="2.5" strokeDasharray={dashed ? "4 3" : undefined} /></svg>
      : <span className="inline-block w-3 h-3" style={{ background: color }} />}{label}</span>;
}

/** Segmented choice (e.g. theta = 5 / theta = 0). */
export function Segmented<T extends string | number>({ value, options, onChange, label }:
  { value: T; options: { value: T; label: ReactNode }[]; onChange: (v: T) => void; label: string }) {
  return (
    <div className="inline-flex items-center gap-2 text-[13px]" role="radiogroup" aria-label={label}>
      <span className="text-ink-2 font-medium">{label}</span>
      <div className="inline-flex border border-sage">
        {options.map((o) => (
          <button key={String(o.value)} role="radio" aria-checked={o.value === value} onClick={() => onChange(o.value)}
            className={`px-3 py-1 cursor-pointer ${o.value === value ? "bg-sage text-white font-semibold" : "bg-panel text-graphite hover:bg-nav"}`}>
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
export function Fact({ value, label, scope, tone = "graphite" }: { value: ReactNode; label: ReactNode; scope?: ReactNode; tone?: Hue }) {
  return (
    <div className={`border-l-4 ${BAR[tone]} pl-3 py-0.5`}>
      <div className="text-[22px] font-semibold text-graphite tabular-nums leading-tight">{value}</div>
      <div className="text-[13px] text-ink leading-snug">{label}</div>
      {scope && <div className="text-[12px] text-ink-2 leading-snug">{scope}</div>}
    </div>
  );
}

/** Compact select for filters; "" = all. */
export function Select({ label, value, options, onChange, all = "All" }:
  { label: string; value: string; options: { value: string; label?: string }[]; onChange: (v: string) => void; all?: string | null }) {
  return (
    <label className="inline-flex flex-col text-[12px] text-ink-2 gap-0.5">
      <span className="font-medium">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}
        className="border border-[#cfd3cc] bg-panel text-ink text-[13px] px-2 py-1 min-w-[110px] cursor-pointer focus:outline-2 focus:outline-sage">
        {all !== null && <option value="">{all}</option>}
        {options.map((o) => <option key={o.value} value={o.value}>{o.label ?? o.value}</option>)}
      </select>
    </label>
  );
}

/** Original / Proposed value cell pair with the direction of the change. */
export function Delta({ v, better, digits = 2, unit = " %" }: { v: number | null | undefined; better?: "higher" | "lower" | string; digits?: number; unit?: string }) {
  if (v === null || v === undefined || Number.isNaN(v)) return <span className="text-ink-3">{NA}</span>;
  const good = better === "higher" ? v > 0 : better === "lower" ? v < 0 : null;
  const cls = v === 0 || good === null ? "text-ink" : good ? "text-sage-dark" : "text-rose-dark";
  return <span className={`${cls} tabular-nums`}>{v > 0 ? "+" : ""}{v.toFixed(digits)}{unit}</span>;
}
