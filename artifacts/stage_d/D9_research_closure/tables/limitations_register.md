# Limitations register (rendering of `limitations_register.csv`)

| id | category | limitation | known_effect | unknown_effect | reporting_advice |
|---|---|---|---|---|---|
| L01 | source / model | theta = 5 source queue stricter than Eq. 25 | 24 evaluator-only infeasible min-CV solutions | theta = 0 results of the final method | always state theta = 5 |
| L02 | source / model | c1 = 0: K2 not in the CV | 1 accepted K2 violation (excluded) | none in verified data | use verified ids |
| L03 | source / model | row-5 truck timing kept | 8 feasible solutions, c4 unchanged | trajectory effect | cite sensitivity |
| L04 | source / model | three drone timelines | 1061 / 621 differing departures | - | name the timeline |
| L05 | paper comparison | saved Data/DSDE and paper HV not reproducible from repo code | HV levels differ | H1b confirmation | no paper-level reproduction claim |
| L06 | experimental design | one configuration, seeds 7-9 on 239 problems; 4 development problems also in seeds 1-6 | independent_235 check within +-0.5 points | other seeds / budgets | cite independent 235 as support |
| L07 | experimental design | development and tuning on Ca1-2,3,* (seeds 1-6) | group B not independent | - | keep B separate, exploratory |
| L08 | statistics | unit = instance mean; 97 instances for both-feasible metrics | power limited | small effects | not significant = inconclusive |
| L09 | statistics | family x size cells exploratory (C4) | few pairs per cell | - | no confirmatory claim |
| L10 | feasibility | 15-customer and Cd losses | 76 vs 104 feasible runs at 15 | cause (budget halving untested) | report as a negative result |
| L11 | runtime | D2 parallel (6 workers) vs seeds 1-6 serial | ratios only | absolute times on other hardware | never pool sessions |
| L12 | records | D2 stores final Pareto members and one min-CV solution only | A1 before-solutions, populations missing | per-operation A1/A2/V1 effects | no causal attribution |
| L13 | records | D7 values rounded to 1e-6 | tolerance 1e-6 in D8 checks | - | - |
| L14 | metrics | HV and IGD+ references project-internal | comparable within the project only | - | no cross-paper HV comparison |
| L15 | metrics | Pareto count % depends on zeros of infeasible runs | 42.14 % of instance means | - | give median and W/T/L too |
| L16 | D8 technical metrics | descriptive only | no tests | - | no significance claims |
| L17 | model horizon | pickups end at the recovery satellite; truck return time derived | derived = 1 markers | - | state as model assumption |
| L18 | documentation | D1 family description not checked against the paper text | - | - | data-based description |
| L19 | tests | MATLAB parity and gen-RNG tests need MATLAB R2026b (skipped without DSDE_MATLAB_PARITY=1) | last full MATLAB run recorded in artifacts | - | cite recorded runs |
