import { useMemo, useState } from "react";
import { Row, Src, useApi } from "../lib/api";
import { go } from "../lib/router";
import { fmt } from "../lib/format";
import { DataTable, Disclosure, ErrorBox, Fact, Grid, KV, Loading, Note, PageHeader, Section, Select, Tabs, Tag } from "../components/ui";

const TABS = [
  { id: "parity", label: "MATLAB–Python Parity" },
  { id: "constraints", label: "Constraint Validation" },
  { id: "papercode", label: "Paper vs Code" },
  { id: "verified", label: "Verified Results & Reproducibility" },
];

export type MdTable = { title: string | null; header: string[]; rows: string[][] };
type V = {
  parity: { matlab_suite: MdTable[]; gen_rng: MdTable[]; gen_rng_cases: Row[]; route_parity_summary: Row[]; route_parity_by_size: Row[]; master: Row[]; d9_tests: MdTable[]; closure_tests: string };
  constraints: { matrix: Row[]; paper_inventory: Row[]; not_verifiable: Row[]; closing_checks: Row[]; summary_tables: MdTable[]; stage_d5_seed1_6: MdTable[]; d7_checks: Row[]; d8_checks: Row[] };
  paper_code: { discrepancies: Row[]; mapping: Row[]; corrections: Row[] };
  verified: { k2_stats: Row; k2_checks: Row[]; k2_before_after: Row[]; k2_run: Row[]; d9_checks: Row[]; d9_stats: Row; manifest_rows: number; reproducibility: MdTable[]; repro_text: string };
  sources: Record<string, Src[]>;
};

export function Validation({ tab }: { tab?: string }) {
  const active = TABS.some((t) => t.id === tab) ? tab! : "parity";
  const q = useApi<V>("/api/ui3/validation");
  return (
    <div>
      <PageHeader title="Technical Validation" scope="D5 final + K2 addendum · D5 closure parity · MATLAB parity runs · D7 / D8 / D9 checks"
        lead="What was checked, against which reference, and with what result. Equal, within tolerance, mismatched, not verifiable and not run are kept apart." />
      <Tabs tabs={TABS} active={active} onChange={(id) => go("validation", id)} />
      {q.loading && <Loading what="validation records" />}
      {q.error && <ErrorBox error={q.error} />}
      {q.data && active === "parity" && <Parity v={q.data} />}
      {q.data && active === "constraints" && <Constraints v={q.data} />}
      {q.data && active === "papercode" && <PaperCode v={q.data} />}
      {q.data && active === "verified" && <Verified v={q.data} />}
    </div>
  );
}

export function MdTables({ tables, only }: { tables: MdTable[]; only?: (t: MdTable) => boolean }) {
  return <>{tables.filter(only ?? (() => true)).map((t, i) => (
    <div key={i} className="mb-4 overflow-x-auto">
      {t.title && <h4 className="text-[13px] mb-1">{t.title}</h4>}
      <table className="sci text-[12.5px]"><thead><tr>{t.header.map((h, j) => <th key={j}>{h}</th>)}</tr></thead>
        <tbody>{t.rows.map((r, k) => <tr key={k}>{r.map((c, j) => <td key={j}>{c.startsWith("`") && c.endsWith("`") ? <code className="text-[11.5px] break-all">{c.slice(1, -1)}</code> : c.replace(/`/g, "")}</td>)}</tr>)}</tbody></table>
    </div>
  ))}</>;
}

export function statusTag(s: string) {
  const u = String(s ?? "").toUpperCase();
  if (u.startsWith("PASS") || u === "EQUAL" || u.startsWith("VERIFIED")) return <Tag tone="ok">{s}</Tag>;
  if (u.startsWith("FAIL") || u === "MISMATCH" || u.startsWith("UNRESOLVED")) return <Tag tone="bad">{s}</Tag>;
  if (u.includes("NOT") || u.includes("PARTIALLY")) return <Tag tone="warn">{s}</Tag>;
  return <Tag tone="blue">{s}</Tag>;
}

// ------------------------------------------------------------------ Parity
function maxDiff(c: Row) {
  const v = Object.values(c.max_abs_diff ?? {}).filter((x) => typeof x === "number") as number[];
  return v.length ? Math.max(...v) : null;
}

function Parity({ v }: { v: V }) {
  const p = v.parity;
  const cases: Row[] = p.gen_rng_cases.map((c) => ({ ...c, result: c.equal ? "EQUAL" : "MISMATCH", max_diff: maxDiff(c) }));
  const eq = cases.filter((c) => c.equal).length;
  const ladder = [
    { status: "EQUAL, exact", scope: "Instance data (240 instances), decoder on 3 instances, 11 operator cases, HV; route objectives and constraints of 13101 stored routes", evidence: "287/287 live MATLAB parity tests (2026-12-09); D5 closure route parity", tol: "identical values (stored vs fresh, MATLAB vs Python)" },
    { status: "EQUAL, within tolerance", scope: `${eq} of ${cases.length} full generation sequences with a shared random stream`, evidence: "gen_rng_parity summary", tol: "decision vectors to 1e-15; f2 may differ by 1 ULP" },
    { status: "MISMATCH, explained", scope: "Ca1-2,3,30, maxFE 2000, stream 2: first divergence at generation 86", evidence: "gen_rng_parity diagnosis.md, DR11", tol: "1-ULP f2 difference meets a near-tie in the cosine neighbour sort; not a logic or RNG-order error" },
    { status: "NOT RUN in D9 (skipped)", scope: "46 MATLAB-gated tests of baseline_py/tests", evidence: "D9 test_validation_summary", tol: "need DSDE_MATLAB_PARITY=1 and MATLAB; last recorded runs passed (404/404 on 2026-12-12, 287/287 on 2026-12-09). Not counted as passed in D9." },
    { status: "NOT VERIFIABLE", scope: "Saved Data/DSDE result files of the authors", evidence: "DR09", tol: "not reproducible from the repository code; used only for comparison" },
  ];
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value="287 / 287" label="live MATLAB parity tests passed" scope="2026-12-09, MATLAB R2026b, 0 skipped" tone="sage" />
        <Fact value={`${eq} / ${cases.length}`} label="generation sequences equal" scope="1 mismatch explained (DR11)" tone="blue" />
        <Fact value="13101" label="routes: MATLAB objectives and constraints = Python" scope="15, 30, 50 and 100 customers" tone="sage" />
        <Fact value="46" label="MATLAB-gated tests skipped in D9" scope="not run, not counted as passed" tone="rose" />
      </Grid>
      <Section title="Result classes" sources={v.sources.parity}>
        <DataTable rows={ladder} dense cols={[{ key: "status", label: "Class", render: (r) => statusTag(r.status) }, { key: "scope", label: "Scope" }, { key: "evidence", label: "Evidence" }, { key: "tol", label: "Tolerance / reason" }]} />
      </Section>
      <Grid cols={2}>
        <Section title="Route parity by problem size">
          <DataTable rows={p.route_parity_by_size} dense cols={[{ key: "customers", label: "Customers", num: true }, { key: "instances", label: "Instances", num: true }, { key: "routes", label: "Routes", num: true },
            { key: "objs_equal", label: "Objectives equal", num: true }, { key: "cons_equal", label: "Constraints equal", num: true }]} />
          <p className="text-[12px] text-ink-3 mt-1">MATLAB evaluator (mfirst.m / msecond.m / time_violate.m) and the Python port on the same route2 / route1 inputs.</p>
        </Section>
        <Section title="Route parity sets (D5 closure)">
          <DataTable rows={p.route_parity_summary} dense cols={[{ key: "set", label: "Set" }, { key: "routes", label: "Routes", num: true }, { key: "instances", label: "Inst.", num: true },
            { key: "matlab_eq_python_objs", label: "Objs equal", num: true }, { key: "matlab_eq_python_cons", label: "Cons equal", num: true }, { key: "stored_eq_fresh", label: "Stored = fresh", num: true }]} />
        </Section>
      </Grid>
      <Section title="Generation-level RNG parity (MATLAB DSDE.m vs Python)">
        <DataTable rows={cases} dense exportName="gen_rng_parity" cols={[{ key: "instance", label: "Instance" }, { key: "max_fe", label: "maxFE", num: true }, { key: "stream_seed", label: "Stream", num: true },
          { key: "generations", label: "Generations", num: true }, { key: "used", label: "Random values", num: true }, { key: "max_diff", label: "Max abs. difference", render: (r) => (r.max_diff == null ? "N/A" : r.max_diff.toExponential(1)) },
          { key: "result", label: "Result", render: (r) => statusTag(r.result) }, { key: "first_mismatch", label: "First mismatch", render: (r) => (r.first_mismatch ? `generation ${r.first_mismatch.gen}, ${r.first_mismatch.stage}.${r.first_mismatch.field}` : "–") }]} />
      </Section>
      <Section title="MATLAB parity test suite (2026-12-09)"><MdTables tables={p.matlab_suite} only={(t) => t.header[0] === "test file"} /></Section>
      <Disclosure title="Test suites and the D9 runs" summary="870 tests in 4 suites; skipped MATLAB tests are reported as skipped">
        <MdTables tables={p.d9_tests} />
        <h4 className="text-[13px] mb-1">D5 closure test log (excerpt)</h4>
        <pre className="text-[11.5px] bg-white border border-line p-2 overflow-x-auto whitespace-pre-wrap">{p.closure_tests}</pre>
      </Disclosure>
    </div>
  );
}

// ------------------------------------------------------------------ Constraints
function Constraints({ v }: { v: V }) {
  const c = v.constraints;
  const [n, setN] = useState("TOTAL");
  const [m, setM] = useState("");
  const rows = c.matrix.filter((r) => String(r.customers) === n && (!m || r.method === m));
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value="1248 → 1247" label="D2 feasible solutions: first audit → after K2" scope="Original 515 + Proposed 733; 1 FAIL (K2)" tone="sage" />
        <Fact value="63" label="seeds 1-6 feasible solutions PASS" scope="Stage D5 audit, 4 Ca1-2,3 problems" tone="blue" />
        <Fact value="2131 / 2131" label="evaluator re-evaluations equal the stored values" tone="sage" />
        <Fact value="149" label="A1 items NOT VERIFIABLE" scope="104 before-solutions + 45 after-solutions not stored" tone="rose" />
      </Grid>
      <Note kind="info" title="Three different checks">
        <b>Evaluator CV = 0</b> is the source acceptance rule (c1..c4). <b>D5</b> is an independent audit of every feasible solution against the model constraints.
        <b> D8</b> adds technical checks on the replay data (legs, energy sums, timing views). The K2 case is evaluator CV = 0 but D5 FAIL. Eq. 42 is the general constrained multi-objective form, not a constraint.
      </Note>
      <Section title="D5 final summary" sources={v.sources.constraints}><MdTables tables={c.summary_tables.slice(0, 3)} /></Section>
      <Section title="Constraint validation matrix" aside={<div className="flex gap-3">
        <Select label="Customers" all={null} value={n} onChange={setN} options={["TOTAL", "15", "30", "50", "100"].map((x) => ({ value: x }))} />
        <Select label="Method" value={m} onChange={setM} options={[{ value: "Original DSDE" }, { value: "Proposed Method" }]} /></div>}>
        <DataTable rows={rows} dense exportName="constraint_validation_matrix" cols={[{ key: "constraint", label: "Constraint" }, { key: "method", label: "Method" },
          { key: "solutions", label: "Solutions", num: true }, { key: "pass", label: "PASS", num: true }, { key: "fail", label: "FAIL", num: true }, { key: "status", label: "Status", render: (r) => statusTag(r.status) }]} />
      </Section>
      <Section title="Paper equations: inventory and status">
        <DataTable rows={c.paper_inventory} dense pageSize={20} exportName="paper_constraint_inventory" cols={[{ key: "id", label: "Id" }, { key: "paper_equation", label: "Eq." }, { key: "type", label: "Type" },
          { key: "physical_meaning", label: "Meaning" }, { key: "original_pass", label: "Orig. PASS", num: true }, { key: "proposed_pass", label: "Prop. PASS", num: true },
          { key: "status", label: "Status", render: (r) => statusTag(r.status) }, { key: "note", label: "Note" }]} />
      </Section>
      <Grid cols={2}>
        <Section title="Not verifiable with existing records">
          <DataTable rows={c.not_verifiable} dense cols={[{ key: "item", label: "Item" }, { key: "count", label: "Count", num: true }, { key: "reason", label: "Reason" }, { key: "status", label: "Status", render: (r) => statusTag(r.status) }]} />
        </Section>
        <Section title="Seeds 1-6 (Stage D5)"><MdTables tables={c.stage_d5_seed1_6.slice(0, 1)} /></Section>
      </Grid>
      <Disclosure title="Closing and consistency checks" summary="D5 closing checks, D7 13/13 and D8 15/15">
        {[["D5 closing checks", c.closing_checks], ["D7 consistency checks", c.d7_checks], ["D8 consistency checks", c.d8_checks]].map(([t, rs]: any) => (
          <div key={t} className="mb-3"><h4 className="text-[13px] mb-1">{t}</h4>
            <DataTable rows={rs} dense cols={[{ key: "check", label: "Check" }, { key: "status", label: "Status", render: (r) => statusTag(r.status) }, { key: "detail", label: "Detail" }]} /></div>
        ))}
      </Disclosure>
    </div>
  );
}

// ------------------------------------------------------------------ Paper vs Code
const KEY_DR = ["DR12", "DR07", "DR06", "DR03", "DR18", "DR24", "DR19", "DR05", "DR16"];

function PaperCode({ v }: { v: V }) {
  const d = v.paper_code.discrepancies;
  const [st, setSt] = useState(""), [key, setKey] = useState("key");
  const rows = useMemo(() => d.filter((r) => (!st || r.status === st) && (key !== "key" || KEY_DR.includes(r.id))), [d, st, key]);
  const statuses = [...new Set(d.map((r) => r.status))].sort();
  return (
    <div>
      <Note kind="info" title="Scope of this page">The UI-1 pages describe the model and the source algorithm. This page lists the D9 discrepancy register and the model–code mapping, with the paper, MATLAB and Python references of every item.</Note>
      <Section title={`Discrepancy register (${rows.length} of ${d.length})`} sources={v.sources.paper_code} aside={<div className="flex gap-3">
        <Select label="Items" all={null} value={key} onChange={setKey} options={[{ value: "key", label: "Key items (TWR, archive, ε, θ, K2, timings, row 5, constants)" }, { value: "all", label: "All 28" }]} />
        <Select label="Status" value={st} onChange={setSt} options={statuses.map((x) => ({ value: x }))} /></div>}>
        {rows.map((r) => (
          <Disclosure key={r.id} title={`${r.id} · ${r.topic}`} summary={<span className="inline-flex gap-2 items-center">{statusTag(r.status)}<span className="text-ink-3">{r.origin}</span></span>}>
            <KV items={[["Paper", r.paper_ref ?? "N/A"], ["MATLAB source", <code key="m" className="text-[11.5px] break-all">{r.matlab_ref ?? "N/A"}</code>], ["Python", <code key="p" className="text-[11.5px] break-all">{r.python_ref ?? "N/A"}</code>],
              ["First seen", r.first_stage], ["Adaptation", r.adaptation ?? "none"], ["Impact", r.impacts], ["Evidence", r.evidence], ["How it is reported", r.how_to_report]]} />
          </Disclosure>
        ))}
      </Section>
      <Section title="Model–code mapping">
        <DataTable rows={v.paper_code.mapping} dense pageSize={12} exportName="model_code_mapping" cols={[{ key: "id", label: "Id" }, { key: "paper_equation", label: "Paper" },
          { key: "matlab_source", label: "MATLAB source", render: (r) => <code className="text-[11px] break-all">{r.matlab_source}</code> }, { key: "python_baseline", label: "Python baseline" },
          { key: "final_proposed_method", label: "Proposed Method" }, { key: "known_difference", label: "Known difference" }, { key: "status", label: "Status", render: (r) => statusTag(r.status) }]} />
      </Section>
      <Disclosure title="Documentation corrections (D9)" summary={`${v.paper_code.corrections.length} corrections of earlier reports`}>
        <DataTable rows={v.paper_code.corrections} dense cols={Object.keys(v.paper_code.corrections[0] ?? {}).slice(0, 6).map((k) => ({ key: k, label: k.replace(/_/g, " ") }))} />
      </Disclosure>
    </div>
  );
}

// ------------------------------------------------------------------ Verified results & reproducibility
function Verified({ v }: { v: V }) {
  const k = v.verified;
  const meta = useApi<{ refs: Record<string, string | null>; branch: string }>("/api/meta");
  const run = k.k2_run[0] ?? {};
  return (
    <div>
      <Grid cols={4} className="mb-6">
        <Fact value="1434 / 1434" label="D2 records valid" scope="d2_runner verify" tone="sage" />
        <Fact value={`${k.d9_checks.filter((r) => r.status === "PASS").length} / ${k.d9_checks.length}`} label="D9 checks PASS" tone="sage" />
        <Fact value={`${k.k2_stats.d4_decisions_changed} of ${k.k2_stats.committed_match?.d4_tests}`} label="D4 test decisions changed by the K2 exclusion" tone="blue" />
        <Fact value={k.manifest_rows} label="files in the D9 data manifest" scope="with sha256" />
      </Grid>
      <Section title="K2 addendum (D5)" tone="rose" sources={v.sources.verified}>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 text-[13px]">
          <KV items={[["Excluded solution", <code key="a">Cc1-6,4,100|s9|prop|pareto1</code>], ["Source", "DSDE phase of the Proposed Method (accepted by the source evaluator, CV = 0)"],
            ["Violation", "drone payload above K2 = 10 kg (independent D5 audit)"], ["Verified D2 solutions", `1248 → ${run.verified_ids_total}`],
            ["Run after exclusion", `${run.remaining_solution} (${run.remaining_origin}), F1 ${fmt(run.remaining_f1, 2)}, F2 ${fmt(run.remaining_f2, 4)}, feasible`]]} />
          <KV items={[["D2 values changed", `${k.k2_stats.d2_changed_values} (runs of Cc1-6,4,100 only)`], ["D3 values changed", `${k.k2_stats.d3_changed_values} in ${k.k2_stats.d3_changed_rows} rows; feasibility values ${k.k2_stats.d3_feasibility_changed_values}`],
            ["D4 tests whose values changed", k.k2_stats.d4_tests_changed], ["D4 decisions changed", `${k.k2_stats.d4_decisions_changed} of ${k.k2_stats.committed_match?.d4_tests}`]]} />
        </div>
        <div className="mt-3"><DataTable rows={k.k2_checks} dense cols={[{ key: "no", label: "#", num: true }, { key: "check", label: "Check" }, { key: "status", label: "Status", render: (r) => statusTag(r.status) }, { key: "detail", label: "Detail" }]} /></div>
        <Disclosure title="Total-level D3 / D4 values before and after" summary="mean %, W/T/L, Holm p and effect size per metric">
          <DataTable rows={k.k2_before_after} dense exportName="k2_before_after" cols={[{ key: "metric", label: "Metric" }, { key: "d3_pct_mean_instances_before", label: "% before", num: true, digits: 3 },
            { key: "d3_pct_mean_instances_after", label: "% after", num: true, digits: 3 }, { key: "d3_wtl_before", label: "W/T/L before" }, { key: "d3_wtl_after", label: "W/T/L after" },
            { key: "d4_p_holm_before", label: "p Holm before", num: true, digits: 4 }, { key: "d4_p_holm_after", label: "p Holm after", num: true, digits: 4 },
            { key: "d4_significant_holm_after", label: "Significant after", render: (r) => (r.d4_significant_holm_after ? "yes" : "no") }]} />
        </Disclosure>
      </Section>
      <Section title="D9 closure checks">
        <DataTable rows={k.d9_checks} dense cols={[{ key: "check", label: "Check" }, { key: "status", label: "Status", render: (r) => statusTag(r.status) }, { key: "detail", label: "Detail" }]} />
      </Section>
      <Section title="Commits, tags and branches">
        {meta.data ? <DataTable rows={Object.entries(meta.data.refs).map(([ref, c]) => ({ ref, commit: c ?? "N/A" }))} dense cols={[{ key: "ref", label: "Reference" }, { key: "commit", label: "Commit", render: (r) => <code className="text-[11.5px]">{r.commit}</code> }]} /> : <Loading what="git references" />}
        <p className="text-[12px] text-ink-3 mt-1">Read from git at request time (current branch {meta.data?.branch ?? "…"}). θ = 0 results live on <code>experiment/theta0-transition</code> and are read with git show only.</p>
      </Section>
      <Section title="Reproducibility guide (D9)"><MdTables tables={k.reproducibility} /></Section>
    </div>
  );
}
