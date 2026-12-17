import { useEffect, useMemo, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt, NA } from "../lib/format";
import { Chart, COLORS, axis } from "../components/Chart";
import { DataTable, Delta, Disclosure, ErrorBox, Fact, Grid, KV, Loading, Note, PageHeader, Section, Segmented, Select, Tabs, Tag } from "../components/ui";
import { METRIC_LABEL } from "./Ablation";

const TABS = [
  { id: "overview", label: "Performance Overview" },
  { id: "explorer", label: "Benchmark & Seed Explorer" },
  { id: "pareto", label: "Solution Quality & Pareto" },
  { id: "feasibility", label: "Feasibility & Violations" },
  { id: "efficiency", label: "Computational Efficiency" },
  { id: "operational", label: "Operational Performance" },
];
const LEVELS = ["15", "30", "50", "100"];
const O = COLORS.original, P = COLORS.proposed;
const CASE_LABEL: Record<string, string> = { both: "Both feasible", only_proposed: "Proposed only", only_original: "Original only", neither: "Both infeasible" };
const CASE_COLOR: Record<string, string> = { both: "#3D7660", only_proposed: "#9cc3ad", only_original: "#BA6D8B", neither: "#c9ccc6" };

export function Performance({ tab, sub }: { tab?: string; sub?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "overview";
  return (
    <div>
      <PageHeader title="Performance Lab" scope="verified D2 records (D5 K2 addendum) · D3 comparisons · D4 tests · D6 / D8 data"
        lead="Original DSDE (2000 FE) against the Proposed Method (1000 DSDE FE + at most 1000 local FE) on the same instances and seeds, θ = 5, protocol B." />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("performance", id)} />
      {active === "overview" && <Overview />}
      {active === "explorer" && <Explorer sub={sub} />}
      {active === "pareto" && <Pareto sub={sub} />}
      {active === "feasibility" && <Feasibility />}
      {active === "efficiency" && <Efficiency />}
      {active === "operational" && <Operational />}
    </div>
  );
}

/* ------------------------------------------------------------------ 5.1 overview */
const GROUPS: [string, string[]][] = [
  ["Solution quality", ["f1", "f2", "hv", "igd_plus"]],
  ["Feasibility", ["feasible", "cv"]],
  ["Pareto set", ["unique_pareto", "n_pareto", "distinct_f1_levels"]],
  ["Computation", ["total_fe", "dsde_fe", "runtime_s", "dsde_time_s"]],
  ["Operations at the min-F1 solution", ["trucks_min_f1", "drones_min_f1", "truck_km_min_f1", "drone_km_min_f1", "drone_energy_min_f1"]],
  ["Operations at the min-F2 solution", ["trucks_min_f2", "drones_min_f2", "truck_km_min_f2", "drone_km_min_f2", "drone_energy_min_f2", "flight_min_f2", "hover_min_f2"]],
];
type Perf = { C: Row[]; B: Row[]; technical: Row[]; wtl: Row[]; a1: Row[]; A: { rows: Row[]; note: string; n_runs: number; sources: Src[] }; k2_note: string; sources: Src[] };
type View = "change" | "values" | "wtl" | "n";

function cell(r: Row | undefined, view: View) {
  if (!r) return <span className="text-ink-3">{NA}</span>;
  if (r.na_reason && (r.orig_mean_pairs === null || r.orig_mean_pairs === undefined)) return <span className="text-ink-3" title={r.na_reason}>{NA}</span>;
  const feas = r.metric === "feasible";
  if (view === "values") return <span className="tabular-nums whitespace-nowrap">
    <span style={{ color: "#8e4a66" }}>{feas ? `${(100 * r.orig_mean_pairs).toFixed(1)}%` : fmt(r.orig_mean_pairs, 3)}</span>
    <span className="text-ink-3"> → </span><span className="text-sage-dark font-semibold">{feas ? `${(100 * r.prop_mean_pairs).toFixed(1)}%` : fmt(r.prop_mean_pairs, 3)}</span></span>;
  if (view === "wtl") return <span className="tabular-nums">{r.wins ?? NA}/{r.ties ?? NA}/{r.losses ?? NA}</span>;
  if (view === "n") return <span className="tabular-nums">{fmt(r.n_pairs_eligible)} <span className="text-ink-3">({fmt(r.n_instances)} inst.)</span></span>;
  if (feas) return <Delta v={100 * r.abs_diff_prop_minus_orig} better="higher" digits={2} unit=" pp" />;
  return <span className="inline-flex items-center gap-1"><Delta v={r.pct_of_instance_means} better="higher" />
    {r.significant_holm === true && <span className="text-[10.5px] font-bold text-sage-dark" title={`Holm p = ${fmt(r.p_holm, 3)}`}>*</span>}</span>;
}

function Overview() {
  const d = useApi<Perf>("/api/ui2/performance");
  const [grp, setGrp] = useState<"C" | "I" | "B" | "A">("C");
  const [view, setView] = useState<View>("change");
  const [sel, setSel] = useState<string>("f2");
  if (!d.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const rows = grp === "B" ? d.data.B : d.data.C;
  const pick = (metric: string, sub: string) => rows.find((r) => r.metric === metric && (
    grp === "I" ? r.breakdown === "independent_235" && String(r.subset) === sub : sub === "TOTAL" ? r.breakdown === "total" : r.breakdown === "customers" && String(r.subset) === sub));
  const subs = [...LEVELS, "TOTAL"];
  const tot = (m: string) => d.data!.C.find((r) => r.metric === m && r.breakdown === "total");
  const a1 = d.data.a1;
  const detail: Row[] = subs.map((s) => ({ ...(pick(sel, s) ?? {}), subset: s }));
  return (
    <>
      <Section title="Headline (Group C, 239 problems × seeds 7–9)" sources={d.data.sources}>
        <Grid cols={4}>
          <Fact value={<Delta v={tot("f2")?.pct_of_instance_means} better="higher" />} label="F2 operational cost" scope="Holm-significant improvement" tone="sage" />
          <Fact value={<Delta v={tot("runtime_s")?.pct_of_instance_means} better="higher" />} label="runtime" scope="mostly from the halved DSDE budget" tone="sage" />
          <Fact value={<Delta v={tot("feasible") ? 100 * tot("feasible")!.abs_diff_prop_minus_orig : null} better="higher" unit=" pp" />} label="feasibility rate"
            scope={`${(100 * (tot("feasible")?.orig_mean_pairs ?? 0)).toFixed(1)}% → ${(100 * (tot("feasible")?.prop_mean_pairs ?? 0)).toFixed(1)}%, not significant`} tone="rose" />
          <Fact value={<Delta v={tot("f1")?.pct_of_instance_means} better="higher" />} label="F1 fixed cost" scope="not significant; no F1 superiority claimed" tone="graphite" />
        </Grid>
      </Section>
      <Section title="Original DSDE vs Proposed Method by customer level" tone="sage"
        aside={<div className="flex flex-wrap gap-4 items-center">
          <Segmented label="Group" value={grp} onChange={setGrp} options={[{ value: "C", label: "C (239)" }, { value: "I", label: "Independent 235" }, { value: "B", label: "B seeds 1–8" }, { value: "A", label: "A seeds 1–6" }]} />
          <Segmented label="Show" value={view} onChange={setView} options={[{ value: "change", label: "Change" }, { value: "values", label: "Original → Proposed" }, { value: "wtl", label: "W/T/L" }, { value: "n", label: "Pairs" }]} />
        </div>}>
        {grp === "A" ? <GroupA rows={d.data.B} a={d.data.A} /> : <>
        <p className="text-[12.5px] text-ink-2 mb-2">
          {view === "change" && <>Change = % difference of the instance means (positive = Proposed better; for costs a decrease). Feasibility in percentage points. * = Holm-significant (D4).</>}
          {view === "values" && <>Means over eligible seed pairs (quality metrics: both-feasible pairs only; feasibility, CV, FE and runtime: all pairs). Original in rose, Proposed in green.</>}
          {view === "wtl" && <>Proposed wins / ties / losses over eligible seed pairs, with the D3 tie tolerance of each metric.</>}
          {view === "n" && <>Eligible seed pairs and instances behind each cell. Metrics have different scopes; nothing is pooled across them.</>}
          {grp === "B" && <> Group B has only the 4 Ca1-2,3 problems; at 15 and 100 customers no both-feasible pair exists, and runtime is reported per session only.</>}
        </p>
        <div className="overflow-x-auto">
          <table className="sci">
            <thead><tr><th style={{ width: 250 }}>Metric</th>{subs.map((s) => <th key={s} className="num">{s === "TOTAL" ? "TOTAL" : `${s} customers`}</th>)}<th>Better</th></tr></thead>
            <tbody>
              {GROUPS.map(([g, ms]) => (
                <FragmentRows key={g} title={g}>
                  {ms.map((m) => (
                    <tr key={m} className={`cursor-pointer ${sel === m ? "sel" : "hover:bg-sage-bg"}`} onClick={() => setSel(m)}>
                      <td>{METRIC_LABEL[m] ?? rows.find((r) => r.metric === m)?.label ?? m}</td>
                      {subs.map((s) => <td key={s} className="num">{cell(pick(m, s), view)}</td>)}
                      <td className="text-ink-2 text-[12px]">{rows.find((r) => r.metric === m)?.better ?? ""}</td>
                    </tr>))}
                </FragmentRows>))}
            </tbody>
          </table>
        </div>
        </>}
      </Section>
      {grp !== "A" && <Section title={`Detail: ${METRIC_LABEL[sel] ?? sel} · ${grp === "B" ? "Group B" : grp === "I" ? "Independent 235" : "Group C"}`} tone="blue">
        <DataTable rows={detail} dense exportName={`performance_${grp}_${sel}`} cols={[
          { key: "subset", label: "Subset" }, { key: "n_pairs_eligible", label: "Pairs", num: true }, { key: "n_instances", label: "Instances", num: true },
          { key: "orig_mean_pairs", label: "Original (mean of pairs)", num: true, digits: 4 }, { key: "prop_mean_pairs", label: "Proposed (mean of pairs)", num: true, digits: 4 },
          { key: "abs_diff_prop_minus_orig", label: "Proposed − Original", num: true, digits: 4 },
          { key: "pct_of_instance_means", label: "% of instance means", render: (r) => <Delta v={r.pct_of_instance_means} better="higher" /> },
          { key: "pct_median_pairs", label: "median paired %", render: (r) => <Delta v={r.pct_median_pairs} better="higher" /> },
          { key: "wtl", label: "W/T/L", render: (r) => r.wins === undefined ? NA : `${r.wins}/${r.ties}/${r.losses}` },
          { key: "p_holm", label: "p (Holm)", num: true }, { key: "na_reason", label: "N/A reason" }]} />
        <p className="text-[12px] text-ink-2 mt-1">{detail.find((r) => r.aggregation)?.aggregation}</p>
      </Section>}
      <Section title="Proposed-only mechanisms — Group C (D2 Proposed runs, seeds 7–9)" tone="graphite">
        {grp !== "C" && <p className="text-[12.5px] text-ink-2 mb-2">This table always shows Group C (D3 table 10), whatever group is selected above.{grp === "A" ? " Group A mechanism counts are in the Group A table above." : ""}</p>}
        <DataTable rows={a1.filter((r) => r.breakdown !== "family")} exportName="proposed_mechanism_counts" cols={[
          { key: "subset", label: "Subset" }, { key: "proposed_runs", label: "Runs", num: true },
          { key: "a1_successful_feasible_eliminations", label: "A1 successful eliminations", num: true },
          { key: "a1_runs_with_success", label: "Runs with A1 success", num: true },
          { key: "es_trigger_count_pareto_target", label: "ES target reached", num: true },
          { key: "es_stop_fe_budget", label: "Budget out", num: true },
          { key: "local_fe_unused_mean", label: "Unused local FE (mean)", num: true, digits: 1 }]} />
        <Note kind="info">{d.data.k2_note}</Note>
      </Section>
    </>
  );
}
function GroupA({ rows, a }: { rows: Row[]; a: { rows: Row[]; note: string; n_runs: number; sources: Src[] } }) {
  const sess = rows.filter((r) => r.breakdown === "session");
  return (
    <>
      <h4 className="text-[13px] font-semibold text-graphite mb-1">Group A runs — descriptive summary ({a.n_runs} runs, seeds 1–6)</h4>
      <p className="text-[12.5px] text-ink-2 mb-2">{a.note} Totals average different sets of feasible runs; compare by customer level. A1 = successful eliminations; ES = Pareto target reached; Budget out = local FE budget used up (Proposed only). Runtime: serial session.</p>
      <DataTable rows={a.rows} dense exportName="group_A_descriptive" cols={[
        { key: "subset", label: "Customers" }, { key: "method", label: "Method", render: (r) => <span style={{ color: r.method === "Original DSDE" ? COLORS.original : COLORS.proposed }} className="font-semibold">{r.method === "Original DSDE" ? "Original" : "Proposed"}</span> },
        { key: "runs", label: "Runs", num: true }, { key: "feasible_runs", label: "Feasible", num: true }, { key: "both_feasible_pairs", label: "Both feas.", num: true },
        { key: "f1_mean_feasible", label: "F1 mean", num: true, digits: 2 }, { key: "f2_mean_feasible", label: "F2 mean", num: true, digits: 3 },
        { key: "hv_mean_feasible", label: "HV mean", num: true, digits: 3 }, { key: "igd_plus_mean_feasible", label: "IGD+ mean", num: true, digits: 3 },
        { key: "n_pareto_mean_feasible", label: "Pareto", num: true, digits: 2 }, { key: "cv_mean_all", label: "CV (all)", num: true, digits: 1 },
        { key: "total_fe_mean", label: "FE mean", num: true, digits: 0 }, { key: "runtime_s_mean", label: "Runtime s", num: true, digits: 1 },
        { key: "a1_successes", label: "A1", num: true }, { key: "es_pareto_target", label: "ES", num: true }, { key: "es_fe_budget", label: "Budget out", num: true }]} />
      <div className="h-3" />
      <Note kind="limit" title="Group A (4 Ca1-2,3 problems, seeds 1–6, 48 runs)">The verified D3 / D9 tables report Group A only inside Group B
        (seeds 1–8) and, for runtime, as its own session (B3: seeds 1–6 ran serially in an earlier session, seeds 7–8 in D2 with 6 parallel
        workers, so runtimes of the two sessions are not compared with each other). D9 also lists 12 historical development figures for
        seeds 1–6 (per-seed mean %, from the development reports); they are not a D3 verified comparison and are shown in
        Results &amp; Discussion, 5.2. Its 48 run records are in the Benchmark &amp; Seed Explorer.</Note>
      <h4 className="text-[13px] font-semibold text-graphite mb-1 mt-2">Runtime by session (D9, Group B tables)</h4>
      <DataTable rows={sess} dense exportName="group_B_sessions" cols={[
        { key: "subset", label: "Session" }, { key: "metric", label: "Metric", render: (r) => METRIC_LABEL[r.metric] ?? r.metric },
        { key: "n_pairs_eligible", label: "Pairs", num: true },
        { key: "orig_mean_pairs", label: "Original (s)", num: true, digits: 2 }, { key: "prop_mean_pairs", label: "Proposed (s)", num: true, digits: 2 },
        { key: "pct_of_instance_means", label: "% of instance means", render: (r) => <Delta v={r.pct_of_instance_means} better="higher" /> },
        { key: "p_holm", label: "p (Holm)", num: true }]} />
      <div className="flex gap-5"><button className="mt-2 text-[13px] text-sage-dark font-semibold cursor-pointer" onClick={() => go("performance", "explorer", "A")}>Open the 48 Group A runs in the Explorer →</button>
        <button className="mt-2 text-[13px] text-sage-dark font-semibold cursor-pointer" onClick={() => go("results", "scale")}>Historical seed 1–6 figures →</button></div>
    </>
  );
}
function FragmentRows({ title, children }: { title: string; children: React.ReactNode }) {
  return <><tr><td colSpan={7} className="!bg-nav text-[12px] font-semibold text-graphite uppercase tracking-wide">{title}</td></tr>{children}</>;
}

/* ------------------------------------------------------------------ 5.2 explorer */
type RunRow = Row;
const GROUP_OPTS = [
  { value: "C", label: "C · 239 problems, seeds 7–9" }, { value: "I", label: "Independent 235, seeds 7–9" },
  { value: "B", label: "B · 4 problems, seeds 1–8" }, { value: "A", label: "A · 4 problems, seeds 1–6" },
];
function inGroup(r: RunRow, g: string) {
  if (g === "C") return r.dataset === "C";
  if (g === "I") return r.dataset === "C" && r.group === "independent";
  if (g === "B") return r.dataset === "B";
  if (g === "A") return r.dataset === "B" && String(r.session).startsWith("seeds 1-6");
  // all unique runs: the 16 B runs of seeds 7-8 are the same runs as in C, so they are counted once
  return r.dataset === "C" || String(r.session).startsWith("seeds 1-6");
}
const DIST_METRICS = ["f1", "f2", "hv", "igd_plus", "cv", "unique_pareto", "total_fe", "runtime_s"];

function Explorer({ sub }: { sub?: string }) {
  const d = useApi<{ runs: RunRow[]; note: string; k2_note: string; sources: Src[] }>("/api/ui2/runs");
  const [f, setF] = useState<Record<string, string>>({ group: GROUP_OPTS.some((o) => o.value === sub) ? sub! : "C", family: "", customers: "", layout: "", instance: "", seed: "", method: "", feasible: "" });
  const [metric, setMetric] = useState("f2");
  const [run, setRun] = useState<string | null>(null);
  const all = d.data?.runs ?? [];
  const match = (r: RunRow, skip?: string) => Object.entries(f).every(([k, v]) => {
    if (k === "group") return k === skip || inGroup(r, v);
    if (!v || k === skip) return true;
    if (k === "feasible") return (r.feasible ? "feasible" : "infeasible") === v;
    return String(r[k]) === v;
  });
  const rows = useMemo(() => all.filter((r) => match(r)), [all, f]);
  const opts = (k: string, fn: (r: RunRow) => string = (r) => String(r[k])) =>
    [...new Set(all.filter((r) => match(r, k)).map(fn))].sort((a, b) => (Number(a) - Number(b)) || a.localeCompare(b)).map((v) => ({ value: v }));
  const set = (k: string) => (v: string) => setF((s) => ({ ...s, [k]: v }));
  const dist = useMemo(() => {
    const pts = (m: string, off: number) => rows.filter((r) => r.method === m && r[metric] !== null && r[metric] !== undefined).map((r, i) =>
      [LEVELS.indexOf(String(r.customers)) + off + ((i * 37) % 17 - 8) / 90, r[metric], r.run_id]);
    return {
      legend: { top: 0, right: 0 }, grid: { left: 64, right: 16, top: 30, bottom: 40 },
      tooltip: { trigger: "item", formatter: (p: any) => `${p.data[2]}<br/>${METRIC_LABEL[metric]}: ${fmt(p.data[1], 4)}` },
      xAxis: { ...axis("customers"), type: "value", min: -0.5, max: 3.5, interval: 1, axisLabel: { formatter: (v: number) => LEVELS[v] ?? "" }, splitLine: { show: false } },
      yAxis: { ...axis(METRIC_LABEL[metric], { nameGap: 46 }), type: metric === "cv" ? "log" : "value", scale: true },
      series: [["Original DSDE", -0.17, O], ["Proposed Method", 0.17, P]].map(([m, off, c]) => ({ name: m, type: "scatter", symbolSize: 5,
        itemStyle: { color: c, opacity: 0.55 }, data: pts(m as string, off as number) })),
    };
  }, [rows, metric]);
  if (!d.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const feasN = rows.filter((r) => r.feasible).length;
  return (
    <>
      <Section title="Filters" sources={d.data.sources}>
        <div className="flex flex-wrap gap-3 items-end">
          <Select label="Experiment group" value={f.group} onChange={set("group")} options={GROUP_OPTS} all="All unique runs (A ∪ C = 1482)" />
          <Select label="Family" value={f.family} onChange={set("family")} options={opts("family")} />
          <Select label="Customers" value={f.customers} onChange={set("customers")} options={opts("customers")} />
          <Select label="Vehicle configuration" value={f.layout} onChange={set("layout")} options={opts("layout").map((o) => ({ value: o.value, label: `depots, satellites ${o.value}` }))} />
          <Select label="Instance" value={f.instance} onChange={set("instance")} options={opts("instance")} />
          <Select label="Seed" value={f.seed} onChange={set("seed")} options={opts("seed")} />
          <Select label="Method" value={f.method} onChange={set("method")} options={opts("method")} />
          <Select label="Feasibility" value={f.feasible} onChange={set("feasible")} options={[{ value: "feasible" }, { value: "infeasible" }]} />
          <button className="text-[12.5px] text-sage-dark font-semibold cursor-pointer pb-1.5" onClick={() => setF({ group: "C", family: "", customers: "", layout: "", instance: "", seed: "", method: "", feasible: "" })}>Reset</button>
        </div>
        <p className="text-[12.5px] text-ink-2 mt-2">{rows.length} runs · {feasN} feasible ({rows.length ? (100 * feasN / rows.length).toFixed(1) : NA} %). Options in each list follow the other filters. {d.data.note}</p>
      </Section>
      <Section title="Distribution by customer level" tone="sage" aside={<Select label="Metric" value={metric} onChange={setMetric} all={null} options={DIST_METRICS.map((m) => ({ value: m, label: METRIC_LABEL[m] }))} />}>
        <Chart option={dist} height={300} label={`Run-level ${metric} by customer level and method`} />
        <p className="text-[12px] text-ink-2">One point per run. Quality metrics exist only for feasible runs (never drawn as 0); CV on a log axis.</p>
      </Section>
      <Section title="Runs" tone="blue">
        <DataTable rows={rows} pageSize={15} dense exportName="runs_filtered" onRowClick={(r) => setRun(r.run_id)}
          rowClass={(r) => (r.run_id === run ? "sel" : undefined)} caption="Click a run for its record." cols={[
          { key: "instance", label: "Instance" }, { key: "seed", label: "Seed", num: true },
          { key: "method", label: "Method", render: (r) => <span style={{ color: r.method === "Original DSDE" ? "#8e4a66" : "#2b5747" }} className="font-medium">{r.method}</span> },
          { key: "dataset", label: "Set", render: (r) => r.dataset === "C" ? (r.group === "independent" ? "C · indep." : "C · dev.") : String(r.session).startsWith("seeds 1-6") ? "A" : "B (= C)" },
          { key: "feasible", label: "Feasible", render: (r) => r.feasible ? <Tag tone="ok">yes</Tag> : <Tag tone="bad">no</Tag> },
          { key: "f1", label: "F1", num: true, digits: 2 }, { key: "f2", label: "F2", num: true, digits: 4 }, { key: "hv", label: "HV", num: true, digits: 4 },
          { key: "igd_plus", label: "IGD+", num: true, digits: 4 }, { key: "cv", label: "min CV", num: true, digits: 2 }, { key: "unique_pareto", label: "Pareto", num: true },
          { key: "total_fe", label: "FE", num: true }, { key: "runtime_s", label: "Runtime (s)", num: true, digits: 1 }, { key: "es_stop_reason", label: "ES stop" }]} />
      </Section>
      {run && <RunDetail id={run} onClose={() => setRun(null)} />}
    </>
  );
}

function RunDetail({ id, onClose }: { id: string; onClose: () => void }) {
  const d = useApi<{ run: Row; partner: Row | null; solutions: Row[]; sources: Src[] }>(`/api/ui2/run/${encodeURIComponent(id)}`);
  if (!d.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const { run, partner } = d.data;
  const keys = ["feasible", "f1", "f2", "hv", "igd_plus", "unique_pareto", "n_pareto", "cv", "total_fe", "dsde_fe", "local_fe", "unused_fe", "runtime_s", "dsde_time_s", "local_time_s",
    "es_stop_reason", "a1_successful_eliminations", "trucks_min_f1", "drones_min_f1", "drone_energy_min_f1", "trucks_min_f2", "drones_min_f2", "drone_energy_min_f2", "flight_min_f2", "hover_min_f2"];
  const orig = run.method === "Original DSDE" ? run : partner, prop = run.method === "Original DSDE" ? partner : run;
  return (
    <Section title={`Run record: ${run.instance}, seed ${run.seed}`} tone="graphite" sources={d.data.sources}
      aside={<div className="flex gap-4 text-[13px]"><button className="text-sage-dark font-semibold cursor-pointer" onClick={() => go("performance", "pareto", `${run.instance}@${run.seed}`)}>Pareto view →</button>
        <button className="text-ink-2 cursor-pointer" onClick={onClose}>Close</button></div>}>
      <p className="text-[12.5px] text-ink-2 mb-2">{run.session} · {run.config}</p>
      <DataTable rows={keys.map((k) => ({ k, o: orig?.[k], p: prop?.[k] }))} dense exportName={`run_${run.instance}_s${run.seed}`} cols={[
        { key: "k", label: "Field", render: (r) => METRIC_LABEL[r.k] ?? r.k }, { key: "o", label: "Original DSDE", num: true, digits: 4 }, { key: "p", label: "Proposed Method", num: true, digits: 4 }]} />
      <div className="text-[12.5px] text-ink-2 mt-2">Verified solutions of the selected run: {d.data.solutions.length || "none (no feasible solution)"}</div>
    </Section>
  );
}

/* ------------------------------------------------------------------ 5.3 Pareto */
type PIdx = { pairs: Row[]; default: Row | null; pareto_counts: Row[]; front_origin: Row[]; sources: Src[] };
function Pareto({ sub }: { sub?: string }) {
  const idx = useApi<PIdx>("/api/ui2/pareto");
  const [sel, setSel] = useState<{ instance: string; seed: number } | null>(null);
  useEffect(() => {
    if (sub && sub.includes("@")) { const [i, s] = sub.split("@"); setSel({ instance: decodeURIComponent(i), seed: Number(s) }); }
    else if (!sel && idx.data?.default) setSel({ instance: idx.data.default.instance, seed: idx.data.default.seed });
  }, [sub, idx.data]);
  if (!idx.data) return idx.error ? <ErrorBox error={idx.error} /> : <Loading />;
  const pairs = idx.data.pairs;
  const cur = pairs.find((p) => p.instance === sel?.instance && p.seed === sel?.seed);
  const level = cur ? String(cur.customers) : "";
  const insts = [...new Set(pairs.filter((p) => !level || String(p.customers) === level).map((p) => p.instance))].sort();
  return (
    <>
      <Section title="Pareto front of one instance and seed" sources={idx.data.sources}
        aside={<div className="flex flex-wrap gap-3 items-end">
          <Select label="Customers" value={level} all={null} options={LEVELS.map((v) => ({ value: v }))} onChange={(v) => {
            const p = pairs.find((x) => String(x.customers) === v && x.orig && x.prop) ?? pairs.find((x) => String(x.customers) === v); if (p) setSel({ instance: p.instance, seed: p.seed }); }} />
          <Select label="Instance" value={sel?.instance ?? ""} all={null} options={insts.map((v) => ({ value: v }))} onChange={(v) => {
            const p = pairs.find((x) => x.instance === v && x.orig && x.prop) ?? pairs.find((x) => x.instance === v); if (p) setSel({ instance: p.instance, seed: p.seed }); }} />
          <Select label="Seed" value={String(sel?.seed ?? "")} all={null} options={pairs.filter((p) => p.instance === sel?.instance).map((p) => ({ value: String(p.seed), label: `seed ${p.seed} · ${CASE_LABEL[p.feas_case]}` }))}
            onChange={(v) => sel && setSel({ ...sel, seed: Number(v) })} />
        </div>}>
        {sel && <Front instance={sel.instance} seed={sel.seed} isDefault={idx.data.default?.instance === sel.instance && idx.data.default?.seed === sel.seed} />}
      </Section>
      <ParetoDiversity d={idx.data} />
      <Convergence />
    </>
  );
}

function Front({ instance, seed, isDefault }: { instance: string; seed: number; isDefault: boolean }) {
  const d = useApi<{ solutions: Row[]; runs: Row[]; pair: Row | null; simulation_ref: Row[]; sources: Src[] }>(`/api/ui2/pareto/${encodeURIComponent(instance)}/${seed}`);
  const [pick, setPick] = useState<string | null>(null);
  const opt = useMemo(() => {
    if (!d.data) return null;
    const ser = (m: string, c: string, sym: string) => {
      const s = d.data!.solutions.filter((x) => x.method === m).sort((a, b) => a.f1 - b.f1);
      return [
        { name: m, type: "line", step: "end", symbol: sym, symbolSize: 10, lineStyle: { color: c, width: 1.5, type: m === "Original DSDE" ? "dashed" : "solid" }, itemStyle: { color: c },
          data: s.map((x) => ({ value: [x.f1, x.f2, x.solution_id], symbolSize: x.solution_id === pick ? 16 : 10,
            label: { show: !!(x.is_min_f1 || x.is_min_f2), position: m === "Original DSDE" ? "right" : "left", fontSize: 11, color: c,
              formatter: () => [x.is_min_f1 ? "min-F1" : "", x.is_min_f2 ? "min-F2" : ""].filter(Boolean).join(" · ") } })) }];
    };
    return {
      legend: { top: 0, right: 0 }, grid: { left: 64, right: 30, top: 32, bottom: 44 },
      tooltip: { trigger: "item", formatter: (p: any) => `${p.data.value[2]}<br/>F1 ${fmt(p.data.value[0], 2)} · F2 ${fmt(p.data.value[1], 4)}` },
      xAxis: { ...axis("F1 fixed cost"), type: "value", scale: true }, yAxis: { ...axis("F2 operational cost", { nameGap: 46 }), type: "value", scale: true },
      series: [...ser("Original DSDE", O, "diamond"), ...ser("Proposed Method", P, "circle")],
    };
  }, [d.data, pick]);
  if (!d.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const pr = d.data.pair;
  const none = (m: string) => !d.data!.solutions.some((s) => s.method === m);
  return (
    <>
      {isDefault && <p className="text-[12.5px] text-ink-2 mb-1">Default: a pair where both methods have verified feasible fronts with several points.</p>}
      <div className="flex flex-wrap gap-2 mb-1 text-[12.5px]">
        <Tag tone="blue">{pr ? CASE_LABEL[pr.feas_case] : "pair"}</Tag>
        {none("Original DSDE") && <Tag tone="warn">Original DSDE: no feasible solution</Tag>}
        {none("Proposed Method") && <Tag tone="warn">Proposed Method: no feasible solution</Tag>}
      </div>
      <Grid>
        {opt && <Chart option={opt} height={320} label={`Pareto fronts of ${instance} seed ${seed}`} />}
        <div>
          <DataTable rows={[
            { k: "F1 (min)", o: pr?.f1_orig, p: pr?.f1_prop }, { k: "F2 (min)", o: pr?.f2_orig, p: pr?.f2_prop },
            { k: "HV", o: pr?.hv_orig, p: pr?.hv_prop }, { k: "IGD+", o: pr?.igd_plus_orig, p: pr?.igd_plus_prop },
            { k: "Pareto solutions", o: pr?.unique_pareto_orig, p: pr?.unique_pareto_prop }, { k: "min CV", o: pr?.cv_orig, p: pr?.cv_prop }]}
            dense cols={[{ key: "k", label: "" }, { key: "o", label: "Original DSDE", num: true, digits: 4 }, { key: "p", label: "Proposed Method", num: true, digits: 4 }]} />
          <p className="text-[12px] text-ink-2 mt-1">Only the points of this instance and seed are drawn; fronts of different instances are never merged.</p>
        </div>
      </Grid>
      <DataTable rows={d.data.solutions} dense exportName={`pareto_${instance}_s${seed}`} onRowClick={(r) => setPick(r.solution_id)}
        rowClass={(r) => (r.solution_id === pick ? "sel" : undefined)} caption="Verified solutions (D5). Click to select, then open the selection in the Simulation Lab." cols={[
        { key: "method", label: "Method" }, { key: "origin", label: "Origin" }, { key: "f1", label: "F1", num: true, digits: 2 }, { key: "f2", label: "F2", num: true, digits: 4 },
        { key: "trucks", label: "Trucks", num: true }, { key: "drones", label: "Drone trips", num: true }, { key: "drone_Wh", label: "Drone Wh", num: true, digits: 0 },
        { key: "flags", label: "Role", render: (r) => [r.is_min_f1 ? "min-F1" : "", r.is_min_f2 ? "min-F2" : ""].filter(Boolean).join(" · ") }]} />
      {pick && <p className="text-[12.5px] mt-1 flex items-center gap-3">Selected solution id: <code>{pick}</code>
        <button className="btn" onClick={() => go("simulation", "map", encodeURIComponent(pick))}>Open in the Simulation Lab</button>
        <button className="btn" onClick={() => go("simulation", "replay", encodeURIComponent(pick))}>Replay</button></p>}
    </>
  );
}

function ParetoDiversity({ d }: { d: PIdx }) {
  const counts = useMemo(() => {
    const ks = [...new Set(d.pareto_counts.map((r) => r.pareto_solutions))].sort((a, b) => a - b);
    return {
      legend: { top: 0, right: 0 }, grid: { left: 56, right: 16, top: 30, bottom: 44 }, tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      xAxis: { ...axis("Pareto solutions in the final set (feasible runs)"), type: "category", data: ks.map(String) },
      yAxis: { ...axis("runs", { nameGap: 40 }), type: "value" },
      series: [["Original DSDE", O], ["Proposed Method", P]].map(([m, c]) => ({ name: m, type: "bar", itemStyle: { color: c },
        data: ks.map((k) => d.pareto_counts.filter((r) => r.method === m && r.pareto_solutions === k).reduce((a, r) => a + (r.runs ?? 0), 0)) })),
    };
  }, [d]);
  const origin = useMemo(() => {
    const prop = d.front_origin.filter((r) => r.method === "Proposed Method");
    const origins = [...new Set(prop.map((r) => r.origin))];
    const col: Record<string, string> = { dsde: "#9cc3ad", egecs: P, elimination: COLORS.blueDark };
    return {
      legend: { top: 0, right: 0 }, grid: { left: 56, right: 16, top: 30, bottom: 44 }, tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      xAxis: { ...axis("customers"), type: "category", data: LEVELS },
      yAxis: { ...axis("verified final solutions", { nameGap: 40 }), type: "value" },
      series: origins.map((o) => ({ name: o === "dsde" ? "DSDE phase" : o === "egecs" ? "EGECS" : o, type: "bar", stack: "o", itemStyle: { color: col[o] ?? COLORS.blue },
        data: LEVELS.map((l) => prop.find((r) => String(r.customers) === l && r.origin === o)?.verified_solutions ?? 0) })),
    };
  }, [d]);
  return (
    <Section title="Pareto diversity" tone="sage">
      <Grid>
        <div><Chart option={counts} height={250} label="Distribution of Pareto set size" /><p className="text-[12px] text-ink-2">Group C, feasible runs only.</p></div>
        <div><Chart option={origin} height={250} label="Origin of the Proposed Method's final solutions" /><p className="text-[12px] text-ink-2">Where the Proposed Method's verified final solutions come from (DSDE pool vs local search).</p></div>
      </Grid>
    </Section>
  );
}

function Convergence() {
  const k = useApi<{ keys: string[]; scope: string; sources: Src[] }>("/api/ui2/convergence");
  const [key, setKey] = useState("50_hv");
  const [seed, setSeed] = useState<string>("");
  const d = useApi<{ rows: Row[] }>(k.data ? `/api/ui2/convergence/${key}` : null);
  const seeds = useMemo(() => (d.data ? [...new Set(d.data.rows.map((r) => String(r.seed)))].sort((a, b) => +a - +b) : []), [d.data]);
  const opt = useMemo(() => {
    if (!d.data) return null;
    const val = Object.keys(d.data.rows[0] ?? {}).find((c) => !["seed", "method", "fe_position", "a1_success", "note"].includes(c))!;
    const series = [...new Set(d.data.rows.map((r) => `${r.method}|${r.seed}`))].map((s) => {
      const [m, sd] = s.split("|");
      const on = seed === "" || seed === sd;
      const mname = m === "orig" ? "Original DSDE" : "Proposed Method";
      return { name: `${mname} · seed ${sd}`, type: m === "orig" ? "scatter" : "line", showSymbol: false, step: "end", symbol: m === "orig" ? "diamond" : undefined, symbolSize: 10,
        z: on ? 3 : 1, lineStyle: { width: on && seed !== "" ? 2.4 : 1.3, color: m === "orig" ? O : P, opacity: on ? 0.9 : 0.12 },
        itemStyle: { color: m === "orig" ? O : P, opacity: on ? 1 : 0.15 },
        endLabel: m !== "orig" && on && seed !== "" ? { show: true, formatter: `seed ${sd}`, fontSize: 11, color: "#4a4f4a" } : undefined,
        data: d.data!.rows.filter((r) => r.method === m && String(r.seed) === sd).map((r) => [r.fe_position, r[val]]) };
    });
    return { legend: { show: false }, grid: { left: 64, right: 60, top: 16, bottom: 44 },
      tooltip: { trigger: "item", formatter: (p: any) => `${p.seriesName}<br/>FE ${p.value[0]}: <b>${fmt(p.value[1], 4)}</b>` },
      xAxis: { ...axis("function evaluations"), type: "value" },
      yAxis: { ...axis(val.replace("_", " "), { nameGap: 46 }), type: val.includes("cv") ? "log" : "value", scale: true }, series };
  }, [d.data, seed]);
  if (!k.data) return null;
  return (
    <Section title="Recorded convergence (development runs only)" tone="blue" sources={k.data.sources}
      aside={<div className="flex flex-wrap gap-4 items-center">
        <Select label="Problem · metric" value={key} all={null} onChange={setKey} options={k.data.keys.map((x) => ({ value: x, label: `Ca1-2,3,${x.replace("_", " · ").replace("_", " ")}` }))} />
        <Select label="Seed" value={seed} all="All seeds" onChange={setSeed} options={seeds.map((v) => ({ value: v, label: `seed ${v}` }))} />
      </div>}>
      <p className="text-[12.5px] text-ink-2 mb-1">{k.data.scope} Original DSDE stored only its final value at 2000 FE (diamonds); no
        curve is drawn for it. Hover a line or diamond for its method and seed; pick a seed to bring its two traces forward.</p>
      <div className="flex gap-4 text-[12px] mb-1"><span><span style={{ color: P }}>━</span> Proposed Method (recorded trace)</span>
        <span><span style={{ color: O }}>◆</span> Original DSDE (final value only)</span></div>
      {opt ? <Chart option={opt} height={290} label={`Convergence ${key}`} /> : <Loading />}
    </Section>
  );
}

/* ------------------------------------------------------------------ 5.4 feasibility */
type Feas = { classes: Row[]; transition: Row[]; rates: Row[]; case_summary: Row[]; seed_pattern: Row[]; diagnostics: Row[]; losses_gains: Row[]; cv_recovery: Row[];
  notes: Record<string, string>; sources: Src[] };
function Feasibility() {
  const d = useApi<Feas>("/api/ui2/feasibility");
  const [by, setBy] = useState<"customers" | "family" | "seed">("customers");
  const classes = useMemo(() => {
    if (!d.data) return null;
    const cases = ["both", "only_proposed", "only_original", "neither"];
    let subs: string[], val: (s: string, c: string) => number;
    if (by === "seed") {
      subs = ["7", "8", "9"];
      val = (s, c) => d.data!.diagnostics.filter((r) => String(r.seed) === s && r.feas_case === c).length;
    } else {
      subs = by === "customers" ? LEVELS : ["Ca", "Cb", "Cc", "Cd"];
      val = (s, c) => d.data!.classes.find((r) => r.dataset === "C" && r.breakdown === by && String(r.subset) === s && r.case === c)?.pairs ?? 0;
    }
    return { legend: { top: 0, right: 0 }, grid: { left: 64, right: 16, top: 30, bottom: 40 }, tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      yAxis: { type: "category", data: subs, inverse: true, axisLabel: { color: COLORS.ink } }, xAxis: { ...axis("seed pairs"), type: "value" },
      series: cases.map((c) => ({ name: CASE_LABEL[c], type: "bar", stack: "c", itemStyle: { color: CASE_COLOR[c] }, barWidth: 22,
        label: { show: true, color: c === "both" ? "#fff" : COLORS.ink, fontSize: 11, formatter: (p: any) => (p.value ? p.value : "") }, data: subs.map((s) => val(s, c)) })) };
  }, [d.data, by]);
  const rec = useMemo(() => {
    if (!d.data) return null;
    const pts = d.data.cv_recovery.filter((r) => r.summary !== true && r.dsde_pool_min_cv > 0);
    return { grid: { left: 64, right: 16, top: 16, bottom: 44 }, tooltip: { trigger: "item", formatter: (p: any) => `${p.data[2]} seed ${p.data[3]}<br/>pool ${fmt(p.data[0], 1)} → final ${fmt(p.data[1], 1)}` },
      xAxis: { ...axis("min CV of the Proposed DSDE pool (1000 FE)"), type: "log" }, yAxis: { ...axis("min CV after local search", { nameGap: 46 }), type: "log" },
      series: [{ type: "scatter", symbolSize: 6, data: pts.map((r) => [r.dsde_pool_min_cv, Math.max(r.final_min_cv, 1e-3), r.instance, r.seed]),
        itemStyle: { color: (p: any) => (p.data[1] <= 1e-3 ? P : COLORS.blueDark), opacity: 0.7 },
        markLine: { silent: true, symbol: "none", lineStyle: { color: COLORS.graphite, type: "dashed" }, data: [[{ coord: [0.01, 0.01] }, { coord: [1e5, 1e5] }]], label: { show: false } } }] };
  }, [d.data]);
  if (!d.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const tot = d.data.transition.find((r) => r.dataset === "C" && r.breakdown === "total")!;
  const cs = (c: string) => d.data!.case_summary.find((r) => r.subset === "TOTAL" && r.feas_case === c)!;
  const loss = cs("only_original"), gain = cs("only_proposed");
  const lt = d.data.rates.filter((r) => r.panel === "level_test");
  const t100 = d.data.transition.find((t) => t.dataset === "C" && t.breakdown === "customers" && String(t.subset) === "100");
  return (
    <>
      <Section title="Four feasibility classes (Group C, 717 seed pairs)" sources={d.data.sources}
        aside={<Segmented label="By" value={by} onChange={setBy} options={[{ value: "customers", label: "Customers" }, { value: "family", label: "Family" }, { value: "seed", label: "Seed" }]} />}>
        <Grid cols={4}>
          {(["both", "only_proposed", "only_original", "neither"] as const).map((c) => (
            <Fact key={c} value={tot[({ both: "both_feasible", neither: "neither_feasible", only_proposed: "proposed_only", only_original: "original_only" } as Record<string, string>)[c]]} label={CASE_LABEL[c]} tone={c === "both" ? "sage" : c === "only_original" ? "rose" : c === "only_proposed" ? "blue" : "graphite"} />))}
        </Grid>
        {classes && <Chart option={classes} height={by === "seed" ? 180 : 220} label="Feasibility classes" />}
        {by === "seed" && <p className="text-[12px] text-ink-2">Seed view: counts of the stored pair classes per seed (D3 addendum diagnostics); seeds are not independent samples.</p>}
      </Section>
      <Section title="Feasibility rate by level (D4)" tone="rose">
        <DataTable rows={lt} exportName="feasibility_rate_tests" cols={[{ key: "customers", label: "Customers" },
          { key: "orig", label: "Original DSDE", render: (r) => { const o = d.data!.transition.find((t) => t.dataset === "C" && t.breakdown === "customers" && String(t.subset) === String(r.customers)); return o ? `${o.feasible_runs_original}/${o.pairs} (${(100 * o.feasibility_rate_original).toFixed(1)} %)` : NA; } },
          { key: "prop", label: "Proposed Method", render: (r) => { const o = d.data!.transition.find((t) => t.dataset === "C" && t.breakdown === "customers" && String(t.subset) === String(r.customers)); return o ? `${o.feasible_runs_proposed}/${o.pairs} (${(100 * o.feasibility_rate_proposed).toFixed(1)} %)` : NA; } },
          { key: "rank_biserial", label: "r", num: true, digits: 2 }, { key: "p_holm", label: "p (Holm)", num: true },
          { key: "significant_holm", label: "Decision", render: (r) => r.significant_holm ? <Tag tone="bad">significant loss</Tag> : "not significant" }]} />
        <Note kind="warn" title="15 customers">The Proposed Method loses feasibility at 15 customers (38 Original-only against 10 Proposed-only pairs); this loss is Holm-significant.
          At 100 customers both methods rarely reach feasibility (Original DSDE {t100?.feasible_runs_original} and Proposed {t100?.feasible_runs_proposed} of {t100?.pairs} runs each;
          {" "}{t100?.instances} unique problems × 3 seeds, because the D1 duplicate Ca5-6,4,100 = Cd5-6,4,100 is counted once).</Note>
      </Section>
      <Section title="Why pairs change class (D3 addendum)" tone="blue">
        <Grid>
          <KV items={[
            ["Losses (Original only)", `${loss.pairs} pairs in ${loss.instances} instances`],
            ["Proposed DSDE pool infeasible", `${loss.prop_pool_infeasible} of ${loss.pairs} (median pool min CV ${fmt(loss.prop_pool_min_cv_median, 1)})`],
            ["Local search lowered CV", `${loss.prop_local_cv_reduced} of ${loss.pairs} (median ${fmt(loss.prop_local_cv_change_rel_median_pct, 1)} %), repaired 0`],
            ["Violation type", `time window in ${loss.model_TIME_WINDOW} of ${loss.pairs}; time window only in ${loss.c4_only}; battery in ${loss.model_BATTERY}`],
            ["Local budget", `all ${loss.es_fe_budget} ran the full local budget (no early stop)`],
          ]} />
          <KV items={[
            ["Gains (Proposed only)", `${gain.pairs} pairs in ${gain.instances} instances`],
            ["Original DSDE pool infeasible", `${gain.orig_pool_infeasible} of ${gain.pairs}`],
            ["Proposed pool already feasible", `${gain.pairs - gain.prop_pool_infeasible} of ${gain.pairs}; local search repaired ${gain.prop_local_repaired}`],
            ["Original violation type", `time window in ${gain.model_TIME_WINDOW} of ${gain.pairs}`],
            ["Pattern", d.data.seed_pattern.map((r) => `${CASE_LABEL[r.feas_case]}: ${r.instances_with_1_of_3_seeds} instances with 1 of 3 seeds`).join("; ")],
          ]} />
        </Grid>
        <Note kind="info" title="Reading">{d.data.notes.budget} {d.data.notes.infeasible}</Note>
      </Section>
      <Section title="Local search and constraint violation" tone="sage">
        {rec && <Chart option={rec} height={300} label="DSDE pool min CV vs final min CV for the Proposed Method" />}
        <p className="text-[12px] text-ink-2">Proposed runs whose DSDE pool was infeasible; points below the diagonal were improved by the local phase, green points reached CV = 0.
          A lower CV is not a feasible plan: only CV = 0 solutions are costed.</p>
      </Section>
      <Disclosure title="All 717 pair diagnostics" summary="classes, CV, model violation codes, ES stop reason">
        <DataTable rows={d.data.diagnostics} pageSize={15} dense exportName="pair_feasibility_diagnostics" cols={[
          { key: "instance", label: "Instance" }, { key: "seed", label: "Seed", num: true }, { key: "feas_case", label: "Class", render: (r) => CASE_LABEL[r.feas_case] },
          { key: "orig_min_cv", label: "Original CV", num: true, digits: 2 }, { key: "prop_pool_min_cv", label: "Proposed pool CV", num: true, digits: 2 },
          { key: "prop_min_cv", label: "Proposed CV", num: true, digits: 2 }, { key: "orig_model_codes", label: "Original codes" },
          { key: "prop_model_codes", label: "Proposed codes" }, { key: "prop_es_stop_reason", label: "ES stop" }]} />
      </Disclosure>
    </>
  );
}

/* ------------------------------------------------------------------ 5.5 efficiency */
function Efficiency() {
  const d = useApi<{ phase: Row[]; table09: Row[]; attribution: Row[]; es: Row[]; by_level: Row[]; sources: Src[] }>("/api/ui2/efficiency");
  const perf = useApi<Perf>("/api/ui2/performance");
  const time = useMemo(() => {
    if (!d.data) return null;
    const a = d.data.attribution.filter((r) => r.subset !== "TOTAL");
    const ph = d.data.phase;
    return { legend: { top: 0, right: 0 }, grid: { left: 64, right: 16, top: 30, bottom: 44 }, tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v: number) => `${fmt(v, 1)} s` },
      xAxis: { ...axis("customers"), type: "category", data: LEVELS },
      yAxis: { ...axis("mean runtime per run (s)", { nameGap: 46 }), type: "value" },
      series: [
        { name: "Original DSDE (2000 FE)", type: "bar", stack: "o", itemStyle: { color: O }, data: LEVELS.map((l) => a.find((r) => String(r.subset) === l)?.runtime_original_mean_s) },
        { name: "Proposed: DSDE 1000 FE", type: "bar", stack: "p", itemStyle: { color: "#9cc3ad" }, data: LEVELS.map((l) => ph.find((r) => String(r.customers) === l)?.mean_dsde_time_s) },
        { name: "Proposed: local search", type: "bar", stack: "p", itemStyle: { color: P }, data: LEVELS.map((l) => ph.find((r) => String(r.customers) === l)?.mean_local_time_s) },
      ] };
  }, [d.data]);
  const stop = useMemo(() => {
    if (!d.data) return null;
    const s = d.data.es.filter((r) => r.panel === "stop_reason");
    const reasons = [...new Set(s.map((r) => r.reason))];
    const col: Record<string, string> = { pareto_target: P, fe_budget: COLORS.blue, exhausted: O };
    return { legend: { top: 0, right: 0 }, grid: { left: 64, right: 16, top: 30, bottom: 44 }, tooltip: { trigger: "axis", axisPointer: { type: "shadow" }, valueFormatter: (v: number) => `${fmt(v, 1)} %` },
      xAxis: { ...axis("customers"), type: "category", data: LEVELS }, yAxis: { ...axis("share of Proposed runs (%)", { nameGap: 46 }), type: "value", max: 100 },
      series: reasons.map((r) => ({ name: r === "pareto_target" ? "target reached (ES)" : r === "fe_budget" ? "local budget used up" : r, type: "bar", stack: "s", itemStyle: { color: col[r] ?? COLORS.ink2 },
        data: LEVELS.map((l) => s.find((x) => String(x.customers) === l && x.reason === r)?.share_pct ?? 0) })) };
  }, [d.data]);
  if (!d.data || !perf.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const tot = d.data.attribution.find((r) => r.subset === "TOTAL")!;
  const a1 = perf.data.a1.find((r) => r.breakdown === "total")!;
  return (
    <>
      <Section title="Where the runtime difference comes from" sources={d.data.sources}>
        <Grid cols={4}>
          <Fact value={`${fmt(tot.runtime_original_mean_s, 1)} → ${fmt(tot.runtime_proposed_mean_s, 1)} s`} label="mean runtime per run" scope={`−${fmt(tot.runtime_saving_pct_of_means, 1)} % of the means (717 pairs)`} tone="sage" />
          <Fact value={`${fmt(tot.share_of_saving_from_dsde_budget_cut_pct, 1)} %`} label="of the saving from the halved DSDE budget" scope={`DSDE phase saves ${fmt(tot.component_dsde_phase_saving_s, 1)} s`} />
          <Fact value={`${fmt(-tot.component_local_search_cost_s, 2)} s`} label="added by the local phase" scope={`${fmt(tot.local_search_cost_as_pct_of_dsde_saving, 2)} % of the DSDE saving`} tone="blue" />
          <Fact value={`≈ ${fmt(tot.estimate_es_share_of_saving_pct, 2)} %`} label="early-stopping share (estimate)" scope="unused local FE × measured local time per FE" tone="rose" />
        </Grid>
        <div className="mt-3">
          {time && <Chart option={time} height={280} label="Runtime components by customer level" />}
          <div className="mt-2">
            <DataTable rows={d.data.attribution} dense exportName="runtime_attribution" cols={[
              { key: "subset", label: "Customers" }, { key: "runtime_original_mean_s", label: "Original (s)", num: true, digits: 1 },
              { key: "runtime_proposed_mean_s", label: "Proposed (s)", num: true, digits: 1 },
              { key: "dsde_s_per_fe_original", label: "DSDE s/FE orig.", num: true, digits: 4 }, { key: "dsde_s_per_fe_proposed", label: "DSDE s/FE prop.", num: true, digits: 4 },
              { key: "local_s_per_fe_proposed", label: "local s/FE", num: true, digits: 5 }]} />
            <p className="text-[12px] text-ink-2 mt-1">A local evaluation costs far less than a DSDE evaluation (one candidate vs a decoded population member), so most of the saving
              is the 1000 DSDE FE not spent. Runtimes are D2 wall-clock with 6 parallel workers; they are algorithm runtimes, not route durations.</p>
          </div>
        </div>
      </Section>
      <Section title="Function evaluations and early stopping" tone="sage">
        <Grid>
          <DataTable rows={d.data.phase} dense exportName="phase_fe" cols={[
            { key: "customers", label: "Customers" }, { key: "runs", label: "Runs", num: true }, { key: "mean_dsde_fe", label: "DSDE FE", num: true, digits: 0 },
            { key: "mean_local_fe", label: "local FE", num: true, digits: 1 }, { key: "mean_unused_fe", label: "unused FE", num: true, digits: 1 },
            { key: "unused_fe_share_pct", label: "unused %", num: true, digits: 1 }]} />
          {stop && <Chart option={stop} height={240} label="ES stop reasons by customer level" />}
        </Grid>
        <Note kind="warn" title="ES target ≠ three new final solutions">The stopper ends the local phase when its local active set holds 3 feasible, mutually non-dominated solutions.
          Of the {a1.es_trigger_count_pareto_target} runs stopped this way, {a1.es_target_runs_with_3_new_final_points} kept 3 of those solutions in the final Pareto set,
          {" "}{a1.es_target_runs_with_2_new_final_points} kept 2 and {a1.es_target_runs_with_1_new_final_point} kept 1; the others were equal to or dominated by DSDE points
          ({a1.es_new_points_dominated_by_dsde_total} dominated in total).</Note>
      </Section>
    </>
  );
}

/* ------------------------------------------------------------------ 5.6 operational */
function Operational() {
  const d = useApi<{ flight_hover: Row[]; f2_decomposition: Row[]; battery: Row[]; paired: Row[]; fleet: Row[]; energy: Row[]; satellites: Row[]; a1_tradeoffs: Row[]; sources: Src[] }>("/api/ui2/operational");
  const [sol, setSol] = useState<"min_f1" | "min_f2">("min_f2");
  const f2 = useMemo(() => {
    if (!d.data) return null;
    const rows = d.data.f2_decomposition;
    const cat = LEVELS.flatMap((l) => [`${l} · O`, `${l} · P`]);
    const get = (l: string, m: string, k: string) => rows.find((r) => String(r.customers) === l && r.method === m)?.[k];
    return { legend: { top: 0, right: 0 }, grid: { left: 64, right: 16, top: 30, bottom: 54 }, tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      xAxis: { type: "category", data: cat, axisLabel: { color: COLORS.ink2, interval: 0, fontSize: 11 } },
      yAxis: { ...axis("mean F2 at the min-F2 solution", { nameGap: 46 }), type: "value" },
      series: [["mean_truck_cost", "truck distance", COLORS.graphite], ["mean_flight_cost", "drone flight", COLORS.blueDark], ["mean_hover_cost", "drone hover", COLORS.blue]].map(([k, n, c]) => ({
        name: n, type: "bar", stack: "f2", barWidth: 22, itemStyle: { color: c },
        data: LEVELS.flatMap((l) => [get(l, "orig", k), get(l, "prop", k)]) })) };
  }, [d.data]);
  if (!d.data) return d.error ? <ErrorBox error={d.error} /> : <Loading />;
  const fleet = ["trucks", "drones", "truck_km", "drone_km"].map((q) => {
    const row: Row = { quantity: q };
    [...LEVELS, "TOTAL"].forEach((s) => { row[s] = d.data!.fleet.find((r) => r.solution === sol && r.quantity === q && String(r.subset) === s)?.pct_of_instance_means; });
    return row;
  });
  const energy = d.data.energy.filter((r) => sol === "min_f1" ? r.metric === "drone_energy_min_f1" : r.metric !== "drone_energy_min_f1");
  const paired = d.data.paired.filter((r) => r.solution === (sol === "min_f1" ? "min-F1" : "min-F2") && r.group === "C");
  const bat = (panel: string, m: string) => d.data!.battery.filter((r) => r.panel === panel && r.method === m).sort((a, b) => a.q - b.q).map((r) => r.value);
  return (
    <>
      <Section title="Selected solution of each run" sources={d.data.sources} aside={<Segmented label="Solution" value={sol} onChange={setSol}
        options={[{ value: "min_f1", label: "min-F1 (lowest fixed activation cost)" }, { value: "min_f2", label: "min-F2 (lowest operating cost)" }]} />}>
        <p className="text-[13px] text-ink-2">Both-feasible pairs of Group C only. min-F1 and min-F2 are different solutions of the same front, so their operational results are shown separately.
          % = change of the instance means, positive = Proposed better (fewer vehicles, shorter distance, less energy).</p>
        <DataTable rows={fleet} exportName={`fleet_${sol}`} caption="Fleet and distance" cols={[{ key: "quantity", label: "Quantity", render: (r) => ({ trucks: "Trucks", drones: "Drone trips", truck_km: "Truck km", drone_km: "Drone km" } as Row)[r.quantity] },
          ...[...LEVELS, "TOTAL"].map((s) => ({ key: s, label: s === "TOTAL" ? "TOTAL" : `${s} customers`, render: (r: Row) => <Delta v={r[s]} better="higher" /> }))]} />
        <DataTable rows={energy} exportName={`energy_${sol}`} caption="Drone energy (D3 comparison; D4 Holm decision at the total)" cols={[
          { key: "metric", label: "Metric", render: (r) => METRIC_LABEL[r.metric] ?? r.metric.replace("_min_f2", " (min-F2)").replace("flight", "Flight energy").replace("hover", "Hover energy") },
          { key: "subset", label: "Subset" }, { key: "n_eligible", label: "Pairs", num: true },
          { key: "pct_of_instance_means", label: "% of instance means", render: (r) => <Delta v={r.pct_of_instance_means} better="higher" /> },
          { key: "d4_p_holm", label: "p (Holm)", num: true }, { key: "d4_significant_holm", label: "Holm sig.", render: (r) => r.d4_significant_holm === true ? <Tag tone="ok">yes</Tag> : r.d4_significant_holm === false ? "no" : NA }]} />
      </Section>
      <Section title="Cost components and technical differences (D8)" tone="blue">
        <div className="grid grid-cols-1 gap-4">
          {f2 && <div><Chart option={f2} height={280} label="F2 decomposition" /><p className="text-[12px] text-ink-2">O = Original DSDE, P = Proposed Method; min-F2 solutions of both-feasible pairs.</p></div>}
          <DataTable rows={paired} dense exportName={`paired_technical_${sol}`} caption={`Paired technical differences at the ${sol === "min_f1" ? "min-F1" : "min-F2"} solution (Group C)`} cols={[
            { key: "metric", label: "Metric" }, { key: "pairs", label: "Pairs", num: true }, { key: "proposed_lower", label: "Prop. lower", num: true },
            { key: "equal", label: "Equal", num: true }, { key: "proposed_higher", label: "Prop. higher", num: true },
            { key: "median_pct", label: "Median % (P vs O)", num: true, digits: 2 }]} />
        </div>
        <p className="text-[12px] text-ink-2 mt-1">Median % here is Proposed relative to Original (positive = Proposed higher), as stored by D8; for energy and distance a higher value is worse.</p>
      </Section>
      <Section title="Battery use" tone="sage">
        <DataTable rows={[["route_battery_use", "Battery used per drone route"], ["minf1_max_battery_use", "Max battery use, min-F1 solution"], ["minf2_max_battery_use", "Max battery use, min-F2 solution"]]
          .flatMap(([p, l]) => (["orig", "prop"] as const).map((m) => { const q = bat(p, m); return { panel: l, method: m === "orig" ? "Original DSDE" : "Proposed Method", min: q[0], q1: q[1], med: q[2], q3: q[3], max: q[4] }; }))}
          dense exportName="battery_use_quantiles" cols={[{ key: "panel", label: "" }, { key: "method", label: "Method" }, { key: "min", label: "min", num: true, digits: 3 },
            { key: "q1", label: "25 %", num: true, digits: 3 }, { key: "med", label: "median", num: true, digits: 3 }, { key: "q3", label: "75 %", num: true, digits: 3 }, { key: "max", label: "max", num: true, digits: 3 }]} />
        <p className="text-[12px] text-ink-2 mt-1">Share of the battery capacity E used (1 = full). Per-leg battery timelines and vehicle replays: <button className="underline" onClick={() => go("simulation", "energy")}>Simulation Lab</button>.</p>
      </Section>
      <Disclosure title="A1 trade-offs in stored eliminations" summary="F1 falls by one drone trip; energy and F2 rise in most records">
        <button className="text-[13px] text-sage-dark font-semibold cursor-pointer" onClick={() => go("ablation", "a1a2v1")}>A1 counters and records in Ablation Analysis →</button>
      </Disclosure>
    </>
  );
}


