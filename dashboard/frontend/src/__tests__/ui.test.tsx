import { describe, expect, it, afterEach } from "vitest";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { fmt, frac, pct, NA } from "../lib/format";
import { NAV, FOOTER_NAV, BUILT_STAGE } from "../lib/nav";
import { DataTable, Select, toCsv } from "../components/ui";
import { CONSTRAINTS, CATEGORIES, OBJECTIVES } from "../content/model";
import katex from "katex";

afterEach(cleanup);

describe("format", () => {
  it("shows missing values as N/A, never 0", () => {
    for (const v of [null, undefined, "", NaN]) expect(fmt(v)).toBe(NA);
    expect(pct(null)).toBe(NA);
    expect(frac(1, 0)).toBe(NA);
    expect(fmt(0)).toBe("0");
    expect(fmt(3.65352058, 4)).toBe("3.6535");
    expect(frac(104, 180)).toBe("104/180 (57.8 %)");
  });
});

describe("navigation", () => {
  it("keeps the fixed section order", () => {
    expect(NAV.map((g) => g.label)).toEqual(["Project", "Methodology", "Experimental Analysis", "Simulation & Validation", "Research Outcomes"]);
    expect(NAV.flatMap((g) => g.items.map((i) => i.label))).toEqual([
      "Project Overview", "Problem Definition", "Original DSDE", "Proposed Method", "Ablation Analysis",
      "Experimental Design", "Performance Lab", "Statistical Analysis", "Simulation Lab", "Technical Validation",
      "Results & Discussion", "Conclusion"]);
    expect(FOOTER_NAV.label).toBe("References & Data Sources");
  });
  it("builds the UI-1, UI-2 and UI-3 sections, footer included", () => {
    const built = NAV.flatMap((g) => g.items).filter((i) => i.stage <= BUILT_STAGE).map((i) => i.id);
    expect(built).toEqual(["overview", "problem", "dsde", "proposed", "ablation", "design", "performance", "statistics",
      "simulation", "validation", "results", "conclusion"]);
    expect(FOOTER_NAV.stage).toBeLessThanOrEqual(BUILT_STAGE);
  });
});

describe("DataTable", () => {
  it("renders null cells as N/A", () => {
    render(<DataTable rows={[{ a: "x", b: null }, { a: "y", b: 0.5 }]} cols={[{ key: "a", label: "A" }, { key: "b", label: "B", num: true }]} />);
    expect(screen.getByText(NA)).toBeTruthy();
    expect(screen.getByText("0.5")).toBeTruthy();
  });
});

describe("model content", () => {
  it("every constraint has a category and parses in KaTeX", () => {
    for (const c of CONSTRAINTS) {
      expect(CATEGORIES).toContain(c.cat);
      for (const e of c.eqs) expect(() => katex.renderToString(e.t, { throwOnError: true })).not.toThrow();
    }
  });
  it("shows every paper equation 1–44 exactly once", () => {
    const nums: number[] = [];
    for (const e of [...OBJECTIVES, ...CONSTRAINTS.flatMap((c) => c.eqs)]) {
      const [a, b] = e.n.split("–").map(Number);
      for (let i = a; i <= (b ?? a); i++) nums.push(i);
    }
    expect([...nums].sort((x, y) => x - y)).toEqual(Array.from({ length: 44 }, (_, i) => i + 1));
  });
});

/* ---------------------------------------------------------------- UI-1 refinement */
import { Disclosure, Sources } from "../components/ui";
import { feasSentence } from "../lib/format";
import { parse } from "../lib/router";
import { CATEGORY_MEANING } from "../content/model";

describe("progressive disclosure", () => {
  it("keeps the header and summary visible when closed and toggles with one click", () => {
    render(<Disclosure title="Battery & energy" summary="E = 550 Wh"><p>full table</p></Disclosure>);
    const det = screen.getByText("Battery & energy").closest("details")!;
    expect(det.open).toBe(false);
    expect(screen.getByText("E = 550 Wh")).toBeTruthy();
    fireEvent.click(screen.getByText("Battery & energy").closest("summary")!);
    expect(det.open).toBe(true);
    expect(screen.getByText("full table")).toBeTruthy();
  });
  it("lets several panels be open at once and uses native, keyboard-focusable summaries", () => {
    render(<>{["A", "B", "C"].map((t) => <Disclosure key={t} title={t} open><p>{t} body</p></Disclosure>)}</>);
    const all = Array.from(document.querySelectorAll("details"));
    expect(all.length).toBe(3);
    expect(all.every((d) => d.open)).toBe(true);
    expect(all.every((d) => d.querySelector(":scope > summary"))).toBe(true); // <summary> is focusable; Enter/Space toggle natively
  });
  it("puts source paths behind a collapsed Source details line", () => {
    render(<Sources items={[{ path: "artifacts/x.csv" }, { path: "baseline_py/routing.py", note: "evaluate_route2" }]} />);
    const det = screen.getByText("Source details").closest("details")!;
    expect(det.open).toBe(false);
    expect(screen.getByText("(2)")).toBeTruthy();
  });
});

describe("refinement content", () => {
  it("states the feasibility result with the required wording", () => {
    expect(feasSentence({ orig_mean_pairs: 0.3905160390516039, prop_mean_pairs: 0.37796373779637377, significant_holm: false }))
      .toBe("The overall feasibility rate decreased from 39.1% to 37.8%; the difference was not statistically significant.");
  });
  it("routes mechanism views by a third hash segment", () => {
    expect(parse("#/proposed/mechanisms/A2")).toEqual({ page: "proposed", tab: "mechanisms", sub: "A2" });
    expect(parse("#/overview")).toEqual({ page: "overview", tab: undefined, sub: undefined });
  });
  it("keeps all constraint groups, each with a meaning, and every constraint assigned", () => {
    expect(CATEGORIES.length).toBe(9);
    for (const c of CATEGORIES) expect(CATEGORY_MEANING[c].length).toBeGreaterThan(10);
    expect(CONSTRAINTS.every((c) => (CATEGORIES as readonly string[]).includes(c.cat))).toBe(true);
    const eqs = new Set(CONSTRAINTS.flatMap((c) => c.eqs.map((e) => e.n)));
    expect(eqs.size).toBeGreaterThanOrEqual(CONSTRAINTS.length);
  });
});

describe("UI-2 table tools", () => {
  it("pages long tables and keeps the row count", () => {
    const rows = Array.from({ length: 23 }, (_, i) => ({ id: `r${i}` }));
    render(<DataTable rows={rows} pageSize={10} cols={[{ key: "id", label: "ID" }]} />);
    expect(screen.getByText("Rows 1–10 of 23")).toBeTruthy();
    expect(screen.queryByText("r12")).toBeNull();
    fireEvent.click(screen.getByText("Next ›"));
    expect(screen.getByText("Rows 11–20 of 23")).toBeTruthy();
    expect(screen.getByText("r12")).toBeTruthy();
  });
  it("exports missing values as empty CSV cells, never 0, and quotes commas", () => {
    expect(toCsv([{ a: "Ca1-2,3,15", b: null }, { a: "x", b: 0, c: 1 }])).toBe('a,b,c\n"Ca1-2,3,15",,\nx,0,1');
  });
  it("Select offers an All option that maps to the empty filter", () => {
    let v = "C";
    render(<Select label="Group" value={v} onChange={(x) => (v = x)} options={[{ value: "C" }, { value: "B" }]} />);
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "" } });
    expect(v).toBe("");
    expect(screen.getByText("All")).toBeTruthy();
  });
});

/* ---------------------------------------------------------------- UI-4 audit */
import { EQ_AUDIT } from "../content/model";

describe("equation transcription (UI-4)", () => {
  const all = () => [...OBJECTIVES, ...CONSTRAINTS.flatMap((c) => c.eqs)];
  it("lists every constraint equation on its own (no merged ranges) and records the audit", () => {
    for (const c of CONSTRAINTS) for (const e of c.eqs) expect(e.n).not.toContain("–");
    expect(EQ_AUDIT.checked).toBe(44);
    expect(CONSTRAINTS.every((c) => /p\. \d/.test(c.sec))).toBe(true);
  });
  it("keeps the paper's notation", () => {
    const tex = (n: string) => all().find((e) => e.n === n)!.t;
    expect(tex("8")).toContain("i\\ne j");
    expect(tex("25")).toContain("Z^d");
    expect(tex("28")).not.toContain("max");
    expect(tex("44")).toContain("\\mathbf{x}\\in\\Omega");
    expect(all().map((e) => e.t).join(" ")).not.toMatch(/M_T|M_B/);
  });
});
