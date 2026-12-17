import { useEffect, useMemo, useRef, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt, NA } from "../lib/format";
import { byVehicle, decodeId, encodeId, events, Ev, Geo, KIND_LABEL, positionsAt, Sol } from "../lib/sim";
import { COLORS } from "../components/Chart";
import { ALL_LAYERS, Layers, Pick, RouteLegend, RouteMap } from "../components/RouteMap";
import { DataTable, ErrorBox, Fact, Grid, KV, Loading, Note, PageHeader, Section, Segmented, Select, Sources, Tabs, Tag } from "../components/ui";
import { CompareTab, DiagnosticsTab, EnergyTab, StructureTab, TimingTab } from "./SimulationViews";

const TABS = [
  { id: "explorer", label: "Solution Explorer" },
  { id: "map", label: "Route Map" },
  { id: "replay", label: "Animation" },
  { id: "energy", label: "Payload & Energy" },
  { id: "timing", label: "Time Windows" },
  { id: "compare", label: "Comparison & A1" },
  { id: "diagnostics", label: "Diagnostics" },
  { id: "structure", label: "Multi-Echelon" },
];
export const OM = "Original DSDE", PM = "Proposed Method";
export const methodColor = (m: string) => (m === OM || m === "orig" ? COLORS.original : COLORS.proposed);
export const GROUP_LABEL: Record<string, string> = {
  A: "A · seeds 1-6, 4 Ca1-2,3 problems", B: "B · seeds 1-8, 4 Ca1-2,3 problems", C: "C · 239 problems, seeds 7-9", I: "Independent · 235 problems, seeds 7-9",
};

export type IndexRow = Row & { solution_id: string; instance: string; seed: number; method: string; set: "verified" | "diagnostic"; role: string; groups: string[] };
export type SimIndex = { solutions: IndexRow[]; counts: Row; default: { instance: string; seed: number; original: string; proposed: string; rule: string };
  k2_id: string; notes: Record<string, string>; sources: Src[] };
export type Detail = { set: "verified" | "diagnostic"; solution: Sol; instance: Geo; common: Row; technical: Row; drone_routes: Row[]; legs: Row[];
  truck_visits: Row[]; row5: Row | null; groups: string[]; sources: Src[] };

export const solUrl = (id?: string | null) => (id ? `/api/ui3/solution/${encodeId(id)}` : null);

export function Simulation({ tab, sub }: { tab?: string; sub?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "explorer";
  const idx = useApi<SimIndex>("/api/ui3/sim-index");
  const sel = decodeId(sub) ?? idx.data?.default.proposed;
  const select = (id: string, t = active) => go("simulation", t, encodeId(id));
  const byId = useMemo(() => new Map((idx.data?.solutions ?? []).map((r) => [r.solution_id, r])), [idx.data]);
  const row = sel ? byId.get(sel) : undefined;
  return (
    <div>
      <PageHeader title="Simulation Lab" scope="D7 simulation data · D8 technical data · D5-verified solutions (K2 addendum)"
        lead="Replay of stored solutions on the real instance coordinates. The replay follows recorded routes and source timelines; it is not a new optimisation or a separate simulation model." />
      <Tabs tabs={TABS} active={active} onChange={(id) => (sel ? select(sel, id) : go("simulation", id))} />
      {idx.loading && <Loading what="solution index" />}
      {idx.error && <ErrorBox error={idx.error} />}
      {idx.data && (sel && !row ? <Note kind="warn" title="Unknown solution id">No stored solution has the id <code>{sel}</code>. <button className="underline" onClick={() => select(idx.data!.default.proposed)}>Open the default example</button>.</Note> : null)}
      {idx.data && row && (
        <>
          {active !== "explorer" && active !== "diagnostics" && active !== "structure" && <SelectedBar idx={idx.data} row={row} select={select} />}
          {active === "explorer" && <Explorer idx={idx.data} sel={row} select={select} />}
          {active === "map" && <MapTab idx={idx.data} row={row} select={select} />}
          {active === "replay" && <ReplayTab row={row} />}
          {active === "energy" && <EnergyTab row={row} />}
          {active === "timing" && <TimingTab row={row} />}
          {active === "compare" && <CompareTab idx={idx.data} row={row} select={select} />}
          {active === "diagnostics" && <DiagnosticsTab select={select} />}
          {active === "structure" && <StructureTab select={select} />}
        </>
      )}
    </div>
  );
}

export function setTag(set: string) {
  return set === "verified" ? <Tag tone="ok">Verified feasible</Tag> : <Tag tone="bad">Diagnostic · not an operation plan</Tag>;
}

/** Same instance and seed, both methods: the run partners of a solution. */
export function partners(idx: SimIndex, row: IndexRow) {
  return idx.solutions.filter((r) => r.instance === row.instance && r.seed === row.seed);
}

/** The same role (min-F1 / min-F2) in the other method; diagnostic min-CV if the other run has no feasible solution; null if no run. */
export function counterpart(idx: SimIndex, row: IndexRow, method: string): IndexRow | null {
  const ps = partners(idx, row).filter((r) => r.method === method);
  if (!ps.length) return null;
  const ver = ps.filter((r) => r.set === "verified");
  if (!ver.length) return ps[0];
  const wantF1 = row.is_min_f1 && !row.is_min_f2;
  return ver.find((r) => (wantF1 ? r.is_min_f1 : r.is_min_f2)) ?? ver[0];
}

function SelectedBar({ idx, row, select }: { idx: SimIndex; row: IndexRow; select: (id: string) => void }) {
  const ps = partners(idx, row);
  return (
    <div className="border border-line bg-panel px-3 py-2 mb-5 flex flex-wrap items-end gap-x-5 gap-y-2 text-[13px]">
      <div>
        <div className="text-[11.5px] text-ink-3">Selected solution</div>
        <div className="font-semibold" style={{ color: methodColor(row.method) }}>{row.method} · {row.instance} · seed {row.seed} · {row.role}</div>
        <div className="text-[11.5px] text-ink-3"><code>{row.solution_id}</code>{row.alias ? ` (${row.alias})` : ""}</div>
      </div>
      <div className="flex gap-2 items-center">{setTag(row.set)}{row.groups.map((g) => <Tag key={g} tone="blue">{g === "I" ? "Independent" : `Group ${g}`}</Tag>)}</div>
      <KVInline items={[["F1", fmt(row.f1, 2)], ["F2", fmt(row.f2, 4)], ["CV", fmt(row.cv, 3)], ["Drone routes", row.drone_routes]]} />
      <Select label="Solutions of this run pair" all={null} value={row.solution_id} onChange={select}
        options={ps.map((r) => ({ value: r.solution_id, label: `${r.method === OM ? "Original" : "Proposed"} · ${r.set === "verified" ? `Pareto ${r.pareto_index}` : "diagnostic"} · ${r.role} · F1 ${fmt(r.f1, 2)} · F2 ${fmt(r.f2, 3)}` }))} />
      <button className="btn" onClick={() => go("simulation", "explorer", encodeId(row.solution_id))}>Change selection</button>
    </div>
  );
}

function KVInline({ items }: { items: [string, any][] }) {
  return <div className="flex gap-4">{items.map(([k, v]) => <div key={k}><div className="text-[11.5px] text-ink-3">{k}</div><div className="tabular-nums font-medium">{v ?? NA}</div></div>)}</div>;
}

// ------------------------------------------------------------------ Solution Explorer
const ROLES = ["min-F1 + min-F2", "min-F1", "min-F2", "other Pareto", "diagnostic"];

function Explorer({ idx, sel, select }: { idx: SimIndex; sel: IndexRow; select: (id: string, t?: string) => void }) {
  const [f, setF] = useState<Record<string, string>>({ set: "verified", group: "", family: "", customers: "", layout: "", instance: "", seed: "", method: "", role: "", q: "" });
  const set = (k: string) => (v: string) => setF((o) => ({ ...o, [k]: v }));
  const all = idx.solutions;
  const match = (r: IndexRow, skip?: string) =>
    (skip === "set" || !f.set || r.set === f.set) && (!f.group || r.groups.includes(f.group)) && (!f.family || r.family === f.family) &&
    (!f.customers || String(r.customers) === f.customers) && (!f.layout || r.layout === f.layout) && (skip === "instance" || !f.instance || r.instance === f.instance) &&
    (!f.seed || String(r.seed) === f.seed) && (!f.method || r.method === f.method) &&
    (!f.role || (f.role === "min-F1" ? !!r.is_min_f1 : f.role === "min-F2" ? !!r.is_min_f2 : r.role === f.role)) &&
    (!f.q || r.solution_id.toLowerCase().includes(f.q.toLowerCase()) || String(r.alias ?? "").toLowerCase().includes(f.q.toLowerCase()));
  const rows = useMemo(() => all.filter((r) => match(r)), [all, f]); // eslint-disable-line react-hooks/exhaustive-deps
  const instOpts = useMemo(() => [...new Set(all.filter((r) => match(r, "instance")).map((r) => r.instance))].sort(), [all, f]); // eslint-disable-line react-hooks/exhaustive-deps
  const uniq = (k: string) => [...new Set(all.map((r) => String(r[k])))].sort((a, b) => (isNaN(+a) ? a.localeCompare(b) : +a - +b));
  const c = idx.counts;
  const run = f.instance && f.seed ? lookup(idx, f.instance, Number(f.seed)) : null;
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value={c.verified} label="verified feasible solutions" scope={`${c.verified_d2} D2 (seeds 7-9) + ${c.verified_stage_d5} Stage D5 (seeds 1-6)`} tone="sage" />
        <Fact value={c.diagnostic} label="diagnostic solutions, kept apart" scope="906 infeasible min-CV + 1 K2-excluded" tone="rose" />
        <Fact value={c.runs} label="runs with a stored solution" scope="B/C shared runs (seeds 7-8) counted once" />
        <Fact value={rows.length} label="solutions match the filters" scope={f.set ? `set: ${f.set}` : "both sets"} tone="blue" />
      </Grid>
      <Section title="Filters" aside={<button className="btn" onClick={() => setF({ set: "verified", group: "", family: "", customers: "", layout: "", instance: "", seed: "", method: "", role: "", q: "" })}>Clear</button>}>
        <div className="flex flex-wrap gap-3 items-end">
          <Select label="Set" value={f.set} onChange={set("set")} all="Both sets" options={[{ value: "verified", label: "Verified (simulation)" }, { value: "diagnostic", label: "Diagnostic only" }]} />
          <Select label="Experiment group" value={f.group} onChange={set("group")} options={Object.entries(GROUP_LABEL).map(([value, label]) => ({ value, label }))} />
          <Select label="Family" value={f.family} onChange={set("family")} options={uniq("family").map((v) => ({ value: v }))} />
          <Select label="Customers" value={f.customers} onChange={set("customers")} options={uniq("customers").map((v) => ({ value: v }))} />
          <Select label="Satellites, drones / sat." value={f.layout} onChange={set("layout")} options={uniq("layout").map((v) => ({ value: v }))} />
          <Select label={`Instance (${instOpts.length})`} value={f.instance} onChange={(v) => setF((o) => ({ ...o, instance: v }))} options={instOpts.map((v) => ({ value: v }))} />
          <Select label="Seed" value={f.seed} onChange={(v) => setF((o) => ({ ...o, seed: v }))} options={uniq("seed").map((v) => ({ value: v }))} />
          <Select label="Method" value={f.method} onChange={set("method")} options={[{ value: OM }, { value: PM }]} />
          <Select label="Solution role" value={f.role} onChange={set("role")} options={ROLES.map((v) => ({ value: v }))} />
          <label className="inline-flex flex-col text-[12px] text-ink-2 gap-0.5"><span className="font-medium">Solution id or alias</span>
            <input value={f.q} onChange={(e) => setF((o) => ({ ...o, q: e.target.value }))} placeholder="e.g. Ca5-3,5,30|s7 or D5-12"
              className="border border-[#cfd3cc] bg-panel text-[13px] px-2 py-1 w-[230px]" /></label>
        </div>
        <p className="text-[12px] text-ink-3 mt-2">{idx.notes.groups}</p>
      </Section>
      {run && <RunLookup run={run} select={select} />}
      <Section title="Solutions" sources={idx.sources}>
        <DataTable rows={rows} pageSize={15} dense exportName="simulation_solutions" rowKey={(r) => r.solution_id}
          rowClass={(r) => (r.solution_id === sel.solution_id ? "sel" : undefined)}
          onRowClick={(r) => select(r.solution_id, r.set === "verified" ? "map" : "diagnostics")}
          caption={<>Click a row to open it ({rows.length} rows). Verified rows open the Route Map; diagnostic rows open in the Diagnostics view. {idx.notes.sets}</>}
          cols={[
            { key: "solution_id", label: "Solution id", render: (r) => <code className="text-[11.5px]">{r.solution_id}</code> },
            { key: "method", label: "Method", render: (r) => <span style={{ color: methodColor(r.method) }} className="font-medium">{r.method === OM ? "Original" : "Proposed"}</span> },
            { key: "set", label: "Set", render: (r) => (r.set === "verified" ? <Tag tone="ok">verified</Tag> : <Tag tone="bad">diagnostic</Tag>) },
            { key: "groups", label: "Groups", render: (r) => r.groups.join(" ") },
            { key: "role", label: "Role" }, { key: "f1", label: "F1", num: true, digits: 2 }, { key: "f2", label: "F2", num: true, digits: 4 },
            { key: "cv", label: "CV", num: true, digits: 2 }, { key: "drone_routes", label: "Drone routes", num: true },
            { key: "truck_sats", label: "Truck satellites", num: true }, { key: "routes_end_ne_start", label: "Start ≠ end", num: true },
            { key: "max_load_kg", label: "Max payload kg", num: true, digits: 1 }, { key: "max_battery_used_ratio", label: "Max battery use (ratio of 550 Wh)", num: true, digits: 3 },
          ]} />
      </Section>
    </div>
  );
}

type Lookup = { instance: string; seed: number; methods: { method: string; state: "feasible" | "diagnostic" | "missing"; rows: IndexRow[] }[] };
function lookup(idx: SimIndex, instance: string, seed: number): Lookup {
  return { instance, seed, methods: [OM, PM].map((m) => {
    const rs = idx.solutions.filter((r) => r.instance === instance && r.seed === seed && r.method === m);
    return { method: m, rows: rs, state: !rs.length ? "missing" : rs.some((r) => r.set === "verified") ? "feasible" : "diagnostic" };
  }) };
}

function RunLookup({ run, select }: { run: Lookup; select: (id: string, t?: string) => void }) {
  return (
    <Section title={`Run pair: ${run.instance}, seed ${run.seed}`}>
      <Grid cols={2}>
        {run.methods.map((m) => (
          <div key={m.method} className="border border-line bg-white p-3 text-[13px]">
            <div className="font-semibold mb-1" style={{ color: methodColor(m.method) }}>{m.method}</div>
            {m.state === "missing" && <p><Tag>N/A</Tag> No run of this method is stored for this instance and seed (seeds 1-6 exist only for the 4 Ca1-2,3 problems).</p>}
            {m.state === "diagnostic" && <p><Tag tone="bad">No feasible solution</Tag> The run has only a diagnostic min-CV solution. <button className="underline" onClick={() => select(m.rows[0].solution_id, "diagnostics")}>Open the diagnostic view</button>.</p>}
            {m.state === "feasible" && <p><Tag tone="ok">{m.rows.filter((r) => r.set === "verified").length} verified solutions</Tag>{" "}
              {m.rows.filter((r) => r.set === "verified").map((r) => <button key={r.solution_id} className="underline mr-2" onClick={() => select(r.solution_id, "map")}>Pareto {r.pareto_index}{r.is_min_f1 ? " (min-F1)" : ""}{r.is_min_f2 ? " (min-F2)" : ""}</button>)}</p>}
          </div>
        ))}
      </Grid>
    </Section>
  );
}

// ------------------------------------------------------------------ Route Map
function LayerToggles({ layers, setLayers }: { layers: Layers; setLayers: (l: Layers) => void }) {
  const items: [keyof Layers, string][] = [["truck", "Truck trip"], ["drones", "Drone sorties"], ["customers", "Customers"], ["satLabels", "Depot / satellite ids"], ["labels", "Customer ids + visit order"]];
  return (
    <div className="flex flex-wrap gap-3 text-[12.5px]">
      {items.map(([k, l]) => <label key={k} className="inline-flex items-center gap-1 cursor-pointer"><input type="checkbox" checked={layers[k]} onChange={(e) => setLayers({ ...layers, [k]: e.target.checked })} />{l}</label>)}
    </div>
  );
}

export function useDetail(id?: string | null) {
  return useApi<Detail>(solUrl(id));
}

function MapTab({ idx, row, select }: { idx: SimIndex; row: IndexRow; select: (id: string) => void }) {
  const [layers, setLayers] = useState<Layers>(ALL_LAYERS);
  const [side, setSide] = useState(false);
  const [focus, setFocus] = useState<string>("");
  const [pick, setPick] = useState<Pick>(null);
  const other = counterpart(idx, row, row.method === OM ? PM : OM);
  const a = useDetail(row.solution_id);
  const b = useDetail(side && other ? other.solution_id : null);
  useEffect(() => { setFocus(""); setPick(null); }, [row.solution_id]);
  const left = row.method === OM ? a : b, right = row.method === OM ? b : a;
  const big = (a.data?.instance.customers_n ?? 0) >= 50;
  return (
    <div>
      <div className="flex flex-wrap gap-x-6 gap-y-2 items-end mb-3">
        <Segmented label="Method" value={row.method} onChange={(m) => { const c = counterpart(idx, row, m); if (c && c.solution_id !== row.solution_id) select(c.solution_id); }}
          options={[{ value: OM, label: "Original" }, { value: PM, label: "Proposed" }]} />
        <Segmented label="View" value={side ? "side" : "single"} onChange={(v) => setSide(v === "side")} options={[{ value: "single", label: "Single" }, { value: "side", label: "Side by side (same scale)" }]} />
        {a.data && <Select label={`Focus one drone route${big ? " (recommended at 50-100 customers)" : ""}`} value={focus} onChange={setFocus} all="All routes"
          options={a.data.solution.drones.map((d) => ({ value: d.id, label: `${d.id}: S${d.start} → ${d.customers.length} customers → S${d.end}` }))} />}
        <LayerToggles layers={layers} setLayers={setLayers} />
      </div>
      {a.loading && <Loading what="route data" />}
      {a.error && <ErrorBox error={a.error} />}
      {a.data && a.data.set === "diagnostic" && <Note kind="warn" title="Diagnostic solution">This solution is not feasible (or was excluded by the D5 K2 addendum). It is drawn for diagnosis only and is not an operation plan.</Note>}
      {a.data && !side && (
        <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_340px] gap-5">
          <div>
            <RouteMap geo={a.data.instance} sol={a.data.solution} color={methodColor(row.method)} layers={layers} focus={focus || null} onPick={setPick} pickId={pick?.id} height={500} />
            <div className="mt-2"><RouteLegend color={methodColor(row.method)} /></div>
            <p className="text-[12px] text-ink-3 mt-1">Coordinates in km (benchmark units / 10). Wheel or +/− to zoom, drag to pan. Unvisited customers are faded. Arrows show the visit order.</p>
          </div>
          <PickPanel d={a.data} pick={pick} onFocus={setFocus} />
        </div>
      )}
      {side && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {[left, right].map((q, i) => {
            const m = i === 0 ? OM : PM;
            if (!other && ((row.method === OM) !== (i === 0))) return <NotAvailableBox key={i} m={m} />;
            return <div key={i}>{q.loading && <Loading what="route data" />}{q.data && (
              <>
                <RouteMap geo={q.data.instance} sol={q.data.solution} color={methodColor(m)} layers={layers} focus={q === a ? focus || null : null}
                  label={`${m === OM ? "Original" : "Proposed"} · ${q.data.set === "verified" ? `Pareto ${q.data.solution.pareto_index}` : "diagnostic"} · F1 ${fmt(q.data.solution.f1, 2)} · F2 ${fmt(q.data.solution.f2, 3)}`} height={440} />
                {q.data.set === "diagnostic" && <p className="text-[12px] text-bad mt-1">Diagnostic: the run has no feasible solution; drawn for diagnosis only.</p>}
              </>)}</div>;
          })}
          <div className="lg:col-span-2"><p className="text-[12px] text-ink-3">Both maps use the same instance coordinates and scale. The other method shows the same role (min-F1 or min-F2) of the same instance and seed.</p></div>
        </div>
      )}
      {a.data && <Sources items={a.data.sources} />}
    </div>
  );
}

function NotAvailableBox({ m }: { m: string }) {
  return <div className="border border-line bg-white p-4 text-[13px]"><div className="font-semibold mb-1" style={{ color: methodColor(m) }}>{m}</div><Tag>N/A</Tag> No run of this method is stored for this instance and seed.</div>;
}

function PickPanel({ d, pick, onFocus }: { d: Detail; pick: Pick; onFocus: (id: string) => void }) {
  const sol = d.solution, geo = d.instance;
  if (!pick) return (
    <div className="text-[13px]">
      <h3 className="text-[14px] mb-2">Solution summary</h3>
      <KV items={[["Trucks", sol.trucks.length], ["Truck satellites (order)", sol.trucks.map((t) => t.satellites.map((s) => `S${s}`).join(" → ")).join("; ")],
        ["Drone routes", sol.drones.length], ["Truck km", fmt(sol.metrics.truck_km, 2)], ["Drone km", fmt(sol.metrics.drone_km, 2)],
        ["Drone energy (msecond) Wh", fmt(sol.metrics.drone_energy_Wh_msecond, 1)], ["Lateness (time_violate) min", fmt(sol.metrics.lateness_time_violate_min, 2)]]} />
      <p className="text-ink-3 text-[12px] mt-2">Click a depot, satellite, customer, truck trip or drone route for its recorded details.</p>
    </div>
  );
  if (pick.kind === "customer") {
    const c = Number(pick.id.slice(1)), i = c - 1;
    const leg = d.legs.find((l) => l.customer === c);
    const dr = sol.drones.find((x) => x.customers.includes(c));
    return <PanelBox title={`Customer ${pick.id}`}>
      <KV items={[["Type", geo.customers.type[i] === "D" ? "delivery" : "pickup"], ["Demand kg", geo.customers.demand_kg[i]], ["Time window min", `[${geo.customers.e_min[i]}, ${geo.customers.l_min[i]}]`],
        ["Service min", geo.customers.service_min[i]], ["Coordinates km", geo.customers.xy[i].join(", ")],
        ["Served by", dr ? `${dr.id} (stop ${dr.customers.indexOf(c) + 1} of ${dr.customers.length})` : "not served in this solution"],
        ["Arrival (time_violate)", leg ? `${fmt(leg.tv_arrival_min, 2)} min${leg.tv_arrival_derived ? " (derived)" : ""}` : NA],
        ["Payload on arrival leg kg", leg ? fmt(leg.load_on_leg_kg, 1) : NA], ["Window margin min", leg ? fmt(leg.tv_window_margin_min, 2) : NA]]} />
      {dr && <button className="btn mt-2" onClick={() => onFocus(dr.id)}>Focus {dr.id}</button>}
    </PanelBox>;
  }
  if (pick.kind === "drone") {
    const r = d.drone_routes.find((x) => x.drone === pick.id), dr = sol.drones.find((x) => x.id === pick.id)!;
    return <PanelBox title={`Drone route ${pick.id}`}>
      <KV items={[["Launch → recovery", `S${dr.start} → S${dr.end}${dr.start !== dr.end ? " (another satellite)" : ""}`], ["Visit order", dr.customers.map((c) => `C${c}${geo.customers.type[c - 1] === "D" ? "ᴰ" : "ᴾ"}`).join(" → ")],
        ["Initial load kg", fmt(dr.initial_load_kg, 1)], ["Max payload kg (K2 = 10)", fmt(dr.max_load_kg, 1)], ["Pickups to recovery satellite kg", fmt(dr.pickup_recovered_kg, 1)],
        ["Distance km", fmt(r?.distance_km, 3)], ["Energy Wh (msecond)", fmt(r?.energy_Wh, 1)], ["Battery used of 550 Wh", r?.battery_used_ratio == null ? "N/A" : `${fmt(100 * r.battery_used_ratio, 1)} %`],
        ["Take-off (time_violate) min", fmt(dr.depart_time_violate, 2)]]} />
      <button className="btn mt-2" onClick={() => onFocus(dr.id)}>Focus this route</button>
    </PanelBox>;
  }
  if (pick.kind === "satellite") {
    const s = Number(pick.id.slice(1));
    const v = d.truck_visits.filter((x) => x.satellite === s);
    const out = sol.drones.filter((x) => x.start === s).map((x) => x.id), inn = sol.drones.filter((x) => x.end === s).map((x) => x.id);
    return <PanelBox title={`Satellite ${pick.id}`}>
      <KV items={[["Truck visit", v.length ? v.map((x) => `visit ${x.visit}: arrives ${fmt(x.arrival_source_min, 2)} min, drops ${fmt(x.drop_kg, 1)} kg`).join("; ") : "not visited by the truck"],
        ["Service (unloading) min", geo.satellite_service_min[s - 1]], ["Drones launched here", out.join(", ") || "none"], ["Drones recovered here", inn.join(", ") || "none"]]} />
      {!v.length && out.length > 0 && <p className="text-[12px] text-ink-2 mt-2">Drones leave an unvisited satellite empty and only collect pickups (DR21; allowed, not a violation).</p>}
    </PanelBox>;
  }
  if (pick.kind === "truck") {
    return <PanelBox title={`Truck ${pick.id}`}>
      <DataTable rows={d.truck_visits} dense cols={[{ key: "visit", label: "Visit", num: true }, { key: "satellite", label: "Sat.", num: true },
        { key: "truck_load_before_kg", label: "Load before", num: true, digits: 1 }, { key: "drop_kg", label: "Drop", num: true, digits: 1 },
        { key: "k1_margin_kg", label: "K1 margin", num: true, digits: 1 }, { key: "arrival_source_min", label: "Arrival min", num: true, digits: 2 }]} />
    </PanelBox>;
  }
  return <PanelBox title={pick.id === "P1" || pick.kind === "depot" ? `Depot ${pick.id.slice(1)}` : pick.id}>
    <p className="text-[13px]">{sol.trucks.some((t) => `P${t.depot}` === pick.id) ? "The truck starts and ends here with all delivery parcels; pickups are not brought back to the depot in the model." : "Not used by the truck of this solution."}</p>
  </PanelBox>;
}

function PanelBox({ title, children }: { title: string; children: React.ReactNode }) {
  return <div className="text-[13px] border-l-4 border-blue pl-3"><h3 className="text-[14px] mb-2">{title}</h3>{children}</div>;
}

// ------------------------------------------------------------------ Animation & Timeline
const SPEEDS = [5, 15, 30, 60];

function ReplayTab({ row }: { row: IndexRow }) {
  const q = useDetail(row.solution_id);
  if (q.loading) return <Loading what="route data" />;
  if (q.error || !q.data) return <ErrorBox error={q.error} />;
  return <Replay key={row.solution_id} d={q.data} color={methodColor(row.method)} />;
}

function Replay({ d, color }: { d: Detail; color: string }) {
  const evs = useMemo(() => events(d.solution), [d]);
  const lanes = useMemo(() => byVehicle(evs), [evs]);
  const tMax = evs.length ? evs[evs.length - 1].t : 0;
  const [t, setT] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(30);
  const [focus, setFocus] = useState("");
  const [layers, setLayers] = useState<Layers>({ ...ALL_LAYERS, customers: true });
  const tRef = useRef(t); tRef.current = t;
  useEffect(() => {
    if (!playing) return;
    let raf = 0, last = performance.now();
    const tick = (now: number) => {
      const nt = Math.min(tMax, tRef.current + ((now - last) / 1000) * speed);
      last = now; setT(nt);
      if (nt >= tMax) { setPlaying(false); return; }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing, speed, tMax]);
  const pos = useMemo(() => positionsAt(d.instance, d.solution, lanes, t), [d, lanes, t]);
  const shown = evs.filter((e) => !focus || e.vehicle === focus || e.vehicle[0] === "T");
  const doneN = shown.filter((e) => e.t <= t + 1e-9).length;
  const next = shown.find((e) => e.t > t + 1e-9);
  const step = (dir: 1 | -1) => {
    setPlaying(false);
    setT((cur) => {
      if (dir === 1) { const n = shown.find((e) => e.t > cur + 1e-9); return n ? n.t : cur; }
      const prev = [...shown].reverse().find((e) => e.t < cur - 1e-9); return prev ? prev.t : 0;
    });
  };
  const recent = shown.slice(Math.max(0, doneN - 9), doneN);
  return (
    <div>
      {d.set === "diagnostic" && <Note kind="warn" title="Diagnostic solution">Replay of an infeasible or excluded solution, for diagnosis only.</Note>}
      <div className="flex flex-wrap items-end gap-x-5 gap-y-2 mb-3">
        <div className="flex gap-1">
          <button className={`btn ${playing ? "on" : ""}`} onClick={() => { if (t >= tMax) setT(0); setPlaying(!playing); }}>{playing ? "Pause" : "Play"}</button>
          <button className="btn" onClick={() => { setPlaying(false); setT(0); }}>Restart</button>
          <button className="btn" onClick={() => step(-1)} aria-label="Previous event">◂ Step</button>
          <button className="btn" onClick={() => step(1)} aria-label="Next event">Step ▸</button>
        </div>
        <Segmented label="Speed (min per s)" value={speed} onChange={setSpeed} options={SPEEDS.map((s) => ({ value: s, label: String(s) }))} />
        <Select label="Focus" value={focus} onChange={setFocus} all="All vehicles" options={d.solution.drones.map((x) => ({ value: x.id, label: `${x.id}: S${x.start} → S${x.end}` }))} />
        <LayerToggles layers={layers} setLayers={setLayers} />
      </div>
      <p className="text-[12.5px] mb-2"><Tag tone="blue">Timeline: time_violate.m</Tag> <span className="text-ink-2">The replay uses only the
        source time_violate events (per-satellite loading queue, θ = 5 min). msecond and Eq. 25 times are shown side by side in Time Windows, not animated:
        their stored data cover drone legs only, not the truck and satellite events, so no complete replay can be built from them. Moves marked <b>Derived</b> have no stored time and are computed from speed.</span></p>
      <div className="flex items-center gap-3 mb-3 text-[13px]">
        <span className="tabular-nums font-semibold w-[118px]">t = {t.toFixed(2)} min</span>
        <input aria-label="Replay time" className="scrub" type="range" min={0} max={tMax} step={0.01} value={t} onChange={(e) => { setPlaying(false); setT(Number(e.target.value)); }} />
        <span className="tabular-nums text-ink-3 w-[90px] text-right">{tMax.toFixed(1)} min</span>
      </div>
      <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,1fr)_360px] gap-5">
        <div>
          <RouteMap geo={d.instance} sol={d.solution} color={color} layers={layers} focus={focus || null} positions={pos} height={480} />
          <div className="mt-2"><RouteLegend color={color} /></div>
        </div>
        <div className="text-[12.5px]">
          <h3 className="text-[14px] mb-1">Event log</h3>
          <ol className="border border-line bg-white divide-y divide-line list-none pl-0">
            {recent.map((e) => <EventLine key={e.i} e={e} />)}
            {next && <li className="px-2 py-1 text-ink-3">next · {next.t.toFixed(2)} min · {next.vehicle} · {KIND_LABEL[next.kind]} {next.node}</li>}
            {!recent.length && <li className="px-2 py-1 text-ink-3">Press Play or Step.</li>}
          </ol>
          <h3 className="text-[14px] mt-3 mb-1">Vehicles at t</h3>
          <table className="sci text-[12px]"><thead><tr><th>Vehicle</th><th>State</th><th className="num">Payload kg</th></tr></thead>
            <tbody>{pos.filter((p) => !focus || p.truck || p.id === focus).slice(0, 14).map((p) => <tr key={p.id}><td>{p.id}</td>
              <td>{p.state === "moving" ? `${p.from} → ${p.to}${p.derived ? " (derived)" : ""}` : p.state === "done" ? `finished at ${p.from ?? ""}`.trim() : `at ${p.from}`}</td>
              <td className="num">{p.load === null ? "–" : fmt(p.load, 1)}</td></tr>)}</tbody></table>
        </div>
      </div>
      <Section title="Vehicle timeline" aside={<span className="text-[12px] text-ink-3">Click to move the replay to that time</span>}>
        <Lanes lanes={lanes} t={t} tMax={tMax} color={color} focus={focus} onSeek={(x) => { setPlaying(false); setT(x); }} />
      </Section>
      <Note kind="info" title="How the replay is built">
        Events are the source <code>time_violate.m</code> timeline stored in D7 (truck arrival at a satellite, satellite ready after unloading, drone loading, take-off, arrival and departure at each customer, landing).
        Two moves are not timed by the source and are marked Derived: the truck's return to the depot (30 km/h) and the drone's flight to the recovery satellite (10 km/h).
        Between two events a vehicle is drawn on the straight line (display interpolation). Pickups stay at the recovery satellite: no satellite → depot transfer and no drone–truck meeting is modelled or shown.
        Times are physical minutes after the truck leaves the depot, not algorithm runtime. The other two timing views (msecond, Eq. 25) are compared in Time Windows &amp; Sync; the replay uses time_violate only.
      </Note>
    </div>
  );
}

function EventLine({ e }: { e: Ev }) {
  return <li className="px-2 py-1 flex gap-2"><span className="tabular-nums text-ink-3 w-[58px] shrink-0">{e.t.toFixed(2)}</span>
    <span className="font-semibold w-[30px] shrink-0">{e.vehicle}</span><span className="flex-1">{KIND_LABEL[e.kind]} <b>{e.node}</b></span>{e.derived && <Tag tone="warn">Derived</Tag>}</li>;
}

function Lanes({ lanes, t, tMax, color, focus, onSeek }: { lanes: Record<string, Ev[]>; t: number; tMax: number; color: string; focus: string; onSeek: (t: number) => void }) {
  const ids = Object.keys(lanes).sort((a, b) => (a[0] === b[0] ? Number(a.slice(1)) - Number(b.slice(1)) : a[0] === "T" ? -1 : 1));
  const W = 1000, L = 44, R = 10, rowH = 16, H = ids.length * rowH + 26;
  const X = (x: number) => L + (x / (tMax || 1)) * (W - L - R);
  const ticks = Array.from({ length: 11 }, (_, i) => (tMax / 10) * i);
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full bg-white border border-line cursor-crosshair" role="img" aria-label="Vehicle timeline"
      onClick={(e) => { const r = e.currentTarget.getBoundingClientRect(); const x = ((e.clientX - r.left) / r.width) * W; onSeek(Math.max(0, Math.min(tMax, ((x - L) / (W - L - R)) * tMax))); }}>
      {ticks.map((x, i) => <g key={i}><line x1={X(x)} x2={X(x)} y1={4} y2={H - 18} stroke="#ecebe4" /><text x={X(x)} y={H - 5} fontSize={10} textAnchor="middle" fill="#636a66">{x.toFixed(0)}</text></g>)}
      {ids.map((id, r) => {
        const ev = lanes[id], y = 6 + r * rowH, dim = focus && id !== focus && id[0] !== "T";
        const c = id[0] === "T" ? "#303634" : color;
        return <g key={id} opacity={dim ? 0.2 : 1}>
          <text x={L - 5} y={y + 10} fontSize={10} textAnchor="end" fill="#474e4a">{id}</text>
          {ev.slice(0, -1).map((e, k) => {
            const n = ev[k + 1], moving = e.node !== n.node;
            return <rect key={k} x={X(e.t)} y={y + (moving ? 2 : 4)} width={Math.max(0.5, X(n.t) - X(e.t))} height={moving ? 10 : 6}
              fill={moving ? c : "#d9e4ec"} opacity={n.derived ? 0.45 : moving ? 0.85 : 1}><title>{`${id} ${e.node} → ${n.node} ${e.t.toFixed(1)}–${n.t.toFixed(1)} min${n.derived ? " (derived)" : ""}`}</title></rect>;
          })}
        </g>;
      })}
      <line x1={X(t)} x2={X(t)} y1={2} y2={H - 16} stroke="#9b2c2c" strokeWidth={1.5} />
      <text x={W - R} y={H - 5} fontSize={10} textAnchor="end" fill="#636a66">min</text>
    </svg>
  );
}
