// Dev-only: real-resolution (1440 x 900, device scale 1) screenshots of the running dashboard with headless Chrome over
// the DevTools protocol (Node >= 22: built-in WebSocket and fetch; no npm dependency).
// Usage: node dashboard/scripts/screenshots.mjs [outDir]   (server must run on 127.0.0.1:8765)
import { spawn } from "node:child_process";
import { mkdirSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const CHROME = process.env.CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const BASE = process.env.DASHBOARD_URL ?? "http://127.0.0.1:8765";
const OUT = process.argv[2] ?? "dashboard/docs/screenshots/refinement";
const W = 1440, H = 900, PORT = 9333;

// open(): JS run in the page before the shot; heading: section title scrolled to the top of #main
const SHOTS = [
  { file: "01_overview.png", hash: "#/overview" },
  { file: "02_math_model_parameters_closed.png", hash: "#/problem/model", heading: "Physical parameters" },
  { file: "03_math_model_parameters_open.png", hash: "#/problem/model", heading: "Physical parameters",
    open: `[...document.querySelectorAll('#main details.disc')].filter(d => /Vehicle capacities|Battery/.test(d.querySelector('summary').textContent)).forEach(d => d.open = true)` },
  { file: "04_constraints_closed.png", hash: "#/problem/constraints" },
  { file: "05_constraints_open.png", hash: "#/problem/constraints",
    open: `[...document.querySelectorAll('#main section details.disc')].slice(0, 3).forEach(d => d.open = true)` },
  { file: "06_dsde_architecture.png", hash: "#/dsde/architecture", heading: "Algorithm flow" },
  { file: "07_dsde_evolution_selection.png", hash: "#/dsde/evolution",
    open: `[...document.querySelectorAll('#main details.disc')].filter(d => /Time-window relaxation|Environmental selection/.test(d.querySelector('summary').textContent)).forEach(d => d.open = true)` },
  { file: "08_proposed_architecture.png", hash: "#/proposed/architecture", heading: "Call order" },
  { file: "09_proposed_A1.png", hash: "#/proposed/mechanisms/A1", heading: "A1 route elimination" },
  { file: "10_proposed_A2.png", hash: "#/proposed/mechanisms/A2", heading: "A2 load-aware order" },
  { file: "11_proposed_V1.png", hash: "#/proposed/mechanisms/V1", heading: "V1 global F2 order" },
  { file: "12_proposed_pareto_es.png", hash: "#/proposed/stopping", heading: "Pareto-ES — how one candidate" },
  { file: "13_proposed_pareto_es_results.png", hash: "#/proposed/stopping", heading: "Pareto-ES — how one candidate", scrollBy: 880 },
];

// UI-2 set: SET=ui2 node dashboard/scripts/screenshots.mjs dashboard/docs/screenshots/ui2
const UI2 = [
  { file: "01_design_dataset.png", hash: "#/design/dataset" },
  { file: "02_design_groups.png", hash: "#/design/groups" },
  { file: "03_design_protocol.png", hash: "#/design/protocol" },
  { file: "04_ablation_mechanisms.png", hash: "#/ablation/mechanisms" },
  { file: "05_ablation_budget.png", hash: "#/ablation/budget" },
  { file: "06_ablation_a1a2v1.png", hash: "#/ablation/a1a2v1" },
  { file: "07_ablation_history.png", hash: "#/ablation/history" },
  { file: "08_performance_overview.png", hash: "#/performance/overview", heading: "Original DSDE vs Proposed Method" },
  { file: "09_performance_explorer.png", hash: "#/performance/explorer" },
  { file: "10_performance_pareto.png", hash: "#/performance/pareto" },
  { file: "11_performance_convergence.png", hash: "#/performance/pareto", heading: "Pareto diversity" },
  { file: "12_performance_feasibility.png", hash: "#/performance/feasibility" },
  { file: "13_performance_feasibility_addendum.png", hash: "#/performance/feasibility", heading: "Why pairs change class" },
  { file: "14_performance_efficiency.png", hash: "#/performance/efficiency" },
  { file: "15_performance_operational.png", hash: "#/performance/operational" },
  { file: "16_statistics_overview.png", hash: "#/statistics/overview" },
  { file: "17_statistics_interactive.png", hash: "#/statistics/interactive",
    open: `[...document.querySelectorAll('#main table')].pop().querySelector('tbody tr').click()` },
  { file: "18_statistics_robustness.png", hash: "#/statistics/robustness" },
  { file: "19_performance_overview_group_a.png", hash: "#/performance/overview", heading: "Original DSDE vs Proposed Method",
    open: `[...document.querySelectorAll('#main button')].find(b => b.textContent.trim() === 'A seeds 1–6').click()` },
  { file: "20_performance_feasibility_rates.png", hash: "#/performance/feasibility", heading: "Feasibility rate by level" },
];
const enc = (id) => encodeURIComponent(id);
const clickText = (t, n = 1) => `(() => { for (let i = 0; i < ${n}; i++) [...document.querySelectorAll('#main button')].find(b => b.textContent.trim() === ${JSON.stringify(t)})?.click(); })()`;
const UI3 = [
  { file: "01_simulation_explorer.png", hash: "#/simulation/explorer" },
  { file: "02_simulation_map_default.png", hash: "#/simulation/map" },
  { file: "03_simulation_map_side_by_side.png", hash: "#/simulation/map", open: clickText("Side by side (same scale)") },
  { file: "04_simulation_replay.png", hash: "#/simulation/replay", open: clickText("Play"), scrollBy: 0 },
  { file: "05_simulation_energy.png", hash: "#/simulation/energy", heading: "Route D1" },
  { file: "06_simulation_timing.png", hash: "#/simulation/timing" },
  { file: "07_simulation_compare.png", hash: "#/simulation/compare" },
  { file: "08_simulation_a1.png", hash: "#/simulation/compare", heading: "A1 route elimination" },
  { file: "09_simulation_diagnostics_k2.png", hash: "#/simulation/diagnostics" },
  { file: "10_simulation_map_k2_diagnostic.png", hash: `#/simulation/map/${enc("Cc1-6,4,100|s9|prop|pareto1")}` },
  { file: "11_simulation_structure.png", hash: "#/simulation/structure" },
  { file: "12_simulation_map_two_satellites.png", hash: `#/simulation/map/${enc("Ca4-2,3,30|s7|prop|pareto1")}` },
  { file: "13_simulation_map_100_customers.png", hash: `#/simulation/map/${enc("Cc1-2,3,100|s8|prop|pareto2")}` },
  { file: "14_validation_parity.png", hash: "#/validation/parity" },
  { file: "15_validation_constraints.png", hash: "#/validation/constraints" },
  { file: "16_validation_papercode.png", hash: "#/validation/papercode" },
  { file: "17_validation_verified.png", hash: "#/validation/verified" },
  { file: "18_results_main.png", hash: "#/results/main" },
  { file: "19_results_scale.png", hash: "#/results/scale" },
  { file: "20_results_tradeoffs.png", hash: "#/results/tradeoffs" },
  { file: "21_results_mechanisms.png", hash: "#/results/mechanisms" },
  { file: "22_results_limitations.png", hash: "#/results/limitations" },
  { file: "23_conclusion.png", hash: "#/conclusion" },
  { file: "24_references.png", hash: "#/references" },
];
const sel = (label, v) => `(() => { const l = [...document.querySelectorAll('#main label')].filter(x => x.textContent.startsWith(${JSON.stringify(label)})).pop(); const s = l.querySelector('select');
  Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(s, ${JSON.stringify(v)}); s.dispatchEvent(new Event('change', { bubbles: true })); })()`;
const openSummary = (re) => `[...document.querySelectorAll('#main details')].filter(d => ${re}.test(d.querySelector('summary').textContent)).forEach(d => d.open = true)`;
// UI-4 final set: every section once, plus the views changed in the audit
const UI4 = [
  { file: "01_overview.png", hash: "#/overview" },
  { file: "02_problem_model.png", hash: "#/problem/model" },
  { file: "03_problem_constraints_eq26_31.png", hash: "#/problem/constraints", heading: "Time Windows", open: openSummary("/Eq\\. 26/") },
  { file: "04_problem_equation_audit.png", hash: "#/problem/constraints", heading: "Model assumptions", open: openSummary("/Transcription check/") },
  { file: "05_original_dsde.png", hash: "#/dsde" },
  { file: "06_proposed_method.png", hash: "#/proposed" },
  { file: "07_ablation.png", hash: "#/ablation" },
  { file: "08_experimental_design.png", hash: "#/design/groups" },
  { file: "09_performance_overview_C.png", hash: "#/performance/overview" },
  { file: "10_performance_group_A.png", hash: "#/performance/overview", open: clickText("A seeds 1–6"), heading: "Original DSDE vs Proposed Method" },
  { file: "11_performance_convergence_seed.png", hash: "#/performance/pareto", open: sel("Seed", "3"), heading: "Recorded convergence" },
  { file: "12_statistics.png", hash: "#/statistics/overview" },
  { file: "13_simulation_compare_f1.png", hash: "#/simulation/compare" },
  { file: "14_simulation_energy_soc.png", hash: "#/simulation/energy", heading: "Route D1", scrollBy: 300 },
  { file: "15_simulation_replay.png", hash: "#/simulation/replay", open: clickText("Play") },
  { file: "16_validation_parity.png", hash: "#/validation/parity" },
  { file: "17_results.png", hash: "#/results/main" },
  { file: "18_conclusion.png", hash: "#/conclusion" },
  { file: "19_references_literature.png", hash: "#/references/literature", heading: "Literature" },
];
const LIST = process.env.SET === "ui4" ? UI4 : process.env.SET === "ui3" ? UI3 : process.env.SET === "ui2" ? UI2 : SHOTS;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const profile = mkdtempSync(join(tmpdir(), "dash-shot-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`,
  "--no-first-run", "--hide-scrollbars", `--window-size=${W},${H}`, "about:blank"], { stdio: "ignore" });

let ws, id = 0;
const pending = new Map();
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const i = ++id;
    pending.set(i, { resolve, reject });
    ws.send(JSON.stringify({ id: i, method, params }));
  });
}
async function evaluate(expr) {
  const r = await send("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  return r.result?.value;
}
async function waitFor(expr, ms = 15000) {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) { if (await evaluate(expr)) return true; await sleep(150); }
  throw new Error(`timeout waiting for ${expr}`);
}

try {
  let target;
  for (let k = 0; k < 50 && !target; k++) {
    await sleep(200);
    try { target = (await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json()).find((t) => t.type === "page"); } catch { /* not up yet */ }
  }
  ws = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((r) => ws.addEventListener("open", r));
  ws.addEventListener("message", (e) => {
    const m = JSON.parse(e.data);
    if (m.id && pending.has(m.id)) { (m.error ? pending.get(m.id).reject : pending.get(m.id).resolve)(m.error ?? m.result); pending.delete(m.id); }
  });
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  mkdirSync(OUT, { recursive: true });
  for (const s of LIST) {
    await send("Page.navigate", { url: `${BASE}/${s.hash}` });
    await sleep(400);
    await evaluate(`location.hash = ${JSON.stringify(s.hash)}`);
    await waitFor(`!!document.querySelector('#main h1') && !document.body.innerText.includes('Loading')`);
    await sleep(900); // charts and KaTeX settle
    if (s.open) { await evaluate(s.open); await sleep(400); }
    const main = `document.getElementById('main')`;
    if (s.heading) {
      await evaluate(`(() => { const h = [...document.querySelectorAll('#main h2')].find(x => x.textContent.startsWith(${JSON.stringify(s.heading)}));
        if (h) ${main}.scrollTop += h.getBoundingClientRect().top - 52; })()`);
    } else await evaluate(`${main}.scrollTop = 0`);
    if (s.scrollBy) await evaluate(`${main}.scrollTop += ${s.scrollBy}`);
    await sleep(500);
    const shot = await send("Page.captureScreenshot", { format: "png" });
    writeFileSync(join(OUT, s.file), Buffer.from(shot.data, "base64"));
    console.log("saved", join(OUT, s.file));
  }
} finally {
  ws?.close();
  chrome.kill();
}
