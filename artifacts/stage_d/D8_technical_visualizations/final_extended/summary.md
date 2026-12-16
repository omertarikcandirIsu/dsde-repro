# D8 final extension — technical visualizations for the final scope

Base: main @ d2563b0 (D7 final). Inputs: D7 final simulation data (1482 unique runs, 2217 stored solutions:
1310 D5-verified feasible = 1247 D2 + 63 Stage D5, 907 diagnostics), D5 final and the
K2 addendum (55a31a2), D6 final (58d05dc), the earlier seed 1-6 D8. No optimisation, benchmark, ablation, parity or route
optimisation run; no algorithm, evaluator, decoder, configuration, FE budget or protocol changed; D1-D7 and the earlier
D8 are untouched (the earlier D8 stays as the seed 1-6 reference).

## Mechanisms reused (no second physical model)

- `d7_final.simulate` (D7: decode + source evaluator, protocol B, theta = 5; D5 audit; D6 `route_metrics`);
- `d8_technical_visualizations.drone_energy` (earlier D8: msecond.m per leg: payload, flight and hover energy);
- D5 audit legs (Eq. 25 model timing) and the D7 time_violate.m events;
- `baseline_py.routing.truck_time_first` (source truck timing; satellite row only as a labelled sensitivity).

## Scope

| Item | Value |
|---|---|
| Verified feasible solutions / drone routes / legs | 1310 / 15529 / 80634 |
| Diagnostic solutions / drone routes (kept apart) | 907 / 8975 |
| Group C run pairs (239 x seeds 7-9) | {'neither feasible': 379, 'only Proposed feasible': 58, 'both feasible': 213, 'only Original feasible': 67} |
| Group B run pairs (4 Ca1-2,3 x seeds 1-8) | {'neither feasible': 14, 'only Proposed feasible': 2, 'both feasible': 16} |
| K2-violating solution | Cc1-6,4,100 s9 Proposed pareto1: diagnostics only; the same run's EGECS solution (pareto2) is feasible |

## Truck and satellite structure (counted from the records)

- Trucks per solution: {1: 2217} — all 2217 stored solutions use one truck.
- Truck visits two satellites: **8 feasible + 97 diagnostic = 105**
  (definition: distinct satellites in `trucks[].satellites`); feasible ids: Ca4-2,3,30|s7|prop|pareto1, Ca4-2,3,30|s9|prop|pareto1, Ca4-2,3,30|s9|prop|pareto2, Cb3-3,5,30|s8|prop|pareto1, Cb3-3,5,50|s8|prop|pareto1, Cb3-3,5,50|s8|prop|pareto2, Cc1-2,3,100|s8|prop|pareto2, Cc1-2,3,100|s8|prop|pareto3 (all Proposed).
- Drone departure satellites (feasible): {1: 1179, 2: 131}; return satellites: {1: 3, 3: 594, 2: 96, 5: 233, 4: 384};
  satellites used by drones: {1: 2, 3: 595, 5: 254, 4: 397, 2: 62}; 11808 of 15529 feasible routes return to another satellite.
- Departure satellites not visited by the truck (pickup-only routes, drone leaves empty): 123 feasible and
  82 diagnostic solutions.
- Why one truck: total delivery demand per benchmark is 8.8-80.0 kg <= K1 = 100 kg, and insert_sat.m
  loads delivery parcels only, so one trip carries all deliveries; a second satellite is visited only when delivery
  customers start from two satellites. This is a property of the records, not a model assumption.
- Row-5 (two-satellite feasible routes): the source indexes T1 with the satellite number as a row, so the second arrival
  is 1.26-5.54 min later than with the satellite row; c4 stays 0 for all 8 under both (sensitivity; classification unchanged).
  Diagnostics: 2 of 97 would have lower lateness with the satellite row.

## Main technical findings (verified feasible solutions; descriptive)

- Battery: every route <= 550 Wh; median route battery use 0.54, max 1.000.
  Hover is 5.9% of all drone energy.
- Payload: max route payload 10.0 kg; 90 routes reach K2 = 10 kg exactly; pickups end at the return satellite.
- Energy depends on payload through P = (5 + load)^1.5 Cc (every leg on the curve); flight energy per km = P / 10 km/h.
- F2 = truck + flight + hover cost reproduces the recorded F2 for all 2217 solutions (max diff 3.6e-15);
  median truck share of F2 11.9%; source coefficients kept (paper values documented only).
- Timing views: time_violate vs msecond departures differ for 1061 of 15529 routes (max 17.37 min);
  Eq. 25 vs time_violate for 621. With msecond arrivals 0 visits would end after l — msecond.m does
  not evaluate windows; a documented difference, not a violation. Each view is validated on its own; this is not a
  validation of one common physical timeline, and runtime_s (algorithm time, D3/D4) is unrelated to route time.
- Paired comparison, group C both-feasible pairs (Proposed lower / equal / higher):
  min-F2 drone energy 156/0/57 (median -2.6 %); min-F2 truck km 21/162/30 (median +0.0 %);
  min-F1 drone energy 84/20/109 (median +0.3 %); min-F1 drone routes 46/110/57 (median +0.0 %).
  New D8 metrics, not statistically tested; the D3/D4 results are unchanged.
- A1 (12 verifiable seed 1-6 operations): 9 reduce F1 while F2 or drone energy rises.

## Figures (18 PNG, 300 dpi)

| folder | figures |
|---|---|
| a1_mechanism | 1 |
| battery | 2 |
| comparison | 3 |
| cost | 1 |
| diagnostics | 1 |
| energy | 2 |
| payload | 2 |
| structure | 2 |
| timing | 4 |

Index with purpose, scope, timing view, source and limitations: `figure_index.csv`. Recommended figures: `recommended_figures.md`.

## Validation (15/15 PASS)

| # | check | status | detail |
|---|---|---|---|
| 1 | Inventory = D7 (runs, solutions, feasible, diagnostics) | PASS | 1482 unique runs (16 shared counted once in D7 run_index); 1310 feasible + 907 diagnostic = 2217 stored solutions, same ids and order as D7 |
| 2 | Feasible set = D5-verified ids (1247 D2) + 63 Stage D5; K2 solution excluded | PASS | 1247 verified D2 ids; Cc1-6,4,100|s9|prop|pareto1 only in diagnostics; pareto2 (EGECS) kept |
| 3 | Per-solution technical checks, verified feasible (all) | PASS | 20 checks x 1310 solutions; failures 0 |
| 4 | Per-solution consistency checks, diagnostics (violations reported, not repaired) | PASS | consistency failures 0; constraint violations of diagnostics (expected): {'battery_feasible_all': 332, 'tv_windows_all': 905, 'k2_all': 9} |
| 5 | Truck / satellite structure = records (1 truck in 2217; 105 two-satellite trucks: 8 feasible + 97 diagnostic) | PASS | trucks per solution: {1: 2217}; two-satellite truck routes: feasible 8, diagnostic 97; definition: distinct satellites in trucks[].satellites |
| 6 | Multi-satellite feasible truck routes: drops, K1, readiness, row-5 sensitivity | PASS | row-5 shift of the 2nd arrival 1.26-5.54 min; c4 with the satellite row = 0 for all 8 (sensitivity; classification unchanged); diagnostics: 2 of 97 with lower c4 |
| 7 | Battery: per-route full charge, cumulative energy, remaining battery, feasibility | PASS | 15529 routes <= 550 Wh; max use 0.9997; min margin 0.15 Wh |
| 8 | F2 decomposition = recorded F2 (source coefficients) | PASS | max |truck + flight + hover cost - F2| = 3.55e-15 (tolerance 1e-9) over 2217 solutions |
| 9 | Three timing views kept apart; counts = D7 | PASS | 15529 routes; time_violate vs msecond departures differ in 1061 (max 17.37 min); Eq. 25 vs time_violate in 621; separate columns ms_/tv_/eq25_; differences not classified as violations |
| 10 | Derived moves labelled (drone flight to the return satellite in the time_violate view) | PASS | 15529 return legs derived = 1; customer legs 0; truck return derived in D7 events |
| 11 | Technical data ids = D7 solution and vehicle ids | PASS | every row carries the D7 solution_id and drone id (D1..); D7 geometry/demands/routes not copied |
| 12 | Earlier D8 (seeds 1-6) technical metrics reproduced | PASS | 24 rows / 20 distinct earlier D8 solutions (D5-n ids via the D7 alias); max abs diff 4.8e-09 (flight, hover, total energy, truck km, F2; tolerance 1e-6) |
| 13 | A1 technical rows (12 verifiable operations) | PASS | 12 of 12 match their attempt records; trade-offs (F1 down, F2 or energy up): 9 |
| 14 | Figures: PNG 300 dpi with data; vector copies only with --vector | PASS | 18 PNG at 300 dpi; 0 vector copies; 18 figure data files |
| 15 | Protected work untouched (D1-D7, earlier D8, algorithms, theta0 branch, tags) | PASS | tracked changes: 0; theta0 branch 7f945be; tag ens001-final-v1 224571c; D7 final and earlier D8 unchanged |

Tolerances: re-evaluation of the same stored route 1e-9 (F1, F2); comparisons with D7 values (rounded to 6 decimals)
1e-6 absolute; capacity and battery limits 1e-9.
