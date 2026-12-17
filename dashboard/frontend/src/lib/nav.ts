/** Navigation structure (fixed order). `stage` = UI phase in which the section is built. */
export type NavItem = { id: string; label: string; stage: 1 | 2 | 3 | 4 };
export type NavGroup = { label: string; items: NavItem[] };

export const NAV: NavGroup[] = [
  { label: "Project", items: [
    { id: "overview", label: "Project Overview", stage: 1 },
    { id: "problem", label: "Problem Definition", stage: 1 } ] },
  { label: "Methodology", items: [
    { id: "dsde", label: "Original DSDE", stage: 1 },
    { id: "proposed", label: "Proposed Method", stage: 1 },
    { id: "ablation", label: "Ablation Analysis", stage: 2 } ] },
  { label: "Experimental Analysis", items: [
    { id: "design", label: "Experimental Design", stage: 2 },
    { id: "performance", label: "Performance Lab", stage: 2 },
    { id: "statistics", label: "Statistical Analysis", stage: 2 } ] },
  { label: "Simulation & Validation", items: [
    { id: "simulation", label: "Simulation Lab", stage: 3 },
    { id: "validation", label: "Technical Validation", stage: 3 } ] },
  { label: "Research Outcomes", items: [
    { id: "results", label: "Results & Discussion", stage: 3 },
    { id: "conclusion", label: "Conclusion", stage: 3 } ] },
];
export const FOOTER_NAV: NavItem = { id: "references", label: "References & Data Sources", stage: 3 };
export const BUILT_STAGE = 2;

export function findItem(id: string): NavItem | undefined {
  return [...NAV.flatMap((g) => g.items), FOOTER_NAV].find((i) => i.id === id);
}
