# Model-code mapping (rendering of `model_code_mapping.csv`; base: D5 `constraint_code_mapping.csv`)

| id | paper_equation | python_baseline | proposed_method_preservation | known_difference | status |
|---|---|---|---|---|---|
| OBJ1 | (1) | routing.mfirst / msecond (TRUCK_FIXED_COST, DRONE_FIXED_COST) | unchanged; A1 lowers F1 only by removing sorties that the evaluator accepts | none | Verified — Source behavior preserved |
| OBJ2 | (2) | routing.mfirst / msecond / segment_energy | unchanged; V1 only orders candidates by an estimate | constants 10x the Table 2 values (row 16) | Verified — Documentation discrepancy |
| C3 | (3) | not checked | not checked by any code | not enforced in code | Verified — Source limitation |
| C4-5 | (4)-(5) | routing.insert_sat / mfirst (rback) | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C6 | (6) | routing.insert_sat | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C7 | (7) | structural | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C8-9 | (8)-(9) | structural | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C10-13 | (10)-(13) | routing.instert_cus / evaluate_route2 | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C14-16 | (14)-(16) | routing.split_subroutes | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C17-18 | (17)-(18) | structural | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C19 | (19) | routing.nearest_sat | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C20 | (20) | routing.insert_sat | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C21-22 | (21)-(22) | structural | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C23-24 | (23)-(24) | routing.truck_time_first / satellite_ready | unchanged (source timing) | row 5: T1(sat_prev) reads a depot row | Verified — Source behavior preserved |
| C25 | (25) | routing._eval_with_loading_queue | unchanged; route_validation applies theta per drone | per-satellite queue vs Eq. 25 per drone (row 3) | Verified — Source behavior preserved |
| C26-31 | (26)-(31) | routing.time_violate | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C32 | (32) | routing.mfirst (fvlt1 -> c3) | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C33 | (33) | routing.instert_cus (filter), c1 = 0 | decoder_capacity_ok guard on local candidates; DSDE entries keep the source verdict | c1 = 0 (row 4) | Verified — Source limitation |
| C34-35 | (34)-(35) | routing.cap_realtime / payload_profile | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C36 | (36) | structural | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C37 | (37) | routing.drone_power | unchanged | power constant form (row 16) | Verified — Documentation discrepancy |
| C38-39 | (38)-(39) | routing.msecond | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| C40-41 | (40)-(41) | routing.msecond (c2) | unchanged (decoder / evaluator not modified) | none recorded | Verified — Source behavior preserved |
| CV43-44 | (43)-(44) | routing.evaluate_route2; Evaluation.feasible (c1..c4) | acceptance c1..c4 <= 0 | c5 double counting inside DSDE (row 4) | Verified — Source behavior preserved |
