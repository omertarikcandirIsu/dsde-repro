# Required reruns

**None.** No decoder, evaluator or DSDE error was found (no case D). The T0–T5 results stay valid.

| Item | Rerun needed? | Why |
|---|---|---|
| T2 Python Original DSDE stores (48) | no | Algorithm-level parity with MATLAB (`generation_level_parity.csv`), source fingerprint unchanged |
| T2/T5 Original DSDE reported numbers | no | Population-only and population ∪ archive give the same final front in 24/24 runs; recompute from stored outputs if the label is changed (no rerun) |
| T3 / T4 / T5 hybrids | no | The archive contributes no feasible point to any hybrid pool (0/480 archive members feasible under original windows) |
| θ5 results | no | θ5 path untouched; regression rerun (`regression_report.md`) |

Optional, only on the user's decision (not run, not part of the baseline):

1. Relabel the Original DSDE rows as "population (source output), protocol B" in the T5 tables. Recomputed from stored
   outputs; numbers unchanged.
2. A separate, clearly labelled "paper-protocol" profile (no time-window relaxation, θ0) to explain the saved
   Data/DSDE and paper numbers (hypothesis H1b, discrepancy #20). This would be a protocol experiment, not Original DSDE
   as the repository runs it.
