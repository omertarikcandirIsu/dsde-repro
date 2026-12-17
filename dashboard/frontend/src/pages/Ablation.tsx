import { useMemo, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt } from "../lib/format";
import { Chart, COLORS, axis, forestOption } from "../components/Chart";
import { DataTable, Delta, Disclosure, ErrorBox, Fact, Grid, KV, Loading, Note, PageHeader, Section, Segmented, Tabs, Tag } from "../components/ui";

const TABS = [
  { id: "mechanisms", label: "Final Mechanisms" },
  { id: "budget", label: "FE Budget & Early Stopping" },
  { id: "a1a2v1", label: "A1 · A2 · V1" },
  { id: "history", label: "Development History" },
];
type Abl = { evolution: Row[]; comparisons: Row[]; tests: Row[]; forest: Row[]; controlled: Record<string, { statistics: Row[]; paired: Row[] }>;
  a1_counts: Row[]; a1_figure: Row[]; a1_tradeoffs: Row[]; es: Row[]; sources: Record<string, Src[]> };

export const METRIC_LABEL: Record<string, string> = {
  f1: "F1 fixed cost", f2: "F2 operational cost", hv: "HV", igd_plus: "IGD+", unique_pareto: "Pareto solutions", n_pareto: "Pareto solutions (all)",
  cv: "min CV", feasible: "Feasibility", total_fe: "Function evaluations", runtime_s: "Runtime", dsde_fe: "DSDE FE", dsde_time_s: "DSDE time",
  drone_energy_min_f1: "Drone energy (min-F1)", drone_energy_min_f2: "Drone energy (min-F2)",
};
const STACK = ["Original DSDE", "DSDE + EGECS", "DSDE + EGECS + Pareto-ES", "DSDE + EGECS + Pareto-ES + A1 + A2", "Final: DSDE + EGECS + Pareto-ES + A1 + A2/V1"];
const SHORT: Record<string, string> = { "Original DSDE": "Original DSDE (2000 FE)", "DSDE + EGECS": "+ EGECS", "DSDE + EGECS + Pareto-ES": "+ Pareto-ES",
  "DSDE + EGECS + Pareto-ES + A1 + A2": "+ A1 + A2", "Final: DSDE + EGECS + Pareto-ES + A1 + A2/V1": "+ V1 = Final", "DSDE + EC": "DSDE + EC (full)",
  "V2 intra-route (eliminated)": "V2 intra-route (eliminated)" };

export function Ablation({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "mechanisms";
  const d = useApi<Abl>("/api/ui2/ablation");
  return (
    <div>
      <PageHeader title="Ablation Analysis" scope="development runs (Ca1-2,3, seeds 1–6) · Stage B controlled experiments · D2 mechanism counters"
        lead="How the final method was assembled: what each active mechanism changed in the controlled development experiments, and what the D2 benchmark records show about it." />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("ablation", id)} />
      {d.loading && <Loading />}
      {d.error && <ErrorBox error={d.error} />}
      {d.data && active === "mechanisms" && <Mechanisms d={d.data} />}
      {d.data && active === "budget" && <Budget d={d.data} />}
      {d.data && active === "a1a2v1" && <A1A2V1 d={d.data} />}
      {d.data && active === "history" && <History d={d.data} />}
    </div>
  );
}

function Mechanisms({ d }: { d: Abl }) {
  const [scale, setScale] = useState<number>(50);
  const [metric, setMetric] = useState("f2");
  const ev = d.evolution.filter((r) => STACK.includes(r.method));
  const stackRows: Row[] = STACK.map((m) => {
    const r: Row = ev.find((x) => x.method === m && x.scale === scale) ?? {};
    return { ...r, method: SHORT[m] };
  });
  const forest = useMemo(() => {
    const rows = d.forest.filter((r) => r.metric === metric);
    return forestOption(rows.map((r) => ({ label: r.mechanism, est: r.hl_pct, lo: r.ci_low, hi: r.ci_high, sig: !!r.significant_holm,
      tip: `${r.comparison}<br/>HL ${fmt(r.hl_pct, 2)} % [${fmt(r.ci_low, 2)}, ${fmt(r.ci_high, 2)}]<br/>pairs ${r.valid_pairs} · W/T/L ${r.wins_ties_losses}<br/>r = ${fmt(r.rank_biserial, 2)} · p(Holm) = ${fmt(r.p_holm, 3)}` })),
      "Hodges–Lehmann % change (positive = challenger better)");
  }, [d.forest, metric]);
  const fe = useMemo(() => ({
    legend: { top: 0, right: 0 }, grid: { left: 150, right: 20, top: 28, bottom: 40 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    yAxis: { type: "category", data: stackRows.map((r) => r.method), inverse: true, axisLabel: { color: COLORS.ink } },
    xAxis: { ...axis("mean function evaluations per run"), type: "value" },
    series: [
      { name: "DSDE FE", type: "bar", stack: "fe", itemStyle: { color: COLORS.original }, data: stackRows.map((r) => r.dsde_fe_mean ?? null) },
      { name: "local FE", type: "bar", stack: "fe", itemStyle: { color: COLORS.proposed }, data: stackRows.map((r) => r.local_fe_mean ?? null) },
    ],
  }), [stackRows]);
  return (
    <>
      <Section title="Final method: active mechanisms" sources={d.sources.evolution}>
        <Grid cols={4}>
          {[["EGECS", "granular ejection-chain local search after a 1000-FE DSDE", "mechanisms"], ["A1", "route elimination before EGECS", "mechanisms/A1"],
            ["A2 + V1", "load-aware and global estimated-F2 candidate order inside EGECS", "mechanisms/A2"], ["Pareto-ES", "stops local search at 3 local non-dominated feasible solutions", "stopping"]]
            .map(([t, s, h]) => (
              <button key={t} className="text-left border-l-4 border-sage pl-3 py-1 hover:bg-sage-bg cursor-pointer" onClick={() => { const [tab, sub] = h.split("/"); go("proposed", tab, sub); }}>
                <div className="text-[16px] font-semibold text-graphite">{t}</div><div className="text-[12.5px] text-ink-2">{s}</div>
                <div className="text-[12px] text-sage-dark font-semibold mt-0.5">Mechanism view →</div>
              </button>))}
        </Grid>
      </Section>
      <Section title="Step-by-step development comparison" tone="sage" aside={<Segmented label="Customers" value={scale} onChange={setScale} options={[15, 30, 50, 100].map((v) => ({ value: v, label: String(v) }))} />}>
        <DataTable rows={stackRows} exportName={`ablation_stack_${scale}`} caption={`Ca1-2,3,${scale}, seeds 1–6, means over 6 runs; F1 / F2 / HV over feasible runs only`} cols={[
          { key: "method", label: "Configuration", width: "200px" },
          { key: "feasible_runs", label: "Feasible", render: (r) => r.runs ? `${r.feasible_runs}/${r.runs}` : "N/A" },
          { key: "f1_mean", label: "F1", num: true, digits: 2 }, { key: "f2_mean", label: "F2", num: true, digits: 3 },
          { key: "hv_mean", label: "HV", num: true, digits: 4 }, { key: "cv_mean", label: "min CV", num: true, digits: 1 },
          { key: "unique_pareto_mean", label: "Pareto", num: true, digits: 2 }, { key: "total_fe_mean", label: "FE", num: true, digits: 0 },
          { key: "runtime_s_mean", label: "Runtime (s)", num: true, digits: 1 },
          { key: "f2_pct_vs_original", label: "F2 vs Original", render: (r) => <Delta v={r.f2_pct_vs_original} better="higher" /> },
        ]} />
        {(scale === 15 || scale === 100) && <Note kind="limit">At {scale} customers Original DSDE has no feasible development run, so F1, F2 and HV comparisons are not defined here; only CV, FE and runtime are comparable.</Note>}
        <Chart option={fe} height={210} label="DSDE and local FE per configuration" />
      </Section>
      <Section title="Mechanism effects in the development runs (D4 ablation tests)" tone="blue" sources={d.sources.tests}
        aside={<Segmented label="Metric" value={metric} onChange={setMetric} options={["f1", "f2", "hv", "igd_plus", "unique_pareto", "cv", "total_fe", "runtime_s"].map((m) => ({ value: m, label: METRIC_LABEL[m].replace(" cost", "").replace("Function evaluations", "FE") }))} />}>
        <Chart option={forest} height={200} label={`Forest plot of mechanism effects on ${metric}`} />
        <p className="text-[12.5px] text-ink-2">Filled marker = Holm-significant inside its mechanism family. 6 (quality metrics) or 12 (CV, FE, runtime) seed pairs per comparison:
          with 5 non-zero differences the smallest attainable p is 0.0625, so most comparisons cannot reach significance. These are development estimates, not benchmark results.</p>
        <Disclosure title="Test details" summary="exact Wilcoxon per level and stratified overall, Holm per mechanism family">
          <DataTable rows={d.tests.filter((r) => r.level === "overall")} dense exportName="ablation_tests" cols={[
            { key: "mechanism", label: "Mechanism" }, { key: "metric", label: "Metric" }, { key: "valid_pairs", label: "Pairs", num: true },
            { key: "pct_hl_estimate", label: "HL %", num: true, digits: 2 }, { key: "rank_biserial", label: "r", num: true, digits: 2 },
            { key: "p_value", label: "p", num: true }, { key: "p_holm", label: "p (Holm)", num: true },
            { key: "significant_holm", label: "Holm sig.", render: (r) => r.significant_holm ? <Tag tone="ok">yes</Tag> : "no" },
            { key: "na_reason", label: "Note" }]} />
        </Disclosure>
      </Section>
    </>
  );
}

function armStat(rows: Row[], arm: string, inst: string, metric: string) {
  return rows.find((r) => r.arm === arm && r.instance === inst && r.metric === metric)?.mean ?? null;
}

function Budget({ d }: { d: Abl }) {
  const exps = [
    { key: "exp1_fe_split", title: "Experiment 1 — DSDE / local FE split (ES target 3)" },
    { key: "exp2_es_target", title: "Experiment 2 — ES target (split 50/50)" },
    { key: "exp3_combined", title: "Experiment 3 — promising settings combined" },
  ];
  return (
    <>
      <Note kind="info" title="Scope">Stage B controlled experiments on Ca1-2,3,50 and Ca1-2,3,100, paired seeds 1–6, θ = 5. A1, A2 and V1 were off
        (they were added later); every arm with the same split reuses the same stored DSDE run, so differences in the local phase are isolated.
        The final choice — 50/50 split, ES target 3 — is the "split 50/50" / "target=3" / "current" arm.</Note>
      {exps.map((e) => <BudgetExp key={e.key} title={e.title} stats={d.controlled[e.key].statistics} paired={d.controlled[e.key].paired} />)}
      <Section title="Reading" tone="blue" sources={d.sources.controlled}>
        <KV items={[
          ["FE split", "No split is better on both problems. 30/70 gives the best HV at 50 customers but about 41 % higher min CV at 100; both effects come from the DSDE start (max_fe schedule), not from EGECS."],
          ["ES target", "Target 5 or no ES used about 9× the local FE (82 → 724 / 1000) for the same feasibility and F1 and HV within tolerance; F2 improved on 1 of 6 seeds."],
          ["Combined", "30/70 + target 5 adds up to HV +0.0067 at 50 customers but keeps the 30/70 CV disadvantage at 100 customers."],
        ]} />
      </Section>
    </>
  );
}

function BudgetExp({ title, stats, paired }: { title: string; stats: Row[]; paired: Row[] }) {
  const arms = [...new Set(stats.map((r) => r.arm))];
  // horizontal: arm names stay readable; HV differs in the 3rd decimal, so it is drawn as dots on a zoomed axis (never as truncated bars)
  const bar = (inst: string, metric: string, digits = 4) => {
    const dot = metric === "hv";
    const color = (a: string) => (a === "Original DSDE" ? COLORS.original : /50\/50|target=3|current/.test(a) ? COLORS.proposed : COLORS.blue);
    return {
      grid: { left: 112, right: 40, top: 6, bottom: 24 },
      tooltip: { trigger: "item", formatter: (p: any) => `${p.name}<br/>${fmt(p.value, digits)}` },
      yAxis: { type: "category", data: arms, inverse: true, axisLabel: { color: COLORS.ink, fontSize: 11.5 } },
      xAxis: { ...axis(""), type: "value", scale: dot, axisLabel: { color: COLORS.ink2, fontSize: 11 } },
      series: [{ type: dot ? "scatter" : "bar", barWidth: 14, symbolSize: 11,
        label: { show: true, position: "right", fontSize: 11, color: COLORS.ink2, formatter: (p: any) => fmt(p.value, digits) },
        data: arms.map((a) => ({ value: armStat(stats, a, inst, metric), itemStyle: { color: color(a) } })) }],
    };
  };
  const panel = (inst: string, metric: string, name: string, digits?: number) => (
    <div><div className="text-[12.5px] font-semibold text-graphite">{name}</div>
      <Chart option={bar(inst, metric, digits)} height={40 + 30 * arms.length} label={`${name} by arm`} /></div>);
  const table = arms.flatMap((a) => ["Ca1-2,3,50", "Ca1-2,3,100"].map((inst) => ({
    arm: a, instance: inst, feasible: armStat(stats, a, inst, "feasible"), hv: armStat(stats, a, inst, "hv"), f2: armStat(stats, a, inst, "f2"),
    cv: armStat(stats, a, inst, "cv"), local_d_cv: armStat(stats, a, inst, "local_d_cv"), local_fe: armStat(stats, a, inst, "local_fe"),
    total_fe: armStat(stats, a, inst, "total_fe"), runtime_s: armStat(stats, a, inst, "runtime_s") })));
  return (
    <Section title={title} tone="sage">
      <Grid cols={2}>
        {panel("Ca1-2,3,50", "hv", "HV at 50 customers (higher is better; zoomed axis)")}
        {panel("Ca1-2,3,100", "cv", "min CV at 100 customers (lower is better)", 1)}
        {panel("Ca1-2,3,50", "local_fe", "local FE at 50 customers", 0)}
        {panel("Ca1-2,3,50", "runtime_s", "runtime (s) at 50 customers", 1)}
      </Grid>
      <Disclosure title="Arm means and paired verdicts" summary="means over seeds 1–6; paired verdicts by the Stage B rule">
        <DataTable rows={table} dense exportName={title.split(" — ")[0].replace(" ", "_")} cols={[
          { key: "arm", label: "Arm" }, { key: "instance", label: "Instance" }, { key: "feasible", label: "Feasible share", num: true, digits: 2 },
          { key: "hv", label: "HV", num: true, digits: 4 }, { key: "f2", label: "F2", num: true, digits: 3 }, { key: "cv", label: "min CV", num: true, digits: 1 },
          { key: "local_d_cv", label: "local ΔCV", num: true, digits: 1 }, { key: "local_fe", label: "local FE", num: true, digits: 0 },
          { key: "total_fe", label: "total FE", num: true, digits: 0 }, { key: "runtime_s", label: "runtime (s)", num: true, digits: 1 }]} />
        <DataTable rows={paired} dense cols={[{ key: "challenger", label: "Challenger" }, { key: "base", label: "Base" }, { key: "instance", label: "Instance" },
          { key: "better_by_rule", label: "Better" }, { key: "reason", label: "Reason" }]} />
      </Disclosure>
    </Section>
  );
}

function A1A2V1({ d }: { d: Abl }) {
  const tot = d.a1_counts.find((r) => r.breakdown === "total")!;
  const lv = d.a1_counts.filter((r) => r.breakdown === "customers");
  const funnel = useMemo(() => ({
    legend: { top: 0, right: 0 }, grid: { left: 56, right: 16, top: 30, bottom: 40 },
    tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
    xAxis: { ...axis("customers"), type: "category", data: lv.map((r) => `${r.subset} (${r.proposed_runs} runs)`) },
    yAxis: { ...axis("candidates (sum over the level's runs)", { nameGap: 42 }), type: "value" },
    series: [
      { name: "evaluated, rejected", type: "bar", stack: "a", itemStyle: { color: COLORS.original }, data: lv.map((r) => r.a1_evaluated_candidates - r.a1_successful_feasible_eliminations) },
      { name: "successful elimination", type: "bar", stack: "a", itemStyle: { color: COLORS.proposed }, data: lv.map((r) => r.a1_successful_feasible_eliminations) },
    ],
  }), [lv]);
  const comb = d.comparisons.filter((r) => r.mechanism.startsWith("A1 + A2") || r.mechanism.startsWith("V1 (")).filter((r) => ["f1", "f2", "hv", "unique_pareto", "total_fe", "runtime_s"].includes(r.metric));
  return (
    <>
      <Section title="A1 route elimination in the D2 benchmark" sources={d.sources.a1}>
        <Grid cols={4}>
          <Fact value={fmt(tot.a1_evaluated_candidates)} label="evaluated elimination candidates" scope={`${fmt(tot.a1_attempts)} attempts, 717 Proposed runs`} />
          <Fact value={tot.a1_successful_feasible_eliminations} label="successful feasible eliminations" scope={`in ${tot.a1_runs_with_success} runs; ${(100 * tot.a1_success_rate_per_evaluated_candidate).toFixed(1)} % of evaluated`} tone="sage" />
          <Fact value={tot.a1_points_from_elimination_in_final_front} label="elimination solutions in final fronts" scope="kept after protocol B" tone="blue" />
          <Fact value={`${tot.a1_success_f1_down_f2_up} / ${tot.a1_success_f1_down_f2_down}`} label="successes with F2 up / F2 down" scope="F1 always falls; F2 usually rises (trade-off)" tone="rose" />
        </Grid>
        <Grid className="mt-3">
          <Chart option={funnel} height={250} label="A1 evaluated candidates and successes by customer level" />
          <div>
            <DataTable rows={[
              { k: "Rejected: time window", v: tot.a1_rejected_time_window }, { k: "Rejected: battery", v: tot.a1_rejected_battery },
              { k: "Rejected: truck capacity", v: tot.a1_rejected_truck }, { k: "Outcome infeasible", v: tot.a1_outcome_infeasible },
              { k: "Rule counter routes_removed", v: tot.rule_counter_routes_removed_NOT_successes },
            ]} cols={[{ key: "k", label: "Failed attempts (a candidate can fail for several reasons)" }, { key: "v", label: "Count", num: true }]}
              rowClass={(r) => r.k.startsWith("Rule") ? "text-ink-3" : undefined} />
            <Note kind="warn" title="routes_removed is not a success count">The rule counter routes_removed ({fmt(tot.rule_counter_routes_removed_NOT_successes)}) adds the sortie-count drop of every evaluated chain move;
              only the {tot.a1_successful_feasible_eliminations} feasible eliminations above removed a drone route in an accepted solution.</Note>
          </div>
        </Grid>
        <Disclosure title="Stored before / after records (D8, 12 eliminations)" summary="F1 falls by one drone trip; F2 and energy move with the receiving routes">
          <DataTable rows={d.a1_tradeoffs} dense exportName="a1_tradeoffs" cols={[
            { key: "a1_id", label: "ID" }, { key: "instance", label: "Instance" }, { key: "seed", label: "Seed", num: true },
            { key: "f1_before", label: "F1 before", num: true, digits: 2 }, { key: "f1_after", label: "F1 after", num: true, digits: 2 },
            { key: "f2_before", label: "F2 before", num: true, digits: 3 }, { key: "f2_after", label: "F2 after", num: true, digits: 3 },
            { key: "drone_routes_before", label: "Routes before", num: true }, { key: "drone_routes_after", label: "after", num: true },
            { key: "drone_Wh_before", label: "Drone Wh before", num: true, digits: 0 }, { key: "drone_Wh_after", label: "after", num: true, digits: 0 },
            { key: "after_in_final_pareto", label: "In final set" }]} />
          <button className="text-[13px] text-sage-dark font-semibold cursor-pointer" onClick={() => go("proposed", "mechanisms", "A1")}>Open the A1 before / after view →</button>
        </Disclosure>
      </Section>
      <Section title="A2 and V1: combined and individual evidence" tone="blue" sources={d.sources.comparisons}>
        <Note kind="limit" title="No isolated A2 or V1 effect">No controlled record switches A2 off on its own, and V1 is compared only against the A1 + A2 stage (development, seeds 1–6).
          The D2 benchmark ran only the final method, so A2 and V1 have no separate benchmark effect (DR26); no percentage is attributed to either of them alone.</Note>
        <DataTable rows={comb} exportName="a2_v1_development_comparisons" caption="Development comparisons (Ca1-2,3 problems, seeds 1–6). A1 + A2 is measured as one step." cols={[
          { key: "mechanism", label: "Step", width: "250px" }, { key: "baseline", label: "Baseline" }, { key: "metric", label: "Metric", render: (r) => METRIC_LABEL[r.metric] ?? r.metric },
          { key: "valid_pairs", label: "Pairs", num: true }, { key: "pct_paired_mean", label: "Mean paired %", render: (r) => <Delta v={r.pct_paired_mean} better="higher" /> },
          { key: "wtl", label: "W/T/L", render: (r) => `${r.wins}/${r.ties}/${r.losses}` }]} />
        <p className="text-[12.5px] text-ink-2 mt-1">% sign: positive = the step is better (for cost metrics a decrease). Mechanism behaviour itself — which candidates A2 and V1 put first — is shown on real
          solutions in the mechanism views:</p>
        <div className="flex gap-4 text-[13px] mt-1">
          <button className="text-sage-dark font-semibold cursor-pointer" onClick={() => go("proposed", "mechanisms", "A2")}>A2 candidate ranking →</button>
          <button className="text-sage-dark font-semibold cursor-pointer" onClick={() => go("proposed", "mechanisms", "V1")}>V1 global order →</button>
          <button className="text-sage-dark font-semibold cursor-pointer" onClick={() => go("proposed", "stopping")}>Pareto-ES replay →</button>
        </div>
      </Section>
    </>
  );
}

function History({ d }: { d: Abl }) {
  const keep = ["EC local search (full neighbourhood)", "EGECS vs EC (granular candidate lists)", "V2 (intra-route F2), eliminated"];
  const rows = d.comparisons.filter((r) => keep.includes(r.mechanism) && ["f1", "f2", "hv", "total_fe", "runtime_s"].includes(r.metric));
  return (
    <Section title="Abandoned or replaced variants" sources={d.sources.comparisons}>
      <p className="text-[13px] mb-2">Kept only as context for the final design. None of these is part of the final configuration.</p>
      <KV items={[
        ["EC (full neighbourhood)", "first local search; replaced by EGECS, which restricts moves to granular candidate lists at the same quality and lower cost"],
        ["V2 intra-route F2", "eliminated; archived on the experiment/f2-improvement branch"],
      ]} />
      <DataTable rows={rows} dense exportName="development_history" cols={[
        { key: "mechanism", label: "Comparison", width: "260px" }, { key: "challenger", label: "Challenger" }, { key: "baseline", label: "Baseline" },
        { key: "metric", label: "Metric", render: (r) => METRIC_LABEL[r.metric] ?? r.metric }, { key: "valid_pairs", label: "Pairs", num: true },
        { key: "pct_paired_mean", label: "Mean paired %", render: (r) => <Delta v={r.pct_paired_mean} better="higher" /> },
        { key: "wtl", label: "W/T/L", render: (r) => `${r.wins}/${r.ties}/${r.losses}` }, { key: "reason", label: "Note" }]} />
    </Section>
  );
}
