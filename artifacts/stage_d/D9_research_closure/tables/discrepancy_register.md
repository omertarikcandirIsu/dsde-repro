# Discrepancy register (rendering of `discrepancy_register.csv`)

| id | topic | discrepancy_log_row | origin | known_numeric_impact | how_to_report | status |
|---|---|---|---|---|---|---|
| DR01 | All_routes2 undefined (G3) | 1 | source bug | 0 (parity equal) | state as a one-line patch needed to run the source | Verified — Documented adaptation |
| DR02 | Windows absolute paths | 2 | environment | 0 | environment note only | Verified — Documented adaptation |
| DR03 | theta: tau_load = 5 in code vs theta = 0 in the paper | 3 | source vs paper | D5: 24 evaluator-only infeasible min-CV solutions; D8: 1061 of 15529 departures shifted (max 17.37 min) | report results as theta = 5 (source); do not compare absolute values with the paper's theta = 0 tables | Verified — Source behavior preserved |
| DR04 | c1 never updated; c5 = c1+c2+c3+c4 double counts CV | 4 | source | 1 accepted DSDE-phase solution violates K2 (excluded in D5 addendum) | report CV = c1..c4; mention K2 exclusion | Verified — Source limitation |
| DR05 | row 5: T1(sat_prev, .) row shift in truck timing | 5 | source bug | second-arrival shift 1.26-5.54 min; c4 with the corrected row = 0 for all 8 feasible; 2 of 97 diagnostics lower c4 | report as kept source behaviour with the measured sensitivity | Verified — Source behavior preserved |
| DR06 | epsilon condition maxFE <= Tc; sigma / R | 6 | source vs paper | branch counts e.g. Ca1-2,3,15: 50 unconstrained / 29 epsilon / 20 constrained generations | describe as source behaviour | Verified — Source behavior preserved |
| DR07 | archive not returned (Population reported) | 7 | source | - | state population is the source output | Partially verified |
| DR08 | HV/CV logging, HV_out vs metric HV, optimum rules | 8 | source | - | report HV as project-internal, same reference for both methods | Verified — Documented adaptation |
| DR09 | saved Data/DSDE results not reproducible from repo code | 9 | source vs saved data | Ca1-2,3,15 HV 0.136 saved vs 0.282 repo code | do not claim paper-level reproduction | Partially verified |
| DR10 | LastSelection NaN / complex distance semantics | 10 | port difference (fixed) | 0 | historical note | Verified — Source behavior preserved |
| DR11 | F2 1-ULP floating difference | 11 | numeric | 1 ULP | numerical note | Verified — Documented adaptation |
| DR12 | time-window relaxation: stale CV under relaxed windows (TWR) | 12 | source | Ca1-2,3,15 HV 0.282 -> 0.1356 when re-evaluated | state protocol B explicitly | Verified — Documented adaptation |
| DR13 | hybrid DE elite guidance differs from the paper | 13 | source vs paper | - | describe as source | Verified — Source behavior preserved |
| DR14 | neighbour sort (cosine) and in-decoder 1-0 relocate | 14 | source not in paper | - | describe as source | Verified — Source behavior preserved |
| DR15 | environmental selection branches vs DSDN-CDP + Truncate | 15 | source vs paper | - | describe as source | Verified — Source behavior preserved |
| DR16 | Table 2 cost / power constants vs code | 16 | paper typo/unit | factor 10 exactly | report F2 in code units | Verified — Documentation discrepancy |
| DR17 | paper Table A.11 vs A.12 DSDE HV | 17 | paper internal | e.g. Ca1-2,3,100 0.0416 vs 0.0273 | A.11 primary | Verified — Documentation discrepancy |
| DR18 | theta = 0 vs theta = 5 result groups | 3 | protocol | see master_results group theta0_historical | never pool theta = 0 and theta = 5 | Verified — Documented adaptation |
| DR19 | three drone timelines (time_violate, msecond, Eq. 25) | 3 | source inconsistency | 1061 tv != msecond; 621 Eq.25 != tv; 0 extra late visits | state which timeline each figure uses | Verified — Source behavior preserved |
| DR20 | multi-satellite truck trips (final scope) | 5 | documentation | 105 of 2217 solutions (8 feasible + 97 diagnostic) | D7 'Do not occur' corrected in D9 (documentation_corrections.csv) | Verified — Documentation discrepancy |
| DR21 | pickup-only sortie from a satellite the truck does not visit | - | model gap (allowed) | see d9_stats (pickup_only solutions) | state as allowed by the model | Verified — Source behavior preserved |
| DR22 | FE counting (DSDE FE vs local evaluations) | - | project | Proposed mean 1819 FE | report actual FE and budget | Verified — Documented adaptation |
| DR23 | IGD+ empirical reference | - | project | - | project-internal metric | Verified — Documented adaptation |
| DR24 | K2-violating accepted DSDE-phase solution | 4 | source | Pareto % 42.33 -> 42.14; 0 of 391 decisions change | use verified values; cite both | Verified — Source limitation |
| DR25 | evaluator-infeasible but model-feasible min-CV solutions | 3 | source (queue) | 24 solutions, only c4 > 0 | explain as queue strictness | Verified — Source behavior preserved |
| DR26 | A1 before-solutions and A2/V1 per-operation effect | - | record gap | - | no causal attribution | Not verifiable with existing records |
| DR27 | paper family description vs data | - | documentation | - | families characterised from data | Not verifiable with existing records |
| DR28 | open item: H1b full confirmation (no relaxation + theta = 0, Ca1-2,3,100) | 12 | open | - | state as open | Unresolved |
