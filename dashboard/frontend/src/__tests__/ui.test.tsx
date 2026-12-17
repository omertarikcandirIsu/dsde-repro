import { describe, expect, it, afterEach } from "vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { fmt, frac, pct, NA } from "../lib/format";
import { NAV, FOOTER_NAV, BUILT_STAGE } from "../lib/nav";
import { DataTable } from "../components/ui";
import { CONSTRAINTS, CATEGORIES } from "../content/model";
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
  it("builds exactly the four UI-1 sections", () => {
    const built = NAV.flatMap((g) => g.items).filter((i) => i.stage <= BUILT_STAGE).map((i) => i.id);
    expect(built).toEqual(["overview", "problem", "dsde", "proposed"]);
    expect(FOOTER_NAV.stage).toBeGreaterThan(BUILT_STAGE);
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
});
