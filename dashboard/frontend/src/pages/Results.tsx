import { useMemo, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt, NA } from "../lib/format";
import { Chart, COLORS, axis, forestOption } from "../components/Chart";
import { DataTable, Disclosure, ErrorBox, Fact, Grid, Loading, Note, PageHeader, Section, Segmented, Tabs, Tag } from "../components/ui";

const TABS = [
  { id: "main", label: "5.1 Main Findings" },
  { id: "scale", label: "5.2 Scale, Family & Seeds" },
  { id: "tradeoffs", label: "5.3 Trade-offs" },
  { id: "mechanisms", label: "5.4 Mechanisms" },
  { id: "limitations", label: "5.5 Limitations" },
];
const C = "C full benchmark, seeds 7-9 (239 problems)";
const B = "B representative, seeds 1-8 (4 Ca1-2,3 problems; not independent)";
const NAME: Record<string, string> = { f1: "F1 fixed cost", f2: "F2 operational cost", hv: "Hypervolume", igd_plus: "IGD+", unique_pareto: "Pareto solutions", feasible: "Feasible run",
  cv: "Minimum CV", total_fe: "Total FE", runtime_s: "Runtime", drone_energy_min_f1: "Drone energy (min-F1)", drone_energy_min_f2: "Drone energy (min-F2)" };

type O = { master: Row[]; ablation: Row[]; attribution: Row[]; phase: Row[]; group_a_historical: Row[]; limitations: Row[]; final_configuration: Row[]; sources: Src[] };

export function Results({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "main";
  const o = useApi<O>("/api/ui3/outcomes");
  const st = useApi<{ tests: Row[] }>("/api/ui2/statistics");
  return (
    <div>
      <PageHeader title="Results & Discussion" scope="verified D2 records · D3 comparisons · D4 tests (391) · D9 master results"
        lead="Original DSDE (2000 FE) against the Proposed Method (1000 DSDE FE + at most 1000 local FE), θ = 5, protocol B. Main evidence: group C, 239 problems, seeds 7-9." />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("results", id)} />
      {(o.loading || st.loading) && <Loading what="results" />}
      {(o.error || st.error) && <ErrorBox error={o.error ?? st.error} />}
      {o.data && st.data && active === "main" && <Main o={o.data} tests={st.data.tests} />}
      {o.data && st.data && active === "scale" && <Scale o={o.data} />}
      {o.data && active === "tradeoffs" && <Tradeoffs o={o.data} />}
      {o.data && active === "mechanisms" && <Mechanisms o={o.data} />}
      {o.data && active === "limitations" && <Limitations o={o.data} />}
    </div>
  );
}

const pick = (rows: Row[], group: string, breakdown: string, subset: string, metric: string) =>
  rows.find((r) => r.group === group && r.breakdown === breakdown && String(r.subset) === subset && r.metric === metric);

function sig(r?: Row) {
  if (!r || r.p_holm == null) return <Tag>no test</Tag>;
  return r.significant_holm ? <Tag tone="ok">significant (Holm)</Tag> : <Tag tone="warn">not significant</Tag>;
}

// ------------------------------------------------------------------ 5.1
function Main({ o, tests }: { o: O; tests: Row[] }) {
  const metrics = ["f2", "f1", "hv", "igd_plus", "unique_pareto", "feasible", "cv", "runtime_s", "total_fe"];
  const rows = metrics.map((m) => {
    const r = pick(o.master, C, "total", "TOTAL", m) ?? {};
    const t = tests.find((x) => x.dataset === "C" && x.breakdown === "total" && String(x.subset) === "TOTAL" && x.metric === m) ?? {};
    return { metric: NAME[m] ?? m, key: m, better: r.better, pairs: r.n_pairs_eligible, inst: r.pct_of_instance_means, med: r.pct_median_pairs, hl: t.pct_hl_estimate, lo: t.pct_ci_low, hi: t.pct_ci_high,
      wtl: r.wins != null ? `${r.wins} / ${r.ties} / ${r.losses}` : NA, r: t.rank_biserial, mag: t.effect_magnitude, p: r.p_holm, s: r, ctx: r.runtime_context };
  });
  const f2 = rows[0];
  const forest = rows.filter((r) => ["f2", "f1", "hv", "igd_plus", "cv", "runtime_s"].includes(r.key) && r.hl != null)
    .map((r) => ({ label: r.metric, est: r.hl, lo: r.lo, hi: r.hi, sig: !!r.s.significant_holm }));
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value={`${fmt(f2.inst, 2)} %`} label="F2 lower: % of instance means" scope={`paired median ${fmt(f2.med, 2)} % · HL ${fmt(f2.hl, 2)} % [${fmt(f2.lo, 2)}, ${fmt(f2.hi, 2)}]`} tone="sage" />
        <Fact value={`r = ${fmt(f2.r, 2)}`} label="F2 effect size (rank-biserial)" scope={`${f2.mag}; Holm p = ${fmt(f2.p, 2)}; W/T/L ${f2.wtl}`} tone="sage" />
        <Fact value={`${fmt(rows[7].inst, 1)} %`} label="runtime lower (instance means)" scope={`${rows[7].ctx}; mostly the DSDE budget cut`} tone="blue" />
        <Fact value={`${fmt(rows[1].inst, 2)} %`} label="F1: no significant change" scope={`W/T/L ${rows[1].wtl}; HV and IGD+ also not significant`} tone="rose" />
      </Grid>
      <Note kind="info" title="Three different numbers">
        <b>% of instance means</b> = (O − P) / O of the means over instances (D3). <b>Paired median %</b> = median of the per-seed-pair changes. <b>HL estimate</b> with its 95 % interval and the
        <b> rank-biserial r</b> come from the D4 Wilcoxon test on instance units. Positive % = Proposed better in the metric's own direction. F2: 1.88 % (instance means) and 2.47 % (paired median) are both correct; they summarise different things.
      </Note>
      <Section title="Group C, total: all primary metrics" sources={o.sources.slice(0, 1)}>
        <DataTable rows={rows} dense exportName="results_main_C_total" cols={[{ key: "metric", label: "Metric" }, { key: "better", label: "Better" }, { key: "pairs", label: "Pairs", num: true },
          { key: "inst", label: "% instance means", num: true, digits: 2 }, { key: "med", label: "Paired median %", num: true, digits: 2 }, { key: "hl", label: "HL %", num: true, digits: 2 },
          { key: "ci", label: "95 % CI", render: (r) => (r.lo == null ? NA : `[${fmt(r.lo, 2)}, ${fmt(r.hi, 2)}]`) }, { key: "wtl", label: "W / T / L" },
          { key: "r", label: "r", num: true, digits: 3 }, { key: "mag", label: "Size" }, { key: "p", label: "p Holm", render: (r) => (r.p == null ? NA : Number(r.p) < 1e-4 ? Number(r.p).toExponential(1) : fmt(r.p, 4)) },
          { key: "sig", label: "Decision", render: (r) => sig(r.s) }]} />
        <p className="text-[12px] text-ink-3 mt-1">Pairs: F1, F2, HV and IGD+ use the 213 seed pairs where both runs are feasible; the others use all 717 pairs. Runtime is wall-clock time of D2 with 6 parallel workers.</p>
      </Section>
      <Section title="Effect estimates with 95 % intervals (HL, % change; positive = Proposed better)">
        <Chart label="Hodges–Lehmann estimates of the % change" height={250} option={forestOption(forest, "% change (positive = Proposed better)")} />
      </Section>
    </div>
  );
}

// ------------------------------------------------------------------ 5.2
function Scale({ o }: { o: O }) {
  const [metric, setMetric] = useState("f2");
  const by = (bd: string) => o.master.filter((r) => r.group === C && r.breakdown === bd && r.metric === metric);
  const lv = by("customers"), fam = by("family");
  const ind = pick(o.master, C, "independent_235", "TOTAL", metric), tot = pick(o.master, C, "total", "TOTAL", metric), bt = pick(o.master, B, "total", "TOTAL", metric);
  const bars = (rs: Row[], cat: string) => ({
    grid: { left: 52, right: 14, top: 20, bottom: 36 }, tooltip: { trigger: "axis" }, legend: { top: 0, right: 0, textStyle: { fontSize: 11 } },
    xAxis: { type: "category", data: rs.map((r) => String(r.subset)), name: cat, nameLocation: "middle", nameGap: 24 }, yAxis: axis("% (positive = Proposed better)"),
    series: [{ type: "bar", name: "% of instance means", data: rs.map((r) => r.pct_of_instance_means), itemStyle: { color: COLORS.proposed }, barMaxWidth: 22 },
      { type: "bar", name: "paired median %", data: rs.map((r) => r.pct_median_pairs), itemStyle: { color: COLORS.blue }, barMaxWidth: 22 }],
  });
  const cmp = [["C total (239 problems, seeds 7-9)", tot], ["Independent 235 (seeds 7-9)", ind], ["B (4 Ca1-2,3 problems, seeds 1-8; not independent)", bt]].map(([g, r]: any) => ({
    group: g, pairs: r?.n_pairs_eligible, inst: r?.pct_of_instance_means, med: r?.pct_median_pairs, wtl: r ? `${r.wins} / ${r.ties} / ${r.losses}` : NA, p: r?.p_holm, s: r }));
  return (
    <div>
      <Segmented label="Metric" value={metric} onChange={setMetric} options={["f2", "f1", "hv", "igd_plus", "unique_pareto", "cv", "runtime_s"].map((m) => ({ value: m, label: NAME[m] }))} />
      <Grid cols={2} className="mt-4">
        <Section title={`${NAME[metric]} by number of customers (C)`}><Chart label="by customers" height={240} option={bars(lv, "customers")} /></Section>
        <Section title={`${NAME[metric]} by family (C)`}><Chart label="by family" height={240} option={bars(fam, "family")} /></Section>
      </Grid>
      <DataTable rows={[...lv, ...fam]} dense exportName={`results_scale_${metric}`} cols={[{ key: "breakdown", label: "Breakdown" }, { key: "subset", label: "Subset" }, { key: "n_pairs_eligible", label: "Pairs", num: true },
        { key: "pct_of_instance_means", label: "% instance means", num: true, digits: 2 }, { key: "pct_median_pairs", label: "Paired median %", num: true, digits: 2 },
        { key: "wtl", label: "W / T / L", render: (r) => `${r.wins} / ${r.ties} / ${r.losses}` }, { key: "p_holm", label: "p Holm", num: true, digits: 4 }, { key: "sig", label: "Decision", render: (r) => sig(r) }]} />
      <Section title="Seed scopes: C, independent 235 and B">
        <DataTable rows={cmp} dense cols={[{ key: "group", label: "Group" }, { key: "pairs", label: "Pairs", num: true }, { key: "inst", label: "% instance means", num: true, digits: 2 },
          { key: "med", label: "Paired median %", num: true, digits: 2 }, { key: "wtl", label: "W / T / L" }, { key: "p", label: "p Holm", num: true, digits: 4 }, { key: "sig", label: "Decision", render: (r) => sig(r.s) }]} />
        <p className="text-[12.5px] text-ink-2 mt-2">The independent 235 problems (not used during development) give the same direction as the full C set. B repeats seeds 7-8 of C for its 4 problems and is not independent; seeds 1-6 (group A) are development seeds.</p>
      </Section>
      <Disclosure title="Group A, seeds 1-6: historical development figures" summary="per-seed mean % reported during development (D9 master, version ENS001 final verification); not a D3 verified comparison">
        <DataTable rows={o.group_a_historical} dense cols={[{ key: "metric", label: "Figure" }, { key: "orig_mean_pairs", label: "Value", render: (r) => r.pct_of_instance_means ?? r.orig_mean_pairs ?? r.prop_mean_pairs ?? NA }, { key: "source", label: "Source" }]} />
      </Disclosure>
    </div>
  );
}

// ------------------------------------------------------------------ 5.3
function Tradeoffs({ o }: { o: O }) {
  const ms = ["f1", "f2", "unique_pareto", "feasible", "drone_energy_min_f1", "drone_energy_min_f2", "runtime_s"];
  const rows = ms.map((m) => pick(o.master, C, "total", "TOTAL", m)).filter(Boolean) as Row[];
  return (
    <div>
      <Grid cols={3} className="mb-6">
        <Fact value="F2 ↓, F1 ≈" label="cost falls; the fixed-cost objective does not" scope="F1 ties in 110 of 213 pairs" tone="sage" />
        <Fact value="58 / 67" label="pairs where only Proposed / only Original is feasible" scope="feasibility not significant overall; loss at 15 customers" tone="rose" />
        <Fact value="+42 %" label="more Pareto solutions (instance means)" scope="more alternatives, not a better HV" tone="blue" />
      </Grid>
      <Section title="What improves and what does not (C total)" sources={o.sources.slice(0, 1)}>
        <DataTable rows={rows} dense cols={[{ key: "metric", label: "Metric", render: (r) => NAME[r.metric] ?? r.metric }, { key: "better", label: "Better" },
          { key: "orig_mean_pairs", label: "Original (mean of pairs)", num: true, digits: 4 }, { key: "prop_mean_pairs", label: "Proposed (mean of pairs)", num: true, digits: 4 },
          { key: "pct_of_instance_means", label: "% instance means", num: true, digits: 2 }, { key: "wtl", label: "W / T / L", render: (r) => `${r.wins} / ${r.ties} / ${r.losses}` }, { key: "sig", label: "Decision", render: (r) => sig(r) }]} />
      </Section>
      <Note kind="info" title="Route-level trade-off">In the 12 verifiable A1 operations, removing one drone route lowers F1 but can raise hover time, energy and F2. Per-solution routes, payloads and energy are in the <button className="underline" onClick={() => go("simulation", "compare")}>Simulation Lab</button>.</Note>
    </div>
  );
}

// ------------------------------------------------------------------ 5.4
function Mechanisms({ o }: { o: O }) {
  const tot = o.attribution.find((r) => String(r.subset) === "TOTAL") ?? {};
  const steps = [...new Set(o.ablation.map((r) => r.breakdown))];
  const [m, setM] = useState("f2");
  const rows = useMemo(() => o.ablation.filter((r) => r.metric === m), [o, m]);
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value={`${fmt(tot.share_of_saving_from_dsde_budget_cut_pct, 1)} %`} label="of the runtime saving comes from the DSDE budget cut" scope="measured component means (D3)" tone="blue" />
        <Fact value={`${fmt(tot.local_search_cost_as_pct_of_dsde_saving, 2)} %`} label="local search time, as share of that saving" tone="sage" />
        <Fact value={`${fmt(tot.estimate_es_share_of_saving_pct, 2)} %`} label="estimated early-stopping share" scope="estimate, not a measurement" tone="rose" />
        <Fact value="none" label="significant individual A2 or V1 gain" scope="development ablation, seeds 1-6" />
      </Grid>
      <Section title="Development ablation (seeds 1-6, 4 Ca1-2,3 problems)" sources={o.sources.slice(0, 2)} aside={<Segmented label="Metric" value={m} onChange={setM} options={["f2", "f1", "hv", "unique_pareto", "runtime_s"].map((x) => ({ value: x, label: NAME[x] }))} />}>
        <DataTable rows={steps.map((s) => rows.find((r) => r.breakdown === s)).filter(Boolean) as Row[]} dense cols={[{ key: "breakdown", label: "Step" }, { key: "label", label: "Comparison" },
          { key: "pct_of_instance_means", label: "%", num: true, digits: 2 }, { key: "wtl", label: "W / T / L", render: (r) => `${r.wins ?? NA} / ${r.ties ?? NA} / ${r.losses ?? NA}` },
          { key: "p_holm", label: "p", num: true, digits: 3 }]} />
        <p className="text-[12.5px] text-ink-2 mt-2">The development comparisons use 24 runs (4 problems × 6 seeds). A1 + A2 and V1 change F2 by small, non-significant amounts; their per-operation effect is not separable from the stored records (DR26). These are development comparisons; the confirmatory evidence is the whole final method against the Original DSDE on group C (5.1).</p>
      </Section>
      <Section title="Runtime attribution by customer level">
        <DataTable rows={o.attribution} dense cols={[{ key: "subset", label: "Level" }, { key: "pairs", label: "Pairs", num: true }, { key: "runtime_original_mean_s", label: "Original s", num: true, digits: 1 },
          { key: "runtime_proposed_mean_s", label: "Proposed s", num: true, digits: 1 }, { key: "runtime_saving_pct_of_means", label: "Saving %", num: true, digits: 1 },
          { key: "share_of_saving_from_dsde_budget_cut_pct", label: "From DSDE cut %", num: true, digits: 1 }, { key: "estimate_es_share_of_saving_pct", label: "ES share % (estimate)", num: true, digits: 2 }]} />
        <p className="text-[12px] text-ink-3 mt-1">Runtimes are D2 wall-clock seconds with 6 parallel workers; method-internal FE budgets are on the Performance Lab efficiency tab.</p>
      </Section>
    </div>
  );
}

// ------------------------------------------------------------------ 5.5
function Limitations({ o }: { o: O }) {
  const key = [
    ["Feasibility at 15 customers", "Feasible runs at 15 customers: Original 104 / 180, Proposed 76 / 180. Over all levels the feasibility change is not significant (W/T/L 58 / 592 / 67)."],
    ["100 customers", "Only about a third of the 100-customer runs are feasible (Original 60 / 177, Proposed 66 / 177); the F2 change there (0.91 % of instance means) is not significant."],
    ["No F1, HV or IGD+ superiority", "F1, HV and IGD+ do not differ significantly at the total level. The supported gains are F2, the number of Pareto solutions, min CV and runtime."],
    ["Mechanism attribution", "A2 / V1 per-operation effects and A1 before-solutions of D2 are not stored; ES runtime share is an estimate."],
    ["Scope", "One benchmark set (240 instances, 239 used), protocol B, θ = 5, single-truck solutions in all records. No field or industrial validation."],
  ];
  return (
    <div>
      <Section title="Main limitations">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">{key.map(([t, d]) => <div key={t} className="border-l-4 border-rose pl-3 text-[13px]"><div className="font-semibold">{t}</div><div className="text-ink-2">{d}</div></div>)}</div>
      </Section>
      <Section title={`Limitations register (D9, ${o.limitations.length} items)`} sources={o.sources.slice(-2)}>
        <DataTable rows={o.limitations} dense exportName="limitations_register" cols={[{ key: "id", label: "Id" }, { key: "category", label: "Category" }, { key: "limitation", label: "Limitation" },
          { key: "known_effect", label: "Known effect" }, { key: "unknown_effect", label: "Unknown effect" }, { key: "reporting_advice", label: "Reporting advice" }]} />
      </Section>
    </div>
  );
}
