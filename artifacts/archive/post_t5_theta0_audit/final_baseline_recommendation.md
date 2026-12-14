# Final baseline recommendation (for the user's decision)

**Recommendation: the Python Original DSDE is ready to be frozen as the θ0 baseline, subject to the user's approval.**
No tag or baseline approval was created by this audit.

## Basis

1. Algorithm: every component maps to the MATLAB source (`source_article_comparison.csv`). No transfer error, missing
   or extra mechanism was found (`verified_transfer_errors.md`).
2. Full-length behaviour: 7/10 replayed-stream cases are identical for 99 generations. The 3 divergences are 1-ULP
   ties with a proven root cause (`divergence/README.md`).
3. Decoder and evaluator: 480/480 real final solutions decode to identical routes in MATLAB and Python. The evaluator
   reproduces MATLAB values on MATLAB routes.
4. Run-level results: MATLAB native and Python agree at all 4 levels under protocols A, B and C.
5. θ0: matches the authors' own "standard benchmark setting" comment, the paper and the guideline. TWR, random DE and
   the source ε are kept unchanged.
6. FE: 2000 in every run; constraint model and evaluator agree on every member.

## Conditions and open decisions for the user

| Decision | Options | Note |
|---|---|---|
| Original DSDE reported pool | (a) population only = source output (recommended), archive as labelled auxiliary; (b) keep population ∪ archive with a label | No number changes in T2/T5 either way |
| Which feasibility protocol the tables report | B (stored routes, original windows; current T5) is the final feasibility check. A (recorded) must not be reported as feasible Pareto points. C is a diagnostic. | Keep B; show A and C separately |
| Comparison with the paper | Document as a protocol difference (discrepancy #20). A separate "paper protocol" profile (no relaxation) would be a new experiment and needs approval | Not baseline |
| Tag | No new tag was made. `ens001-final-v1` is unchanged | User decides |

## Not claimed

* Bit-identical MATLAB and Python results for every input (1-ULP ties can be broken differently).
* That the paper's Table A.11 was produced by the repository code as it stands. The saved results point to a different
  protocol (original windows at evaluation, θ0), and nothing in the source or comments says how the tables were produced.
