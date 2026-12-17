import { useMemo, useState } from "react";
import { useApi, Row, Src } from "../lib/api";
import { fmt } from "../lib/format";
import { go } from "../lib/router";
import { DataTable, Details, ErrorBox, Grid, H3, KV, Loading, Note, PageHeader, Section, Tabs, Tag } from "../components/ui";
import { Eq, M } from "../components/Math";
import { SolutionMap, Sol, Inst } from "../components/SolutionMap";
import { Chart, COLORS, axis } from "../components/Chart";
import { CATEGORIES, CONSTRAINTS, EVALUATOR_TERMS, NODE_PARAMS, OBJECTIVES, PAPER, SETS, VARIABLES } from "../content/model";

type ProblemData = {
  parameters: Row[]; constants: { Cc: number; W: number; E: number; K2: number; drone_speed_kmh: number; truck_speed_kmh: number; c_u: number; c_v: number; source: string };
  constraint_inventory: Row[]; model_code_mapping: Row[]; discrepancies: Row[]; sources: Src[];
};
const TABS = [
  { id: "structure", label: "Problem Structure" },
  { id: "model", label: "Mathematical Model & Parameters" },
  { id: "constraints", label: "Constraints & Assumptions" },
  { id: "energy", label: "Energy & Time Model" },
];
export const EXAMPLE_ID = "Ca1-2,3,30|s7|orig|pareto1";

export function Problem({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "structure";
  const q = useApi<ProblemData>("/api/problem");
  return (
    <div>
      <PageHeader title="Problem Definition" lead="Industrial-engineering structure and MO-MINLP model of the 2E-VRPLDTW, with the source code's
        implementation of each part kept apart from the model." scope={PAPER} />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("problem", id)} />
      {q.loading && <Loading />}
      {q.error && <ErrorBox error={q.error} />}
      {q.data && active === "structure" && <Structure />}
      {q.data && active === "model" && <Model d={q.data} />}
      {q.data && active === "constraints" && <Constraints d={q.data} />}
      {q.data && active === "energy" && <Energy d={q.data} />}
    </div>
  );
}

const ELEMENTS: [string, string, string][] = [
  ["Depot (P)", "Origin of every truck trip; holds all delivery parcels.", "Eq. 4–5; assumption 1"],
  ["Truck (V, first echelon)", "Carries delivery parcels depot → satellite(s) → depot; capacity K1; a truck may serve several satellites; it does not wait for drones and does not carry pickups back.", "Eq. 3–9, 20, 23–24, 32; assumptions 1, 3, 11"],
  ["Satellite (S)", "Transfer station: receives delivery parcels from trucks, prepares them (θ per parcel), launches drones and recovers drones from any trip whose last customer is nearest to it.", "Eq. 18–20, 25; assumptions 1, 2, 5"],
  ["Drone (U, second echelon)", "One drone trip (sortie) = launch satellite → one or more customers → nearest satellite of the last customer. Fully charged at launch; payload ≤ K2; energy depends on the payload of each leg.", "Eq. 10–16, 21–22, 33–41; assumptions 2, 4, 5"],
  ["Customer (Z)", "Either a delivery or a pickup demand, served once by one drone within [e_z, l_z]; an early drone hovers.", "Eq. 10–13, 26–31; assumptions 6–10"],
  ["Delivery and pickup", "Delivery load leaves the satellite and decreases at each delivery customer; pickup load is collected and ends at the recovery satellite (backhaul to the depot is outside the model).", "Eq. 34–36; assumptions 1, 6"],
  ["Multi-customer sortie", "A sortie may mix delivery and pickup customers; the payload changes after each customer, so the energy per leg changes.", "Eq. 33–35, 37, 40"],
  ["Departure and recovery", "Launch satellite supplies the sortie's deliveries; recovery satellite = nearest satellite of the last customer (ties allowed), possibly another satellite.", "Eq. 18–19"],
  ["Truck–drone synchronisation", "A drone leaves only after the truck has arrived at its launch satellite, the handling time σ_s and the preparation time θ of its parcels. Ground waiting before take-off uses no energy.", "Eq. 25; assumption 12"],
];

function Structure() {
  const q = useApi<{ solution: Sol; instance: Inst; source: Src }>(`/api/solutions/${encodeURIComponent(EXAMPLE_ID)}`);
  return (
    <div>
      <Section title="Two-echelon logistics system" sources={[{ path: "Article_2.pdf", note: "§3.1, assumptions (1)–(12), Fig. 2" }]}>
        <DataTable rows={ELEMENTS.map(([e, r, m]) => ({ e, r, m }))} cols={[
          { key: "e", label: "Element", width: "200px" }, { key: "r", label: "Role in the system" }, { key: "m", label: "Model reference", width: "230px" }]} />
      </Section>
      <Section title={`Stored solution — ${EXAMPLE_ID}`}
        aside={<span className="text-[12px] text-ink-3">Original DSDE, seed 7, verified feasible (D5 final); hover a sortie</span>}
        sources={q.data ? [q.data.source] : []}>
        {q.loading && <Loading what="solution" />}
        {q.error && <ErrorBox error={q.error} />}
        {q.data && <>
          <SolutionMap sol={q.data.solution} inst={q.data.instance} color={COLORS.original} />
          <p className="mt-2 text-[12.5px] text-ink-2">F1 = {fmt(q.data.solution.f1, 2)}, F2 = {fmt(q.data.solution.f2, 4)}, evaluator
            terms c1..c4 = {q.data.solution.c.map((x) => fmt(x)).join(" / ")}. {q.data.solution.trucks.length} truck trip(s) serving {q.data.solution.trucks.map((t) => t.satellites.map((x) => `S${x}`).join(", ")).join("; ")}; {q.data.solution.drones.filter((d) => d.start !== d.end).length} of {q.data.solution.drones.length} sorties
            are recovered at a satellite other than their launch satellite.</p>
        </>}
      </Section>
    </div>
  );
}

function Model({ d }: { d: ProblemData }) {
  const groups = Array.from(new Set(d.parameters.map((p) => p.group)));
  return (
    <div>
      <Grid cols={2}>
        <Section title="Sets and indices">
          <table className="sci"><tbody>{SETS.map(([s, t]) => <tr key={s}><td style={{ width: 230 }}><M t={s} /></td><td>{t}</td></tr>)}</tbody></table>
          <H3>Node parameters</H3>
          <table className="sci"><tbody>{NODE_PARAMS.map(([s, t]) => <tr key={s}><td style={{ width: 230 }}><M t={s} /></td><td>{t}</td></tr>)}</tbody></table>
        </Section>
        <Section title="Decision variables (Table 3)">
          <table className="sci"><thead><tr><th>Variable</th><th>Domain</th><th>Meaning</th></tr></thead>
            <tbody>{VARIABLES.map(([v, dmn, t]) => <tr key={v}><td><M t={v} /></td><td><M t={dmn} /></td><td>{t}</td></tr>)}</tbody></table>
        </Section>
      </Grid>
      <Section title="Objective functions" sources={[{ path: "Article_2.pdf", note: "Eq. (1)–(2), p. 8" }]}>
        {OBJECTIVES.map((o) => <div key={o.n}><Eq t={o.t} n={o.n} /><p className="text-[13px] text-ink-2 mb-2">{o.text}</p></div>)}
        <Note>The two costs are kept as separate objectives (bi-objective model, §3.2.1): fewer drones can raise detours and carried
          loads, more drones raise equipment cost. The result is a Pareto set in (F1, F2), not one weighted cost.</Note>
      </Section>
      <Section title="Physical parameters — paper and source code" sources={d.sources.filter((s) => /routing|instance|Article/.test(s.path))}>
        <p className="text-[13px] text-ink-2 mb-2">Code values are read from the Python port of the MATLAB source when the page loads.
          Where the paper and the code differ, both are shown and the study follows the code. Algorithm parameters are listed under{" "}
          <a href="#/dsde/parameters" onClick={(e) => { e.preventDefault(); go("dsde", "parameters"); }}>Original DSDE → Algorithm Parameters</a>.</p>
        {groups.map((g) => (
          <div key={g}>
            <H3>{g}</H3>
            <DataTable rows={d.parameters.filter((p) => p.group === g)} cols={[
              { key: "symbol", label: "Symbol", width: "70px", render: (r) => r.symbol === "-" ? "–" : <M t={r.symbol} /> },
              { key: "name", label: "Parameter", width: "260px" },
              { key: "paper_value", label: "Paper value", num: true, digits: 5 },
              { key: "paper_unit", label: "Paper unit" },
              { key: "code_value", label: "Code value", num: true, digits: 5 },
              { key: "code_unit", label: "Code unit" },
              { key: "status", label: "Agreement", render: (r) => r.status === "same" ? <Tag tone="ok">same</Tag> : r.status === "differs" ? <Tag tone="warn">differs</Tag> : <Tag>{r.status}</Tag> },
              { key: "code_source", label: "Code source", render: (r) => <span className="mono text-[11px] text-ink-3">{String(r.code_source).replace("DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Algorithms/2E-VRPLDTW/", "…/2E-VRPLDTW/")}</span> },
              { key: "note", label: "Note", render: (r) => r.note ? <span className="text-[12px] text-ink-2">{r.note}</span> : "" },
            ]} />
          </div>
        ))}
        <Note kind="warn" title="Units of F2">Recorded F2 values use the code coefficients (0.1286 per km, 0.001 per Wh), exactly 10 × the F2 under
          the Table 2 constants; the paper's reported objective values follow the code scale (DR16).</Note>
      </Section>
    </div>
  );
}

function Constraints({ d }: { d: ProblemData }) {
  const inv = useMemo(() => Object.fromEntries(d.constraint_inventory.map((r) => [r.id, r])), [d]);
  const map = useMemo(() => Object.fromEntries(d.model_code_mapping.map((r) => [r.id, r])), [d]);
  const assumptions = d.constraint_inventory.filter((r) => r.type === "assumption");
  return (
    <div>
      <Note>Each constraint shows the paper equation, its operational meaning, what the source evaluator actually checks, and the
        result of the independent D5 model check over all evaluator-feasible stored solutions. Model requirement and evaluator
        control are not the same thing; the differences are listed in the D9 discrepancy register.</Note>
      {CATEGORIES.map((cat) => (
        <Section key={cat} title={cat}>
          {CONSTRAINTS.filter((c) => c.cat === cat).map((c) => {
            const m = map[c.id], v = inv[c.id];
            const diff = m && m.known_difference && m.known_difference !== "none recorded" && m.known_difference !== "none";
            return (
              <div key={c.id} className="grid grid-cols-1 xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] gap-x-6 border-b border-line py-2">
                <div>
                  {c.eqs.map((e) => <Eq key={e.n} t={e.t} n={e.n} />)}
                </div>
                <div className="text-[12.5px] space-y-1 py-1">
                  <div className="text-ink">{c.meaning}{c.params && <> <span className="text-ink-3">Parameters:</span> <M t={c.params} /></>}</div>
                  {m && <div><span className="text-ink-3">Source evaluator: </span>{m.evaluator_decoder_control}
                    {diff && <> — <Tag tone="warn">differs</Tag> <span className="text-ink-2">{m.known_difference}</span></>}</div>}
                  {m && <div className="mono text-[11px] text-ink-3 break-all">{m.matlab_source}</div>}
                  {v && <div><span className="text-ink-3">D5 model check: </span>{String(v.status_over_evaluator_feasible_solutions).startsWith("PASS") ? <Tag tone="ok">PASS</Tag> : <Tag tone="bad">{v.status_over_evaluator_feasible_solutions}</Tag>}
                    <span className="text-ink-2"> {String(v.status_over_evaluator_feasible_solutions).replace(/^PASS ?/, "")}</span></div>}
                </div>
              </div>
            );
          })}
        </Section>
      ))}
      <Section title="Source evaluator — violation terms (protocol B)" sources={[{ path: "baseline_py/routing.py", note: "evaluate_route2 (aimFcn6.m:296-299)" }]}>
        <DataTable rows={EVALUATOR_TERMS.map(([k, w, n]) => ({ k, w, n }))} cols={[{ key: "k", label: "Term", width: "50px" }, { key: "w", label: "Measures" }, { key: "n", label: "Implementation note" }]} />
        <p className="mt-2 text-[13px]">Final feasibility (protocol B): c1 … c4 ≤ 0 with the <b>original</b> time windows and θ = 5. Relaxed
          windows used inside the DSDE search are never used for acceptance.</p>
      </Section>
      <Section title="Model assumptions (§3.1)" sources={[{ path: "artifacts/stage_d/D5_constraint_validation/mathematical_constraint_inventory.csv" }]}>
        <DataTable rows={assumptions} cols={[{ key: "id", label: "No.", width: "70px" }, { key: "expression", label: "Assumption" }, { key: "independent_checks", label: "Checked by (D5)" }]} />
        <Details summary="Documented model–code differences relevant to the constraints">
          <DataTable dense rows={d.discrepancies} cols={[{ key: "id", label: "ID" }, { key: "topic", label: "Topic" }, { key: "paper_ref", label: "Paper" },
            { key: "impact_original", label: "Effect" }, { key: "known_numeric_impact", label: "Known numeric effect" }, { key: "status", label: "Status" }]} />
        </Details>
      </Section>
    </div>
  );
}

function Energy({ d }: { d: ProblemData }) {
  const k = d.constants;
  const [load, setLoad] = useState(4);
  const [km, setKm] = useState(2);
  const [hover, setHover] = useState(0);
  const P = (y: number, c = k.Cc) => Math.pow(k.W + y, 1.5) * c;
  const fly_h = km / k.drone_speed_kmh, wait_h = hover / 60;
  const e = P(load) * (fly_h + wait_h);
  const paperC = d.parameters.find((p) => p.symbol === "C")?.paper_value as number;
  const curve = useMemo(() => {
    const xs = Array.from({ length: 41 }, (_, i) => i * 0.25);
    return {
      xAxis: { type: "value", min: 0, max: 10, ...axis("Payload y (kg)") },
      yAxis: { type: "value", ...axis("Power P (W)", { nameGap: 40 }) },
      grid: { left: 60, right: 20, top: 16, bottom: 74 },
      legend: { bottom: 0, left: 54, textStyle: { fontSize: 12 } },
      tooltip: { trigger: "axis", valueFormatter: (v: number) => `${v.toFixed(1)} W` },
      series: [
        { name: `code constant Cc = ${k.Cc.toFixed(4)}`, type: "line", showSymbol: false, lineStyle: { width: 2, color: COLORS.graphite }, itemStyle: { color: COLORS.graphite },
          data: xs.map((x) => [x, P(x)]), markLine: { silent: true, symbol: "none", lineStyle: { color: "#9aa09c", type: "dashed" }, label: { formatter: "K2", color: COLORS.ink2 }, data: [{ xAxis: k.K2 }] } },
        ...(paperC ? [{ name: `paper constant, literal = ${paperC}`, type: "line", showSymbol: false, lineStyle: { width: 2, type: "dashed", color: "#8f958f" }, itemStyle: { color: "#8f958f" },
          data: xs.map((x) => [x, P(x, paperC)]) }] : []),
      ],
    };
  }, [k, paperC]);
  const ex = useApi<{ solution: Sol; instance: Inst }>(`/api/solutions/${encodeURIComponent(EXAMPLE_ID)}`);
  return (
    <div>
      <Grid cols={2}>
        <Section title="Load-dependent drone energy" sources={[{ path: k.source }, { path: "Article_2.pdf", note: "Eq. (37), (40)–(41)" }]}>
          <Eq t="P(y) = (W + y)^{3/2}\,\sqrt{\frac{g^3}{2\rho\zeta n}}\qquad\text{(paper, Eq. 37)}" />
          <Eq t="P(y) = (5 + y)^{1.5}\cdot C_c,\quad C_c = \frac{g^3}{\sqrt{2\rho\,\pi 10^2\, n}}\qquad\text{(code, msecond.m:53,156)}" />
          <Eq t="E_{\text{leg}} = P(y_{\text{leg}})\,\Big(\frac{d}{f_u} + \frac{\delta}{60}\Big)\ \text{[Wh]},\qquad E_{\text{sortie}} = \sum_{\text{legs}} E_{\text{leg}} \le E" />
          <KV items={[
            ["Flight energy", "power at the leg's payload × flight time (d / 10 km/h)"],
            ["Hover energy", "power at the current payload × waiting time at an early customer (not at the first customer: the drone waits on the ground)"],
            ["Payload after a customer", "delivery: − D^d_z; pickup: + D^p_z; initial load = sum of the sortie's deliveries"],
            ["Battery", "full (E = 550 Wh) at launch; violation c2 = max(0, E_sortie − E); return leg included (Eq. 41)"],
            ["Cost", "F2 drone part = c_u × Σ E_sortie (code c_u = 0.001 per Wh)"],
          ]} />
        </Section>
        <Section title="Power by payload">
          <Chart option={curve} height={270} label="Drone power as a function of payload" />
          <p className="text-[12px] text-ink-3">Formula curve (no experiment data). The study uses the code constant; the literal Table 2 constant is shown for comparison only.</p>
        </Section>
      </Grid>

      <Section title="Tutorial calculation — one leg" aside={<Tag>illustrative</Tag>}>
        <Note kind="demo">Computed in the browser from the code form of Eq. 37 with the constants above; not an experiment result.</Note>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-[13px] my-2">
          {[["Payload y (kg)", load, setLoad, 0, k.K2, 0.5], ["Leg distance d (km)", km, setKm, 0, 6, 0.1], ["Hover δ (min)", hover, setHover, 0, 30, 1]].map(([l, v, set, mn, mx, st]: any) => (
            <label key={l} className="block"><span className="text-ink-2">{l}: <b className="tabular-nums">{v}</b></span>
              <input type="range" min={mn} max={mx} step={st} value={v} onChange={(e) => set(Number(e.target.value))} className="w-full accent-[#567b67]" /></label>
          ))}
        </div>
        <KV items={[
          ["Power", `${fmt(P(load), 2)} W`],
          ["Energy", `${fmt(e, 2)} Wh = ${fmt((100 * e) / k.E, 2)} % of E = ${k.E} Wh`],
          ["F2 contribution", `${fmt(e * k.c_u, 5)} (code units)`],
        ]} />
      </Section>

      {ex.data && <WorkedSortie sol={ex.data.solution} P={P} speed={k.drone_speed_kmh} />}

      <Section title="Time model and θ" sources={[{ path: "artifacts/stage_d/D7_route_simulation/final_extended/simulation_data/SCHEMA.md", note: "timing views" }, { path: "baseline_py/routing.py", note: "_eval_with_loading_queue, msecond" }]}>
        <Grid cols={2}>
          <div>
            <Eq t="t^{\text{truck}}_{ij} = 60\,d_{ij}/f_v,\qquad t^{\text{drone}}_{ij} = 60\,d_{ij}/f_u\ \ \text{[min]}" />
            <Eq t="\text{ready}_s = t^{v,A}_s + \sigma_s" />
            <Eq t="\text{loaded}_r = \max(\text{ready}_s,\ \text{queue}_s) + \theta\cdot|\{\text{delivery customers of } r\}|" />
            <Eq t="\text{depart}_r = \max(\text{loaded}_r,\ e_1 - t_{s,1}),\qquad \text{lateness} = \sum_z \max(0,\ t^{S}_z - l_z) = c_4" />
          </div>
          <div className="text-[13px] space-y-2">
            <p>The paper (Eq. 25) adds θ per delivery parcel to each drone's own departure. The source code (time_violate.m:25,
              <code> tau_load = 5</code>) loads the sorties of a satellite one after another in one queue, ordered by their first
              customer's earliest time. This is stricter than Eq. 25 and is kept in the main study (θ = 5).</p>
            <p>Energy (msecond.m) uses departure = max(ready, e₁ − fly₁) without the queue; time windows (c4) use the queued departure.
              Both views are stored separately and are never converted into each other (DR19).</p>
            <Note kind="limit">24 stored min-CV solutions are infeasible only through the source loading queue (DR25); the paper's
              benchmark tables use θ = 0, so their absolute values are not compared with θ = 5 results (DR03).</Note>
          </div>
        </Grid>
      </Section>
    </div>
  );
}

function WorkedSortie({ sol, P, speed }: { sol: Sol; P: (y: number) => number; speed: number }) {
  const d = sol.drones.reduce((a, b) => (b.customers.length > a.customers.length ? b : a), sol.drones[0]) as any;
  const legs = (d.leg_load_kg as number[]).map((y: number, i: number) => ({ leg: i + 1, y, km: d.leg_km[i], P: P(y), E: P(y) * (d.leg_km[i] / speed) }));
  const flight = legs.reduce((s: number, l: any) => s + l.E, 0);
  return (
    <Section title={`Worked example — sortie ${d.id} of ${sol.id}`} sources={[{ path: "artifacts/stage_d/D7_route_simulation/final_extended/simulation_data/solutions.json.gz", note: "leg_load_kg, leg_km, energy_Wh_msecond; solution metrics flight_Wh / hover_Wh" }]}>
      <p className="text-[13px] text-ink-2 mb-2">Stored payload and distance of each leg; power and flight energy recomputed with the code formula. The stored
        sortie energy (source msecond view) includes hovering, so the difference to the flight energy is the hover energy.</p>
      <DataTable rows={legs} cols={[{ key: "leg", label: "Leg", num: true }, { key: "y", label: "Payload kg", num: true },
        { key: "km", label: "Distance km", num: true, digits: 3 }, { key: "P", label: "Power W", num: true, digits: 1 }, { key: "E", label: "Flight energy Wh", num: true, digits: 2 }]} />
      <KV items={[["Flight energy (recomputed)", `${fmt(flight, 2)} Wh`], ["Stored sortie energy", `${fmt(d.energy_Wh_msecond, 2)} Wh`],
        ["Hover energy (difference)", `${fmt(d.energy_Wh_msecond - flight, 2)} Wh`], ["Battery left (stored)", `${fmt(100 * d.battery_left_ratio_msecond, 1)} %`]]} />
    </Section>
  );
}
