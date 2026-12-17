/**
 * Mathematical model of 2E-VRPLDTW as stated in Article_2 (Fan Yu et al., TRE 217, 2027), Section 3,
 * Tables 2–3 and Eq. (1)–(41), plus the CMOP form and feasibility definition of §4, Eq. (42)–(44), transcribed to LaTeX. Constraint ids follow
 * artifacts/stage_d/D5_constraint_validation/mathematical_constraint_inventory.csv, which the page joins
 * with the D9 model–code mapping at run time.
 */
export const PAPER = "Article_2.pdf §3–4 (pp. 6–11)";

export const SETS: [string, string][] = [
  ["N = P \\cup S \\cup Z", "all nodes, indexed by i, j"],
  ["P", "depots"], ["S", "satellites"], ["Z", "customers, indexed by z"],
  ["Z^d \\subseteq Z", "delivery customers (D^d_z > 0), used in Eq. (25); every customer has either a delivery or a pickup demand (assumption 8)"],
  ["A", "arcs (i, j) with distance d_{ij}"],
  ["V", "first-echelon vehicles (trucks), indexed by v"],
  ["U", "second-echelon drones (drone trips), indexed by u"],
];

export const NODE_PARAMS: [string, string][] = [
  ["D^d_z,\\; D^p_z", "delivery or pickup demand of customer z (one of the two)"],
  ["[e_z, l_z]", "time window of customer z (earliest / latest service start)"],
  ["\\sigma_i", "service / handling time at node i"],
  ["\\kappa_{zs}", "1 if s is a nearest satellite of z (ties allowed)"],
  ["\\theta", "average preparation time per outbound delivery parcel at the satellite"],
  ["M^T,\\; M^B", "big-M bounds on time and battery (Table 2)"],
];

export const VARIABLES: [string, string, string][] = [
  ["\\tau_v", "\\{0,1\\}", "truck v is used"],
  ["m^v_s", "\\{0,1\\}", "satellite s is served by truck v"],
  ["r^v_{ij}", "\\{0,1\\}", "first-echelon arc (i, j), i, j ∈ P ∪ S, travelled by truck v"],
  ["\\mu_u", "\\{0,1\\}", "drone u is used"],
  ["n^u_z", "\\{0,1\\}", "customer z is served by drone u"],
  ["q^u_{ij}", "\\{0,1\\}", "second-echelon arc (i, j), i, j ∈ S ∪ Z, travelled by drone u"],
  ["w^s_z", "\\{0,1\\}", "customer z is assigned to launch / supply satellite s"],
  ["t^{v,A}_i,\\, t^{v,L}_i", "\\ge 0", "arrival / leave time of truck v at node i ∈ P ∪ S"],
  ["t^{u,A}_i,\\, t^{u,L}_i", "\\ge 0", "arrival / leave time of drone u at node i ∈ S ∪ Z"],
  ["t^{u,S}_z", "\\ge 0", "service start time of drone u at customer z"],
  ["\\delta^u_z", "\\ge 0", "hovering time when drone u arrives early at z"],
  ["x^v_{ij}", "\\ge 0", "parcel flow of truck v on arc (i, j)"],
  ["y^u_{ij} = y^{u1}_{ij} + y^{u2}_{ij}", "\\ge 0", "drone payload on (i, j): delivery flow + pickup flow"],
  ["b^u_i", "[0,1]", "remaining battery ratio of drone u at node i"],
  ["\\phi^v_s,\\; \\pi^u_z", "[1,|S|],\\,[1,|Z|]", "MTZ ordering variables (subtour elimination)"],
];

export const OBJECTIVES = [
  { n: "1", t: "\\min f_1 = \\sum_{v\\in V} h^{(1)}\\tau_v + \\sum_{u\\in U} h^{(2)}\\mu_u",
    text: "Fixed (activation) cost: h(1) = 12.5 per truck route plus h(2) = 3.36 per drone trip (Table 2); the same in the code. Example: 1 truck + 10 drone trips = 12.5 + 33.6 = 46.10." },
  { n: "2", t: "\\min f_2 = \\sum_{v\\in V}\\sum_{i\\in P\\cup S}\\sum_{j\\in P\\cup S} c_v d_{ij} r^v_{ij} + \\sum_{u\\in U}\\sum_{i\\in S\\cup Z}\\sum_{j\\in S\\cup Z} c_u P^u_{ij}\\Big(\\frac{d_{ij}}{f_u} + \\delta^u_j\\Big) q^u_{ij}",
    text: "Operational cost: truck distance cost plus load-dependent drone energy cost (flight and hovering)." },
];

export type Constraint = { id: string; cat: string; sec: string; eqs: { n: string; t: string }[]; meaning: string; params?: string };

/** The UI-1 constraint classification (same nine groups and the same members), with display names. */
export const CATEGORIES = [
  "Customer Assignment & Visit",
  "Truck Routing & Capacity",
  "Satellite Operations",
  "Drone Routing",
  "Pickup & Delivery",
  "Battery & Energy",
  "Time Windows",
  "Time Synchronization (Truck–Drone)",
  "Feasibility Definition",
] as const;

/** Short operational meaning of each group (summaries of the member constraints below). */
export const CATEGORY_MEANING: Record<(typeof CATEGORIES)[number], string> = {
  "Customer Assignment & Visit": "every customer is served exactly once, by one drone, launched from one satellite",
  "Truck Routing & Capacity": "trucks run depot → satellites → depot tours without subtours and within K1",
  "Satellite Operations": "satellites receive enough delivery load and recover drones at the nearest satellite",
  "Drone Routing": "a sortie is satellite → customers → satellite, without subtours",
  "Pickup & Delivery": "payload per leg stays within K2 and changes by each customer's delivery or pickup",
  "Battery & Energy": "load-dependent power; flight and hovering energy stay within the battery E",
  "Time Windows": "service starts inside [e_z, l_z]; an early drone hovers",
  "Time Synchronization (Truck–Drone)": "a drone departs only after its truck arrived, was handled and parcels were prepared",
  "Feasibility Definition": "a solution is feasible when the total violation is zero",
};

const Q = (t: string, q: string) => `${t},\\quad ${q}`;
const SZ = "(S\\cup Z)\\setminus\\{z\\}";

/** Eq. (3)–(44) transcribed one by one from Article_2.pdf (§3.2.2 p. 8–9, §3.2.3 p. 9, §3.2.4 p. 10, §4 p. 10–11),
 *  with the paper's own quantifiers, index sets and Big-M notation (M^T, M^B). Checked against the PDF in UI-4. */
export const CONSTRAINTS: Constraint[] = [
  { id: "C10-13", cat: CATEGORIES[0], sec: "§3.2.2, pp. 8–9", eqs: [
    { n: "10", t: Q("\\sum_{u\\in U} n^u_z = 1", "\\forall z\\in Z") },
    { n: "11", t: Q(`\\sum_{i\\in ${SZ}} q^u_{iz} = n^u_z`, "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "12", t: Q(`\\sum_{j\\in ${SZ}} q^u_{zj} = n^u_z`, "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "13", t: Q("n^u_z \\le \\mu_u", "\\forall z\\in Z,\\ \\forall u\\in U") }],
    meaning: "Every customer is visited once, by exactly one active drone, with one incoming and one outgoing drone arc." },
  { id: "C17-18", cat: CATEGORIES[0], sec: "§3.2.2, p. 9", eqs: [
    { n: "17", t: Q("\\sum_{s\\in S} w^s_z = 1", "\\forall z\\in Z") },
    { n: "18", t: Q("n^u_z \\le w^s_z + 1 - \\sum_{z'\\in Z} q^u_{sz'}", "\\forall s\\in S,\\ \\forall z\\in Z,\\ \\forall u\\in U") }],
    meaning: "Each customer has one launch / supply satellite: the satellite its drone trip departs from (it may return elsewhere)." },
  { id: "C3", cat: CATEGORIES[1], sec: "§3.2.2, p. 8", eqs: [{ n: "3", t: Q("\\sum_{v\\in V} r^v_{ij} \\le 1", "\\forall (i,j)\\in A,\\ i,j\\in P\\cup S") }],
    meaning: "A first-echelon arc is used by at most one truck." },
  { id: "C4-5", cat: CATEGORIES[1], sec: "§3.2.2, p. 8", eqs: [
    { n: "4", t: Q("\\sum_{p\\in P}\\sum_{j\\in S} r^v_{pj} = \\tau_v", "\\forall v\\in V") },
    { n: "5", t: Q("\\sum_{p\\in P}\\sum_{i\\in S} r^v_{ip} = \\tau_v", "\\forall v\\in V") }],
    meaning: "An active truck leaves a depot once and returns to a depot once." },
  { id: "C6", cat: CATEGORIES[1], sec: "§3.2.2, p. 8", eqs: [{ n: "6", t: Q("\\sum_{i\\in P\\cup S} r^v_{is} = m^v_s,\\qquad \\sum_{j\\in P\\cup S} r^v_{sj} = m^v_s", "\\forall s\\in S,\\ \\forall v\\in V") }],
    meaning: "Satellite visits are consistent with the truck's in- and out-degree." },
  { id: "C7", cat: CATEGORIES[1], sec: "§3.2.2, p. 8", eqs: [{ n: "7", t: Q("r^v_{ij} \\le \\tau_v", "\\forall v\\in V,\\ \\forall i,j\\in P\\cup S") }],
    meaning: "Only active trucks travel." },
  { id: "C8-9", cat: CATEGORIES[1], sec: "§3.2.2, p. 8", eqs: [
    { n: "8", t: Q("\\phi^v_i - \\phi^v_j + |S|\\cdot r^v_{ij} \\le |S|-1", "\\forall i,j\\in S,\\ i\\ne j,\\ \\forall v\\in V") },
    { n: "9", t: Q("1 \\le \\phi^v_s \\le |S|", "\\forall s\\in S,\\ \\forall v\\in V") }],
    meaning: "No subtours among satellites (MTZ)." },
  { id: "C32", cat: CATEGORIES[1], sec: "§3.2.4, p. 10", eqs: [{ n: "32", t: Q("x^v_{ij} \\le K^{(1)} r^v_{ij}", "\\forall (i,j)\\in A,\\ i,j\\in P\\cup S,\\ \\forall v\\in V") }],
    meaning: "Truck load on every arc is at most K1 = 100 kg.", params: "K^{(1)}" },
  { id: "C20", cat: CATEGORIES[2], sec: "§3.2.2, p. 9", eqs: [{ n: "20", t: Q("\\sum_{v\\in V}\\sum_{i\\in P\\cup S} x^v_{is} \\ge \\sum_{z\\in Z} D^d_z\\, w^s_z", "\\forall s\\in S") }],
    meaning: "Trucks bring each satellite at least the delivery load its drones take out. Pickups are not carried back (assumption 1).", params: "D^d_z" },
  { id: "C19", cat: CATEGORIES[2], sec: "§3.2.2, p. 9", eqs: [{ n: "19", t: Q("q^u_{zs} \\le \\kappa_{zs}", "\\forall z\\in Z,\\ \\forall s\\in S,\\ \\forall u\\in U") }],
    meaning: "After its last customer a drone returns to the nearest satellite (cross-satellite recovery allowed).", params: "\\kappa_{zs}" },
  { id: "C14-16", cat: CATEGORIES[3], sec: "§3.2.2, p. 9", eqs: [
    { n: "14", t: Q("\\sum_{s\\in S}\\sum_{z\\in Z} q^u_{sz} = \\mu_u", "\\forall u\\in U") },
    { n: "15", t: Q("\\sum_{z\\in Z}\\sum_{s\\in S} q^u_{zs} = \\mu_u", "\\forall u\\in U") },
    { n: "16", t: Q("q^u_{ss'} = 0", "\\forall s,s'\\in S,\\ s\\ne s',\\ \\forall u\\in U") }],
    meaning: "A drone trip is satellite → customers → satellite, with one launch leg, one recovery leg and no satellite-to-satellite leg." },
  { id: "C21-22", cat: CATEGORIES[3], sec: "§3.2.2, p. 9", eqs: [
    { n: "21", t: Q("\\pi^u_i - \\pi^u_j + |Z|\\cdot q^u_{ij} \\le |Z|-1", "\\forall i,j\\in Z,\\ i\\ne j,\\ \\forall u\\in U") },
    { n: "22", t: Q("1\\le \\pi^u_z \\le |Z|", "\\forall z\\in Z,\\ \\forall u\\in U") }],
    meaning: "No subtours among customers (MTZ)." },
  { id: "C33", cat: CATEGORIES[4], sec: "§3.2.4, p. 10", eqs: [{ n: "33", t: Q("y^{u1}_{ij} + y^{u2}_{ij} \\le K^{(2)} q^u_{ij}", "\\forall (i,j)\\in A,\\ i,j\\in S\\cup Z,\\ \\forall u\\in U") }],
    meaning: "Drone payload on every leg is at most K2 = 10 kg (the 5 kg drone self-weight W is not payload).", params: "K^{(2)}" },
  { id: "C34-35", cat: CATEGORIES[4], sec: "§3.2.4, p. 10", eqs: [
    { n: "34", t: Q(`\\sum_{i\\in ${SZ}} y^{u1}_{iz} - \\sum_{j\\in ${SZ}} y^{u1}_{zj} = D^d_z\\, n^u_z`, "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "35", t: Q(`\\sum_{j\\in ${SZ}} y^{u2}_{zj} - \\sum_{i\\in ${SZ}} y^{u2}_{iz} = D^p_z\\, n^u_z`, "\\forall z\\in Z,\\ \\forall u\\in U") }],
    meaning: "Delivery flow drops by the delivered amount, pickup flow rises by the collected amount at each served customer; one sortie may serve both delivery and pickup customers." },
  { id: "C36", cat: CATEGORIES[4], sec: "§3.2.4, p. 10", eqs: [{ n: "36", t: "y^{u2}_{sj} = 0,\\ \\forall s\\in S,\\ \\forall j\\in S\\cup Z,\\ \\forall u\\in U;\\qquad y^{u1}_{is} = 0,\\ \\forall s\\in S,\\ \\forall i\\in S\\cup Z,\\ \\forall u\\in U" }],
    meaning: "No pickup load leaves a satellite and no delivery load returns to one." },
  { id: "C37", cat: CATEGORIES[5], sec: "§3.2.4, p. 10", eqs: [{ n: "37", t: Q("P^u_{ij} = (W + y^u_{ij})^{\\frac{3}{2}}\\sqrt{\\frac{g^3}{2\\rho\\zeta n}}", "\\forall (i,j)\\in A,\\ i,j\\in S\\cup Z,\\ \\forall u\\in U") }],
    meaning: "Drone power depends on the self-weight W = 5 kg (frame and battery) plus the real-time payload y of the leg.", params: "W, g, \\rho, \\zeta, n" },
  { id: "C38-39", cat: CATEGORIES[5], sec: "§3.2.4, p. 10", eqs: [
    { n: "38", t: Q("b^u_s \\ge 1 - M^B\\Big(1-\\sum_{z\\in Z} q^u_{sz}\\Big)", "\\forall s\\in S,\\ \\forall u\\in U") },
    { n: "39", t: Q("0\\le b^u_i\\le 1", "\\forall i\\in S\\cup Z,\\ \\forall u\\in U") }],
    meaning: "Full battery at launch; the battery state stays within [0, 1]." },
  { id: "C40-41", cat: CATEGORIES[5], sec: "§3.2.4, p. 10", eqs: [
    { n: "40", t: "\\begin{aligned} b^u_j &\\le b^u_i - \\frac{P^u_{ij}}{E}\\Big(\\frac{d_{ij}}{f_u} + \\delta^u_j\\Big) + M^B(1-q^u_{ij}),\\\\ b^u_j &\\ge b^u_i - \\frac{P^u_{ij}}{E}\\Big(\\frac{d_{ij}}{f_u} + \\delta^u_j\\Big) - M^B(1-q^u_{ij}),\\quad \\forall (i,j)\\in A,\\ i\\in S\\cup Z,\\ j\\in Z,\\ \\forall u\\in U \\end{aligned}" },
    { n: "41", t: Q("b^u_z \\ge \\sum_{s\\in S} \\frac{P^u_{zs}\\, d_{zs}}{f_u E}\\, q^u_{zs}", "\\forall z\\in Z,\\ \\forall u\\in U") }],
    meaning: "Flight and hovering energy are drawn from the battery E; enough energy must remain to reach the recovery satellite.", params: "E, f_u" },
  { id: "C26-31", cat: CATEGORIES[6], sec: "§3.2.3, p. 9", eqs: [
    { n: "26", t: Q("t^{u,S}_z = t^{u,A}_z + \\delta^u_z", "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "27", t: Q("e_z \\le t^{u,S}_z \\le l_z", "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "28", t: Q("\\delta^u_z \\ge e_z - t^{u,A}_z", "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "29", t: Q("\\delta^u_z \\ge 0", "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "30", t: Q("t^{u,L}_z = t^{u,S}_z + \\sigma_z", "\\forall z\\in Z,\\ \\forall u\\in U") },
    { n: "31", t: Q("t^{u,A}_j \\ge t^{u,L}_i + \\frac{d_{ij}}{f_u} - M^T(1-q^u_{ij})", "\\forall i,j\\in S\\cup Z,\\ \\forall u\\in U") }],
    meaning: "Service starts inside the window; an early drone hovers until e_z; times propagate along the drone path.", params: "e_z, l_z, \\sigma_z" },
  { id: "C23-24", cat: CATEGORIES[7], sec: "§3.2.3, p. 9", eqs: [
    { n: "23", t: Q("t^{v,L}_i = t^{v,A}_i + \\sigma_i", "\\forall i\\in P\\cup S,\\ \\forall v\\in V") },
    { n: "24", t: Q("t^{v,A}_j \\ge t^{v,L}_i + \\frac{d_{ij}}{f_v} - M^T(1-r^v_{ij})", "\\forall i,j\\in P\\cup S,\\ \\forall v\\in V") }],
    meaning: "Truck leave and arrival times along the first-echelon path.", params: "f_v, \\sigma_i" },
  { id: "C25", cat: CATEGORIES[7], sec: "§3.2.3, p. 9", eqs: [{ n: "25", t: Q("t^{u,L}_s \\ge t^{v,A}_s + \\sigma_s + \\theta\\sum_{z\\in Z^d} n^u_z - M^T\\Big(2 - m^v_s - \\sum_{z\\in Z} q^u_{sz}\\Big)", "\\forall s\\in S,\\ \\forall u\\in U,\\ \\forall v\\in V") }],
    meaning: "A drone leaves its launch satellite only after the truck has arrived, been handled and the drone's delivery parcels are prepared.", params: "\\theta, \\sigma_s" },
  { id: "CMOP42", cat: CATEGORIES[8], sec: "§4, p. 10", eqs: [{ n: "42", t: "\\min\\ \\mathbf{F}(\\mathbf{x}) = \\big(f_1(\\mathbf{x}), f_2(\\mathbf{x}), \\cdots, f_M(\\mathbf{x})\\big)^{T},\\ \\mathbf{x}\\in\\Omega,\\qquad \\text{s.t.}\\ \\begin{cases} g_i(\\mathbf{x}) \\le 0, & i = 1,\\dots,p\\\\ h_j(\\mathbf{x}) = 0, & j = 1,\\dots,q\\\\ L_k \\le x_k \\le U_k, & k = 1,\\dots,D \\end{cases}" }],
    meaning: "The model is handled as a general constrained multi-objective problem (§4, after Deb et al., 2002): objectives, inequality, equality and bound constraints. A definition, not a physical constraint and not a D5 check." },
  { id: "CV43-44", cat: CATEGORIES[8], sec: "§4, p. 11", eqs: [
    { n: "43", t: "CV(\\mathbf{x}) = \\sum_{i=1}^{p}\\max\\big(g_i(\\mathbf{x}),0\\big) + \\sum_{j=1}^{q}\\Big|\\max\\big(0, |h_j(\\mathbf{x})| - \\delta\\big)\\Big|" },
    { n: "44", t: "\\mathbb{FR} = \\{\\mathbf{x} \\mid CV(\\mathbf{x}) = 0,\\ \\mathbf{x}\\in\\Omega\\}" }],
    meaning: "A solution is feasible if its total constraint violation is zero." },
];

/** UI-4 transcription audit: every equation was compared with Article_2.pdf pp. 8–11 (expression, indices, sums,
 *  signs, quantifiers). Only notation was changed; no equation was adapted to the code. */
export const EQ_AUDIT = {
  checked: 44,
  unchanged: "Eq. 1, 10, 13, 17, 19, 20, 23, 26, 27, 30, 32–33, 37–39, 41 and 42 matched the paper apart from missing quantifiers.",
  corrected: [
    ["2", "single sums over i, j written as the paper's separate sums over i and j"],
    ["3–41", "quantifiers (∀ …) and index sets added as printed in the paper; they were omitted before"],
    ["8, 21", "the condition i ≠ j was missing"],
    ["11–12, 34–35", "summation ranges (S ∪ Z) \\ {z} restored"],
    ["24–25, 31, 38, 40", "Big-M written M^T / M^B as in Table 2 (was M_T / M_B)"],
    ["25", "delivery set written Z^d as in the paper (was Z_d)"],
    ["26–29", "four constraints were merged and Eq. 28–29 rewritten as δ ≥ max(0, e − t); now shown separately as printed"],
    ["40", "the two printed inequalities restored (was one chained inequality) with the paper's quantifier j ∈ Z"],
    ["43", "outer absolute value of the equality term restored"],
    ["44", "the condition x ∈ Ω restored"],
  ] as [string, string][],
};

/** The source evaluator's violation terms (aimFcn6.m:296-299; baseline_py/routing.py evaluate_route2). */
export const EVALUATOR_TERMS: [string, string, string][] = [
  ["c1", "drone payload excess (c_weight)", "initialised to 0 and never updated: K2 is enforced only by the decoder filter (DR04)"],
  ["c2", "battery excess Σ max(0, energy − E) per sortie", "msecond.m energy view (no loading queue)"],
  ["c3", "truck load excess + truck-count excess", "mfirst.m; the truck-count term has no model counterpart"],
  ["c4", "total lateness Σ max(0, arrival − l_z)", "time_violate.m with the per-satellite loading queue, θ = 5 min per delivery customer"],
  ["c5", "c1 + c2 + c3 + c4", "a fifth column inside DSDE, so CV is counted twice during the search; acceptance uses c1..c4 ≤ 0"],
];
