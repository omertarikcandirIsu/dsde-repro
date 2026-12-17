import { useMemo } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { Chart, COLORS, axis } from "../components/Chart";
import { DataTable, Disclosure, ErrorBox, Fact, Grid, KV, Loading, Note, PageHeader, Section, Tabs, Tag } from "../components/ui";

const TABS = [
  { id: "dataset", label: "Benchmark Dataset" },
  { id: "groups", label: "Experimental Groups" },
  { id: "protocol", label: "Algorithm Configuration & Protocol" },
];
const FAMS = ["Ca", "Cb", "Cc", "Cd"];
const LEVELS = [15, 30, 50, 100];
const FAM_COLOR: Record<string, string> = { Ca: "#3D7660", Cb: "#BA6D8B", Cc: "#2C5470", Cd: "#B7924A" };

type Design = { benchmarks: Row[]; duplicates: Row[]; coverage: Row[]; metric_coverage: Row[]; metric_dictionary: Row[];
  final_configuration: Row[]; limitations: Row[]; sources: Src[] };

export function Design({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "dataset";
  const d = useApi<Design>("/api/ui2/design");
  return (
    <div>
      <PageHeader title="Experimental Design" scope="D1 inventory · D2 benchmark · D3/D4 protocol · D9 configuration"
        lead="Benchmark set, experiment groups and the evaluation protocol behind every result in the Performance Lab and Statistical Analysis." />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("design", id)} />
      {d.loading && <Loading />}
      {d.error && <ErrorBox error={d.error} />}
      {d.data && active === "dataset" && <Dataset d={d.data} />}
      {d.data && active === "groups" && <Groups d={d.data} />}
      {d.data && active === "protocol" && <Protocol d={d.data} />}
    </div>
  );
}

function Dataset({ d }: { d: Design }) {
  const b = d.benchmarks;
  const unique = b.filter((r) => r.counted_in_unique_total).length;
  const counts = useMemo(() => FAMS.map((f) => {
    const row: Row = { family: f };
    LEVELS.forEach((l) => { row[l] = b.filter((r) => r.family === f && r.customers === l).length; });
    row.total = b.filter((r) => r.family === f).length;
    row.tw = [...new Set(b.filter((r) => r.family === f).map((r) => r.tw_width_mean))].join(", ");
    row.horizon = (() => { const v = b.filter((r) => r.family === f).map((r) => r.tw_end_max as number); return `${Math.min(...v)}–${Math.max(...v)}`; })();
    return row;
  }), [b]);
  const layouts = [...new Set(b.map((r) => r.layout))].sort();
  const tw = useMemo(() => ({
    legend: { top: 0, right: 0, data: FAMS },
    grid: { left: 56, right: 16, top: 30, bottom: 44 },
    tooltip: { trigger: "item", formatter: (p: any) => `${p.data[2]}<br/>window start ${p.data[0]} · latest due ${p.data[1]}` },
    xAxis: { ...axis("earliest window start (min)"), type: "value", scale: true },
    yAxis: { ...axis("latest due time (min)", { nameGap: 40 }), type: "value", scale: true },
    series: FAMS.map((f) => ({ name: f, type: "scatter", symbolSize: 7, itemStyle: { color: FAM_COLOR[f], opacity: 0.75 },
      data: b.filter((r) => r.family === f).map((r) => [r.tw_start_min, r.tw_end_max, r.instance]) })),
  }), [b]);
  const demand = useMemo(() => ({
    legend: { top: 0, right: 0, data: ["delivery", "pickup"] },
    grid: { left: 56, right: 16, top: 30, bottom: 44 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    xAxis: { ...axis("customers"), type: "category", data: LEVELS.map(String) },
    yAxis: { ...axis("customers per instance (mean)", { nameGap: 40 }), type: "value" },
    series: [["delivery", COLORS.proposed], ["pickup", COLORS.original]].map(([k, c]) => ({ name: k, type: "bar", stack: "t", barWidth: 34,
      itemStyle: { color: c },
      data: LEVELS.map((l) => { const v = b.filter((r) => r.customers === l).map((r) => r[k] as number); return +(v.reduce((a, x) => a + x, 0) / v.length).toFixed(2); }) })),
  }), [b]);
  return (
    <>
      <Section title="Benchmark set" sources={d.sources.slice(0, 4)}>
        <Grid cols={4}>
          <Fact value="240" label="named benchmark files" scope="Ca, Cb, Cc, Cd × index 1–5 × 3 layouts × 4 sizes" />
          <Fact value={unique} label="unique problems" scope="one cross-name duplicate counted once" tone="sage" />
          <Fact value="4" label="customer levels" scope="15, 30, 50, 100 (no 20-customer data)" tone="blue" />
          <Fact value={layouts.length} label="depot–satellite layouts" scope={layouts.map((l) => `(${l})`).join(" ")} tone="rose" />
        </Grid>
      </Section>
      <Section title="Families × customer levels" tone="blue">
        <DataTable rows={counts} tone="blue" exportName="benchmark_family_counts" cols={[
          { key: "family", label: "Family", render: (r) => <span className="font-semibold" style={{ color: FAM_COLOR[r.family] }}>{r.family}</span> },
          ...LEVELS.map((l) => ({ key: String(l), label: `${l} customers`, num: true })),
          { key: "total", label: "Files", num: true },
          { key: "tw", label: "Window width (min)" },
          { key: "horizon", label: "Latest due time (min)" },
        ]} />
        <p className="text-[13px] text-ink-2 mt-2">For a given index, layout and size the four families share coordinates and differ mainly in time windows
          (Cc: 90-minute windows; Ca/Cb/Cd: 20 minutes with different horizons). Every customer is either a delivery or a pickup customer.</p>
        <Note kind="limit" title="Family description">Families are characterised from the data. The D1 comparison with the paper's own family description was not
          verified (D9 L18, DR27); the authors' saved runs and MATLAB problem files cover the Ca family only.</Note>
      </Section>
      <Grid>
        <Section title="Time-window structure by family">
          <Chart option={tw} height={290} label="Time-window start vs latest due time per instance, by family" />
        </Section>
        <Section title="Delivery and pickup customers">
          <Chart option={demand} height={290} label="Mean delivery and pickup customers per instance by customer level" />
        </Section>
      </Grid>
      <Section title="D1 duplicate handling" tone="rose">
        {d.duplicates.map((x) => (
          <KV key={x.content_sha256} items={[["Names", x.instance_names.replace(";", " and ")], ["Counted as", x.unique_problem_id],
            ["Decision", x.decision], ["Content SHA-256", <code className="text-[11.5px]">{String(x.content_sha256).slice(0, 16)}…</code>]]} />
        ))}
        <p className="text-[13px] text-ink-2 mt-2">D2 ran the Ca name only, so Group C has 239 problems × 3 seeds × 2 methods = 1434 runs.</p>
      </Section>
      <Disclosure title="All 240 benchmark files" summary="features from the D1 manifest; export available">
        <DataTable rows={b} pageSize={20} dense exportName="benchmark_inventory" cols={[
          { key: "instance", label: "Instance" }, { key: "family", label: "Family" }, { key: "layout", label: "Layout" },
          { key: "customers", label: "Customers", num: true }, { key: "delivery", label: "Delivery", num: true }, { key: "pickup", label: "Pickup", num: true },
          { key: "demand_total", label: "Total demand (kg)", num: true }, { key: "tw_width_mean", label: "Window (min)", num: true },
          { key: "tw_end_max", label: "Latest due", num: true }, { key: "group", label: "D2 group" },
          { key: "unique_problem_id", label: "Unique id", render: (r) => r.counted_in_unique_total ? r.unique_problem_id : <Tag tone="warn">= {r.unique_problem_id}</Tag> },
        ]} />
      </Disclosure>
    </>
  );
}

/** Scope diagram: benchmarks (rows) × seeds (columns); groups as boxes. */
function ScopeDiagram() {
  const X0 = 250, W = 62, seedX = (s: number) => X0 + (s - 1) * W;
  const rowDev = { y: 52, h: 56 }, rowInd = { y: 132, h: 86 };
  return (
    <svg viewBox="0 0 860 300" className="w-full max-w-[920px]" role="img" aria-label="Experiment groups by benchmark and seed">
      {Array.from({ length: 9 }, (_, i) => i + 1).map((s) => (
        <g key={s}><text x={seedX(s) + W / 2} y={34} textAnchor="middle" fontSize="13" fill="#303634" fontWeight={600}>seed {s}</text>
          <line x1={seedX(s)} x2={seedX(s)} y1={42} y2={226} stroke="#e2e1d9" /></g>
      ))}
      <text x={X0 - 12} y={rowDev.y + 24} textAnchor="end" fontSize="13" fill="#303634" fontWeight={600}>4 development problems</text>
      <text x={X0 - 12} y={rowDev.y + 42} textAnchor="end" fontSize="12" fill="#474e4a">Ca1-2,3 × 15 / 30 / 50 / 100</text>
      <text x={X0 - 12} y={rowInd.y + 38} textAnchor="end" fontSize="13" fill="#303634" fontWeight={600}>235 independent problems</text>
      <text x={X0 - 12} y={rowInd.y + 56} textAnchor="end" fontSize="12" fill="#474e4a">not used during development</text>
      {/* A: dev, seeds 1-6 */}
      <rect x={seedX(1) + 3} y={rowDev.y + 4} width={6 * W - 6} height={rowDev.h - 8} fill="#dfeaf2" stroke="#2C5470" />
      <text x={seedX(1) + 12} y={rowDev.y + 24} fontSize="13" fill="#2C5470" fontWeight={700}>A · 48 runs</text>
      <text x={seedX(1) + 12} y={rowDev.y + 41} fontSize="12" fill="#2C5470">serial, earlier session</text>
      {/* C: all problems, seeds 7-9 */}
      <rect x={seedX(7) + 3} y={rowDev.y + 4} width={3 * W - 6} height={rowInd.y + rowInd.h - rowDev.y - 8} fill="#e3eee7" stroke="#3D7660" />
      <text x={seedX(7) + 12} y={rowInd.y + 30} fontSize="13" fill="#2b5747" fontWeight={700}>C · 1434 runs</text>
      <text x={seedX(7) + 12} y={rowInd.y + 47} fontSize="12" fill="#2b5747">239 problems × 3 seeds</text>
      <text x={seedX(7) + 12} y={rowInd.y + 64} fontSize="12" fill="#2b5747">independent: 1410 runs</text>
      {/* overlap */}
      <rect x={seedX(7) + 6} y={rowDev.y + 8} width={2 * W - 12} height={rowDev.h - 16} fill="url(#hatch)" stroke="#BA6D8B" strokeWidth={1.5} />
      <text x={seedX(7) + W} y={rowDev.y + 32} textAnchor="middle" fontSize="12" fill="#8e4a66" fontWeight={700}>16 shared</text>
      {/* B outline: dev seeds 1-8 */}
      <rect x={seedX(1)} y={rowDev.y} width={8 * W} height={rowDev.h} fill="none" stroke="#303634" strokeWidth={2} strokeDasharray="6 4" />
      <text x={seedX(1)} y={rowDev.y + rowDev.h + 17} fontSize="12.5" fill="#303634" fontWeight={700}>B (dashed) · 64 runs = A (48) + 16 D2 runs of seeds 7–8</text>
      <defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
        <line x1="0" y1="0" x2="0" y2="6" stroke="#BA6D8B" strokeWidth="1.5" opacity="0.6" /></pattern></defs>
      <text x={X0} y={262} fontSize="13" fill="#303634" fontWeight={600}>Unique runs: 1434 (C) + 48 (A) = 1482</text>
      <text x={X0} y={282} fontSize="12" fill="#474e4a">B is not added: its seeds 7–8 runs are the same records as in C; seed 9 is not part of B.</text>
    </svg>
  );
}

function Groups({ d }: { d: Design }) {
  return (
    <>
      <Section title="Scope of the experiment groups" sources={[d.sources[4]]}>
        <ScopeDiagram />
        <Note kind="warn" title="Seeds per problem">Only the 4 development problems have seeds 1–8 (B). The other 235 problems were run with seeds 7–9 only;
          no result in this dashboard uses 8 or 9 seeds for all 239 problems.</Note>
      </Section>
      <Section title="Coverage (D3 table 1)" tone="blue">
        <DataTable rows={d.coverage} tone="blue" exportName="experiment_coverage" cols={[
          { key: "group", label: "Group", width: "220px" }, { key: "benchmarks", label: "Problems", num: true },
          { key: "seeds", label: "Seeds" }, { key: "methods", label: "Methods", num: true },
          { key: "expected_runs", label: "Expected runs", num: true }, { key: "actual_runs", label: "Runs", num: true },
          { key: "missing_runs", label: "Missing", num: true }, { key: "paired_comparisons", label: "Pairs", num: true },
          { key: "note", label: "Note" },
        ]} />
        <Grid cols={4} className="mt-4">
          <Fact value="48" label="Group A runs" scope="development, seeds 1–6" tone="blue" />
          <Fact value="64" label="Group B runs" scope="development, seeds 1–8 (A + 16)" />
          <Fact value="1434" label="Group C runs" scope="239 problems, seeds 7–9" tone="sage" />
          <Fact value="1410" label="independent runs" scope="235 problems, seeds 7–9 (C5 tests)" tone="rose" />
        </Grid>
      </Section>
      <Disclosure title="How the groups are used" summary="C is the main result; B and the independent 235 are supporting views">
        <KV items={[
          ["Group C", "Main benchmark result: D3 comparisons, D4 Holm families C1–C4, D5 validation, D6 figures."],
          ["Independent 235", "C without the 4 development problems (D4 family C5); checks that development problems do not drive the result."],
          ["Group B", "Representative seed robustness on the 4 development problems (exploratory D4 families B1–B3)."],
          ["Group A", "Development history (seeds 1–6); its runtime is from a serial session and is never pooled with D2 runtimes (L11)."],
        ]} />
      </Disclosure>
    </>
  );
}

function Protocol({ d }: { d: Design }) {
  const th0 = useApi<Row>("/api/dsde/theta/0");
  const cfg = d.final_configuration;
  const pick = (g: string) => cfg.filter((r) => r.group === g);
  const dict = d.metric_dictionary.filter((r) => ["f1", "f2", "hv", "igd_plus", "unique_pareto", "feasible", "cv", "total_fe", "runtime_s"].includes(r.metric));
  const runtime = d.metric_coverage.find((r) => String(r.metric).startsWith("runtime"));
  return (
    <>
      <Section title="Compared configurations" sources={[d.sources[7]]}>
        <DataTable rows={[
          { item: "Population size N", o: "20", p: "20" },
          { item: "Function evaluations", o: "2000 (DSDE)", p: "1000 DSDE + at most 1000 local (EGECS)" },
          { item: "Local mechanisms", o: "—", p: "A1 route elimination → EGECS with A2 and V1 ordering" },
          { item: "Early stopping", o: "—", p: "Pareto-ES, target 3 local non-dominated feasible solutions" },
          { item: "Preparation time θ", o: "5 (source queue)", p: "5 (source queue)" },
          { item: "Final set", o: "Protocol B: feasible non-dominated (F1, F2) set at the original windows", p: "same, from DSDE pool and accepted local candidates" },
        ]} cols={[{ key: "item", label: "", width: "190px" }, { key: "o", label: "Original DSDE" }, { key: "p", label: "Proposed Method" }]} />
        <Disclosure title="Full final configuration (D9)" summary={`${cfg.length} parameters with source lines`}>
          {["common", "Original DSDE", "Proposed"].map((g) => (
            <div key={g} className="mb-3"><div className="text-[13px] font-semibold text-graphite mb-1">{g}</div>
              <DataTable rows={pick(g)} dense cols={[{ key: "parameter", label: "Parameter", width: "260px" }, { key: "value", label: "Value", width: "200px" },
                { key: "source", label: "Source" }, { key: "note", label: "Note" }]} /></div>
          ))}
        </Disclosure>
      </Section>
      <Section title="Evaluation protocol" tone="blue">
        <KV items={[
          ["Feasibility", "Evaluator CV = 0 at the original time windows and θ = 5 (protocol B); D5 re-checks every stored solution against the model."],
          ["Pairing", "Original and Proposed runs share instance and seed; a pair is the comparison unit for W/T/L."],
          ["Quality metrics", "F1, F2, HV, IGD+ and energy are compared only on pairs where both runs are feasible."],
          ["HV", "Normalised with the source Problem.optimum rule; the D2 reference point is fixed per instance."],
          ["IGD+", "Against the empirical reference front of the instance (verified points of all its runs)."],
          ["Tests", "Wilcoxon signed-rank on instance means (seeds averaged), Holm correction inside each family, rank-biserial r, Hodges–Lehmann % with CI."],
          ["Runtime", `${runtime?.["C (seeds 7-9)"] ?? "D2, 6 parallel workers"}; ${runtime?.note ?? ""}`],
        ]} />
        <Disclosure title="Metric definitions (D9 metric dictionary)" summary="direction, filter, tie tolerance and where each metric is tested">
          <DataTable rows={dict} dense exportName="metric_dictionary" cols={[{ key: "metric", label: "Metric" }, { key: "label", label: "Label", width: "240px" },
            { key: "better", label: "Better" }, { key: "filter", label: "Pairs used" }, { key: "tie_tolerance", label: "Tie tolerance" },
            { key: "denominator", label: "% denominator" }, { key: "tested_in_D4", label: "D4 test" }]} />
        </Disclosure>
      </Section>
      <Section title="θ = 0 alternative (separate scope)" tone="rose">
        <p className="text-[13px] mb-2">All D2–D9 results above use θ = 5. The θ = 0 runs are a separate experiment on the
          <code className="mx-1">experiment/theta0-transition</code> branch and are never mixed with them.</p>
        {th0.data && <DataTable rows={(th0.data.scopes as Row[]).map((s) => ({ id: s.id, label: s.label, runs: s.runs, source: s.source?.path }))}
          tone="rose" cols={[{ key: "label", label: "θ = 0 scope" }, { key: "runs", label: "Runs", num: true }, { key: "source", label: "Source" }]} />}
        <button className="mt-2 text-[13px] text-sage-dark font-semibold cursor-pointer" onClick={() => go("dsde", "theta")}>Open the θ = 0 / θ = 5 page →</button>
      </Section>
      <Disclosure title="Design limitations (D9 register)" summary={d.limitations.map((l) => l.id).join(", ")}>
        <DataTable rows={d.limitations} dense cols={[{ key: "id", label: "ID" }, { key: "limitation", label: "Limitation" }, { key: "reporting_advice", label: "Reporting" }]} />
      </Disclosure>
    </>
  );
}

