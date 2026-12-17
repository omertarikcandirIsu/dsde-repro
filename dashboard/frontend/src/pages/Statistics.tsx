import { useMemo, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt, NA } from "../lib/format";
import { Chart, COLORS, forestOption } from "../components/Chart";
import { DataTable, Disclosure, ErrorBox, KV, Loading, Note, PageHeader, Section, Segmented, Select, Tabs, Tag } from "../components/ui";
import { METRIC_LABEL } from "./Ablation";

const TABS = [
  { id: "overview", label: "Statistical Overview" },
  { id: "interactive", label: "Interactive Analysis" },
  { id: "robustness", label: "Robustness & Scope" },
];
type Stats = { tests: Row[]; sensitivity: Row[]; k2_changes: Row[]; k2_note: string; sources: Src[] };
const METRICS = ["f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "feasible", "total_fe", "runtime_s", "drone_energy_min_f1", "drone_energy_min_f2"];

export function decision(r: Row): { text: string; tone: "ok" | "bad" | "neutral" } {
  if (r.p_holm === null || r.p_holm === undefined) return { text: "not tested", tone: "neutral" };
  if (r.significant_holm === true) return r.effect_direction === "Original better" ? { text: "significant deterioration", tone: "bad" } : { text: "significant improvement", tone: "ok" };
  return { text: "not significant", tone: "neutral" };
}
const Decision = ({ r }: { r: Row }) => { const d = decision(r); return d.tone === "neutral" ? <span className="text-ink-2">{d.text}</span> : <Tag tone={d.tone}>{d.text}</Tag>; };
const hl = (r: Row) => r.pct_hl_estimate === null || r.pct_hl_estimate === undefined ? NA : `${fmt(r.pct_hl_estimate, 2)} % [${fmt(r.pct_ci_low, 2)}, ${fmt(r.pct_ci_high, 2)}]`;

export function Statistics({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "overview";
  const d = useApi<Stats>("/api/ui2/statistics");
  return (
    <div>
      <PageHeader title="Statistical Analysis" scope="D4 final tests on the verified record set (D5 K2 addendum) · 391 tests in Holm families"
        lead="Paired Wilcoxon signed-rank tests of Proposed Method against Original DSDE, with Holm correction inside each test family and rank-biserial effect sizes." />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("statistics", id)} />
      {d.loading && <Loading />}
      {d.error && <ErrorBox error={d.error} />}
      {d.data && active === "overview" && <Overview d={d.data} />}
      {d.data && active === "interactive" && <Interactive d={d.data} />}
      {d.data && active === "robustness" && <Robustness d={d.data} />}
    </div>
  );
}

function TestCols(withSubset = false) {
  return [
    ...(withSubset ? [{ key: "subset", label: "Subset" }] : []),
    { key: "metric", label: "Metric", render: (r: Row) => METRIC_LABEL[r.metric] ?? r.metric },
    { key: "n_units", label: "n", num: true }, { key: "unit", label: "Unit", render: (r: Row) => <span className="text-[12px] text-ink-2">{r.unit}</span> },
    { key: "effect_direction", label: "Direction" },
    { key: "p_value", label: "p", num: true }, { key: "p_holm", label: "p (Holm)", num: true },
    { key: "rank_biserial", label: "r", num: true, digits: 2 }, { key: "hl", label: "HL % [95 % CI]", render: hl },
    { key: "decision", label: "Decision", render: (r: Row) => <Decision r={r} />, sort: (r: Row) => decision(r).text },
  ];
}

function Overview({ d }: { d: Stats }) {
  const prim = d.tests.filter((r) => r.dataset === "C" && r.breakdown === "total");
  const f15 = d.tests.find((r) => r.dataset === "C" && r.breakdown === "customers" && String(r.subset) === "15" && r.metric === "feasible");
  const forest = useMemo(() => forestOption(prim.filter((r) => r.pct_hl_estimate !== null).map((r) => ({
    label: METRIC_LABEL[r.metric] ?? r.metric, est: r.pct_hl_estimate, lo: r.pct_ci_low, hi: r.pct_ci_high, sig: r.significant_holm === true,
    tip: `${r.label}<br/>HL ${fmt(r.pct_hl_estimate, 2)} % [${fmt(r.pct_ci_low, 2)}, ${fmt(r.pct_ci_high, 2)}]<br/>r = ${fmt(r.rank_biserial, 2)} · p(Holm) = ${fmt(r.p_holm, 3)}` })),
    "Hodges–Lehmann % change, positive = Proposed better"), [d.tests]);
  return (
    <>
      <Section title="Primary family C1: full benchmark total (239 problems, seeds 7–9)" sources={d.sources}>
        <DataTable rows={prim} exportName="d4_primary_C1" cols={TestCols()} rowClass={(r) => (r.significant_holm ? "sel" : undefined)} />
        <Note kind="info" title="Significance is not the size of the gain">A Holm-significant test says the paired differences are unlikely to be zero-centred; the practical size is the
          Hodges–Lehmann estimate and the D3 % change. F1, HV and IGD+ show no significant difference overall, so no superiority is claimed for them;
          "not significant" is also not evidence that the methods are equal.</Note>
      </Section>
      <Section title="Effect sizes (C1)" tone="blue">
        <Chart option={forest} height={290} label="Forest plot of the primary tests" />
        <p className="text-[12px] text-ink-2">Filled = Holm-significant. HL % is the median of instance-level % differences and can differ in sign from r for skewed metrics
          (IGD+); the decision uses the Wilcoxon test. Feasibility has no % estimate (rates).</p>
      </Section>
      {f15 && <Section title="Feasibility at 15 customers" tone="rose">
        <KV items={[["Test", `${f15.test} on ${f15.n_units} instances (${f15.units_with_1_2_3_seeds} with 1/2/3 seeds)`],
          ["Result", <>r = {fmt(f15.rank_biserial, 2)}, p = {fmt(f15.p_value, 4)}, p (Holm) = {fmt(f15.p_holm, 3)} — <Decision r={f15} /></>],
          ["Family", f15.holm_family]]} />
        <p className="text-[13px] mt-2">The Proposed Method is feasible less often at 15 customers; this is the one significant deterioration at a customer level.
          <button className="ml-2 text-sage-dark font-semibold cursor-pointer" onClick={() => go("performance", "feasibility")}>Feasibility details →</button></p>
      </Section>}
    </>
  );
}

const BREAKS: Record<string, { value: string; label: string }[]> = {
  C: [{ value: "customers", label: "Customer level (C2)" }, { value: "family", label: "Problem family (C3)" }, { value: "independent_235", label: "Independent 235 (C5)" },
    { value: "family_x_customers", label: "Family × level (C4, exploratory)" }, { value: "total", label: "Total (C1)" }],
  B: [{ value: "total", label: "Total (B2, seed pairs)" }, { value: "instance", label: "Per instance (B1)" }, { value: "session", label: "Per session (B3, runtime)" }],
};

function Interactive({ d }: { d: Stats }) {
  const [ds, setDs] = useState<"C" | "B">("C");
  const [br, setBr] = useState("customers");
  const [metric, setMetric] = useState("f2");
  const [pick, setPick] = useState<Row | null>(null);
  const rows = d.tests.filter((r) => r.dataset === ds && r.breakdown === br);
  const byMetric = rows.filter((r) => r.metric === metric);
  const subsets = [...new Set(rows.map((r) => String(r.subset)))];
  const forest = useMemo(() => forestOption(byMetric.map((r) => ({
    label: String(r.subset), est: r.pct_hl_estimate, lo: r.pct_ci_low, hi: r.pct_ci_high, sig: r.significant_holm === true,
    tip: `${r.subset} · n = ${r.n_units}<br/>HL ${fmt(r.pct_hl_estimate, 2)} %<br/>r = ${fmt(r.rank_biserial, 2)} · p(Holm) = ${fmt(r.p_holm, 3)}${r.na_reason ? "<br/>" + r.na_reason : ""}` })),
    "Hodges–Lehmann % change, positive = Proposed better"), [byMetric]);
  const heat = useMemo(() => {
    const ms = METRICS.filter((m) => rows.some((r) => r.metric === m));
    const data = rows.filter((r) => ms.includes(r.metric)).map((r) => [subsets.indexOf(String(r.subset)), ms.indexOf(r.metric), r.rank_biserial ?? null, r.significant_holm ? "*" : ""]);
    return {
      grid: { left: 170, right: 70, top: 10, bottom: 60 },
      tooltip: { trigger: "item", formatter: (p: any) => `${ms[p.data[1]]} · ${subsets[p.data[0]]}<br/>r = ${fmt(p.data[2], 2)}${p.data[3] ? " (Holm-significant)" : ""}` },
      xAxis: { type: "category", data: subsets, axisLabel: { color: COLORS.ink, interval: 0, rotate: subsets.length > 6 ? 35 : 0, fontSize: 11 }, splitArea: { show: true } },
      yAxis: { type: "category", data: ms.map((m) => METRIC_LABEL[m] ?? m), axisLabel: { color: COLORS.ink }, inverse: true },
      visualMap: { min: -1, max: 1, dimension: 2, calculable: false, orient: "vertical", right: 0, top: 10, itemHeight: 120, text: ["Proposed", "Original"], textStyle: { fontSize: 11, color: COLORS.ink2 },
        inRange: { color: ["#BA6D8B", "#f1dbe4", "#f5f3ed", "#cfe1d6", "#3D7660"] } },
      series: [{ type: "heatmap", data, label: { show: true, formatter: (p: any) => p.data[3], color: "#fff", fontWeight: 700, fontSize: 14 },
        itemStyle: { borderColor: "#fbfaf6", borderWidth: 2 } }],
    };
  }, [rows]);
  return (
    <>
      <Section title="Select a test family" sources={d.sources}
        aside={<div className="flex flex-wrap gap-3 items-end">
          <Segmented label="Data" value={ds} onChange={(v) => { setDs(v); setBr(BREAKS[v][0].value); setPick(null); }} options={[{ value: "C", label: "Group C" }, { value: "B", label: "Group B" }]} />
          <Select label="Breakdown" value={br} all={null} onChange={(v) => { setBr(v); setPick(null); }} options={BREAKS[ds]} />
          <Select label="Metric" value={metric} all={null} onChange={(v) => { setMetric(v); setPick(null); }} options={METRICS.filter((m) => rows.some((r) => r.metric === m)).map((m) => ({ value: m, label: METRIC_LABEL[m] }))} />
        </div>}>
        {br === "family_x_customers" && <Note kind="limit">Family × level cells are exploratory (C4): few pairs per cell, no confirmatory claim.</Note>}
        {ds === "B" && <Note kind="limit">Group B: 4 development problems, seed pairs as units (exploratory). Seeds of one problem are not independent benchmark samples.</Note>}
        <Grid2>
          <div>
            <div className="text-[13px] font-semibold text-graphite mb-1">{METRIC_LABEL[metric]} by subset</div>
            {byMetric.length ? <Chart option={forest} height={Math.max(160, 40 + 30 * byMetric.length)} label="Forest plot by subset" /> : <p className="text-ink-2 text-[13px]">No test for this metric here.</p>}
          </div>
          <div>
            <div className="text-[13px] font-semibold text-graphite mb-1">Rank-biserial r of every test in this family (* = Holm-significant)</div>
            <Chart option={heat} height={Math.max(220, 50 + 28 * METRICS.filter((m) => rows.some((r) => r.metric === m)).length)} label="Effect-size matrix" />
          </div>
        </Grid2>
      </Section>
      <Section title="Tests" tone="blue">
        <DataTable rows={byMetric} exportName={`d4_${ds}_${br}_${metric}`} cols={TestCols(true)} onRowClick={setPick} caption="Click a test for its details and the compared pairs."
          rowClass={(r) => (pick && r.subset === pick.subset && r.metric === pick.metric ? "sel" : undefined)} />
      </Section>
      {pick && <TestDetail r={pick} />}
    </>
  );
}
const Grid2 = ({ children }: { children: React.ReactNode }) => <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">{children}</div>;

function TestDetail({ r }: { r: Row }) {
  const pairs = useApi<{ rows: Row[]; note: string; sources: Src[] }>(
    `/api/ui2/test-pairs?dataset=${r.dataset}&metric=${r.metric}&breakdown=${encodeURIComponent(r.breakdown)}&subset=${encodeURIComponent(String(r.subset))}`);
  return (
    <Section title={`Test detail: ${r.label} · ${r.breakdown} ${r.subset}`} tone="graphite" sources={pairs.data?.sources}>
      <KV items={[["Test", `${r.test ?? NA}${r.p_method ? ` (${r.p_method})` : ""}`], ["Unit", `${r.unit}; n = ${r.n_units} (${r.n_pairs_used} seed pairs used)`],
        ["Holm family", `${r.holm_family} (${r.family_size ?? NA} tests)`], ["p / p (Holm)", `${fmt(r.p_value, 4)} / ${fmt(r.p_holm, 4)}`],
        ["Effect", `r = ${fmt(r.rank_biserial, 3)} (${r.effect_magnitude ?? NA}), ${r.effect_direction ?? NA}`], ["HL % [95 % CI]", hl(r)],
        ["Difference (Proposed − Original)", `mean ${fmt(r.mean_difference, 4)}, median ${fmt(r.median_difference, 4)}`],
        ["Interpretation", r.interpretation ?? NA], ...(r.na_reason ? [["N/A reason", r.na_reason] as [string, string]] : []),
        ...(r.excluded_pairs && r.excluded_pairs !== "none" ? [["Excluded", r.excluded_pairs] as [string, string]] : [])]} />
      <Disclosure title="Compared seed pairs" summary={pairs.data ? `${pairs.data.rows.length} stored pairs · ${pairs.data.rows.filter((x) => x.eligible).length} eligible` : "loading"}>
        {pairs.data && <>
          <p className="text-[12.5px] text-ink-2 mb-1">{pairs.data.note}</p>
          <DataTable rows={pairs.data.rows} pageSize={15} dense exportName={`pairs_${r.metric}_${r.subset}`} cols={[
            { key: "instance", label: "Instance" }, { key: "seed", label: "Seed", num: true }, { key: "feas_case", label: "Feasibility" },
            { key: "original", label: "Original DSDE", num: true, digits: 4 }, { key: "proposed", label: "Proposed", num: true, digits: 4 },
            { key: "eligible", label: "Eligible" }, { key: "verdict", label: "Verdict" }]} />
        </>}
      </Disclosure>
    </Section>
  );
}

function Robustness({ d }: { d: Stats }) {
  const fams = Object.entries(d.tests.reduce((a: Record<string, number>, r) => { a[r.holm_family] = (a[r.holm_family] ?? 0) + 1; return a; }, {}))
    .map(([f, n]) => ({ family: f, tests: n, sig: d.tests.filter((r) => r.holm_family === f && r.significant_holm).length }));
  return (
    <>
      <Section title="Test families and Holm correction" sources={d.sources}>
        <DataTable rows={fams} exportName="d4_holm_families" cols={[{ key: "family", label: "Holm family" }, { key: "tests", label: "Tests", num: true }, { key: "sig", label: "Holm-significant", num: true }]} />
        <p className="text-[12.5px] text-ink-2 mt-1">Holm correction is applied inside each family as in D4; no p-value is recomputed or re-corrected here, and no new test is formed from filters.</p>
      </Section>
      <Section title="Independent 235 vs full 239 (C1 metrics)" tone="blue">
        <DataTable rows={d.sensitivity} exportName="sensitivity_independent_235" cols={[
          { key: "metric", label: "Metric", render: (r) => METRIC_LABEL[r.metric] ?? r.metric }, { key: "r_239", label: "r (239)", num: true, digits: 3 }, { key: "r_235", label: "r (235)", num: true, digits: 3 },
          { key: "p_holm_239", label: "p Holm (239)", num: true }, { key: "p_holm_235", label: "p Holm (235)", num: true },
          { key: "same_decision", label: "Same decision", render: (r) => r.same_decision ? <Tag tone="ok">yes</Tag> : <Tag tone="bad">no</Tag> }]} />
      </Section>
      <Section title="Effect of the K2 exclusion on the tests" tone="rose">
        <p className="text-[13px] mb-2">{d.k2_note} Of the 391 tests, 0 changed their decision (raw significance, Holm significance or direction); the rows below list tests whose values changed.</p>
        <DataTable rows={d.k2_changes} dense exportName="k2_test_changes" cols={[
          { key: "holm_family", label: "Family" }, { key: "subset", label: "Subset" }, { key: "metric", label: "Metric" },
          { key: "p_holm_before", label: "p Holm before", num: true }, { key: "p_holm_after", label: "after", num: true },
          { key: "rank_biserial_before", label: "r before", num: true, digits: 3 }, { key: "rank_biserial_after", label: "after", num: true, digits: 3 },
          { key: "decision_changed", label: "Decision changed" }]} />
      </Section>
    </>
  );
}
