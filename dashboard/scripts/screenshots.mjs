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
const LIST = process.env.SET === "ui2" ? UI2 : SHOTS;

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
