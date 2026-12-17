import { useEffect, useMemo, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt, NA } from "../lib/format";
import { Geo, Sol } from "../lib/sim";
import { Chart, COLORS, axis } from "../components/Chart";
import { Eq } from "../components/Math";
import { ALL_LAYERS, RouteMap } from "../components/RouteMap";
import { DataTable, Disclosure, ErrorBox, Fact, Grid, KV, Loading, Note, Section, Segmented, Select, Tag } from "../components/ui";
import { Detail, IndexRow, methodColor, OM, PM, setTag, SimIndex, useDetail } from "./Simulation";

const K2 = 10, BATT = 550, K1 = 100;

// ------------------------------------------------------------------ Payload, Battery & Energy
export function EnergyTab({ row }: { row: IndexRow }) {
  const q = useDetail(row.solution_id);
  const [drone, setDrone] = useState("");
  useEffect(() => setDrone(""), [row.solution_id]);
  if (q.loading) return <Loading what="technical data" />;
  if (q.error || !q.data) return <ErrorBox error={q.error} />;
  const d = q.data, color = methodColor(row.method);
  const dr = drone || d.drone_routes[0]?.drone;
  const legs = d.legs.filter((l) => l.drone === dr);
  const route = d.drone_routes.find((r) => r.drone === dr);
  const t = d.technical;
  return (
    <div>
      {d.set === "diagnostic" && <Note kind="warn" title="Diagnostic solution">Limits may be exceeded here; values are shown for diagnosis.</Note>}
      <Grid cols={4} className="mb-6">
        <Fact value={`${fmt(t.max_load_kg, 1)} kg`} label="largest drone payload" scope={`K2 = ${K2} kg; min margin ${fmt(t.min_k2_margin_kg, 1)} kg`} tone="sage" />
        <Fact value={`${fmt(100 * t.max_battery_used_ratio, 1)} %`} label="largest battery use of one route" scope={`of ${BATT} Wh; min margin ${fmt(t.min_battery_margin_Wh, 1)} Wh`} tone="blue" />
        <Fact value={`${fmt(t.drone_Wh, 0)} Wh`} label="drone energy, all routes (msecond)" scope={`flight ${fmt(t.flight_Wh, 0)} + hover ${fmt(t.hover_Wh, 0)} Wh`} />
        <Fact value={`${fmt(t.truck_delivery_kg, 1)} kg`} label="truck delivery load" scope={`K1 = ${K1} kg; truck ${fmt(t.truck_km, 2)} km`} tone="rose" />
      </Grid>
      <Section title="Drone routes" sources={d.sources.slice(1, 3)}>
        <DataTable rows={d.drone_routes.map((r: any) => ({ ...r, battery_used_pct: r.battery_used_ratio == null ? null : 100 * r.battery_used_ratio }))} dense exportName={`drone_routes_${row.solution_id}`} rowClass={(r) => (r.drone === dr ? "sel" : undefined)} onRowClick={(r) => setDrone(r.drone)}
          caption="Click a route for its legs. Energy uses the msecond.m timeline (the one in F2). No charging or battery swap exists in the model: each route starts with a full 550 Wh battery."
          cols={[{ key: "drone", label: "Route" }, { key: "start", label: "Start sat.", num: true }, { key: "end", label: "End sat.", num: true },
            { key: "deliveries", label: "Deliv.", num: true }, { key: "pickups", label: "Pick.", num: true }, { key: "initial_load_kg", label: "Initial load kg", num: true, digits: 1 },
            { key: "max_load_kg", label: "Max payload kg", num: true, digits: 1 }, { key: "k2_margin_kg", label: "K2 margin kg", num: true, digits: 1 },
            { key: "distance_km", label: "km", num: true, digits: 2 }, { key: "flight_Wh", label: "Flight Wh", num: true, digits: 1 }, { key: "hover_Wh", label: "Hover Wh", num: true, digits: 1 },
            { key: "energy_Wh", label: "Energy Wh", num: true, digits: 1 }, { key: "battery_used_pct", label: "Battery used %", num: true, digits: 1 },
            { key: "battery_margin_Wh", label: "Margin Wh", num: true, digits: 1 }]} />
      </Section>
      {route && (
        <Section title={`Route ${dr}: S${route.start} → ${legs.length - 1} customers → S${route.end}`} tone="sage">
          <Grid cols={3}>
            <div><h4 className="text-[12.5px] font-semibold text-graphite mb-1">Payload on each leg (kg; K2 = 10 kg, self-weight not included)</h4><Chart label={`Payload per leg of ${dr}`} height={250} option={{
              grid: { left: 48, right: 14, top: 24, bottom: 46 }, tooltip: { trigger: "axis" },
              xAxis: { type: "category", data: legs.map((l) => `${l.from}→${l.to}`), axisLabel: { rotate: 35, fontSize: 10 } },
              yAxis: axis("payload kg", { max: 12 }),
              series: [{ type: "bar", name: "payload on leg", data: legs.map((l) => l.load_on_leg_kg), itemStyle: { color }, barMaxWidth: 26,
                markLine: { symbol: "none", lineStyle: { color: "#9b2c2c", type: "dashed" }, label: { formatter: "K2 = 10 kg", color: "#9b2c2c", position: "insideEndTop" }, data: [{ yAxis: K2 }] } }],
            }} /></div>
            <div><h4 className="text-[12.5px] font-semibold text-graphite mb-1">Power on each leg (W, load-dependent)</h4><Chart label={`Power per leg of ${dr}`} height={250} option={{
              grid: { left: 52, right: 14, top: 24, bottom: 46 }, tooltip: { trigger: "axis" },
              xAxis: { type: "category", data: legs.map((l) => `${l.from}→${l.to}`), axisLabel: { rotate: 35, fontSize: 10 } },
              yAxis: axis("power W"),
              series: [{ type: "bar", name: "power", data: legs.map((l) => l.power_W), itemStyle: { color: COLORS.blueDark }, barMaxWidth: 26 }],
            }} /></div>
            <div><h4 className="text-[12.5px] font-semibold text-graphite mb-1">Cumulative energy (Wh) against the 550 Wh battery</h4><Chart label={`Cumulative energy of ${dr}`} height={250} option={{
              grid: { left: 52, right: 14, top: 24, bottom: 46 }, tooltip: { trigger: "axis" },
              xAxis: { type: "category", data: ["take-off", ...legs.map((l) => l.to)], axisLabel: { fontSize: 10 } },
              yAxis: axis("Wh", { max: BATT }),
              series: [{ type: "line", name: "cumulative energy", data: [0, ...legs.map((l) => l.ms_cum_Wh)], itemStyle: { color }, lineStyle: { width: 2 }, symbolSize: 7,
                markLine: { symbol: "none", lineStyle: { color: "#9b2c2c", type: "dashed" }, label: { formatter: "battery 550 Wh", color: "#9b2c2c", position: "insideEndTop" }, data: [{ yAxis: BATT }] } }],
            }} /></div>
          </Grid>
          <DataTable caption="Payload = parcels on the leg (5 kg self-weight excluded). Cum. Wh = energy used since take-off (msecond.m); Left Wh = 550 − Cum. Wh; SoC % = 100 × Left Wh / 550." rows={legs.map((l: any) => ({ ...l, soc_pct: l.battery_left_ratio == null ? null : 100 * l.battery_left_ratio }))} dense exportName={`drone_legs_${row.solution_id}_${dr}`} cols={[
            { key: "leg", label: "Leg", num: true }, { key: "from", label: "From" }, { key: "to", label: "To" }, { key: "to_type", label: "Type" },
            { key: "demand_kg", label: "Demand", num: true, digits: 1 }, { key: "load_on_leg_kg", label: "Payload kg", num: true, digits: 1 },
            { key: "load_after_customer_kg", label: "After kg", num: true, digits: 1 }, { key: "distance_km", label: "km", num: true, digits: 3 },
            { key: "power_W", label: "Power W", num: true, digits: 1 }, { key: "ms_flight_Wh", label: "Flight Wh", num: true, digits: 2 }, { key: "ms_hover_Wh", label: "Hover Wh", num: true, digits: 2 },
            { key: "ms_cum_Wh", label: "Cum. Wh", num: true, digits: 1 }, { key: "battery_left_Wh", label: "Left Wh", num: true, digits: 1 },
            { key: "soc_pct", label: "SoC %", num: true, digits: 1 }]} />
          <Disclosure title="Power and energy formulas" summary="Eq. 37 with the drone self-weight W = 5 kg added to the payload; msecond.m">
            <Eq t={"P^u_{ij} = (W + y^u_{ij})^{3/2}\\sqrt{\\frac{g^3}{2\\rho\\zeta n}},\\qquad W = 5\\ \\text{kg (self-weight, not payload)}"} n="37" />
            <Eq t={"E_{\\text{route}} = \\sum_{\\text{legs}} P\\,\\frac{d}{f_u} + \\sum_{\\text{customers}} P_{\\text{hover}}\\,\\delta_{\\text{hover}},\\qquad \\text{SoC} = 100\\,\\% \\times \\big(1 - E_{\\text{cum}}/550\\ \\text{Wh}\\big)"} />
            <p className="text-[12.5px] text-ink-2">Values are read from D8 <code>drone_legs.csv.gz</code> (msecond.m energy, drone speed 10 km/h). The payload limit K2 = 10 kg applies to the parcels only; the 5 kg self-weight enters the power term. The return leg to the recovery satellite is included.</p>
          </Disclosure>
        </Section>
      )}
      <Section title="Truck (first echelon)" sources={[d.sources[3]]}>
        <DataTable rows={d.truck_visits} dense cols={[{ key: "truck", label: "Truck" }, { key: "visit", label: "Visit", num: true }, { key: "satellite", label: "Satellite", num: true },
          { key: "truck_load_before_kg", label: "Load before kg", num: true, digits: 1 }, { key: "drop_kg", label: "Drop kg", num: true, digits: 1 }, { key: "truck_load_after_kg", label: "Load after kg", num: true, digits: 1 },
          { key: "k1_margin_kg", label: "K1 margin kg", num: true, digits: 1 }, { key: "arrival_source_min", label: "Arrival min", num: true, digits: 2 }, { key: "drones_from_satellite", label: "Drones launched", num: true }]} />
        <KV items={[["Truck distance km", fmt(t.truck_km, 3)], ["Truck cost (0.1286 per km)", fmt(t.truck_cost, 4)], ["Flight cost (0.001 per Wh)", fmt(t.flight_cost, 4)], ["Hover cost", fmt(t.hover_cost, 4)],
          ["F2 = sum of the three", `${fmt(t.f2_components_sum, 4)} (stored F2 ${fmt(t.f2, 4)})`]]} />
        <p className="text-[12px] text-ink-3 mt-1">The truck carries only delivery parcels (insert_sat.m); pickups end at the drone's recovery satellite.</p>
      </Section>
    </div>
  );
}

// ------------------------------------------------------------------ Time Windows & Sync
const VIEWS = [
  { value: "tv", label: "time_violate.m (default)" },
  { value: "ms", label: "msecond.m" },
  { value: "eq25", label: "Eq. 25 (paper model)" },
];
const VIEW_NOTE: Record<string, string> = {
  tv: "Source timeline used by the evaluator for c4 lateness and by the replay. Default view.",
  ms: "Source timeline used for drone energy and F2 (hover while waiting for the window).",
  eq25: "Paper synchronisation rule: take-off after truck arrival + satellite service + θ per delivery parcel.",
};

export function TimingTab({ row }: { row: IndexRow }) {
  const q = useDetail(row.solution_id);
  const [view, setView] = useState("tv");
  if (q.loading) return <Loading what="timing data" />;
  if (q.error || !q.data) return <ErrorBox error={q.error} />;
  const d = q.data;
  const diff = d.drone_routes.filter((r) => Math.abs(r.tv_minus_ms_depart_min ?? 0) > 1e-6 || Math.abs(r.eq25_minus_tv_depart_min ?? 0) > 1e-6);
  return (
    <div>
      <div className="flex flex-wrap gap-5 items-end mb-3">
        <Segmented label="Timing view" value={view} onChange={setView} options={VIEWS} />
        <span className="text-[12.5px] text-ink-2 max-w-[560px]">{VIEW_NOTE[view]}</span>
      </div>
      <Section title="Customer service against time windows" sources={[d.sources[1]]}>
        <Gantt d={d} view={view} color={methodColor(row.method)} />
      </Section>
      <Section title="Take-off times in the three views">
        <p className="text-[12.5px] text-ink-2 mb-2">{diff.length} of {d.drone_routes.length} routes of this solution have different take-off times between the views. Over all feasible solutions: time_violate vs msecond differ in 1061 routes (max 17.37 min), Eq. 25 vs time_violate in 621.</p>
        <DataTable rows={d.drone_routes.map((r: any) => ({ ...r, battery_used_pct: r.battery_used_ratio == null ? null : 100 * r.battery_used_ratio }))} dense exportName={`timing_${row.solution_id}`} cols={[{ key: "drone", label: "Route" }, { key: "start", label: "Sat.", num: true },
          { key: "tv_loaded_min", label: "Loaded (tv)", num: true, digits: 2 }, { key: "tv_depart_min", label: "Take-off tv", num: true, digits: 2 },
          { key: "ms_depart_min", label: "Take-off msecond", num: true, digits: 2 }, { key: "eq25_depart_min", label: "Take-off Eq. 25", num: true, digits: 2 },
          { key: "tv_minus_ms_depart_min", label: "tv − ms", num: true, digits: 2 }, { key: "eq25_minus_tv_depart_min", label: "Eq.25 − tv", num: true, digits: 2 },
          { key: "ms_hover_min", label: "Hover min (ms)", num: true, digits: 2 }]} />
      </Section>
      <Section title="Truck arrival and the row-5 reading">
        <DataTable rows={d.truck_visits} dense cols={[{ key: "visit", label: "Visit", num: true }, { key: "satellite", label: "Satellite", num: true },
          { key: "arrival_source_min", label: "Arrival, source", num: true, digits: 3 }, { key: "arrival_satellite_row_min", label: "Arrival, satellite row", num: true, digits: 3 },
          { key: "row5_shift_min", label: "Shift min", num: true, digits: 3 }, { key: "ready_source_min", label: "Satellite ready", num: true, digits: 2 }, { key: "first_tv_depart_min", label: "First take-off", num: true, digits: 2 }]} />
        <p className="text-[12.5px] text-ink-2 mt-2">The source reads the truck travel time from row 5 of T1 (DR05, source behaviour preserved, not silently corrected). It matters only for a second satellite visit: in the 105 two-satellite truck routes the shift is 1.26–5.54 min and c4 stays 0 in both readings for the 8 feasible ones.{" "}
          <button className="underline" onClick={() => go("validation", "papercode")}>See the discrepancy register</button>.</p>
      </Section>
      <Note kind="info" title="Physical time">All times are minutes of the operation after the truck leaves the depot. They are not algorithm runtime.</Note>
    </div>
  );
}

function Gantt({ d, view, color }: { d: Detail; view: string; color: string }) {
  const rows = d.solution.drones;
  const legs = d.legs;
  const get = (l: Row) => view === "tv" ? { a: l.tv_arrival_min, h: Math.max(0, (l.tv_leave_min ?? l.tv_arrival_min) - l.tv_arrival_min) }
    : view === "ms" ? { a: l.ms_arrival_min, h: l.ms_hover_min ?? 0 } : { a: l.eq25_arrival_min, h: l.eq25_hover_min ?? 0 };
  const dep = (r: Row) => view === "tv" ? r.depart_time_violate : view === "ms" ? r.depart_msecond : r.depart_model_eq25;
  const geo = d.instance;
  const all = legs.flatMap((l) => [get(l).a + get(l).h, l.l_min ?? 0]).filter((x) => x != null);
  const tMax = Math.max(10, ...all) * 1.02;
  const W = 1000, L = 46, R = 12, rowH = 22, H = rows.length * rowH + 30;
  const X = (x: number) => L + (x / tMax) * (W - L - R);
  const ticks = Array.from({ length: 11 }, (_, i) => (tMax / 10) * i);
  return (
    <div className="overflow-x-auto">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[760px] bg-white border border-line" role="img" aria-label="Time-window Gantt chart">
        {ticks.map((x, i) => <g key={i}><line x1={X(x)} x2={X(x)} y1={4} y2={H - 20} stroke="#ecebe4" /><text x={X(x)} y={H - 6} fontSize={10} textAnchor="middle" fill="#636a66">{x.toFixed(0)}</text></g>)}
        {rows.map((r, k) => {
          const y = 6 + k * rowH, ls = legs.filter((l) => l.drone === r.id);
          const t0 = dep(r), last = ls[ls.length - 1];
          return <g key={r.id}>
            <text x={L - 5} y={y + 13} fontSize={10.5} textAnchor="end" fill="#474e4a">{r.id}</text>
            {last && t0 != null && <line x1={X(t0)} x2={X(get(last).a)} y1={y + 9} y2={y + 9} stroke={color} strokeWidth={1.2} opacity={0.5} />}
            {ls.filter((l) => l.customer != null).map((l) => {
              const g = get(l), late = g.a > (l.l_min ?? Infinity) + 1e-6, pick = geo.customers.type[l.customer - 1] === "P";
              return <g key={l.leg}>
                <rect x={X(l.e_min)} y={y + 2} width={Math.max(1, X(l.l_min) - X(l.e_min))} height={14} fill={pick ? "#f4e6ec" : "#e6eff5"} stroke={pick ? "#ba6d8b" : "#a8c7db"} strokeWidth={0.8}>
                  <title>{`C${l.customer} window [${l.e_min}, ${l.l_min}]`}</title></rect>
                {g.h > 0 && <rect x={X(g.a)} y={y + 6} width={Math.max(1, X(g.a + g.h) - X(g.a))} height={6} fill="#c9ccc6"><title>{`wait/hover ${g.h.toFixed(2)} min`}</title></rect>}
                <circle cx={X(g.a)} cy={y + 9} r={3.6} fill={late ? "#9b2c2c" : color} stroke="#fff" strokeWidth={0.8}>
                  <title>{`${r.id} C${l.customer} arrival ${g.a?.toFixed(2)} min${view === "tv" && l.tv_arrival_derived ? " (derived)" : ""}${late ? " LATE" : ""}`}</title></circle>
              </g>;
            })}
            {t0 != null && <path d={`M${X(t0)},${y + 3} L${X(t0) + 5},${y + 9} L${X(t0)},${y + 15} Z`} fill="#303634"><title>{`take-off ${t0.toFixed(2)} min`}</title></path>}
          </g>;
        })}
        <text x={W - R} y={H - 6} fontSize={10} textAnchor="end" fill="#636a66">min</text>
      </svg>
      <div className="flex flex-wrap gap-4 text-[12px] text-ink-2 mt-1">
        <span>▶ take-off</span><span className="inline-flex items-center gap-1"><svg width="12" height="12"><circle cx="6" cy="6" r="4" fill={color} /></svg>arrival</span>
        <span className="inline-flex items-center gap-1"><svg width="18" height="10"><rect width="18" height="10" fill="#e6eff5" stroke="#a8c7db" /></svg>delivery window</span>
        <span className="inline-flex items-center gap-1"><svg width="18" height="10"><rect width="18" height="10" fill="#f4e6ec" stroke="#ba6d8b" /></svg>pickup window</span>
        <span className="inline-flex items-center gap-1"><svg width="18" height="10"><rect y="2" width="18" height="6" fill="#c9ccc6" /></svg>{view === "tv" ? "service / wait" : "hover / wait"}</span>
        <span className="inline-flex items-center gap-1"><svg width="12" height="12"><circle cx="6" cy="6" r="4" fill="#9b2c2c" /></svg>after the window end</span>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ Route Comparison & A1
type A1Row = Row & { a1_id: string };
type A1Ex = { id: string; instance: string; seed: number; eliminated: { sat: number; customers: number[] }; before: Sortie[]; after: Sortie[];
  technical: Row; geometry: Geo; note: string; sources: Src[]; after_in_final_pareto: boolean };
type Sortie = { sat: number; customers: number[]; end: number };

export function CompareTab({ idx, row, select }: { idx: SimIndex; row: IndexRow; select: (id: string) => void }) {
  const [role, setRole] = useState<"min-F1" | "min-F2">("min-F2");
  const ps = idx.solutions.filter((r) => r.instance === row.instance && r.seed === row.seed);
  const pickRole = (m: string) => {
    const v = ps.filter((r) => r.method === m && r.set === "verified");
    if (!v.length) return ps.find((r) => r.method === m) ?? null;
    return v.find((r) => (role === "min-F1" ? r.is_min_f1 : r.is_min_f2)) ?? null;
  };
  const o = pickRole(OM), p = pickRole(PM);
  const metrics: [string, string, number][] = [["F1 fixed activation cost (Eq. 1)", "f1", 2], ["F2 operational cost (Eq. 2, code scale)", "f2", 4], ["Drone routes (sorties)", "drone_routes", 0], ["Trucks", "trucks", 0],
    ["Truck satellites", "truck_sats", 0], ["Truck km", "truck_km", 3], ["Drone km", "drone_km", 2], ["Drone energy Wh", "drone_energy_Wh_msecond", 1],
    ["Flight Wh", "flight_Wh", 1], ["Hover Wh", "hover_Wh", 1], ["Max battery use %", "max_battery_used_pct", 1], ["Max payload kg", "max_load_kg", 1]];
  const val = (r: IndexRow | null, k: string) => (r == null ? null : k === "max_battery_used_pct" ? (r.max_battery_used_ratio == null ? null : 100 * r.max_battery_used_ratio) : r[k]);
  const table = metrics.map(([label, k, dg]) => ({ metric: label, original: val(o, k), proposed: val(p, k), diff: o && p && o.set === "verified" && p.set === "verified" ? (val(p, k) as number) - (val(o, k) as number) : null, dg }));
  const od = useDetail(o?.solution_id), pd = useDetail(p?.solution_id);
  return (
    <div>
      <Section title={`Same instance and seed: ${row.instance}, seed ${row.seed}`} aside={<Segmented label="Solution" value={role} onChange={setRole} options={[{ value: "min-F1", label: "min-F1" }, { value: "min-F2", label: "min-F2" }]} />}>
        <div className="grid grid-cols-1 xl:grid-cols-[380px_minmax(0,1fr)] gap-5 items-start">
          <div>
            <table className="sci text-[12.5px]"><thead><tr><th>Metric</th><th className="num">Original</th><th className="num">Proposed</th><th className="num">P − O</th></tr></thead>
              <tbody>{table.map((r) => <tr key={r.metric}><td>{r.metric}</td><td className="num">{o?.set === "verified" ? fmt(r.original, r.dg) : NA}</td>
                <td className="num">{p?.set === "verified" ? fmt(r.proposed, r.dg) : NA}</td><td className="num">{r.diff == null ? NA : fmt(r.diff, r.dg)}</td></tr>)}</tbody></table>
            <p className="text-[12px] text-ink-3 mt-1">min-F1 and min-F2 are separate solutions of each Pareto front; they are not mixed. N/A = the method has no feasible solution in this run.</p>
            <div className="flex gap-2 mt-2">{o && <button className="btn" onClick={() => select(o.solution_id)}>Select Original</button>}{p && <button className="btn" onClick={() => select(p.solution_id)}>Select Proposed</button>}</div>
          </div>
          <div className="grid grid-cols-1 2xl:grid-cols-2 gap-3">
            {[[o, od, OM], [p, pd, PM]].map(([r, q, m]: any) => (
              <div key={m}>{!r ? <div className="border border-line bg-white p-3 text-[13px]"><Tag>N/A</Tag> No run.</div>
                : r.set !== "verified" ? <div className="border border-line bg-white p-3 text-[13px]">{setTag(r.set)} {m} has no feasible solution in this run.</div>
                : q.data ? <RouteMap geo={q.data.instance} sol={q.data.solution} color={methodColor(m)} height={360} label={`${m === OM ? "Original" : "Proposed"} · ${role}`} /> : <Loading what="routes" />}</div>
            ))}
          </div>
        </div>
      </Section>
      <A1Section />
    </div>
  );
}

function A1Section() {
  const q = useApi<{ rows: A1Row[]; note: string; sources: Src[] }>("/api/ui3/a1");
  const [id, setId] = useState("A1-1");
  const ex = useApi<A1Ex>(`/api/ui3/a1/${id}`);
  if (!q.data) return q.error ? <ErrorBox error={q.error} /> : <Loading what="A1 records" />;
  const t = ex.data?.technical;
  return (
    <Section title="A1 route elimination: the 12 verifiable before / after operations" tone="sage" sources={q.data.sources}>
      <Note kind="limit" title="Scope">{q.data.note} The 104 successful A1 eliminations of D2 have no stored histories and are not shown as maps. <button className="underline" onClick={() => go("proposed", "mechanisms", "A1")}>Open the UI-1 A1 demonstration</button>.</Note>
      <DataTable rows={q.data.rows} dense exportName="a1_operations" rowClass={(r) => (r.a1_id === id ? "sel" : undefined)} onRowClick={(r) => setId(r.a1_id)} cols={[
        { key: "a1_id", label: "Operation" }, { key: "instance", label: "Instance", render: (r) => <span className="whitespace-nowrap">{r.instance}</span> }, { key: "seed", label: "Seed", num: true },
        { key: "eliminated_start_sat", label: "Removed route sat.", num: true }, { key: "eliminated_customers", label: "Redistributed customers" },
        { key: "receiving_routes_after", label: "Receiving routes" },
        { key: "f1", label: "F1 before → after", render: (r) => `${fmt(r.f1_before, 2)} → ${fmt(r.f1_after, 2)}` },
        { key: "f2", label: "F2 before → after", render: (r) => `${fmt(r.f2_before, 4)} → ${fmt(r.f2_after, 4)}` },
        { key: "energy", label: "Energy Wh before → after", render: (r) => `${fmt(r.drone_Wh_before, 0)} → ${fmt(r.drone_Wh_after, 0)}` },
        { key: "all_checks_after", label: "Feasible after", render: (r) => (r.all_checks_after ? <Tag tone="ok">PASS</Tag> : <Tag tone="bad">FAIL</Tag>) }]} />
      {ex.data && t && (
        <div className="mt-4">
          <Grid cols={4} className="mb-3">
            <Fact value={`${fmt(t.f1_before, 2)} → ${fmt(t.f1_after, 2)}`} label="F1" tone="sage" />
            <Fact value={`${fmt(t.f2_before, 4)} → ${fmt(t.f2_after, 4)}`} label="F2" tone="rose" />
            <Fact value={`${t.drone_routes_before} → ${t.drone_routes_after}`} label="drone routes" />
            <Fact value={`${fmt(t.drone_Wh_before, 0)} → ${fmt(t.drone_Wh_after, 0)} Wh`} label="drone energy" scope={`hover ${fmt(t.hover_Wh_before, 0)} → ${fmt(t.hover_Wh_after, 0)} Wh`} tone="blue" />
          </Grid>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <A1Map ex={ex.data} which="before" />
            <A1Map ex={ex.data} which="after" />
          </div>
          <p className="text-[12px] text-ink-3 mt-1">{ex.data.note} Only drone sorties are drawn (the truck trip is unchanged: {fmt(t.truck_km_before, 3)} → {fmt(t.truck_km_after, 3)} km). {t.tradeoff_f1_down_f2_or_energy_up ? "This operation lowers F1 while F2 or energy rises (trade-off)." : ""}</p>
        </div>
      )}
    </Section>
  );
}

function A1Map({ ex, which }: { ex: A1Ex; which: "before" | "after" }) {
  const ss = ex[which];
  const elim = ex.eliminated.customers.join(",");
  const sol: Sol = { id: `${ex.id} ${which}`, trucks: [], drones: ss.map((s, i) => ({ id: `R${i + 1}`, start: s.sat, customers: s.customers, end: s.end, leg_load_kg: [] })) } as Sol;
  const focus = which === "before" ? sol.drones.find((d) => d.customers.join(",") === elim)?.id : undefined;
  const geo = ex.geometry;
  return <div>
    <RouteMap geo={geo} sol={sol} color={which === "before" ? COLORS.blueDark : COLORS.proposed} height={380} layers={{ ...ALL_LAYERS, truck: false }} focus={null} pickId={focus}
      label={which === "before" ? `Before: ${ss.length} sorties (removed route bold)` : `After: ${ss.length} sorties`} />
  </div>;
}

// ------------------------------------------------------------------ Diagnostics
export function DiagnosticsTab({ select }: { select: (id: string, t?: string) => void }) {
  const q = useApi<{ rows: Row[]; violations: Row[]; d5_discrepancies: Row[]; k2_id: string; evaluator_note: string; sources: Src[] }>("/api/ui3/diagnostics");
  const [m, setM] = useState(""), [n, setN] = useState(""), [chk, setChk] = useState("");
  const rows = useMemo(() => (q.data?.rows ?? []).filter((r) => (!m || r.method === m) && (!n || String(r.customers_n) === n) && (!chk || String(r.checks_failed ?? "").includes(chk))), [q.data, m, n, chk]);
  if (!q.data) return q.error ? <ErrorBox error={q.error} /> : <Loading what="diagnostics" />;
  const k2 = q.data.rows.find((r) => r.solution_id === q.data!.k2_id);
  const checks = [...new Set(q.data.rows.flatMap((r) => String(r.checks_failed ?? "").split(";").filter(Boolean)))].sort();
  return (
    <div>
      <Note kind="warn" title="Separate from the verified set">These 907 solutions are not operation plans: 906 are the minimum-CV solutions of runs that found no feasible solution, and one is a DSDE-phase solution excluded by the D5 K2 addendum. They are never counted among the 1310 verified solutions.</Note>
      {k2 && (
        <Section title="Technical example: the K2-excluded solution" tone="rose">
          <div className="grid grid-cols-1 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-5 text-[13px]">
            <KV items={[["Solution", <code key="k">{k2.solution_id}</code>], ["Source", "DSDE phase of the Proposed Method (origin dsde), seed 9"], ["Evaluator CV", `${fmt(k2.cv, 3)} — the source evaluator did not flag it`],
              ["Independent D5 audit", `FAIL: max payload ${fmt(k2.max_load_kg, 1)} kg > K2 = 10 kg`], ["Run after exclusion", "Cc1-6,4,100|s9|prop|pareto2 (EGECS solution) kept, feasible"]]} />
            <div>
              <p className="mb-2">The D5 addendum removed the solution from the verified set: 1248 → 1247 D2 verified solutions. 12 D2 values of the affected runs changed; the 391 D4 test decisions did not change.</p>
              <div className="flex gap-2"><button className="btn" onClick={() => select(k2.solution_id, "map")}>Open on the map</button><button className="btn" onClick={() => select(k2.solution_id, "energy")}>Payload per leg</button>
                <button className="btn" onClick={() => go("validation", "verified")}>K2 addendum details</button></div>
            </div>
          </div>
        </Section>
      )}
      <Section title="Violations by method">
        <DataTable rows={q.data.violations} dense cols={[{ key: "method", label: "Method" }, { key: "solutions", label: "Solutions", num: true }, { key: "with_lateness", label: "With lateness", num: true },
          { key: "with_battery_overrun", label: "With battery overrun", num: true }, { key: "routes_over_550Wh", label: "Routes over 550 Wh", num: true }, { key: "routes_over_K2", label: "Routes over K2", num: true }]} />
      </Section>
      <Section title="Diagnostic solutions" sources={q.data.sources}>
        <div className="flex gap-3 mb-2">
          <Select label="Method" value={m} onChange={setM} options={[{ value: "orig", label: "Original" }, { value: "prop", label: "Proposed" }]} />
          <Select label="Customers" value={n} onChange={setN} options={["15", "30", "50", "100"].map((v) => ({ value: v }))} />
          <Select label="Failed technical check" value={chk} onChange={setChk} options={checks.map((v) => ({ value: v }))} />
        </div>
        <DataTable rows={rows} pageSize={15} dense exportName="diagnostic_solutions" onRowClick={(r) => select(r.solution_id, "map")}
          caption={<>{rows.length} rows. Click to open on the map (diagnostic banner shown). {q.data.evaluator_note}</>} cols={[
            { key: "solution_id", label: "Solution id", render: (r) => <code className="text-[11.5px]">{r.solution_id}</code> }, { key: "status", label: "Status", render: (r) => (String(r.status).startsWith("excluded") ? <Tag tone="warn">K2-excluded</Tag> : <Tag tone="bad">min-CV infeasible</Tag>) },
            { key: "cv", label: "Min CV", num: true, digits: 2 }, { key: "c2_battery_Wh", label: "c2 battery Wh", num: true, digits: 2 }, { key: "c4_lateness_min", label: "c4 lateness min", num: true, digits: 2 },
            { key: "max_battery_used_ratio", label: "Max battery use (ratio of 550 Wh)", num: true, digits: 3 }, { key: "max_load_kg", label: "Max payload kg", num: true, digits: 1 },
            { key: "min_tv_window_margin_min", label: "Min window margin", num: true, digits: 2 }, { key: "checks_failed", label: "Failed checks" }]} />
      </Section>
    </div>
  );
}

// ------------------------------------------------------------------ Multi-echelon structure
export function StructureTab({ select }: { select: (id: string, t?: string) => void }) {
  const q = useApi<{ stats: Row; pickup_only_unvisited: Row[]; pickup_only_counts: Row; two_satellite: Row[]; row5: Row[]; notes: Record<string, string>; sources: Src[] }>("/api/ui3/structure");
  if (!q.data) return q.error ? <ErrorBox error={q.error} /> : <Loading what="structure data" />;
  const s = q.data.stats;
  const feas2 = q.data.two_satellite.filter((r) => r.kind === "feasible");
  const pu = [...new Map(q.data.pickup_only_unvisited.map((r) => [r.solution_id, r])).values()];
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value={`${s.trucks_per_solution?.["1"]} / 2217`} label="stored solutions use one truck" scope="an observation of the records, not a model assumption" />
        <Fact value={`${s.two_satellite_trucks.feasible + s.two_satellite_trucks.diagnostic}`} label="truck routes visit two satellites" scope={`${s.two_satellite_trucks.feasible} feasible, ${s.two_satellite_trucks.diagnostic} diagnostic`} tone="blue" />
        <Fact value={s.routes_end_ne_start_feasible} label="feasible drone routes land at another satellite" scope="of 15529 feasible routes" tone="sage" />
        <Fact value={s.solutions_with_pickup_only_start_sat.feasible} label="feasible solutions with pickup-only take-offs" scope="from satellites the truck does not visit" tone="rose" />
      </Grid>
      <Note kind="info" title="One truck is not one satellite">{q.data.notes.one_truck}</Note>
      <Section title="Feasible solutions whose truck visits two satellites" sources={q.data.sources}>
        <DataTable rows={feas2} dense onRowClick={(r) => select(r.solution_id, "map")} caption="Click to open on the map." cols={[
          { key: "solution_id", label: "Solution id", render: (r) => <code className="text-[11.5px]">{r.solution_id}</code> }, { key: "method", label: "Method" },
          { key: "seed", label: "Seed", num: true }, { key: "truck_satellites", label: "Truck visit order" }]} />
      </Section>
      <Grid cols={2}>
        <Section title="Satellites used by drones (feasible solutions)">
          <Chart label="Number of satellites used by the drones of one solution" height={220} option={{
            grid: { left: 52, right: 14, top: 16, bottom: 40 }, tooltip: { trigger: "axis" },
            xAxis: { type: "category", data: Object.keys(s.drone_sats_total_feasible).sort(), name: "satellites used", nameLocation: "middle", nameGap: 26 },
            yAxis: axis("solutions"), series: [{ type: "bar", data: Object.keys(s.drone_sats_total_feasible).sort().map((k) => s.drone_sats_total_feasible[k]), itemStyle: { color: COLORS.blueDark }, barMaxWidth: 34 }],
          }} />
          <p className="text-[12px] text-ink-3">Drones take off from 1 satellite in {s.drone_start_sats_feasible["1"]} solutions and from 2 in {s.drone_start_sats_feasible["2"]}; landing satellites vary much more.</p>
        </Section>
        <Section title="Pickup-only take-offs from unvisited satellites">
          <p className="text-[12.5px] text-ink-2 mb-2">{q.data.notes.pickup_only}</p>
          <DataTable rows={pu} dense pageSize={8} onRowClick={(r) => select(r.solution_id, "map")} cols={[
            { key: "solution_id", label: "Solution id", render: (r) => <code className="text-[11.5px]">{r.solution_id}</code> }, { key: "drone", label: "Route" },
            { key: "start_sat", label: "Start", num: true }, { key: "end_sat", label: "End", num: true }, { key: "customer_types", label: "Customers" }]} />
        </Section>
      </Grid>
      <Section title="Row-5 sensitivity of two-satellite truck routes">
        <DataTable rows={q.data.row5} dense pageSize={10} exportName="row5_sensitivity" cols={[
          { key: "solution_id", label: "Solution id", render: (r) => <code className="text-[11.5px]">{r.solution_id}</code> }, { key: "set", label: "Set" },
          { key: "truck_visit_order", label: "Visit order" }, { key: "second_arrival_source_min", label: "2nd arrival, source", num: true, digits: 3 },
          { key: "second_arrival_satellite_row_min", label: "2nd arrival, satellite row", num: true, digits: 3 }, { key: "row5_shift_min", label: "Shift min", num: true, digits: 3 },
          { key: "c4_source_min", label: "c4 source", num: true, digits: 2 }, { key: "c4_satellite_row_min", label: "c4 satellite row", num: true, digits: 2 }]} />
      </Section>
    </div>
  );
}
