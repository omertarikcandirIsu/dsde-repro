# D9 — Final Research Audit, Documentation and Reproducibility Closure

**Base:** `7d5720c` (D8 final). **Status:** closed. D9 runs no experiment and changes no algorithm, analysis or raw data. The
only changes outside this folder are four documentation corrections, listed in
[`tables/documentation_corrections.md`](tables/documentation_corrections.md).

Start with [`closure_report.md`](closure_report.md).

| Deliverable | Readable | Machine-readable |
|---|---|---|
| Final research audit (D1–D8) | [`final_research_audit.md`](final_research_audit.md) | — |
| Final configuration | [`tables/final_configuration.md`](tables/final_configuration.md) | [`tables/final_configuration.csv`](tables/final_configuration.csv) |
| Model–code mapping | [`tables/model_code_mapping.md`](tables/model_code_mapping.md) | [`tables/model_code_mapping.csv`](tables/model_code_mapping.csv) |
| Discrepancy register | [`tables/discrepancy_register.md`](tables/discrepancy_register.md) | [`tables/discrepancy_register.csv`](tables/discrepancy_register.csv) |
| Limitations register | [`tables/limitations_register.md`](tables/limitations_register.md) | [`tables/limitations_register.csv`](tables/limitations_register.csv) |
| Documentation correction log | [`tables/documentation_corrections.md`](tables/documentation_corrections.md) | [`tables/documentation_corrections.csv`](tables/documentation_corrections.csv) |
| Master results | [`master_results.md`](master_results.md) | [`tables/master_results.csv`](tables/master_results.csv) |
| Metric dictionary | [`metric_dictionary.md`](metric_dictionary.md) | [`tables/metric_dictionary.csv`](tables/metric_dictionary.csv) |
| Artifact index and data manifest | [`artifact_index.md`](artifact_index.md) | [`tables/artifact_index.csv`](tables/artifact_index.csv), [`tables/data_manifest.csv`](tables/data_manifest.csv) |
| Reproducibility guide | [`reproducibility_guide.md`](reproducibility_guide.md) | — |
| Test and validation summary | [`test_validation_summary.md`](test_validation_summary.md) | [`validation/d9_checks.csv`](validation/d9_checks.csv) |
| Truck / satellite verification | [`final_research_audit.md`](final_research_audit.md) | [`validation/truck_satellite_verification.csv`](validation/truck_satellite_verification.csv), [`validation/pickup_only_unvisited.csv`](validation/pickup_only_unvisited.csv) |

**How the tables are produced.**
- `PYTHONPATH=. python -m reporting.d9_closure` writes `tables/`, `validation/`, `master_results.md`,
  `metric_dictionary.md` and `artifact_index.md` from the stored records.
- The other documents are written by hand.
- `reporting/tests/test_d9_closure.py` checks the documents against the tables and the records.

**Contents.** Only Markdown, CSV and JSON. No figure, interface, API or dashboard file.
