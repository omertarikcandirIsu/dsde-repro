import { useMemo } from "react";
import { useApi, Row, Src } from "../lib/api";
import { feasSentence, fmt, frac, pct } from "../lib/format";
import { go } from "../lib/router";
import { DataTable, Disclosure, ErrorBox, Grid, H3, KV, Loading, Note, PageHeader, Section, Sources, Swatch, Tabs, Tag } from "../components/ui";
import { A1View, A2View, ESView, V1View } from "./MechanismViews";
import { Eq } from "../components/Math";
import { Flow, FNode, FEdge } from "../components/Flow";
import { Chart, COLORS, axis } from "../components/Chart";

const TABS = [
  { id: "architecture", label: "Method Architecture" },
  { id: "egecs", label: "Extended Granular Ejection Chain Search" },
  { id: "mechanisms", label: "A1, A2 and V1" },
  { id: "stopping", label: "Pareto-ES & FE Budget" },
  { id: "feasibility", label: "Feasibility & Final Configuration" },
];
const PM = "proposed_method/";

type PData = {
  yaml: { method: string; proposed_method: Row; fixed: Row; components: Record<string, string> }; effective: any; yaml_source: Src;
  config_rows: Row[]; config_source: Src;
  es: { runs: number; stop_reasons: Record<string, number>; by_reason: Record<string, Row>; levels: Row[]; source: Src };
  a1: Row & { source: Src }; a1_validation: Row & { source: Src }; a1_examples: Row[]; a1_examples_source: Src;
  k2: { rows: Row[]; solution_id: string; source: Src };
  budget: Row; headline: Row[]; runtime_rows: Row[];
};

export function Proposed({ tab, sub }: { tab?: string; sub?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "architecture";
  const q = useApi<PData>("/api/proposed");
  return (
    <div>
      <PageHeader title="Proposed Method" lead={<>DSDE + Extended Granular Ejection Chain Search + A1 + A2 + V1 + Pareto-based Early Stopping.
        DSDE runs unchanged on half of the budget; the local search works on its decoded routes.</>}
        scope={q.data ? <>Final configuration <code>artifacts/stage_B/final_config.yaml</code> (tag ens001-final-v1)</> : undefined} />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("proposed", id)} />
      {q.loading && <Loading />}
      {q.error && <ErrorBox error={q.error} />}
      {q.data && active === "architecture" && <Architecture d={q.data} />}
      {q.data && active === "egecs" && <EGECS d={q.data} />}
      {q.data && active === "mechanisms" && <Mechanisms d={q.data} sub={sub} />}
      {q.data && active === "stopping" && <Stopping d={q.data} />}
      {q.data && active === "feasibility" && <Feasibility d={q.data} />}
    </div>
  );
}

/* ------------------------------------------------------------------ architecture */
const N: FNode[] = [
  { id: "dsde", col: 0, row: 0, kind: "phase", title: "Original DSDE (unchanged)", sub: "N = 20, 1000 FE, θ = 5" },
  { id: "pool", col: 0, row: 1, tone: "rose", title: "DSDE pool", sub: "population + archive routes, re-evaluated at original windows" },
  { id: "seeds", col: 0, row: 2, title: "Seed order: pareto_balanced", sub: "population routes; feasible first; FC / OC / trade-off turns" },
  { id: "next", col: 0, row: 3, kind: "decision", title: "Next seed and not stopped", sub: "sequential schedule" },
  { id: "bud", col: 0, row: 4, tone: "blue", title: "Seed FE share", sub: "min(500, ceil(remaining / seeds left))" },
  { id: "feas", col: 0, row: 5, kind: "decision", title: "Seed evaluator-feasible", sub: "CV = 0 at original windows" },
  { id: "a1", col: 1, row: 5, tone: "sage", title: "A1 route elimination phase", sub: "empty one sortie, re-place its customers" },
  { id: "eg", col: 0, row: 6, tone: "sage", title: "EGECS chain search", sub: "K = 5, depth ≤ 2; A2 + V1 order on feasible seeds" },
  { id: "ev", col: 0, row: 7, tone: "blue", title: "Evaluate candidate (1 FE)", sub: "evaluate_route2 + model check (report)" },
  { id: "es", col: 0, row: 8, kind: "decision", tone: "sage", title: "Pareto-ES stop", sub: "3 local ND feasible, or local FE = 1000" },
  { id: "exh", col: 1, row: 3, kind: "io", title: "All seeds done", sub: "stop reason: exhausted" },
  { id: "fin", col: 0, row: 9, kind: "io", title: "Final Pareto set (protocol B)", sub: "DSDE pool + local candidates, evaluator-feasible, (F1, F2) ND" },
];
const E: FEdge[] = [
  { from: "dsde", to: "pool" }, { from: "pool", to: "seeds" }, { from: "seeds", to: "next" }, { from: "next", to: "bud", label: "yes" },
  { from: "next", to: "exh", label: "no" }, { from: "bud", to: "feas" }, { from: "feas", to: "a1", label: "yes" }, { from: "feas", to: "eg", label: "no" },
  { from: "a1", to: "eg", via: "right", label: "successes → ES" }, { from: "eg", to: "ev" }, { from: "ev", to: "es" }, { from: "es", to: "fin", label: "yes" },
  { from: "es", to: "eg", via: "left", dashed: true, label: "no" }, { from: "exh", to: "fin", via: "right", off: 26 },
];

function Architecture({ d }: { d: PData }) {
  return (
    <div>
      <div className="grid grid-cols-1 xl:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] gap-x-8">
        <Section title="Why start from DSDE">
          <KV items={[
            ["Observation", "DSDE explores through a 10-gene strategy vector; its only route-level search is a 1-0 relocate inside each sortie. Moves between sorties and satellites, and the removal of whole sorties, are left to the genotype."],
            ["Goal", "Improve the (F1, F2) trade-off and the run cost without changing DSDE itself and without a larger FE budget."],
            ["Approach", "Give DSDE half of the budget, then search directly in route space from its decoded population, and stop as soon as the local search has delivered a small feasible non-dominated set."],
            ["What stays the same", "Decoder, evaluator, constraints, θ = 5, protocol B and the final Pareto rule; DSDE code is called as is (baseline_py.run_dsde)."],
          ]} />
        </Section>
        <Section title="Components and inputs" tone="sage" sources={[d.yaml_source]}>
          <DataTable rows={[
            { c: "Original DSDE", in: "instance", out: "population + archive (N = 20)", st: "on, 1000 FE" },
            { c: "A1 route elimination", in: "evaluator-feasible seed", out: "solutions with one sortie fewer (F1 −3.36)", st: "on" },
            { c: "EGECS", in: "seed routes, granular lists", out: "chained relocation candidates", st: "on" },
            { c: "A2 load-aware order", in: "feasible seed, candidate insertions", out: "order (K2, timing, estimated ΔF2)", st: "on" },
            { c: "V1 F2 order", in: "feasible seed, all depth-1 candidates", out: "global order by estimated ΔF2", st: "on" },
            { c: "Pareto-ES", in: "stream of evaluated candidates", out: "stop signal + local active set", st: "on, target 3" },
            { c: "A3 constraint-guided order", in: "–", out: "–", st: "off" },
            { c: "V2 intra-route F2", in: "–", out: "–", st: "not in the code" },
          ]} rowClass={(r) => r.c === "Original DSDE" ? "" : undefined} cols={[{ key: "c", label: "Component", render: (r) => <b className="font-semibold whitespace-nowrap">{r.c}</b> }, { key: "in", label: "Input" }, { key: "out", label: "Output" },
            { key: "st", label: "Final status", render: (r) => r.st.startsWith("on") ? <Tag tone="sage">{r.st}</Tag> : <Tag>{r.st}</Tag> }]} />
        </Section>
      </div>
      <Section title="Call order (proposed_method/hybrid.py run_hybrid)" tone="sage" sources={[{ path: PM + "hybrid.py", note: "run_hybrid, _egecs_for_seed" }, { path: PM + "route_elimination.py" }, { path: PM + "pareto_es.py" }]}>
        <Flow nodes={N} edges={E} colW={330} nodeW={280} rowH={70} nodeH={52}
          caption="The stopper is shared by all seeds; DSDE routes are registered first and never re-evaluated or counted. A route already seen is skipped without spending FE."
          legend={<><Swatch color={COLORS.proposed} label="added by the Proposed Method" /><Swatch color={COLORS.original} label="from Original DSDE" /><Swatch color="#5f8fae" label="budget / evaluation" /></>} />
      </Section>
    </div>
  );
}

/* ------------------------------------------------------------------ EGECS */
const EG_N: FNode[] = [
  { id: "g", col: 0, row: 0, tone: "blue", title: "1 · Granular lists", sub: "K = 5 nearest customers; satellites by distance" },
  { id: "s", col: 1, row: 0, kind: "io", title: "Seed routes", sub: "decoded DSDE solution (never modified)" },
  { id: "e1", col: 2, row: 0, tone: "sage", title: "2 · Step 1: eject x₁", sub: "insert before / after a granular neighbour" },
  { id: "e2", col: 3, row: 0, tone: "sage", title: "3 · Step 2 (depth 2)", sub: "eject y from the receiving sortie; insert or open a new sortie" },
  { id: "o", col: 4, row: 0, tone: "sage", title: "Order (feasible seed)", sub: "A2 per ejected customer; V1 over depth 1" },
  { id: "ev", col: 4, row: 1, tone: "blue", title: "4 · Evaluate prefix (1 FE)", sub: "new route copy; seen routes skipped" },
  { id: "es", col: 3, row: 1, kind: "io", title: "5 · Offer to Pareto-ES", sub: "accept / reject; stop signal" },
];
const EG_E: FEdge[] = [{ from: "g", to: "s" }, { from: "s", to: "e1" }, { from: "e1", to: "e2" }, { from: "e2", to: "o" }, { from: "o", to: "ev" }, { from: "ev", to: "es" }];
function EGECS({ d }: { d: PData }) {
  const eg = d.effective.egecs ?? {};
  return (
    <div>
      <Note>Granular neighbourhoods (Toth & Vigo, 2003) restrict moves to a short candidate list of nearby nodes; ejection chains (Glover, 1996)
        build compound moves in which an inserted element pushes out another. EGECS uses both ideas for drone sorties; it is this project's
        own implementation, not a transfer of either method.</Note>
      <Section title="EGECS in five steps" tone="sage" sources={[{ path: PM + "egecs.py", note: "start_egecs" }, { path: PM + "ejection_chain.py", note: "ChainSearch.iter_moves, insertions, emit" }]}>
        <Flow nodes={EG_N} edges={EG_E} colW={232} nodeW={206} rowH={84} nodeH={62}
          caption="Steps as executed by ChainSearch for one seed. Granular lists are built once per instance; only step 4 spends FE." />
      </Section>
      <Grid cols={2}>
        <Section title="Granular neighbourhood" tone="blue" sources={[{ path: PM + "granular_search.py" }]}>
          <Eq t="\mathcal{N}_K(i) = \{\,K \text{ customers } j \ne i \text{ with the smallest } d_{ij}\,\},\quad \text{ties: smaller id}" />
          <KV items={[
            ["Distances", "benchmark km distances of the decoder (Instance.dis_sc)"],
            ["K", `${fmt(eg.k ?? d.yaml.proposed_method.k)} nearest customers per customer`],
            ["Satellites", "every customer also keeps its satellites ranked by distance (new sorties, nearest-return rule)"],
            ["Cost", "built once per instance; edits no route and spends no FE"],
            ["Reduction", "keeps K·|Z| of the |Z|(|Z|−1) directed customer pairs"],
          ]} />
        </Section>
        <Section title="Chain moves" tone="sage" sources={[{ path: PM + "ejection_chain.py" }, { path: PM + "egecs.py" }]}>
          <ol className="text-[13px] pl-5 m-0 space-y-1">
            <li><b>Step 1</b>: eject a start customer x₁ from its sortie and insert it before or after one of its K granular neighbours (same sortie, another sortie of the same satellite, or a sortie of another satellite).</li>
            <li><b>Step 2</b> (depth 2): eject one customer y from the sortie that just received x₁ and insert it next to one of y's neighbours in another sortie. The last step may instead open a new sortie at one of y's nearest satellites.</li>
            <li>Every prefix is a candidate: a depth-2 chain also yields its depth-1 move. Emptied sorties are dropped; the return satellite is the nearest satellite of the last customer (source rule).</li>
            <li>Depth levels take turns (one depth-1 candidate, one depth-2 candidate, …), so depth 1 cannot use the whole budget first.</li>
          </ol>
        </Section>
      </Grid>
      <Section title="Rules and limits of the final search" tone="sage">
        <DataTable rows={[
          { r: "Chain depth", v: `${fmt(eg.max_depth)}`, n: "max_depth" },
          { r: "Ejections per step", v: `${fmt(eg.max_ejections_per_step)}`, n: "one customer leaves the receiving sortie" },
          { r: "Insert positions", v: (eg.positions ?? []).join(" / "), n: "relative to the granular neighbour" },
          { r: "New sortie", v: String(eg.allow_new_sortie), n: "last step only" },
          { r: "Candidate evaluations per seed", v: fmt(d.budget.max_evals_per_seed), n: "and the seed's share of the 1000 local FE" },
          { r: "Continuation", v: "unconditional", n: "a chain is not cut because a prefix is worse than the base; only depth, budget, stop signal or an exhausted neighbourhood end it" },
          { r: "Repeated routes", v: "skipped", n: "a route in the shared seen set (DSDE pool, earlier seeds) is not evaluated again and spends no FE" },
          { r: "Undo", v: "not needed", n: "candidates are new route copies; the seed is never modified, so a rejected candidate is simply discarded" },
          { r: "Evaluation", v: "1 FE", n: "evaluate_route2 (decoder re-runs insert_sat: truck trips, satellite loads, ready times) + validate_solution (independent, reported)" },
          { r: "Feasible candidate", v: "CV = 0", n: "source evaluator c1..c4 ≤ 0 at original windows and θ = 5, plus the drone-capacity guard (decoder_capacity_ok)" },
          { r: "Pareto judgement", v: "Pareto-ES", n: "every evaluated candidate is offered once; only feasible, distinct, non-dominated ones enter the active set" },
        ]} cols={[{ key: "r", label: "Rule", width: "220px" }, { key: "v", label: "Final value", width: "140px" }, { key: "n", label: "Meaning" }]} />
        <Sources items={[d.yaml_source, { path: PM + "ejection_chain.py", note: "module docstring" }]} />
      </Section>
      <Disclosure title="References for the underlying concepts" summary="verified bibliographic data: Toth & Vigo (2003), Glover (1996)">
        <ul className="text-[12.5px] m-0 pl-5">
          <li>Toth, P., Vigo, D. (2003). The granular tabu search and its application to the vehicle-routing problem. <i>INFORMS Journal on Computing</i> 15(4), 333–346. doi:10.1287/ijoc.15.4.333.24890</li>
          <li>Glover, F. (1996). Ejection chains, reference structures and alternating path methods for traveling salesman problems. <i>Discrete Applied Mathematics</i> 65(1–3), 223–253. doi:10.1016/0166-218X(94)00037-E</li>
        </ul>
        <p className="text-[12px] text-ink-2 mt-1">EGECS applies both concepts as one local search; it is the team's adaptation. Full bibliography:{" "}
          <a href="#/references/literature" onClick={(e) => { e.preventDefault(); go("references", "literature"); }}>References &amp; Data Sources</a>.</p>
      </Disclosure>
    </div>
  );
}

/* ------------------------------------------------------------------ A1 / A2 / V1 */
type Mech = { id: string; name: string; rows: [string, string][] };
const MECHS: Mech[] = [
  { id: "A1", name: "A1 — Route elimination", rows: [
    ["Purpose", "Remove a whole drone sortie (−h2 = −3.36 in F1) by re-placing its customers in the other sorties."],
    ["Input", "An evaluator-feasible seed; its granular neighbourhood."],
    ["Activation", "Before the seed's EGECS search, only if the seed is evaluator-feasible; inside the seed's FE share. Each (base, target sortie) pair is tried once per run."],
    ["Candidate generation", "Take the target sortie's customers out (the sortie is closed: no insertions, no new sortie). Place them one by one, the customer with the fewest admissible direct places first, at its best ranked direct place (before / after a granular neighbour), else through one depth-2 chain with one ejection."],
    ["Admissibility (no FE)", "Receiving sortie's peak payload ≤ K2 (Eq. 33) and flight-only energy ≤ E. Time windows, hovering and synchronisation only rank places, because the decoder recomputes the truck plan."],
    ["Ranking", "Estimated lateness of the receiving sortie, then plain order; with A2 also the estimated ΔF2."],
    ["Acceptance", "One FE on the complete solution. Success = evaluator-feasible, lower F1 and fewer sorties than the base. F2 may rise: the solution is offered to Pareto-ES and the final set decides."],
    ["On failure", "No customer placement → attempt ends without FE. Otherwise the FE is spent, the base stays the working solution, the attempt's states are discarded and its route is marked seen."],
    ["Next step", "After a success the new solution is the base and its smallest sortie is tried; after a failure the next sortie of the same base."],
    ["Output", "Successful eliminations (offered to Pareto-ES); attempt records."],
  ] },
  { id: "A2", name: "A2 — Load-aware order", rows: [
    ["Purpose", "Spend FE first on insertions that keep the payload feasible and are cheap in F2."],
    ["Activation", "EGECS rule B on evaluator-feasible seeds (an infeasible seed keeps the CV-reducing search); also orders the A1 phase."],
    ["Pruning", "An insertion that puts the receiving sortie over K2 is not evaluated (it can never be model-feasible); the chain may continue from it by ejecting a customer that repairs K2."],
    ["Ranking", "Insertions of one ejected customer by (within K2, no estimated timing violation, estimated ΔF2, peak load, original order); customers to eject by (repairs K2, largest estimated F2 saving, plain rule)."],
    ["Estimate", "ΔF2 ≈ 0.001 · Δ(sortie energy: flight + hover with the changing load) + 0.1286 · Δ(truck km when a satellite starts / stops receiving deliveries), from the base's satellite ready times and θ."],
    ["Acceptance", "Unchanged: F1, F2 and feasibility always come from the evaluator on the decoded solution. A2 only orders."],
  ] },
  { id: "V1", name: "V1 — Global F2 order", rows: [
    ["Purpose", "Let low-F2 moves of any start customer be tried first."],
    ["Activation", "EGECS rule D on evaluator-feasible seeds."],
    ["Candidate set", "All depth-1 candidates of the search (all start customers × their insertions), the same set as the plain search."],
    ["Ranking", "Once, globally, by (within K2, no estimated timing / battery violation of the changed sorties, estimated ΔF2 of the whole move — removal and insertion — plain order). Depth-2 continuations follow their parents."],
    ["Difference to A2", "A2 reorders only the ~2K insertions of one ejected customer; V1 orders across customers."],
    ["Acceptance", "Unchanged; nothing is added, pruned or evaluated differently."],
  ] },
];

function Mechanisms({ d, sub }: { d: PData; sub?: string }) {
  const sel = MECHS.some((x) => x.id === sub) ? sub! : "A1";
  const m = MECHS.find((x) => x.id === sel)!;
  const a1 = d.a1;
  return (
    <div>
      <div className="flex gap-0 mb-4 border border-sage w-fit" role="radiogroup" aria-label="Mechanism">
        {MECHS.map((x) => <button key={x.id} role="radio" aria-checked={sel === x.id} onClick={() => go("proposed", "mechanisms", x.id)}
          className={`px-4 py-1.5 text-[13.5px] cursor-pointer ${sel === x.id ? "bg-sage text-white font-semibold" : "bg-panel text-graphite hover:bg-nav"}`}>{x.name}</button>)}
      </div>
      <p className="text-[13.5px] mb-2 max-w-[1050px]"><b>{m.name}.</b> {m.rows[0][1]}</p>
      <Disclosure title={`${m.id} rules in detail`} summary={m.rows.slice(1).map((r) => r[0]).join(" · ")} tone="sage"
        id={`rules-${m.id}`}>
        <KV items={m.rows} />
        <Sources items={[{ path: PM + (sel === "A1" ? "route_elimination.py" : "ejection_chain.py"), note: sel === "A1" ? "module docstring" : `rule ${sel === "A2" ? "B" : "D"}` }, { path: PM + "oc_estimate.py" }]} />
      </Disclosure>
      <div className="mt-4">
        {sel === "A1" && <A1View />}
        {sel === "A2" && <A2View />}
        {sel === "V1" && <V1View />}
      </div>
      {sel === "A1" && <Grid cols={2}>
        <Section title="A1 in the benchmark (group C, Proposed runs)" sources={[a1.source, d.a1_validation.source]}>
          <DataTable rows={[
            { k: "Elimination attempts (each = one target sortie)", v: fmt(a1.attempts) },
            { k: "FE spent by the A1 phase", v: fmt(a1.elimination_fe) },
            { k: "Successful eliminations", v: `${fmt(a1.successful_eliminations)} (${pct((100 * a1.successful_eliminations) / a1.attempts, 2)} of attempts)` },
            { k: "Runs with ≥ 1 success", v: frac(a1.runs_with_success, a1.runs) },
            { k: "Final Pareto points from an elimination", v: fmt(a1.points_from_elimination) },
            { k: "… re-validated by D5 (evaluator + model)", v: `${fmt(d.a1_validation.pass_after)} / ${fmt(d.a1_validation.rows)} PASS` },
          ]} cols={[{ key: "k", label: "Measure" }, { key: "v", label: "Value", num: true }]} />
        </Section>
        <Section title="Counter meanings">
          <Note kind="warn">Attempts and successes are counted by the A1 phase. The chain-rule counter <code>routes_removed</code> of the EGECS statistics counts
            sorties removed by any evaluated chain candidate, feasible or not, and is not a count of successful eliminations. The D2 records keep
            only final solutions, so the before-solutions of these {fmt(a1.points_from_elimination)} points are not stored (DR26); the 12 before / after
            records above and below come from the seeds 1–6 development runs (D7/D8).</Note>
        </Section>
      </Grid>}
      {sel !== "A1" && <Section title="Evidence available">
        <Note kind="limit">There are no per-operation records and no controlled experiment for {sel}: the final runs use A1, A2 and V1 together,
          and the effect of the ordering on individual operations is not stored (DR26). The example above is an Illustrative Example computed
          on request, not an ablation. The development comparisons are summarised in Ablation Analysis. No individual gain is attributed to {sel} here.</Note>
      </Section>}
      {sel === "A1" && <A1Examples d={d} />}
    </div>
  );
}

function A1Examples({ d }: { d: PData }) {
  const opt = useMemo(() => {
    const rows = d.a1_examples;
    return {
      xAxis: { type: "value", ...axis("F1 (fixed cost)"), scale: true },
      yAxis: { type: "value", ...axis("F2 (operational cost)", { nameGap: 40 }), scale: true },
      grid: { left: 60, right: 20, top: 20, bottom: 44 },
      tooltip: { trigger: "item", formatter: (p: any) => p.data.tip },
      series: [{ type: "line", data: [], showSymbol: false },
        ...rows.map((r) => ({ type: "line", symbol: "circle", symbolSize: 8, lineStyle: { color: COLORS.proposed, width: 1.5 },
          itemStyle: { color: COLORS.proposed, borderColor: "#fbfaf6", borderWidth: 2 },
          data: [{ value: [r.f1_before, r.f2_before], tip: `${r.a1_id} before: F1 ${r.f1_before}, F2 ${fmt(r.f2_before, 4)}, ${r.drone_routes_before} sorties` },
            { value: [r.f1_after, r.f2_after], tip: `${r.a1_id} after: F1 ${r.f1_after}, F2 ${fmt(r.f2_after, 4)}, ${r.drone_routes_after} sorties` }] }))],
    };
  }, [d]);
  return (
    <Section title="Recorded before / after eliminations (seeds 1–6 development records)" tone="sage" sources={[d.a1_examples_source]}>
      <Grid cols={2}>
        <DataTable dense rows={d.a1_examples} cols={[
          { key: "a1_id", label: "ID" }, { key: "instance", label: "Instance" }, { key: "seed", label: "Seed", num: true },
          { key: "drone_routes_before", label: "Sorties", render: (r) => `${r.drone_routes_before} → ${r.drone_routes_after}` },
          { key: "f1_before", label: "F1", render: (r) => `${fmt(r.f1_before, 2)} → ${fmt(r.f1_after, 2)}` },
          { key: "f2_before", label: "F2", render: (r) => `${fmt(r.f2_before, 4)} → ${fmt(r.f2_after, 4)}` },
          { key: "after_in_final_pareto", label: "After in final front", render: (r) => r.after_in_final_pareto ? "yes" : "no" }]} />
        <div>
          <Chart option={opt} height={300} label="A1 eliminations: before and after in objective space" />
          <p className="text-[12.5px] text-ink-2">Each segment joins a base solution (right, higher F1) and its eliminated solution. F1 always falls by one
            sortie's cost; F2 rises in {d.a1_examples.filter((r) => r.f2_after > r.f2_before).length} of {d.a1_examples.length} cases (trade-off, not a dominance gain).</p>
        </div>
      </Grid>
    </Section>
  );
}

/* ------------------------------------------------------------------ stopping */
function Stopping({ d }: { d: PData }) {
  const b = d.budget, es = d.es;
  const bars = useMemo(() => ({
    grid: { left: 130, right: 30, top: 26, bottom: 40 },
    legend: { top: 0, right: 0 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    xAxis: { type: "value", max: 2000, ...axis("Function evaluations (FE)") },
    yAxis: { type: "category", data: ["Proposed (measured mean)", "Proposed (maximum)", "Original DSDE"], axisLabel: { color: COLORS.ink2 }, axisLine: { lineStyle: { color: "#9aa09c" } } },
    series: [
      { name: "DSDE FE", type: "bar", stack: "fe", barWidth: 16, itemStyle: { color: COLORS.original }, data: [b.dsde_fe, b.dsde_fe, b.original_fe] },
      { name: "Local FE", type: "bar", stack: "fe", barWidth: 16, itemStyle: { color: COLORS.proposed }, data: [b.measured_local_fe_mean, b.local_fe_budget, 0] },
    ],
  }), [b]);
  const rt = Object.fromEntries(d.runtime_rows.map((r) => [r.metric, r]));
  return (
    <div>
      <Grid cols={2}>
        <Section title="FE budget" tone="blue" sources={[d.yaml_source, es.source]}>
          <DataTable rows={[
            { k: "Original DSDE", v: `${b.original_fe} FE`, n: "N = 20, 100 generations" },
            { k: "Proposed — DSDE phase", v: `${b.dsde_fe} FE`, n: "dsde_fraction 0.5 of the total" },
            { k: "Proposed — local search", v: `≤ ${b.local_fe_budget} FE`, n: `≤ ${b.max_evals_per_seed} per seed; unused FE are not given back to DSDE` },
            { k: "Proposed — total", v: `≤ ${b.total_fe} FE`, n: `measured mean ${fmt(b.measured_total_fe_mean, 1)} FE over ${es.runs} runs` },
            { k: "Population size", v: String(b.N), n: "both methods" },
            { k: "Pareto-ES target", v: String(b.target), n: "local active-set size" },
          ]} cols={[{ key: "k", label: "Item" }, { key: "v", label: "Value", num: true }, { key: "n", label: "Note" }]} />
          <Chart option={bars} height={170} label="FE budget of the two methods" />
        </Section>
        <Section title="Stopping rule (pareto_es.py)" tone="sage" sources={[{ path: PM + "pareto_es.py" }]}>
          <ol className="text-[13px] pl-5 m-0 space-y-1">
            <li>Same route as an earlier candidate → <i>duplicate_route</i>; not evaluated, no budget.</li>
            <li>Evaluate (one FE).</li>
            <li>Not evaluator-feasible → <i>infeasible</i> (still used as a search state).</li>
            <li>Same (F1, F2) as an active member (relative tolerance 1e-9) → <i>duplicate_objectives</i>.</li>
            <li>Dominated by an active member → <i>dominated</i>.</li>
            <li>Otherwise <i>accepted</i>; active members it dominates are removed.</li>
          </ol>
          <p className="text-[13px] mt-2">Stop when the active set holds 3 members (<b>pareto_target</b>), when 1000 local FE are used (<b>fe_budget</b>), or when
            every seed is exhausted (<b>exhausted</b>). DSDE routes are never counted (include_seed_in_pareto = false).</p>
          <Note>The counter is local: an accepted point may later be equal to or dominated by a DSDE point when both are merged into the final
            set. Reaching the target is therefore not the same as adding 3 points to the final Pareto set.</Note>
        </Section>
      </Grid>
      <ESView />
      <Section title={`Stop reasons in the benchmark (group C, ${es.runs} Proposed runs)`} tone="sage" sources={[es.source]}>
        <DataTable rows={Object.entries(es.by_reason).map(([k, v]) => ({ reason: k, ...v }) as Row)} cols={[
          { key: "reason", label: "Stop reason" }, { key: "runs", label: "Runs", render: (r) => frac(r.runs, es.runs) },
          { key: "local_fe_mean", label: "Mean local FE", num: true, digits: 1 }, { key: "total_fe_mean", label: "Mean total FE", num: true, digits: 1 },
          { key: "final_new_points_mean", label: "Mean final points from local search", num: true, digits: 2 }]} />
        <H3>By customer level</H3>
        <DataTable rows={es.levels} cols={[{ key: "customers", label: "Customers", num: true }, { key: "runs", label: "Runs", num: true },
          { key: "pareto_target", label: "pareto_target", num: true }, { key: "fe_budget", label: "fe_budget", num: true }, { key: "exhausted", label: "exhausted", num: true },
          { key: "local_fe_mean", label: "Mean local FE", num: true, digits: 1 }, { key: "unused_fe_mean", label: "Mean unused FE", num: true, digits: 1 }]} />
        {rt.runtime_s && rt.dsde_time_s && <Note kind="info" title="Runtime">Mean total runtime {fmt(rt.runtime_s.orig_mean_pairs, 1)} s (Original) vs
          {" "}{fmt(rt.runtime_s.prop_mean_pairs, 1)} s (Proposed); the DSDE phase alone takes {fmt(rt.dsde_time_s.prop_mean_pairs, 1)} s of it. Most of the
          runtime difference comes from the halved DSDE budget, not from early stopping; runs stopped by the target also save local FE. Measured with
          6 parallel workers (L11).</Note>}
      </Section>
    </div>
  );
}

/* ------------------------------------------------------------------ feasibility & configuration */
function Feasibility({ d }: { d: PData }) {
  const feas = d.headline.find((r) => r.metric === "feasible");
  const f2 = d.headline.find((r) => r.metric === "f2");
  return (
    <div>
      <Grid cols={2}>
        <Section title="Feasibility and acceptance">
          <DataTable rows={[
            { s: "Final feasibility (protocol B)", r: "source evaluator c1..c4 ≤ 0, original time windows, θ = 5" },
            { s: "Relaxed windows", r: "used only inside the DSDE search; never for acceptance. A relaxed CV is never reported as feasible." },
            { s: "Local candidate accepted into the active set", r: "evaluator-feasible + drone-capacity guard, distinct objective vector, non-dominated in (F1, F2)" },
            { s: "Independent model check", r: "route_validation.validate_solution (Eq. 3–41) on every candidate; stored, never used to accept" },
            { s: "Pareto dominance", r: "(F1, F2) minimisation with relative tolerance 1e-9" },
            { s: "Final set", r: "(F1, F2) Pareto set of the pool members feasible under protocol B, one entry per objective vector" },
          ]} cols={[{ key: "s", label: "Stage", width: "260px" }, { key: "r", label: "Rule" }]} />
          <Eq t="\text{feasible}(\mathbf{x}) \iff \max(c_1,c_2,c_3,c_4) \le 0\quad\text{(original windows)}" />
          <Eq t="\mathbf{a} \prec \mathbf{b} \iff a_k \le b_k\ \forall k \,\wedge\, \exists k: a_k < b_k" />
        </Section>
        <Section title="K2 exception found by the D5 audit" sources={[d.k2.source]}>
          <Note kind="limit">One accepted solution, <code>{d.k2.solution_id}</code>, has one sortie loaded with 11 kg (K2 = 10 kg). It comes from the
            DSDE phase (the source relocate search inside the decoder) and passed because the source evaluator never sets c1 (DR04, DR24). It is
            excluded from all verified results; no absolute constraint-safety claim is made for the source evaluator.</Note>
          <DataTable dense rows={d.k2.rows} cols={[{ key: "subset", label: "Subset" }, { key: "metric", label: "Metric" },
            { key: "d3_pct_mean_instances_before", label: "D3 Δ % before", num: true, digits: 2 }, { key: "d3_pct_mean_instances_after", label: "after", num: true, digits: 2 },
            { key: "d4_significant_holm_after", label: "Decision unchanged", render: (r) => r.d4_significant_holm_before === r.d4_significant_holm_after ? "yes" : "no" }]} />
        </Section>
      </Grid>
      <Section title="Final configuration" sources={[d.config_source, d.yaml_source]}>
        <DataTable rows={d.config_rows} cols={[{ key: "group", label: "Group", width: "90px" }, { key: "parameter", label: "Parameter", width: "300px" },
          { key: "value", label: "Value", render: (r) => String(r.value) }, { key: "note", label: "Note" }]} />
      </Section>
      <Grid cols={2}>
        <Section title="Strengths" tone="sage">
          <ul className="text-[13px] m-0 pl-5 space-y-1">
            {f2 && <li>F2 lower in {f2.wins} of {f2.n_pairs_eligible} both-feasible seed pairs ({f2.ties} ties); significant after Holm correction (group C).</li>}
            <li>More non-dominated feasible solutions per run and lower minimum CV (significant).</li>
            <li>Lower FE use and runtime: half of the DSDE budget, and early stopping in {d.es.stop_reasons.pareto_target ?? 0} of {d.es.runs} runs.</li>
            <li>DSDE, evaluator and feasibility rule unchanged; every accepted solution re-validated against the model.</li>
          </ul>
        </Section>
        <Section title="Limitations" tone="rose">
          <ul className="text-[13px] m-0 pl-5 space-y-1">
            {feas && <li>{feasSentence(feas)}</li>}
            <li>F1, HV and IGD+ differences not significant; A1 lowers F1 but often raises F2.</li>
            <li>A1, A2 and V1 act only on evaluator-feasible seeds; infeasible runs depend on the plain CV-reducing search.</li>
            <li>Individual effects of A2 and V1 are not isolated by a controlled experiment.</li>
            <li>θ = 5 source evaluator (queue stricter than Eq. 25); a θ = 0 configuration exists only as a branch alternative.</li>
          </ul>
        </Section>
      </Grid>
    </div>
  );
}
