import { useApi, Row, Src } from "../lib/api";
import { feasSentence, fmt, pct } from "../lib/format";
import { go } from "../lib/router";
import { DataTable, Disclosure, ErrorBox, Fact, Grid, KV, Loading, PageHeader, Section, Sources, Tag } from "../components/ui";
import { SystemSchematic } from "../components/SolutionMap";
import { COLORS } from "../components/Chart";

type OverviewData = {
  scope: {
    inventory: { source_files: number; named_records: number; unique_problems: number; customer_levels: number[]; families: string[]; note: string; source: Src };
    groups: { id: string; label: string; seeds: string; problems: number; runs: number; note: string }[];
    unique_runs: number; unique_runs_rule: string;
    solutions: { stored: number; verified_feasible: number; diagnostic: number; k2_excluded: number };
    sources: Src[];
  };
  headline: Row[]; headline_group: string; k2_versions: { version: string; pct_of_instance_means: number }[];
  limitations: Row[]; sources: Src[];
};

const TEAM: [string, string][] = [
  ["Zeynep Soyucak", "Industrial Engineering"],
  ["Ümmü Eslem Çakır", "Industrial Engineering"],
  ["Ömer Tarık Çandır", "Software Engineering"],
];

const KEY_LIMITS = ["L01", "L02", "L06", "L07", "L10", "L11", "L14"];

function Better({ r }: { r: Row }) {
  if (r.significant_holm === null || r.significant_holm === undefined) return <span className="text-ink-3">not tested</span>;
  if (!r.significant_holm) return <Tag>not significant</Tag>;
  return <Tag tone="ok">significant (Holm)</Tag>;
}

export function Overview() {
  const q = useApi<OverviewData>("/api/overview");
  if (q.loading) return <Loading />;
  if (!q.data) return <ErrorBox error={q.error} />;
  const d = q.data, sc = d.scope;
  const feas = d.headline.find((r) => r.metric === "feasible");
  const f2 = d.headline.find((r) => r.metric === "f2"), rt = d.headline.find((r) => r.metric === "runtime_s");
  const up = d.headline.find((r) => r.metric === "unique_pareto");
  return (
    <div>
      <PageHeader title="Project Overview"
        lead={<>Multi-objective Two-Echelon Vehicle–Drone Routing with Load-Dependent Drones and Pickup/Delivery Time Windows
          (2E-VRPLDTW): reproduction of the published DSDE algorithm and a hybrid local-search extension.</>}
        scope="Main study: θ = 5, protocol B (original time windows)" />

      <div className="flex flex-wrap items-baseline gap-x-6 gap-y-1 mb-5 px-4 py-2.5 border border-line rounded bg-white text-[13.5px]">
        <span className="font-medium">ENS001 · Team 5</span>
        {TEAM.map(([name, dept]) => (
          <span key={name}><span className="font-medium">{name}</span> <span className="text-ink-2">— {dept}</span></span>
        ))}
      </div>

      {feas && <Section title="Key results — group C (239 problems × seeds 7–9, verified)" tone="sage">
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-6 gap-y-4 mb-3">
          {f2 && <Fact tone="sage" value={pct(f2.pct_of_instance_means)} label="lower F2 operational cost (both-feasible pairs)"
            scope={`W/T/L ${f2.wins}/${f2.ties}/${f2.losses}, Holm p = ${fmt(f2.p_holm, 3)}`} />}
          {rt && <Fact tone="sage" value={pct(rt.pct_of_instance_means)} label="lower total runtime"
            scope={`${fmt(rt.orig_mean_pairs, 1)} s → ${fmt(rt.prop_mean_pairs, 1)} s mean; ratio only (L11)`} />}
          {up && <Fact tone="sage" value={pct(up.pct_of_instance_means)} label="more unique non-dominated feasible solutions"
            scope={`${fmt(up.orig_mean_pairs, 2)} → ${fmt(up.prop_mean_pairs, 2)} per run, Holm significant`} />}
          <Fact tone="rose" value="n.s." label="F1, HV and IGD+" scope="no significant difference (Holm)" />
        </div>
      </Section>}

      <Grid cols={2}>
        <Section title="The study at a glance">
          <KV items={[
            ["Problem", <>Trucks carry delivery parcels from depots to satellites. Drones launched at satellites serve delivery or
              pickup customers in multi-customer sorties within hard time windows; drone energy depends on the payload of each leg.</>],
            ["Objectives", <>Fixed activation cost <b>F1</b> and operational cost <b>F2</b> (truck distance + drone energy).</>],
            ["Original method", <>DSDE — a constrained multi-objective differential evolution with decision-space diversity
              enhancement (Fan Yu et al., Transportation Research Part E 217, 2027). Reproduced from the authors' MATLAB code
              as a source-faithful Python port. <a href="#/dsde" onClick={(e) => { e.preventDefault(); go("dsde"); }}>Original DSDE</a></>],
            ["What we developed", <>DSDE + Extended Granular Ejection Chain Search (EGECS) + A1 route elimination + A2 load-aware
              order + V1 F2 order + Pareto-based Early Stopping, inside the same 2000-FE budget.
              {" "}<a href="#/proposed" onClick={(e) => { e.preventDefault(); go("proposed"); }}>Proposed Method</a></>],
            ["Evaluation", <>Paired runs (same problem, same seed) of both methods. Feasibility uses the source evaluator with the
              original windows (protocol B); per-instance Wilcoxon tests with Holm correction.</>],
            ["Main findings", <>On 239 problems (seeds 7–9) the Proposed Method lowers F2 and runtime and finds more non-dominated
              feasible solutions. F1, HV and IGD+ show no significant difference.
              {feas && <> {feasSentence(feas)} At 15 customers, however, the Proposed Method is feasible in significantly fewer
              runs (Holm-adjusted).</>}</>],
          ]} />
        </Section>
        <Section title="Two-echelon system" tone="blue">
          <SystemSchematic />
          <div className="text-[12.5px] text-ink-2 mt-1">Schematic of the two-echelon structure (not a computed solution). A sortie ends at the nearest satellite of its last customer (dashed when that is another satellite).
            A real decoded solution is shown in <a href="#/problem" onClick={(e) => { e.preventDefault(); go("problem"); }}>Problem Definition</a>.</div>
        </Section>
      </Grid>

      <Section title="Original DSDE and Proposed Method — the difference" tone="rose">
        <table className="sci">
          <thead><tr><th style={{ width: 200 }}>Step</th>
            <th style={{ background: "#f4e6ec", borderBottomColor: COLORS.original }}><span style={{ color: COLORS.original }}>■</span> Original DSDE</th>
            <th style={{ background: "#e4ede7", borderBottomColor: COLORS.proposed }}><span style={{ color: COLORS.proposed }}>■</span> Proposed Method</th></tr></thead>
          <tbody>
            <tr><td>Global search</td><td>DSDE, N = 20, 2000 FE</td><td>The same DSDE code, unchanged, 1000 FE</td></tr>
            <tr><td>Local search</td><td>Only the decoder's 1-0 relocate inside each sortie</td><td>A1 route elimination, then EGECS on the DSDE population (≤ 1000 FE, ≤ 500 per seed)</td></tr>
            <tr><td>Stopping</td><td>FE budget</td><td>Pareto-ES: 3 feasible, mutually non-dominated local solutions, or the budget</td></tr>
            <tr><td>Final set</td><td>Feasible (F1, F2) non-dominated members of population + archive, protocol B</td><td>Same rule over the DSDE pool and the accepted local candidates</td></tr>
          </tbody>
        </table>
      </Section>

      <Grid cols={2}>
        <Section title="Benchmark and experiment scope" sources={[sc.inventory.source, ...sc.sources]}>
          <p className="mb-2 text-ink-2">{sc.inventory.source_files} instance files → {sc.inventory.named_records} named records →{" "}
            <b>{sc.inventory.unique_problems} unique problems</b>; families {sc.inventory.families.join(", ")}; {sc.inventory.customer_levels.join(" / ")} customers
            ({sc.inventory.note}).</p>
          <DataTable rows={sc.groups} cols={[
            { key: "id", label: "Group" }, { key: "label", label: "Experiment" }, { key: "seeds", label: "Seeds" },
            { key: "problems", label: "Problems", num: true }, { key: "runs", label: "Runs", num: true }, { key: "note", label: "Note" }]} />
          <p className="mt-2 text-[13px]"><b>{sc.unique_runs.toLocaleString()} unique runs</b> in the main study: {sc.unique_runs_rule}.
            Stored solutions: {sc.solutions.stored.toLocaleString()} = {sc.solutions.verified_feasible.toLocaleString()} verified feasible
            + {sc.solutions.diagnostic.toLocaleString()} diagnostic (incl. {sc.solutions.k2_excluded} K2-excluded). θ = 0 experiments,
            ablations and MATLAB parity runs are separate and not counted here.</p>
        </Section>

        <Section title="Key limitations" sources={[{ path: "artifacts/stage_d/D9_research_closure/tables/limitations_register.csv" }]}>
          <ul className="list-none p-0 m-0 text-[13px] space-y-1">
            {d.limitations.filter((l) => KEY_LIMITS.includes(l.id)).map((l) => (
              <li key={l.id} className="grid grid-cols-[38px_1fr] gap-2"><span className="mono text-ink-3">{l.id}</span>
                <span><b className="font-medium">{l.limitation}</b> <span className="text-ink-2">— {l.known_effect}</span></span></li>
            ))}
          </ul>
          <Disclosure title={`All ${d.limitations.length} registered limitations`} summary="category, known effect and reporting advice">
            <DataTable dense rows={d.limitations} cols={[{ key: "id", label: "ID" }, { key: "category", label: "Category" },
              { key: "limitation", label: "Limitation" }, { key: "known_effect", label: "Known effect" }, { key: "reporting_advice", label: "Reporting" }]} />
          </Disclosure>
        </Section>
      </Grid>

      <Section title="All headline metrics — group C" sources={d.sources}>
        <DataTable rows={d.headline} cols={[
          { key: "label", label: "Metric" },
          { key: "feasibility_filter", label: "Runs", render: (r) => `${r.n_pairs_eligible} pairs / ${r.n_instances} inst. (${r.feasibility_filter})` },
          { key: "orig_mean_pairs", label: <span><span style={{ color: COLORS.original }}>■</span> Original mean</span>, num: true, digits: 4 },
          { key: "prop_mean_pairs", label: <span><span style={{ color: COLORS.proposed }}>■</span> Proposed mean</span>, num: true, digits: 4 },
          { key: "pct_of_instance_means", label: "Δ % of instance means", num: true, render: (r) => pct(r.pct_of_instance_means) },
          { key: "wins", label: "W / T / L", num: true, render: (r) => `${fmt(r.wins)} / ${fmt(r.ties)} / ${fmt(r.losses)}` },
          { key: "p_holm", label: "Holm p", num: true, render: (r) => fmt(r.p_holm, 3) },
          { key: "significant_holm", label: "Test", render: (r) => <Better r={r} /> },
        ]} />
        <p className="mt-2 text-[13px] text-ink"><b>Inference.</b> The local search pays off in operational cost, runtime and the number
          of Pareto solutions; it does not change fixed cost, HV, IGD+ or how often a run is feasible.</p>
        <Disclosure title="How to read this table" summary="Δ % sign, W/T/L, K2 versions, eligible pairs">
        <p className="text-[12.5px] text-ink-2">Δ % sign: positive = Proposed better (lower cost / CV / FE / runtime, higher HV and
          Pareto count; IGD+ lower). W / T / L counts seed pairs (Proposed wins / ties / losses). Values are the verified post-K2 versions:
          the Pareto-count Δ is {pct(d.k2_versions.find((v) => v.version.startsWith("verified"))?.pct_of_instance_means)} (stored before the
          K2 exclusion: {pct(d.k2_versions.find((v) => v.version.startsWith("stored"))?.pct_of_instance_means)}).</p>
        {feas && <p className="text-[12.5px] text-ink-2 mt-1">Feasibility: {pct(100 * feas.orig_mean_pairs, 1)} of Original runs and{" "}
          {pct(100 * feas.prop_mean_pairs, 1)} of Proposed runs are feasible (W/T/L {feas.wins}/{feas.ties}/{feas.losses},
          {feas.significant_holm ? " significant" : " not significant"}). Both-feasible metrics (F1, F2, HV, IGD+) use only the {f2?.n_pairs_eligible ?? "N/A"} pairs where both runs are feasible.
          Runtimes were measured under parallel load (6 workers) and are compared as ratios only (L11).</p>}
        </Disclosure>
      </Section>

      <Section title="Contributions">
        <ol className="m-0 pl-5 text-[13px] space-y-1">
          <li>Source-faithful Python reproduction of the published DSDE MATLAB code, with MATLAB–Python parity checks and a register of
            28 documented paper–code differences.</li>
          <li>A hybrid method that keeps DSDE unchanged and adds a granular ejection-chain local search with route elimination,
            load-aware and F2-ordered candidate ordering, and Pareto-based early stopping, at no higher FE budget.</li>
          <li>A paired evaluation on all 239 benchmark problems under one explicit feasibility protocol, with independent validation of
            every stored solution against the mathematical model (Eq. 3–41).</li>
        </ol>
        <Sources items={[{ path: "artifacts/stage_d/D9_research_closure/final_research_audit.md" }]} />
      </Section>
    </div>
  );
}
