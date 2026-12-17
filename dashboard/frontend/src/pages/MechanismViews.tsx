import { ReactNode, useEffect, useMemo, useState } from "react";
import { useApi, Src } from "../lib/api";
import { fmt } from "../lib/format";
import { DataTable, Disclosure, ErrorBox, KV, Loading, Note, Section, Swatch, Tag } from "../components/ui";
import { Inst, CustomerMark, SAT_FILL, SAT_STROKE } from "../components/SolutionMap";
import { Chart, COLORS, axis } from "../components/Chart";
import { Flow, FNode, FEdge } from "../components/Flow";

/**
 * Mechanism views of the Proposed Method. Every example is computed by the backend with the real proposed_method code
 * on one of the 12 stored A1 "before" solutions (Illustrative Example, not an experiment record).
 */
type Sortie = { sat: number; customers: number[]; end: number };
type Base = { record: string; instance: string; seed: number; f1: number; f2: number; evaluator_feasible: boolean; sorties: Sortie[]; route2: number[] };
type BaseItem = { id: string; instance: string; seed: number; label: string };
const NEUTRAL = "#9aa8a0", RECEIVE = COLORS.proposed, ELIM = COLORS.original, FAIL = "#9b2c2c";

export function useBase(initial = "A1-1") {
  const [rid, setRid] = useState(initial);
  const q = useApi<{ bases: BaseItem[]; source: string }>("/api/mechanisms/bases");
  const picker = (
    <label className="text-[13px] inline-flex items-center gap-2">
      <span className="text-ink-2 font-medium">Base solution</span>
      <select value={rid} onChange={(e) => setRid(e.target.value)} className="border border-sage bg-white px-1.5 py-0.5">
        {(q.data?.bases ?? [{ id: rid, label: rid } as BaseItem]).map((b) => <option key={b.id} value={b.id}>{b.label}</option>)}
      </select>
    </label>
  );
  return { rid, picker };
}

export function IllustrativeBanner({ elapsed, extra }: { elapsed?: number; extra?: ReactNode }) {
  return (
    <Note kind="demo" title="Illustrative Example">Computed on request with the real <code>proposed_method</code> code on a stored A1 base
      solution (Proposed Method runs, seeds 1–6, D7 records); not an experiment record and not a per-operation history of the benchmark.
      {extra}{elapsed !== undefined && <> Server time {fmt(elapsed * 1000, 0)} ms.</>}</Note>
  );
}

/* ------------------------------------------------------------------ route sketch */
type Style = { color: string; width: number; dash?: string; opacity?: number };
export function RouteSketch({ geo, sorties, style, ring, title, height = 330 }:
  { geo: Inst; sorties: Sortie[]; style: (i: number, s: Sortie) => Style; ring?: Set<number>; title: ReactNode; height?: number }) {
  const pts = [...geo.depots, ...geo.satellites, ...geo.customers.xy];
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const pad = 22, W = 470, H = height;
  const k = Math.min((W - 2 * pad) / (x1 - x0 || 1), (H - 2 * pad) / (y1 - y0 || 1));
  const P = (p: number[]) => [pad + (p[0] - x0) * k, H - pad - (p[1] - y0) * k];
  const order = sorties.map((s, i) => ({ s, i, st: style(i, s) })).sort((a, b) => a.st.width - b.st.width);
  return (
    <figure className="m-0">
      <figcaption className="text-[13px] font-semibold text-graphite mb-1">{title}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full bg-white border border-line" role="img" aria-label={typeof title === "string" ? title : "route sketch"}>
        {order.map(({ s, i, st }) => {
          const seq = [P(geo.satellites[s.sat - 1]), ...s.customers.map((c) => P(geo.customers.xy[c - 1])), P(geo.satellites[s.end - 1])];
          return <polyline key={i} points={seq.map((p) => p.join(",")).join(" ")} fill="none" stroke={st.color} strokeWidth={st.width}
            strokeDasharray={st.dash} opacity={st.opacity ?? 1} strokeLinejoin="round" />;
        })}
        {geo.customers.xy.map((p, i) => {
          const [x, y] = P(p);
          return <CustomerMark key={i} x={x} y={y} delivery={geo.customers.type[i] === "D"} r={3.8} ring={ring?.has(i + 1) ? ELIM : undefined}>
            <title>{`C${i + 1} ${geo.customers.type[i] === "D" ? "delivery" : "pickup"} ${geo.customers.demand_kg[i]} kg`}</title></CustomerMark>;
        })}
        {geo.satellites.map((p, i) => {
          const [x, y] = P(p);
          return <g key={i}><rect x={x - 7} y={y - 7} width={14} height={14} transform={`rotate(45 ${x} ${y})`} fill={SAT_FILL} stroke={SAT_STROKE} strokeWidth={1.8} />
            <text x={x + 10} y={y - 8} fontSize={12} fontWeight={600} fill={SAT_STROKE}>S{i + 1}</text></g>;
        })}
        {geo.depots.map((p, i) => {
          const [x, y] = P(p);
          return <rect key={i} x={x - 6} y={y - 6} width={12} height={12} fill="#303634" />;
        })}
      </svg>
    </figure>
  );
}

/* ------------------------------------------------------------------ A1 */
type A1Att = { n: number; target_sortie: number; target_sat: number; target_customers: number[]; outcome: string; reason: string; fe: number;
  f1_after: number | null; f2_after: number | null; drones_before: number; drones_after: number | null; pruned_capacity: number; pruned_battery: number;
  direct_ops: number; chain_ops: number; cv_battery: number; cv_truck: number; cv_time: number; candidate_sorties: Sortie[] | null };
type A1Out = { label: string; base: Base; customers: { types: string[] }; geometry: Inst; attempts: A1Att[];
  success: { sorties: Sortie[]; f1: number; f2: number; matches_stored_after: boolean } | null;
  stored: { after_in_final_pareto: boolean }; fe: number; elapsed_s: number; source: string };

export function A1View() {
  const { rid, picker } = useBase("A1-1");
  const q = useApi<A1Out>(`/api/mechanisms/a1/${rid}`);
  const [pick, setPick] = useState<number | null>(null);
  useEffect(() => setPick(null), [rid]);
  const d = q.data;
  const att = d ? d.attempts.find((a) => a.n === pick) ?? d.attempts.find((a) => a.outcome === "success") ?? d.attempts[0] : undefined;
  return (
    <Section title="A1 route elimination — before and after" tone="sage" aside={picker}
      sources={d ? [{ path: d.source }] : []}>
      {q.loading && !d && <Loading what="A1 example" />}
      {q.error && <ErrorBox error={q.error} />}
      {d && att && <>
        <IllustrativeBanner elapsed={d.elapsed_s} extra={<> The replay of the A1 phase on this base {d.success?.matches_stored_after
          ? "reproduces the stored after-solution exactly (same route2)." : "is shown as computed."}</>} />
        <div className="flex flex-wrap gap-x-5 gap-y-1 text-[12.5px] mb-2">
          <Swatch line color={ELIM} dashed label="eliminated (target) sortie" />
          <Swatch line color={RECEIVE} label="receiving sortie, successful candidate" />
          <Swatch line color={FAIL} label="receiving sortie, failed candidate" />
          <Swatch line color={NEUTRAL} label="unchanged sortie" />
          <span className="inline-flex items-center gap-1 text-ink-2"><svg width="16" height="16"><circle cx="8" cy="8" r="6" fill="none" stroke={ELIM} strokeWidth="2" /></svg>redistributed customer</span>
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <RouteSketch geo={d.geometry} sorties={d.base.sorties} ring={new Set(att.target_customers)}
            title={<>Before — {d.base.sorties.length} sorties, F1 = {fmt(d.base.f1, 2)}, F2 = {fmt(d.base.f2, 4)}</>}
            style={(i) => i === att.target_sortie ? { color: ELIM, width: 3.2, dash: "6 3" } : { color: NEUTRAL, width: 1.5 }} />
          {att.candidate_sorties ? (
            <RouteSketch geo={d.geometry} sorties={att.candidate_sorties} ring={new Set(att.target_customers)}
              title={<>Candidate of attempt {att.n} — {att.candidate_sorties.length} sorties{att.f1_after !== null ? `, F1 = ${fmt(att.f1_after, 2)}, F2 = ${fmt(att.f2_after, 4)}` : ""}{" "}
                {att.outcome === "success" ? <Tag tone="sage">success</Tag> : <Tag tone="bad">{att.outcome}</Tag>}</>}
              style={(_, s) => s.customers.some((c) => att.target_customers.includes(c))
                ? { color: att.outcome === "success" ? RECEIVE : FAIL, width: 3.2 } : { color: NEUTRAL, width: 1.5 }} />
          ) : <Note kind="info">This attempt produced no complete candidate (no admissible place for a customer), so no FE was spent.</Note>}
        </div>
        <p className="text-[12.5px] text-ink-2 mt-1">Truck trips are rebuilt by the decoder for every candidate and are not drawn. A sortie ends at the
          nearest satellite of its last customer.</p>
        <h3 className="text-[14.5px] mt-4 mb-1.5">Attempts of this A1 phase (first base level) — click a row</h3>
        <DataTable rows={d.attempts} rowClass={(r) => r.n === att.n ? "sel" : undefined} cols={[
          { key: "n", label: "#", num: true, render: (r) => <button className="cursor-pointer font-semibold text-sage-dark" onClick={() => setPick(r.n)}>{r.n}</button> },
          { key: "target_customers", label: "Target sortie (customers)", render: (r) => <span className="mono text-[12px]">S{r.target_sat}: {r.target_customers.map((c: number) => d.customers.types[c - 1] + c).join(" ")}</span> },
          { key: "outcome", label: "Outcome", render: (r) => r.outcome === "success" ? <Tag tone="sage">success</Tag> : <Tag tone="bad">{r.outcome}</Tag> },
          { key: "reason", label: "Reason", render: (r) => r.reason ? <span className="mono text-[12px]">{r.reason}</span> : "–" },
          { key: "cv_time", label: "c4 lateness", num: true, digits: 1 },
          { key: "fe", label: "FE", num: true },
          { key: "drones_after", label: "Sorties", render: (r) => `${r.drones_before} → ${r.drones_after ?? "–"}` },
          { key: "f1_after", label: "F1 after", num: true, digits: 2 },
          { key: "f2_after", label: "F2 after", num: true, digits: 4 },
          { key: "direct_ops", label: "Direct / chain places", render: (r) => `${r.direct_ops} / ${r.chain_ops}` },
          { key: "pruned_capacity", label: "Pruned K2 / battery", render: (r) => `${r.pruned_capacity} / ${r.pruned_battery}` },
        ]} />
        <p className="text-[12.5px] text-ink-2 mt-1">{d.attempts.length} attempts, {d.attempts.filter((a) => a.outcome === "success").length} success,
          {" "}{d.fe} FE. Order: smallest sortie first, ties by the A2 estimate of the whole elimination; after a success the run would continue
          from the new base (not shown).</p>
      </>}
    </Section>
  );
}

/* ------------------------------------------------------------------ A2 */
type A2Row = { plain: number; a2_rank: number; sortie: number; sat: number; anchor: number; position: string; customers_before: number[]; customers_after: number[];
  load_before: number[]; load_after: number[]; over_k2: boolean; flagged: boolean; est_df2: number; peak: number;
  evaluated: boolean; f1: number | null; f2: number | null; real_df2: number | null; feasible: boolean | null };
type A2Out = { label: string; base: Base; customers: { types: string[]; demand: number[] }; k2: number; customer: number; from_sortie: number;
  customers_reordered: number[]; customers_with_over_k2: number[]; all_customers: number[]; order_changed: boolean; rows: A2Row[]; elapsed_s: number; source: string };

function LoadBars({ load, k2, mark }: { load: number[]; k2: number; mark?: number }) {
  const H = 34, bw = 9, top = Math.max(k2 * 1.25, ...load);
  return (
    <svg width={load.length * (bw + 2) + 4} height={H + 2} aria-label="payload per leg">
      {load.map((v, i) => {
        const h = (v / top) * H;
        return <rect key={i} x={2 + i * (bw + 2)} y={H - h + 1} width={bw} height={Math.max(h, 0.5)}
          fill={v > k2 + 1e-9 ? FAIL : i === mark ? COLORS.proposed : COLORS.blue} stroke={i === mark ? COLORS.graphite : "none"} strokeWidth={1}><title>{`leg ${i + 1}: ${fmt(v, 2)} kg`}</title></rect>;
      })}
      <line x1={0} x2={load.length * (bw + 2) + 4} y1={H - (k2 / top) * H + 1} y2={H - (k2 / top) * H + 1} stroke={COLORS.graphite} strokeDasharray="3 2" />
    </svg>
  );
}

export function A2View() {
  const { rid, picker } = useBase("A1-7");
  const [cust, setCust] = useState<number | null>(null);
  useEffect(() => setCust(null), [rid]);
  const q = useApi<A2Out>(`/api/mechanisms/a2/${rid}${cust ? `?customer=${cust}` : ""}`);
  const d = q.data;
  const types = d?.customers.types ?? [];
  const evald = d ? d.rows.filter((r) => r.evaluated) : [];
  const scatter = useMemo(() => d && ({
    grid: { left: 64, right: 16, top: 12, bottom: 46 },
    tooltip: { trigger: "item", formatter: (p: any) => p.data.tip },
    xAxis: { type: "value", ...axis("estimated ΔF2 (A2 estimate)"), scale: true },
    yAxis: { type: "value", ...axis("real ΔF2 (evaluator)", { nameGap: 48 }), scale: true },
    series: [{ type: "scatter", symbolSize: 11, data: evald.map((r) => ({ value: [r.est_df2, r.real_df2], tip: `A2 rank ${r.a2_rank}: est ${fmt(r.est_df2, 4)}, real ${fmt(r.real_df2, 4)}`,
      itemStyle: { color: r.feasible ? COLORS.proposed : "#ffffff", borderColor: r.feasible ? "#ffffff" : FAIL, borderWidth: 2 } })) }],
  }), [d]);
  return (
    <Section title="A2 load-aware order — one ejected customer" tone="sage" aside={picker} sources={d ? [{ path: d.source }] : []}>
      {q.loading && !d && <Loading what="A2 example" />}
      {q.error && <ErrorBox error={q.error} />}
      {d && <>
        <IllustrativeBanner elapsed={d.elapsed_s} extra={<> The places within K2 are additionally evaluated here once each to compare the
          estimate with the evaluator; in the search A2 only orders them and nothing is accepted on the estimate.</>} />
        <div className="flex flex-wrap items-center gap-4 mb-3 text-[13px]">
          <label className="inline-flex items-center gap-2"><span className="text-ink-2 font-medium">Ejected customer</span>
            <select value={d.customer} onChange={(e) => setCust(Number(e.target.value))} className="border border-sage bg-white px-1.5 py-0.5">
              {d.all_customers.map((c) => <option key={c} value={c}>{types[c - 1]}{c}{d.customers_with_over_k2.includes(c) ? " — has places over K2" : d.customers_reordered.includes(c) ? " — reordered" : ""}</option>)}
            </select></label>
          <span>from sortie {d.from_sortie + 1} · demand {fmt(d.customers.demand[d.customer - 1], 2)} kg · {d.rows.length} candidate places ·
            order {d.order_changed ? <Tag tone="sage">changed by A2</Tag> : <Tag>unchanged</Tag>}</span>
        </div>
        <ol className="list-none p-0 m-0 mb-3 grid grid-cols-1 md:grid-cols-4 gap-2 text-[12.5px]">
          {[["1 · Candidate places", "before / after each of the K granular neighbours of the ejected customer"],
            ["2 · Load check (no FE)", "payload profile of the receiving sortie; a place over K2 is pruned and never evaluated"],
            ["3 · Estimate (no FE)", "timing / battery flag and ΔF2 ≈ 0.001·ΔWh + 0.1286·Δtruck km from the base's ready times"],
            ["4 · Rank, then evaluate", "key (over K2, flagged, est. ΔF2, peak, plain order); the search evaluates in this order, 1 FE each"]].map(([t, x]) => (
            <li key={t} className="border-l-4 border-sage bg-sage-bg px-2.5 py-1.5"><b className="block text-graphite">{t}</b>{x}</li>))}
        </ol>
        <DataTable rows={d.rows} rowClass={(r) => r.over_k2 ? "opacity-70" : undefined} cols={[
          { key: "a2_rank", label: "A2 rank", num: true, render: (r) => <b>{r.a2_rank}</b> },
          { key: "plain", label: "Plain", num: true },
          { key: "sortie", label: "Receiving sortie after insertion", render: (r) => <span className="mono text-[12px] whitespace-nowrap">S{r.sat}: {r.customers_after.map((c: number) =>
            <span key={c} className={c === d.customer ? "font-bold text-sage-dark" : ""}>{types[c - 1]}{c} </span>)}</span> },
          { key: "position", label: "Place", render: (r) => `${r.position} ${types[r.anchor - 1]}${r.anchor}` },
          { key: "load_after", label: "Payload / leg", render: (r) => <LoadBars load={r.load_after} k2={d.k2} mark={r.customers_after.indexOf(d.customer) + 1} /> },
          { key: "peak", label: "Peak kg", num: true, digits: 2 },
          { key: "over_k2", label: "Load", render: (r) => r.over_k2 ? <Tag tone="bad">over K2 · pruned</Tag> : <Tag tone="ok">≤ K2</Tag> },
          { key: "flagged", label: "Flag", render: (r) => r.flagged ? <Tag tone="warn">late / battery</Tag> : <Tag tone="ok">none</Tag> },
          { key: "est_df2", label: "Est. ΔF2", num: true, digits: 4 },
          { key: "real_df2", label: "Real ΔF2", num: true, digits: 4 },
          { key: "feasible", label: "Evaluator", render: (r) => !r.evaluated ? <span className="text-ink-2">not evaluated</span> : r.feasible ? <Tag tone="ok">feasible</Tag> : <Tag tone="bad">infeasible</Tag> },
        ]} />
        <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-6 mt-3">
          <div>
            {scatter && evald.length > 1 && <Chart option={scatter} height={240} label="Estimated vs real F2 change" />}
            <div className="flex gap-4 text-[12.5px]"><Swatch color={COLORS.proposed} label="evaluator-feasible" /><Swatch color={FAIL} label="infeasible (open marker)" /></div>
          </div>
          <KV items={[
            ["What A2 changes", "only the order in which the search spends FE on these places (and the order of the A1 phase)"],
            ["Bars", "payload on each leg after insertion; green = leg leaving the inserted customer, red = over K2, dashed line = K2"],
            ["Not used", "the estimate never accepts or rejects a candidate; F1, F2 and feasibility come from the evaluator"],
            ["Activation", "evaluator-feasible seeds only; an infeasible seed keeps the plain CV-reducing order"],
          ]} />
        </div>
      </>}
    </Section>
  );
}

/* ------------------------------------------------------------------ V1 */
type V1Row = { v1_rank: number; plain: number; customer: number; from_sortie: number; from_sat: number; to_sortie: number; to_sat: number; new_sortie: boolean;
  anchor: number | null; over_k2: boolean; flagged: boolean; est_df2: number; f1?: number; f2?: number; real_df2?: number; feasible?: boolean };
type V1Out = { label: string; base: Base; n_candidates: number; rows: V1Row[]; evaluated: number; evaluate_top: number; elapsed_s: number; source: string };

export function V1View() {
  const { rid, picker } = useBase("A1-1");
  const q = useApi<V1Out>(`/api/mechanisms/v1/${rid}`);
  const d = q.data;
  const opt = useMemo(() => d && ({
    grid: { left: 64, right: 16, top: 26, bottom: 46 },
    legend: { top: 0, left: 60, textStyle: { fontSize: 12 } },
    tooltip: { trigger: "item", formatter: (p: any) => p.data.tip },
    xAxis: { type: "value", min: 0, max: d.n_candidates, ...axis("plain generation order (start customer × insertion)") },
    yAxis: { type: "value", ...axis("estimated ΔF2 of the move", { nameGap: 48 }), scale: true },
    series: ([["within K2, no flag", (r: V1Row) => !r.over_k2 && !r.flagged, COLORS.proposed, "circle"],
      ["flagged (late / battery)", (r: V1Row) => !r.over_k2 && r.flagged, COLORS.blueDark, "emptyCircle"],
      ["over K2", (r: V1Row) => r.over_k2, FAIL, "triangle"]] as const).map(([name, f, color, symbol]) => ({
      name, type: "scatter", symbol, symbolSize: 6, itemStyle: { color }, data: d.rows.filter(f).map((r) => ({ value: [r.plain, r.est_df2],
        tip: `C${r.customer} → ${r.new_sortie ? "new sortie at" : "sortie at"} S${r.to_sat}; V1 rank ${r.v1_rank}, plain ${r.plain}; est ${fmt(r.est_df2, 4)}` })) })),
  }), [d]);
  const head = (rows: V1Row[]) => rows.slice(0, d?.evaluate_top ?? 12);
  const cols = (rank: "v1_rank" | "plain") => [
    { key: rank, label: rank === "v1_rank" ? "V1 rank" : "Plain", num: true },
    { key: "customer", label: "Move", render: (r: V1Row) => <span className="mono text-[12px] whitespace-nowrap">C{r.customer}: S{r.from_sat} → {r.new_sortie ? `new S${r.to_sat}` : `S${r.to_sat}`}</span> },
    { key: "est_df2", label: "Est. ΔF2", num: true, digits: 4 },
    { key: "real_df2", label: "Real ΔF2", num: true, digits: 4 },
    { key: "feasible", label: "Evaluator", render: (r: V1Row) => r.over_k2 ? <Tag tone="bad">over K2</Tag> : r.feasible === undefined ? "–" : r.feasible ? <Tag tone="ok">feasible</Tag> : <Tag tone="bad">infeasible</Tag> },
  ];
  return (
    <Section title="V1 global F2 order — all depth-1 candidates" tone="sage" aside={picker} sources={d ? [{ path: d.source }] : []}>
      {q.loading && !d && <Loading what="V1 example" />}
      {q.error && <ErrorBox error={q.error} />}
      {d && <>
        <IllustrativeBanner elapsed={d.elapsed_s} extra={<> The first {d.evaluate_top} candidates of each order are evaluated here once each
          to show real F2 changes; V1 itself only orders.</>} />
        <p className="text-[13px] mb-2">The base has <b>{d.n_candidates}</b> depth-1 candidates (every start customer × each of its insertions).
          The plain search generates them customer by customer; V1 sorts the whole level once by
          (over K2, flagged changed sortie, estimated ΔF2 of removal + insertion, plain order) before the first FE is spent.</p>
        {opt && <Chart option={opt} height={270} label="V1: estimated F2 change over the plain order" />}
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6 mt-2">
          <div><h3 className="text-[14px] mb-1 border-l-[3px] border-graphite pl-2">Plain order — first {d.evaluate_top}</h3>
            <DataTable dense rows={head([...d.rows].sort((a, b) => a.plain - b.plain))} cols={cols("plain") as any} /></div>
          <div><h3 className="text-[14px] mb-1 border-l-[3px] border-sage pl-2">V1 order — first {d.evaluate_top}</h3>
            <DataTable dense rows={head(d.rows)} cols={cols("v1_rank") as any} /></div>
        </div>
        <V1vsA2 />
      </>}
    </Section>
  );
}

function V1vsA2() {
  return (
    <div className="mt-4">
      <h3 className="text-[14.5px] mb-1.5">A2 and V1 at a glance</h3>
      <table className="sci">
        <thead><tr><th style={{ width: 170 }}></th><th>A2 — load-aware order (rule B)</th><th>V1 — global F2 order (rule D)</th></tr></thead>
        <tbody>
          <tr><td>What is sorted</td><td>the ~2K insertion places of <b>one</b> ejected customer</td><td><b>all</b> depth-1 candidates of the seed, across start customers</td></tr>
          <tr><td>When</td><td>every time a customer is ejected (each chain step), and the A1 phase order</td><td>once per seed, before the first depth-1 FE; depth-2 continuations follow their parents</td></tr>
          <tr><td>Key</td><td>(over K2, flagged, est. ΔF2 of the insertion, peak load, plain order)</td><td>(over K2, flagged changed sortie, est. ΔF2 of removal + insertion, plain order)</td></tr>
          <tr><td>Over K2</td><td>pruned: not evaluated; repair continuation allowed</td><td>sorted last (still skipped by the search, as in the plain order)</td></tr>
          <tr><td>Candidate set</td><td>unchanged</td><td>unchanged (same set as the plain search)</td></tr>
          <tr><td>Acceptance</td><td colSpan={2}>unchanged: one FE on the evaluator, then Pareto-ES; neither rule accepts on its estimate</td></tr>
        </tbody>
      </table>
    </div>
  );
}

/* ------------------------------------------------------------------ Pareto-ES */
type ESEv = { n: number; phase: string; f1: number; f2: number; feasible: boolean; outcome: string; removed: number; active_size: number; fe_used: number;
  active_before: number[][]; active_after: number[][] };
type ESOut = { label: string; base: Base; target: number; obj_tol: number; feasibility: string; mode: string; fe_cap: number; stop_reason: string;
  fe_used: number; a1_fe: number; events: ESEv[]; active: number[][]; elapsed_s: number; source: string };
const OUT_COLOR: Record<string, string> = { accepted: COLORS.proposed, dominated: COLORS.blue, infeasible: "#c9c7bd", duplicate_objectives: COLORS.original, duplicate_route: COLORS.graphite };

const ES_N: FNode[] = [
  { id: "c", col: 0, row: 0, kind: "io", title: "New candidate", sub: "A1 success or EGECS move" },
  { id: "seen", col: 1, row: 0, kind: "decision", title: "Route seen before", sub: "DSDE pool, earlier candidates" },
  { id: "ev", col: 2, row: 0, tone: "blue", title: "Evaluate (1 FE)", sub: "source evaluator, original windows" },
  { id: "fe", col: 2, row: 1, kind: "decision", title: "Evaluator-feasible", sub: "c1..c4 ≤ 0 + K2 guard" },
  { id: "dup", col: 1, row: 1, kind: "decision", title: "Same (F1, F2) as active", sub: "relative tolerance 1e-9" },
  { id: "dom", col: 0, row: 1, kind: "decision", title: "Dominated by active", sub: "(F1, F2) minimisation" },
  { id: "acc", col: 0, row: 2, tone: "sage", title: "Accept into local set", sub: "remove members it dominates" },
  { id: "t", col: 1, row: 2, kind: "decision", tone: "sage", title: "Local set = 3", sub: "or local FE budget used" },
  { id: "stop", col: 2, row: 2, kind: "io", title: "Stop local search", sub: "final set: DSDE pool + local, re-filtered" },
];
const ES_E: FEdge[] = [
  { from: "c", to: "seen" }, { from: "seen", to: "ev", label: "no" }, { from: "ev", to: "fe" }, { from: "fe", to: "dup", label: "yes" },
  { from: "dup", to: "dom", label: "no" }, { from: "dom", to: "acc", label: "no" }, { from: "acc", to: "t" }, { from: "t", to: "stop", label: "yes" },
];

export function ESView() {
  const { rid, picker } = useBase("A1-1");
  const q = useApi<ESOut>(`/api/mechanisms/es/${rid}`);
  const d = q.data;
  const counts = useMemo(() => d ? d.events.reduce((a, e) => ({ ...a, [e.outcome]: (a[e.outcome] ?? 0) + 1 }), {} as Record<string, number>) : {}, [d]);
  const timeline = useMemo(() => d && ({
    grid: { left: 56, right: 16, top: 30, bottom: 46 },
    legend: { top: 0, left: 50, textStyle: { fontSize: 12 } },
    tooltip: { trigger: "axis" },
    xAxis: { type: "value", min: 0, max: Math.max(d.events.length, 1), ...axis("offered candidate (evaluation order)") },
    yAxis: { type: "value", min: 0, max: d.target + 0.5, interval: 1, ...axis("local active-set size", { nameGap: 34 }) },
    series: [
      { name: "active-set size", type: "line", step: "end", showSymbol: false, lineStyle: { color: COLORS.proposed, width: 2.5 }, itemStyle: { color: COLORS.proposed },
        data: [[0, 0], ...d.events.map((e) => [e.n, e.active_size])],
        markLine: { silent: true, symbol: "none", lineStyle: { color: COLORS.graphite, type: "dashed" }, label: { formatter: `target ${d.target}`, color: COLORS.graphite, position: "insideStartTop" }, data: [{ yAxis: d.target }] } },
      { name: "accepted", type: "scatter", symbolSize: 9, itemStyle: { color: COLORS.proposed, borderColor: "#fff", borderWidth: 1.5 },
        data: d.events.filter((e) => e.outcome === "accepted").map((e) => [e.n, e.active_size]) },
    ],
  }), [d]);
  const space = useMemo(() => d && ({
    grid: { left: 64, right: 16, top: 58, bottom: 46 },
    legend: { top: 0, left: 58, right: 0, textStyle: { fontSize: 12 } },
    tooltip: { trigger: "item", formatter: (p: any) => `${p.seriesName}: F1 ${fmt(p.value[0], 2)}, F2 ${fmt(p.value[1], 4)}` },
    xAxis: { type: "value", scale: true, ...axis("F1") }, yAxis: { type: "value", scale: true, ...axis("F2", { nameGap: 48 }) },
    series: [
      { name: "dominated (feasible)", type: "scatter", symbolSize: 6, itemStyle: { color: COLORS.blue }, data: d.events.filter((e) => e.outcome === "dominated").map((e) => [e.f1, e.f2]) },
      { name: "accepted, later removed", type: "scatter", symbolSize: 9, symbol: "emptyCircle", itemStyle: { color: COLORS.proposed },
        data: d.events.filter((e) => e.outcome === "accepted" && !d.active.some((a) => a[0] === e.f1 && a[1] === e.f2)).map((e) => [e.f1, e.f2]) },
      { name: "local active set at stop", type: "scatter", symbolSize: 12, itemStyle: { color: COLORS.proposed, borderColor: "#fff", borderWidth: 2 }, data: d.active },
      { name: "base (DSDE seed)", type: "scatter", symbol: "diamond", symbolSize: 13, itemStyle: { color: COLORS.original }, data: [[d.base.f1, d.base.f2]] },
    ],
  }), [d]);
  return (
    <Section title="Pareto-ES — how one candidate is judged" tone="sage" aside={picker} sources={d ? [{ path: d.source }] : []}>
      <Flow nodes={ES_N} edges={ES_E} colW={250} nodeW={218} rowH={78} nodeH={56}
        caption="Rules of ParetoEarlyStopper.offer (pareto_es.py). Not shown as arrows: seen route → duplicate_route (no FE); infeasible, duplicate or dominated → rejected, search continues; set < 3 → next candidate." />
      {q.loading && !d && <Loading what="Pareto-ES example" />}
      {q.error && <ErrorBox error={q.error} />}
      {d && <>
        <IllustrativeBanner elapsed={d.elapsed_s} extra={<> Simplified replay of one seed of run_hybrid with the final settings: A1 phase, then EGECS
          with A2 + V1, every candidate offered to a real ParetoEarlyStopper (target {d.target}, {d.feasibility} feasibility, {d.mode} mode). Only the base
          route is registered as known (the real run registers the whole DSDE pool) and the replay stops at {d.fe_cap} FE (one seed's share).</>} />
        <div className="flex flex-wrap gap-x-6 gap-y-1 text-[13px] mb-2">
          <span>Stop reason: <Tag tone={d.stop_reason === "pareto_target" ? "sage" : "warn"}>{d.stop_reason}</Tag></span>
          <span>FE used: <b>{d.fe_used}</b> ({d.a1_fe} in the A1 phase; failed eliminations spend FE without an offer)</span>
          {Object.entries(counts).map(([k, v]) => <span key={k} className="inline-flex items-center gap-1"><span className="inline-block w-3 h-3" style={{ background: OUT_COLOR[k] ?? "#999" }} />{k}: <b>{v}</b></span>)}
        </div>
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
          {timeline && <Chart option={timeline} height={260} label="Local active-set size over the offered candidates" />}
          {space && <Chart option={space} height={260} label="Offered candidates in objective space" />}
        </div>
        <Disclosure title="Accepted candidates step by step" summary={`${counts.accepted ?? 0} accepted, removals and the active set after each`} tone="sage">
          <DataTable dense rows={d.events.filter((e) => e.outcome === "accepted")} cols={[
            { key: "n", label: "Offer #", num: true }, { key: "phase", label: "From" },
            { key: "f1", label: "F1", num: true, digits: 2 }, { key: "f2", label: "F2", num: true, digits: 4 },
            { key: "removed", label: "Removed members", num: true }, { key: "active_size", label: "Set size after", num: true },
            { key: "fe_used", label: "FE so far", num: true },
            { key: "active_after", label: "Active set after (F1, F2)", render: (r) => <span className="mono text-[11.5px]">{r.active_after.map((a: number[]) => `(${fmt(a[0], 2)}, ${fmt(a[1], 4)})`).join(" ")}</span> }]} />
        </Disclosure>
        <Note kind="warn" title="Local set ≠ final Pareto set">Reaching {d.target} members only ends the local search. The final set is rebuilt from the DSDE
          pool and all accepted local candidates under protocol B, so a local member can be equal to or dominated by a DSDE point. The trigger
          does not add {d.target} solutions to the final Pareto set.</Note>
      </>}
    </Section>
  );
}

export type { Src };
