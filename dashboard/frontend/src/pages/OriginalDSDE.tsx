import { useEffect, useMemo, useState } from "react";
import { postJSON, useApi, Row, Src } from "../lib/api";
import { fmt, frac } from "../lib/format";
import { go } from "../lib/router";
import { DataTable, Disclosure, ErrorBox, Grid, H3, KV, Loading, Note, PageHeader, Section, Segmented, Sources, Swatch, Tabs, Tag } from "../components/ui";
import { Eq, M } from "../components/Math";
import { Flow, FNode, FEdge } from "../components/Flow";
import { Chart, COLORS, axis } from "../components/Chart";
import { SolutionMap, Sol, Inst } from "../components/SolutionMap";

const TABS = [
  { id: "architecture", label: "Algorithm Overview & Architecture" },
  { id: "decoder", label: "Solution Representation & Decoder" },
  { id: "evolution", label: "Evolution, Selection & Constraints" },
  { id: "parameters", label: "Algorithm Parameters" },
  { id: "theta", label: "Theta Configuration & Reproduction" },
];
const SRC_DSDE = "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Algorithms/Multi-objective optimization/DSDE/DSDE.m";

export function OriginalDSDE({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "architecture";
  return (
    <div>
      <PageHeader title="Original DSDE"
        lead="Constrained multi-objective evolutionary algorithm with Decision-Space Diversity Enhancement, as implemented in the
          authors' MATLAB code. Where the paper and the code differ, the code's behaviour is kept and the difference is documented."
        scope={<>Reference: authors' MATLAB source → <code>baseline_py</code> (source-faithful port)</>} />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("dsde", id)} />
      {active === "architecture" && <Architecture />}
      {active === "decoder" && <Decoder />}
      {active === "evolution" && <Evolution />}
      {active === "parameters" && <Parameters />}
      {active === "theta" && <Theta />}
    </div>
  );
}

/* ------------------------------------------------------------------ architecture */
const FLOW_N: FNode[] = [
  { id: "init", col: 0, row: 0, kind: "io", title: "Initialization", sub: "N = 20 genotypes x ∈ [0,1]¹⁰, uniform" },
  { id: "eval0", col: 0, row: 1, tone: "blue", title: "Problem Evaluation", sub: "schedule, TWR windows, elite guidance, decode" },
  { id: "arch0", col: 0, row: 2, tone: "rose", title: "Archive update", sub: "feasible first front, ≤ N" },
  { id: "term", col: 0, row: 3, kind: "decision", title: "FE < maxFE", sub: "maxFE = 2000; N = 20 FE per generation" },
  { id: "mate", col: 1, row: 3, tone: "rose", title: "Tournament selection", sub: "binary, on CV (Σ max(0,c))" },
  { id: "nb", col: 2, row: 3, tone: "rose", title: "Neighbor_Sort", sub: "2 random cosine neighbours of 10" },
  { id: "de", col: 2, row: 4, tone: "rose", title: "OperatorDE", sub: "DE + polynomial mutation; CR, F, proM, disM ~ U(0,1)" },
  { id: "eval", col: 2, row: 5, tone: "blue", title: "Problem Evaluation", sub: "N offspring decoded and evaluated" },
  { id: "r", col: 1, row: 5, tone: "rose", title: "Niche radius R", sub: "R = D^(1/3) · (1 − exp(−(g−μ)²/2σ²))" },
  { id: "sel", col: 1, row: 6, tone: "rose", kind: "decision", title: "Environmental selection", sub: "branch by FE and R (parents + offspring)" },
  { id: "arch", col: 1, row: 7, tone: "rose", title: "Archive update", sub: "archive + population + offspring" },
  { id: "sig", col: 1, row: 8, tone: "rose", title: "Convergence check → σ", sub: "PND > 0.9 and ROC < 1e-3 (once)" },
  { id: "out", col: 0, row: 5, kind: "io", title: "Output: population", sub: "archive kept separately (DR07)" },
  { id: "pb", col: 0, row: 6, kind: "phase", title: "Protocol B (this study)", sub: "re-evaluate pool at original windows; feasible (F1,F2) ND set" },
];
const FLOW_E: FEdge[] = [
  { from: "init", to: "eval0" }, { from: "eval0", to: "arch0" }, { from: "arch0", to: "term" },
  { from: "term", to: "mate", label: "yes" }, { from: "mate", to: "nb" }, { from: "nb", to: "de" }, { from: "de", to: "eval" },
  { from: "eval", to: "r" }, { from: "r", to: "sel" }, { from: "sel", to: "arch" }, { from: "arch", to: "sig" },
  { from: "sig", to: "term", via: "left", dashed: true, label: "next generation" }, { from: "term", to: "out", label: "no" },
  { from: "out", to: "pb" },
];

function Architecture() {
  return (
    <div>
      <Grid cols={2}>
        <Section title="Purpose and basis" sources={[{ path: "Article_2.pdf", note: "§4, Algorithm 1, Fig. 7" }, { path: SRC_DSDE }]}>
          <KV items={[
            ["Full name", "Decision Space Diversity Enhancement (DSDE) — constrained multi-objective differential evolution"],
            ["Purpose", "Approximate the (F1, F2) Pareto front of the 2E-VRPLDTW under hard time windows, payload and battery constraints"],
            ["Search engine", "Differential Evolution on a real-valued strategy genotype; every individual is decoded into routes by a constructive heuristic"],
            ["Diversity", "Decision-space niche dominance (DSDN-CDP, Eq. 49–50): dominance only between solutions closer than a radius R"],
            ["Constraint handling", "Constrained dominance (CDP, Eq. 48), ε-tolerance schedule (Eq. 51) and dynamic time-window relaxation during the search"],
            ["Elite guidance", "Hybrid elite-guided / elite-attracted perturbation of the genotypes before decoding (Eq. 52–54; code form differs, DR13)"],
            ["Framework", "PlatEMO (MATLAB); the study uses a Python port verified against the MATLAB code"],
          ]} />
          <H3>Literature cited by the paper for these components</H3>
          <ul className="text-[12.5px] text-ink-2 m-0 pl-5">
            <li>Constrained Pareto dominance and the CMOP definition — Deb et al. (2002)</li>
            <li>Decision-space niche CDP — Yu et al. (2026)</li>
            <li>ε-constraint handling schedule — Fan et al. (2019)</li>
            <li>Truncation by smallest distances — Zitzler et al. (2001, SPEA2)</li>
            <li>Load-dependent drone power — Dorling et al. (2016); cost settings — Jung (2025)</li>
          </ul>
        </Section>
        <Section title="Inputs and outputs">
          <DataTable rows={[
            { io: "Input", item: "Benchmark instance", detail: "depots, satellites, customers (type, demand, window, service time) from Instance/*.csv" },
            { io: "Input", item: "Fleet / physics", detail: "K1 = 100 kg, K2 = 10 kg, E = 550 Wh, speeds 30 / 10 km/h, θ = 5 (source)" },
            { io: "Input", item: "Algorithm settings", detail: "N = 20, maxFE = 2000, D = 10, neighbour size 10, Tc ratio 0.8, cp = 2" },
            { io: "Internal", item: "Genotype", detail: "x ∈ [0,1]^10 per individual (strategy weights, not a permutation)" },
            { io: "Internal", item: "Phenotype", detail: "route2: flat second-echelon vector of sorties; seq_sat: truck trips (from insert_sat)" },
            { io: "Output", item: "Population", detail: "N solutions with objectives (F1, F2) and evaluator terms c1..c5 (relaxed windows of their evaluation time)" },
            { io: "Output", item: "Archive", detail: "feasible non-dominated solutions, kept separately (source returns the population)" },
          ]} cols={[{ key: "io", label: "", width: "70px" }, { key: "item", label: "Item", width: "130px" }, { key: "detail", label: "Content" }]} />
          <Note kind="warn">The population objectives and CV stored by DSDE were computed with relaxed time windows. Every result in this study is
            re-evaluated with the original windows (protocol B) before feasibility is decided (DR12).</Note>
        </Section>
      </Grid>
      <Section title="Algorithm flow (DSDE.m, as executed)" tone="rose" sources={[{ path: SRC_DSDE, note: "main loop" }, { path: "baseline_py/dsde.py", note: "run_dsde" }]}>
        <Flow nodes={FLOW_N} edges={FLOW_E} colW={262} nodeW={236} rowH={70} nodeH={54}
          caption="Each Problem Evaluation decodes N genotypes and spends N FE; the loop ends when FE = maxFE (100 generations at N = 20, maxFE = 2000)."
          legend={<><Swatch color={COLORS.original} label="DSDE operator" /><Swatch color="#5f8fae" label="decode + evaluation" /><Swatch color="#303634" label="study protocol" /></>} />
      </Section>
    </div>
  );
}

/* ------------------------------------------------------------------ decoder */
const GENES: [string, string, string][] = [
  ["x_1 … x_6", "feature weights", "θ_k = x_k, w = softmax(θ); score = Σ w_k · feature_k"],
  ["x_7, x_8", "tie-break phase", "score += 0.1 · sin(2π (i/|Z| · x_7 + x_8)) for customer i"],
  ["x_9", "local-search level", "1-0 relocate iterations: 3 if x_9 < 1/3, 5 if < 2/3, else 10"],
  ["x_10", "not read", "D = 10 in Ca*_TW.m, aimFcn6 reads x(1:9)"],
];
const FEATURES: [string, string][] = [
  ["\\text{centre}_z = (e_z + l_z)/2", "time-window centre (min–max normalised)"],
  ["\\text{width}_z = (l_z - e_z)/\\max(l - e)", "time-window width"],
  ["\\min_s d_{sz}", "distance to the nearest satellite (normalised)"],
  ["D_z/\\max D", "demand"],
  ["l_z - (e_z + t_{s^*z})", "time slack after flying from the nearest satellite (normalised)"],
  ["(5 + D_z)^{1.5}\\,\\min_s d_{sz}", "load sensitivity of the energy (normalised)"],
];
const DEC_N: FNode[] = [
  { id: "x", col: 0, row: 0, kind: "io", title: "Genotype x", sub: "10 values in [0,1]" },
  { id: "sc", col: 1, row: 0, tone: "blue", title: "customer_scores", sub: "6 features, softmax weights, tie-break" },
  { id: "con", col: 2, row: 0, tone: "blue", title: "construct_routes", sub: "greedy insertion in score order" },
  { id: "ins", col: 2, row: 1, tone: "blue", title: "instert_cus", sub: "best feasible place or new sortie (K2, battery, window)" },
  { id: "rem", col: 1, row: 1, tone: "blue", title: "route elimination", sub: "empty small sorties, ≤ 3 removals" },
  { id: "ls", col: 0, row: 1, tone: "blue", title: "local_search", sub: "1-0 relocate inside each sortie" },
  { id: "is", col: 0, row: 2, tone: "blue", title: "insert_sat", sub: "truck trips and satellite delivery loads" },
  { id: "ev", col: 1, row: 2, tone: "blue", title: "msecond / mfirst / time_violate", sub: "energy & c2; truck cost & c3; lateness c4" },
  { id: "o", col: 2, row: 2, kind: "io", title: "F1, F2, c1..c5", sub: "+ route2, seq_sat, end_sat" },
];
const DEC_E: FEdge[] = [{ from: "x", to: "sc" }, { from: "sc", to: "con" }, { from: "con", to: "ins" }, { from: "ins", to: "rem" }, { from: "rem", to: "ls" },
  { from: "ls", to: "is" }, { from: "is", to: "ev" }, { from: "ev", to: "o" }];

type DecodeOut = { route2: number[]; sorties: { start: number; customers: number[]; end: number; types: string[] }[]; objectives: { f1: number; f2: number };
  constraints: Record<string, number>; evaluator_feasible: boolean; feature_weights: { feature: string; x: number; weight: number }[]; priority_order: number[];
  local_search_iterations: number; seq_sat: number[]; elapsed_s: number; label: string; source: string; num_sat: number };

function Decoder() {
  const ex = useApi<{ solution: Sol; instance: Inst; source: Src }>(`/api/solutions/${encodeURIComponent("Ca1-2,3,30|s7|orig|pareto1")}`);
  return (
    <div>
      <Grid cols={2}>
        <Section title="Genotype (decision vector)" sources={[{ path: "baseline_py/decoder.py", note: "customer_scores (aimFcn6.m port)" }, { path: "baseline_py/problem.py", note: "D = 10" }]}>
          <p className="text-[13px] text-ink-2 mb-2">The DE operates on a 10-dimensional real vector that parameterises a constructive routing heuristic.
            It is not a customer permutation: the same vector can be decoded on any instance.</p>
          <DataTable rows={GENES.map(([g, r, t]) => ({ g, r, t }))} cols={[{ key: "g", label: "Gene", width: "90px", render: (r) => <M t={r.g} /> },
            { key: "r", label: "Role", width: "130px" }, { key: "t", label: "Use in the decoder" }]} />
          <H3>Customer features</H3>
          <table className="sci"><tbody>{FEATURES.map(([f, t], i) => <tr key={i}><td className="mono text-ink-3" style={{ width: 30 }}>{i + 1}</td><td><M t={f} /></td><td>{t}</td></tr>)}</tbody></table>
        </Section>
        <Section title="Decoding steps (aimFcn6.m)" sources={[{ path: "DSDE-2EVRPLDTW-main/PlatEMO-2EVRPLDTW/Algorithms/2E-VRPLDTW/aimFcn6.m" }]}>
          <ol className="text-[12.5px] text-ink-2 pl-5 mt-2 space-y-0.5">
            <li>Customers are taken in ascending score; up to 20 candidates per step are tried for the cheapest feasible insertion.</li>
            <li>Insertion is either into an existing sortie or a new sortie at a satellite (instert_cus / open_new_subroute); the decoder never builds a sortie over K2.</li>
            <li>A route-elimination pass tries to empty the smallest sorties (at most 3 removals).</li>
            <li>A 1-0 relocate local search moves customers inside their sortie while CV (c5) or F1 + F2 improves.</li>
            <li>insert_sat builds the truck trips from the satellites' delivery loads; the evaluator computes F1, F2 and c1..c5.</li>
          </ol>
        </Section>
      </Grid>
      <Section title="Decoder flow" tone="blue">
        <Flow nodes={DEC_N} edges={DEC_E} colW={290} nodeW={250} rowH={76} nodeH={54} />
      </Section>
      <DecodeDemo />
      <Section title="Stored decoded solution (experiment record)" tone="rose" sources={ex.data ? [ex.data.source] : []}>
        <p className="text-[13px] text-ink-2 mb-2">The raw records keep the decoded routes (route2, trucks, sorties) but not the genotype, so the
          genotype → route step of a stored run cannot be replayed from the records. The decoded result of a real run:</p>
        {ex.data && <>
          <div className="mono text-[11.5px] text-ink-2 mb-2 break-all">route2 = [{ex.data.solution.route2.join(", ")}]</div>
          <SolutionMap sol={ex.data.solution} inst={ex.data.instance} color={COLORS.original} height={360} />
        </>}
      </Section>
    </div>
  );
}

function DecodeDemo() {
  const inst = useApi<{ instances: string[] }>("/api/decode/instances");
  const [name, setName] = useState("Ca1-2,3,15");
  const [theta, setTheta] = useState<5 | 0>(5);
  const [x, setX] = useState<number[]>([0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.37, 0.61, 0.5, 0.5]);
  const [out, setOut] = useState<DecodeOut | null>(null);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    const h = setTimeout(() => {
      postJSON<DecodeOut>("/api/decode", { instance: name, x, theta }).then((r) => { setOut(r); setErr(null); }, (e) => setErr(String(e)));
    }, 180);
    return () => clearTimeout(h);
  }, [name, x, theta]);
  return (
    <Section title="Interactive decode" tone="blue" aside={<Tag tone="blue">Illustrative Example</Tag>}>
      <Note kind="demo">Calls the source-faithful decoder once on the vector below (original windows, chosen θ). It does not run DSDE:
        no population, no elite guidance, no window relaxation. Not an experiment record. Limited to 15-customer instances. θ changes only the lateness term c4, not F1 or F2.</Note>
      <div className="grid grid-cols-1 xl:grid-cols-[360px_1fr] gap-6 mt-2">
        <div className="text-[12.5px]">
          <div className="flex gap-3 items-center mb-2 flex-wrap">
            <label>Instance <select value={name} onChange={(e) => setName(e.target.value)} className="border border-line bg-panel px-1 py-0.5 ml-1">
              {(inst.data?.instances ?? [name]).map((n) => <option key={n}>{n}</option>)}</select></label>
            <Segmented label="θ" value={theta} onChange={setTheta} options={[{ value: 5, label: "5" }, { value: 0, label: "0" }]} />
          </div>
          {x.slice(0, 9).map((v, i) => (
            <label key={i} className="grid grid-cols-[34px_1fr_42px] items-center gap-2">
              <span className="mono text-ink-3">x{i + 1}</span>
              <input type="range" min={0} max={1} step={0.01} value={v} className="accent-[#3d7660]"
                onChange={(e) => setX(x.map((y, j) => (j === i ? Number(e.target.value) : y)))} />
              <span className="tabular-nums text-right">{v.toFixed(2)}</span>
            </label>
          ))}
          <button className="mt-2 text-sage-dark cursor-pointer" onClick={() => setX(Array.from({ length: 10 }, () => Math.round(Math.random() * 100) / 100))}>Random vector</button>
        </div>
        <div>
          {err && <ErrorBox error={err} />}
          {out && <>
            <KV items={[
              ["Objectives", `F1 = ${fmt(out.objectives.f1, 2)}, F2 = ${fmt(out.objectives.f2, 4)}`],
              ["Evaluator terms", <>c1..c4 = {["c1", "c2", "c3", "c4"].map((k) => fmt(out.constraints[k], 2)).join(" / ")} → {out.evaluator_feasible ? <Tag tone="ok">feasible</Tag> : <Tag tone="bad">infeasible</Tag>}</>],
              ["Priority order (first 15)", <span className="mono">{out.priority_order.slice(0, 15).join(" ")}</span>],
              ["Local search", `${out.local_search_iterations} iterations (x9)`],
              ["seq_sat (source truck vector)", <span className="mono">[{out.seq_sat.join(", ")}]</span>],
              ["Decode time", `${fmt(out.elapsed_s * 1000, 1)} ms (server)`],
            ]} />
            <DataTable dense rows={out.feature_weights} cols={[{ key: "feature", label: "Feature" }, { key: "x", label: "x", num: true, digits: 2 }, { key: "weight", label: "Weight", num: true, digits: 3 }]} />
            <DataTable dense rows={out.sorties.map((s, i) => ({ i: i + 1, ...s }))} cols={[{ key: "i", label: "Sortie", num: true },
              { key: "start", label: "Launch → recovery", render: (r) => `S${r.start} → S${r.end}` },
              { key: "customers", label: "Customers (D = delivery, P = pickup)", render: (r) => <span className="mono">{r.customers.map((c: number, j: number) => `${r.types[j]}${c}`).join(" ")}</span> }]} />
          </>}
        </div>
      </div>
    </Section>
  );
}

/* ------------------------------------------------------------------ evolution */
type Mech = { m: string; when: string; key: string; how: string; src: string; diff?: string };
/** Mechanisms of the executed MATLAB code (DSDE.m, Ca*_TW.m, operators), grouped by the step of one generation. */
const STAGES: { id: string; title: string; text: string; items: Mech[] }[] = [
  { id: "eval", title: "1 · Evaluate", text: "every Evaluation call: schedule, window relaxation, elite guidance, decode and CV", items: [
    { m: "Initialization", when: "once", key: "\\mathbf{x}_i \\sim U[0,1]^{10},\\ i = 1..N,\\ N = 20", how: "N = 20 genotypes uniform in [0,1]^10; evaluated like offspring", src: "PROBLEM.Initialization" },
    { m: "Schedule (y, β, η)", when: "every Evaluation", key: "r = 1 + e^{-15(FE/(0.8\\,maxFE) - 0.5)},\\ y = 0.5 - \\tfrac{0.5}{r},\\ \\beta = 1-y,\\ \\eta = 1-\\tfrac1r", how: "ratio = 1 + exp(−15 (FE/(0.8 maxFE) − 0.5)); y = 0.5 − 0.5/ratio; β = 1 − y; η = 1 − 1/ratio; y = 0 after 0.8 maxFE", src: "Ca*_TW.m Evaluation" },
    { m: "Time-window relaxation (TWR)", when: "FE ≤ 0.8 maxFE", key: "[\\,e_z(1-y),\\ l_z(1+y)\\,]", how: "windows [e (1 − y), l (1 + y)] for decoding and CV; original windows afterwards", src: "Ca*_TW.m Evaluation",
      diff: "DR12: the paper describes relaxation of non-mandatory constraints; the code widens the windows, so stored CV of earlier evaluations is stale." },
    { m: "Elite guidance", when: "every Evaluation", key: "\\mathbf{x} + \\eta(\\mathbf{r}-0.5)(\\mathbf{e}-0.5)\\ \\text{or}\\ \\mathbf{x} + \\beta|\\mathbf{e}-\\mathbf{x}|(\\mathbf{e}-\\mathbf{x})", how: "round(N η) rows: x + η (r − 0.5)(elite − 0.5); others: x + β |elite − x|(elite − x); rows min–max normalised; elite = genotype with the smallest F1 + F2 of the last evaluation", src: "Ca*_TW.m Evaluation",
      diff: "DR13: paper Eq. 52–54 (u ~ U(0, 0.5), F (x2 − x3)); the code uses the form above." },
    { m: "Constraint violation", when: "every evaluation", key: "CV = \\textstyle\\sum_k \\max(0, c_k),\\ c_5 = c_1+c_2+c_3+c_4", how: "c1..c4 from the evaluator; c5 = c1 + c2 + c3 + c4 is a fifth column, so CDP counts CV twice", src: "aimFcn6.m:296-299",
      diff: "DR04: paper Eq. 43; code c5 double-counts and c1 is never set." },
  ] },
  { id: "reproduce", title: "2 · Reproduce", text: "each generation: N offspring from tournament parents and neighbour pairs", items: [
    { m: "Mating selection", when: "each generation", key: "\\text{binary tournament on } \\textstyle\\sum \\max(0, c)", how: "binary tournament on Σ max(0, c) of the population", src: "TournamentSelection.m" },
    { m: "Neighbour pairing", when: "each generation", key: "a, b \\in \\text{2 random of the 10 nearest (cosine, objective space)}", how: "for each parent, two random members of its 10 nearest neighbours by cosine in objective space", src: "DSDE.m Neighbor_Sort" },
    { m: "Differential evolution (crossover + mutation)", when: "each generation", key: "o_j = x_j + F(x_{a,j} - x_{b,j})\\ \\text{w.p. } CR", how: "off = x + F (x_a − x_b) on sites with prob. CR, then polynomial mutation (proM, disM); CR, F, proM, disM ~ U(0,1) drawn once per generation", src: "DSDE.m:63; OperatorDE.m",
      diff: "Paper §5.2.2: CR = 1, F = 0.5; the code passes rand() for CR, F, proM and disM (the fixed values are unused)." },
  ] },
  { id: "select", title: "3 · Select", text: "each generation: niche radius, ε and the environmental selection of parents + offspring", items: [
    { m: "Niche radius R", when: "each generation", key: "R = D^{1/3}\\big(1 - e^{-(g-\\mu)^2/2\\sigma^2}\\big),\\ \\mu = maxgen/2", how: "R = D^{1/3} (1 − exp(−(g − μ)² / 2σ²)), μ = maxgen/2; σ = 0 until convergence is detected (R = NaN → no distance limit)", src: "DSDE.m (Eq. 50)" },
    { m: "Convergence detection", when: "once", key: "PND > 0.9 \\wedge ROC < 10^{-3} \\Rightarrow \\sigma = \\lfloor|\\mu - g|/3\\rfloor", how: "when PND > 0.9 and ROC of the mean objective < 1e-3: σ = floor(|μ − g| / 3)", src: "DSDE.m" },
    { m: "ε tolerance", when: "each generation", key: "\\varepsilon = \\varepsilon_0 (1 - g/T_c)^{cp}\\ \\text{only if } maxFE \\le T_c \\ (\\text{never}) \\Rightarrow \\varepsilon = 0", how: "ε = ε0 (1 − g/Tc)^cp only if maxFE ≤ Tc — always false in the source, so ε = 0", src: "DSDE.m:56",
      diff: "DR06: paper active for T < 0.8 Tmax; the code condition maxFE ≤ Tc is never true → ε = 0; the ε branch still zeroes c < 0." },
    { m: "Environmental selection", when: "each generation", key: "\\text{3 branches by } FE \\text{ and } R", how: "FE > 0.8 maxFE: constrained NDSort; else R > D^{1/3}/2: unconstrained NDSort; else c < ε set to 0 and niche NDSort within R. Then Move (first-front members with objective sum > 4 × min → front 2) and NSGA-III-style niche LastSelection on N reference points", src: "EnvironmentalSelection_M.m",
      diff: "DR15: paper DSDN-CDP + Truncate; code three branches by FE and R, Move and NSGA-III LastSelection." },
  ] },
  { id: "archive", title: "4 · Archive and output", text: "archive update each generation; the study re-evaluates the final pool", items: [
    { m: "Archive", when: "each generation", key: "A \\leftarrow \\text{feasible first front of } A \\cup P \\cup O,\\ |A| \\le N", how: "feasible first front of archive + population + offspring, truncated to N by a niche crowding rule", src: "ArchiveUpdate.m",
      diff: "DR07: the source returns the population; the archive is kept separately." },
    { m: "Final evaluation (study)", when: "after the run", key: "\\text{feasible} \\iff c_1..c_4 \\le 0\\ \\text{(original windows, } \\theta = 5)", how: "protocol B: population + archive routes re-evaluated with original windows and θ; feasible iff c1..c4 ≤ 0; (F1, F2) Pareto set", src: "proposed_method/hybrid.py; D3/D5" },
  ] },
];

function Evolution() {
  const sched = useMemo(() => {
    const maxFE = 2000, xs = Array.from({ length: 101 }, (_, i) => i * 20);
    const s = xs.map((fe) => { const ratio = 1 + Math.exp(-15 * (fe / (0.8 * maxFE) - 0.5)); let y = 0.5 - 0.5 / ratio; const beta = 1 - y, eta = 1 - 1 / ratio; if (fe > 0.8 * maxFE) y = 0; return { fe, y, beta, eta }; });
    const line = (name: string, k: "y" | "beta" | "eta", color: string, dash?: string) => ({ name, type: "line", showSymbol: false, step: false,
      lineStyle: { width: 2.5, color, type: dash ?? "solid" }, itemStyle: { color }, data: s.map((r) => [r.fe, r[k]]) });
    return {
      xAxis: { type: "value", min: 0, max: 2000, ...axis("Function evaluations (FE)") },
      yAxis: { type: "value", min: 0, max: 1, ...axis("Value", { nameGap: 34 }) },
      grid: { left: 56, right: 20, top: 16, bottom: 74 },
      legend: { bottom: 0, left: 50 }, tooltip: { trigger: "axis", valueFormatter: (v: number) => v.toFixed(3) },
      series: [line("y (window relaxation)", "y", COLORS.blueDark), line("η (elite-guided share)", "eta", COLORS.original, "dashed"), line("β (attraction)", "beta", COLORS.graphite, "dotted"),
        { type: "line", data: [], markLine: { silent: true, symbol: "none", lineStyle: { color: COLORS.graphite, type: "dashed" }, label: { formatter: "0.8 maxFE", color: COLORS.graphite }, data: [{ xAxis: 1600 }] } }],
    };
  }, []);
  return (
    <div>
      <Section title="One generation of the executed code" tone="rose" sources={[{ path: SRC_DSDE }, { path: "baseline_py/dsde.py" }, { path: "baseline_py/problem.py" }, { path: "baseline_py/selection.py" }]}>
        <p className="text-[13px] text-ink-2 mb-2">The behaviour shown is that of the authors' code (and its Python port), not a generic DE textbook
          scheme. Each mechanism shows its key formula in its header; open it for when it is active, the full rule, the paper–code
          difference and the source.</p>
        <div className="grid grid-cols-1 xl:grid-cols-2 gap-x-8">
          {STAGES.map((st) => (
            <div key={st.id} className="mb-4">
              <div className="flex items-baseline gap-3 border-b-2 border-rose pb-1 mb-1.5">
                <h3 className="text-[15px] whitespace-nowrap shrink-0">{st.title}</h3><span className="text-[12.5px] text-ink-2">{st.text}</span>
              </div>
              {st.items.map((it) => (
                <Disclosure key={it.m} tone="rose" title={it.m}
                  summary={<><M t={it.key} />{it.diff && <> <Tag tone="warn">paper ≠ code</Tag></>}</>}>
                  <KV items={[["Active", it.when], ["Rule in the code", it.how], ...(it.diff ? [["Paper vs code", it.diff] as [string, string]] : []),
                    ["Source", <span className="mono text-[11.5px]">{it.src}</span>]]} />
                </Disclosure>
              ))}
            </div>
          ))}
        </div>
      </Section>
      <Grid cols={2}>
        <Section title="Dynamic schedule over the run" tone="blue">
          <Chart option={sched} height={260} label="Schedule of y, eta and beta over FE" />
          <p className="text-[12.5px] text-ink-2">Formula curves from Ca*_TW.m Evaluation at maxFE = 2000 (no experiment data).</p>
        </Section>
        <Section title="Paper and code — selection and constraints" tone="rose" sources={[{ path: "artifacts/stage_d/D9_research_closure/tables/discrepancy_register.csv" }]}>
          <Eq t="\mathbf{x}_1 \prec_{DSDN} \mathbf{x}_2 \iff \mathbf{x}_1 \prec_{CDP} \mathbf{x}_2 \ \wedge\ dis(\mathbf{x}_1,\mathbf{x}_2) < N_R" n="49" />
          <Eq t="\varepsilon = \varepsilon_0\,(1 - T/T_{max})^2 \ \text{if } T < \lambda_\varepsilon T_{max},\ \text{else } 0" n="51" />
          <KV items={[
            ["DR06 ε schedule", "paper: active for T < 0.8 Tmax; code: condition maxFE ≤ Tc is never true → ε = 0; the ε branch still zeroes c < 0"],
            ["DR15 selection", "paper: DSDN-CDP + Truncate; code: three branches by FE and R, Move and NSGA-III LastSelection"],
            ["DR13 elite", "paper Eq. 52–54 (u ~ U(0, 0.5), F (x2 − x3)); code: the Evaluation form above"],
            ["DR12 TWR", "paper describes relaxation of non-mandatory constraints; code widens the windows; stored CV is stale"],
            ["DR04 CV", "paper Eq. 43; code c5 double-counts and c1 is never set"],
          ]} />
        </Section>
      </Grid>
      <Note>Mechanisms of the Proposed Method (A1, EGECS, Pareto-ES) are not part of Original DSDE and are described on the{" "}
        <a href="#/proposed" onClick={(e) => { e.preventDefault(); go("proposed"); }}>Proposed Method</a> page.</Note>
    </div>
  );
}

/* ------------------------------------------------------------------ parameters */
const PGROUPS: [string, string[]][] = [
  ["Population & budget", ["N", "maxFE", "g, maxgen", "D", "M"]],
  ["DE operators", ["CR, F", "proM, disM", "K"]],
  ["Constraint handling (ε)", ["Tc", "cp", "ε0"]],
  ["Niche & environmental selection", ["μ", "σ", "R"]],
  ["Schedule & time-window relaxation", ["y, β, η", "0.8 maxFE"]],
  ["Decoder", ["20 / 3", "3 / 5 / 10"]],
];
const PARAMS: Row[] = [
  { sym: "N", name: "Population size", value: "20", rule: "fixed; uniform_point(N, M) may adjust N to the reference-point count (= 20 for M = 2)", src: "baseline_py/config.py; DSDE.m" },
  { sym: "maxFE", name: "Function-evaluation budget", value: "2000", rule: "one FE = one decoded genotype", src: "baseline_py/config.py" },
  { sym: "g, maxgen", name: "Generation", value: "maxgen = maxFE / N = 100", rule: "g = ceil(FE / N); one generation = N offspring", src: "DSDE.m" },
  { sym: "D", name: "Genotype dimension", value: "10", rule: "x(1:9) read by the decoder", src: "Ca*_TW.m" },
  { sym: "M", name: "Objectives", value: "2", rule: "(F1, F2)", src: "Ca*_TW.m" },
  { sym: "CR, F", name: "DE crossover rate, scale", value: "~ U(0,1) per generation", rule: "paper §5.2.2: CR = 1, F = 0.5; code DSDE.m:63 passes rand() (fixed values unused)", src: "DSDE.m:63" },
  { sym: "proM, disM", name: "Polynomial mutation", value: "~ U(0,1) per generation", rule: "same draw as CR, F", src: "DSDE.m:63" },
  { sym: "K", name: "Neighbourhood size", value: "10", rule: "Neighbor_Sort", src: "DSDE.m" },
  { sym: "Tc", name: "ε horizon", value: "0.8 · ceil(maxFE / N) = 80", rule: "used only in the ε condition", src: "DSDE.m" },
  { sym: "cp", name: "ε decay exponent", value: "2", rule: "ε = ε0 (1 − g/Tc)^cp (inactive, DR06)", src: "DSDE.m" },
  { sym: "ε0", name: "Initial tolerance", value: "max CV of the initial population", rule: "per run", src: "DSDE.m" },
  { sym: "μ", name: "Niche centre", value: "maxgen / 2 = 50", rule: "Eq. 50", src: "DSDE.m" },
  { sym: "σ", name: "Niche breadth", value: "0 → floor(|μ − g|/3)", rule: "set once at convergence (PND > 0.9, ROC < 1e-3)", src: "DSDE.m" },
  { sym: "R", name: "Niche radius", value: "D^{1/3}(1 − exp(−(g−μ)²/2σ²))", rule: "branch threshold D^{1/3}/2", src: "DSDE.m; EnvironmentalSelection_M.m" },
  { sym: "y, β, η", name: "Relaxation / elite schedule", value: "sigmoid in FE / (0.8 maxFE)", rule: "y = 0 for FE > 0.8 maxFE", src: "Ca*_TW.m Evaluation" },
  { sym: "0.8 maxFE", name: "TWR / constrained-branch threshold", value: "1600 FE", rule: "after it: original windows and constrained NDSort", src: "Ca*_TW.m; EnvironmentalSelection_M.m" },
  { sym: "20 / 3", name: "Decoder tries / removals", value: "20 candidates per step; ≤ 3 sortie removals", rule: "MAX_TRY_PER_STEP, MAX_REMOVE_TRY", src: "aimFcn6.m; baseline_py/decoder.py" },
  { sym: "3 / 5 / 10", name: "Decoder local-search iterations", value: "by x9", rule: "x9 < 1/3, < 2/3, else", src: "aimFcn6.m" },
];

function Parameters() {
  const q = useApi<{ config: Row[]; config_source: Src }>("/api/dsde/theta/5");
  return (
    <div>
      <Section title="Algorithm parameters (source code)" tone="rose" sources={[{ path: "baseline_py/config.py" }, { path: SRC_DSDE }]}>
        <Note>Iterations and FE are different units: one generation evaluates N = 20 offspring, so 2000 FE = 100 generations. Every
          FE is a full decode + evaluation of one genotype.</Note>
        {PGROUPS.map(([g, syms]) => {
          const rows = PARAMS.filter((r) => syms.includes(r.sym));
          return (
            <Disclosure key={g} tone="rose" title={g} summary={rows.slice(0, 4).map((r) => <span key={r.sym} className="mr-3 whitespace-nowrap">
              <b className="font-semibold">{r.sym}</b> = {String(r.value).length > 28 ? String(r.value).slice(0, 26) + "…" : r.value}</span>)}>
              <DataTable rows={rows} cols={[{ key: "sym", label: "Symbol", width: "90px" }, { key: "name", label: "Parameter", width: "210px" },
                { key: "value", label: "Value", width: "220px" }, { key: "rule", label: "Rule / note" },
                { key: "src", label: "Source", width: "190px", render: (r) => <span className="mono text-[11px] text-ink-2">{r.src}</span> }]} />
            </Disclosure>
          );
        })}
      </Section>
      <Section title="Effective configuration of the study (D9 final configuration)" sources={q.data ? [q.data.config_source] : []}>
        {q.loading ? <Loading /> : q.data ? <DataTable rows={q.data.config} cols={[{ key: "group", label: "Group", width: "110px" }, { key: "parameter", label: "Parameter" },
          { key: "value", label: "Value" }, { key: "note", label: "Note" }]} /> : <ErrorBox error={q.error} />}
      </Section>
    </div>
  );
}

/* ------------------------------------------------------------------ theta */
type ThetaData = {
  theta: number; status: string; config: Row[]; config_source: Src; paper_relation: string;
  scopes: { id: string; label: string; runs: number; levels?: Row[]; levels_master?: Row[]; rows?: Row[]; source: Src }[];
  totals?: Record<string, { value: number; n: number; label: string; filter: string }>;
  examples: Row[]; examples_note?: string; parity?: Row[]; not_available?: string[];
  final_alternative?: { fixed: Row; proposed_method: Row; evaluated: string; source: Src };
};

function Theta() {
  const [theta, setTheta] = useState<5 | 0>(5);
  const q = useApi<ThetaData>(`/api/dsde/theta/${theta}`);
  const d = q.data;
  return (
    <div>
      <div className="flex items-center gap-5 mb-3">
        <Segmented label="Preparation time θ" value={theta} onChange={setTheta}
          options={[{ value: 5, label: "θ = 5 (main study)" }, { value: 0, label: "θ = 0 (branch)" }]} />
        {d && <span className="text-[12.5px] text-ink-2">{d.status}</span>}
      </div>
      {q.loading && <Loading />}
      {q.error && <ErrorBox error={q.error} />}
      {d && d.theta === theta && <>
        <Note>{d.paper_relation}</Note>
        {d.not_available && <Note kind="limit" title="Not available at θ = 0">{d.not_available.join("; ")}.</Note>}
        <Grid cols={2}>
          <Section title="Effective Original DSDE configuration" sources={[d.config_source]}>
            <DataTable dense rows={d.config} limit={14} cols={[{ key: "parameter", label: "Parameter" }, { key: "value", label: "Value", render: (r) => String(r.value) },
              ...(theta === 5 ? [{ key: "note", label: "Note" }] : [])]} />
          </Section>
          <Section title="Experiment scope">
            <DataTable rows={d.scopes} cols={[{ key: "id", label: "ID", width: "40px" }, { key: "label", label: "Scope" }, { key: "runs", label: "Original DSDE runs", num: true }]} />
            {d.final_alternative && <Disclosure title="θ = 0 final alternative configuration (Proposed Method)" summary="fixed settings and what was evaluated">
              <KV items={Object.entries(d.final_alternative.fixed).map(([k, v]) => [k, String(v)])} />
              <p className="mt-1 text-[12.5px]"><b>Evaluated:</b> {d.final_alternative.evaluated}</p>
              <Sources items={[d.final_alternative.source]} />
            </Disclosure>}
          </Section>
        </Grid>
        {d.scopes.map((s) => (
          <Section key={s.id} title={`Original DSDE results — ${s.label}`} sources={[s.source]}>
            {s.levels && <DataTable rows={s.levels} cols={[
              { key: "customers", label: "Customers", num: true }, { key: "runs", label: "Runs", num: true },
              { key: "feasible_runs", label: "Feasible runs", render: (r) => frac(r.feasible_runs, r.runs) },
              { key: "f1_mean_feasible", label: "Mean min F1 (feasible)", num: true, digits: 3 },
              { key: "f2_mean_feasible", label: "Mean min F2 (feasible)", num: true, digits: 4 },
              { key: "cv_mean_all", label: "Mean min CV (all)", num: true, digits: 2 },
              { key: "runtime_mean_s", label: "Mean runtime s", num: true, digits: 1 },
              { key: "total_fe_mean", label: "FE", num: true }]} />}
            {s.levels_master && <DataTable rows={s.levels_master} cols={[
              { key: "customers", label: "Customers", num: true },
              { key: "feasible", label: "Feasible share (runs)", render: (r) => `${fmt(r.feasible?.value, 3)} (${fmt(r.feasible?.n)})` },
              { key: "f1", label: "Mean min F1 (both-feasible pairs)", render: (r) => `${fmt(r.f1?.value, 3)} (${fmt(r.f1?.n)})` },
              { key: "f2", label: "Mean min F2 (both-feasible pairs)", render: (r) => `${fmt(r.f2?.value, 4)} (${fmt(r.f2?.n)})` }]} />}
            {s.rows && <DataTable rows={s.rows} cols={[{ key: "metric", label: "Metric" }, { key: "value", label: "Original DSDE (as reported)" }, { key: "runs", label: "Runs", num: true }]} />}
            {s.id === "C" && <p className="text-[12px] text-ink-3 mt-1">Means over the runs of each level as stored in the D2 run summaries; F1 / F2 over feasible runs only. Runtimes were measured with 6 parallel workers.</p>}
            {s.id === "H" && <p className="text-[12px] text-ink-3 mt-1">Historical result from before the final configuration (stored in the D9 master results); kept for reference only.</p>}
          </Section>
        ))}
        <Section title={theta === 5 ? "Stored Original DSDE solutions (minimum F1 per run, Ca1-2,3 problems)" : "Feasible Original DSDE runs at θ = 0"}>
          {theta === 5 ? <ExampleList rows={d.examples} /> : <>
            <DataTable rows={d.examples} cols={[{ key: "instance", label: "Instance" }, { key: "seed", label: "Seed", num: true }, { key: "f1", label: "min F1", num: true },
              { key: "f2", label: "min F2", num: true, digits: 4 }, { key: "points", label: "Pareto points (F1, F2, trucks, drone routes)", render: (r) => <span className="mono text-[11.5px]">{(r.points ?? []).map((p: number[]) => `(${fmt(p[0], 2)}, ${fmt(p[1], 4)}, ${p[2]}, ${p[3]})`).join(" ")}</span> }]} />
            <p className="text-[12px] text-ink-3 mt-1">{d.examples_note}</p></>}
        </Section>
        {d.parity && <Section title="MATLAB → Python reproduction" sources={[{ path: "artifacts/stage_d/D9_research_closure/master_results.md", note: "MATLAB parity rows" }]}>
          <p className="text-[13px] text-ink-2 mb-2">The authors' code runs in MATLAB/PlatEMO. The study uses a line-by-line Python port so that the
            benchmark, the local search and the validation run in one environment; the port is checked against MATLAB on routes, objectives and
            constraints, and on full generation sequences with a shared random stream. Detailed audit results: <a href="#/validation/parity">Technical Validation</a>.</p>
          <DataTable rows={d.parity} cols={[{ key: "breakdown", label: "Check" }, { key: "subset", label: "Scope" }, { key: "metric", label: "Measure" },
            { key: "prop_mean_pairs", label: "Result", render: (r) => String(r.prop_mean_pairs ?? r.orig_mean_pairs ?? "N/A") }, { key: "version", label: "Recorded" }]} />
        </Section>}
      </>}
    </div>
  );
}

function ExampleList({ rows }: { rows: Row[] }) {
  const [sel, setSel] = useState<string | null>(rows[0]?.solution_id ?? null);
  const q = useApi<{ solution: Sol; instance: Inst; source: Src }>(sel ? `/api/solutions/${encodeURIComponent(sel)}` : null);
  return (
    <div>
      <DataTable rows={rows} cols={[
        { key: "solution_id", label: "Solution", render: (r) => <button className={`mono text-[11.5px] cursor-pointer ${r.solution_id === sel ? "font-semibold text-graphite" : "text-sage-dark"}`} onClick={() => setSel(r.solution_id)}>{r.solution_id}</button> },
        { key: "f1", label: "F1", num: true, digits: 2 }, { key: "f2", label: "F2", num: true, digits: 4 }, { key: "trucks", label: "Trucks", num: true },
        { key: "drone_routes", label: "Drone sorties", num: true }, { key: "truck_km", label: "Truck km", num: true, digits: 2 }, { key: "drone_km", label: "Drone km", num: true, digits: 1 },
        { key: "drone_energy_Wh_msecond", label: "Drone Wh", num: true, digits: 0 }]} />
      {q.data && <div className="mt-3"><SolutionMap sol={q.data.solution} inst={q.data.instance} color={COLORS.original} height={340} /><Sources items={[q.data.source]} /></div>}
    </div>
  );
}
