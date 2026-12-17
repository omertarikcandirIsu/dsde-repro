import { go } from "../lib/router";
import { Note, PageHeader, Section } from "../components/ui";

const BLOCKS: [string, string][] = [
  ["Objective", "Reproduce the DSDE algorithm of Fan Yu et al. for the two-echelon vehicle–drone routing problem with load-dependent drone energy and pickup/delivery time windows (2E-VRPLDTW), then improve its cost objective under the same evaluation budget."],
  ["Reproduction", "The authors' MATLAB code was ported to Python and checked against MATLAB: 287/287 live parity tests, 9 of 10 full generation sequences equal (the tenth diverges after a 1-ULP F2 difference, DR11), and 13101 routes with equal objectives and constraints. Source behaviour is preserved where it differs from the paper (θ = 5, row 5, three timelines); all differences are registered (DR01–DR28)."],
  ["Final method", "1000 FE of source DSDE followed by at most 1000 FE of local search: EGECS (granular neighbourhood with ejection chains), A1 route elimination, A2 load-aware order and V1 estimated-F2 order, stopped by Pareto-ES at 3 feasible non-dominated solutions. Total budget 2000 FE, as for the Original DSDE."],
  ["Supported gains (group C, 239 problems, seeds 7-9)", "F2 operational cost lower: 1.88 % of instance means, 2.47 % paired median, rank-biserial r = 0.63, significant after Holm; the same direction on the 235 independent problems. More Pareto solutions per run (+42 %), lower minimum CV, and about half the runtime, mostly because the DSDE phase is halved."],
  ["Not supported", "No significant change in F1, hypervolume or IGD+. Feasibility does not improve overall and falls at 15 customers. The individual effects of A2 and V1 have not been independently established, and their per-operation effects are not stored."],
  ["Scope", "One benchmark set, protocol B, θ = 5 (the source code's loading time). The θ = 0 reading of the paper was studied separately and kept on its own branch (experiment/theta0-transition); it is not the final configuration. All stored solutions use one truck. Results are computational; no field validation was done."],
  ["Contributions", "A verified Python reproduction of DSDE with MATLAB parity evidence; a documented discrepancy register between paper and code; a hybrid local-search extension with a lower F2 at equal budget; an independent constraint audit (1247 + 63 verified solutions, one K2 violation found and excluded); and a traceable data and replay set."],
  ["Future work", "Feasibility at small instances, a constraint-guided search for 100-customer problems, a full θ = 0 confirmation (DR28, open), storing per-operation records for A1/A2/V1, and repeating the study on other benchmark sets."],
];

export function Conclusion() {
  return (
    <div>
      <PageHeader title="Conclusion" scope="summary of the verified results; details on the linked pages" />
      <div className="max-w-[920px]">
        {BLOCKS.map(([t, d]) => (
          <Section key={t} title={t}><p className="text-[14px] leading-relaxed text-ink">{d}</p></Section>
        ))}
        <Note kind="limit" title="What this study does not claim">It does not claim that the Proposed Method dominates the Original DSDE, nor any industrial or operational performance. Statements above are limited to the verified records and tests.</Note>
        <div className="flex flex-wrap gap-2 mt-4">
          <button className="btn" onClick={() => go("results", "main")}>Results & Discussion</button>
          <button className="btn" onClick={() => go("validation", "parity")}>Technical Validation</button>
          <button className="btn" onClick={() => go("simulation", "explorer")}>Simulation Lab</button>
          <button className="btn" onClick={() => go("references")}>References & Data Sources</button>
        </div>
      </div>
    </div>
  );
}
