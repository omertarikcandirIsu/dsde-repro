# Documentation correction log (rendering of `documentation_corrections.csv`)

## DC01 — `artifacts/stage_d/D7_route_simulation/final_extended/missing_data_and_limitations.md`

- **Location:** row 'Multi-satellite truck trips'
- **Scope:** final scope: 2217 stored solutions (seeds 1-9)
- **Old:** | Multi-satellite truck trips | **Do not occur** | Every stored solution (2112 of 2217) uses one truck and one satellite; the source row-5 behaviour for multi-satellite trips therefore does not affect any drawn timeline. |
- **New:** | Multi-satellite truck trips | **Occur (105 of 2217)** | Every stored solution uses one truck; 2112 of 2217 trucks visit one satellite and 105 visit two satellites (8 feasible, all Proposed Method, seeds 7-9; 97 diagnostic). For these the source row-5 timing (discrepancy row 5) is kept in the drawn timelines; its size is measured in D8 final `technical_data/row5_sensitivity.csv`. Corrected in D9 (`D9_research_closure/tables/documentation_corrections.csv`). |
- **Evidence:** D9 validation/truck_satellite_verification.csv (read from D7 simulation_data); D8 final truck_visits.csv
- **IDs / source:** 8 feasible: see truck_satellite_verification.csv kind=feasible
- **Effect on numbers:** none (text only; 2112 was correct, the conclusion was wrong)
- **Effect on tests:** none (no test reads this text)
- **Reason:** wrong generalisation (D8 d9_documentation_issues #1)

## DC02 — `reporting/d7_final_report.py`

- **Location:** template line 85
- **Scope:** generator template, so a regeneration does not revert DC01
- **Old:** | Multi-satellite truck trips | **Do not occur** | Every stored solution ({onets} of {nall}) uses one truck and one satellite; the source row-5 behaviour for multi-satellite trips therefore does not affect any drawn timeline. |
- **New:** same as DC01 with {nall-onets}/{onets}/{nall} from the D7 stats
- **Evidence:** as DC01
- **IDs / source:** -
- **Effect on numbers:** none
- **Effect on tests:** none
- **Reason:** keep generator and output consistent (template text only, no analysis change)

## DC03 — `artifacts/stage_d/D8_technical_visualizations/missing_data_report.md`

- **Location:** row 'Truck payload profile over several satellites'
- **Scope:** earlier D8 (seeds 1-6); statement true for that scope, only the scope is made explicit
- **Old:** | Truck payload profile over several satellites | **Does not occur** | Every feasible benchmark solution uses one truck trip to one satellite. |
- **New:** | Truck payload profile over several satellites | **Does not occur (seeds 1-6 scope)** | Every feasible seed 1-6 benchmark solution covered by this report uses one truck trip to one satellite. In the final scope (seeds 1-9) 8 feasible solutions use a truck trip to two satellites; see D8 final `technical_data/truck_visits.csv` and D9. |
- **Evidence:** D9 check: two-satellite feasible solutions with seed <= 6 = 0
- **IDs / source:** -
- **Effect on numbers:** none
- **Effect on tests:** none; D7 final preserved_earlier_outputs.csv row for this file records the pre-D9 size (2106 bytes) as D7 found it; no test checks the size
- **Reason:** scope clarification (D8 d9_documentation_issues #3)

## DC04 — `reporting/d8_technical_visualizations.py`

- **Location:** template line 816
- **Scope:** generator template of DC03
- **Old:** | Truck payload profile over several satellites | **Does not occur** | Every feasible benchmark solution uses one truck trip to one satellite. |
- **New:** | Truck payload profile over several satellites | **Does not occur (seeds 1-6 scope)** | Every feasible seed 1-6 benchmark solution covered by this report uses one truck trip to one satellite. In the final scope (seeds 1-9) 8 feasible solutions use a truck trip to two satellites; see D8 final `technical_data/truck_visits.csv` and D9. |
- **Evidence:** as DC03
- **IDs / source:** -
- **Effect on numbers:** none
- **Effect on tests:** none
- **Reason:** keep generator and output consistent

## DC05 — `D7 closing report (chat, d2563b0)`

- **Location:** statement 'one truck and one satellite'
- **Scope:** final scope
- **Old:** all solutions use one truck and one satellite
- **New:** not a file; corrected by DC01 and this register
- **Evidence:** as DC01
- **IDs / source:** -
- **Effect on numbers:** none
- **Effect on tests:** none
- **Reason:** D8 d9_documentation_issues #2

## DC06 — `reporting/d8_technical_visualizations.py:394 (truck_payload caption)`

- **Location:** 'drops all of it at the one satellite it visits'
- **Scope:** caption of the earlier D8 figure for 4 named seed 1-6 solutions
- **Old:** unchanged
- **New:** unchanged
- **Evidence:** true for those solutions
- **IDs / source:** Ca1-2,3,15/30/50 seeds 2, 3, 4, 6
- **Effect on numbers:** none
- **Effect on tests:** none
- **Reason:** checked, no change needed (scope-specific statement)

## DC07 — `artifacts/stage_d/D5_constraint_validation/{source_model_discrepancies.md rows 5-7,10; limitations.md item 7}`

- **Location:** 'one truck trip' statements
- **Scope:** seeds 1-6 Stage D5 audit (86 solutions)
- **Old:** unchanged
- **New:** unchanged
- **Evidence:** D9: all 2217 solutions use one truck; each satellite is visited once per truck trip, so 'one delivery per satellite' also holds for the 8 two-satellite trips
- **IDs / source:** -
- **Effect on numbers:** none
- **Effect on tests:** none
- **Reason:** checked, true for their scope and still true in the final scope

## DC08 — `artifacts/stage_d/D8_technical_visualizations/final_extended/d9_documentation_issues.md`

- **Location:** issues 1-3
- **Scope:** D8 final record
- **Old:** unchanged (record of the open issues)
- **New:** unchanged
- **Evidence:** resolved by DC01-DC05
- **IDs / source:** -
- **Effect on numbers:** none
- **Effect on tests:** none
- **Reason:** D8 final outputs are kept as committed; resolution recorded here
