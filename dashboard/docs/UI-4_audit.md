# UI-4 audit record

Scope: presentation and data binding of the dashboard only. No research file, algorithm, evaluator, decoder or
configuration was changed; no experiment was run.

## 1. Eq. (1)–(44) transcription check

Source: `Article_2.pdf` §3.2.1 (p. 8, Eq. 1–2), §3.2.2 (pp. 8–9, Eq. 3–22), §3.2.3 (p. 9, Eq. 23–31),
§3.2.4 (p. 10, Eq. 32–41), §4 (pp. 10–11, Eq. 42–44). Each equation in `frontend/src/content/model.ts` was
compared with the printed page for: expression, indices, super- and subscripts, decision variables, parameters,
sum bounds, equality/inequality signs and quantifiers. Every equation is now listed on its own with the paper's
quantifier and its section and page reference.

| Eq. | Finding | Correction |
|---|---|---|
| 1, 10, 13, 17, 19, 20, 23, 26, 27, 30, 32, 33, 37–39, 41, 42 | expression as printed | quantifiers added where printed |
| 2 | single sum over i, j | the paper's separate sums over i and over j |
| 3–41 | quantifiers (∀ …) and index sets omitted | added as printed |
| 8, 21 | condition i ≠ j missing | restored |
| 11–12, 34–35 | summation range (S ∪ Z) \ {z} shortened | restored |
| 24–25, 31, 38, 40 | Big-M written M_T / M_B | M^T / M^B (Table 2 notation) |
| 25 | delivery set written Z_d | Z^d as printed |
| 26–29 | merged; Eq. 28–29 rewritten as δ ≥ max(0, e − t) | four equations shown separately as printed |
| 40 | written as one chained inequality | the two printed inequalities, with ∀(i,j) ∈ A, i ∈ S ∪ Z, j ∈ Z |
| 43 | outer absolute value of the equality term missing | restored |
| 44 | condition x ∈ Ω missing | restored |

No equation was adapted to the source code. Code behaviour stays in the D9 discrepancy register (DR01–DR28) and in the
"Source evaluator" field of each constraint. Eq. (42) is shown as the general CMOP definition (after Deb et al., 2002),
with no D5 PASS tag. KaTeX: all equations render (0 `katex-error` in the browser; vitest parses every one).
Regression tests: `frontend/src/__tests__/ui.test.tsx` ("equation transcription (UI-4)") and
`backend/tests/test_ui4.py::test_equation_transcription_has_no_merged_rewrites`.

## 2. Objective labels

F1 = Eq. (1) fixed activation cost: h(1) = 12.5 per truck route + h(2) = 3.36 per drone trip (Table 2 and code).
Simulation Lab › Comparison showed "F1 (customers × time)"; the values were right (46.10 = 12.5 + 10 × 3.36,
49.46 = 12.5 + 11 × 3.36), only the label was wrong. `test_ui4.py` checks F1 = 12.5 · trucks + 3.36 · drone routes on all
2217 stored solutions. F2 is labelled "operational cost (Eq. 2, code scale)"; the code coefficients are 10 × Table 2
(DR16), as already documented on Problem Definition.

## 3. Literature

Checked against the paper's reference list and Data availability statement, and the Crossref record of each DOI:
paper (doi:10.1016/j.tre.2026.105195), authors' source https://github.com/Yu970623/DSDE-2EVRPLDTW (from the paper),
PlatEMO (doi:10.1109/MCI.2017.2742868), Zitzler & Thiele 1999 (doi:10.1109/4235.797969), Ishibuchi et al. 2015
(doi:10.1007/978-3-319-15892-1_8), Toth & Vigo 2003 (doi:10.1287/ijoc.15.4.333.24890), Glover 1996
(doi:10.1016/0166-218X(94)00037-E), Wilcoxon 1945 (doi:10.2307/3001968), Hodges & Lehmann 1963
(doi:10.1214/aoms/1177704172), Kerby 2014 (doi:10.2466/11.IT.3.1). Holm 1979 has no Crossref DOI: JSTOR 4615733 is
given instead. Deb et al. 2002 and Dorling et al. are given as printed in the paper's reference list, without DOI.
