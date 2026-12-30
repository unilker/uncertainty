# Research log (laboratory notebook)

Chronological record of decisions, sources consulted, findings and open
questions. Entries are never rewritten after the fact; corrections are added
as new entries. This log is the primary source for the methods and validation
sections of the planned article (see `publication-plan.md`).

---

## 2026-10-25 — Project definition and first engine

### Decisions

**D1. Distribution model: free, open software with strong attribution.**
The author decided against a paid product. Goal: a free program of a quality
suitable for publication in a Q1 journal, with the author's rights protected
and citation required.
*Implementation:* GPL-3.0-or-later (copyleft: derivatives must remain open
under the same licence and cannot be closed and sold as proprietary
software) plus additional terms under GPL §7(b), (c), (e)
(`ADDITIONAL-TERMS.md`): attribution must be preserved in the source, the
About screen and every generated report; modified versions must be marked;
no trademark rights. Citation metadata in `CITATION.cff`.
*Rationale:* software journals (e.g. SoftwareX, JOSS) require an
OSI-approved licence, so a custom "must cite" licence would make the
software ineligible. GPL §7(b) is the strongest attribution requirement
compatible with an OSI licence. A licence cannot legally force citation in
papers that only *use results*; this is handled by the citation request and
by embedding the citation in every report the program produces.
*Replaces:* the Apache-2.0 licence of the initial commit (permissive; would
allow closed commercial forks).

**D2. Architecture: Rust computation core + Flutter user interface.**
One numerical core (`core/`, Rust, no external numerical dependencies) shared
by desktop (Windows, macOS, Linux) and mobile (Android, iOS) front-ends in
Flutter. Rationale: deterministic, fast Monte Carlo (10⁶–10⁷ trials on a
phone), every algorithm implemented and tested in-house (traceability of
the numerical method), reusable for a CLI and the validation suite.

**D3. Priority of application domains.** 1) analytical chemistry (bottom-up
EURACHEM/CITAC CG4 and top-down Nordtest/ISO 11352/Eurachem MUPR), 2)
calibration (EA-4/02), 3) accredited laboratories (ISO/IEC 17025 reporting,
conformity assessment JCGM 106).

**D4. Primary sources are read, not recalled.** All algorithms and reference
values are taken from the original documents (downloaded 2026-10-25):
- JCGM 100:2008 — https://www.bipm.org/documents/20126/2071204/JCGM_100_2008_E.pdf
- JCGM 101:2008 — https://www.bipm.org/documents/20126/2071204/JCGM_101_2008_E.pdf
- EURACHEM/CITAC CG4 QUAM:2012.P1 — https://www.eurachem.org/images/stories/Guides/pdf/QUAM2012_P1.pdf

**D5. Copyright of guidance documents.** JCGM documents state that economic
and moral copyright is protected and that third parties may not rewrite,
re-brand or republish them (JCGM 101 front matter). QUAM:2012 is "Copyright
© 2012". Therefore: the program and its guide **cite** clause numbers and
reproduce only numerical data needed for validation; explanatory text and
example narratives are written independently. Permission requests to
JCGM/Eurachem should be considered before any example is reproduced in full.

### Implemented (core v0.1.0)

| Module | Content | Source |
|---|---|---|
| `special` | ln Γ, incomplete Γ/B, erf/erfc, Φ, Φ⁻¹, Student t pdf/cdf/quantile, coverage factor | standard numerical methods; checked against SciPy |
| `rng` | enhanced Wichmann–Hill (64-bit form), Box–Muller, t generator, gamma (Marsaglia–Tsang) | JCGM 101 C.3.3, C.4, C.6 |
| `distribution` | normal, t (scaled/shifted), rectangular, triangular, trapezoidal, curvilinear trapezoid, arc sine, exponential, gamma, constant; Type A summaries | JCGM 101 6.4; GUM 4.2–4.3 |
| `expr` | model parser, exact symbolic derivatives (any order), compiled evaluation | GUM 5.1.3 |
| `model` | inputs, intermediate quantities (sub-models), correlations | GUM 5.2; GUM-6 |
| `gum` | LPU 1st order + correlations, GUM 5.1.2-note higher-order terms, Welch–Satterthwaite, k from t | GUM 5, G.4, G.6 |
| `mcm` | fixed-M and adaptive MCM, symmetric & shortest intervals, multivariate Gaussian (Cholesky), numerical tolerance, GUF validation | JCGM 101 7, 7.9, 8 |

### Findings

**F1. GUM H.1 uses unrounded uncertainties.** Table H.1 prints
u(δθ) = 0.029 °C, but the contribution 16.6 nm in H.6b requires
u(δθ) = 0.05/√3 = 0.028 87 °C (0.029 gives 16.7 nm). Likewise H.1.7 uses
u(δα) = 10⁻⁶/√3 and u(θ) = √(0.2² + 0.5²/2). Modelling the inputs with the
distributions described in the GUM text (rectangular, arc sine) reproduces
all published values. ν_eff(d) = 25.6 in H.1.6 follows from the rounded
u(d) = 9.7 nm; unrounded it is 25.4. U₉₉ = 93 nm is 2.92 × the rounded
u_c = 32 nm (2.92 × 31.67 = 92.5 nm).

**F2. JCGM 101 MCM table values carry Monte Carlo dispersion.** The tabulated
MCM results (M ≈ 10⁶, Mersenne Twister) differ from exact values by amounts
consistent with sampling noise, e.g. comparison loss x₁ = 0.050 (Table 8):
shortest interval [1590, 3543]×10⁻⁶ vs analytic [1593.6, 3548.6]×10⁻⁶; mass
calibration (Table 6): shortest interval midpoint 1.2330 mg although the
output PDF is exactly symmetric about 1.2340 mg. Independent references were
therefore computed analytically (noncentral χ²) or by 2 × 10⁸-trial PCG64
Monte Carlo (`validation/reference_values.py`). Our engine agrees with these
references within its own measured dispersion.

**F3. Shortest coverage intervals are poorly located by MCM for
near-symmetric outputs.** Dispersion study (`core/examples/mcm_dispersion.rs`,
20 seeds, M = 2 × 10⁶): for comparison loss x₁ = 0.050 the standard deviation
of the shortest-interval endpoints is 3.2–5.0 × 10⁻⁶, versus 0.8–1.0 × 10⁻⁶
for the probabilistically symmetric endpoints and 1.0 × 10⁻⁶ for the
shortest-interval *length*; mass calibration: 7.4 × 10⁻⁴ vs 1.0 × 10⁻⁴ mg.
The length function is flat near its minimum, so its location is noisy
while its length is stable. Consequences: (a) validation of the GUF against
MCM (JCGM 101 8.1) should use the symmetric interval when the PDF is
symmetric; (b) reported shortest intervals need the adaptive procedure with
endpoint stabilization (7.9.4), which the engine implements; (c) this is a
publishable methodological observation — **check the literature for prior
reports before claiming novelty** (open question Q3).

**F4. EURACHEM A1 (Cd calibration standard): GUF slightly conservative.**
With the volume sub-model (triangular + normal + rectangular components),
MCM gives a 95 % interval ≈ 0.015 mg/L narrower at each end than the GUF
interval (lighter-than-Gaussian tails). GUF is validated at one significant
digit of u (δ = 0.05 mg/L) but not at two (δ = 0.005 mg/L). Typical of
chemistry budgets dominated by rectangular/triangular Type B components;
worth a systematic study across the example library (open question Q4).

### Open questions

- **Q1.** Welch–Satterthwaite with higher-order terms: the engine treats the
  higher-order variance as having infinite degrees of freedom. GUM H.1.6
  computes ν_eff from first-order terms only. Document; consider offering both.
- **Q2.** MCM with correlated non-Gaussian inputs is refused (JCGM 101 6.4.8
  covers only the multivariate Gaussian). Options: Gaussian copula with
  documented caveats, or keep refusing.
- **Q3.** Literature search on the dispersion of MCM shortest coverage
  intervals (F3).
- **Q4.** Systematic GUF-vs-MCM study over the chemistry example library (F4).
- **Q5.** Author metadata (full name, ORCID, affiliation) for `CITATION.cff`. *(closed 2026-10-25, D6)*

### Next steps

1. Top-down module: Nordtest TR 537 ed. 4 (2017), ISO 11352, ISO 21748 and the
   new Eurachem/CITAC guide *Evaluation of measurement uncertainty from
   in-house precision and recovery data* (MUPR, 1st ed., March 2026) —
   obtain and read the primary documents first.
2. Remaining EURACHEM CG4 examples A2–A7 as validation cases.
3. Calibration curves (ISO/TS 28037), multivariate output (JCGM 102).
4. Report generation (budget table, contribution chart, citation footer).
5. Flutter UI and the bilingual guide.

---

## 2026-10-25 (session 2) — Author metadata, top-down module, EURACHEM A2

### Decisions

**D6. Author and name.** Author: İlker Ün, TÜBİTAK Ulusal Metroloji Enstitüsü
(UME), ORCID 0000-0001-5089-4602. Program name: *Uncertainty Calculations*;
Turkish name: *Belirsizlik Hesaplamaları*. Entered in `CITATION.cff`, `NOTICE`
and `README.md` (closes Q5).

**D7. Sources for the top-down module.** Primary documents obtained and read
(2026-10-25):
- Nordtest TR 537 ed. 4 (2017) —
  https://nordtest.info/images/documents/nt-technical-reports/NT_TR_537_edition4_English_Handbook_for_calculation_of_measurement_uncertainty_in_environmental_laboratories.pdf
- Eurachem/CITAC MUPR, 1st ed. (2026), ISBN 978-972-9348-30-3 —
  https://eurachem.org/images/stories/Guides/pdf/MUPR_2026_EN_v01.pdf
ISO 11352, ISO 21748 and ISO 5725 are paywalled and have **not** been read;
the module implements them only as far as Nordtest and MUPR reproduce them.

**D8. Recomputation from raw data.** Wherever a guide gives raw data
(Nordtest Appendices 4–7), the tests recompute the statistics from the raw
data instead of using the printed summaries. Raw data were extracted
programmatically from the PDF text and every derived per-pair value was
checked against the printed column.

**D9. Rounding for reports is a selectable rule.** MUPR §12 rounds a
discarded 5 to even and ignores figures beyond the first discarded one;
GUM 7.2.6 allows rounding uncertainties up; Nordtest rounds U up to whole
per cent. All three are implemented (`report::Rounding`), operating on the
decimal representation (so 0.285 is treated as 0.285, not 0.28499…).

### Implemented

| Module | Content | Source |
|---|---|---|
| `special` | χ² quantile (critical values for Eq. 16) | checked against SciPy |
| `topdown` | pooled s (Eq. 1–2), s from duplicates and mean ranges, u(Rw) from control limits, s of means (Eq. 5–7), precision models (App. A), u(bias) from CRM/PT/recovery, recovery from RMs and spikes (Eq. 8–12), significance (Eq. 13), equivalence and χ² homogeneity (Eq. 15–16), uncorrected-recovery allowance (Eq. 17–18), acceptance limits and compatibility (B1), combination with contributions (Eq. 19–24) | Nordtest TR 537; MUPR 2026 |
| `report` | significant-figure and decimal-place rounding, three rules, value/uncertainty formatting | GUM 7.2.6; MUPR §12 |

### Findings

**F5. Nordtest TR 537 §6.1 (one CRM): arithmetic slip.** u(C_ref) is
printed as 0.25/11.5 × 100 = 2.16 %; the quotient is 2.17 %. The printed
u(bias) = 4.1 % follows from 2.16 %; with 2.17 % it is 4.15 % (4.2 % to two
figures).

**F6. Nordtest §6.2 (PT).** The mean of the six listed u(C_ref,i) is first
printed as 2.7 % and then used as 2.6 %; the mean of the listed values is
2.60 %. The final u(bias) = 5.3 % is consistent with 2.6 %.

**F7. Nordtest Appendix 5.** 46 duplicate pairs are listed below 30 µg/L
while §5.3 states n = 47; the pooled s = 0.44 µg/L is nonetheless reproduced
(0.441). Above 30 µg/L the 26 pairs reproduce 3.82 % (printed 3.8 %).
Oxygen (Appendix 6, 51 pairs): 0.0252 mg/L reproduced; BOD (Appendix 7):
214.75 mg/L, s = 5.58 mg/L, 2.60 % reproduced.

**F8. Nordtest §8.** BOD Example B: RMS_bias = 3.76 % is obtained from the
biases rounded to one decimal; from the raw PT values it is 3.77 %. PCB
Example C uses u(C_ref) = 7/152 = 4.6 % (u(bias) 7.22 %), whereas the summary
table prints 4.7 % and 7.29 % — internally consistent but not with the
example.

**F9. MUPR Example B1: intermediate rounding.** The guide rounds
R̄ = 0.389/0.400 = 0.9725 to 0.972 before using it, so the test statistic of
Eq. (B1.3) is printed as 0.982 (0.963 unrounded) and u(R) for one test as
0.0848 (0.0849). Conclusions are unaffected. The 99 % duplicate-range factor
is printed as 3.69, whereas z₀.₉₉₅·√2 = 3.64 — **to verify** against the
source the guide relies on (e.g. ISO 5725-6 critical range factors).

**F10. EURACHEM CG4 Example A2.** The guide rounds the balance linearity
0.15/√3 = 0.087 mg to 0.09 mg, giving u(m) = 0.13 mg instead of 0.12 mg, and
u(V_T) = 0.013 mL instead of 0.0137 mL; u_c becomes 0.000099 instead of
0.000101 mol/L, with the same reported result (0.1021 ± 0.0002) mol/L.
Table A2.4 (effect of the distribution chosen for the burette calibration)
could not be reproduced under any of three readings tried (u(V) from
calibration and temperature; the tabulated u(V) column; with volume
repeatability added). Its u(V) column appears shifted by one row relative to
the text (the triangular value 0.013 mL appears in the *Normal* row). **To
check against the printed edition / errata before citing.**

**F11. Guidance documents round at intermediate steps.** F1, F5–F10 show a
recurring pattern: published worked examples round intermediate values, so
exact recomputation differs in the last printed digit, and occasionally
(F5, F10) arithmetic or tabulation slips occur. For software validation this
means (a) tolerances must be justified case by case and (b) a validation
suite that recomputes from raw data adds value beyond reproducing printed
numbers. This is a candidate contribution for the article (method section
"validation against guidance documents") and should be reported neutrally,
with the corrected values, and ideally communicated to the document owners.

### Open questions (new)

- **Q6.** Should results be corrected for recovery by default when Eq. (13)
  indicates a significant deviation? MUPR leaves this to the documented
  procedure; the UI must ask, not decide.
- **Q7.** Top-down budgets currently combine by root sum of squares only.
  Linking them to the general GUM/MCM model (precision and recovery as
  multiplicative factors f ~ N(1, u′)) would allow MCM validation of top-down
  budgets — design decision pending.
- **Q8.** Permission to reproduce raw data tables from Nordtest/Eurachem in
  the program's example library (copyright of both documents is held by the
  authors).

### Next steps

1. EURACHEM A3–A7 (A4–A6 contain in-house validation / empirical-method data
   relevant to the top-down workflow).
2. MUPR examples B2–B6 (precision modelling over the range, heterogeneity,
   matrix-dependent recovery).
3. Project file format (JSON), CLI and report generation.
4. Flutter UI.

---

## 2026-10-25 (session 3) — EURACHEM A3–A7, MUPR B2–B6, EA-4/02 S2–S13

### Decisions

**D10. Division of labour on sources.** Paywalled or unavailable documents
are listed in `documents-needed.md`; the author obtains them (UME library /
TSE). Freely available documents are downloaded directly: JCGM 102, 104,
106, 200, GUM-6, EA-4/02 M:2022, NIST TN 1900 and the Suncal paper
(Delker, SAND2021-8022J) were obtained on 2026-10-25; of these EA-4/02 has
been read in full so far.

**D11. Analytic sensitivities, not Kragten differences.** The engine uses
exact derivatives. Where a guide uses Kragten's spreadsheet (one-sided
finite differences), tests check both the guide's numbers (with a stated
tolerance) and the exact value. Offering a Kragten view for comparability
with QUAM is a possible UI feature (Q9).

### Implemented

| Module | Content | Source |
|---|---|---|
| `calibration` | OLS/WLS straight line, parameter covariance, inverse prediction and its uncertainty | QUAM 2012 App. E.4 |
| `topdown` | normalised-difference precision, binomial inhomogeneity model, s(R) of recoveries, pairwise recovery statistic, allowance for accepted recovery intervals, target uncertainty from class width | QUAM A4; MUPR §8.2.7, B5, B6, App. C, B4.4 |
| `special` | coverage factor for dominant trapezoidal/rectangular distributions | EA-4/02 S9.14, S10.13 |

### Findings

**F12. EURACHEM A3.** The summary Table A3.1 states u_c = 0.00016 mol/L,
but its own inputs give 0.00019; 0.00016 is the triple-determination result
(Table A3.4); the detailed single-run value is 0.00018. u(V_HCl) contains an
unexplained 0.0037 mL term; with unrounded components it is 0.0115 mL
(0.011 printed). Typos: M = 204.2236 in the 25 °C formula, "0.12 mL" for
0.012 mL and "2 × 0.87²" for 0.087² in the replicated section; Table A3.4
uses u(m) = 0.00013 g while the text gives 0.12 mg.

**F13. EURACHEM A4.** Table A4.2 has errors in derived columns (mean 0.75
for 0.075, difference −0.10 for −0.01, mean 0.10 for 0.01); recomputed from
D1/D2 the statistic 0.382 is reproduced. t_crit is quoted as 2.021 (t(40))
for 41 degrees of freedom (2.0195). "0.373/1.1111" is printed for
0.377/1.1111. With 27 % relative uncertainties, Kragten's one-sided
difference for Rec (−0.0507) differs from the derivative (−0.0531).

**F14. EURACHEM A5.** The calibration line (b₁, b₀, their s, r, S, S_xx)
and u(c₀) = 0.018 mg/L are reproduced from the raw absorbances. The area
uncertainty components 0.042 and 0.146 dm² combine to 0.152 dm², but
0.19 dm² is printed and used (u_c 0.00147 vs 0.00144 mg/dm²; reported
result unchanged). The area formula shows d = 2.77 dm for the measured
2.70 dm, and Table A5.4 cells C2/C3 show 10.01 and 0.27 for a_V.
*Update 2026-11-08 (review item 6):* all of F14 is corrected in QUAM_ERRATA_v2 (Eurachem, 21 January 2019, pp.
72–80, amended Table A5.1): u(a_V) 0.15 dm², d = 2.70 dm, Table A5.4 column E. It is a known erratum, class e,
not a finding of this work. Likewise the first part of F10 (u(m_KHP) 0.12 mg, errata p. 46) and the extra term in
u(V_HCl) of F12 (errata p. 55, "the rounded result of the calculation is unaffected"); their remaining parts
(Table A2.4; Table A3.1 mixing single-run inputs with the triplicate u_c) are not in the errata.

**F15. EURACHEM A6.** Table A6.5 prints U = 0.12 % m/m at 10 % fibre; it is
1.2 % m/m (the 12 % column is right).

**F16. EURACHEM A7 (double IDMS).** Fully reproduced from Tables A7.3–A7.8:
c_z, M(Pb), c_x = 0.053738 µmol/g, u_c = 0.00018 (0.00041 without the √8
division), ΣK_bias = 37.6 % of the variance. No discrepancy found.

**F17. MUPR B2–B6, Appendix C.** All examples reproduced from the raw tables
(B2.1, B2.3, B6.1, B6.2, all 22 rows of B6.3). Minor points: values computed
from rounded intermediates (B2 s′_I(2), B5 statistic 1.554, B6 R̿); B3
regression intercept 0.02324 printed 0.0233; B6 χ² = 8.80 is computed
about the unweighted mean, whereas Eq. (16) prescribes the weighted mean
(8.70; same conclusion); Eq. (B6.8) omits the 1/R̿ factor on the absolute
precision term of the recovery-corrected result; Example C1 uses √3 ≈ 1.73
(u_a 8.1 % instead of 8.05 %).

**F18. EA-4/02 M:2022.** All twelve examples reproduced; Table E.1 agrees
with t₉₅.₄₅(ν) for all 26 entries. Printed inconsistencies: S2 total
combines rounded contributions (29.2 vs 29.26 mg); S5 δt contribution
24.5 µV vs 0.641 × 38.46 = 24.65 µV (the printed total uses 24.65) and the
δt estimate is −0.5 °C, not +0.5 °C; S6 heading says 19 GHz, text and result
18 GHz; S7 δL_ib contribution printed 0.0019 dB for u = 0.0003 dB, and the
printed total 0.0223 dB includes it (0.0222 dB without); S11 k = 1.81 vs
1.80 from Eq. (S10.9); S13 mean Δl 49.999 54 vs 49.999 55 mm in the budget,
s = 0.33 µm vs "0.18 µm" in the text, √(0.15² + 0.25²) = 0.29 vs 0.30 µm,
δl_P sign, and U = 0.82 µm reported as 0.9 µm (round-up). None of these
changes a reported result materially.

**F19. Second-order GUM terms for products.** EA-4/02 S4 and S13 need the
variance of products whose factors have zero expectation; the GUM 5.1.2-note
terms implemented in `gum` give these variances exactly (they are exact for
products of independent quantities). First-order LPU silently gives zero for
such terms — the UI should warn when a sensitivity coefficient is zero but
the input has non-zero uncertainty (Q10).

**F20. Overall picture (candidate result for the article).** About 45
worked examples from seven guidance documents (GUM, JCGM 101, EURACHEM
QUAM, Nordtest TR 537, Eurachem MUPR, EA-4/02) have now been recomputed,
from raw data wherever given. Every reported *result* was reproduced, but
roughly half of the examples contain at least one printed inconsistency
(intermediate rounding, transcription slips, or a value inconsistent with
the stated inputs). Only two affect a printed final value beyond rounding
(Nordtest §6.1: 4.1 → 4.2 %; EURACHEM A5: u(a_V) 0.19 → 0.15 dm²; see also F21, EA-4/02 S13). This
supports the argument that validation of uncertainty software should
recompute examples from their inputs, with documented tolerances, rather
than match printed numbers.

### Open questions (new)

- **Q9.** *(closed 2026-10-26, D24)* Offer a Kragten (one-sided difference) view next to the exact
  sensitivities, for comparability with QUAM-style spreadsheets?
- **Q10.** *(closed 2026-10-26, D23)* Warn when a first-order sensitivity vanishes at the estimate but
  the model is non-linear in that input (S4, S13, JCGM 101 9.4).
- **Q11.** Report discrepancies F5, F10, F12–F15, F18 to the document owners
  (Nordtest, Eurachem, EA)? Decision for the author. *(closed 2026-10-25, D12)*

### Next steps

1. Project file format (JSON) and CLI, so every example can be stored and
   reported reproducibly.
2. Report generation (budget table, contributions, citation footer).
3. NIST TN 1900 examples (downloaded) and remaining JCGM 102 multivariate
   cases.
4. Flutter UI.

---

## 2026-10-25 (session 3, addendum) — Reporting of discrepancies

**D12. Discrepancies are reported in the article, not to the document
owners beforehand (author's decision, closes Q11).** The article documents
the recomputation of the guidance examples and the corrected values; the
owners can revise their guides after publication. Conditions adopted:

1. Classify every finding as (a) intermediate rounding (legitimate
   practice), (b) typographical/transcription slip without effect on the
   result, or (c) inconsistency affecting a printed result (currently
   Nordtest §6.1 and EURACHEM A5). Only (c) is called an error.
2. Before submission, check the current editions and any errata
   (documents-needed.md §D); drop or annotate findings already corrected.
3. Report each finding with document edition, page/table, printed value,
   corrected value and the test that reproduces it; neutral wording.
4. Frame the contribution as a validation methodology (recompute from
   inputs with documented tolerances), not as criticism of the guides.
5. A courtesy notice to the owners before submission remains optional;
   default is none.

---

## 2026-10-25 (session 4) — Project files, reports, CLI, example library

**D13. Project file format.** Projects are JSON documents
(`"format": "uncertainty-calculations/project"`, `"version": 1`) read with
`deny_unknown_fields`, so a misspelt key is an error rather than a silently
ignored setting. A file holds bilingual metadata (title, description,
step-by-step explanation, notes, sources), the model, analysis options,
reporting rule and — optionally — reference values with tolerances. The
format lives in a separate crate (`project`, serde) so that the
computation core keeps no dependencies. Distributions accept the forms in
which information is found in certificates and guides (limits or
value ± half-width; u or U with k; raw observations → Type A, JCGM 101
6.4.9).

**D14. Reports.** Markdown and self-contained HTML (inline SVG, no external
resources, light/dark) in English or Turkish; Turkish uses the decimal
comma and the prefixed percent sign (%95), following TDK usage. Every
report states the methods, sources, the MCM seed and number of trials
(reproducibility), the JCGM 101 clause 8 validation, and the citation
required by ADDITIONAL-TERMS.md. The MCM coverage probability defaults to
that of the GUM result (k = 2 → 95.45 %), so the validation compares like
with like.

**D15. Reference values in the example library.** A library file states a
published value only where the document reproduces it from its own inputs
(within its printed rounding); otherwise the value is recomputed (analytic
solution or independent high-precision MC, `validation/`) and the
discrepancy is recorded in `notes`. An engine's own Monte Carlo output is
never used as its own reference. MC tolerances ≈ 5σ of the measured
dispersion (unchanged from D9). `cargo test` runs the whole library
(`project/tests/library.rs`); 38 projects, all passing.

**F21. EA-4/02 S13 — printed diameter not reproducible from the data
(class c).** The budget (S13.10) uses Δl = 49.999 55 mm although the mean
of the five observations is 49.999 536 mm, and the coaxiality correction
+0.000 004 mm although Eq. (S13.5) gives −0.0037 µm. It obtains
d_X = 90.000 25 mm, reported as (90.000 3 ± 0.000 9) mm. From the data,
d_X = 90.000 232 mm → (90.000 2 ± 0.000 9) mm. The change (0.1 µm) is far
inside U but alters the printed value; F20 now lists three class (c)
findings (Nordtest §6.1, EURACHEM A5, EA-4/02 S13). Also: u(Δl) is printed
0.30 µm, √(0.15² + 0.25²) = 0.29 µm, which gives u_c = 0.404 instead of
0.411 µm (U still reported 0.9 µm with round-up).

**F22. EA-4/02 S12 — s rounded before use (class a).** s of the three
relative errors is 0.00104 (printed 0.001); u = s/√3 = 0.60 × 10⁻³ is used,
consistent with u_c = 0.91 × 10⁻³ and ν_eff = 10. Computing from the
printed s = 0.001 gives 0.89 × 10⁻³ and ν_eff = 11.5 (→ 11), k = 2.25.

**F23. JCGM 101 9.2.3 — validation on the threshold.** For four rectangular
inputs the exact endpoint difference (0.039) lies just below δ = 0.05;
JCGM 101 reports the GUM result validated in one adaptive run and not in
the other (9.2.3.4). With an analytic reference the correct verdict is
"validated". This illustrates that the clause 8 verdict is itself a random
quantity near the threshold — a point worth making in the article
(possible recommendation: report d_low, d_high with their MC standard
deviations).

**F24. QUAM A1 with the volume sub-model (class a).** u(V) = 0.066 mL is
rounded to 0.07 mL and u_c = 0.86 to 0.9 mg/L before k is applied, so the
printed U is 1.8 mg/L; unrounded U = 1.7 mg/L.

### Open questions (new)

- **Q12.** Should `expected.reference` (and source titles) be bilingual
  `Text` like the rest of the metadata? Currently English only.
- **Q13.** Top-down evaluations (Nordtest, MUPR) are not yet expressible
  as project files; design a `topdown` project type with raw validation
  data so that those examples join the library.

### Next steps

1. Top-down project type (Q13) and the Nordtest/MUPR examples in the
   library; NIST TN 1900 examples.
2. Flutter UI on top of the project format (the JSON file is the UI's
   document model).
3. Bilingual user guide generated from the library explanations.

---

## 2026-10-25 (session 5) — Bilingual reference texts; top-down projects from raw data

Author's decisions on Q12 and Q13: reference texts are bilingual; top-down
projects accept raw validation data directly.

**D16. Bilingual text everywhere (closes Q12).** Every `Text` field — now
including `expected.reference` — is written `{"en": …, "tr": …}`; a plain
string is accepted and read as English only, so hand-written files stay
short. The library test requires a Turkish title and reference text in every
library file.

**D17. Top-down project type (closes Q13).** A project contains either a
`model` or a `topdown` section (checked when the file is read). The top-down
section lists the budget components:

* `precision` — from a control-chart `series`, pooled `groups` (raw values or
  s with n), duplicate `pairs` (Nordtest pooled formula, EURACHEM normalised
  differences, MUPR mean range / 1.128; optional selection by pair mean),
  `control_limits` (L/k) or a `given` value; optionally the precision of a
  mean of n results on p days (MUPR Eq. 5) and conversion between absolute
  and relative (at a value or at the data mean);
* `bias` — CRMs, proficiency-test rounds (u(C_ref) = s_R/√n_Lab) or recovery
  experiments; single-CRM formula √(b² + s²/n + u²(C_ref)) when one CRM with
  measured results is given, otherwise √(RMS_bias² + ū²(C_ref));
* `recovery` — reference-material, spiked-sample and recovery-list tests
  (MUPR Eq. 8–12), optional s(R), the significance test (Eq. 13) with a
  documented default for ν, correction rule, and the χ² equivalence test with
  the weighted mean of Eq. (16);
* `components` — further standard uncertainties or rectangular/triangular
  limits, with multiplicity (e.g. a stock solution used twice).

Any component can be restricted to a concentration range [min, max), which
expresses the two-interval precision models of Nordtest and MUPR Appendix A.
The budget is evaluated at the listed `levels`; without levels every
component must be relative and a relative uncertainty is reported.
**Convention:** relative quantities are entered and reported in per cent, in
fields whose names end in `_percent`; all other values are in the unit of the
measurand (QUAM A6 shows why: its values are in % m/m, an absolute unit).

**D18. Recovery-corrected results.** When results are corrected (y = x/R̄),
absolute components are divided by R̄ and relative components are
unchanged: u(y)² = Σ(uᵢ/R̄)² + y²Σu′ᵢ². This is the correct propagation for
y = x/R̄ (cf. finding on MUPR Eq. B6.8, where 1/R̄ is missing on the
precision term); for all-relative budgets it coincides with the guide.

**D19. Rounding to decimal places.** `reporting.decimal_places` rounds U to
a fixed decimal place instead of to significant digits; with
`"rounding": "up"` and 0 decimal places it reproduces Nordtest's "round up
to a whole per cent" (6.4 → 7, 10.4 → 11, 9.7 → 10, 21.5 → 22, 22.8 → 23).

**F25. Nordtest TR 537 §8.2 Example A — n (class b).** s_bias is stated with
n = 19, but Appendix 7 lists 18 duplicate control results; u(bias) is
4.5 % either way.

**F26. Rounded intermediates in MUPR B1 and B5 (class a).** B1 computes U at
50 mg/L with u′(R̄) rounded to 0.0285 (9.26 mg/L; unrounded 9.27 mg/L); B5
uses t₀.₉₇₅(2) rounded to 4.30 (U = 0.395 w; 0.3955 w with 4.303). The
library tolerances are widened accordingly, with the reason in the file.

**Library.** 21 top-down projects added (Nordtest 11, MUPR 8, QUAM 2), all
from raw data where the documents give them; 59 projects in total, all
passing (`cargo test`, `uncertainty check library`). The previously recorded
findings — Nordtest F5 (§6.1), §6.2 mean u(C_ref) 2.7 vs 2.6 %, Example C
summary table, the MUPR B1 statistic (0.982 vs 0.963), B6 χ² (8.80 vs 8.70)
and Eq. (B6.8), QUAM A4 and A6 table errors — are attached to the
respective files as notes.

### Open questions (new)

- **Q14.** MUPR B3 uses a linear precision model s(c) = a + b·c fitted to
  (c, s) pairs; add a `linear` precision model (fit from raw pairs) or keep
  the two-interval and continuous models only?
- **Q15.** *(closed 2026-10-26, D32)* ISO 21748 / ISO 5725 reproducibility-based budgets (s_R with
  bias and additional terms) fit the top-down type already; validate against
  the standards' examples when the documents are available.

### Next steps

1. Bilingual user guide generated from the library explanations (TR/EN).
2. Flutter UI using the project file as the document model.
3. NIST TN 1900 examples; ISO-based parts when the standards arrive.

---

## 2026-10-26 (session 6) — Level-dependent precision models; user guide

**D20. Linear and continuous precision models (closes Q14, author's
decision).** Two precision data types give an absolute standard deviation
that depends on the level: `linear`, s(c) = a + b·c, stated or fitted by
least squares to raw (c, s) points (MUPR Example B3), optionally for a
diluted test solution, s(c) = F·(a + b·c/F); and `continuous`,
s(c) = √(s₀² + (c·s′₁)²) (MUPR Eq. A.1). They are evaluated at each level
and divided by R̄ for recovery-corrected results (D18). The library gains
MUPR B3 from the raw points of Table B3.1 (U = 7.27 mg/L; printed 7.28 with
the intercept rounded to 0.0233).

**D21. User guide (docs/guide, EN and TR).** Eight hand-written chapters per
language — introduction, getting started, GUM framework, Monte Carlo method,
top-down evaluation, reporting, project-file reference, English–Turkish
glossary — and a ninth, *Worked examples*, generated from the library by
`uncertainty catalogue` (results recomputed without Monte Carlo so that the
text is identical on every platform). A test fails if the generated chapter
is out of date, so the guide cannot drift from the program. Every statement
about the program in the guide was checked against the code (supported
functions, defaults, distribution formulas, the behaviour of `"gum": null`).
The method chapters cite clause numbers of the reference documents, so they
double as a compact guide to uncertainty evaluation; they will be the basis
of the in-app help of the graphical interface. The Turkish terminology
(glossary) remains to be confirmed against UME/TSE usage
(documents-needed.md §E).

**D22. Graphical interface architecture.** Flutter (stable 3.47.8) for
desktop and mobile, on top of the Rust engine through a C interface
(`ffi` crate, JSON in / JSON out: `uc_evaluate`, `uc_validate`,
`uc_template`, `uc_version`, `uc_free`; panics are caught and returned as
errors). Reasons: (1) every number shown in the interface comes from the
same validated code as the command-line tool and the reports — the
interface never re-implements a formula (even the reported statement and
its rounding are returned by the engine); (2) the project file is the
interface's document model, so anything the interface can do can be saved,
reviewed and checked with `uncertainty check`; (3) the interface stays thin
and testable. Calculations run on a background isolate. The 60 library
projects are bundled (`app/assets/library.json`, kept in sync by a test).
Top-down data are entered directly — control-chart series, duplicate pairs
and precision-model points as pasted columns (decimal comma accepted) —
while bias, recovery and further components are edited as JSON entries for
now. Verified: `flutter analyze`, 4 Flutter tests (formatting, engine
binding, an end-to-end test that opens a library example, calculates it
and checks the reported result), Linux release build run under Xvfb.
Windows has a build rule but is untested; macOS, Android and iOS packaging
are documented as next steps.

**D23. Zero-sensitivity warning (closes Q10).** GUM warnings are now
structured (`GumWarning`) and localised in reports and in the interface.
When an input with non-zero uncertainty has a zero first-order contribution,
the engine evaluates the second-order terms of the GUM 5.1.2 note that
involve it and, if they exceed 1 % of the variance, warns with the share the
first-order evaluation misses (GUM H.1: α_s, θ̄, Δ, 12 % — exactly
(11.7² + 1.7²)/(31.7² + 11.7² + 1.7²); JCGM 101 9.3 mass; EA-4/02 S4, S13).
Inputs on which the model does not depend at all raise no warning.

**D24. Kragten view (closes Q9).** `"gum": {"kragten": true}` adds Kragten's
finite-difference contributions Δᵢ = f(xᵢ + uᵢ) − f(x) and u_c = √ΣΔᵢ²
(with correlations) to the budget, for comparison with spreadsheet
evaluations; the exact symbolic result remains the GUM result.

**F27. The QUAM spreadsheet values are Kragten values (class a,
explanatory).** With the Kragten view the program reproduces the printed
spreadsheet results of QUAM A1 (0.8633 mg/L), A2 (0.000099 mol/L and all five
contributions), A3 (√3.34 × 10⁻⁸ mol/L), A4 (0.377; contribution of Rec
−0.0507) and A5 (0.001465 mg/dm²; a_V −0.000483) to all printed digits. The
small differences against the exact first-order law of propagation noted
earlier (e.g. A1 0.8638, A4 0.3771, A5 0.001470) are therefore entirely due to
the finite-difference approximation, not to errors. For the article: a
validation that compares software with spreadsheet-based examples must state
which method the reference used; the library now checks both. Large relative
uncertainties (A4: 27 %) make the difference visible in the third digit.

**Estimates in reports** are now shown with enough significant digits to
resolve two digits of their standard uncertainty (e.g. 50 000 838 nm instead
of 5.00008 × 10⁷ nm).

---

## 2026-10-26 (session 7) — NIST TN 1900 examples

**D25. NIST Technical Note 1900 in the library.** TN 1900 (Possolo 2015) is
the third independent family of worked examples after the JCGM/EA documents
and the Eurachem guides, and the only one that systematically states its
input distributions for the Monte Carlo method. Eleven projects reproduce
the examples whose measurand is given by a measurement equation with scalar
inputs: E1 weighing, E2 surface temperature (Type A, ν = 21), E3
falling-ball viscometer, E4 Pitot tube, E8 molecular weight of CO₂, E9
cadmium standard (QUAM A1 with rectangular P and triangular V), E11
microwave step attenuator (EA-4/02 S7 with U-shaped inputs) and E13
thermal expansion coefficient with Gaussian and with t₃ inputs at 95 % and
99 %. Not included: E5 (needs truncated Gaussian inputs), and the
observation-equation examples that require regression, random-effects
meta-analysis, Bayesian or bootstrap methods (E6, E7, E10, E12, E14–E35);
they are candidates for later modules. A new field, *physical properties*,
holds E3 and E13. `tools/library_index.py` now regenerates the tables of
`library/README.md` from the project files.

Reference values are the printed TN 1900 values with a tolerance of half a
unit of the last printed digit plus the Monte Carlo dispersion; where a
printed value is not reproducible from the printed inputs the project uses
the recomputed value and explains the difference in its notes (F28–F30).
For E8 the exact interval end points of the trapezoidal output distribution
are used (44.008045, 44.010755; TN 1900 prints [44.0080, 44.0108]).

**D26. Projects without a GUM evaluation in the interface.** The settings
tab of the interface had silently re-created `"gum": {}` in projects that set
`"gum": null`; it now has a switch for the GUM framework like the one for the
Monte Carlo method, and the catalogue marks such projects as "Monte Carlo
method only". A widget test opens TN 1900 E11, checks that the switch is
off, runs it and checks that only the Monte Carlo result is shown. The
test also exposed an overflow of the drop-down fields of the settings tab
on narrow widths (fixed with `isExpanded`).

### Findings

**F28. TN 1900 E4 (Pitot tube) — results inconsistent with the stated
equation by a factor √2 (class c).** TN 1900 states v = √(2ΔR_sT/p) with
Δ = 1.993 kPa, p = 101.4 kPa, T = 292.8 K, R_s = 287.058 J kg⁻¹ K⁻¹ and prints
v = 40.64 m/s, u(v) = 0.25 m/s, intervals [40.15, 41.14] and [40.17, 41.13]
m/s. The stated equation and inputs give v = 57.48 m/s and u(v) = 0.348 m/s;
the printed values are exactly these divided by √2 (40.645, 0.2461), i.e.
the result of √(ΔR_sT/p). The relative uncertainty (0.61 %) is unaffected.
The project uses the stated equation and checks the printed values × √2.
To check before submission: whether the original example of Kline and
McClintock (1953) defines Δ differently (e.g. as a head in other units), and
any TN 1900 errata.

**F29. TN 1900 E3 (falling-ball viscometer) — "conventional formula" value
not that of GUM eq. (10) (class c, to be confirmed).** TN 1900 states that
Gauss's formula as implemented in the NIST Uncertainty Machine gives
u(μ_M) = 1.11 mPa s, "identical" to the Monte Carlo value. The first-order
law of propagation applied to the stated model and inputs gives 1.027 mPa s
(the t_C and t_M terms alone give 5.687 × √(0.15² + 0.10²) = 1.026 mPa s);
with the second-order terms of GUM 5.1.2 the program gives 1.10 mPa s. The
printed Monte Carlo results (mean 5.82 mPa s, u = 1.11 mPa s, 95 % interval
[4.05, 8.39] mPa s) are reproduced. To check: how the NUM evaluates its
"Gauss" result (possibly not at the estimates, or with a different
derivative approximation) — the point matters for the article because it
concerns what a "GUM result" is in software comparisons.

**F30. TN 1900 E9 — "standard deviation 0.7 mL" for V (class b).** The
triangular distribution of V is described with standard deviation 0.7 mL;
the example's own u(V) = 0.07 mL and the printed interval [1001.0, 1004.4]
mg/L are only consistent with 0.07 mL (QUAM A1). With the stated inputs the
GUM result is not validated for two significant digits of u (end-point
differences 0.026 and 0.022 mg/L against δ = 0.005 mg/L): the rectangular
and triangular inputs shorten the tails slightly. TN 1900's statement that
the results "are still the same" holds to the digits it prints.

**F31. Two conventions for t-distributed inputs (methodological, for the
article).** For an input estimated by the mean of n observations, JCGM 101
6.4.9 assigns t_{n−1}(x̄, s²/n), whose standard deviation is
(s/√n)·√((n−1)/(n−3)) — √3 × s/√n for n = 4. TN 1900 (E11, E13) instead
rescales the t distribution so that its standard deviation equals s/√n. The
two conventions give different Monte Carlo results for the same data (E11:
standard deviation of L_S 0.0091 dB vs 0.0158 dB). Because the GUM
standard uncertainty of a `t` input in this program is its scale (JCGM 101
convention), the TN 1900 projects with rescaled t inputs run the Monte Carlo
method only. A comparison of software packages for Type A inputs must state
which convention each uses.

**F32. TN 1900 E8 — u from rounded components (class a).** TN 1900 prints
u(M_r(CO₂)) = 0.000721 from the rounded components 0.0006 and 0.0002; the
unrounded components (0.000577, 0.000214) give 0.000718. Both round to the
printed 0.0007. The Gaussian interval ±1.96u = ±0.00141 is wider than the
exact trapezoidal interval ±0.00136, so the GUM result is not validated
(n_dig = 2) — a compact example of a linear model with only rectangular
inputs where the Gaussian approximation is conservative.

**D27. Android and Windows packaging.** Android: a Gradle task
(`buildEngine`, run before every build) cross-compiles the engine with cargo
and the NDK's clang (API level = minSdk 24) for arm64-v8a, armeabi-v7a and
x86_64 and packages it as `jniLibs`; the release APK was built in this
environment (NDK 28.2, 57 MB) and contains the engine for the three ABIs,
16 KB-aligned and linked only against the Android system libraries. It has
not yet been run on a device or emulator (no hardware virtualisation here).
Because Android and iOS have no save dialog, projects are saved in the
application's documents folder there, while reports and "Save as" go to the
system share sheet (`share_plus`). Windows: the CMake rule builds
`uncertainty_ffi.dll` with cargo; the engine type-checks for Windows, and the
new *Package* workflow (`windows-latest`) runs the widget tests against the
DLL and builds the Windows zip, together with the Linux bundle and the APK.
The APK is signed with the debug key until a release key exists.
First run of the workflow: all three jobs succeeded; on Windows the six
widget tests (including the end-to-end calculation of a library example and
the Monte-Carlo-only project) pass against the MSVC-built DLL, and the zip
contains `uncertainty_app.exe`, `uncertainty_ffi.dll` and the bundled
library.

### Next steps

- Run the APK on a device; release signing key; macOS and iOS packaging.
- Observation-equation examples of TN 1900 (regression, random effects) as
  a later module; E5 after truncated distributions are supported.
- Errata check of TN 1900 before submission (F28–F30).

---

## 2026-10-26 (session 8) — Documents supplied by the author; NIST Uncertainty Machine manual

**D28. Documents received.** The author supplied 13 documents (licensed
copies of standards are used locally only and are not stored in the
repository): ISO 21748:2017, ISO 5725-3:2023, ISO 13528:2022,
ISO 6143:2025 (BS EN), TS EN ISO/IEC 17025:2017, the NIST Uncertainty
Machine user's manual v1.4 (2020), Wichmann & Hill (2006), Marsaglia &
Tsang (2000), Magnusson & Ellison (2008), Palma et al. (2019), Mateos et
al. (2020), Zeier et al. (2012) and Kallner (2002, eJIFCC 13). The list of
documents still missing is in `documents-needed.md`.

**D29. Random number generators checked against the primary sources.** The
enhanced Wichmann–Hill generator in `core/src/rng.rs` agrees with §3 of
Wichmann & Hill (2006) in the multipliers, moduli and both the 64-bit and
the 32-bit (Schrage) forms; a new test checks the inverses of the
multipliers and the factorisation of the period (≈ 2.66 × 10³⁶) printed in
§4. The gamma generator agrees with the procedure of Marsaglia & Tsang
(2000, §5) including the squeeze 1 − 0.0331x⁴ and the boost
γ_a = γ_{a+1}U^{1/a} for a < 1. Two remarks for the article: (i) the paper
notes that the generator can return 0.0 in floating point; the program
rejects 0 (JCGM 101 C.3.3 requires values in (0, 1) for Box–Muller); (ii)
seeds are derived from one 64-bit seed by SplitMix64, whereas Wichmann &
Hill recommend fixing three seeds and numbering the fourth for parallel
streams — equivalent for single-stream use, to be documented.

**D30. Examples of the NIST Uncertainty Machine manual in the library.**
Seven projects: §3 ratio y = ab/c, §8 end gauge with Gaussian inputs, §10
resistance (GUM H.2 with the rounded values), §11 Stefan–Boltzmann
constant, and GUM H.2 R, X, Z from the unrounded data; §7 and §9 are TN 1900
E13 and E3, already in the library. §12 (complex-valued output) and §13
(implicit model, resampled input) need features not yet available
(multivariate outputs, implicit equations, sample inputs) and are noted for
JCGM 102 work. 78 projects in total.

### Findings

**F29 resolved (class c).** The NIST Uncertainty Machine's own output for
the viscosity example (manual Figure 5) gives u(y) = 1 mPa s for Gauss's
formula, consistent with the first-order value 1.027 mPa s; the 1.11 mPa s
stated in the text of TN 1900 E3 and of the manual §9 is the Monte Carlo
standard deviation (printed as 1.1 in the same figure). The statement that
both methods give the same u is therefore incorrect.

**F33. NUM manual §3 — text inconsistent with its figure (class c).** The
text says the GUM method gives y = 32.2 and u(y) = 12.5 for y = ab/c; the
output in Figure 1 gives y = 28.8 and u(y) = 8.7 for Gauss's formula, which
the program reproduces (32.2 and 13 are the Monte Carlo mean and standard
deviation). The value 12.5 matches neither method.

**F34. GUM H.2 — sensitivity of u_c(R) to the rounding of r (class a,
methodological).** With the two-digit correlation coefficients and standard
uncertainties printed in GUM Table H.2, the law of propagation gives
u_c(R) = 0.0700 Ω (as does the NIST Uncertainty Machine, 0.0699 Ω); from the
five raw sets of Table H.2 it gives 0.0711 Ω, the GUM's 0.071 Ω. The
covariance terms cancel about 70 % of the variance of R, so rounding r to
two digits changes u_c(R) by 1.5 %. For the article: an example of why
software validation should start from raw data where they are available,
and why rounded published correlations can make a reference example fail.
X and Z change by less than 0.1 % (GUM prints u_c(X) = 0.295 Ω; approach 1
gives 0.29558, approach 2 0.29549).

**F35. NUM convention for t-distributed inputs.** The manual (§7) assigns
Student t₃ inputs "with standard deviations" u, i.e. the rescaled
convention of TN 1900 (F31), not JCGM 101 6.4.9. Its results for the thermal
expansion coefficient (95 % interval (1.4, 2.05) × 10⁻⁵ K⁻¹) agree with the
library project `nist-tn1900-e13-thermal-expansion-student-95`.

**D31. Proficiency-testing projects (ISO 13528:2022).** A third project type,
`proficiency`, evaluates one round of a proficiency testing scheme: median,
MADe, nIQR, Algorithm A (C.3.1, with the stopping rule of the third
significant figure or full convergence) and Algorithm S (C.4); the assigned
value from Algorithm A, the median, the mean or a reference value, with
u(x_pt) = 1.25 s*/√p (Formula 6) and optional inhomogeneity, transport and
stability components (Formula 3); σ_pt from the results or given; the scores
D, D %, PA, z, z′, ζ and E_n with their signals; the screening of reported
uncertainties (9.8); and the homogeneity (B.3, with the expanded criterion
of B.2.3, F₁ and F_m computed exactly from χ² and F quantiles) and stability
(B.5) checks. Validation: Tables E.4 and E.5 (Algorithm A reproduced at every
one of the six iterations, including the limits x* ± δ), Table E.7 (all 126
scores of the 21 laboratories) and E.2 (homogeneity and stability); Table
B.1's F₁ and F₂ are reproduced from their definitions. Reports (EN/TR) with a
z-score chart and a homogeneity chart; the interface has a data editor in
which results are pasted from a spreadsheet, and a results view. Relevance:
TÜBİTAK UME organises proficiency tests and the same statistics are needed by
participants (ζ and E_n against their own uncertainty). 82 library projects.

**F36. ISO 13528 E.4 — uncertainty flags not reproducible from 9.8
(class b, to clarify).** Table E.6 flags the reported uncertainties a/b/c
"following criteria discussed in 9.8", but with u_min = u(x_pt) = 0.0041
mg/kg (9.8.3) L05 (u = 0.0035) and L09 (u = 0.0040) would be flagged b,
whereas the table flags them a. The printed flags imply a lower limit between
0.0018 and 0.0035 mg/kg (perhaps the characterisation uncertainty without the
inhomogeneity component) and an upper limit between 0.005 and 0.015 mg/kg
(consistent with 1.5σ_pt = 0.0099 mg/kg rather than with 1.5 s*). The scores
of Table E.7 are all reproduced; the flags are not checked.

**F37. Bimodal results and Algorithm A.** In ISO 13528 E.4 (two groups of
methods) Algorithm A converges in three iterations to the arithmetic mean
and 1.134 × the standard deviation: with a robust scale that grows at each
step no result remains outside x* ± 1.5s*. A robust average is therefore no
safeguard against a mixture of populations; ISO 13528 handles this case by a
reference value (as in E.4) or separate assigned values per method (9.2.2 c).
A note for the guide chapter and the article.

**D32. Precision from collaborative studies (closes Q15).** Two top-down
precision types: `reproducibility` (ISO 21748:2017) — √(s_L² + s²/n_r) with the
laboratory's verified repeatability s_l in place of s_r (7.3.2), n_r averaged
replicates (Table 1), the method-bias uncertainty of Formula (15) and the
bias-control check |Δ_l| < 2s_D of Formulae (4)–(5); and `staggered_nested`
(ISO 5725-3:2023, Annex C.1), whose ANOVA gives s_r, s_I(T) and s_R. The
library gains ISO 21748 C.1 (CO emissions), C.2 (meat content, as a GUM model
with relative error terms e_L, e_r, e_fat — the model of Formula (1) written
explicitly), C.3 (aerobic plate count, three foods) and C.4 (crude fibre), and
ISO 5725-3 J.1 (carbon in steel) and J.2 (vanadium, level 1). 90 projects.

**F38. ISO 21748 C.4.7 — "dividing … by 3" (class b).** The uncertainty of
drying to constant mass, 0.115 % for 0.002 g on 1 g, is said to be obtained by
dividing the maximum deviation by 3; it is 0.002/√3 (rectangular). With the
text's 3 it would be 0.067 %.

**F39. ISO 21748 C.3 — flour (class c).** Table C.4 prints u = 6.4 % and C.3.7
U = 12.8 % for flour; the table's own inputs (2.4, 5.0, 3.0 %) give 6.30 % (6.29 %
with the unrounded s_L) and U = 12.6 %. Shrimp (7.8 %) and vegetables (8.9 %)
are reproduced. The intervals of Table C.5 for flour follow from 12.8 %.

**F40. ISO 5725-3 J.2 — Table J.5 not reproducible at levels 3–5 (class c,
to verify against the printed standard; resolved in D41: the 2023 Table J.2
has transcription errors, and s_R at level 6 keeps a negative variance).** From the data of Table J.2 (as
extracted from the PDF) with the stated outlier exclusions, levels 1 and 2 of
Table J.5 are reproduced exactly (e.g. 0.381, 0.603, 0.801 × 10⁻³ %), and level 6
gives s_r = s_I(T) = 9.545 × 10⁻³ as printed but s_R = 16.33 instead of 15.962.
Levels 3, 4 and 5 differ in all three standard deviations (level 3: 0.652,
2.348, 2.777 against 1.739, 2.305, 2.650; level 5: lab 3's 0.599 % dominates
s_r). No exclusion of up to three laboratories and no permutation of the
columns reproduces them. Also, the column "Average (%)" of Table J.5 carries
a spurious "× 10⁻³". Before reporting, the extracted data should be compared
with the printed table.

## 2026-10-26 (session 9) — Calibration with uncertainties in both variables (ISO 6143:2025)

**D33. Generalized least squares with exact covariance propagation.** New
core module `gls` and project type `calibration`. The analysis function
x = G(y; b) — linear, quadratic, cubic, power b₀ + b₁y^(1+b₂) or exponential
b₀ + b₁e^(b₂y) (ISO 6143 Formulae 1–5) — is fitted by minimising
S = Σ[(G(ŷᵢ) − xᵢ)²/u²(xᵢ) + (ŷᵢ − yᵢ)²/u²(yᵢ)] over b and the adjusted
responses (A.3), with Levenberg–Marquardt from a weighted least-squares
start. ISO 6143 A.2 propagates the input uncertainties with derivatives
∂b/∂z obtained by numerical differentiation of the whole fit. A first
implementation that way gave covariances varying with the step (for the power function u(b₀, b₁)
changed by 6 % at h = 10⁻⁵u) because each refit stops at its own tolerance; the program therefore computes ∂θ/∂z = −H⁻¹ ∂(∇S)/∂z
at the minimum, θ = (b, ŷ), with the full Hessian H including the second
derivatives of G (implicit-function theorem). This is the exact limit of the
standard's procedure, needs no refits and no step, and handles covariances of
the contents (A.7). Validation: all printed results of Examples 1 and 2
(linear, quadratic, with covariances) to the printed digits; Example 3 power
function within 0.3 % in the covariances (B.1 itself says recalculation "can
exhibit slight deviations … in particular for the power function and the
exponential function"); ODRPACK's Gauss–Newton covariance differs by 0.9 %
for the power function, as expected for a non-zero residual. Reports (EN/TR)
give the weighted deviations, Γ, S_res against 2(n − N − 1), the comparison
of the candidate functions (6.2.2), the contents of samples with their
correlation matrix, the upper bound of 6.2.3, drift control (6.2.4) and the
check of Formula (13) for mismatching mixtures. Six library projects (96 in
total); an editor and results view in the application.

**F41. ISO 6143:2025 Formula (12) — critical value of the drift test (class c).**
The Note to 6.2.4 states that with n = 10 measurements before and after,
the critical value for each of the three differences is 2√2 u[yᵢ(calib)]. The
generalisation for n < 10 prints 2√(1 + 10/n) u for the differences from the
calibration mean (Formulae 10, 11; 2√2 u at n = 10 ✓) and 2√(1 + 20/n) u for
the difference between the means before and after (Formula 12), which gives
2√3 u = 3.46 u at n = 10, not 2√2 u. Both means have standard deviation
u√(10/n), so their difference has u√(20/n), and Formula (12) should read
2√(20/n) u (2√2 u at n = 10, consistent with the Note). The program uses the
derived form, with the number of calibration measurements n_calib (default
10) in place of the 10 of the formulae. Verified on the rendered page of the
licensed copy (BS EN ISO 6143:2025, p. 11).

**F42. ISO 6143:2025 Example 3 — exponential function: parameter
uncertainties and u(x) (class c; partly acknowledged by the standard).** B.1
and B.2.4 state that B_LEAST "provides incorrect values for the parameter
uncertainties of the exponential function" (found at METAS) and print them
anyway: u(b) = 8.1404 × 10⁻², 7.3965 × 10⁻², 3.7068 × 10⁻¹¹. The correct values
are 3.18, 3.17 and 1.274 × 10⁻⁶ (this program), 3.18, 3.17, 1.274 × 10⁻⁶
(ODRPACK, scipy.odr cov_beta) and 3.13, 3.12, 1.24 × 10⁻⁶ (Monte Carlo
simulation of the calibration, 4000 refits with all xᵢ, yᵢ and y drawn from
their normal distributions). The printed values are about 39 times too small
for b₀, b₁ and 3.4 × 10⁴ times for b₂. Not acknowledged: the content of
the mixture in Table B.12 with the exponential function carries
u(x) = 0.013280 µmol/mol, whereas the correct first-order value is 0.014246 and
the Monte Carlo value 0.01406 µmol/mol. The printed value is 6.8 % (5.6 %)
too low. This exceeds the "about 3 % relative" that B.2.4 gives as the largest
effect of iteration settings on assigned contents. The standard's conclusion
that the two functions give the same content within their uncertainties
holds either way (|5.3456 − 5.3357| = 0.0099 < 0.0142). For the power
function, Table B.12 (0.014169) agrees with the program (0.014171) and with
Monte Carlo (0.01420). Note also that the quadratic polynomial, not tried in
the standard, fits Example 3 with Γ = 0.44 (exponential 0.35, power 1.16).

**Note on ISO/TS 28037 (roadmap 2f).** The GLS engine covers the
straight-line cases of ISO/TS 28037 (uncertainties in both variables,
correlated x). The standard's own data sets are still needed for validation
(documents-needed.md).

## 2026-10-26 (session 10) — Uncorrected bias; ISO/IEC 17025 mapping; literature

**D34. Results not corrected for a known bias.** New core module `bias` and
the model-project option `reporting.uncorrected_bias` (`bias`, `u_bias`,
`strategy`): the five strategies of Magnusson & Ellison (2008, Table 3) —
RSSu, RSSU, SUMU (asymmetric), SUMU_MAX and Ue. Ue (Synek 2005) is
implemented from its definition: the symmetric interval about the
uncorrected result that contains the fraction 2Φ(k) − 1 of the distribution
N(y + Δ, u_c²) of the corrected value. It is the default, as Magnusson & Ellison
recommend it for large degrees of freedom. Validation:
(i) the formulae; (ii) Ue tends to 1.645u_c + |Δ| for |Δ| > 0.8u_c, as stated;
(iii) a simulation of their Fig. 1 (u(y) = 1, u_Δ = 0.5, 40 000 trials; the test uses 20 000) gives
SUMU 95.2 % at zero bias and 97.5 % at 3u_c, Ue 98.1 % and 95.0 %, and RSSu
and SUMU_MAX above 95 % at 0, 1 and 3u_c. All of these agree with their text and
contradict the poorer SUMU coverage reported by O'Donnell & Hibbert (2005);
(iv) the ordering of interval widths in their Fig. 2. Reports add a second
statement naming the strategy, e.g. "c_Cd = 1002.7 mg/L (−3.3, +0.3), not
corrected for the estimated bias b = 1.50 mg/L …". The correction with its
uncertainty remains the recommended treatment (GUM 6.3.1).

**F43. Magnusson & Ellison (2008), Table 3 — sign of Δ in SUMU (class b).**
The table defines Δ = −b as the correction, but gives U₊ = max(0, ku_c − Δ),
U₋ = max(0, ku_c + Δ). That is the form of Phillips, Eberhardt & Parry (1997),
U₊ = U − d, U₋ = U + d, but there d is the bias, so with Δ = −d it should read
U₊ = max(0, ku_c + Δ), U₋ = max(0, ku_c − Δ). Taken literally with their Δ, a
positive bias would move the interval further up, away from the measurand.
The program uses the primary source. The table also states that the equation
applies when k·u(y_obs) ≥ Δ, whereas Phillips et al. define it for all d (with
the max(0, ·) limits).

**D35. ISO/IEC 17025 mapping.** `iso17025-mapping.md` maps clauses 7.2.2,
7.6, 7.7, 7.8.3, 7.8.4, 7.8.6 and 7.11 to the program and names the gaps:
sampling uncertainty (7.6.1), control-chart rules (7.7.1), conformity
statements with decision rules (7.8.6, JCGM 106) and a printable software
validation report (7.11.2). These are candidates for the next phases.

**Literature read in this session** (literature-review.md): Palma et al.
(2019) on matrix effects and Mateos et al. (2020) on recovery correction are
both top-down methods from the Lisbon group, with worked data (Pb in
sediments; PAH in water) that could become library projects. They need the
recovery-compatibility tests and the ν-dependent weighted mean recovery,
which the program does not have yet. Kallner (2002) is an introduction for
clinical laboratories. Zeier et al. (2012) describes METAS UncLib, the
METAS library whose authors found the B_LEAST error of ISO 6143 (F42).

**D36. Errata check of NIST TN 1900 and the NUM manual (2026-10-26).** The
TN 1900 PDF that NIST distributes today
(nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.1900.pdf) is byte-identical
(MD5) to the copy used for the library (PDF modification date 2015-11-03).
The NIST publication page (DOI 10.6028/NIST.TN.1900, page updated
2021-06-02) lists no erratum or revision. The User's Manual on
uncertainty.nist.gov (software version 1.6.4) is version 1.4 of 2020-11-26,
identical to the supplied copy. F28–F32 (TN 1900) and F29, F33, F35 (NUM)
therefore refer to the current versions. No companion code or errata
page for the TN 1900 examples was found.

**D37. ISO 13528 E.1 and E.5 in the library (100 projects).** E.1: the 23
results with five censored values in its three treatments (‘<’ ignored,
censored results deleted, half the limit), Algorithm A reproduced. E.5:
assigned value from a comparison with a CRM, written as the model
x_pt = x_CRM + d with d a Type A input from the 20 differences of Table E.8;
the differences recomputed from the duplicate results agree with the
table's last column, and x_pt = 23.35, u = 0.35 LA units are reproduced.

**F44. ISO 13528 Table E.1 — x* for "0.5 × ‘<’ value" (class a).** With the
stopping rule of C.3.1 Algorithm A stops after 11 iterations at
x* = 23.960, s* = 8.591; iterated to convergence x* = 23.9585, s* = 8.600.
The table prints 23.95 and 8.60, i.e. the converged values with x* truncated
(23.9585 rounds to 23.96). The other two columns (26.01/7.23, 26.81/5.29) are
reproduced with the C.3.1 stopping rule.

## 2026-10-26 (session 11) — Conformity assessment (JCGM 106:2012)

**D38. Conformity assessment.** New core module `conformity` and section
`conformity`. It can accompany a model project, in which case the GUM result
(normal, or t with ν_eff) and the Monte Carlo values are assessed, or form a
project of its own. Implemented:
- the probability of conformity for one- and two-sided tolerances (7.1–7.4)
  and the capability index C_m (7.6);
- simple acceptance and guarded acceptance/rejection, with the guard band set
  by w = rU (U = 2u, ISO 14253-1 default r = 1), by its length, by a required
  probability at the acceptance limit (8.3.3; the uncertainty may be relative
  to the measured value, as in the speed-limit example) or by explicit
  acceptance limits;
- specific risks (9.3.2);
- global consumer's and producer's risks for normal and gamma process PDFs,
  by adaptive quadrature of Formulae (17)–(20) (9.5);
- the guard-band multiplier for a required consumer's risk (9.5.4).

All numerical examples of clauses 7–9 are reproduced: seven library projects
(107 in total) and core tests for 7.7.5, 8.3.2 and Figure 17. An independent
check with scipy (quad) agrees to all printed digits. Reports (EN/TR) state the
rule, the acceptance interval, p_c and the decision per result, and a chart in
the style of Figure 8, or the PDF at the acceptance limit for design studies.
The application has an editor for conformity projects, a conformity block in
the settings of model projects and a results section. This closes the
ISO/IEC 17025 7.8.6 gap of D35.

**F45. JCGM 106:2012 9.5.4 (ball bearings) — acceptance interval inconsistent
between R_C and R_P (class b).** The text defines the acceptance interval as
0 ≤ Y_m ≤ A, and the integrand of R_C,
Φ((A − η)/u_m) − Φ(−η/u_m), includes the lower limit 0. Formula (24) for R_P
uses 1 − Φ((A − η)/u_m), i.e. no lower acceptance limit. With the lower limit
0, R_P(r = 0.656) = 8.94 %. Without it, R_P = 7.55 %, the "about 7.5 %" of the
text and of Figure 16. R_C is the same either way (the term Φ(−η/u_m) is
negligible for η ≥ 2 µm), and so are r ≈ 0.65 and A ≈ 1.7 µm. The library
project uses the acceptance interval Y_m ≤ A, which reproduces the printed
numbers, and states the inconsistency.

**D39. Palma et al. (2019) in the library (114 projects).** Seven top-down
projects (Cr, Cu, Li, Mn, Zn by OSPAR; Ni, Pb by EPA 3051A in marine
sediments) combine the components of Table 9 in two intervals with the
existing range mechanism. The components are subsampling-inclusive
repeatability, intermediate precision of a homogeneous sample, matrix
effects from the recoveries of 36 proficiency tests, and trueness
u(R̄)/R̄_w. The combined uncertainties of both intervals and the matrix-effect
shares χ_ME are reproduced within the rounding of the printed components.
The recovery significance test of Formula (10) classifies Cr, Ni and Pb as
different from 100 %, as in the paper. Two small inconsistencies are recorded
in the Pb project: u′_P is 6.38 % in the text and 6.37 % in Table 9, and
u_c(60 mg/kg) is 6.04 against 10.08 % × 60 = 6.05. The raw data needed to
implement the paper's recovery-compatibility tests (Formulae 11–12) and the
weighted mean recovery are only in the electronic supplement (Cordeiro et al.
2018 describes the method; both are on the missing-documents list).

**F46. Mateos et al. (2020), Tables 2 and 3 — Interval II not reproducible
from the listed components (class b, to verify with the supplementary
data).** The relative combined uncertainty above the spiking level should be
u′ = √(u′_I² + (u_T/R̄_w)²), the relative form of the Interval I combination
u = √(u_I² + (u_T γ_SL/R̄_w)²) (Section 2). Interval I reproduces for all
eight cases (4 PAH × neat and adjusted calibrators) within rounding.
Interval II reproduces for only two of them; for neat calibrators:

| PAH | printed u′ | computed u′ |
|---|---|---|
| Pyr | 1.9 % | 1.75 % |
| BaP | 2.8 % | 2.62 % |
| Phe | 5.9 % | 6.06 % |
| Nap | 5.0 % | 5.04 % |

The headline result, naphthalene U′ falling from 9.9 % to 3.5 %, does not
follow from the tables either:
- neat calibrators: the printed components give U′ between 9.99 % and
  10.16 % for any u_T that rounds to 0.010;
- adjusted calibrators: 2 × 1.7 % = 3.4 %, not 3.5 %.

The paper's conclusion (a large reduction for Nap) is unaffected. No library
projects are made from this paper until the electronic supplement is
available.

## 2026-10-26 (session 12) — ISO 5725-2:2019 basic method; F40 resolved

The author supplied ISO 5725-2:1994, BS ISO 5725-2:2019, ISO 5725-3:1994
(with Technical Corrigendum 1:2001) and BS ISO 5725-3:2023 (licensed copies,
used locally only; only numerical example data and results enter the
repository).

**D40. Interlaboratory precision experiments (ISO 5725-2:2019).** New core
module `interlab` and project section `precision_experiment` (120 library
projects). The module covers:

- Critical values of Cochran's test (Formula D.1), Grubbs' single test
  (D.2), Grubbs' double test (Table 6 for p = 4 … 40, otherwise D.3 with the
  one-tailed level α/2 and the coefficients of Table D.1) and the indicators
  of Mandel's h and k (D.5, D.6). All values of Tables 5 to 8 checked in the
  core tests are reproduced. The D.3 approximation agrees with Table 6 to
  within its stated ±0.003 for p = 6 … 40. Table 6 itself is embedded, since
  D.3 is not exact.
- Cell statistics (Forms B and C), with optional rounding to the recorded
  decimals (`form_decimals`, 8.2.10–8.2.11). The standard's own tests are
  computed from the rounded forms (C.1.6). Without this rounding the Grubbs
  statistics of Table C.4 differ by up to 0.011, and Cochran's C at level 1
  is 0.350 instead of 0.341.
- h and k with deviations from the weighted general mean m̂, as 8.3.2.2
  prescribes (ȳ_j of 8.4.4), not from the unweighted mean.
- Cochran's test with n the number of results in the majority of cells
  (8.3.4.3), repeated while the highest value is an outlier (8.3.4.6).
- Grubbs' procedure of 8.3.5.3: single low and high. After a single outlier
  the other extreme is tested without it and the double tests are skipped;
  otherwise the double tests are applied.
- Formulae (23) to (31), including unequal n_ij and s_L² < 0 → 0.
- REML (Annex B.2): the restricted likelihood of the one-way random-effects
  model, profiled analytically over σ_r² (σ_r² = Q(γ)/(N − 1)) and maximized
  over γ = σ_L²/σ_r² ≥ 0 by a grid on ln γ and golden-section refinement,
  with the boundary γ = 0 checked explicitly. This reproduces Tables C.6,
  C.13 and C.19 to all printed digits, as 8.4.6.2 requires.
- Relationships I to IV (8.5.2–8.5.4). II and III use two weighted fits, the
  second being the final result; this reproduces Tables 1 to 3.
- A_r and A_R of Annex A (checked against Table A.1).

Removing data is the panel's decision (8.3.3.1 b, 8.6). The program never
removes anything itself. `exclude` records each laboratory, cell or result
left out, with its reason. The report repeats the scrutiny on the retained
data, and it warns when statistical outliers remain among them
(8.3.3.1 c).

The library has six projects: C.1 sulfur in coal (unequal replicates, Forms
rounded to three decimals), C.2 softening point of pitch (missing cells, a
discarded single result, n = 2) and C.3 creosote oil (an outlying laboratory,
a rejected cell, relationships I–IV of Tables 1–4), each also with REML.
Every printed Cochran and Grubbs statistic, m̂, s_r and s_R is checked,
together with the relationship parameters that are reproducible (F49).

The user interface has an editor and a results view (flags of the scrutiny,
s_r/s_R table, relationships). The guide has a new chapter 12 and section
7.10.

The ISO/IEC 17025 7.6.3 gap ("ISO 5725-2 outlier tests and s_r/s_R from
collaborative data") is closed.

**F47. ISO 5725-2:2019 C.1.5 and C.1.8 — stragglers in Example 1 (class a).**
The text says that the double-high results at levels 2 and 4 (laboratories 3
and 6) are stragglers. At level 4, however, Table C.4 prints 0.132, which is
above the 5 % critical value 0.1101 (the engine gives 0.1298 from the forms
and 0.132 from the rounded forms). Only level 2 (0.108) is a straggler pair.
C.1.8 then reports "four stragglers detected and retained". Table C.4 and
Formula (C.3) give three: the pair at level 2 and the Cochran straggler of
laboratory 5 at level 3. The same text and table are in ISO 5725-2:1994,
B.1.5 and Table B.4. In the same example, Formulae (C.2) to (C.4) print two
different sums of squares in each line (0.006 36 and 0.006 390; 0.001 72 and
0.001 765; 0.004 63 and 0.004 649). The test values follow from the second.

**F48. ISO 5725-2:2019 Table C.12 — s_R at level 4 of Example 2 (class a).**
Formulae (29) to (31), applied to the data of Table C.7 with p = 16, give
s_R = 1.9175 °C. Table C.12 prints 1.915, while the REML Table C.13 prints
1.918. For data with two results in every cell, REML and ANOVA coincide when
σ_L² > 0, so 1.918 is correct and 1.915 is a slip. The other fifteen values
of Table C.12 are reproduced, and ISO 5725-2:1994 prints the same 1.915.

**F49. ISO 5725-2:2019 Table 4 — slope of relationship IV (class a).** The
regression of the tabulated lg s on lg m gives c = −1.5060 and d = 0.7688.
The unrounded s_r of Table C.18 give c = −1.5069 and d = 0.7696. The table
prints c = −1.5065 and d = 0.772. Its row of fitted values (0.089, 0.158,
0.239, 0.257, 0.316) follows from d ≈ 0.768–0.769; d = 0.772 would give 0.090,
0.159, 0.241, 0.260, 0.320. The slope is therefore misprinted (or comes from
another computation), and the library checks c only. The table is the same
in ISO 5725-2:1994 (8.5, Table 4).

Minor points in ISO 5725-2:2019, not separately numbered:

- Formula D.2 writes the degrees of freedom of t as p − 2, while its key says
  n − 2.
- Table 6 (single test) differs from Formula D.2 by up to one unit in the
  third decimal, e.g. p = 15, 5 %: 2.549 against 2.5483. This is within the
  tolerance of the D.2 approximation stated in D.2.1.
- Table 2 rounds the slope of the second fit to 0.0154, whereas the
  tabulated m and s give 0.01554.

**D41. F40 resolved with ISO 5725-3:1994 (class a, typesetting of the 2023
edition).** Table J.2 of ISO 5725-3:2023 differs from Table D.2 of ISO
5725-3:1994 in 15 entries:

- 14 at level 3, where for laboratories 7 to 20 the second day-1 result
  repeats the first;
- lab 2, level 5, result 1: 0.529 instead of 0.520;
- lab 3, level 5, result 1: 0.599 instead of 0.500;
- lab 18, level 4, result 1: 0.214 instead of 0.224.

With the 1994 data and the stated exclusions, Table J.5 (= Table D.5) is
reproduced exactly at levels 1 to 5. Level 6 has a negative estimate
s₍₁₎² = −2.68 × 10⁻⁵. The table prints s_I(T) = s_r = 9.545 × 10⁻³, that is,
with s₍₁₎² set to zero. Its s_R = 15.962 × 10⁻³ instead keeps the negative
s₍₁₎² both in s₀² and in s_R². With s₍₁₎² = 0 throughout, s_R = 16.331 ×
10⁻³, and the engine reports that value. The core test
`staggered_nested_iso_5725_3_1994_levels_3_to_6` covers levels 3–6. The
J.2 library project (level 1, identical in both editions) records the
finding. It goes into the article; the institutions are not contacted (D12).

**F9 (status).** The 99 % duplicate-range factor 3.69 of MUPR B1 is a
critical range factor f(n) of ISO 5725-6. ISO 5725-2 does not tabulate these
factors, and the point stays open until ISO 5725-6 is available.

## 2026-10-26 (session 13) — Several output quantities (JCGM 102:2011)

**D42. Multivariate models (JCGM 102).** New core module `multivariate` and
project section `multivariate` (133 library projects). It covers:

- Explicit models Y = f(X) and implicit models h(Y, X) = 0. Implicit models
  are solved by Newton's method with exact symbolic derivatives. The step
  test is relative to the size of the variable or of its starting value,
  with a stagnation rule at the level of rounding (needed for θ₁ = 0.01 °C in
  9.5.3).
- The generalized law of propagation, U_y = C_x U_x C_xᵀ (formula 3). For
  implicit models ∂Y/∂X = −C_y⁻¹C_x is obtained by solving the linear system,
  as Annex B recommends.
- Coverage factors for N(y, U_y): k_p from χ²_m and k_q from q = 1 − (1 − p)/m.
  Tables 1 and 2 are reproduced.
- Monte Carlo coverage factors: k_p from the draws transformed with the
  Cholesky factor of U_y (7.7.2), k_q from the largest standardized deviation
  (7.7.3), and the area of the smallest coverage region on a 100 × 100 mesh
  for m = 2 (7.7.4). The fraction of the draws inside the GUM ellipsoid and
  rectangle is also given.
- The adaptive procedure of 7.8.3, with at least eleven batches; it requires
  y_j, u(y_j), λ_max, k_p and k_q to stabilize, as in 9.2.2.3.
- The validation of clause 8, reported separately for the ellipsoid and the
  rectangle.
- Inputs from series of vector indication values (5.3.2). The GUM framework
  uses U_x = M/(n(n − 1)) or V(X) = M/((ν − 2)n); the Monte Carlo method draws
  from t_ν(x̄, S/n) as ξ = x̄ + Lz√(ν/w), w ~ χ²_ν, with the existing gamma
  generator.
- The expression language gains `atan2(y, x)`, with its derivative
  ∂atan2(a, b) = (b a′ − a b′)/(a² + b²).

The library has 13 projects. 9.2.2–9.2.4: the GUM and Monte Carlo rows of
Tables 3–5 and the validation outcomes. 9.3: six co-ordinate-transformation
cases (Tables 6 and 7, Monte Carlo with 10⁶ instead of 10⁷ trials). 9.4: the
GUF, Alt. GUF and MCM rows of Table 11. 9.5.2 and 9.5.3: implicit models with
θ, u(θ), Table 15 and the correlations of Table 16. Core tests also cover
6.5.2.3 (areas 26.6, 28.4, 11.8), 6.5.4 (F₂,₁₀ = 4.10) and 7.7.4 (smallest
region 9.4 unit² for 10⁶ draws).

Two observations on Monte Carlo values printed from few draws:

- The 7.7.2 example gives k_p = 2.33 and an area of 10.6 from 1 000 draws.
  With 10⁶ draws the values are k_p = 2.27 and 10.1. This is the counterpart
  of k_p = 2.28 in Table 5 for a similarly dominant rectangular effect, so
  the difference is sampling variation, not an error.
- In 9.4 the inputs follow t₃, which has no fourth moment, so the sample
  standard deviations of the outputs converge slowly. With 10⁶ trials, seeds
  1–6 give u(R) between 0.128 and 0.136 Ω (printed 0.130) and r(R, X) between
  −0.580 and −0.600. The library tolerances cover this spread, and the guide
  (13.5) warns about ν ≤ 4.

**F50. JCGM 102:2011 7.7.2 example — transposed Cholesky factor (class a).**
Step a) of 7.7.2 requires L to be the lower triangular matrix with U_y = LLᵀ.
The example prints L = [[1.414, 1.344], [0.000, 0.442]], which is upper
triangular, and its inverse [[0.707, −2.151], [0.000, 2.265]]. This L
satisfies LᵀL = U_y = [[2.0, 1.9], [1.9, 2.0]], while LLᵀ = [[3.806, 0.594],
[0.594, 0.195]] ≠ U_y. The printed matrices are therefore the transposes of the
Cholesky factor and of its inverse. Applying the printed L⁻¹ in formula (21)
would sort the draws by (y − ŷ)ᵀ(LLᵀ)⁻¹(y − ŷ), the wrong metric. The figure
and the stated results are consistent with the correct factor. A related
small point: 6.5.2.3 example 2 gives the rectangle area 40.1 unit², which
follows from k_q rounded to 2.24; the unrounded k_q = 2.2414 gives 40.2.

**F51. JCGM 102:2011 Table 8 — set 6 is a rounded average (class a).** The
note to 9.4.1.3 states that set 6 is the average of sets 1 to 5. φ is printed
as 1.0445 rad, but the average is 1.04446 rad, the estimate of Table 9. With
the printed 1.0445 the average over six sets is 1.044467 rad, and R̂ becomes
127.7307 Ω instead of the printed 127.732 Ω (X̂ and Ẑ are unaffected at the
printed digits). The library uses 1.04446 and records the point. Table 15
also labels its seventh column θ6 instead of θ7.

## 2026-10-26 (session 14) — Software validation report; control charts (Nordtest TR 569 ed. 6)

**D43. "Two out of three" counts previous values beyond the action limit.**
TR 569 Chapter 9 calls a value out of control when it lies between the
warning and action limits and "at least one of the two previous control
values on the same side is also between warning and action limit". The text
does not say how a previous value *beyond* the action limit counts; that run
was itself out of control. The program counts any previous value outside the
warning limit on the same side, as test 5 of ISO 7870-2 does ("two out of
three points in zone A or beyond"). This is the more cautious reading. A value
exactly on a limit counts as inside it. The trend rule counts seven values
(six steady increases or decreases), and the run rule counts ten of eleven
values strictly on one side.

**D44. Control charts (Nordtest TR 569 ed. 6, 2026).** New core module `qc`
and project section `control_chart` (154 library projects). It covers:

- X, R and r%-charts, from control values or from the replicate results of
  each run.
- Statistical, target and tolerance limits, with a mean, given or reference
  central line.
- Charts with action limits only.
- The daily rules (action limit, two out of three) and the rules for being
  out of statistical control.
- The long-term review: F-test against the exact F₁₋α/₂(ν₁, ν₂), t-test with
  the pooled s_p, the 0.37 s and "6 of 60" checks, and exclusion beyond 4 s.
- s_r and s_Rw from replicate control results by pooling (Equations 9, 10),
  by the simplified method of Example 12 and by one-way analysis of variance.

The range factors d₂ and d₃ for n = 2–10 are stored to six decimals and
recomputed in a test by numerical integration of the distribution of the
range (agreement 2·10⁻⁶ and 10⁻⁴). D_AL = d₂ + 3d₃ and D_WL follow from them.
The library has 21 projects: Table 1 (raw data, daily rules), the five cases
of Chapter 7 and Examples 1–12. Most examples print only summary statistics
(the charts are figures), so their projects check the central line, the
limits and the review statistics.

**D45. Software validation report (ISO/IEC 17025 7.11.2).**
`uncertainty check … --report FILE.md|.html --lang en|tr` writes a record of
the validation. It gives the version, platform, date and options; results by
method and by project with the largest |Δ|/tolerance; the values outside
tolerance; and a signature line. With `--no-mcm`, the Monte Carlo reference
values are no longer compared; before this change they counted as failures.

**F9 resolved.** The factor 3.69 of MUPR B1 is the action-limit factor of a
range chart for duplicates, D_AL = d₂ + 3d₃ = 3.686 (ISO 8258 D₂). It is not
a quantile of the range. TR 569 Table 4 lists it with the warning-limit
factor 2.833 and notes that it corresponds to a confidence level of 99.07 %,
not 99 %. The exact 99 % quantile of the range of two normal values is
z₀.₉₉₅·√2 = 3.643. The MUPR label "99 %" is therefore a rounded description
of the ISO 8258 factor (class a).

**F52. TR 569 ed. 6 Chapter 7, range charts, case 1 (class b).** The warning
limit is printed as "+ 3·0.356 = 1.0 %". The factor of Table 4 is 2.83, and
2.83·0.356 = 1.01 % (3·0.356 = 1.07 %). The printed result 1.0 % is that of
2.83. Case 2 of the same page uses 2.83 correctly.

**F53. TR 569 ed. 6 Example 12, footnote 24 (class b).** The footnote gives
s_Rw = √(0.01541² + 0.02246²) = 0.0272. The analysis of variance of the 3 × 8
data gives s_r = 0.1541, s_I = 0.2246 and s_Rw = 0.2724, so all three
footnote values are ten times too small. The text value 0.272 is correct.

**F54. TR 569 ed. 6 — rounded intermediates (class a).**

- Example 6 multiplies CV = 1.67 % by the factors (4.73 %, 6.16 %), but
  1.88/1.128 = 1.667 % gives 4.72 % and 6.14 %.
- Example 8 reads F_crit = 1.67 from Table 3 at 60/60 degrees of freedom; the
  exact F₀.₉₇₅(58, 59) is 1.677. It prints F = 1.037 for the R-chart, where
  0.0975²/0.0957² = 1.0380, and s_p = 0.07545, where 0.07544 follows from the
  printed s values.
- In Table 4, D_WL = 3.470 for n = 3 follows from the rounded d₂ = 1.693 and
  D_AL = 4.358; the unrounded constants give 3.469.

None of these changes a conclusion. In Examples 3 and 8, the s called the
"pooled repeatability standard deviation" is the mean range divided by 1.128
(Equation 4): 0.559/1.128 = 0.496 and 0.11/1.128 = 0.0975. Table 1 has three
values outside the warning limits, not four: 65.4 µg/L is just inside the upper
warning limit of 65.47 µg/L.

## 2026-10-26 (session 15) — UKAS M3003 ed. 6 examples; coverage factor for a dominant rectangular term

**D46. UKAS M3003 ed. 6 (2024) in the library.** M3003 is free from UKAS and
is the uncertainty guide most accredited calibration laboratories in the UK
follow. Its Appendix K says the examples "may also be used for the purpose of
software validation". The library gains 19 projects: K.1–K.11 (K.7 and K.11 as
both of their budgets), the dominant-term example of Appendix C and three
points of the range example L.3. Each model is written as the example states
it, with M3003's distributions and degrees of freedom; Type A terms from an
earlier evaluation use `type_a_pooled`. Two variants show what the model
implies where the budget departs from it: K.3 with the mismatch term from
formula E5 (F57), and K.6 with the temperature terms of its model (F58).

**D47. Coverage factor for a dominant rectangular term (M3003 Appendix C).**
`analysis.gum.dominant_rectangular` takes the largest rectangular
contribution u_R, sets u_N = √(u_c² − u_R²) and solves
P(|R + N| ≤ k u_c) = p for the convolution of a rectangular and a normal
distribution. The distribution function uses ψ(z) = zΦ(z) + φ(z), and k is
found by bisection. All 26 entries of the C.7 table (p = 95.45 %) and the
values of C.8 (k = 1.77) and L.3.20 (k = 1.898) are reproduced to their
printed decimals. The Appendix B t-table is checked as well. In C.5 the Monte
Carlo interval agrees with the resulting y ± U (validated, n_dig = 2).

**F55. M3003 K.4.7 — degrees of freedom (class b).** "𝜐 = (𝑚 − 1) = 10" for
m = 10 comparisons; the budget uses 9.

**F56. M3003 K.5 — combined uncertainty and sign of the result (class c).**
The u_i column of K.5.9 (0.05, 0.058, 0.029, 0.029, 0.115, 0.05 mg)
combines to 0.153 mg, not the printed 0.150 mg. The printed value would
follow if the drift limit 0.1 mg were divided by 2 instead of √3. U is
therefore 0.31 mg, not 0.30 mg. By the model of K.5.1, the error of
indication is I_X − W_S = 199.9999 g − 200 g = −0.10 mg, while K.5.10
reports +0.10 mg. *Qualified 2026-11-08 (review item 16, which recomputed 0.153 and 0.150 mg independently):*
the sign part holds only if W_S is taken as exactly 200.0000 g; K.5 gives no certificate value of the standard.

**F57. M3003 K.3 — mismatch term (class c).** K.3.6 gives the coefficients
for formula E5 of E.9.5 (Γ_G = Γ_L = 0.03, s11a = s11b = 0.05, s22a = 0.05,
s22b = 0.01, s21a = 1, s21b = 0.31). E5 gives M = 0.0170 dB, but the budget
uses 0.022 dB. With 0.0170 dB, u_c = 0.0202 dB and U = 0.040 dB instead of
0.049 dB. Raising Γ_G and Γ_L to 0.036 by E.9.6 gives 0.0209 dB, still not
0.022 dB. EA-4/02 S7 (the same attenuator) uses 0.020 dB (library project
`ea402-s7-step-attenuator-30db`).

**F58. M3003 K.6 — temperature terms of the gauge-block model (class c).**
The model has the term −L(α·Δt + Δα·ΔT). K.6.4 evaluates both influences
through Δα: ±1.6 nm for Δt = ±0.08 °C at 20 nm/°C, and ±4 nm for
ΔT = ±0.2 °C. It then adds them linearly as "correlated" (±5.6 nm,
triangular). By the model, Δt acts through α: L·α = 115 nm/°C, so ±9.2 nm
(rectangular, u = 5.3 nm). The product Δα·ΔT has zero first-order
sensitivity and contributes only L·u(Δα)·u(ΔT) = 0.94 nm through the
second-order term. EA-4/02 S4 evaluates the same model in this way. The
effect is small here (u_c = 41.0 nm instead of 40.7 nm, U = 82 nm instead of
81.5 nm), but the reasoning would underestimate the Δt term for longer
blocks.

**F59. M3003 K.7 — EMF estimate and rounding (class a).** The EMF of the
unknown thermocouple is corrected by scaling, 36 248 × 1000/1000.5 =
36 230 µV. The uncertainty budget uses the sensitivity 1/c_X = 38.5 µV/°C,
which gives 36 248 − 0.5 × 38.46 = 36 228.8 µV. The printed u_c = 25.9 µV
and U = 51.9 µV follow from the rounded sensitivities 38.5 and 26.3; the
exact ones give 25.84 µV and 51.7 µV.

**F60. M3003 K.8 — distribution of the mass term (class b).** K.8.5.1 says
the 7.3 ppm relative mass uncertainty is the semi-range of a rectangular
distribution. The budget instead treats it as an expanded uncertainty with
divisor 2 (3.65 ppm instead of 4.21 ppm). u_c is 43.0 ppm either way.

**F61. M3003 — typographical slips (class b).**

- C.5 gives the drift and temperature limit as "±50 V" (it is 50 µV).
- The L.3 budget is headed "evaluated at ΔI_DMM = 0.95 V" (it means I_DMM).
- L.3.15 defines Q[a, b] = [a² + ab]^½, which should be [a² + b²]^½.
- The note in Appendix Q writes u(R) = u(R) × R, which should be w(R) × R.
- K.4.1 lists W_S twice.
- K.8.17 drops the ± in "34 Pa  170 Pa".
- K.9.12 reports T_s = 293 K, not 293.15 K.

None of these affects a result.

**Note on k = 2 (not a finding).** K.9 (ν_eff = 130) and K.10 (ν_eff = 50)
report U with k = 2. By Appendix B, k for 95.45 % would be 2.03 and 2.05,
giving 0.56 L/s and 0.020 mm instead of 0.55 L/s and 0.019 mm. Appendix B
asks for the t-factor when a Type A term is significant but sets no
threshold. The projects use k = 2 as printed and note the difference.

**D48. EURAMET cg-19 v4.1 (12/2025), gravimetric volume calibration.** The
guide is free from EURAMET; its version 4 was written with contributions from
UME. Its two numerical examples, a 1000 mL flask and a 100 mL pycnometer,
are library projects. The water density is computed from Tanaka's formula at
the water temperature (intermediate quantity). The water temperature then
enters both the density and the expansion of the instrument, with the
correlation the guide's budget leaves out; the effect is below the printed
digits. Both examples use k = t(ν_eff) for 95.45 % while the text says
"approximately 95 %"; the projects use p = 95.45 %.

**F62. EURAMET cg-19 v4.1 Examples 1 and 2 (classes a and b).**

- With the inputs stated in 7.1.1.4 and 7.2.1.4, the air-density formula
  gives u(ρ_A) = 6.0·10⁻⁷ and 4.8·10⁻⁷ g/mL, not the printed 1.76·10⁻⁶ and
  1.74·10⁻⁶ g/mL. The inputs are 0.16 °C, 6 Pa (60 in the formula of
  Example 1), 0.6 %rh and the formula uncertainty 2.4·10⁻⁴.
- u(ρ_B) = 0.06/2 = 0.03 g/mL in the text, but 0.0346 g/mL (= 0.06/√3) in
  Tables 2 and 4.
- u(ρ_W,t) is 1.024·10⁻⁶ g/mL in the text of 7.1.1.3 and 1.24·10⁻⁶ g/mL in
  its formula. The combined value 3.09·10⁻⁶ follows from 1.024·10⁻⁶, while
  β·ρ_W·u(t_W) is 8.9·10⁻⁷ g/mL.
- The sensitivity to γ is +890.66 °C·mL in 7.1.2.6 and −890.66 in Table 2.
- Table 4 gives ν_eff = 1727, whereas 7.2.5 gives 13. Welch–Satterthwaite
  gives 12.9; GUM G.6.4 truncates it to 12 (k = 2.23), and the example
  rounds it to 13 (k = 2.21). U is 2.0 µL either way.
- In Table 1, V₂₀ = 999.628 mL rests on unrounded densities. With Tanaka's
  formula and ρ_A = 0.0012 g/mL the model gives 999.622 mL. Example 2
  (100.014 mL) is reproduced.

None of these changes a printed u_c or U.

**D49. EURAMET cg-18 v4.0 (2015), Example H1.** Five library projects cover
the error of indication of a 220 g / 0.1 mg laboratory balance:

- at zero (ν = 4 from the repeatability test, so k = 2.87);
- at 220 g without buoyancy correction, with the conservative formula
  7.1.2-5d and with the ΔT-based formula 7.1.2-5e;
- at 100 g and 220 g with the buoyancy correction of option 2.

Each contribution is built from the guide's formulas rather than copied
from the budget: the repeatability s from the five readings; the
eccentricity from 7.1.1-10; the drift D = k_D·U(m_c); the buoyancy limits
from 7.1.2-5d and 5e with the E2 mpe. In option 2 the correction
−m_N(ρ_a − ρ₀)(1/ρ − 1/ρ_c) is part of the model, so its uncertainty
(7.1.2-5a) follows from the propagation. Every printed u(E), ν_eff, k and U
is reproduced. One difference is practice: the guide reads k from GUM
Table G.2 (2.05 at ν = 62, from the row for ν = 50), where the exact
t-value is 2.04. Examples H2–H4 (multi-interval, 30 t with substitution
loads, error-approximation function) remain for a later session.

## 2026-10-26 (session 16) — Uncertainty arising from sampling (Eurachem UfS:2019)

**D50. `sampling` section (Eurachem UfS:2019).** ISO/IEC 17025 7.6.1 requires
contributions from sampling to be considered, and the chemistry focus of the
project made the Eurachem Guide the next document. The core module
`sampling` implements:

- the classical nested ANOVA of the duplicate method, for balanced and
  unbalanced designs (method of moments with the coefficients k₁, k₂, k₃ of
  the expected mean squares; 2, 2, 4 when balanced), with negative variance
  estimates set to zero;
- the range method of Example A3;
- the ANOVA of ln x with the uncertainty factor F_U = exp(k s_G) and
  u′ = √(exp(s_G²) − 1);
- the fundamental sampling error of Gy's theory (Equations 6–8).

Ten library projects cover Examples A1–A6, including a control chart of the
duplicate differences (A4, Section 7.3) and the two modelling budgets of A6
as GUM models. Every classical value printed in the Guide is reproduced: A1
(Figure A1.2), A2 (Figure A2.2 and Table A2.3, F_U = 2.6207), A3 (Table A3.5
and the corrected Table A3.7), A4 (Tables A4.5–A4.9), A5 and A6.

**F63. The robust ANOVA of RANOVA/RANOVA2 is not reproducible from the Guide
(class c, method).** The Guide reports robust estimates as the main results
of A1 and A2 but does not give the algorithm; reference [53] points to the
programs on the RSC website, which this session could not reach. Variants
tried on both examples:

- Huber's H15 at each level (c = 1.5, β = 0.7785) with the scale of each
  level combined from the levels below (the AMC one-way approach extended);
- Algorithm A on the analytical differences, the sample differences and
  the target means;
- H15 on all values.

Two partial results: H15 on the target means with divisor n reproduces the
robust means of both examples (4408.319 against 4408.3237; 297.310 against
297.31). The per-level variant reproduces s_anal of A1 (167.947 against
167.943) but not A2 (15.33 against 11.144). No variant reproduces s_samp or
s_T. The two examples also come from different programs (RANOVA in A1,
RANOVA2 in A2), and A3 used a third one (ROBAN 1.0.1). The program therefore
evaluates the classical ANOVA, which the Guide prints alongside, and says so
in every report. For the article, the point stands: an uncertainty method
whose numerical results depend on an unpublished algorithm cannot be
validated independently.

**F64. UfS Example A3 (class a/b).** The errata (version 1.1, 2020) correct
s_T+S+A in Table A3.7 from 0.55 to 0.604 mg/L, s_T from 0.548 to
0.601 mg/L, and the between-target U from 64 % to 70 %. The program
reproduces the corrected values from the raw data. The summary table still
gives 1.9 % for the analytical U of the validation, while Table A3.4 and the
range calculation give 1.8 % (2 × 0.89 %).

**F65. UfS Example A4 (class a/b).** Errata 1.4a (2023) correct the
between-batch RSD_B of the summary from 8.2 % to 6.1 %; the classical ANOVA
of Table A4.3 gives 6.11 %. In Section 7.3 the warning-limit factor is
printed as 2.38 but the computation uses 2.83, the D_WL of TR 569 for
duplicates. The summary's U′ = 16.6 % and 19.4 % are twice the rounded u
(8.3 % and 9.7 %); unrounded, U′_meas = 19.30 %.

**F66. UfS Example A5 and Section 10.2.8 (class b).** "Equation 6" labels
both the FSE formula and C = f g β c. Example A5 calls the constitution
factor Equation 7, while Section 10.2.8 numbers it Equation 8. The printed
total U′ = 28.6 % comes from the rounded components (3.3 %, 13 %, 5 %);
unrounded it is 28.53 %. The constitution factor is 2158.5 g cm⁻³ (printed
2160).

**F67. UfS Example A6 (class a/b).**

- Cadmium: Table A6.2 gives u_depth = 3.5 %, but its own data
  (x₋ = 0.339, x₊ = 0.299 mg/kg) give 3.6 %. The combined uncertainty is
  then 9.2 % (printed 9.1 %) and U = 18.4 % (printed 18.2 %); the rounded
  result 0.32 ± 0.06 mg/kg is unchanged.
- Phosphorus: Table A6.1 prints s_sqr = 8.0 mg/kg, while the five values give
  7.43 mg/kg. The printed 6.5 % and u_b-loc = 2.9 % follow from 7.43. The
  mean of the splitting RSDs in Table A6.3 is 3.16 %, not 3.3 %. The combined
  11.3 % and U = 26 mg/kg are unchanged.

## 2026-10-27 (session 17) — EURAMET cg-18 Examples H2–H4; error approximation function

**D51. Examples H2 and H3 as models.** As for H1 (D49), each term of the
budgets is an input of E = I − m_ref:

- **H2** (60 kg, multi-interval): six projects. The rounding at the load uses
  d of the interval that contains the load, and the repeatability the test in
  the same interval. The buoyancy follows 7.1.2-5d, -5e or -5c, or the
  correction is applied (option 2).
- **H3** (30 t weighbridge): four projects. Each substitution step
  L_sub = m_ref + I(L_sub) − I(m_ref) brings the indications used for the
  adjustment as inputs of their own (rounding, repeatability, eccentricity,
  creep), and the same standard weights enter every step. This reproduces
  u(L_sub1) = 11.28 kg and u(L_sub1 + L_sub2) = 19.02 kg of formula
  7.1.2-15b.

Every printed u(E) of the selected points is reproduced. The coverage factors
differ where the guide reads Table G.2 at a lower ν, as in H1.

**D52. `error_function` section (cg-18 Appendix C2.2).** The core module
`weighing` fits a polynomial E(I) (with or without a₀) by generalized least
squares. The covariance matrix is U(e) = s sᵀ + diag(u²(I)) + s_m²·I. The
module computes â, U(â), the residuals, χ²_obs with ν = n − n_par, both
criteria C2.2-2a (χ²_obs ≤ ν) and C2.2-2b (each residual within k·u(E_appr)),
u(E_appr) at the points and at readings (C2.2-11 to -14), and, by bisection,
the smallest s_m meeting each criterion. Example H4 is reproduced for
s_m = 0, 0.05 and 0.25 mg: a₁, U(â), χ²_obs, u(E_appr) of Tables H4.6 and
H4.8, and the two points (150 g, 250 g) failing C2.2-2b. Its data need
s_m = 0.044 mg for C2.2-2a and 0.22 mg for C2.2-2b; the guide's 0.05 and
0.25 mg are rounded-up choices.

**F68. cg-18 H2 — mpe of the 60 kg test load (class b).** The budgets use
u(m_c) = 0.554 g, u(m_D) = 0.277 g and u(m_B) = 0.658 g at 60 kg, i.e.
mpe = 0.96 g. The test load is three 20 kg F2 weights, mpe 3 × 0.30 g = 0.90 g
(OIML R111). The 10, 20 and 40 kg columns use the R111 values (0.16, 0.30,
0.60 g). The projects use 0.90 g: u(E) = 5.973 g instead of 5.978 g (A,
option 1), and 5.725 g instead of 5.739 g (B). The printed B value 5.739 g
does not follow from the table's own entries either: √(5.694² + 0.635²) =
5.729 g. Also, with mpe = 0.96 g formula 7.1.2-5e gives 0.278 and 0.180 g at
60 and 40 kg; the table prints 0.276 and 0.178 g.

**F69. cg-18 H3 — degrees of freedom with substitution and repeatability
(class c, method).**

- The ν_eff of the budget (109 at 15 t, 783 at 30 t) counts only the
  repeatability of the indication at the load. The repeatability terms of the
  indications that adjust the substitution loads (inside u(L_sub),
  7.1.2-15b) are treated as exact. Counting each with ν = 5 gives ν_eff = 37
  and 157 (k = 2.07 and 2.02; U = 30.3 kg instead of 29 kg at 15 t).
- Strictly, all these terms use the same s (ν = 5). Their variances then
  have to be summed before Welch–Satterthwaite, which gives ν_eff ≈ 12 and
  k = 2.23 at 15 t (U = 32.6 kg).
- The budget also uses s = 6.74 kg (test at 10 420 kg) at every load,
  although the test at 24 160 kg gave s = 9.03 kg. With 9.03 kg for the three
  indications at 20 and 30 t, u(E) at 30 t would be 26.0 kg instead of
  23.9 kg.
- Formula 7.1.3-1c adds the reference-mass uncertainty of the current
  weights and that inside u(L_sub) in quadrature, although they are the same
  weights. Adding them linearly gives 1.32 kg instead of 0.98 kg at 30 t, with
  no effect on u(E).

**F70. cg-18 H4 — tables of the error function (class b).**

- Table H4.1 lists e = 0.213, 0.274 and 0.181 mg at 100, 150 and 250 g.
  Tables H4.6 and H4.8 list the indications 100.000 200, 150.000 267 and
  250.000 200 g. The budget gives 0.113, 0.240 and 0.081 mg (100.000 100,
  150.000 233, 250.000 100 g). The printed a₁, U(â), χ²_obs and residuals
  follow from the budget values; with the H4.1 values a₁ would be
  0.000 91 mg/g and χ²_obs = 15.4.
- Table H4.8 prints the H4.1 errors next to residuals from the budget values.
- Table H4.2 is not symmetric: (8,2) = 1.077·10⁻⁴ against (2,8) =
  1.077·10⁻³, and (9,2) = 1.091·10⁻⁴ against (2,9) = 1.091·10⁻³.
- Table H4.5 prints "5,322·10⁻³³" for 5.322·10⁻³.
- The budget labels the drift row at 250–400 g "u(m_c)".
- The buoyancy contribution of 7.1.2-5b is printed as a negative variance.
  It is the removal of the part of u(ρ) already contained in the calibration
  value of the weights (calibrated at ρ_a1): (ρ_a − ρ₀)(ρ_a − ρ₀ − 2(ρ_a1 − ρ₀))
  = (ρ_a − ρ_a1)² − (ρ_a1 − ρ₀)². It is a covariance between m_c and the
  buoyancy term rather than a variance, and is best presented that way.

## 2026-10-27 (session 18) — Software tools: full texts and the MUPR spreadsheet

The author supplied the full texts of four papers on software tools
(Hall 2022, GTC; Lobsiger et al. 2022, METAS UncLib; Pennecchi & Harris
2023, Mathmet survey; Bettencourt da Silva 2026, MUPR spreadsheet) and the
nine electronic supplements of the last. They are used locally only. The
comparison and the gap analysis are in `literature-review.md` §3.

The spreadsheet workbooks are protected with the password given in the
paper. In the second copy received, supplements 01, 02 and 05–08 are
complete. Supplements 03 and 04 (soil pH) are truncated (no zip central
directory). Of 03, the sheet "Analysis sequence" can be read up to row 6 943,
which holds all the data. The sheets "Performance Model" and "Trueness" are
missing. Of 04, only two sheets are present.

**D53. Recomputation of Supplementary Material 06** (fluoranthene,
low spikes excluded). The values were read from the workbook and recomputed
independently:

- The weighted mean recovery R̿ = 0.748871 and χ² = 40.97 > χ²₀.₀₅,₁₉ =
  30.14 (Eq. 16.1–16.2) follow from the 20 mean recoveries and their
  uncertainties (sheet "Trueness", CF16:CG35).
- The recoveries are not compatible, so s(R_m) = 0.087552 is added:
  u(R̄) = √((√Σu²(R_k)/N)² + s²(R_m)) = 0.096291.
- The recovery differs from 1: t = 2.608 > 2.093 (ν = 19).
- For a single result of 10 mg/kg: c = 13.3534 mg/kg, u = 1.84285 mg/kg
  (precision 0.66932, trueness 1.71701) and U = 3.857 mg/kg with k = 2.093.
  This is the row "Sample 10 [1]" of the sheet "Analysis sequence".

The spreadsheet's ν is the minimum of the ν of the components (19), not
Welch–Satterthwaite. The program reproduces that with `coverage_dof`.

**F71. Bettencourt da Silva (2026), text against its supplement
(class b).**

- Section 3.2 reports (13.4 ± 3.9) mg/kg "for k = 2.01". The supplement gives
  k = 2.093 (ν = 19), and 3.9 follows only from that value:
  2.01 × 1.843 = 3.70 would round to 3.7.
- Section 3.1 gives s_r = 0.238 (ν = 56) and s_I = 0.0685 (ν = 82) for the pH
  example. That would make s_r larger than s_I by a factor of 3.5, while the
  text says that "no significant difference is observed" between them.
- Supplement 03 settles it. Every row of "Analysis sequence" uses
  s_r = 0.023773 and s_I = 0.068460 (columns BH, BI), so s_r = 0.0238 is
  meant.
- The precision term of a duplicate, √(s_I² − s_r²/2) = 0.066364, and
  k = 2.0032 for ν = 56 follow from these values.
- The values without the control standards (s_r = 0.229, s_I = 0.0573) are
  presumably 0.0229 and 0.0573. Supplement 04 is truncated, so this could not
  be checked.

**F72. Bettencourt da Silva (2026) — absolute precision of a
recovery-corrected result (class a).**

- For relative precision the spreadsheet uses s = s′·c at the corrected value
  c = x/R̄. That is the correct propagation.
- For absolute precision (interval I, s_I = 0.075185 mg/kg on the
  measured-value scale) it uses s_I itself, not s_I/R̄.
- At x = 0.1 mg/kg this gives (0.13 ± 0.16) mg/kg, the value printed in the
  paper. The propagation for y = x/R̄ gives u = √((0.075185/0.748871)² +
  0.01717²) = 0.10186 mg/kg and U = 0.21 mg/kg: a relative expanded
  uncertainty of 160 % instead of 121 %.
- This is the omission already found in MUPR Eq. (B6.8) (F17), here carried
  into the software. The program divides absolute components by R̄ (D18).

**F73. Bettencourt da Silva (2026) — mean recovery and its uncertainty
(class c, method).**

- R̄ is the weighted mean of Eq. (16.1), which the MUPR footnote to Eq. (8)
  allows. Its uncertainty, however, is the arithmetic-mean form of Eq. (12),
  √Σu²(R_k)/N = 0.04008.
- The uncertainty of the weighted mean itself would be
  (Σ1/u²(R_k))^(−1/2) = 0.00996.
- One test (SS95(SP1), spiked at 0.1 mg/kg, u = 0.751) contributes 0.0375 of
  the 0.0401 but has almost no weight in R̄. Without it √Σu²/N = 0.0141.
- With s(R_m) added, the three consistent choices give at 10 mg/kg:
  - spreadsheet (weighted R̄, Eq. 12 u): 13.35 mg/kg, U = 3.86 mg/kg;
  - Eq. (8)–(12) throughout (arithmetic R̄ = 0.76307, as in the program):
    13.10 mg/kg, U = 3.72 mg/kg;
  - weighted R̄ with its own uncertainty: 13.35 mg/kg, U = 3.57 mg/kg.
- The program had no weighted mean recovery; D54 adds it, with the
  uncertainty of the weighted mean itself.

**Implications for the article.**

- The closest tool in chemistry is a spreadsheet by the author of the
  guidance it implements. Recomputing one published example from its
  supplement found one text–software discrepancy and two departures from the
  guide's equations.
- This supports the article's argument that each implementation should be
  checked automatically against published examples, and that such checks
  should be repeatable by anyone.
- The Mathmet figures (54 % of tools with any validation evidence; 20 %, 6 %
  and 31 % with JCGM 102 support) quantify the gap in the wider landscape.

**D54. Weighted mean recovery and given recoveries.**

- `recovery.mean = "weighted"` combines the tests by R̿ = Σ(R_k/u²)/Σ(1/u²)
  (MUPR Eq. 16.1, allowed by the footnote to Eq. 8). The uncertainty is that
  of a weighted mean, u(R̿) = (Σ1/u²)^(−1/2).
- The spreadsheet's combination, R̿ with the Eq. (12) uncertainty (F73), is
  deliberately not offered: it pairs an estimator with the uncertainty of
  another.
- s(R), the significance test (ν = N − 1 with s(R)), the correction and the
  χ² test are unchanged. The default stays the arithmetic mean of
  Eq. (8)–(12), so existing projects give the same results.
- A new test type `given` takes a recovery and its standard uncertainty
  evaluated elsewhere (`recovery_percent`, `u_percent`), e.g. the mean
  recoveries of a validation spreadsheet.
- The ν-dependent weights of Mateos et al. (2020) (F46) remain outside the
  program.

Two library projects take the 20 recoveries of Supplementary Material 06:
`bettencourt2026-fluoranthene-weighted` and `-arithmetic`. Their expected
values are recomputed by an independent script. R̿ = 74.887 %, χ² = 40.973
and s(R) = 8.755 % agree with the workbook to all printed digits. The
expanded uncertainties at 0.1 and 10 mg/kg are:

| Variant | 0.1 mg/kg | 10 mg/kg |
|---|---|---|
| weighted | 0.213 | 3.575 |
| arithmetic | 0.209 | 3.724 |
| spreadsheet | 0.161 | 3.857 |

The report, the app's recovery form (mean: arithmetic or weighted; test type
"recovery with its uncertainty") and guide chapters 5 and 7 describe the
option. The library has 205 projects and the workspace 180 tests.

## 2026-10-27 (session 19) — Open-access papers: Suncal, the new definition, cg-18, conformity

Open-access papers on the reading list were downloaded where the publisher
serves the PDF directly:

- Possolo (2025);
- Fritsch (2019);
- Shirono et al. (2022, parts 1 and 2);
- from OSTI (public reports): the Suncal paper (Delker, *NCSLI Measure*
  13(3), 2021), the Suncal software-QA slides (NCSLI 2021) and the slides on
  guard bands under process bias (Delker & Peguero, NCSLI 2022).

Springer, De Gruyter, MDPI and Taylor & Francis did not return a PDF to a
plain request. Those papers are left for the author to download. The
comparison is in `literature-review.md` §2–3.

**Suncal (Delker 2021).**

- The closest competitor for calibration laboratories:
  - GUM solved symbolically, with MCM in parallel and the GUM validity
    check of DEM-ES-010;
  - several outputs with joint densities;
  - units;
  - ANOVA and autocorrelation of measured data;
  - curve fits with prediction bands;
  - decision risk with TUR-based and risk-based guard bands;
  - calibration intervals.
- Its software QA is a graded approach. Requirements are traced to
  automated black-box tests against GUM and TN 1900 examples, with the
  tolerance set by the published significant figures. This is the same
  policy as the library's `expected` blocks (D15).
- It does not cover chemistry top-down, PT, sampling or QC charts. It has no
  mobile version and is in English only.

**F28 confirmed independently.** Delker (2021, footnote 1) states that
TN 1900 "reported the wrong answer for both value and uncertainty" of the
airspeed example because the factor 2 was left out of the equation. That is
finding F28, made here from the equation and the printed values (v = 57.48
against 40.64 m/s, ratio √2). The Suncal result, (57.49 ± 0.67) m/s for
95 %, is close to the library project: 57.47 m/s, u = 0.348 m/s,
1.96u = 0.68 m/s, Monte Carlo interval [56.81, 58.17] m/s.

**F74. Delker (2021), airspeed example — inputs exchanged (class b).** The
text lists Δp = 14.7 psia ± 0.3 psia and p_a = 8.0 inches H₂O ± 0.1 inches
H₂O. In Kline & McClintock (1953) and TN 1900 E4 it is the other way round:
the pitot pressure difference is 8.0 in H₂O (1.993 kPa) and the atmospheric
pressure 14.7 psia (101.4 kPa). The printed result, 57.49 m/s, follows only
from the latter: √(2 · 1992.7 · 287.06 · 292.83/101 353) = 57.49 m/s. With
the inputs as printed, v would be 2 924 m/s, about 50 times larger.

**Possolo (2025).** The JCGM presented a new definition of measurement
uncertainty for public discussion (July 2025): "the doubt about the true value
of the measurand that remains after making a measurement", "described fully
and quantitatively by a probability distribution". It separates what
uncertainty is from how it is evaluated and expressed. The glossary (chapter
8, EN and TR) now notes it beside VIM 2.26.

**Gaps found, candidates for the next sessions.**

- *cg-18 §8, uncertainty of a weighing result in use* (Fritsch 2019):
  - U(W) = k√(α² + β²R²);
  - the global uncertainty U_gl = U(W) + |a₁|R ≈ α_gl + β_gl·R, with the
    error function of D52;
  - minimum weight m_min = U/TOL and, with a safety factor,
    m_min,SF = α·SF/(TOL − β·SF);
  - the safe weighing range.

  Examples H1 and H2 of cg-18 give the values needed to validate it.
- *TUR-based guard bands* (Suncal; Delker & Peguero 2022): the RSS guard
  band and Dobbert's managed guard band ("Method 6", PFA ≤ 2 % for any
  in-tolerance probability). The conformity module has the JCGM 106 guard
  bands and the guard band for a target consumer risk, but not these
  calibration-practice rules (ANSI/NCSL Z540.3).
- *Economic optimisation of the acceptance interval* (Shirono et al. 2022):
  a later extension of the conformity module, with the summary tables as
  test cases.

## 2026-10-27 (session 20) — Uncertainty of a weighing result in use and minimum weight (cg-18 7.4, 7.5, G)

**D55. `error_function.in_use`.** The core functions follow cg-18 7.4.1–7.4.4
for the terms of the uncertainty in use:

- the absolute term per interval, α_W² = d₀²/12 + d²/12 + s² (7.4.1-6);
- the relative terms:
  - u(a₁) of the fit (C2.2-16d);
  - temperature (7.4.3-1);
  - buoyancy (7.4.3-4 or -5);
  - adjustment (7.4.3-6);
  - tare from the slopes between the test points (7.4.4-4, -5);
  - creep and hysteresis (7.4.4-7, -9);
  - eccentricity taken in full (7.4.4-10).

They give u²(W) = α_W² + β_W²R² (7.4.5-2) and U(W) = k·u(W), with k = 2 by
default (7.5.1-2b). The linear forms per interval (7.5.2-3d, -3f) and the
global uncertainty U_gl(W) = U(W) + |a₁|R in its linear form (7.5.2-3a, -3e)
follow. The minimum weight is R_min = α_gl/(Req − β_gl) (G-7) and
R_min,SF = α_gl·SF/(Req − β_gl·SF) (G-9), searched interval by interval for
multi-interval instruments.

Design choices:

- The block needs the straight line through zero, E = a₁R, which 7.5.2-3e
  prescribes. With a constant term, u²(E_appr) is not of the form α² + β²R².
- The term a₁²u²(R) of C2.2-16d is neglected, as the guide does (footnotes
  10–12).
- A reading equal to Max_i belongs to interval i (Max_{i−1} < R ≤ Max_i).
- Only the uncertainty of the general weighing result W is given. W*
  (7.4.5-1a, conditions of the calibration) differs only in the eccentricity
  term and the environmental terms.

The report has a section with the intervals, the relative terms, the linear
forms and the minimum weight (EN and TR); the app shows the same. Four library
projects reproduce H1.4/A, H1.4/B, H2.4/A and H2.4/B from the test points and
the repeatability readings. Their generator recomputes every printed value
independently and requires agreement except for the two findings below.

The fits behind the examples were identified by recomputation:

- H1/A: the 7.1.2-5e budget, a₁ = 6.7096·10⁻⁶, u(a₁) = 1.2416·10⁻⁶.
- H1/B and H2/B: 7.1.2-5c.
- H2/A: the conservative 7.1.2-5d.

All four use uncorrelated weights p_j = 1/u²(E_j) (C2.2-18b). The text does not
say which budget each fit uses.

**F75. cg-18 H2.4/A — first-order U(W) of intervals 2 and 3 (class b).**

- The table prints U(W) = 10.190 g + 3.434·10⁻⁴(R − 12 000 g) and
  20.311 g + 3.923·10⁻⁴(R − 30 000 g).
- 10.190 and 20.311 g are the global uncertainties at 12 000 and 30 000 g,
  U(W) + |a₁|R: 8.129 + 2.060 and 15.158 + 5.151 g.
- U(W) itself is 2√(9.917 + 4.589·10⁻⁸·12 000²) = 8.129 g and 15.16 g.
- The slopes and the global lines are right.
- In H2.4/B, where a₁ = 0, both lines coincide and the printed 6.616 and
  11.951 g are right, which confirms the reading.

**F76. cg-18 H1.4/B — tare term (class b).**

- The errors 0, 0, −0.1, 0, −0.1 mg at 0, 50, 100, 150, 220 g give slopes
  q_E = 0, −2·10⁻⁶, +2·10⁻⁶ and −1.43·10⁻⁶.
- 7.4.4-5 then gives (q_E,max − q_E,min)/√12 = 4·10⁻⁶/√12 = 1.155·10⁻⁶. The
  guide prints 5.774·10⁻⁷ = 2·10⁻⁶/√12, as if max|q| − min|q| were taken.
- With the formula, β_W² = 7.432·10⁻¹² instead of 6.433·10⁻¹², the U_gl slope
  is 4.851·10⁻⁶ instead of 4.479·10⁻⁶, and the minimum weight 0.0728 g
  instead of 0.0727 g.
- In H1/A and H2/A, where all slopes have one sign, both readings agree with
  the printed values.

Minor points:

- H1/B and H2/A print a₁ without its sign (both are negative).
- H1/B prints the eccentricity term as 1.154·10⁻⁶; 0.0002/(100√3) =
  1.1547·10⁻⁶.
- H1/A and H1/B print α_W² as 1.467 and 1.466·10⁻⁸ for the same d and s;
  the value is 1.4663·10⁻⁸.

The library has 209 projects.

## 2026-10-27 (session 20, addendum) — Classes of F72, F75, F76; preserving the evidence

**Classes corrected.** Under D12, class (a) is intermediate rounding, (b) a slip
without effect on the result and (c) an inconsistency affecting a printed
result.

- **F72** is class **c**, not a: the printed (0.13 ± 0.16) mg/kg becomes
  (0.13 ± 0.21) mg/kg.
- **F75** is class **c**: the printed first-order U(W) of H2.4/A intervals 2
  and 3 is wrong, although the global lines and the minimum weight are right.
- **F76** is class **c**: β_W², the U_gl slope and the minimum weight of
  H1.4/B change slightly.

The class labels of all findings are to be audited against D12 before
submission. Some earlier entries use (a) for printed values that are not
rounding effects, e.g. F47–F49.

**Evidence kept in the repository** so that nothing needed for the article is
lost with the temporary working area:

- the raw data and scripts of the literature search
  (`docs/research/search-2026-10/`);
- the scripts behind D53/F71–F73, F63 and F70 (`tools/research/`);
- the library generators (`tools/generators/`);
- the provenance of every document read (`docs/research/sources-provenance.md`);
- a generated index of all findings and decisions
  (`docs/research/findings-index.md`).

Licensed documents and their text extracts remain outside the repository.

## 2026-11-07 (session 21) — New document folder; JCGM 100:2008/Amd.1:2026

The author moved all papers and reference documents to a new Google Drive
folder (92 files, `sources-provenance.md`). The previous folder is no longer
shared. The inventory and the order of use are in `drive-inventory-2026-11.md`.

**D56. Second-order term of the estimate (JCGM 100:2008/Amd.1:2026).**

- Amendment 1 of the GUM adds note 1 to 4.1.4: when the nonlinearity of f is
  significant, a Monte Carlo method can be applied, or higher-order Taylor
  terms "must be included in the expression for y". For independent normal
  inputs the next term is ½Σ ∂²f/∂xᵢ² u²(xᵢ). Equation (H.10) generalizes it
  to ½ΣΣ ∂²f/∂xᵢ∂xⱼ u(xᵢ, xⱼ).
- The amendment also rewrites H.1.7: the term is zero for the gauge block, so
  only the variance terms of the 5.1.2 note matter there.
- The program now always evaluates the term (`second_order_estimate_term`).
  With `higher_order` it is added to y and the interval is centred on the
  corrected estimate. Otherwise a warning `nonlinear_estimate` is given when
  the term exceeds u_c(y)/10.
- The threshold of a tenth of u_c is the program's choice: such a shift
  changes the second significant digit of a result reported with u to two
  digits.
- The variance terms of the 5.1.2 note stay restricted to independent inputs.
  The estimate term uses the correlations (H.10).

Effect on the library:

- In JCGM 101 9.4 (comparison loss δY = X₁² + X₂², higher-order terms on)
  the GUM estimate becomes 50, 150 and 2550·10⁻⁶ for x₁ = 0, 0.010 and 0.050.
  These are the analytic means, which MCM reproduces. Table 8 of JCGM 101:2008
  prints 0, 100 and 2500·10⁻⁶, which 9.4.2.2.8 itself calls invalid. The
  three projects now check the analytic estimates.
- GUM H.1: the term is 0 (core test), as Amd.1 H.1.7 states.
- EA-4/02 S4 and S13: the term is 0 (products of independent inputs).
- Without higher-order terms the warning now appears for:
  - NUM §3 ratio a/b·c (term 0.30 u_c);
  - TN 1900 E3, the falling-ball viscometer (0.125 u_c);
  - the correlated JCGM 101 9.4 cases (0.5 and 0.1 u_c).

  Their printed results are first-order, so the expected values do not
  change.

**D57. Higher-order terms for correlated inputs.**

- JCGM 100:2008 gives the variance terms of the 5.1.2 note for independent
  inputs only. The program refused `higher_order` with correlations, and
  GUM-5 Example 16 (16.4.1.1) does not apply GUF2 to the correlated
  reflection coefficients for the same reason, while noting that the
  calculation is possible [85].
- For normal inputs with covariance matrix Σ the expansion to third order
  gives u² = cᵀΣc + ½tr((HΣ)²) + Σ c_l f_ijk Σ_li Σ_jk (Mana & Pennecchi,
  *Metrologia* 44 (2007) 246). For independent inputs this is the 5.1.2
  note.
- The program now uses it. For the comparison loss with r = 0.9 it gives
  u = 67.27, 120.52 and 504.50·10⁻⁶. These are exactly the analytic values
  of column A of GUM-5 Table 16.2 (67, 121, 505) and agree with MCM (67, 121,
  504). Three new projects
  `jcgm101-9.4-comparison-loss-x0n0-correlated-higher-order` check them.

**GUM-5:2026, Examples 7 and 16** reproduce here without change:

- **Example 7**, mass calibration, Table 7.2: GUF1 1.2340, 0.0539,
  [1.1285, 1.3395] mg; GUF2 0.0750, [1.0870, 1.3810] mg; MCM 0.0755 mg; the
  estimate term is 0.
- **Example 16**, Table 16.1: GUF2 estimates 50/150/2550·10⁻⁶, as with D56,
  and the GUF2 intervals [−48, 148], [−70, 370], [1566, 3534]. The program
  gives [−48, 148], [−69, 369], [1565, 3535]; the guide rounds u to
  112·10⁻⁶ and 502·10⁻⁶ before multiplying by 1.96.
- GUM-5 calls the use of the first-order estimate with the 5.1.2 variance
  terms "inconsistent working" (7.3.2). It states that the effect of
  higher-order terms on the estimate "is not taken into account in
  JCGM 100:2008" (16.3.1.5), which Amd.1 corrects.

GUM-5 is added as a source of the JCGM 101 9.3 and 9.4 projects. The library
has 212 projects.

**GUM-5:2026, new library projects.** `tools/generators/gum5.py` writes the
examples not yet in the library. It recomputes each printed value and asserts
the agreement:

- Example 3 (molar mass of glucose): M_r = 180.1557, u = 0.0038.
- Example 14 (²⁰⁷Bi decay): A₁ = 10.810 kBq, u = 0.054 kBq, and Table 14.1
  of the linearization check to ±0.0006 kBq.
- Example 15 (wire rope): F₀ = 10 005.7 kN, u = 9.9 kN, U = 19.4 kN.
- Example 1 (pH):
  - two-point interpolation at 25 °C: 7.0002, u = 0.0041;
  - fully correlated standards: u = 0.0051;
  - temperature interpolation: two variants, see F78.

Examples 6, 8 and 13 equal JCGM 101 9.2 and 9.5 and JCGM 102 9.5, which are
in the library; GUM-5 is added as their source. The three projects
`jcgm101-9.4-comparison-loss-x0n0-correlated` said that second-order terms
are not available for correlated inputs; the sentence now refers to D57.

**F77. GUM-5 Example 15 — Monte Carlo standard deviation (class c).**

- 15.3.1 assigns to F a t-distribution with mean 10 005.7 kN, scale
  u(F̄) = s/√6 = 0.7 kN and ν = 5. For this model the MCM standard deviation
  is then √(u_c² − u²(F̄) + u²(F̄)·ν/(ν − 2)) = 9.93 kN. The program's MCM
  gives 9.93 kN (10⁶ trials).
- 15.5.2 prints 10.1 kN and the interval [9986.0, 10 025.3] kN, half-width
  19.6 kN.
- 10.14 kN results if the scale is the standard deviation of one test,
  s = 1.75 kN, instead of that of the mean.
- The conclusion (GUF valid) is unaffected. The difference 9.9 against
  10.1 kN that 15.6.1 attributes to the shape of the PDF is, however, this
  input inconsistency.

**F78. GUM-5 Example 1 — pH values and uncertainties (class c).**

- 1.9.1 obtains pH_X,T1 = 7.0002, pH_X,T2 = 7.0161 and pH_X = 7.0043 by the
  third interpolation, which the program reproduces. It then gives
  "pH_X = 7.0109, u(pH_X) = 0.0041"; 7.0109 does not follow from the data.
  1.10.3.5 repeats 7.0109 for the result of the 25 °C data of 1.8, which
  give 7.0002.
- For the temperature case 1.7.1 assumes all inputs independent. That gives
  u = 0.0032: the interpolation in temperature averages the independent
  certified values at 20 and 25 °C. The printed 0.0041 results when the
  values of each standard at the two temperatures are fully correlated
  (0.0041). Both variants are library projects.
- 1.10.2.2 states that with the uncertainties of the pH standards set to
  zero u(pH_X) becomes 0.0040, and that repeating the potential measurements
  would reduce u. The reverse holds. Without the standards' uncertainties
  u = 0.0006, and without the potentials' uncertainties u = 0.0040. The
  standards contribute 0.0038 and 0.0013 of the 0.0041 (1.10.3.5 lists
  these contributions itself).


## 2026-11-07 (session 21, continued) — GUM-5 Example 2; ensembles in ν_eff

**GUM-5:2026 Example 2 (benzo[a]pyrene, internal standard).** The budget of
Table 2.2 reproduces: m_E = 0.014 03 ng, u² = 4.08·10⁻⁶ ng² with covariances
and 3.14·10⁻⁶ ng² without, r(f, m_ISE) = −0.54, r(A_E, A_ISE) = −0.48 and
ν_eff = 5.20 by G.2b. GUM-5 eq. (2.3) as printed,
Σ_i Σ_j r_ij² c_i² c_j² u_i² u_j²/ν_i, gives 4.81. The MCM of 2.4.2 also
reproduces (`tools/research/gum5/ex2_mcm.py`): 9.32·10⁶ of 10⁷ draws kept,
median 0.0142 ng, shortest 95 % interval [1·10⁻⁷, 0.0321] ng against the
printed [≈ 0, 0.032] ng.

**D58. Ensembles in the Welch–Satterthwaite formula.**

- A model may declare `ensembles`: groups of inputs evaluated from the same
  data with a common finite ν. Each ensemble is one component of the G.2b
  denominator, with variance Σ_{i,j∈E} c_i c_j u(x_i, x_j) and that ν
  (Willink, *Metrologia* 44 (2007) 340, §4.1.1, "Result 2"; GTC 1.5.1
  `real_ensemble` and `welch_satterthwaite`, read in the PyPI package).
- For a single ensemble the result is exactly ν whatever the correlation, as
  it must be: the sample covariance matrix of paired means has a Wishart
  distribution, so cᵀSc ~ cᵀΣc·χ²_ν/ν. A core test checks this for
  r = −0.9 … 0.95.
- The warning that G.2b is not valid for correlated inputs is now raised per
  pair: only for a correlation between inputs that are not both of infinite
  ν and not in a common ensemble (GTC does the same). Before, any correlation
  in a model with a finite ν raised it.
- The members of an ensemble must have the same finite ν; the model is
  rejected otherwise. The report lists each ensemble below ν_eff.

**F79. GUM-5 Example 2 — ν_eff for correlated inputs (class c).**

- 2.4.1.3 uses eq. (2.3), attributed to Willink (2007), and obtains
  ν_eff,r = 4.8, k = 2.6, U = 0.0052 ng. The program reproduces 4.81 with
  that formula.
- A_E and A_ISE are the means of the same three paired injections (2.3.4)
  and their covariance is estimated from the same data, so they form an
  ensemble with ν = 2 in Willink's sense. Their joint component is
  3.97·10⁻⁶ ng², 97 % of u². ν_eff is then 2.11, k = 4.10 and
  U = 0.0083 ng.
- Eq. (2.3) cannot be general for such inputs. For one ensemble of two
  components with equal shares and r = 0.5 it gives 3.6ν, although the
  exact value is ν. The asymmetric form, with ν_i but not ν_j, also
  matters: with independent variance estimates and known r, the delta
  method gives Σ_i (c_i u_i Σ_j r_ij c_j u_j)²/ν_i, which here is 3.35.
- The printed interval [0.009, 0.019] ng is 3.2 times narrower than the
  MCM interval. GUM-5 attributes the difference to the t-distribution with
  ν = 1 and the truncation (2.6.2). With the ensemble ν the GUF interval
  becomes [0.0057, 0.0223] ng. Part of the gap is the ν_eff, not only the
  shape.
- To check before submission: the text of Willink (2007), §§3–4. GTC is
  the only reading here, and the paper may state eq. (2.3) for another
  case, e.g. independent variance estimates.
- *Coverage (2026-11-08, review item 1; `tools/research/review/f79_coverage.py`, 4 × 10⁵ simulated data sets
  of three paired injections with the printed means, standard deviations and r).* With ν fixed at the values of
  the printed budget, the GUF interval covers 89.3 % with ν = 4.81 (eq. 2.3) and 96.0 % with ν = 2.11 (ensemble),
  as the reviewer found. When ν is recomputed from each data set, as a laboratory would, the coverage is 94.2 %
  with eq. (2.3) (median ν 4.5, quartiles 2.6–6.6), 93.4 % with the ensemble rule (median 2.15) and 93.6 % with
  G.2b; the linearised model gives the same, so the shortfall is that of the Welch–Satterthwaite approximation
  with one dominant component of two degrees of freedom, not of the nonlinearity. The case for the ensemble
  rule is its derivation (the block c^T S c has exactly ν = 2), not a better coverage. F79 is therefore
  reclassified as a method difference (m, open until Willink 2007 is read), not as a class-c inconsistency.
  The per-injection cross-check the reviewer proposed (m_E for each injection, s/√3) needs the three pairs of
  areas, which GUM-5 does not print.
- Wording: "a strong linear relationship was observed between the areas"
  (2.3.4) refers to r = −0.48 from three pairs. A negative correlation
  between analyte and internal-standard areas of the same injection is
  unusual, since the internal standard is meant to cancel injection
  variation. This is not an error, only noted.

Library projects:

- `gum5-e2-benzo-a-pyrene`: G.2b as printed, ν_eff = 5.2, k = 2.5.
- `gum5-e2-benzo-a-pyrene-ensemble`: ν_eff = 2.11.
- Both have no MCM, since there is no joint t-distribution for a scalar
  model. That is a candidate extension (see status.md).

The library has 221 projects.

**GUM-5:2026 Example 10 (conformity of suspended particulate matter, lognormal prior).**

The prior is lognormal with µ = −2.325 and σ = 0.434 for ln ρ. Its quantiles
0.042 and 0.229 mg/m³ match Figure 10.1. T_U = 0.2 mg/m³ and the relative
uncertainty is 7 %.

**D59. Lognormal process PDF, relative uncertainty in global risks, posterior p_c.**

- `process.distribution = "lognormal"` with `meanlog` and `sdlog`.
- With `u_relative`, global risks use a measuring-system PDF h(η_m | η)
  that is normal with standard deviation u_rel·|η|, proportional to the true
  value. That is a PDF of η_m for every η, as JCGM 106 9.5.1 requires.
  Before, the program refused global risks with `u_relative`. A required
  consumer's risk (`target_consumer_risk`) still needs a fixed u.
- `posterior: true` (conformity project with a process) computes p_c from
  the posterior g(η | η_m) ∝ g₀(η)·h(η_m | η), with the process PDF as
  prior and a normal likelihood of standard deviation u. That u is
  u_rel·η_m, the value at the result (GUM-5 10.6.4.3; JCGM 106 6.2,
  Annex A).
- A test checks that a flat prior gives the normal p_c back.
- The app offers the lognormal PDF and the posterior switch.

**F80. GUM-5 Example 10 — joint PDF and statements on specific risks
(modelling; class to be decided in the D12 audit).**

1. **Joint PDF.** The R code of 10.6.3.1 writes the joint PDF as
   g₀(ρ)·N(ρ̂; ρ, (0.07ρ̂)²): the standard deviation depends on the measured
   value, not on the true value. That is not a conditional PDF of ρ̂ given
   ρ, and its integral is 1.005, hence the constant C.
   - This form (`tools/research/gum5/ex10_risks.py`, mode `hat`) reproduces
     every printed global risk. A_U = T_U: 0.498 % and 0.909 % (printed
     0.5 % and 0.9 %). A_U = 0.17: 0.0020 % and 5.78 % (0.002 %, 5.8 %).
     A_U = 0.22: 1.69 % and 0.115 % (1.7 %, "smaller than 0.1 %").
   - With the conditional PDF, standard deviation 0.07ρ, the risks are
     0.579 % and 0.739 %; 0.0103 % and 5.37 %; 1.80 % and 0.055 %. The
     library projects use these and quote the printed ones.
   - The two forms differ by up to a factor 5 for the small consumer's risk
     at A_U = 0.17. The statement "A_U ≤ 0.17 mg/m³ for a consumer's risk of
     0.002 %" therefore depends on this choice.
2. **"At least 0.22 for a producer's risk smaller than 0.1 %"** (10.6.3.4).
   With the printed form R_P(0.22) = 0.115 %; 0.1 % needs A_U ≈ 0.223. This
   is rounding of A_U (class a).
3. **Specific risks.** The likelihood with u = 0.07·ρ̂ is the usual one and
   the program reproduces it: producer's risk 11.33 % at ρ̂ = 0.225 (printed
   "about 11 %") and consumer's risk 14.26 % at 0.190.
   - 10.6.4 adds that the posterior is "essentially determined by the
     likelihood", so that frequentist risks "would be very close". Near T_U
     the normal PDF alone gives 22.6 % and 5.6 %. The limit lies in the
     upper tail of the prior, where it falls by a factor of about 3 over
     0.19–0.23 mg/m³.
   - The sentence holds for the body of the distribution, not for the
     results the figure is about.

Library projects:

- `gum5-e10-tspm-global-risks-shared-risk`, `-acceptance-0.17` and
  `-acceptance-0.22`;
- `gum5-e10-tspm-specific-risks` (posterior).

The library has 225 projects.

**GUM-5:2026 Example 12 (between-bottle homogeneity, Bayesian hierarchical model).**
Table 12.2 reproduces: SS 2.92·10⁻⁶ and 1.96·10⁻⁵, MS 3.25·10⁻⁷ and
4.90·10⁻⁷ (cmol/mol)². MS_between < MS_within.

**D60. Homogeneity without σ_pt; u*_bb; Bayesian between-unit standard deviation.**

- The homogeneity section no longer needs σ_pt. Without it the ISO 13528
  criteria are not evaluated, as for a reference material study.
- MS_between, MS_within and u*_bb = √(MS_within/m)·(2/ν_within)^¼
  (Linsinger et al. 2001; ISO Guide 35) are always given. Here
  u*_bb = 1.481·10⁻⁴ cmol/mol (0.035 %).
- `homogeneity.bayes` evaluates the model of GUM-5 (12.1)–(12.4), with
  half-Cauchy priors for τ and σ and a normal prior for µ. B_i and µ are
  integrated analytically: the group means are N(µ, τ² + σ²/m), the
  within-group sum of squares is σ²χ²_{g(m−1)}, and µ is normal-conjugate.
  The posterior of (τ, σ) is then tabulated on a 3001 × 1001 grid, with
  quadratic spacing in τ and logarithmic spacing in σ, so no MCMC is needed.
- Comparison with Stan (12.4.5):

  | | program | Stan |
  |---|---|---|
  | τ mean | 1.356·10⁻⁴ | 0.00014 |
  | τ s.d. | 1.07·10⁻⁴ | 0.00011 |
  | τ 2.5 % | 5.2·10⁻⁶ | 0.00001 |
  | τ 97.5 % | 3.97·10⁻⁴ | 0.00040 |
  | σ mean | 6.885·10⁻⁴ | 0.00069 |
  | σ s.d. | 7.2·10⁻⁵ | 0.00007 |
  | σ 95 % interval | [5.64, 8.46]·10⁻⁴ | [0.00056, 0.00085] |
  | µ | 0.425144 | 0.42514 |

- Table 12.3 HPD: τ/µ [0, 0.0008], σ/µ [0.0013, 0.0020]. The median of τ is
  1.13 µmol/mol (printed 1.1). An independent numpy grid gives the same
  values (`tools/research/gum5/ex12_posterior.py`).

**F81. GUM-5 Example 12 — mode of τ and likelihood (12.5) (classes c and b).**

1. **Mode of τ (class c).** 12.4.8 prints "the mode of the posterior of τ
   is 0.3 µmol mol⁻¹". The marginal posterior density of τ is largest at
   τ = 0. MS_between < MS_within, so the likelihood decreases in τ, and the
   half-Cauchy prior is largest at 0. The function `getmode` of 12.5.2
   returns the most frequent exact value of the draws. For continuous MCMC
   output all draws are distinct, so it returns the first draw, and
   0.3 µmol/mol is an arbitrary draw. 12.5.2's remark that "even using τ = 0
   could be justified" agrees with mode 0. Mean and median are not affected.
2. **Likelihood (class b).** (12.5) writes y_ij | µ, τ, σ ~ N(µ, τ² + σ²),
   as if the 50 values were independent. The replicates of a bottle share
   B_i and are correlated: Cov(y_ij, y_ik) = τ². The Stan code (12.4.2) is
   hierarchical and correct, so the results are not affected.
3. **Note for the article.** The Bayesian mean τ = 1.36 µmol/mol is close to
   the classical u*_bb = 1.48 µmol/mol, which GUM-5 does not mention. Where
   "the classical analysis does not provide a solution" (12.1.3), the
   standard RM practice does give one.

Library project: `gum5-e12-between-bottle-homogeneity-bayes`. The library
has 226 projects.

**GUM-5:2026 Example 4 (gravimetric CO₂ in N₂ mixture, ISO 6142-1, multivariate LPU).**

- The library project `gum5-e4-gravimetric-gas-mixture` is a `multivariate`
  model with 25 inputs: 3 weighings, 5 atomic weights and 12 impurity
  fractions. Its 15 intermediates are the molar masses, the major
  components 1 − Σ impurities, MP₁, MP₂, m₁, m₂ and n_tot, and its outputs
  are the 8 amount fractions.
- The correlations of 4.3.1 (masses through r₁, molar masses through
  shared elements, mass balance of the parent gases) follow from the
  shared inputs and are not entered.
- The correlation matrix of the molar masses (4.3.4.6) reproduces exactly
  (0.825, 0.707, 0.960, …).
- A numpy check with central differences agrees
  (`tools/research/gum5/ex4_composition.py`).

**F82. GUM-5 Example 4 — Tables 4.2 and 4.6 (classes c and b).**

1. **Table 4.2 does not follow from Table 4.1.**
   - The averages of the seven differences are −152.0247, 93.4951 and
     717.2743 g; printed r̂ are −152.0243, 93.4951 and 717.2740 g.
   - The standard deviations of the means are 0.18, 0.40 and 0.42 mg;
     printed u_rpt are 0.4, 0.7 and 0.6 mg, which are not s either (0.49,
     1.07, 1.11 mg).
   - u(r̂) = √(u_rpt² + u_res²) is consistent within Table 4.2. Perhaps
     Table 4.1 is a rounded excerpt of other data.
   - Effect: with Table 4.1, m₁ is 0.5 mg larger. Table 4.2 is used, as in
     the guide.
2. **u(y_CO₂) (class c).** Recomputed 3.96 µmol/mol, which rounds to 4;
   printed 5 µmol/mol and u_rel 0.003 % (recomputed 0.0020 %).
   - The budget is dominated by the atomic weights of N (2.81), C (2.10) and
     O (1.56), then r₁ (0.73) and O₂ in the CO₂ gas (0.41).
   - u(y_N₂) = 4.72, printed 5, agrees with rounding.
   - Treating the major components as independent inputs does not change
     u(y_CO₂), because y is invariant to the normalization.
3. **y_H₂O (class b).** 0.2003 × 1.9 + 0.7996 × 0.010 = 0.389 µmol/mol;
   printed 0.379. u = 0.021 agrees, and u_rel 5 % holds for both values.
   This is likely a transcription slip.
4. **Correlations.** r(CO₂, N₂) is −0.854 (printed −0.86) and r(Ar, N₂)
   −0.552 (printed −0.50); also r(Ar, CO₂) 0.051 (0.04) and r(CO₂, O₂)
   −0.103 (−0.08).
   - The larger printed u(y_CO₂) cannot explain these; the source of the
     differences is not found.
   - The other five components, all estimates except H₂O, and the
     molar-mass correlations agree.

The library has 227 projects.

**GUM-5:2026 Example 9 (torque sensor, OLS, WLS and Bayesian slope).**

- Table 9.3 reproduces: OLS 1.01065 ± 0.00152 with ν_eff = 2.72 and
  [1.0055, 1.0158]; WLS 1.00849 ± 0.00077 and [1.0069, 1.0101].
- The Bayesian posterior (9.17) was evaluated by quadrature:
  - NI-Bayes 1.00921 ± 0.00106, [1.00701, 1.01121];
  - Inf-Bayes 1.00909 ± 0.00087, [1.00731, 1.01076].
  - Script: `tools/research/gum5/ex9_bayes.py`.
- Both estimators are linear in the means Y_i, so the library projects
  `gum5-e9-torque-slope-ols` and `-wls` are ordinary model projects.
  Their coefficients are written into the expression, with ν_i = n_i − 1
  on the inputs.
- The Bayesian slope (a product of scaled t-densities and a normal prior)
  is not a program feature. It is a candidate for a "calibration with
  unknown per-level variances" option.

**F83. GUM-5 Example 9 — ν_eff of WLS (class a).** 9.5.1.4 gives
ν_eff = 14 for WLS. G.2b gives 13.31 with the unrounded u(y_i), and 13.17
with those of Table 9.2. The interval at four decimals is the same.

The library has 229 projects.

**GUM-5:2026 Example 5 (GHG inventory, mobile machinery in agriculture).**

- The relative expanded uncertainties (95 %) of Table 5.1 are converted with
  k = 1.96. That reproduces Table 5.3 to four decimals (833.1844, 2.0329,
  57.3860, 1.2198, 0.0334, 0.0074 kt) and u = 835.16 kt.
- With shared activity data the increase of u² by (5.9) is 0.0345 kt², so
  u_cor = 835.161 71 against 835.161 69 kt.
- Library projects: `gum5-e5-ghg-inventory-agriculture` and
  `-shared-activity` (A₂ = A₃, A₅ = A₆ as one input). Both include an MCM
  check.

**F84. GUM-5 Example 5 — estimate, notation and data (classes a and b).**

1. **Estimate (class a).** Table 5.2 sums rounded contributions to
   4282.0409 kt. From Table 5.1 the model gives 4282.144 kt, because
   F₁ = 2.0438·10⁻² is rounded: E₁ = 1150.9806 kt corresponds to
   F₁ = 2.043 75·10⁻². u is unaffected at the printed digits.
2. **Notation (class b).** 5.4.14 defines "u_rel(A) = u_F/A"; it should be
   u_A/A.
3. **Data (noted, not an error).**
   - Table 5.1 also gives A₁ the same value as A₂ and A₃ (56 317.0920 TJ of
     gas oil), but with U_rel = 38.6 % instead of 1.6 %.
   - If the three lines share one activity, the CO₂ line carries an extra
     uncertainty that is not the activity's. The guide discusses only
     A₂ = A₃.
   - 5.4.5 quotes the inventory's U = 1635 kt; 1.96 × 835.16 = 1637 kt.

The library has 231 projects.

**GUM-5:2026 Example 11 (tumour section area from boundary pixels).**

- **Data.** The pixel coordinates are not tabulated in the guide. The 38
  boundary pixels were read from the grey cells of Figure 11.1 (left),
  rendered at 200 dpi. They match the text: 38 boundary pixels and 47
  interior pixels give the extreme areas 47 and 85 of 11.5.1, and the
  crude u = (85 − 47)/√12 = 10.97 ≈ 11.
- **Areas.** The parametric Fourier series fitted with t = cumulative chord
  length, normalized with the closing chord included, reproduce the areas
  of Table 11.1 to ±0.1 for n = 1–8: 65.12, 63.99, 64.15, 65.72, 65.72,
  65.27, 65.23, 65.38. Normalizing by t_m as written in 11.3.8 maps the
  last and the first point to the same t and is slightly worse.
- **MCM (10⁵ trials).** The 11.5.4 Monte Carlo for n = 6 gives 65.45 ± 1.55
  (printed 65.4 ± 1.6).
- Script: `tools/research/gum5/ex11_fourier_area.py`. No library project:
  the model is a least-squares fit inside the Monte Carlo loop, which the
  project format cannot express.

**F85. GUM-5 Example 11 — results, information criteria and text
(classes c and b; the numerical points rest on data read from the figure).**

1. **Reported result (class c).** 11.6.1 reports â = 65.0, u = 1.6 for the
   degree-6 MCM. 11.5.5 gives 65.4, and the recomputation gives 65.45.
2. **Neighbouring degrees (11.6.2).** Printed: n = 5 gives 65.3 ± 1.5 and
   n = 7 gives 65.0 ± 1.5. Recomputed: 65.93 ± 1.51 and 65.40 ± 1.57.
   - The MCM means lie 0.17–0.21 above the point estimates of Table 11.1
     for every degree.
   - A mean of 65.3 for n = 5 (point estimate 65.7) would be a shift of the
     opposite sign.
3. **Information criteria (class c).**
   - The printed AIC column equals exactly half of AIC = χ² + 2(4n + 2)
     when χ² is taken from the printed RMSR by (11.5), χ² = RMSR²(2m − 4n −
     2): 38.3, 23.1, 25.2, 23.4, 27.0, 29.8, 33.7, 37.2 against 38, 23, 25,
     23, 27, 30, 33, 37. The printed RMSR are about √2 times
     √(Σres²/(2m − 4n − 2)), i.e. they use half the degrees of freedom.
   - The printed BIC and AICc follow from neither form.
   - With the formulas as stated and the figure data, AIC is minimal at
     n = 6 and AICc and BIC at n = 4, not n = 2.
   - 11.4.4 ("curiously, the three information criteria all exhibit minimum
     values for n = 2") and the conclusion of 11.7.3 that RMSR saturation
     is better than the information criteria therefore rest on the
     computation, not on the data. Even with the printed numbers, AIC at
     n = 2 and n = 4 differs by 0.3.
   - To confirm with the original coordinates (compendium EMUE [1]).
4. **Text (class b).**
   - 11.3.2 gives 224 and 1840 pixels; the caption of Figure 11.1 gives 85
     and 585.
   - 11.3.8 takes the 38 midpoints from "figure 11.1 (right panel)",
     whereas 11.4.1 uses the left panel.
   - 11.6.1 refers to "figure 11.1 (centre)"; there is no centre panel.
   - 11.7.4 calls the 113 fine pixels "of dimension 0.35 × 0.35" while
     "taking each pixel as unit size".

All 16 GUM-5 examples have now been worked through: 13 as library
projects, Example 11 by script.

## 2026-11-07 (session 21, continued) — JCGM-WG1 News, December 2025: proposed definitions

The WG1–WG2 joint meetings discussed definitions for the next VIM:
measurement uncertainty, standard uncertainty, coverage interval, coverage
probability, expanded uncertainty, coverage factor, and relative standard
and relative expanded uncertainty. The July 2025 webinar had about 900
attendees; two thirds of 450 respondents were in favour.

- **Measurement uncertainty.** "Doubt about the value of the measurand that
  remains after making a measurement." The Possolo (2025) text said "true
  value". Note 1 now says "can be described" by a probability distribution.
- **Expanded uncertainty.** "Half width of a coverage interval symmetric
  about the measured value". VIM 2.35 defines it as k·u; k·u becomes a way
  to obtain it.

**D61. Monte Carlo: half-width of the interval symmetric about the
estimate.**

- `McmResult.expanded_about_estimate` is the q-th smallest |y_r − ỹ|, with
  q as for the coverage intervals, so that Pr(|Y − ỹ| ≤ U) = p. It is
  reported, with U/u, next to the probabilistically symmetric and the
  shortest interval, and is also given in JSON and in the app.
- Tests:
  - symmetric output: equals the half-width of the probabilistically
    symmetric interval (17.0 for JCGM 101 9.2.4);
  - Y = X², X ~ N(1, 0.5²): U = 2.0712 against the exact value by
    quadrature, and differs from the half-width of the probabilistically
    symmetric interval.
- For a skewed output the three intervals differ, and under the proposed
  definition only the new one is "the" expanded uncertainty. Worth a
  sentence in the article. GUM-5 Examples 2 and 10 report U = k·u next to
  asymmetric MCM intervals.
- Glossary (EN/TR) extended with the table of proposed definitions and
  their Turkish wording.

## 2026-11-07 (session 21, continued) — Eurachem/CITAC compliance assessment guide (2021)

**D62. Lognormal PDF for the measurand in conformity assessment.**

- `conformity.distribution = "lognormal"`: median equal to the measured
  value, s_G = u/|y| (Equation 2 of Annex A, Case 4), or
  s_G = √ln(1 + (u/y)²) with `exact_sdlog`.
- It is allowed in conformity projects of their own and in model projects,
  but not together with `dof` or `posterior`. The report states the PDF.
- A core test reproduces Annex A Table 1, with lognormal limits 61/164 and
  44/227 for u_rel = 0.3 and 0.5, and the Example B3 limit of 3.557 ng/g.

Library (`tools/generators/eurachem_compliance.py`, 5 projects):

- B1, nickel in steel: acceptance zone 16.164–17.836 % Ni; the batch at
  16.1 % is non-compliant, p_c = 84.1 %.
- B2, upper limit with the t-distribution, ν = 8: acceptance limit 204.09
  ng/g; the batch at 203.7 ng/g is compliant, exceedance probability
  93.4 %.
- B3, banned substance, u_rel = 35 %, in three variants:
  - lognormal, 3.557 ng/g;
  - lognormal with the exact s_G, 3.498 ng/g;
  - normal with u = u_rel·L = 0.7 ng/g, 3.151 ng/g.
  - The sample at 3.3 ng/g is compliant only under the lognormal PDF.

**F86. Eurachem/CITAC compliance guide 2021 — rounding and the normal
limits for a relative uncertainty (classes a, b and noted).**

1. **Rounding (class a).**
   - Example B1 gives the guard band as "1.64u ≈ 0.17 %"; 0.164 rounds to
     0.16.
   - Example B3 rounds 3.55 up to 3.6 and 3.148 up to 3.2; 3.148 rounds to
     3.1.
   - Table 1 uses k = 1.64: with k = 1.6449 the lognormal limit for
     u_rel = 0.5 is 227.6, i.e. 228, not 227.
   - The rounded B1 zone (16.2–17.8) holds 97.7 %, not 95 %.
   - No decision changes.
2. **Wording (class b).** The table of Example B2 states that the
   distribution "is assumed to be Normal", but the guard band uses the
   t-distribution with ν = 8.
3. **Normal limits for a relative uncertainty (noted, for the article).**
   - Table 1 and Example B3 give the normal acceptance limits as
     L(1 ± k·u_rel), with u taken at the limit (u = u_rel·L), whereas the
     lognormal limits L·exp(±k·s_G) apply the relative uncertainty at the
     measured value.
   - If u = u_rel·y at the measured value, a normal PDF needs
     L/(1 ∓ k·u_rel): 4.71 ng/g in B3. At 3.151 ng/g, u = 1.10 ng/g and the
     probability above 2 ng/g is 85 %, not 95 %.
   - The comparison "normal against lognormal" in Table 1 and Figure 5 thus
     mixes two uncertainty models. Part of the difference the guide
     attributes to the shape of the distribution comes from where u is
     evaluated.
   - The program applies `u_relative` at the measured value (JCGM 106 8.3.3,
     speed-limit example); the library's normal B3 variant enters
     u = 0.7 ng/g to reproduce the guide.

The library has 236 projects.

**F85, addendum — source data and the cause of the "curious" n = 2
(EMUE compendium 2021, Example E5.1).**

- **Data confirmed.** EMUE E5.1.5 lists the boundary pixels as (4, 2),
  (5, 2), (6, 2), (7, 2), (7, 3), (8, 3), (8, 4), …, (3, 3), (4, 3), with
  the origin at the centre of the bottom-left pixel. The 38 pixels read
  from GUM-5 Figure 11.1, shifted by (−1, −1) and traversed
  counter-clockwise from (4, 2), give exactly that sequence.
- **Areas.** Recomputed for n = 1–8: 65.12, 63.99, 64.15, 65.72, 65.72,
  65.27, 65.23, 65.38. EMUE Table E5.1.1 gives 65.11, 63.88, 64.21, 65.73,
  65.67, 65.25, 65.21, 65.38.
- **MCM.** EMUE gives 65.5 ± 1.6; the recomputation 65.45 ± 1.55. GUM-5
  11.5.5 gives 65.4 and 11.6.1 gives 65.0.
- **EMUE computes everything per coordinate and unweighted.**
  RMSR = √(S/(m − k)) and AIC = S + 2k, with S the residual sum of squares
  in pixel² units, m = 38 and k = 2n + 1. Recomputed per-coordinate values
  agree, e.g. n = 6: RMSR 0.26/0.27 (EMUE 0.26/0.29) and AIC 28/28 (EMUE
  28/28). The per-coordinate AIC minimum is at n = 2, as in EMUE.
- **GUM-5 merged the two coordinates inconsistently.**
  - Its RMSR is √(RMSR_x² + RMSR_y²): 0.96 = √(0.64² + 0.72²), 0.39 =
    √(0.26² + 0.29²).
  - Its AIC is S_x + S_y + 2(2n + 1): 38.5 for n = 1, 29.8 for n = 6. That
    is the total misfit with the parameter penalty of one coordinate.
  - Neither matches its own text (χ² weighted by 1/u₀², 2m data, 4n + 2
    parameters).
  - EMUE also gives the extreme areas as 48 and 86 (mean 67, u = 11.0);
    GUM-5 gives 47 and 85 (mean 66). The figure has 47 interior pixels.
- **Cause of n = 2.**
  - An information criterion needs −2 ln L. For a known standard deviation
    u₀ that is χ² = S/u₀² = 12 S. Using the unweighted S understates the
    misfit term by a factor of 12, so the parameter penalty dominates.
  - With χ² the criteria select n = 6 (AIC) and n = 4 (AICc, BIC). n = 6 is
    the RMSR choice of both documents.
  - The conclusion of GUM-5 11.7.3 and EMUE that RMSR saturation is better
    than the information criteria for small data sets is therefore not
    supported: the criteria were misapplied.
  - Class c for the article; it applies to both documents. The RMSR values
    of 0.26–0.29 at n = 6 are consistent with u₀ = 0.29, as EMUE notes.

## 2026-11-07 (session 21, continued) — EMUE compendium: E3.4 and E2.1

**EMUE E3.4 (aqua regia extractable metals in soil, ISO 21748 budget).**

- Tables E3.4.1 and E3.4.2 follow from their formulas to the printed
  rounding:
  - s_I = √(s_w² + s_b²);
  - s_δ̂ = √((s_I² − (1 − 1/n)s_r²)/p) with p = 11 and n = 2;
  - u(δ̂) = √(s_δ̂² + u_ref²).
  - Median RSD 3.2 % and root-mean-square RSD 3.6 % (zinc in C279a
    excluded); u′(Pb)² = 0.002 526 (E3.4.18).
  - Script: `tools/research/emue/e34_soil_tables.py`.
- Library: `emue-e3.4-soil-lead-iso21748`, a product model of relative
  terms that gives U = 2.79 mg/kg as printed, and the `-rms-bias` variant.

**F87. EMUE E3.4 — summary of the bias uncertainty (class c, small).**

- The text gives "the root mean square relative standard uncertainty, 3.3 %;
  for comparison the median and mean are 2.9 % and 3.3 %".
  - The root mean square of the u(δ̂)/x_ref column of Table E3.4.2 is
    3.50 %; 3.3 % is the mean.
  - With 3.5 %, u′(Pb) = 0.0516 and the reported (27.8 ± 2.8) mg/kg becomes
    (27.8 ± 2.9) mg/kg.
- The reported result 27.8 mg/kg for Pb in C279a is not the mean of Table
  E3.4.1 (27.29 mg/kg); it may be a single result, which the text does not
  say.
- The time coefficient 9·10⁻⁴ min⁻¹ is called "reasonably conservative",
  but it is below the largest unsigned value of Table E3.4.3
  (1.6·10⁻³ min⁻¹, Cu in C282a). The temperature coefficient 0.004 °C⁻¹
  does cover its maximum (0.0041).

**D63. Multicomponent conformity: total risks (EMUE E2.1).**

- New core module `multiconformity`:
  - `mvn_box_probability`: the Genz (1992) separation-of-variables
    integral of a multivariate normal over a box, with antithetic uniform
    draws and a standard error. A test checks it against an exact product
    for independent components.
  - `Multicomponent::specific`: normal posterior (E2.1.1)–(E2.1.2) and the
    total specific consumer's or producer's risk.
  - `Multicomponent::global`: total global risks by Monte Carlo, with u_i
    proportional to the true value.
- New project section `multicomponent_conformity` with report (EN/TR), JSON,
  checks and an app results view.
- EMUE E2.1 reproduces exactly. By scipy and numpy:
  R*_tot = 0.002 881, 0.011 716 and 0.000 212 (printed 0.0029, 0.0117,
  0.0002), R_tot = 0.001 82 (printed 0.0018).
- The program gives 0.288 %, 1.17 %, 0.0213 % and 0.180 %.
- Library: `emue-e2.1-multicomponent-medication`. Script:
  `tools/research/emue/e21_total_risks.py`.
- Relevance: pharmaceutical release testing and reference materials
  certified for several properties. Correlated production can make the
  total risk several times the largest single-component risk.

The library has 239 projects.

**EMUE E2.2 (vacuum gauge, sum, quotient and combined models; three
scenarios; correlation).** Tables E2.2.2–E2.2.7 reproduce point by point
(`tools/research/emue/e22_vacuum_tables.py`). The conformance probabilities
of the 30 tabulated points agree to 0.1 % except two rounding cases: scenario
1 point 9, 87.4 against 87.3, and scenario 2 point 12, 98.2 against 98.3.
E2.2.7 reproduces: u(p_std) = 0.894 Pa, u(p_UUC) = 0.500 Pa (printed 0.51),
u(Δp) = 1.140 and 0.909 Pa, p_c = 0.669 and 0.745. The library has five
projects:

- `emue-e2.2-vacuum-gauge-correction-applied`,
  `-correction-in-uncertainty` and `-correction-ignored`: point 8, with
  p_c = 74.5, 77.8 and 83.8 %.
- `emue-e2.2-vacuum-gauge-sum-model-correlated` and
  `-correlation-ignored`: the common temperature error ΔT is entered once
  in the first and as two independent inputs in the second.

**F88. EMUE E2.2 — table slips and the worked example (class b).**

1. **U(e) in Table E2.2.2.** Points 4–6 are printed as 0.0025, 0.0017 and
   0.0011, a factor of ten too small; the values are 0.0254, 0.0170 and
   0.0117. U(f) of point 6 is 0.0117, printed 0.011.
2. **Column headings.** Tables E2.2.3, E2.2.5 and E2.2.7 head a column
   "p_UUC/Pa" that holds the p_std values (161.30, 256.40, …).
3. **Worked example of E2.2.6.1.** It takes "σ = u(f) = 0.002" for point
   13, the expanded U(f) of the table. It obtains p_c = 97.6 %, whereas the
   table, with u(f) = 0.001, gives 100.0 %. The example says "say", so it
   is illustrative, but the label u(f) is wrong.
4. **For the article.** At point 8 the poor practices give higher
   conformance probabilities: 77.8 % when the correction is folded into the
   uncertainty, 83.8 % when it is ignored, against 74.5 % with the
   correction applied. This illustrates why folding a known bias into the
   uncertainty (cf. Magnusson & Ellison 2008, our `uncorrected_bias`) is
   not conservative for decisions.

The library has 244 projects.

**F78, addendum — the source is EMUE E1.1 (compendium 2021).**

- EMUE E1.1.5.4 gives the same results: "pH_X = 7.0109 and
  u(pH_X) = 0.0041".
- Its own intermediate values give a different result. The temperature
  interpolations pH_X1 = 6.8681 (S1) and pH_X2 = 7.4200 (S2) at 23.7 °C,
  followed by interpolation in potential at E_X = −1.875 mV between
  (6.15 mV, 6.8681) and (−26.35 mV, 7.4200), give
  6.8681 + (8.025/32.5) × 0.5519 = 7.0044.
- The text describes the first two steps as interpolations between
  potentials ("(E_S1, pH^T1_S1) ≡ (6.15 mV, 6.8640) and
  (E_S2, pH^T1_S1) ≡ (−26.35 mV, 7.4157)"). The numbers 6.8681 and 7.4200
  are, however, interpolations in temperature of each standard; GUM-5 1.9
  corrected the wording.
- EMUE E1.1.7.1 contains the same reversed statement: with the standards'
  uncertainties set to zero u becomes 0.0040, "implying that the further
  repeated observations of the three potentials would do much to reduce
  u(pH_X)".
- The value 0.0041 for independent inputs and the fully correlated 0.0051
  (E1.1.7.2) also come from EMUE.
- GUM-5 Example 1 therefore inherited the inconsistencies of F78 from its
  source; the article should cite both documents.

**EMUE E3.8 (NH₃ in N₂ by permeation, ISO 6145-10).**

- y(NH₃) = 70.796 µmol/mol with u = 0.598 µmol/mol reproduces Table E3.8.5
  (7.08·10⁻⁵, 5.99·10⁻⁷), using the OLS u(ṁ) = 0.108 µg/min.
- With the errors-in-variables u = 0.088 µg/min it would be 0.50 µmol/mol;
  the guide argues that OLS is adequate but its OLS u is the larger one.
- Library project: `emue-e3.8-ammonia-permeation`, a model with
  intermediates for the molar masses of both parent gases. Script:
  `tools/research/emue/e38_permeation.py`.

**F89. EMUE E3.8 — Arrhenius parameters and notation (classes c and b; no
effect on the result).**

1. **Arrhenius parameters.** From the two rates stated in E3.8.5.2,
   7.4921 µg/min at 52.45 °C and 13.599 µg/min at 62.00 °C,
   E_A = R ln(ṁ₂/ṁ₁)/(1/T₁ − 1/T₂) = 56.64 kJ/mol and
   k₀ = ṁ₁ exp(E_A/RT₁) = 9.1·10⁹ µg/min.
   - The guide prints 59.164 kJ/mol and k₀ = 43.069 µg/min; k₀ below the
     rates is impossible for ṁ = k₀ exp(−E_A/RT).
   - The sensitivity coefficient at 62 °C is ṁE_A/(RT²) = 0.82 µg min⁻¹
     K⁻¹; the guide prints 4.81·10⁻⁷ µg min⁻¹ K⁻¹.
   - The stated contribution of 0.0022 µg/min matches 0.82 with
     u(T) = 0.0027 K, so the printed coefficient and k₀ are slips.
   - The contribution is negligible against u(ṁ) = 0.108 µg/min.
2. **Notation (class b).** "M̄₁ = 17.040 63 g mol⁻¹ for ammonia and
   M̄₁ = 28.013 77 g mol⁻¹ for nitrogen": the second is M̄₂.

The library has 245 projects.

**EMUE E3.3 (NO₂ analyser calibrated with mixtures from dynamic dilution).**

- The amount fractions 708.1, 974.1 and 1290.1 nmol/mol reproduce from
  x₁q₁/(q₁ + q₂). The flows of Table E3.3.2 follow from the MFC curves to
  0.03 % (curve parameters rounded).
- The program's ISO 6143 calibration with covariances of the contents gives
  V_AB = (285.247, −1.30008, 0.0063648), exactly the printed (E3.3.18),
  with A = 89.208 and B = 4.18480. The validation sample gives
  981.95 ± 4.519 nmol/mol, and 4.350 without covariances.
- Library projects: `emue-e3.3-no2-analyser-dynamic-dilution` and
  `-covariances-ignored`. Scripts: `tools/research/emue/e33_dilution.py`
  and `e33_wtls.py`.

**F90. EMUE E3.3 — covariance matrix of the reference values and the
validation uncertainty (class c).**

1. **Diagonal of (E3.3.17).** The covariance matrix is computed "according
   to (E3.3.14) and (E3.3.16)" from u(x₁) = 16 nmol/mol and the flow
   uncertainties of Tables E3.3.2–E3.3.3.
   - Those inputs give the diagonal 1.34, 2.53 and 4.48 nmol²/mol², i.e.
     u = 1.16, 1.59, 2.12 nmol/mol.
   - The printed diagonal is 39.5, 37.0 and 41.2, i.e. u = 6.3, 6.1 and
     6.4 (Table E3.3.4).
   - The off-diagonal terms do follow: 1.76, 2.32 and 3.19 against 1.7,
     2.2 and 3.0.
   - A contribution of about 38 nmol²/mol² per mixture is therefore
     included but not described, and it is uncorrelated between the
     mixtures. Its source (e.g. the impurity of the diluent, which the text
     takes as zero) cannot be identified from the example.
2. **Validation uncertainty.** Eq. (E3.3.19) with the printed A = 88.94,
   B = 4.19, V_AB, w = 213.33 and u(w) = 0.11 gives y = 982.8 and
   u = 4.47 nmol/mol; printed 982.0 and 4.7.
   - With unrounded parameters u = 4.52 (both the program and a full WTLS).
   - Without covariances u = 4.35, so the covariances raise u by 3.9 %;
     printed "up to 3.4 %" with 4.5 against 4.7.
3. **Two procedures mixed (noted).** A full WTLS with the covariances in the
   weights reproduces the printed A = 88.94 but gives V_AB = (288.5,
   −1.318, 0.00646). The printed V_AB equals the ISO 6143 estimate with
   diagonal weights and propagated covariances, whose A is 89.21. The
   printed A and V_AB appear to come from different procedures. The
   difference in A (0.27 nmol/mol) is far below u(A) = 16.9.

The library has 247 projects.

**EMUE E6.5 (ephedrine in urine, WADA).**

- Library projects:
  - `emue-e6.5-ephedrine-wada-topdown` (Nordtest one-CRM bias):
    u_prec = 2.425 %, u_bias = 3.036 %, u_c = 3.89 %.
  - `emue-e6.5-ephedrine-wada-decision-limit` (guarded rejection, p = 0.95,
    u = 0.5 µg/mL): DL = 10.822 µg/mL, which WADA sets at 11; all three
    EQAS means are rejected.
- Steps 8–9 of Table E6.5.2 reproduce: |Δ| = 0.47, 0.63, 0.37 and
  U(Δ) = 2√(u²(x) + u²(X)) with u(X) = 1.25 s*/√p = 0.93, 0.92, 0.89.

**F91. EMUE E6.5 — Tables E6.5.1 and E6.5.2 (classes a and b).**

1. **u_c (class a).** Table E6.5.1 gives u_c = 3.8 % from the rounded
   2.4 % and 3.0 %; unrounded √(2.425² + 3.036²) = 3.89 %. The table then
   uses u_c(x) = 0.038x. The conclusion u_c < u_c,max is unaffected.
2. **Table E6.5.2 (class b).**
   - The mean of round 2, (11.5, 11.9, 11.6), is printed 11.6; it is
     11.67.
   - The standard deviation of round 3, (11.5, 11.4, 11.5), is printed
     0.45 µg/mL; it is 0.058 µg/mL, 0.50 %, whereas the relative value
     printed is 0.4 %.
3. **z-scores (class c).** The printed 0.27, 0.71 and 0.47 follow from none
   of the stated scales.
   - With σ = u_c,max = 0.5 µg/mL ("the target standard uncertainty as the
     standard deviation for performance rating") they are −0.93, −1.27 and
     0.73.
   - With the robust s_R they are −0.88, −1.19 and 1.05.
   - All |z| < 2, so the conclusion "satisfactory" holds.
4. **For the article.** u_bias includes Δ² (the 3 % bias against the CRM is
   not corrected but entered as an uncertainty, Nordtest style). It
   dominates u_c, the same practice that E2.2 (scenario 2) calls poor when
   a known correction exists.

The library has 249 projects.

## 2026-11-07 (session 21, continued) — IUPAC brief guide 2024 (Possolo et al., PAC 96, 113)

**Text extraction.** The PDF encodes every glyph separately, so pdftotext
returns "T h e" for "The". `tools/research/joinwords.py` rejoins the
fragments from `pdftotext -bbox` by their horizontal gaps.

**Library (`tools/generators/iupac2024.py`, 4 projects).**

- `iupac2024-4a-water-hardness`: H = 96.65 mg/L, u = 3.18 mg/L (printed
  ≈ 3).
- `iupac2024-4b-silicon-isotopic-abundances` (multivariate): x₂₈, x₂₉, x₃₀
  as printed, 0.923 3873(36), 0.046 2300(22) and 0.030 3827(30), with their
  correlations. The MCM is off because the program refuses the coverage
  region of a singular output covariance (abundances summing to 1). A
  candidate extension is to report the MCM covariance without the region.
- `iupac2024-4i-argentometric-titration`: c = 10.000 mmol/L,
  u = 0.0255 mmol/L (0.26 %); GUM and MCM.
- `iupac2024-3a-argentometric-titration-ksp`: an implicit model with the
  solubility products, c = 9.9760 mmol/L.

Not in the library:

- 4H (QUAM A1 cadmium) needs a beta distribution, which the program does
  not have; QUAM A1 itself is in the library.
- 4F, 4M–4P (maximum likelihood, Bayes, MCMC, consensus) belong to the
  planned consensus/Bayes module.

**F92. IUPAC 2024 Example 4I — sign of the endpoint correction (class c;
to check against Meija et al. [14]).**

- The guide writes Meija et al.'s equation as [Ag⁺] − [Cl⁻] =
  (c(NaCl)V(NaCl) − c(AgNO₃)V_E)/(V(NaCl) + V_E). Here [Ag⁺] =
  √(K_sp2(V + V_E)/(c(K₂CrO₄)V)) and [Cl⁻] = K_sp1/[Ag⁺].
- At the endpoint [Ag⁺] = 28.1 µmol/L and [Cl⁻] = 6.3 µmol/L, so the left
  side is positive (21.8 µmol/L). Solved as printed, the equation gives
  c(NaCl) = 10.024 mmol/L, 0.24 % above the conventional value.
- The mass balance (silver added − chloride present = [Ag⁺] − [Cl⁻] in
  solution) has the opposite right side and gives 9.976 mmol/L. That is
  0.24 % below, as expected because the chromate endpoint follows the
  equivalence point.
- The guide reports only "the relative difference … is 0.24 %", which holds
  for either sign. The library project uses the mass balance.

The library has 253 projects.

## 2026-11-07 (session 21, continued) — ILAC P14:09/2020

The reporting already meets 5.2: y ± U with k, coverage probability and the
explanatory sentence. 5.3 (at most two significant digits) is the default.

**D64. CMC as a floor and the 5.3 note.**

- `reporting.cmc` (`expanded` or `relative_percent`): the reported expanded
  uncertainty is max(U, CMC) (5.5: no smaller uncertainty than the CMC).
  The statement names the evaluated U and cites the clause.
- `expected.gum.reported_expanded_uncertainty` checks it.
- With `significant_digits` > 2 the statement adds a note on 5.3.
- Library: `ilac-p14-cmc-floor-weight-10kg`, the EA-4/02 S2 weight with an
  illustrative CMC of 80 mg, marked as hypothetical in the project.
- The 5.2 note on asymmetric (Monte Carlo) results is covered by the
  coverage intervals and, since D61, the half-width about the estimate.

The library has 254 projects.

## 2026-11-07 (session 21, continued) — Turkish edition of Nordtest TR 537

**D65. Turkish spelling of reproducibility.** The Turkish Nordtest TR 537
writes *tekrar üretilebilirlik* as two words (32 times; *laboratuvar içi
tekrar üretilebilirlik* for u(R_w)), as do TÜRKAK documents. The program had
*tekrarüretilebilirlik*.

- All 129 occurrences were changed in 35 tracked files: reports, app
  strings, generators, library projects and the guide.
- The glossary notes the other wording of the Turkish edition: *kontrol
  kartı* beside *kontrol grafiği*, and *iki tekrarlı analiz* for
  duplicates. *SRM* for CRM and *kontrol numunesi* were already used.

**Mari et al. 2025 and Pradella 2026 (definition of measurement
uncertainty).**

- Mari et al. (Metrologia 62, 062101) object to three changes made by
  GUM-1:2023 §3.4 and proposed for VIM 4:
  - a psychological instead of a mathematical entity;
  - doubt about a true value instead of dispersion of attributed values;
  - only single-valued measurands, excluding definitional uncertainty.
  They propose generalizing the GUM definition ("mathematical entity
  conveying information concerning the doubt about the validity of the
  measured value").
- Pradella (2026) supports the change for medical and testing laboratories
  with nominal and ordinal results (ISO 15189, ISO 20914, ISO 22692).
- WG1–WG2 kept "doubt" but dropped "true" (D61). Note 2 accepts summaries
  such as the standard uncertainty, interval or quantiles. That answers
  part of the second objection.
- For the article: the program's design (the distribution as the complete
  result; standard uncertainty, intervals and, since D61, the symmetric
  half-width as summaries) is neutral in this debate. Nominal properties
  (Ellisor 2025, Bilson 2025) are an outlook.
- Glossary EN/TR: paragraph "The debate".

## 2026-11-07 (session 21, continued) — Consensus values: NIST Consensus Builder, Koepke et al. 2017, IUPAC 2024 4F

**D66. Consensus-value module (`consensus`).** Core `consensus.rs`, project section `consensus`, reports EN/TR
with a chart of the degrees of equivalence, JSON and an app view.

- DerSimonian–Laird after NICOB §A.2: Cochran's Q about the 1/u² weighted mean, the method-of-moments τ̂,
  weights 1/(τ̂² + u_j²), the naive u_DL = 1/√Σw, the p-value of Q, the Knapp–Hartung u and its t_{n−1}
  expansion.
- The NICOB parametric bootstrap (§A.2 (a)–(d)): τ_k from the gamma approximation of Q with the exact mean and
  variance of Biggerstaff & Tweedie (1997), E Q = (n − 1) + τ²(S₁ − S₂/S₁),
  Var Q = 2(n − 1) + 4τ²(S₁ − 2S₂/S₁ + S₃/S₁²) + 2τ⁴(S₂ − 2S₃/S₁ + S₂²/S₁²) with S_r = Σu_j^{−2r}, evaluated at
  τ̂ (the manual does not say at which τ; τ̂ is the plug-in choice); τ_k² = max{0, (Q_k − n + 1)/(S₁ − S₂/S₁)};
  x_jk ~ N(μ̂, τ_k² + u_j²); u_jk = u_j√(ν_j/χ²_ν_j) when ν_j is given. u is the s.d. of the μ_k, the interval the
  probabilistically symmetric one (2.5 % and 97.5 % percentiles).
- Unilateral degrees of equivalence (§A.5.1 (e)): D_j = x_j − μ̂; U95 %(D_j) is the half-length of the shortest
  interval centred at the mean of the D_jk = x_jk − μ_k that holds 95 % of them (`mcm::half_width_about`).
- Linear Pool (§A.4): mixture of Gaussian or rescaled Student t (s.d. u_j, so ν_j > 2) components with
  optional weights; mean, s.d. and percentiles of the sample. DoE of the Linear Pool: D_j = x_j − μ̂ with
  U95 % = k·u_j (§A.5.3: the D_jk = x_j + e_jk − μ̂ are symmetric about D_j).
- Maximum likelihood (IUPAC 2024 Example 4F; Koepke Table 2): profile likelihood in τ (grid of 4000 points on
  [0, 10 max(s, u_max)] and golden-section refinement), μ̂(τ) the weighted mean, u from the inverse Hessian of
  −ln L in (μ, τ).
- Not implemented: the hierarchical Bayesian procedure (§A.3; half-Cauchy priors on τ and on the σ_j, MCMC),
  the leave-one-out DoE and the bilateral DoE B_ij. Recorded as open items.
- Library (258 projects at D66): `koepke2017-newtonian-constant-g` (DL, bootstrap, Linear Pool, ML),
  `koepke2017-half-life-cs137`, `koepke2017-half-life-sr90` (in days, as Table 3; duplicate labels Fl65 split
  into Fl65a/b/c), `iupac2024-4f-ccqm-k145-nickel-bovine-liver`. Evidence: `tools/research/consensus/
  koepke2017.py` (numpy, independent implementation of DL, bootstrap and Linear Pool).

Results against the printed values:

| Case | Printed | Program |
|---|---|---|
| G, DL | 6.673 80, u 0.000 28, (6.673 20, 6.674 40) | 6.673 790, u_DL 0.000 279, bootstrap u 0.000 280, (6.673 226, 6.674 352); τ 0.000 946, Q 319.1 |
| G, Linear Pool | 6.673 67, 0.001 24, (6.671 18, 6.675 79) | 6.673 667, 0.001 243, (6.671 166, 6.675 791) (10⁵ draws) |
| G, ML | 6.673 78, 0.000 30 | 6.673 778, 0.000 300 |
| ¹³⁷Cs, DL / LP | 30.04 (0.04) a; 29.94 (0.93) a | 30.037 (0.045) a; 29.94 (0.93) a |
| ⁹⁰Sr, DL / LP | 28.73 (0.11) a; 28.68 (0.77) a | 28.730 (0.110) a; 28.69 (0.77) a |
| K145 Ni, ML | μ 2.043(15), τ 0.044(14) mg/kg | 2.042 94 (0.015 44), 0.043 54 (0.014 24) |

For the article:

- With heterogeneous results the bootstrap u of the DL estimate hardly differs from u_DL in these three data
  sets (0.000 279 vs 0.000 280 for G; 0.0446 vs 0.0449 a for ¹³⁷Cs), while the Knapp–Hartung u is larger
  (0.000 307; 0.106 a for ¹³⁷Cs, 2.4 × u_DL). The choice among DL-based evaluations matters more than the
  bootstrap itself; the Linear Pool is 4.4 (G), 7.0 (⁹⁰Sr) and 21 (¹³⁷Cs) times wider. This is the "procedure-choice" spread the
  article can show with the program on the same data.
- CCQM-K145: with the DL bootstrap, one participant has a marginal |D| > U95 % (0.107 vs 0.106 mg/kg) and the
  others are within. Following the independent review (2026-11-08, item 19) the participants are coded Lab 1–17 in
  the project and no degree of equivalence is attributed to a named institute: the official KCRV and degrees of
  equivalence are those of the final report in the KCDB, which may rest on another reference value and procedure.
  The computation illustrates the procedures on the same data, not a statement on the comparison.

**F93. Koepke et al. 2017 Table 2 — DerSimonian–Laird consensus value of G (class a, rounding).** From the 14
values of Table 1 the DerSimonian–Laird estimate is 6.673 790 (numpy and the program agree to 10⁻⁹), which
rounds to 6.673 79, not the printed 6.673 80. The printed interval (6.673 20, 6.674 40) is consistent both with
the bootstrap percentiles (6.673 22, 6.674 35) and with the t_{13} interval (6.673 19, 6.674 39) rounded to 10⁻⁴,
so it cannot tell which was used. The ML row (6.673 78) and the Linear Pool row (6.673 67) reproduce exactly.
Likely cause: rounding of an intermediate value, or digits of Table 1 not printed (CODATA 2014 Table XXVII
carries the same digits). Impact: one unit in the fifth decimal, 0.04 u.

## 2026-11-07 (session 21, continued) — Bayesian consensus; IUPAC 2024 Examples 3E, 4M, 4N

**D67. Bayesian random-effects model without MCMC (`consensus.bayes`).**

- Model: x_j ~ N(μ, τ² + σ_j²) with σ_j = u_j, τ half-Cauchy with median s, μ Gaussian (m₀, s₀) or flat.
  This is NICOB's hierarchical Bayesian procedure (§A.3) when no ν_j are given (the manual: "when they are
  based on infinitely many degrees of freedom … σ_j = u_j") and IUPAC 2024 Example 4M.
- For fixed τ the posterior of μ is Gaussian with precision P(τ) = Σ1/v_j (+ 1/s₀²), v_j = τ² + u_j²; the
  marginal likelihood of τ is ∏v_j^{−1/2} P^{−1/2} exp{−½(Σx_j²/v_j (+ m₀²/s₀²) − P μ̂_τ²)}.
- The grid τ = s·tan(πθ/2), θ uniform on (0, 1) (10⁵ midpoints), makes the half-Cauchy prior density constant,
  so the posterior weights are the marginal likelihoods. The tails of the prior are covered without a cut-off.
- μ: posterior mean and s.d. of the Gaussian mixture; quantiles by Newton's method on the mixture CDF with a
  bisection safeguard. τ: posterior median and quantiles from the cumulative weights.
- Default prior on τ (`"bayes": {}`): median of |x_j − median(x)|, as NICOB; μ flat (NICOB: N(0, 10⁵)).
- Results are deterministic (no seed) and exact up to the grid. Not implemented: NICOB's half-Cauchy priors on
  the σ_j when ν_j are given (needs n + 2 dimensions; MCMC or nested quadrature).

| Case | Printed (MCMC) | Program (grid) |
|---|---|---|
| IUPAC 4M/4N, iridium | M = 192.2171(4) g/mol; median τ 0.0005 g/mol | 192.217 119 (0.000 440); median τ 0.000 506; 95 % (192.216 16, 192.217 95) |
| Koepke Table 2, G | 6.673 77, 0.000 33, (6.673 10, 6.674 42) | 6.673 773, 0.000 329, (6.673 105, 6.674 409) |
| Koepke Table 4, ¹³⁷Cs | 29.94 (0.19) a | 29.944 (0.185) a |
| Koepke Table 4, ⁹⁰Sr | 28.71 (0.16) a | 28.708 (0.160) a |

For the article: the grid reproduces the MCMC results of NICOB and of the IUPAC guide to their printed digits
(one exception, F95) in a fraction of a second, without convergence diagnostics or a seed. For the two-parameter
random-effects model the MCMC of the guide (5 × 10⁵ Metropolis steps) is not needed.

Library: `iupac2024-3e-4m-iridium-molar-mass-bayes`; the three Koepke projects now include the Bayesian row.

**F94. IUPAC 2024 Example 3E — rounding of s and of the p-value of Q (class a).** The three molar masses have
s = 0.000 545 01 g/mol, printed 0.000 54 (rounds to 0.000 55); the naive τ = √(s² − ū_g²) is 0.000 4245 with the
unrounded s (printed 0.000 42, which also follows from the rounded inputs). Cochran's Q about the weighted mean is
9.562, p = 0.008 39 with 2 degrees of freedom; printed p = 0.0082 (Q = 9.61 would give it). Impact: none on the
conclusions.

**F95. Koepke et al. 2017 Table 4 — Bayesian u for ¹³⁷Cs (class a, Monte Carlo).** The exact posterior s.d. of
the hierarchical model with the NICOB defaults is 0.185 a; printed 0.19 a. The posterior mean (29.944 a) and the
⁹⁰Sr row (28.708, 0.160 a) and the G row agree. The difference, 3 %, is of the size of the Monte Carlo error of a
standard deviation from a few thousand effectively independent MCMC draws; the printed value is the rounding of
an MCMC estimate, not of the exact posterior. To note in the article as an example of the reproducibility of
MCMC-based reference values.

## 2026-11-07 (session 21, continued) — Possolo & Meija 2022 (Measurement Uncertainty: A Reintroduction, 2nd ed.)

The book is CC BY-SA 4.0. Five examples fit the program; the others need methods it does not have (below).

**D68. Laplace laboratory effects in the Bayesian consensus (`"effects": "laplace"`).**

- The NIST Decision Tree (Possolo et al. 2021) recommends Laplace effects when the effects are symmetric but
  heavier-tailed than Gaussian. The book fits it with Stan (theta ~ double_exponential(H0, tau/√2), so τ is the
  standard deviation of the effects).
- The likelihood of one result is the normal–Laplace convolution
  f(d) = (1/4b)[e^{r²/2 − d/b} erfc((r − d/s)/√2) + e^{r²/2 + d/b} erfc((r + d/s)/√2)], b = τ/√2, r = s/b.
  For z ≥ 5 the program uses a − z² = −d²/(2s²) with the asymptotic series of erfcx, which avoids the
  cancellation of two large terms when b → 0 (tested: unit integral, Gaussian limit b → 0, Laplace limit s → 0).
- μ cannot be integrated analytically: (θ, μ) grid of 300 × 300, τ = s·tan(πθ/2), with a second pass on μ over
  ±12 posterior s.d. Quantiles by interpolation within the cells. About 1.5 s for 22 results.
- Possolo & Meija, Hubble–Lemaître constant (22 estimates, Planck excluded; τ prior median = R's mad(x),
  1.4826 × median|x − median|; H₀ ~ N(67.4, 100²)): Stan 71.69, 0.66, median τ 2.03 (km/s)/Mpc; program
  71.6915, 0.6603, 2.0336 (numpy grid 2000 × 1500 agrees to 10⁻⁴).

Model examples (GUM and Monte Carlo, existing sections): plasma anion gap (25, u 1.85 mmol/L), storage tank
(7204 ± 54 m³ by Gauss and by MCM), Wheatstone bridge (957 ± 7 Ω; contributions E 52 %, F 48 %, G 0.6 %,
H 0.004 % reproduced), atomic weight of lead in HIPB-1 (multivariate: four amount fractions and A_r(Pb) =
207.17915, u 0.000 084, U95 0.000 17, printed 0.0002). The three isotope ratios and the closure determine the
fractions exactly, so the book's constrained MLE (R solnp) and its 5 × 10⁴ Monte Carlo refits reduce to explicit
expressions and the analytic Jacobian.

Not taken into the library (methods not in the program), recorded for the outlook of the article:

- Arsenic in kudzu (NIST SRM 3268): Laplace effects and half-Cauchy priors on the σ_j with ν_j = 2 (n + 2
  parameters; MCMC, or a 1-D table per laboratory and a convolution, too costly for the test suite). Result
  0.895(29) mg/kg, median τ 0.167 mg/kg, 95 % (0.839, 0.951).
- Thermal bath (ARMA model of autocorrelated readings), counting examples (Poisson, negative binomial),
  ranking, categorical data, model averaging (Machu Picchu, influenza), model uncertainty (Pluto, Everest).

**F96. Possolo & Meija 2022, Atomic Weight of Lead — correlations of the amount fractions (class a, Monte
Carlo).** Linearised (and Monte Carlo with 10⁶ draws): r(²⁰⁴Pb, ²⁰⁶Pb) = −0.011, r(²⁰⁴Pb, ²⁰⁸Pb) = −0.179;
printed −0.02 and −0.17 from 5 × 10⁴ draws, whose standard error for a correlation near 0 is about 0.0045. The
other four correlations and the four u(x) agree. Impact: none on A_r(Pb).

## 2026-11-07 (session 21, continued) — BIPM ISRD qNMR purity budgets

**D69. qNMR purity budgets in the library.** The BIPM Internal Standard Reference Data documents (ISRD-01, -02,
-03, -06, -07, -08, -09) give worked uncertainty budgets for the purity of an analyte by ¹H (or ¹⁹F) qNMR with an
internal standard: w_A = (I_A/I_S)(N_S/N_A)(M_A/M_S)(m_S/m_A) w_S (Eq. 1). Nine of the eleven ¹H tables are in the
library (`tools/generators/bipm_isrd.py`) as model projects with the printed values and standard uncertainties
as inputs and the printed purity and u_c as checks. The budgets of ISRD-02 and -03 are images in the PDFs and were
read from rendered pages. Excluded: ISRD-03 Table 4 (normalised ratio: the product of the printed values gives
0.999 66, printed 0.9995) and ISRD-08 Table 4 (product 1.1078, printed 0.9974); ISRD-09 (¹⁹F) gives rounded inputs
and relative sensitivities only. Evidence: `tools/research/qnmr/isrd_budgets.py`.

For TÜBİTAK UME the projects are templates for its own qNMR purity assignments: the same equation, with the
masses, the purity of the internal standard and the integral ratio as the main components.

**F97. BIPM ISRD qNMR budgets — internal inconsistencies of the spreadsheet tables (class b; for the article,
not to be reported).**

1. *Component of the integral ratio.* In 7 of 11 tables the printed component c·u of the ratio exceeds the
   product of the printed sensitivity coefficient and standard uncertainty by 3–17 %: ISRD-01 T4 1.95 vs 1.74,
   ISRD-02 T4 1.75 vs 1.65, ISRD-03 T4 1.80 vs 1.66, ISRD-06 T4 1.49 vs 1.34, T6 1.95 vs 1.73, ISRD-07 T4 1.47 vs
   1.26, T6 1.99 vs 1.77 (× 10⁻⁴). The combined uncertainties follow the components in most tables and the printed
   u in ISRD-01 T4 (7.32 × 10⁻⁴ in the row "Assigned value", 7.30 × 10⁻⁴ as "Combined Uncertainty").
2. *Combined uncertainty against its own components.* ISRD-01 T6: the components give 4.12 × 10⁻⁴, the printed
   u_c is 3.96 × 10⁻⁴ (the printed inputs give 4.10 × 10⁻⁴).
3. *Degrees of freedom.* The printed ν_eff (ISRD-01 T4 784, T6 131; ISRD-02 T4 1655, T6 967; ISRD-03 394) are
   reproduced with ν(R) = 4 in all five tables, whereas the text describes the ratio as the mean of four, five or
   six replicates (ν = 3, 4 or 5 by GUM 4.2.6) or of sixteen normalised values. k = 2 is used throughout, so the
   effect on U is nil.
4. *Misprints.* ISRD-08 Table 2 labels the ratio "IS/IA" although its value 1.4313 is I_A/I_S (only that gives
   998.8 mg/g), and its m_S component is printed 3.28 × 10⁻⁵ for c·u = 3.84 × 10⁻⁵. ISRD-08 Table 4 prints the two
   ¹H-nuclei components as 1.50 × 10⁻⁵; the combined 4.2 × 10⁻⁴ needs 1.50 × 10⁻⁴; and its printed values do not
   reproduce the purity (above). ISRD-06 Table 4 gives the IS purity 0.9991 the unit "mg.g-1" (g/g).
5. *Same molecule, different constants.* ISRD-02 Table 4 re-evaluates the measurement of ISRD-01 Table 4 with the
   roles exchanged (same integrals 17834/97943 and masses 2.3545/3.5063 mg), but with N(¹H, MA) 1.9996 vs 1.9994,
   N(¹H, DMSO₂) 5.9988 vs 5.9934, M(MA) 116.080 vs 116.0724 g/mol (116.072 in ISRD-03, -07, -08) and M(DMSO₂)
   94.1284 vs 94.136 g/mol (94.128 in ISRD-06, -07).
6. *A bounded result.* ISRD-06 Table 6 reports 999.8 +0.2/−1.5 mg/g: the interval is truncated at 1000 mg/g.
   This is the situation that GUM Supplement 1 and a Bayesian treatment with a bounded prior handle consistently;
   the program does not yet model the bound (outlook).

None changes a certified value materially (all within 0.2 u_c, except the excluded tables). The pattern —
spreadsheet budgets whose displayed numbers do not reproduce one another — is the article's argument for
budgets recomputed from their inputs by validated software.

## 2026-11-07 (session 21, continued) — Bayesian tutorials, Toman 2016, Degenhardt 2025

**D70. What was taken from the Bayesian and "alternative to MCM" documents.**

- *Possolo & Bodnar 2018* (approximate Bayesian evaluations), §4.4 chromium in soil (ISO Guide 35 Example C.1,
  20 bottles × 3, reprinted in their Table 3): taken into the library as a homogeneity project
  (`possolo-bodnar-2018-chromium-soil-homogeneity-bayes`). The model and priors (τ, σ half-Cauchy with medians
  the s.d. of the bottle averages and the median within-bottle s.d.; ω flat) are those of D60, so the existing
  grid evaluation applies: ω = 121.624, u = 0.9986 mg/kg (paper: MCMC 121.62 (1), Laplace 0.98, REML 0.95);
  ANOVA s_bb = 3.93, s_r = 2.87 mg/kg (= Guide 35). New expected field `homogeneity.mu_sd`.
  Not taken: the cryptosporidiosis odds ratio (binomial data), the manometer (non-identifiable tilt angle with a
  beta prior; Lira & Grientschnig 2010), and GUM H.5 by NICOB with σ_j priors on 4 degrees of freedom (needs the
  σ_j priors of NICOB §A.3, not implemented; D67).
- *Toman, Nelson & Lippa 2016* (qNMR, hierarchical Bayes): two-level model (samples within internal standards,
  internal standards about the purity) fitted by OpenBUGS with vague priors whose parameters are not given
  ("e and f set as large numbers"); the per-sample results are "essentially identical to the usual uncertainty
  analysis obtained with the GUM procedure". Not reproducible exactly; recorded for the article as the
  hierarchical alternative to the single-sample budgets of D69. The beta prior on a purity bounded by 1 g/g
  (their eq. (8)) is the same point as F97 item 6.
- *Klauenberg et al. 2015* (Bayesian normal linear regression, sonic nozzle): conjugate normal–inverse-gamma
  posterior, analytic and therefore a candidate for the calibration module, but the data are in online
  supplement B, which is not in the folder (added to `documents-needed.md`).
- *Degenhardt et al. 2025* (SSPRC): systematic samples per input, propagated one at a time, reconstructed and
  combined by convolution. It assumes additive, independent effects (their §4); the examples (AFM indentation)
  are not reproducible from the paper. Not implemented: the program's models are cheap to evaluate, and the
  second-order check of JCGM 100 Amd.1 (D56) already flags non-additivity. For the article's related work.
- *Possolo 2019* (asymmetric uncertainties): symmetrisation of asymmetric results (Audi et al.) and the ozone
  cross-section; outlook, together with bounded results (F97 item 6).

## 2026-11-07 (session 21, continued) — Merkatas et al. 2019; Possolo 2023; Thompson & Ellison 2011; Toman & Elster 2013

- *Merkatas et al. 2019* (shades of dark uncertainty, G): Table 1 (16 values: Koepke's 14 with JILA-10 corrected
  to 6.672 60(25), and HUST-TOS-18, HUST-AAF-18) and four rows of Table 4 reproduced in the library project
  `merkatas2019-newtonian-constant-g-shades`: DL with Knapp–Hartung 6.673 99, u 0.000 25, τ 0.000 56; ML 6.673 90,
  u 0.000 25, τ 0.000 91; BG (NICOB Bayes) 6.673 89, u 0.000 27, (6.673 33, 6.674 42), median τ 0.000 95 (grid
  6.673 896, 0.000 271, (6.673 342, 6.674 415), 0.000 936); LOP 6.673 77, 0.001 17, (6.671 27, 6.675 77).
  The other ten procedures of the table (Birge, CODATA expansion, Mandel–Paule, REML, Student t, Laplace effects
  and errors, mixture model) are not in the program. For the article: on the same data the consensus values of
  the fourteen procedures span 6.673 77–6.674 29 and their uncertainties 0.000 11–0.001 17, a factor of ten; the
  procedure is part of the measurement model (Merkatas et al.; Koepke et al.).
- *Possolo 2023* (reproducibility challenge): SiO₂ in granite G-1, 34 results without uncertainties (Fairbairn
  1951), consensus by Rukhin's weights; the program needs u_j. Outlook.
- *Thompson & Ellison 2011* (dark uncertainty, Accred. Qual. Assur.): the concept and its size in proficiency
  tests; no data set. Glossary and article introduction.
- *Toman & Elster 2013* (key comparison analysis): Bayesian treatment of key comparisons with a
  reference-value prior; no reproducible data set in the text. Outlook.

## 2026-11-07 (session 21, continued) — The author's UME procedure (draft, November 2026)

**D71. The two worked examples of the procedure in the library; notes for the author.**

- `ume-procedure-19-1-dmm-10v-calibration` (additive model, Welch–Satterthwaite with ν = 11 for the readings) and
  `ume-procedure-19-2-qnmr-purity-internal-standard` (multiplicative model, relative uncertainties; illustrative
  values). All printed numbers are reproduced: 19.1 u_c = 35.1 µV, ν_eff ≈ 4000 (3965), U = 70.2 µV, the
  dominant-component check u_N/u_R = 1.14; 19.2 P_a = 995.0 mg/g, relative u_c 1575 × 10⁻⁶, ν_eff = 121,
  U = 3.13 → 3.1 mg/g, variance shares 18/54/23/4/2 %.
- Notes for the author (own document; not findings):
  1. The model equations of Sections 19.1 and 19.2 are embedded equation objects; in the text extraction the
     numbers of ¹H nuclei of 19.2 are missing. Only N_std/N_a = 2/3 reproduces 995.0 mg/g (maleic acid, 2 H, and
     an analyte of 194.19 g/mol with a methyl singlet, e.g. caffeine). Stating N_a and N_std in the table would
     make the example self-contained.
  2. The scope includes CCQM/EURAMET comparisons and reference-material value assignment, but the procedure has no
     section on consensus values, dark uncertainty and degrees of equivalence; the program now covers them (D66–D68)
     and could be cited there.
  3. A purity close to 1000 mg/g with U reaching the bound (BIPM ISRD-06 reports +0.2/−1.5 mg/g, F97 item 6)
     deserves a sentence on asymmetric intervals at a physical limit.
  4. Terminology agrees with the guide: *ölçülen büyüklük*, *duyarlılık katsayısı*, *birleşik standart
     belirsizlik*, *etkin serbestlik derecesi*, *kapsam aralığı/olasılığı/faktörü*, *koruma bandı*, *özgül risk*.
     The procedure says *tolerans aralığı* and *kabul aralığı* where the guide mostly says *tolerans sınırı* and
     *kabul sınırı* (both are used correctly: the interval is bounded by the limits).

## 2026-11-07 (session 21, continued) — Article skeleton

**D72. One main paper; skeleton in `docs/article/outline.md`.** Software, validation and the audit of the worked
examples go into one Q1 paper (quartiles to be verified at
submission). The numbers of the paper are generated (`tools/research/article_stats.py` →
`docs/article/numbers.md`): 277 projects, 36 source documents, 222 validated rows (23 with a finding), F1–F97.
The skeleton maps every section to its evidence (F, D, validation rows), lists Figures 1–3 and Tables 1–4, and
keeps the pre-submission checklist; the D12 class audit is now its first item (25 findings carry no class in
their heading).

## 2026-11-07 (session 21, continued) — D12 audit of the finding classes

**D73. Classes for the findings without a class in their heading; class n.** D12 defines (a) intermediate
rounding, (b) misprint or transcription without effect on the result, (c) inconsistency that changes a printed
result. Some early entries are not discrepancies at all (methodological notes, summaries, a full reproduction):
they get the new label **n**. The classes of all findings are kept in `docs/research/finding-classes.tsv`
(heading classes, overridden by this audit); `tools/research/article_stats.py` reads it.

| F | Class | Reason |
|---|---|---|
| F1 | a | GUM H.1 values follow from unrounded u; printed rounded values reproduce with them |
| F2 | n | Monte Carlo dispersion of printed MCM values (inherent) |
| F3 | n | methodological: location of shortest intervals |
| F4 | n | methodological: GUF slightly conservative |
| F5 | c | arithmetic slip changes u(bias) 4.1 → 4.2 % |
| F6 | b | 2.7 % printed, 2.6 % used; result consistent |
| F7 | b | n = 47 stated, 46 pairs listed; result reproduced |
| F8 | a, b | BOD from rounded biases; PCB summary table differs from the example |
| F9 | a | rounded R̄; the 3.69 factor stays "to verify" |
| F10 | a, c | rounded linearity term; Table A2.4 not reproducible |
| F11 | n | summary of F1, F5–F10 |
| F12 | c, b | summary u_c inconsistent with its inputs; typos |
| F13 | b | derived columns and t value misprinted; statistic reproduced |
| F14 | c | 0.19 dm² printed and used for 0.152 dm² |
| F15 | b | 0.12 for 1.2 % m/m |
| F16 | n | fully reproduced |
| F17 | a, b | rounded intermediates; χ² about the unweighted mean; Eq. (B6.8) factor omitted (same conclusions) |
| F18 | a, b | rounded contributions and misprints (S13 is F21) |
| F19 | n | methodological: second-order terms |
| F20 | n | summary |
| F23 | n | methodological: verdict near the threshold |
| F31, F35 | n | methodological: conventions for t inputs |
| F37 | n | methodological: Algorithm A with bimodal data |
| F80 | c | printed global risks follow from a joint PDF whose s.d. depends on the measured value; the conditional form gives other values |

## 2026-11-07 (session 21, continued) — Benchmark against Suncal

**D74. Library-wide comparison with Sandia's Suncal 1.7.1** (`tools/research/benchmarks/suncal_compare.py`,
table in `docs/research/benchmark-suncal.md`). The script translates every model project that Suncal can express
(scalar output; no correlations, intermediates or ensembles; normal, rectangular, triangular, arcsine, constant,
t, type_a, type_a_pooled inputs; no log10) into a Suncal model, computes Suncal's first-order GUM and, where all
inputs are normal/rectangular/triangular/arcsine/constant, its Monte Carlo with 10⁶ draws, and compares them with
the program's JSON output.

- 107 projects compared, 30 model projects skipped.
- First-order standard uncertainty: max relative difference 6.4 × 10⁻¹² (rounding only).
- Estimates: identical except the two JCGM 101 comparison-loss projects that request the second-order estimate
  term of JCGM 100 Amd.1 (Δy = 0.5u and 0.1u by design; Suncal is first order).
- Monte Carlo standard deviation (48 projects): max relative difference 3.0 × 10⁻³; divided by the sampling
  standard error √((κ + 2)/(4N₁) + (κ + 2)/(4N₂)) the largest |z| is 3.0 (GUM-5 Ex. 1, pH), of the size expected
  for the largest of 48 comparisons. The program's 5 × 10⁶-trial runs with two other seeds give 0.004 0803 and
  0.004 0820 (GUM 0.004 083), so the deviation is on Suncal's single run.
- Suncal draws from the global NumPy generator (seeded) and needs PYTHONHASHSEED=0 for a reproducible table.
- The NIST Uncertainty Machine is a web service; its manual examples were reproduced earlier (task 22, F29, F33,
  F35). A scripted NUM benchmark is not possible offline; the article states the NUM comparison as the manual's
  examples.

## 2026-11-07 (session 21, continued) — Beta distribution; IUPAC 2024 Examples 4H and 5C

**D75. Beta input distribution.** `{"type": "beta", "alpha", "beta"}` or `{"mean", "sd"}` (method of moments) on
[lower, upper] (default [0, 1]). GUM: the mean and standard deviation of the distribution; MCM: G₁/(G₁ + G₂) with
gamma draws, the complement taken from G₂ when α > β so that values near the upper bound keep their digits.
Core test: the sample moments of beta(88 873.7, 7.11) and of a skewed beta on [2, 5].

- IUPAC 2024 4H (QUAM A1 cadmium standard, purity beta, volume triangular): GUM u 0.000 864 mg/mL, MCM mean 1.0027,
  s.d. 0.000 864, 95 % interval 1.001 03–1.004 37 mg/mL, half-width 0.001 67 (printed 0.0009 and 0.0017).
- IUPAC 2024 5C (NIST PS1 benzoic acid, beta(88 873.7, 7.11)): 0.999 920 ± 0.000 030 g/g; 95 % interval
  0.999 851–0.999 968 g/g, 0.069 mg/g below and 0.048 mg/g above the mean. This is the library's example of a
  bounded, asymmetric result (F97 item 6; the qNMR budgets of D69).

## 2026-11-07 (session 21, continued) — Consensus in the application

**D76. Consensus template and editor.** `uncertainty template --consensus` and the FFI template `consensus`
(six illustrative results with the K145 values); the app has a *New consensus value* card and a *Data* tab where the
results are pasted one per line (name, value, u, optional ν; tab, semicolon or space; decimal comma) and the
procedures are switched on (DL with bootstrap by default; Linear Pool, ML, Bayes with Gaussian or Laplace effects).
Linear Pool weights of participants that remain are kept when the list is pasted again. The library list labels
consensus projects "NICOB" and multicomponent projects "JCGM 106" (both were shown as "GUM + MCM"). Flutter test
for the parser (22 tests).

## 2026-11-07 (session 21, continued) — Guard bands from the test uncertainty ratio

**D77. `conformity.tur_method`: RSS, Dobbert, NCSLI RP-10, U₉₅.** TUR = (T_U − T_L)/2 / U₉₅ with U₉₅ = 2u; the
acceptance limits are ± GBF·(T_U − T_L)/2 about the centre; the rule (guarded acceptance or rejection) follows
from the sign of the guard band. Formulas as implemented in Suncal (`suncal.risk.guardband_tur`): RSS √(1 − 1/TUR²);
Dobbert 1 − M/TUR, M = 1.04 − exp(0.38 ln TUR − 0.54) (the status note had written M as the guard-band factor;
corrected); RP-10 1.25 − 1/TUR and U₉₅ 1 − 1/TUR, both 1 above TUR = 4. Dobbert's factor exceeds 1 above TUR ≈ 4.6
(limits outside the tolerance); Suncal does not cap it and neither does the program. The PFA-target and
4:1-equivalent methods are covered by `target_consumer_risk` (D27). The min-cost and minimax methods (Easterling
1991) are not implemented.

- Core test: the four factors at TUR = 1.5, 2, 3, 4, 6 against Suncal to 10⁻⁹.
- Library (`tools/generators/tur_guard_bands.py`): Dobbert at TUR 2.5, RSS at 1.5, RP-10 at 2.0, with a normal
  process of 95 % in-tolerance probability; TUR, GBF, acceptance limits and the global PFA and PFR agree with
  Suncal's PFA_norm/PFR_norm to 2 × 10⁻⁶ (an independent implementation of the global risks). Dobbert at TUR 2.5:
  PFA 0.69 % (1.18 % without a guard band), and at most 1.93 % over all in-tolerance probabilities, consistent
  with the method's 2 % design.
- Primary sources still to read for the article: Dobbert (2008) and the Z540.3 handbook; Delker & Peguero (2022)
  is cited as the Sandia reference.

## 2026-11-07 (session 21, continued) — EURAMET cg-18 H3.4/A and H3.4/B (30 t weighbridge in use)

The two weighbridge examples are now in the library (`cg18-h3-a-weighing-result`, `cg18-h3-b-weighing-result`,
`tools/generators/cg18inuse.py`), with the calibration points of H3.3 (substitution loads: u(m_ref) ⊕ u(L_sub) as
the reference term), the repeatability at 10 420 kg (s = 6.74 and 2.94 kg), the eccentricity test at 10 420 kg
(15 and 5 kg), ΔT = 40 K, the change in adjustment due to drift ΔE(Max)/(Max√3) with 30 kg (A) and 15 kg (B, mpe
at initial verification), tare from the test points, no buoyancy and no creep in use. Reproduced: α_W² = 62.133
and 25.333 kg², the temperature, drift, tare and eccentricity terms, β_W² (A), U(W) and U_gl(W) lines, minimum
weights 2169 kg and 1124 kg (printed 1123; SF = 1).

**F98. EURAMET cg-18 H3.4/A and H3.4/B — u(a₁) of the error function (class a, small).** The guide prints
u(a₁) = 3.627 × 10⁻⁴ (A) and 1.485 × 10⁻⁴ (B). The weighted fit through zero (C2.2-18b) with p_j = 1/u²(E_j) from
the H3.3 budgets gives 3.637 × 10⁻⁴ and 1.508 × 10⁻⁴, and the same with the printed u(E_j) or with the nominal
loads instead of the indications. a₁ itself agrees (9.377 vs 9.379 × 10⁻⁴; 4.286 vs 4.280 × 10⁻⁴). Not resolved:
possibly unrounded u(E_j) of the authors' spreadsheet. Effect: β_W² of B 1.967 vs 1.960 × 10⁻⁷ and its first-order
slope 6.128 vs 6.113 × 10⁻⁴; the minimum weights agree.

## 2026-11-07 (session 21, continued) — Monte Carlo with dependent outputs

**D78. Multivariate MCM with a singular output covariance.** Outputs that are exactly dependent (amount fractions
that sum to 1) made the Monte Carlo evaluation of JCGM 102 stop with an error, so IUPAC 2024 4B and the lead
project of Possolo & Meija had MCM switched off. Now the hyper-ellipsoid is reported as not defined (JCGM 102
9.4.2.3 note 2; k_p = NaN, JSON null, "not defined" in the reports and in the validation), while the estimates,
covariance, correlations, λ_max and the hyper-rectangle k_q are given as usual; the adaptive procedure skips the
k_p criterion. Singularity is detected by Cholesky pivots below 10⁻⁷ of the standard deviations, because the
covariance of the draws is singular only up to rounding. The reported region is then the hyper-rectangle.
Core test with three abundances; MCM enabled in `iupac2024-4b-silicon-isotopic-abundances` (u(x) 3.59, 2.20,
3.04 × 10⁻⁶, k_q 2.32) and `possolo-meija-2022-atomic-weight-lead-hipb1` (k_q 2.44).

## 2026-11-08 (session 22) — Pre-review of the review package and the first fixes

The review package of 2026-11-07 (Claude Doc "Bağımsız İnceleme Dosyası") came back with 22 observations. The
reviewer's own closing note says the pre-review was made with an AI assistant (Claude), like the development, so
it does **not** replace the independent review by a metrologist outside the project (outline §9); its item 14 asks
for at least ten class-c findings to be recomputed by a person who has not seen the code. The observations and the
response to each are in `docs/research/review-2026-11-08.md`.

**D79. Reporting defaults for accredited calibration (review items 9, 10, 21).** (1) Rounding of U: the default is
now `ea4_02` (EA-4/02 M:2022 6.3: ordinary rounding unless it lowers U by more than 5 %, then upwards) instead of
the MUPR rule, which looks only at the first discarded digit and can lower U by up to 5.7 % (0.10599 → 0.10;
EA-4/02 S2 58.52 mg → 58 mg, now 59 mg). Library reports that change: EA-4/02 S2 (59 mg), S4 (69 nm, as printed),
M3003 K.5 (0.31 mg, as in the project's note), Nordtest nitrate (8.5, 7.1 mg/L), cg-18 H3 (19 kg), the Possolo &
Meija tank (110 m³) and three others; no reference value changes, only the rounded statement. (2) The statement
gives "approximately 95 %" (whole per cent, 0.1 % above 99.5 %) instead of "95.45 %" and names the rounding rule.
(3) Software identity: `build.rs` records the git commit ("-modified" with uncommitted changes), its date and the
compiler; every report ends with them and with the SHA-256 of the project as evaluated (compact JSON; FIPS 180-4,
own implementation tested against the FIPS examples); the JSON results carry the same. The validation report
(TR title now "Yazılım validasyon raporu") gives the commit, compiler, the SHA-256 of every file and of the set,
and a separate section for the laboratory's own projects (`check --lab`). The version number stays 0.1.0 until
the first tagged release; the commit identifies the build. (4) EA-4/02 S2 text: 10 000.025 g, not kg.

**D80. TUR with k₉₅·u and Dobbert above TUR 4.59 (review item 5).** U₉₅ in the TUR is now k₉₅·u with k₉₅ the
97.5 % t quantile for ν_eff (model) or `dof` (1.960 for ν = ∞), the expanded uncertainty for 95 % of Z540.3;
`"tur_u95": "two_u"` keeps Suncal's 2u (the three library projects that reproduce Suncal set it). Dobbert's
M = 1.04 − exp(0.38 ln TUR − 0.54) is negative above TUR = 4.59 and the factor exceeds 1 (acceptance outside
the tolerance); it is now limited to 1 with a statement in the report unless `tur_allow_factor_above_one` is set
under an agreed decision rule (ISO/IEC 17025 7.1.3, ILAC G8). Tests: TUR 5.102 vs 5 at u = 0.1, k₉₅ = 2.776 for
ν = 4; Dobbert at TUR 6: 1.018 546 limited to 1. The primary sources (Dobbert 2008, the Z540.3 handbook) remain
to be read (documents-needed).

**D81. CCQM-K145 anonymised (review item 19).** The participants of `iupac2024-4f-ccqm-k145-nickel-bovine-liver`
are coded Lab 1–17 in the order of the guide's table; the project notes that the official KCRV and degrees of
equivalence are those of the final report in the KCDB. No degree of equivalence is attributed to a named
institute in the library, the guide or the article.

**D82. DL bootstrap as in the NICOB source (review item 4).** The NIST Consensus Builder is public (GitHub
usnistgov/NIST-Consensus-Builder, R; read in the scratchpad, not copied). `sampleFromTau2Dist.R` (Koepke &
Possolo, 2016-03-31) differs from the reading of the manual in two ways: (1) the gamma approximation of Q is set
at the untruncated τ²_M = (Q − (K − 1))/(S1 − S2/S1), which is negative when Q < K − 1, so that E Q equals the
observed Q, not at τ̂²_DL = max(0, τ²_M); (2) its variance is Var Q = 2(K − 1) + 4(S1 − S2/S1)τ² + 2(S2 − 2S3/S1 +
S2²/S1²)τ⁴, whose linear term is not that of Biggerstaff & Tweedie (1997) eq. (7), 4(S1 − 2S2/S1 + S3/S1²)τ².
`tools/research/review/nicob_tau2_sampler.py`: on Koepke's G the four combinations agree within 0.1 % (u 0.000 2790
vs 0.000 2787); on a homogeneous set (Q = 0.377 < 3) u is 0.0766 with the gamma at 0 and 0.0665 with NICOB's choice
(the fixed-effects u is 0.0647), a 13 % difference. The program now follows the NICOB source
(`q_gamma_approximation_nicob`; τ_k = 0 when the moments give no valid gamma, where NICOB would fail); the paper's
form is kept as `q_gamma_approximation`. The difference in the linear term of Var Q is a discrepancy between the
NICOB code and its cited source (noted for the article; it hardly matters when τ̂ > 0). The library values (G,
¹³⁷Cs, ⁹⁰Sr, IUPAC 4F) are unchanged within their tolerances. Test `bootstrap_with_q_below_n_minus_one`.

**D83. Convergence and prior sensitivity of the Bayesian grids (review item 3).** The θ grid τ = s·tan(πθ/2)
covers all τ ∈ [0, ∞), so no posterior mass lies outside it; with flat μ the likelihood falls as τ^−(n−1), so the
last cell carries a negligible mass for n ≥ 2. Test `bayes_grids_have_converged`: doubling the grid (10⁵ → 2 × 10⁵
points; Laplace 300² → 600²) changes the mean, s.d. and quantiles by less than 10⁻³ (Gaussian) and 10⁻² (Laplace) of
the posterior s.d. for iridium and G. Prior sensitivity (`tools/research/review/bayes_prior_sensitivity.py`), the
prior median multiplied by 1/4 … 4: iridium (3 results) u(M) 0.000 360 – 0.000 573 g/mol, median τ 0.000 33 –
0.000 75 (the published 0.000 44 at the stated prior); G (14 results) u 0.000 320 – 0.000 348, mean within
0.000 011. With three results the posterior of τ is driven by the prior, as the reviewer said; this is a property
of the model, and the article will show the table. The grid becomes impractical when the σ_j are also unknown
(dimension grows with the number of laboratories); that case (NICOB with finite ν_j) stays unimplemented (D68).

**D84. Findings by effect; errata; tolerance basis (review items 6, 7, 12, 13).** `docs/research/class-c-impact.tsv`
classifies the 29 findings with a class-c component by effect: c1 (a final printed y, U or outcome is not
reproduced at its printed digits), c2 (only intermediate values), m (difference of method or interpretation), e
(published erratum); with the status confirmed / independently checked (the reviewer's recomputations of F56, F79,
F81, F82) / partly erratum / open, the printed and recomputed values and |Δy|/U, |ΔU|/U. Result: 12 confirmed c1,
7 c2 (two of them partly corrected by errata), 5 m (F63, F69, F73, F79, F80), 1 e (F14), and 4 c1 open (F28, F29,
F85, F92), which the article will not count. Errata checked: QUAM_ERRATA_v2 (2019, downloaded from eurachem.org,
not committed); UfS:2019 errata 1.1, 1.4a were already used (F64, F65). Still to check for errata: M3003 ed. 6,
ISO 5725-3:2023, ISO 6143:2025, EA-4/02 M:2022, EMUE, TN 1900, GUM-5:2026. `tools/research/article_stats.py`
now writes the impact table, the tolerance basis of all 1754 compared values (931 at half a unit of the last
digit, 239 up to one unit, 238 Monte Carlo, 346 wider with a reason in the project; 112 projects have at least
one wider tolerance), the distribution of |Δ|/tolerance (median 0.26, 99 % 0.98; the values near 1 are reference
values at half a unit, e.g. 93.155 printed 93.16) and the counting chain sources → projects → matrix rows →
compared values → findings. The basis is inferred from the decimal form of the reference value; a per-value
label in the project files would be better and is left open. ISRD-06 T6 (F97): the integral ratio is printed as
1.5, which allows ±0.033 g/g on the purity; the estimate is now checked against the independent recomputation
(0.999 774 014 g/g ± 5 × 10⁻⁹) instead. The 5σ tolerance of Monte Carlo values (D15) is stated in the
validation report; a family-wise false-alarm rate is open (with 238 values at 5σ the chance of one false failure
is about 1.4 × 10⁻⁴ for normal errors).

**D85. The t convention in the report (review item 2).** When a model has inputs from repeated observations or
with a t distribution, the validation of the GUM result (JCGM 101 8) is followed by a note: the GUM framework uses
s/√n with ν = n − 1, the MCM samples t_ν(x̄, s²/n) (6.4.9.2; certificates 6.4.9.7) with standard deviation
√(ν/(ν − 2))·s/√n (not defined for ν ≤ 2), so a failed validation at small ν need not mean an error; TN 1900 and
the NUM rescale. An option for the TN 1900 convention is open (F31, F35).

## 2026-11-08 (session 22, continued) — Leave-one-out and bilateral degrees of equivalence

**D86. Leave-one-out and bilateral DoE of the DerSimonian–Laird procedure, as in the NICOB source (review item
20).** `consensus.leave_one_out` and `consensus.bilateral`; core `dl_degrees_of_equivalence`. Followed line by line
from DoEUnilateralDerSimonianLaird.R and DoEBilateralDerSimonianLaird.R (Koepke & Possolo, 2020-05-01):

- MRA: the bootstrap columns D_j,k = x_j,k − μ_k, centred on D_j (NICOB "sweep"); bilateral draws D_i,k − D_j,k,
  whose μ_k cancels.
- Leave-one-out: D*_j = x_j − μ̂_−j (DL of the others). Draws x_j + e_j,k − μ_−j,k with μ_−j,k = μ̂_−j +
  u*·t_{n−2}/φ(n − 2), u* = √(q*/Σw), q* = max(1, Σw(x − μ̂_−j)²/(n − 2)) (modified Knapp–Hartung, Röver, Knapp &
  Friede 2015), e ~ N(0, τ²_−j,k + u_j²) or σ·t_νj/φ(ν_j), τ²_−j,k drawn from the gamma approximation of the other
  results. U95 % about D*_j.
- φ(ν) = √(ν/(ν − 2)), and for ν ≤ 2 NICOB's approximation 1.5(1 − ¾(a − 4b(ν^−¾ − 1)/3))^−4/3, a = 0.4668994,
  b = −0.3998882. The Linear Pool now uses the same factor instead of refusing ν ≤ 2 (linearOP.R does so).
- NICOB notes in its own code: the manual says the same τ² sample serves all j, the code draws one per j (the
  program follows the code); the treatment of excluded participants is marked "AP CHECK" in the source (not
  implemented here: all results enter the consensus).

Independent check: `tools/research/consensus/nicob_doe.py`, a numpy port of the R code (10⁶ draws), on the two
datasets shipped with NICOB. The program (10⁵ draws) reproduces every D and B exactly and every U95 % within
0.7 % (⁶⁰Co) and 1.7 % (PCB 28, with ν = 2 for one result); the significant bilateral pairs agree: 4 (MRA) and 9
(leave-one-out) of 171 for ⁶⁰Co, 0 and 1 of 15 for PCB 28. Library: `nicob-co60-activity-leave-one-out-bilateral`
(manual §4.4, Exhibit 21: DL 7062 kBq, u 4, (7053, 7071); LP 7064, 29, (7012, 7127), all reproduced) and
`nicob-pcb28-sediment-degrees-of-freedom` (§4.2, Exhibit 7: DL 33.6 ng/g, (32.0, 35.2); LP 33.6, (31.4, 36.3)).
Participants coded as in D81.

**F99. NICOB manual Exhibit 7 — bootstrap u of PCB 28 (class n, Monte Carlo dispersion).** Printed u = 0.77 ng/g;
the program gives 0.751 and an independent numpy evaluation with 10⁶ replicates 0.752. Subsamples of 10⁴
replicates spread from 0.739 to 0.767, so the printed value is a Monte Carlo estimate with few replicates (as
F95, F96). The printed Linear Pool u, 1.55 against 1.51, is the sample standard deviation of a mixture with a
t₂ component, which has heavy tails; the interval (31.4, 36.3) is reproduced.

## 2026-11-08 (session 22, continued) — Results near a physical bound

**D87. Bounded outputs (review item 20, first NMI gap).** `model.output.lower_bound` / `upper_bound`. Sources:
Westwood et al. 2023 (IUPAC Technical Report, *Pure Appl. Chem.*, methods for the SI-traceable value assignment of
purity), 4.1.1: "a w ± U95 % symmetric interval can be treated as specifying the asymmetric interval
w − U95 % ≤ w ≤ 1 g/g", and 4.2.5, which lists as options a Monte Carlo evaluation "that enables constraining the
estimate to be between limits" (its refs. Toman et al. 2016 and Elster 2014) or truncating the reported interval;
Toman, Nelson & Lippa 2016 (*Metrologia* 53, 1193), §3, constrain a purity with a rectangular prior R(0, 1).
Implemented:

- GUM: y ± U (after the CMC rule) truncated at the bound it crosses; the statement reads y +U_U/−U_L at the
  decimal place of the rounded U, with a sentence on the truncation; a warning when y itself is outside.
- MCM: the draws outside the bounds are discarded (the posterior for a rectangular prior over the bounds, when
  the MCM PDF is taken as the likelihood-based state of knowledge); fraction inside, mean, standard deviation,
  symmetric and shortest intervals; at least 100 draws must remain.
- Report section, JSON `bounded`, expected values `gum.bounded_low/high`, `mcm.bounded_*`; app fields and results.

Library: `bipm-isrd-06-qnmr-ba-btmsb-d4-cd3od` now has `upper_bound` 1 g/g. The statement reproduces the printed
999.8 +0.2/−1.5 mg/g (as (0.9998 +0.0002/−0.0015) g/g). The restricted Monte Carlo result (independent numpy, 10⁷
draws, `tools/research/qnmr/isrd06_bounded.py`): 62.0 % of the draws inside, mean 0.999 320 g/g, u 0.000 488 g/g,
shortest 95 % interval [0.998 394, 1]; the program (10⁶ draws, five seeds) agrees within 1 × 10⁻⁶ in the mean and
3 × 10⁻⁶ in the lower end. The two evaluations answer different questions: the truncated GUM interval keeps the
estimate 0.999 77 and only cuts the interval, the restricted MCM moves the estimate to 0.999 32 and narrows the
interval to 1.6 mg/g; for a purity this close to 1 the choice should be stated. Unit test: a normal input with
bounds [0, 1] against the truncated normal (mass 0.904 419, s.d. 0.238 75).

## 2026-11-08 (session 22, continued) — Degrees of equivalence of the Linear Pool and the Bayesian procedure

**D88. Linear Pool and Bayes degrees of equivalence (MRA, leave-one-out, bilateral).** `leave_one_out` and
`bilateral` now apply to every procedure requested; the report has a table "Degrees of equivalence by procedure",
the JSON `linear_pool_degrees_of_equivalence` and `bayes_degrees_of_equivalence`, the expected values `doe` →
`linear_pool` / `bayes` → `unilateral` / `bilateral`.

- Bayes with known u (NICOB DoEUnilateralBayes.R with σ_j = u_j, manual §A.5.2): D_j = x_j − μ̂ (posterior mean),
  draws x_j − μ_k + N(0, τ_k² + u_j²); leave-one-out with the posterior of the other results and the same prior
  (NICOB passes the same τ prior scale); U95 % symmetric about the mean of the draws, as in the code. (μ, τ) are
  drawn from the exact grid posterior (τ from the grid weights, μ | τ normal), so D is exact and only U carries
  Monte Carlo error. Not for Laplace effects.
- Linear Pool: the definitions of the manual §A.5.3 (see F100).
- Independent numpy check (`tools/research/consensus/nicob_doe.py`, 10⁶ draws) on ⁶⁰Co and PCB 28: U95 % within
  1.3 % (rechecked in session 24 after the fix of D112: within 1.04 %), Bayes D exact, Linear Pool D within the Monte Carlo error of the pool mean; significant bilateral pairs
  ⁶⁰Co: LP MRA 22/171 (port 22), LP LOO 0 (0), Bayes MRA 3 (3), Bayes LOO 7 (6, one pair at the edge); PCB 28 LP
  MRA 6/15 (6), LOO 2 (2). The ⁶⁰Co project now also checks the Bayes consensus value of Exhibit 21: 7062.03,
  u 4.59, (7053.1, 7071.4) kBq against 7062, 5, (7053, 7072) (MCMC, printed to the unit).
- Observation for the article: the MRA bilateral DoE of the Linear Pool contain only u_i and u_j, not the dark
  uncertainty, so with heterogeneous results 22 of 171 pairs of ⁶⁰Co are significant against 3–9 by the other
  procedures; the procedure matters as much for the DoE as for the consensus value (D66).

**F100. NICOB R code vs manual — Linear Pool degrees of equivalence (class n, methodological; for the article).**
The manual (§A.5.3) defines D_j,k = x_j + e_j,k − μ̂ (MRA), D*_j,k = x_j + e_j,k − x̃_−j,k (leave-one-out) and
B_ij = D_i − D_j from the same draws, e_j from N(0, u_j²) or a t. The code differs: DoEUnilateralLinearPool.R in
the MRA version subtracts the pool draws z_k instead of μ̂ (so U also contains the spread of the pool), and
DoEBilateralLinearPool.R always uses leave-one-out pools, draws e_j by resampling the centred pool of the other
results (the participant's own u_j does not enter) and sets B_ij = x_i − x_j. The program implements the manual.
Also noted in the code: "AP CHECK" comments on the treatment of excluded participants (D86).

## 2026-11-08 (session 22, continued) — PDF reports

**D89. PDF reports (review item 20, third NMI gap).** `uncertainty run … --format pdf` (or `-o report.pdf`),
`check --report validation.pdf`, the FFI option `pdf` (base64) and *Export report (PDF)* in the app. The Markdown
report of every project type is laid out on A4 by `project/src/report/pdf.rs`: headings, paragraphs with bold
runs, bullet and numbered lists, tables with the column alignment of the Markdown (column widths from the content,
cells wrapped, the header row repeated after a page break), rules, and a footer with the title and "page n of N".
Charts stay in the HTML report. Text is set in DejaVu Sans and DejaVu Sans Bold 2.37 (Bitstream Vera licence,
`project/fonts/LICENSE`), embedded whole and compressed (Type 0/CIDFontType2, Identity-H, with a ToUnicode map
so that the text can be searched and copied); about 0.75 MB per report. The fonts are not subset, because the
subsetting crate needs Rust 1.85 and the workspace declares 1.75. Dependencies: pdf-writer 0.12, ttf-parser 0.25,
miniz_oxide 0.8 (MIT/Apache/Zlib, pure Rust). The output is deterministic (no creation date; the generation date
is in the text), so the SHA-256 of a filed PDF can be recomputed. A library test checks that the font has a glyph
for every character of every library report in both languages. Signed packages (7.11.3) remain open: the PDF and
the project digest give integrity checks, not signatures.

**D90. Reporting the findings to the issuing bodies (review items 8 and 18; decision of the author, 2026-11-09).**
The findings are not communicated to the issuing bodies before submission. The c1 findings of the article
(Table 4) are sent to them as technical notes after acceptance, so that the notes can cite a peer-reviewed record;
the replies are recorded here. The pre-review had recommended reporting before or with submission, partly so that
the replies could confirm the findings; that check is taken over by the independent recomputation of the c1
findings by a person who has not seen the code, which remains required before submission. The article states the
decision (Section 7 and the note to Table 4). The F97 question to the BIPM qNMR team follows the same rule.

**D91. The article as one paper in four parts (decision of the author, 2026-11-09).** The software and its use in
laboratories are not split into separate papers (AQA, SoftwareX) but added to the article: Sections 2–3 the program
(methods; software design: architecture, project file, numerical implementation, quality assurance, interface),
4–5 the validation, 6–7 what the recomputation revealed, 8 the use in laboratories (typical uses with the ISO/IEC
17025 clauses, Table 5; software validation and technical records; statements; learning with the guide), 9
discussion, 10 availability. The guide for authors (as indexed; the publisher's page refuses automated access):
research papers up to 30 pages, abstract at most 250 words, 3–5 highlights of at most 85 characters. The abstract
has 222 words; the review copy has 20 pages (A4, 1.5 line spacing, 11 pt). New Figure 2 is a screenshot of
the application; figures renumbered (1 architecture, 2 application, 3 findings by document, 4 procedures).
Supplementary material S1–S6 is written by `tools/research/article_supplementary.py` (S1: 286 projects, 1865
compared values, all within tolerance; S5: the validation report of the library, to be regenerated at the release
commit).

**D92. The program is named KAPSAM (decision of the author, 2026-11-09).** The working name *Uncertainty
Calculations / Belirsizlik Hesaplamaları* described the program but could not be cited, searched for or remembered
as a name. *Kapsam* is Turkish for *scope, coverage*: the coverage factor and the coverage interval of the GUM are
*kapsam faktörü* and *kapsam aralığı* in Turkish, and the program aims to cover the GUM suite and its sector guides.
It is written in capitals, uses only ASCII letters (no İ/I problem across keyboards and file names) and is read the
same way in English and the other European languages ("KAP-sam"); *Mihenk* (touchstone) was considered and set
aside because English readers tend to say "my-henk" and its capital form needs the dotted İ. A web search found no
software of that name in metrology. User-visible names change: the window and application titles, the Windows
executable (`kapsam.exe`, file description and product name), the Linux binary, the macOS bundle, the Android
and iOS labels, the command-line tool (`kapsam run …`, `kapsam check …`), the package names (`kapsam-windows-x64.zip`
…), the software name and citation in every report, `CITATION.cff`, `NOTICE`, the guides and the article title
(*KAPSAM: open-source software for measurement uncertainty, validated against the worked examples of the guidance it
implements*). Internal identifiers stay, so that existing files and builds keep working: the project file format
`uncertainty-calculations/project`, the Rust crate and Dart package names, the engine library
`uncertainty_ffi`, the application ids (`org.tubitak.ume…`) and the repository address. Entries above this one keep
the old name, as recorded at the time.

**D93. Suncal benchmark extended to every project Suncal can express (decision of the author, 2026-11-09).** The
first benchmark (D74) covered 107 measurement models without correlations or intermediate quantities. The script
now also passes correlated inputs as correlation coefficients (sampled only when the correlated inputs are all
normal, so that both programs draw from a multivariate normal), substitutes intermediate quantities into the output
expression, writes log10 as ln(·)/ln(10), passes curvilinear trapezoids exactly and beta inputs (GUM only) by their
standard deviation, and adds three new sections. Results (`docs/research/benchmark-suncal.md`, supplementary
material S4): 171 projects.

- 135 measurement models (24 with correlations or intermediates): first-order u to 6.4 × 10⁻¹², estimates
  identical except the two second-order projects of D74.
- 12 models with several outputs (JCGM 102): u to 1.6 × 10⁻¹⁴, correlation coefficients to 3.1 × 10⁻¹⁴.
- Monte Carlo: 79 comparisons (68 single-output, 11 multivariate), largest relative difference of the standard
  deviations 2.9 × 10⁻³, largest |z| 2.4, probability 0.75 for 79 independent comparisons. (The largest |z| of
  D74, 3.0 for GUM-5 Ex. 1, is now 0.6: Suncal's global generator is consumed in a different order.)
- 6 ISO 6143 calibrations (straight lines with York's fit, quadratic, exponential and power functions with
  orthogonal distance regression): parameters to 1.8 × 10⁻⁴ of their standard uncertainties; standard
  uncertainties of the parameters differ by up to 7.5 × 10⁻³ (NO₂ analyser, Γ = 1.27; ISO 6143 B.3 power
  function, Γ = 1.16). The cause is the definition of the covariance: York and ODR give the Gauss–Newton
  approximation (JᵀJ)⁻¹, KAPSAM propagates the inputs through the minimum with the full Hessian (ISO 6143 A.2,
  A.6, A.7), which adds terms proportional to the residuals and reproduces the covariances printed in ISO 6143
  (core tests). The Gauss–Newton covariance computed at KAPSAM's own solution agrees with Suncal's to 6.3 × 10⁻⁵
  (8 × 10⁻⁹ for the York fits). Not a finding; stated in the article.
- 18 conformity assessments: 32 conformance probabilities and global consumer and producer risks (normal and gamma
  processes) to 1.4 × 10⁻¹⁰.
- Not compared (listed in S4): ensembles and implicit models (6), Monte Carlo-only models (3), calibrations with
  covariances between points (2), lognormal measurement distributions, posterior specific risks and global risks
  with an uncertainty relative to the value (GUM-5 Ex. 10, EURACHEM compliance B3). Top-down evaluation,
  proficiency testing, precision experiments, control charts, sampling, consensus values and error functions have
  no counterpart in Suncal; an independent check of these by spreadsheet formulas is planned (next entry).

**D94. Spreadsheet verification workbooks (decision of the author, 2026-11-09).** For an independent check of
the project types that Suncal cannot express, and for laboratories that validate software against a spreadsheet,
KAPSAM writes an .xlsx workbook that recomputes a result with ordinary spreadsheet formulas
(`kapsam run p.json -o p.xlsx`; module `project/src/workbook.rs`, writer `project/src/xlsx.rs`, no new dependency).
KAPSAM writes the data of the project and the formulas, never a computed value except its own results on the sheet
Check, which are fixed numbers beside the spreadsheet's with the difference and a tolerance; the workbook asks the
spreadsheet program to calculate everything on opening. Excel functions introduced after 2007 are avoided (STDEV,
NORMSINV, BETAINV), so the formulas work in every version and in LibreOffice.

- Measurement models (first stage): inputs with x and u(x) from the distribution parameters (GUM 4.2, 4.3; JCGM
  101 6.4), the model and its intermediate quantities as formulas in one column at the estimates and two per input
  (xᵢ ± h, h = 0.001 u(xᵢ)), sensitivity coefficients as central differences (the idea of Kragten's spreadsheet,
  QUAM:2012 Appendix E, with a step small enough for 10⁻⁶ of u(y) and large enough for the rounding of 15 digits:
  0.01 u left a truncation error of 9 × 10⁻⁶ in the ratio model of NUM 3), the law of propagation with the
  correlation matrix, Welch–Satterthwaite and k from the t-distribution through BETAINV (non-integer ν, as KAPSAM's
  exact rounding; INT(ν) for truncation). ν_eff, k and U are not compared when higher-order terms are requested
  (KAPSAM's include them) or with correlations (Welch–Satterthwaite does not apply).
- `tools/research/spreadsheet_check.py` writes the workbook of every library project, recalculates it in
  LibreOffice Calc (headless, UNO) and reads the sheet Check: 135 model workbooks, 3257 compared values, all within
  tolerance (`docs/research/spreadsheet-check.md`). Largest ratio of difference to tolerance 0.44 (ν_eff of M3003
  K1).
- Proficiency tests (ISO 13528): median, MADe, nIQR (QUARTILE, the linear interpolation KAPSAM uses), Algorithm A
  with one column per iteration and the stopping rule of C.3.1 written as a formula (ROUND to three significant
  figures; the result is the first iteration that meets it, so the iteration count is compared too), the assigned
  value and u(x_pt) with the components of Formula (3), σ_pt, δ_E, z, z′, ζ and Eₙ; homogeneity (B.3 analysis,
  F₁ and F_m with CHIINV and FINV, √c) and stability (B.5). The Bayesian between-unit posterior is not covered.
- Precision experiments (ISO 5725-2): Forms B and C (rounded with ROUND when form_decimals is given), Mandel's h
  and k, the first Cochran test, Grubbs' single tests, and for the analysis of variance m̂, s_r, s_L and s_R from
  the retained results. Not covered: REML estimates, repeated Cochran and double Grubbs tests, critical values,
  relationships (8.5).
- Top-down (Nordtest, MUPR, ISO 21748): precision from series, groups, duplicates (pooled, normalised, mean range,
  with the selection by mean), control limits, stated values and level-dependent models, mean of n results on p
  days, conversions; bias components from their references (single-CRM formula included); further components; the
  combination at every level with ranges, multiplicities and the recovery correction; k. Recovery, the
  staggered-nested design and the ISO 21748 reproducibility component enter with KAPSAM's values, marked as such.
- Library: 189 workbooks (135 models, 9 proficiency, 6 precision, 39 top-down), 4678 compared values, all within
  tolerance on the first run of each new type.
- Laboratory use: `kapsam check <files> --workbooks DIR [--report FILE]` writes the workbook of every project
  that has one into DIR, and the validation report gains a section *Independent recalculation in a spreadsheet*
  listing each workbook with its SHA-256 and an empty column for the person who opens it in Excel to record the
  outcome (initials, date). CI: a job `spreadsheets` installs LibreOffice Calc and runs
  `tools/research/spreadsheet_check.py` on the whole library at every push; the table goes to the job summary.

**D95. Use of AI declared; independence of the checks (decision of the author, 2026-11-10).**
Papers whose research method is machine learning are desk-rejected unless they meet four criteria; the
paper uses no such method, but its development with an AI coding assistant needs a precise statement. Changes:
Section 3.4 gains a bullet on development with the assistant (its output treated as unverified; correctness rests on
values it did not produce and on the review of every discrepancy against the source); Section 9 separates two
meanings of *independent* (another implementation, another person) and adds Table 6 (each check, who produced it,
what it shares with the program); the claim of an AI pre-review is removed (Sections 4.3, 9, 10); Section 10 keeps
only the availability; the publisher's declaration on generative AI in the manuscript preparation process is added
before the CRediT statement. A cover letter (`docs/article/cover-letter.md`, Turkish translation
`cover-letter.tr.md`) states that the work is not a machine-learning study and why it is submitted there.
The recomputation of at least ten c1 findings by a metrologist who has not seen the code remains required before
submission; it is the one check that is independent of both the program and the assistant.

**D96. Ten papers read and cited (decision of the author, 2026-11-10).** The author supplied the full texts of the
ten candidates of a literature list of the article (removed with the texts of the article, D130; licensed; used
locally, not in the repository). Each was read in full and cited only for what it states:

- Greif, Schrepf & Richter 2006 (PTB): validation as objective evidence that refined requirements are fulfilled; the
  case study of a GUM-supporting program included the reproduction of the GUM appendix examples, with several
  hundred black-box cases checked for value, significant digits and rounding. Cited in Section 1 as the closest
  precedent of the library and in 8.2 for validation as the specification of testable requirements.
- Désenfant & Priel 2006 and 2017 (LNE): the four routes to an uncertainty (modelling, single-laboratory validation,
  interlaboratory validation, proficiency testing) and the statistical-model approach as a simplification of the
  measurement model; a model uncertainty much smaller than interlaboratory spread points to a missing component.
  Section 2.1.
- Shirono et al. 2016: the two causes of inconsistent interlaboratory data (unknown random effect, unskilled
  laboratories), different reference values from consistent-subset and random-effects models. Section 2.4.
- Lira 2011: Monte Carlo propagation through a least-squares fit and the use of the curve (Section 5, Limitations);
  its first example is CCQM-K25 PCB 28, the same six results as the library project
  `nicob-pcb28-sediment-degrees-of-freedom` (checked value by value against Lira's Table 1). Section 7.1 now compares
  the reference values of that comparison: KCRV 33.64 ng/g (u 0.60, the arithmetic mean), Lira 33.64 (0.35, equal
  weights) and 34.05 (0.26, inverse-variance weights, ν = 2 laboratory without weight), the program's
  DerSimonian–Laird with bootstrap 33.60 (0.75; τ̂ = 1.71, Q = 68.2 for 5 degrees of freedom) and Linear Pool 33.64
  (1.51): a factor 5.8 in u. Lira's residuals flag laboratories 5 and 6; the leave-one-out DoE flags Laboratory 6 and
  the bilateral DoE only the pair 5–6.
- Huang 2019: argues against the scaled and shifted t of JCGM 101 (s.d. undefined for n < 4; U up to 50.9 % larger at
  n = 4 in his example) and proposes N(x̄, s/(c₄√n)). Cited in 6.5 as a contested position, not as an endorsement.
- Carobbi 2017: ISO 13528 assigned values ignore u(x_i), weighted means use only u(x_i); a modified Algorithm A.
  Sections 7.1 and 9 (not implemented).
- Frahm & Wright 2023: |E_n| ≤ 1 is easily passed when the comparison uncertainty is large; conclusiveness criteria B
  and D, also for proficiency testing. Section 7.1 (not implemented).
- Pendrill 2006 and Forbes 2006: rules of thumb for target uncertainty and guard bands examined in economic terms;
  acceptance limits from the costs of decisions. Section 7.3 (the program reports the risks, it does not optimise
  costs).

The references are renumbered in order of first citation (they were not: [35], [36] came after [37]–[41]), now
[1]–[58] in both languages. Two earlier slips are corrected: Röver, Knapp & Friede 2015 was cited for "the books and
papers of Possolo" in Section 4.1 instead of Possolo & Bodnar 2018 and Possolo & Meija 2022; it is now cited in Section 2.4 for the modified Knapp–Hartung
adjustment of the leave-one-out degrees of equivalence (D86), where it belongs.

**D97. Monte Carlo propagation through the calibration fit (decision of the author, 2026-11-10).** The Suncal
comparison (D93) left open which of two linearisations of the ISO 6143 covariance is closer when the fit is poor:
KAPSAM's exact derivatives of the solution (full Hessian, A.2, A.6, A.7) or the Gauss–Newton approximation of Suncal's
York and ODR fits, which differ by up to 0.77 % in u(b). `tools/research/benchmarks/calibration_mc.py` draws the
calibration data of the eight calibration projects 10⁶ times from normal distributions with their uncertainties and
covariances, repeats the fit (Formula A.3, the program's weights; vectorised damped Gauss–Newton, a draw counts when
the step is below 10⁻⁹ u; no draw failed) and propagates the samples' responses (Lira, Measurement 44 (2011) 2156,
stages two and three). Result (`docs/research/calibration-mc.md`, part of S4):

- Where the linearisations differ (EMUE E3.3, Γ = 1.27; ISO 6143 B.3 power, Γ = 1.16) the Monte Carlo standard
  deviations of the parameters are within 0.15 % of KAPSAM's (standard error 0.05–0.06 %, from 20 batches), and
  0.6–0.8 % below the Gauss–Newton values. For the other fits all three agree within 0.12 %.
- All 13 sample contents: Monte Carlo u(x) within 0.15 % of KAPSAM's.
- ISO 6143 B.3 exponential function: r(b₀, b₁) = −0.999 997; the Monte Carlo s.d. of b₀ and b₁ are 1.4 % above both
  linear values and their means shift by 0.06 u: a nonlinearity of the parameterisation that no linearisation
  captures. The content of the sample, which depends on the well-determined combination, agrees to 0.04 %.
- Numerical differentiation of the refit (central differences, step 10⁻⁴ u, A.2) reproduces the program's
  derivatives to 1.2 × 10⁻⁴ (exponential function 3.9 × 10⁻⁴, where the step meets the ill-conditioning).

The program keeps the full-Hessian covariance; the paper reports the result in Section 5 and in Table 6. A Monte
Carlo option for calibrations in the program itself stays a limitation (Section 9).

**D98. UncertCalc cited (decision of the author, 2026-11-10).** B. Yalçınkaya, UncertCalc: a web-based tool for
measurement uncertainty calculation, J. Chem. Metrol. 19(2) (2025) 128–135 (TÜBİTAK UME; full text supplied by the
author). A Streamlit application with a top-down module (one-way ANOVA of multi-day QC data: repeatability,
between-day intermediate precision, an extra relative component, k = 2) and a bottom-up root-sum-of-squares budget,
for clinical laboratories; verified against Excel and an R script on randomly generated data. Cited in Section 1
(software landscape: another tool that joins top-down and bottom-up evaluation; the statement that no tool covers
the evaluation types of KAPSAM together still holds) and in Section 4.4 (spreadsheet and R recalculation as a check
of software; the KAPSAM workbooks make it on data with published results). References renumbered, now [1]–[59].

**D99. Bibliographic details checked against Crossref and DataCite (2026-11-10).** Every reference with a DOI was
compared with its Crossref record (volume, first page, year); the rest were looked up. Changes: [20] Delker, NCSLI
Measure 13(3) (2021) 45–60, doi 10.51843/measure.13.3.7, title as published ("open-source R software", also in the
OSTI record 1830511); [44] Westwood et al., Pure Appl. Chem. 95 (2023) 1–77 (the issue; online 2022); [24]
Bettencourt da Silva, Talanta 314 (2027) 130826 (issue of April 2027); DOIs added to DerSimonian & Laird, Knapp &
Hartung, Biggerstaff & Tweedie, Wichmann & Hill, Marsaglia & Tsang and Pennecchi & Harris. Possolo & Meija 2022 is a
DataCite DOI (SIM), record consistent. No [verify] mark remains. Standards and guides without DOIs are cited by
their edition.

**D100. Release v0.1.0 and its DOI (2026-11-10).** PR #11 merged into `main`; the author published the release
v0.1.0 on GitHub (the session cannot push tags). Zenodo archived it: version DOI 10.5281/zenodo.24118312, concept
DOI (all versions) 10.5281/zenodo.24118311, record checked through the Zenodo API (title, version, author). The
version DOI is cited as reference [60] in Section 10 and in the data availability statement, and is given in the
cover letter; `CITATION.cff` carries both DOIs and the release date, the README a DOI badge.

**D101. Figures 1, 3 and 4 redrawn (decision of the author, 2026-11-10).** Figure 1 shows the library pipeline, the
engine with its evaluation types and the documents they implement, the interfaces and the validation band (worked
examples and spreadsheets at every change; Suncal and the calibration Monte Carlo as release benchmarks). Figure 3:
(a) findings per document with the 13 confirmed c1 findings marked and counted, the documents without c1 and with
fewer than three findings combined; (b) the effect of each c1 finding, |Δy|/U and |ΔU|/U from
`class-c-impact.tsv` (0.6 % of U for F58 to 34 U for F28). Figure 4: (a) the 16 values of G, four consensus values
and the range of the fourteen procedures of Merkatas et al.; (b) the significant bilateral pairs of the ⁶⁰Co
comparison as 19 × 19 matrices by procedure and version (MRA: DL 4, Bayes 3, Linear Pool 22; leave-one-out: 9, 7, 0),
recomputed by the program from the library project. Sections 6.1 and 7.1 state the two new numbers (effect range of
c1; no significant pair with the Linear Pool in the leave-one-out version).

**D102. The publisher's general author rules applied (2026-11-10).** The journal's own guide for authors refuses
automated access (HTTP 403) and was not read; it is to be supplied by the author. Applied from the publisher's general
pages (read 2026-11-10): (1) generative AI policy (updated June 2026): the
declaration is a separate section at the end of the manuscript immediately before the references (moved there, after
CRediT, competing interests and funding), and states that no image was generated with a generative AI tool (Figures
1, 3, 4 are drawn by `article_figures.py` from the program's output; Figure 2 is a screenshot); (2) highlights: three
to five, at most 85 characters, no acronyms or abbreviations, a separate Word file (rewritten: no GUM, ISO/IEC, c1);
(3) artwork: fonts Arial/Helvetica, Times, Courier or Symbol (figures now in Liberation Sans, metric-compatible with
Arial, embedded), printed lettering at least 7 pt at the final width (`save()` raises every text to 7 pt and checks
that the figure is not reduced at 190 mm: 7.1–7.3 pt), RGB, colour-blind-safe palette, vector PDF for line art and
600 dpi raster copies, figures as separate files and the captions listed at the end of the submission manuscript;
(4) graphical abstract (optional): 5:2, at least 1328 × 531 px at 300 dpi, text in the image, Arial-type font
(`graphical_abstract()`, 3984 × 1594 px); (5) CRediT before the acknowledgements/funding, as in the manuscript.
Journal-specific limits (abstract length, number of keywords, article length, reference style details) wait for the
guide.

**D103. The guide for authors applied (2026-11-10).** The author supplied the guide (PDF of the publisher's page, 20
pages, read in full). Requirements and what was done:

- *Scope:* metrological terms as in the VIM and the GUM; the measurement context and a critical review of the state
  of the art; the cover letter must say how the paper meets these. VIM (JCGM 200:2012) cited in Section 2.1; the cover
  letter (EN, TR) gains a paragraph on the three requirements, the length and the anonymization.
- *Article type:* research paper of at most 30 pages: the anonymized manuscript has 26 (1.5 spacing, figures and
  tables in place, line and page numbers).
- *Double anonymized peer review:* title page and anonymized manuscript are separate files; the manuscript and the
  supplementary material must not identify the author. `tools/research/submission_package.py` now writes
  `title-page.docx` (author, affiliation with postal address, corresponding author, acknowledgements, competing
  interests, funding, CRediT, links for the editor) and `manuscript-anonymized.docx` (no author line, repository link,
  DOI or name in [65], no CRediT, funding or competing-interest sections), rebuilds S1–S7 with the identifying strings
  replaced (two library projects come from the institute's draft procedure), clears the document metadata, and scans
  every file the reviewers see (no match).
- *Abstract* ≤ 250 words without references (238), non-standard abbreviations defined (GUM spelled out; no committee
  codes); *keywords* 1–7 (7); *highlights* 3–5, ≤ 85 characters, file name with "highlights"; *graphical abstract*
  readable at 13 cm (now drawn at 13 cm, lettering ≥ 7 pt).
- *Math:* variables in italics: `article_docx.math_italics` sets quantity symbols with subscripts and single-letter
  symbols in a mathematical context in italics (outside code, URLs and the reference list).
- *Figures:* separate files named Figure_1–4, captions with a brief title; generative AI and figures: the captions of
  Figures 1, 3 and 4 state that they are drawn by a script written with an AI coding assistant.
- *References:* numbered by first citation; DOIs; journal abbreviations (LTWA); software cited as software with
  version, venue, date and identifier: Suncal 1.7.1 [21] beside its article [20], LibreOffice Calc 24.2 [50], NumPy
  [57] and SciPy [58] (the libraries of the recomputations), the program itself [65] as "[software]"; web references
  with the date of access ([24], [21], [50]).
- *Declarations:* generative AI statement in its own section immediately before the references (done in D102);
  CRediT, competing interests and funding on the title page; funding wording from the guide offered to the author.
- *Research data, option C:* data deposited (Zenodo), link to be given in the submission system.
- Spelling: British spelling throughout the body; "numpy" written NumPy.

Open for the author: the e-mail and postal address on the title page, acknowledgements, the funding sentence, the
competing-interest declaration, the recomputation of the c1 findings ("planned"), suggested reviewers.

**D104. Affiliation in English (decision of the author, 2026-11-10).** The 2026 papers with a TÜBİTAK UME affiliation
in Crossref (about 35: MDPI, IEEE, ACS, RSC, IOP, Wiley, AIP, De Gruyter, BIPM) use several forms; the English name
with the abbreviation and postal code 41470 is the most common, and the guide asks for the full standard name
or the standard abbreviation. Used from now on: "TÜBİTAK National Metrology Institute (TÜBİTAK UME), TÜBİTAK Gebze
Yerleşkesi, Barış Mah. Dr. Zeki Acar Cad. No: 1, 41470 Gebze, Kocaeli, Türkiye" (title page, cover letter), short form
"…, 41470 Gebze, Kocaeli, Türkiye" (manuscript author line, CITATION.cff, .zenodo.json); the street address agrees with
the CPEM 2026 papers of the institute.

**D105. Suggested reviewers (decision of the author, 2026-11-10).** Five researchers whose recent work matches the
paper and who are not authors of a document with a c1 finding nor developers of the software compared. The cover
letters list names, affiliations and expertise; the names are not kept in the repository (D152), and the e-mail
addresses (taken from the correspondence addresses printed in their open-access papers) are entered in the
submission system and are not stored in the repository.

**D106. First round of the independent recomputation of the c1 findings (2026-11-11).** A colleague of the author's
institute who has not seen the code filled in the blind form (`tools/research/c1_recheck.py`) for all 13 findings and
marked every printed value as reproduced. The form does not settle the findings either way:

- In nine rows the value was taken from a total or table printed in the document (F40 "matches the tabulated value",
  F42 "from Table B.12", F56 u_c 0.150 mg and F57 u_c 0.0245 dB as printed, F21 from the values entered in the budget,
  F77, F78, F82, F87 "reported value"), i.e. from the very values whose derivation each finding questions.
- In four rows the recomputer's own numbers disagree with the printed result and agree with the program: F28, the
  stated equation with the inputs written in the form gives 57.48 m/s (40.64 only without the factor 2); F39, the
  components written (2.4, 5.0, 3.0 %) give 6.31 % and U = 12.6 %, not 6.4 % and 12.8 %; F58, "2 × 40.7 = 81.4"
  written for the printed 81.5 nm; F90, "u(y) ≈ 4.47" written for the printed 4.7 nmol/mol.
- The remark on F87 describes the example wrongly ("influenza medication or related"; it is Pb in C279a).

Not counted as an independent check; the manuscript keeps "planned". A second-round form (`--round2`) names for each
finding the data to start from (raw data, equations, components) instead of the printed totals, without showing the
program's values, and asks for the intermediate steps.

**D107. Second round of the c1 recomputation; every finding rechecked from the documents (2026-11-11).** The second
form (starting data named) again marks all 13 printed values as reproduced, mostly without intermediate numbers. Each
finding was rechecked from the documents' own printed numbers, without the program:

- From the documents themselves (downloaded 2026-11-11): TN 1900 E4 states v = √(2ΔR_sT/p) with the inputs → 57.48 m/s
  (F28); GUM-5 1.9.1 itself computes pH_X = 7.0043 by the third interpolation and then prints 7.0109 (F78); GUM-5
  15.3.1 and Table 15.1 → independent numpy Monte Carlo 9.930 kN, 10.14 kN only with scale s = 1.75 kN (F77); GUM-5
  Table 4.6 with its correlation matrix and the sum-to-one constraint → u(CO₂) ≈ 4.1, and the printed r(CO₂, N₂) = −0.86
  is consistent only with ≈ 4.1 (F82); EA-4/02 M:2022 S13.9 lists the five observations (mean 49.999 536 mm, the text
  itself says 49.999 54) while the budget S13.10 uses 49.999 55 → d_X = 90.000 23 mm (F21).
- Arithmetic of printed components: F39 √(2.4² + 5.0² + 3.0²) = 6.31 %; F56 unrounded 0.1528 mg → U = 0.3055 → 0.31
  (0.150 only with the drift limit divided by 2); F57 formula E5 → 0.0170 dB; F58 2 × 40.7 = 81.4 and the model gives
  41.0 nm → 82 nm; F87 RMS 3.49 % (mean 3.27 %) → U = 2.87 mg/kg; F90 the form's own 4.47 nmol/mol.
- F40: ISO 5725-3:2023 states "If the difference is negative, set the estimate = 0"; the printed s_R keeps the negative
  component that the same table sets to zero for s_I(T). F42: the form's 0.013283 follows from the parameter
  uncertainties the standard itself calls incorrect, as the finding says.

All 13 stand. The form is not counted as an independent recomputation; in four rows its own arithmetic does not give
the printed value. Evaluation for the author: `c1_ikinci_tur_degerlendirme.docx` (not in the repository).

**D108. Third recomputation of the c1 findings: twelve reproduced independently, F40 reclassified (2026-11-11).** A
second metrologist of the author's institute, not an author and without having seen the code, filled in the
second-round form for all 13 findings from the documents alone (hand calculation, Python, NumPy/SciPy, Monte Carlo up
to 10⁷ trials), with every intermediate step written down. Unlike D106 and D107, every row starts from the data:

- Reproduced (recomputed value = the program's): F21 90.0002 mm (90.000 23), F28 57.48 m/s (u = 0.35), F39 12.6 %,
  F42 0.014246 µmol/mol (own errors-in-variables fit, parameters, S_res and Γ as printed; the printed 0.013283 follows
  from the printed B_LEAST covariances), F56 0.31 mg (u_c 0.1528), F57 0.040 dB (E5 → 0.0170 dB), F58 82.1 nm, F77
  9.91 kN (normal) / 9.93 kN (t, ν = 5), F78 7.0043, F82 3.91 → 4 µmol/mol (20-input LPU), F87 2.87 → 2.9 mg/kg, F90
  4.47 nmol/mol.
- **F40 reclassified c1 → m.** At level 6, MS₀ = 617.90, MS₁ = 55.39, MS_e = 91.11 (× 10⁻⁶) give s₍₁₎² = −26.79 × 10⁻⁶.
  The printed s_R = 15.962 × 10⁻³ % = √((MS₀ + MS₁ + MS_e)/3) is the formulas applied as printed and equals the
  REML estimate with variances ≥ 0 (pooling MS₁ and MS_e, s_r = 8.559 × 10⁻³); 16.331 is s₍₁₎² = 0 throughout (the
  program, D41); 16.781 is s₍₁₎² = 0 in the sum only (ISO 5725-2, 8.4.5.4). The printed row mixes treatments
  (s_I(T) = s_r = 9.545 with s₍₁₎² = 0, s_R with it kept), but its s_R is one of three defensible values, so the finding
  concerns the consistency of the row, not a final result. D107 ("all 13 stand") is corrected accordingly. The 2023
  Table J.2 transcription errors (D41) are confirmed independently: levels 3–5 of Table J.5 cannot be reproduced
  from the 2023 data.
- **F90:** the printed (rounded) inputs of (E3.3.19) alone allow u = 4.14–4.78, since three large terms cancel;
  with the unrounded parameters (full WTLS, `tools/research/emue/e33_wtls.py`) u = 4.52. The finding stands with
  4.5; Table 4 gives both values.
- **F87:** the 3.3 % called root mean square in the text is the arithmetic mean (3.28 %); RMS 3.50 %. With x = 27.8
  (text) U = 2.87 → 2.9; with x_obs = 27.29 (Table E3.4.2) 2.82 → 2.8. The finding stands; its effect is at the last
  digit.
- Further remarks of the recomputer (not yet checked by the program): F82, the printed 5 follows with u(r) = 2 mg,
  the weighing uncertainty of the 2024 committee draft; F77, 10.1 follows with the s.d. of a single observation
  (1.8 kN) instead of the mean's; F57, 0.022 dB follows with s11b = 0.09; F56, 0.150 also follows if one of the two
  rounding terms is left out (the same sum as the drift limit divided by 2); F40, laboratory 2 is a Cochran outlier
  at level 6 (C = 0.585 > 0.496) and was kept (s_R = 14.7 without it); F21, δl_P enters the budget S13.10 with the
  wrong sign.

Counted as the independent recomputation of the c1 findings: 12 confirmed c1 (was 13), 6 m (was 5). Manuscript:
abstract, Section 6.1 (new paragraph on F40), Table 4 (F40 removed, F87 and F90 notes, the "before submission" note
replaced), Section 9 and Table 6 (no longer "planned"; a review outside the institute has not been made), Figure 3b,
highlights and cover letters. The form and its evaluation stay outside the repository.

**D109. The recomputer's further remarks (D108), checked from the documents (2026-11-11).**

- **F40, laboratory 2 at level 6.** With the 1994 data (level 6 is the same in 2023) and laboratory 20 excluded,
  Cochran's statistic on the day-1 differences w(1) is 0.585 for laboratory 2 against the critical values 0.496 (1 %)
  and 0.403 (5 %) for p = 19, n = 2 (ISO 5725-2:1994, 8.1); on w(2) it is 0.479 (straggler). ISO 5725-3 C refers to
  ISO 5725-2 7.3, under which an outlier is discarded "unless the panel for good reason decides to retain" it; the
  example gives no reason, and laboratory 2 is excluded at level 2 only. Without it: s_r = 6.318, s_R = 14.725 ×
  10⁻³ % (formulas as printed; 14.832 with s₍₁₎² = 0 throughout, 14.964 in the sum only), and s₍₁₎² is still
  negative (−7.1 × 10⁻⁶). Recorded with F40 (class m).
- **ISO 5725-3:2023 Table J.2 against the 1994 data: 15 entries**, 12 at level 3 (the second day-1 result of
  laboratories 7–20 repeats the first; for laboratories 11 and 16 the two were equal already), 1 at level 4 (lab 18)
  and 2 at level 5 (labs 2 and 3). D41 ("14 at level 3") and the library note ("one each at levels 4 and 5") are
  corrected. With the 2023 data, level 5 gives s_r = 14.715 × 10⁻³ % against the printed 6.237.
- **F82.** With u(r̂_j) = 2 mg for all three weighings, u(y_CO₂) = 4.50 → 5 and u(y_N₂) = 5.18 → 5, so the printed 5
  could come from an earlier weighing uncertainty (the recomputer names the 2024 committee draft, which is not
  available here). Table 4.1 gives r̂₀ = −152.0247 g and r̂₂ = 717.2743 g (printed −152.0243, 717.2740) and
  u_rpt = s/√7 = 0.18, 0.40, 0.42 mg (printed 0.4, 0.7, 0.6 mg), as already recorded with F82; with these,
  u(y_CO₂) = 3.91.
- **F57.** E5 with s11 = 0.09 for one of the two coefficients (0.05 printed) gives 0.0219 dB, the printed 0.022 dB. One
  possible cause; not identifiable from the example.
- **F56.** Leaving out one of the two rounding terms (0.05/√3 mg) gives Σu_i² = 0.0225 mg², exactly as the drift limit
  divided by 2 does, since (0.1/√3)² − 0.05² = (0.05/√3)². D107's "only with the drift limit divided by 2" is
  corrected: the cause cannot be identified.
- **F77.** A t input with scale 1.75–1.8 kN (the standard deviation of a single observation) gives 10.05 (normal) to
  10.15 kN (t, ν = 5), as in D107.
- **F21.** EA-4/02 S13.6 gives δl_P = −0.004 µm, the budget S13.10 enters +0.000 004 mm; the printed 90.000 25 mm is
  40.0007 + 49.999 55 + 0.000 004. Already part of F21.
- **F39.** With U = 12.6 % the flour interval of Table C.5 is 80 to 282 CFU (log₁₀ half-width 0.2742), not 79 to 285.
- **F28.** The printed u(v) = 0.25 m/s and interval 40.15–41.14 m/s keep the relative uncertainty of 0.605 %, so they
  scale with the estimate; no separate finding.
- **F87.** Equation (E3.4.18) itself uses 0.033 for the root mean square and rounds u′ to "about 5 %"; the reported
  27.8 mg/kg is not the mean 27.29 of Table E3.4.1. Already in the note of F87 (D108).

None of these changes a class or a count. The manuscript adds the Cochran remark to the paragraph on F40 (Section
6.1).

**D110. Revision after a pre-submission review (2026-11-11).** The review was written by an AI assistant (Claude,
Anthropic) in three expert profiles, not by metrologists (corrected in D113). Three reviewer profiles (uncertainty methods;
standards and accreditation; originality and suitability for the journal) read the submission package. Decisions of
the author: one focused paper (the consensus, bound and guard-band discussion of former Section 7 is left for a later
paper); the findings are reported to the issuing bodies after acceptance (D90 kept); the project files keep the
numerical data of the examples; the recomputer's tools are stated as recorded (whether an AI assistant was used was
not recorded). Changes:

- *Counts and supplements.* The findings are partitioned by class and status (Table 5 of the manuscript). F87 moved
  from c1 to c2: with the combined relative uncertainty rounded to 5 % as the example does, the printed U = 2.8 mg/kg
  follows also from the correct root mean square, so a reasonable rounding path gives the printed result (the c1
  criterion now requires that none does). F97 (BIPM qNMR budgets) gained an open c1 part for the combined uncertainty
  of ISRD-01 Table 6 (3.96 against 4.10 × 10⁻⁴). Result: 30 class-c findings, 24 settled (11 c1, 8 c2, 4 m, 1 e),
  6 open. F90: |Δy|/U 0.011, |ΔU|/U 0.038 (unrounded parameters); F58 recomputed 82.1 nm. S2 is regenerated with the
  printed and recomputed values as text (trailing zeros kept), titles without working notes, and every status
  defined; working notes were removed from the impact table (F28, F29, F79, F92).
- *Sources.* Primary source of each project (`tools/research/sources.py`): 37 documents — 25 guidance documents and
  standards (256 projects), 5 BIPM ISRD reports (9), 5 papers and a book (19), 1 unpublished procedure (2). S1 gives
  the kind of source, the basis of the reference values (printed: 207 projects, 1239 values; printed with Monte Carlo
  or MCMC estimates: 21, 149; partly or wholly independent recomputation: 58, 477) and the reference statement of
  each project.
- *Guard-band projects.* The reference values of the three TUR projects were Suncal's output (circular with the
  Suncal comparison). They are now computed from the published guard-band formulas and the JCGM 106 risk integrals in
  SciPy (`tools/research/conformity/tur_risks.py`); the values are identical, the reference statements changed.
- *Monte Carlo tolerances.* `tools/research/mc_seeds.py` runs the 61 projects with Monte Carlo checks with ten other
  seeds (2810 comparisons). First run: 20 outside tolerance from 7 values (GUM-5 E14 and E15, NUM §3 and §8,
  TN 1900 E8, JCGM 102 9.4 correlations in two projects), whose tolerances had been set from the program's own seed;
  in GUM-5 E14 the Monte Carlo mean differs from the printed GUM estimate by the nonlinearity of the model. Their
  tolerances were reset to half a unit in the last digit plus five standard deviations over eleven seeds (generators
  gum5.py, num.py, tn1900.py, jcgm102.py); second run: 0 outside, largest |Δ|/tolerance 0.98. The values with
  |Δ| > 0.9 tolerance (74, 51 of them at half a unit) are listed in `docs/research/near-tolerance.md` (S3).
- *Suncal comparison.* 171 comparisons of 166 projects (five EMUE E2.2 projects compared as models and as conformity
  assessments); Δy/u shown as undefined where the first-order u is zero; the list of projects not compared completed
  (multicomponent conformity, an acceptance-limit-only decision rule) and its duplicate merged; the probability of the
  largest |z| (2.38, P = 0.75) is called a guide because many comparisons are variants of one model.
- *Spreadsheet workbooks.* 3684 of the 4678 compared values are computed by spreadsheet formulas; 994 repeat an input
  or a fixed factor (a cell that is a constant or a chain of bare references to one). Pipes in quantity names no
  longer break the S7 table.
- *Validation report.* Consensus projects are reported as "consensus (NIST Consensus Builder)" and the multicomponent
  project as "JCGM 106, multicomponent" instead of "JCGM 106"; the note on tolerances states the seed rule.
- *NICOB port.* The program's degrees of equivalence (10⁵ draws) vary between seeds by up to 0.8 % (PCB 28) and
  0.44 % (⁶⁰Co) in U95 (relative standard deviation over 20 seeds); the differences from the port (1.7 % and 0.7 %)
  are of that size.
- *Manuscript.* Title "verified" instead of "validated"; related work (Greif and Schrepf 2013, TraCIM, GUM Workbench,
  MUkit and ISO 11352, QUAM errata); former Section 7 removed with Figure 4; Sections 3 and 7 (former 8) shortened;
  Section 5 as a table of comparisons with the interpretations corrected (the calibration differences do not follow
  Γ; the Monte Carlo propagation lies closer to the full-Hessian values, about three standard errors from them);
  Section 6.3 softened and its counts corrected (7 of 11 ¹H tables of six reports, nine of them in the library);
  F79 presented as open; "pre-registered" removed; the ISO/IEC 17025 clauses corrected (7.11.6 added, 7.8.6 and the
  proficiency-testing provider row corrected, ILAC G8, G17, ISO/IEC 17043, ISO 17034, ISO 33405 added); Appendix A
  with the equations not stated in the guidance; a Conclusions section; references 65 → 83, all new ones checked
  against Crossref or the publisher's page except the two software entries (GUM Workbench, MUkit) and the standards.
- *Figures.* Figure 3a counts each finding once by its most severe class; Figure 3b axis in units of U; Figure 2
  without the clipped column and chart; the AI sentence removed from the captions (it is in the declaration).
- *Library.* Bettencourt da Silva (2026) cited as Talanta 314 (2027) 130826.

**D111. Tools of the recomputation of the c1 findings (2026-11-11).** Asked by the author, the recomputer (D108) stated
that an AI assistant of the Claude family (Anthropic), the same family as the coding assistant of this project, was
used in the recomputation. The manuscript now says so (Section 8, Table 8, the declaration on generative AI and the
cover letters): the recomputation is independent of the program's code and of its author but not of the assistant, so
a misreading of a document that the assistant tends to make could be common to both. Against this, most c1 findings
rest on a few lines of arithmetic with the document's own printed numbers (Table 6); for F78 the document prints the
correct intermediate value itself, and F28 was reported independently by Delker (2021). A recomputation without an AI
assistant, or by a metrologist outside the institute, would remove this common mode.

## 2026-11-11 (session 24) — Second round of the pre-submission review

**F101. ISO 5725-3:2023 Table J.2 — transcription errors at levels 3–5 (class c, c1).** Split from F40 at the
reviewers' request (D112). Table J.2 of the 2023 edition differs from Table D.2 of the 1994 edition in 15 entries: 12 at
level 3 (the second day-1 result of laboratories 7–20 repeats the first, which for laboratories 11 and 16 changes
nothing), 1 at level 4 (laboratory 18) and 2 at level 5 (laboratories 2 and 3). Table J.5, which the 2023 edition carries
over unchanged, is reproduced exactly from the 1994 data with the stated exclusions, but not from the 2023 Table J.2:
level 3 s_r 0.652 against 1.739, level 5 s_r 14.715 against 6.237 (× 10⁻³ %). The printed results are therefore not
reproduced from the document's own data; the cause is the data table, not the evaluation. Confirmed independently by
the recomputer of D108 (levels 3–5 of Table J.5 cannot be reproduced from the 2023 data). No corrigendum to ISO 5725-3:2023 was found (D112).

**D112. Second round of the pre-submission review (2026-11-11).** The three reviewer profiles of D110 (an AI assistant;
D113) read the revised package and
asked for nine changes before submission. Decisions and changes:

- *c1 criterion (R1.1).* Rewritten: the inconsistency, once corrected, changes the final printed result at its
  printed digits even with the document's own rounding. Applied to every row: F42 and F58 stay c1; **F90 is open**,
  because the printed (rounded) inputs of (E3.3.19) allow 4.14–4.78 nmol/mol, which contains the printed 4.7; F101
  (below) is c1. Settled c1: 11 (F21, F28, F39, F42, F56, F57, F58, F77, F78, F82, F101); open c1: F29, F85, F90, F92,
  F97.
- *Statuses (R1.8).* Every finding that the recomputer of D108 reproduced is now "independently checked" (all 11
  settled c1, F40, F80, F81, F87).
- *F101 (R2.2)* split from F40 (above): ISO 5725-3:2023 Table J.5 is not reproducible from its own Table J.2.
- *F79 closed as m (R1.3).* GUM-5 eq. (2.3) was transcribed wrongly in Appendix A.2 of the D110 draft
  ([Σⱼ r c u]² instead of Σᵢ Σⱼ r²c²c²u²u²/νᵢ); with the verbatim form the 3.6ν example holds. Eq. (2.3) is
  Willink's (2007) generalisation for correlated estimates with independently estimated variances (his Section 4.2);
  for estimates from the same simultaneous observations his Result 1 (Section 4.1) combines them into one component
  with n − 1 degrees of freedom, as summarised by Willink and Hall (arXiv:1311.0343, 2013, not published in a
  journal). The example applies the rule for independent variance estimates to estimates from the same data: a
  difference of method, not an inconsistency.
- *Variance of Q (R1.4).* Var Q = 2 tr[(AΣ)²] = 2(K − 1) + 4(S₁ − S₂/S₁)τ² + 2(S₂ − 2S₃/S₁ + S₂²/S₁²)τ⁴ is exact; the
  NICOB manual attributes the exact moments to Biggerstaff and Tweedie (1997). The linear term
  4(S₁ − 2S₂/S₁ + S₃/S₁²)τ² that D82 and the D110 draft attributed to their eq. (7) is not the variance of Q, and the
  attribution is withdrawn (the paper was not available here to reread). The public function
  `q_gamma_approximation` had that wrong term; it now has the exact variance, with a unit test against the matrix
  expression. It was not used by any evaluation: the bootstrap uses `q_gamma_approximation_nicob`, which already had
  the exact variance at τ²_M, so no result of the library changes. The "option" of the published form named in the
  D110 draft did not exist and is removed from the text.
- *Monte Carlo tolerances (R1.5).* The seeds 101–110 had set the seven tolerances reset in D110, so their rerun was
  not a test. Seeds 201–210 found 31 comparisons outside tolerance (24 from the Monte Carlo standard deviations and
  correlations of JCGM 102 9.4, t₃ inputs, whose sample standard deviations have no finite variance: u(R) 0.249 Ω
  with seed 207 against 0.13; 7 from tolerances narrower than five standard deviations) and 3 seed-dependent GUM
  validation outcomes (NUM §10), which mc_seeds.py did not count because their tolerance is 0. New script
  `tools/research/mc_tolerances.py` applies one rule to every Monte Carlo value from the project's own seed and
  101–110: tolerance ≥ |mean − reference| + 5 s.d. (69 tolerances widened, at most 2.9 times); 14 values withdrawn
  as reference values (MCM u and r of JCGM 102 9.4, both projects; MCM u of TN 1900 E13 with t₃ inputs, two
  projects; the GUM validation outcome of NUM §10 and TN 1900 E1, which fails with 6 and 1 of 31 seeds). Test with
  the twenty seeds 201–210 and 301–310, not used to set any tolerance: 0 of 5340 comparisons outside, largest
  |Δ|/tolerance 0.93. mc_seeds.py now counts a changed yes/no outcome as a failure. The generators keep the tolerances
  they were written with: run mc_tolerances.py after regenerating a Monte Carlo project.
- *Errata (R2.1).* The errata, corrigenda and amendments of every document with a settled c1 finding were checked on
  2026-11-11 (`docs/research/errata-check.md`): none found except the known QUAM errata; ISO 6143:2025/DAmd 1
  (B_LEAST performance for nonlinear functions) is at the DIS stage and its text was not consulted. Reporting to the
  issuing bodies stays after acceptance (D90); the reviewers' suggestion to inform JCGM-WG1 of the GUM-5 findings
  before its November meeting was not taken up.
- *Version (R2.3).* 0.1.1 (Cargo, app, CITATION.cff, release notes `docs/release/v0.1.1.md`). Every supplementary
  file now states the build it was generated with; the generator refuses a modified tree. The article cites the
  concept DOI until Zenodo assigns the version DOI.
- *S6 (R2.4)* regenerated from the guide (`app/tool/write_learning_docs.dart`), so the guard-band projects show
  their current reference statements.
- *Unpublished procedure (R2.5).* Its two projects moved to `laboratory/` (284 projects, 36 sources); the header of
  the supplementary workbooks no longer names the institute.
- *Source kinds (R1.6).* The three guard-band projects are "test cases constructed for this work" (253 projects and
  1672 values from guidance documents and standards); the reference-value basis is stated per project, so 477 is an
  upper bound for values resting on a recomputation.
- *Recomputation record (R1.2, R2.6, R3.2).* New supplement S8 (`docs/research/recomputation-record.md` with the
  errata check): printed, program and recomputed value of the 13 findings of the form and F101, the start given for
  each, and the derivation of every settled c1 finding. The sentence "every recomputed value agreed" is replaced by
  the three exceptions (F40, F82, F90). The text says what the form records: the recomputer wrote every step, the
  author checked each step against the document; which steps the AI assistant performed is not recorded.
- *Smaller items (R1.7, R3.1, R3.3, R3.5).* NICOB port: DL U95 within 0.7 % (⁶⁰Co) and 1.7 % (PCB 28), Linear Pool
  and Bayes within 1.04 % (rechecked by laboratory code, after a first script compared unordered entries); Figure 3a
  counts the 97 findings that concern a document; Figure 3b shows the 10 c1 findings with a printed U; S4 prints
  max |z| to two decimals; the cover letter takes its subject line from the manuscript title and keeps its lists;
  graphical abstract 253 projects and 1672 values; highlight 4 names the 11 findings; references: GUM Workbench
  Professional 2.4 and MUkit 3.0.12 with their addresses, ISRD-03 (potassium hydrogen phthalate, Rapport
  BIPM-2018/05), Willink and Hall 2013 added, Forbes 2006 and Frahm and Wright 2023 removed (82 references); the
  report numbers of ISRD-06 and ISRD-07 corrected to Rapport BIPM-2019/03 and 2019/04 in the article, the generator
  and the four projects; Section 2.5 states that outlying laboratories are identified by the leave-one-out degrees
  of equivalence and none is excluded automatically.

## 2026-11-12 (session 25) — Third round of the pre-submission review

The three reviews of D110, D112 and this round were written by an AI assistant (Claude, Anthropic) in three expert
profiles, as their last report states; earlier entries that called them "three metrologists" are corrected. They do
not replace the journal's peer review or a reading by a metrologist with access to the source documents.

**F102. JCGM 102 9.4 and NIST TN 1900 E13 — Monte Carlo standard deviations with t₃ inputs (class n, Monte Carlo
dispersion without a finite variance).** With inputs from t-distributions with ν = 3 (JCGM 102 9.4: ν = n − N = 3;
TN 1900 E13: t₃ inputs), the fourth moment of the output does not exist and the sample standard deviation of 10⁶
trials has no finite variance. Single seeds give u(R) = 0.249 Ω (seed 207) against the printed 0.13 Ω. The printed
Monte Carlo standard deviations and correlations of these examples cannot be reproduced stably by any program; they
were withdrawn as reference values in D112 (the estimates, the GUM uncertainties and correlations and, for the t₃
projects of E13, the intervals remain).

**D113. Third round of the pre-submission review (2026-11-12).** Decisions of the author: F101 stays c1 with an
extended definition (c1 now also covers a final printed result that does not follow from the document's own printed
data), so the count stays 11; the author reads ISO 5725-3:1994/Cor 1:2001 and ISO 6143:2025/DAmd 1 through the
national standards body before submission; the author is not an author of the BIPM ISRD reports (the review's
statement was wrong); the declaration on generative AI keeps its wording and adds the pre-submission review.
Changes:

- *Seed override (S1.2, S2.4).* `--seed` and `--trials` did not reach the consensus bootstrap or the multicomponent
  risks: `run` passed only model and multivariate evaluations the overrides. All seed tests before this entry
  therefore left the consensus values at their own seed. Fixed in `project/src/lib.rs` with the test
  `the_seed_on_the_command_line_reaches_the_consensus_bootstrap`.
- *Monte Carlo tolerances (S1.2).* The D112 rule contained |mean − reference|, which lets any systematic difference
  between the program and the reference pass. New rule (`tools/research/mc_tolerances.py`): tolerance =
  max(documented tolerance, h + 5 s), with the documented tolerance as committed before D112 (half a unit in the last
  printed digit and the sampling error of a Monte Carlo reference), h half a unit in the last digit of the reference
  and s the standard deviation over the project's own seed and 101–110. Applied to all 265 Monte Carlo values
  (consensus included, which now vary with the seed). Test with the seeds 201–210 and 301–310, which set no
  tolerance: 0 of 5300 comparisons outside, largest |Δ|/tolerance 0.97 (`docs/research/mc-seeds.md`).
- *GUM-5 Example 14.* Its Monte Carlo estimate and standard deviation were compared with the printed GUM values,
  which the example gives for a different quantity (the Monte Carlo mean differs by the nonlinearity of the model);
  both withdrawn. Library: 1841 reference values (1670 from guidance documents and standards).
- *F102* (above) recorded as a finding; 102 findings, 14 in class n.
- *Claims against code (S2.4).* `docs/research/claims-to-code.md` maps every statement of Sections 2, 3 and
  Appendix A about what the program does to its code and test.
- *Manuscript.* c1 definition extended; Table 6 gives both values of F101 and does not say which table is wrong; the
  recomputer's AI assistant named in the introduction and in the footnotes of Tables 5 and 6; the F58 agreement
  (82.04 against 82.06 nm) stated; five findings reclassified, split or extended (F40, F87, F90, F101, F97); Section
  4.2 gives the final rule and the independent test, the history is in S3; Section 5 states how many values are
  printed, recomputed and Monte Carlo; abstract and conclusions say that 281 of the 284 projects come from the worked
  examples of the 36 sources; Willink cited with sections (4.1 and 4.2 of [50], 4 of [51]) and ν_eff = 2.11 derived in
  Appendix A.2; Appendix A.3 derives the moments from the quadratic form and cites Biggerstaff and Tweedie only for
  the gamma approximation; the sentence on the unpublished procedure removed; "(Section 6.4)" in the introduction
  corrected; "below" in Section 2.5 replaced; the sixth BIPM report named; RP-10 replaced by its factor; the
  LibreOffice versions of the integration server and of the supplements stated with their common result; Figure 1
  "VERIFICATION"; Figure 3 legend inside panel (a); the checkmark in Table 3 replaced by words.
- *Submission package (G1, G4).* The paragraphs between the title and the abstract of the repository copy (the draft
  note and the author line) are dropped by `submission_package.py`, which asserts that nothing else is left there;
  the list of figure captions at the end is no longer appended (the figures carry their captions); a new check
  searches every file of the package for numbers of earlier versions, draft notes, repository paths and open
  placeholders.
- *ISO 5725-3:1994/Cor 1:2001 (S2.1), read 2026-11-12.* The author obtained the consolidated BSI copy of the 1994
  edition with the technical corrigendum of 2001-10-15 (BS ISO 5725-3:1994, 15 March 2002). Its Table D.2 is identical,
  entry by entry, to the data in `core/src/topdown.rs` (`VANADIUM_1994`, levels 2–6), and its Table D.5 is identical to
  Table J.5 of the 2023 edition and follows from D.2 exactly. The 2023 Table J.2 differs from the corrected data in the
  15 entries of D109 (12 at level 3, where the second day-1 result repeats the first). The data table of the 2023
  edition is therefore most likely in error and the printed result is the consistent one; F101 stays c1 under the
  extended definition (a printed result that does not follow from the document's own data). Whether the original
  1994 printing differed in these cells cannot be seen from the consolidated copy.
- *ISO 6143:2025/DAmd 1 (S2.2).* Not obtainable; the document the author found is the published BS EN ISO 6143:2025
  (no corrigenda listed on 30 June 2025). The text says that the amendment could not be checked.
- The licensed copies are not stored in the repository.

**D114. Release v0.1.1 (2026-11-12).** Tag `v0.1.1` on commit 106a6f3 (merge of the third review round), archived by
Zenodo as 10.5281/zenodo.24161568 (all versions: 10.5281/zenodo.24118311). Reference [82] of the article, the cover
letters, `CITATION.cff` and the README cite it. The supplementary material S1–S8 is generated with the binary built
from this commit, so that every file states "KAPSAM 0.1.1 (commit 106a6f306436)".

## 2026-12-17 (session 26) — Tests beyond the worked examples; corrections of the record

**D115. Tests beyond the worked examples and corrections of the record (2026-12-17).** Work after release v0.1.1;
no reference value of the library changes.

- *Settled c1 findings recomputed without the program.* `tools/research/c1_standalone.py` (NumPy only, run in
  continuous integration) recomputes each of the eleven settled c1 findings from the data and formulae of its
  document. It confirms every recomputed value of `recomputation-record.md`. Two program values of Table S8.1 were
  transcribed wrongly and are corrected: F56 u_c = 0.1528 mg (U = 0.3055 mg, printed 0.300; 0.1525 follows from the
  rounded u_i column of K.5.9) and F58 U = 82.06 nm (82.03 nm without the second-order term; printed 81.5 nm).
- *Indicators on the unrounded basis.* The indicators |Δy|/U and |ΔU|/U of `class-c-impact.tsv` were formed from the
  printed digits. For F21 the printed 90.0003 mm and the recomputed 90.0002 mm are roundings of 90.000 254 and
  90.000 232, so that 0.11 U at the printed digits is 0.024 U without rounding. `docs/research/c1-standalone.tsv`
  gives both bases for the eleven findings. Without rounding, four of them exceed 0.1 U (F28 34, F78 0.80,
  F82 0.21, F57 0.18), not five.
- *Convergence with t₃ inputs (F102).* The statement of D112 and F102 that the sample standard deviation has no
  finite variance was wrong: the sample variance has none, the sample standard deviation has (E s² = σ²). What
  holds is that s converges as M^(−(1 − 2/ν)), M^(−1/3) for ν = 3, to a stable law with a long upper tail.
  `tools/research/heavy_tail_convergence.py` measures the exponents (−0.355 for ν = 3; −0.5 within 0.04 for the
  mean and the quantiles and for ν ≥ 5): with 10⁶ trials the standard deviation of a t₃ quantity varies between
  runs by 0.89 %, about twelve times the normal case, and single seeds lie far above (0.249 Ω against 0.13 Ω),
  so that these values cannot be reproduced with a fixed tolerance at 10⁶ trials. The decision of D112 to withdraw
  them as reference values stands. The earlier entries are left as written; the reason is restated in
  `finding-classes.tsv`, `mc-seeds.md` and `mc_tolerances.py`.
- *Closed-form tests.* `core/tests/analytical_mcm.rs`: the Monte Carlo method against 21 cases with known
  distributions, 104 statistics; `core/tests/analytical_gum.rs`: the second-order terms against seven closed forms;
  `core/examples/rng_check.rs`: 2.4 × 10¹⁰ draws of the normal generator. Record: `analytical-mc.md`.
- *Behaviour outside the worked examples.* `project/tests/robustness.rs` (24 tests) fixes the outcome of invalid
  input, of models that are not defined where they are evaluated, of degenerate data and of results out of range.
  Writing them found five cases that gave a number without a warning; the program now reports them: a t input
  with ν ≤ 2 and one with 2 < ν < 4 in the Monte Carlo method, a Monte Carlo standard uncertainty whose standard
  error exceeds 1 % (heavy-tailed model values), a combined variance outside the range of floating-point numbers
  (error), and a dependence that neither the sensitivity coefficient nor the second-order term sees (|x| at 0).
  Identical interlaboratory results now give a spread of exactly zero. Eleven library projects carry one of the
  new Monte Carlo warnings (two with ν = 2 from three observations, EA-4/02 S6 and S12; nine with ν = 3); none has
  a Monte Carlo standard uncertainty among its reference values. Record: `robustness.md`.
- *What the Monte Carlo comparisons of the library can detect.* `tools/research/mc_resolution.py`: of the 265
  Monte Carlo reference values 64 are means, 65 standard deviations, 80 interval endpoints, 6 coverage factors of
  regions, 9 correlations, 12 outcomes of the validation of the GUM result and 29 others (degrees of equivalence
  of the linear pool, one fraction). For models with one output the tolerance is, in the median, 1 % of u(y) for a
  mean, 0.8 % for a standard deviation and 3.6 % for an interval endpoint, that is 12 to 16 sampling standard
  errors: the printed digits set the tolerance, not the sampling error. These comparisons therefore show
  agreement with the printed results; freedom from bias at the level of the sampling error is shown by the
  closed-form tests. Record: `mc-resolution.md`.
- *Comparison with Suncal extended.* `suncal_compare.py` now also compares the Monte Carlo mean and both endpoints
  of the probabilistically symmetric coverage interval for the 68 projects that both programs sample alike: 204
  comparisons, largest difference 0.3 % of u for a mean and 1.2 % of u for an endpoint, largest |z| 2.63
  (probability 0.82 of a larger maximum among 204 standard normal values), 3.4 % beyond 1.96. The rest of the
  benchmark is unchanged to the last digit. Run time for 10⁶ trials on the same machine (48 projects): median
  0.22 s for one call of the command line and 0.20 s for Suncal's propagation inside a running Python process.
  Record: `benchmark-suncal.md`.
- *Coverage.* `tools/research/test_coverage.py` (cargo-llvm-cov, run in continuous integration with a floor of
  90 % for the numerical engine): 95.1 % of the lines of `core/`, 85.3 % of all Rust lines, 91.6 % without the
  command line and the three workbook exporters that are tested by the jobs that run the binary. Record:
  `test-coverage.md`.

## 2026-12-17 (session 26, continued) — Units in the uncertainty budget; the software verification report

**D116. Units in the uncertainty budget of a measurement model (2026-12-17).** The budget gave estimates, standard
uncertainties, sensitivity coefficients and contributions as numbers without units; the units of the inputs stood
only in the table of the input quantities, and the unit of a sensitivity coefficient, which differs from line to
line, was not stated anywhere. A line of the budget could therefore not be read on its own.

- *Results.* Every line of `gum.budget` in the JSON results now has `unit`, the unit of the input quantity (of its
  estimate and of its standard uncertainty), and `sensitivity_unit`, the unit of cᵢ = ∂f/∂xᵢ (GUM 5.1.3). The unit
  of the contributions cᵢ·u(xᵢ) is the output unit, which the results give once as `output.unit`.
- *Rule* (`sensitivity_unit` in `project/src/lib.rs`). Output unit divided by input unit, both written as in the
  project, a unit that is itself a product, a quotient or a power or that contains a space in parentheses:
  "(mg/L)/mg", "mm/°C". For an input with the unit one (`"unit": "1"`) it is the output unit. If the output or the
  input has no unit, the sensitivity coefficient has none. A missing unit is not read as the unit one: the project
  does not say whether the quantity is dimensionless or its unit was left out, and a wrong unit is worse than no
  unit. Units are not parsed or simplified ("g/g" stays as it is); the program has no unit algebra and the text of
  the project is the only source.
- *Reports and application.* The budget table (Markdown, HTML, PDF; English and Turkish) and the budget in the
  application show a column *Unit* after the name of the quantity, the sensitivity coefficient with its unit and
  the output unit in the heading of the contributions, in square brackets as in the other tables of the reports.
  This holds when at least one input has a unit. The budget of a project without input units is unchanged, so
  that its report stays as it was: of the 286 projects of `library/` and `laboratory/`, 136 have a budget; the
  budget tables of 118 change, every other line of every report is the same, and the results differ only by the
  two new fields. The PDF table keeps to the page width (test with nine columns and with long units). The
  sensitivity matrix of a model with several outputs (JCGM 102) is written by other code and is left as it is.
- *QUAM Example A1.* In `quam-a1-cadmium-standard` the purity P, a mass fraction, now has the unit one, so that the
  budget of this example is complete (c_P = 1003 mg/L). No computed value changes; the digest of the project
  printed in its reports does. The file is edited by hand: the files of `library/` are the source
  (`tools/generators/README.md`). The units of the other library projects are not changed.

**D117. The report of `check --report` is a software verification report (2026-12-17).** The report written by
`kapsam check --report` was called a software validation report (D45, D79). What it records is that the program
reproduces published worked examples within documented tolerances: objective evidence that specified requirements
are fulfilled, which is verification (VIM 2.44). Validation is verification where the requirements are adequate
for an intended use (VIM 2.45). For the data-processing software of a laboratory (ISO/IEC 17025:2017 7.11.2) the
intended use includes the laboratory's own models, data and procedures; the laboratory shows this, and the program
cannot show it in its place. The glossary of the guide already drew this line.

- *Texts.* The title is "Software verification report" ("Yazılım doğrulama raporu"). The purpose text says that
  the report records the verification against published worked examples, that it is one input to the laboratory's
  validation of its software for the intended use, and that projects given with `--lab` bring the laboratory's own
  cases into it. The help of the command line, the guides in both languages, `laboratory/README.md`,
  `docs/ROADMAP.md` and `iso17025-mapping.md` follow; examples use the file name `verification.pdf`.
- *What does not change.* The content of the report, the options of the command line and the names in the code
  (`report/validation.rs`, `validation_markdown`, `ValidationItem`). `validation-matrix.md` keeps its file name,
  which tools and source comments refer to, and is headed "Verification matrix". The validation of the GUM result
  by the Monte Carlo method (JCGM 101 clause 8) and validation data of a measurement procedure in top-down
  evaluations are other matters and keep their names.
- *Record.* Earlier entries of this log and the release notes of v0.1.0 and v0.1.1 use the earlier name and stay as
  written. The article in `docs/article` is the version of release 0.1.1 and is not changed with the software;
  later changes are described in `docs/release`.

## 2026-12-17 (session 26, continued) — Correlation coefficients and denominators with heavy-tailed inputs

**D118. Monte Carlo correlation coefficients with a t₃ input; the probability that a denominator changes sign
(2026-12-17).** Two questions were left open by the measurements of D115 on the examples with t-distributed inputs
of three degrees of freedom (JCGM 102 Example 9.4, NIST TN 1900 E13).

- *Correlation coefficients.* A correlation coefficient is bounded, so it has a finite variance for any input. It
  does not converge faster for that, because the sample covariance of two quantities that share a heavy-tailed
  input contains the same mean of squares as the sample variance. `heavy_tail_convergence.py --correlation`
  measures the spread of the sample correlation coefficient of Y₁ = X + E₁, Y₂ = X + E₂ (X of unit variance, E₁ and
  E₂ independent standard normal, exact value 0.5) between 200 samples: with X ~ t₃ it is 2.30e-02, 8.70e-03,
  4.21e-03 and 1.97e-03 for M = 10⁴ … 10⁷ (fitted exponent −0.351, theory −1/3); with normal X it is 7.24e-03,
  2.37e-03, 6.95e-04 and 2.48e-04 (−0.493, theory −1/2). At 10⁶ trials the t₃ case varies six times more than the
  normal case, and ten times more trials reduce the spread by a factor of 2.1. The Monte Carlo correlation
  coefficients of JCGM 102 Example 9.4 are therefore no better suited as reference values than its standard
  deviations; the library has none of them among its reference values (D115).
- *Denominators.* Both examples divide by a quantity whose probability density is not zero at zero, so that their
  outputs have, strictly, no mean and no variance. `tools/research/denominator_sign.py` (NumPy and SciPy, without
  the program) computes from the data of the two library projects the probability per trial that a denominator is
  zero or has the wrong sign: 1.44e-10 for I ≤ 0 in Example 9.4, 4.6e-11 for T₁ − T₀ ≤ 0 and 6.3e-14 for L₀ ≤ 0 in
  E13, that is 0.001 and 0.0005 expected trials in 10⁷. With normal inputs of the same standard deviations the
  probabilities are below 10^(−280 000). The script checks its values against the leading term of the tail of the
  t₃ distribution, 6/(π√3·x³), within 2 %. The slow convergence of the two examples therefore comes from the tails
  of the t₃ inputs near the estimates, not from trials near a pole, and no truncation of the inputs is needed to
  run them.
- *Record and tests.* `robustness.md`, Section 3. Both scripts run in continuous integration with `--check` (the
  convergence experiment in its short version: 100 samples, M up to 10⁶). No code of the program and no reference
  value changes.

**D119. The unit one in the step-by-step explanations; long words in the tables of the PDF reports (2026-12-17).**
Two defects of presentation found while the reports and the guide were read with the units of D116.

- *Unit one.* The step-by-step explanation of an example wrote the unit of an input after its values, also where
  the unit is one: "the value lies between 0.9998 and 1 1", "Best value 5.4919 1". This concerned the 32 inputs
  and the one output with the unit one in 11 projects of the library (the purity of QUAM Example A1 since D116,
  relative atomic masses, numbers of nuclei and ratios of integrals in the qNMR examples). The unit one is not
  written after a value (SI Brochure, 9th edition, 5.4.7); `unit` in `app/lib/src/learn/explain.dart` now leaves
  it out. The beginner's guide in `docs/guide/beginner` was written again by `app/tool/write_learning_docs.dart`:
  33 lines of `examples.md` change in each language, nothing else. The tables of the results and of the reports
  still show "1" in the column *Unit*, where it says that the quantity has the unit one and not that its unit is
  missing (D116).
- *Long words in a table cell.* The PDF writer split a word that is wider than its column only if it was not the
  first word of the cell. The identifier of a project is the only word of its cell, so that long identifiers ran
  over the column "Source" in the software verification report (`kapsam check --report`). `lines` in
  `project/src/report/pdf.rs` now splits any word wider than its line, after a hyphen where
  the part that fits has one and between characters otherwise. Test `a_long_word_stays_in_its_table_cell`. The
  report of the library has 12 pages instead of 11; no value changes. Markdown and HTML reports were not affected.
- *Record.* With the test of the PDF tables the suite has 260 tests. `test-coverage.md` was written again for the
  code of this release: 95.1 % of the lines of `core/`, 85.7 % of all Rust lines, 92.0 % without the command line
  and the three workbook exporters that are tested by the jobs that run the binary. The version number is 0.1.2
  (`Cargo.toml`, `app/pubspec.yaml`, `CITATION.cff`); the release notes are `docs/release/v0.1.2.md`.

**D120. Address of the author: postal code 41400, one form everywhere (decision of the author, 2026-12-17).** The
address is written from now on as "TÜBİTAK National Metrology Institute (TÜBİTAK UME), 41400 Gebze, Kocaeli,
Türkiye". The postal code 41470 of D104 is corrected to 41400, and the longer form of D104 with the street address
(title page, cover letter) is no longer used: the same form stands everywhere. Changed: `CITATION.cff`,
`.zenodo.json`, the author line of `docs/article/manuscript.md` and `manuscript.tr.md`, the signature of
`docs/article/cover-letter.md` and `cover-letter.tr.md`, and the title page, the declaration of interests and the
letterhead written by `tools/research/submission_package.py` and `tools/research/cover_letter_docx.py`. The list of
strings that `submission_package.py` replaces when it anonymizes a text keeps the earlier form beside the new one,
for texts written before this date. The address is not part of the program, of its reports or of the application.
Earlier entries of this log and the archived releases v0.1.0 and v0.1.1 keep the earlier form.

**D121. Release v0.1.2 (2026-12-17).** Tag `v0.1.2` on commit aada6e1 (merge of the changes of D116–D120),
archived by Zenodo as 10.5281/zenodo.25335611 (all versions: 10.5281/zenodo.24118311). `CITATION.cff` and the README
cite it. The release has the packages for Windows, Linux, Android, macOS and iOS that the workflow `Package` built
from the tag; each states version 0.1.2, and the library in each is that of the tag. Zenodo created the record
about two and a half hours after the release, because the notification of the release from GitHub to Zenodo had
timed out. The manuscript in `docs/article` is the version submitted with release 0.1.1 and keeps its reference to
that release.

**D122. Interface: one design on every platform, a layout for telephones, one logo (decision of the author,
2026-12-17).** The application looked different on a telephone than on Windows: the navy and red design and the
logo were used on Windows only, the other platforms had a blue default theme and the icon of the development kit,
and the screens were those of the desktop squeezed into the width of a telephone. No calculation, report or
reference value is concerned; the engine and the library are unchanged.

- *One design.* The navy and red design (`app/lib/src/theme.dart`) is the design on every platform. The earlier
  blue theme and the build switch `UC_TUBITAK_DESIGN` are removed.
- *Narrow screens.* Below a width of 600 logical pixels (`isCompact`) the same colours are used with a layout of
  their own. Home screen: a bar at the bottom with *Home*, *Examples* and *Guide*; the start page has the
  invitation to the guide, *Open project file* and the eleven kinds of project in three groups (uncertainty
  evaluation; calibration and conformity; comparisons and quality control) instead of twelve cards of equal size;
  the example library is a page of its own, with the levels in one line, an icon and the number of examples for
  each field, and each example with its title, level and method. Project screen: the language is in the menu, which
  leaves the width to the title, and the calculation is started from a bar at the bottom instead of a floating
  button that covered the fields. Results: a table of two columns is a list of names and values, a table that fits
  is shown as it is, and a wider one (the uncertainty budget, the scores of a proficiency test) becomes one card
  per row with the headings of the columns as names, so that nothing is scrolled sideways. The tables of the guide
  are wrapped to the width of the screen. Wide windows (desktop, tablets, a telephone held sideways) keep their
  layout; there the selected level is now navy instead of light red, and the field *pressure* of the library,
  which had no name in the interface, is *Pressure* / *Basınç*.
- *One logo.* `tools/logo/render_icons.js` writes the icons of all platforms from `app/assets/logo/logo.svg`:
  Android (the icon for Android 7 and earlier and an adaptive icon, the mark on the navy of the logo, for later
  versions), iOS (square and without transparency, as the system cuts the corners itself) and macOS (with the
  margin of its icons). The launch screens of Android and iOS are navy with the mark instead of white. The icon of
  Windows and the logo inside the application are unchanged. The Linux bundle has no icon file of its own.
- *Guide.* Chapter 1 says where the two parts of the home screen and the guide are on a telephone. The guide gave
  the number of examples as 286, the size of an earlier state of the library; it is 284 (chapters 1, 11 and 12,
  both languages; `docs/guide/beginner` written again).
- *Tests.* Two widget tests at 412 × 892 logical pixels: the start page, the library, a calculation and the
  language menu on a telephone, and all chapters of the guide. The test environment reports every widget that
  does not fit as an error, so that these tests also guard the layout. The application has 30 tests.

**D123. Interface on tablets: the narrow layout below 700 logical pixels, tables that fit the screen
(2026-12-17).** The layout of D122 was checked at the sizes of tablets, upright and on the side (600 × 960 to
1024 × 768 logical pixels, and 1280 × 800 for the desktop), rendered in the test environment with the fonts of the
development kit, in English and Turkish. Four defects were found and removed; none concerns a calculation.

- *Invitation to the guide.* In the wide layout the text of the banner on the start page was not wrapped: in a
  window narrower than about 800 logical pixels, which is every tablet of 8 to 11 inches held upright, it ran out
  of the banner and was cut. It is wrapped now. The defect was that of the desktop layout in a narrow window.
- *Start page between 600 and 700.* The cards of the wide layout need 686 logical pixels for two columns; from
  600 to 686 they stood in one column of twelve cards, each as high as on the desktop. The limit of the narrow
  layout (`compactWidth`) is 700 instead of 600, so that a small tablet held upright has the layout for telephones.
- *Tables of the results.* In the wide layout a table wider than the window was cut and had to be scrolled
  sideways; the budget of a model with units has eight or nine columns and did not fit a window of 1024. A table
  that does not fit is now first drawn with less space between its columns, with which the budget fits 1024. If it
  still does not fit and the window is narrower than 840 logical pixels (`mediumWidth`: tablets held upright), a
  table of two columns becomes a list of names and values and a wider one becomes one card per row, two cards side
  by side; in a wider window it scrolls sideways as before.
- *Tables of the guide.* They were laid out 1000 logical pixels wide in a column of at most 880, so that their
  right edge was cut on every platform, the desktop included. They are as wide as the column now and their text is
  wrapped.
- *What a tablet gets.* Below 700 logical pixels the layout for telephones, from 700 the desktop layout with the
  changes above. iPad: the project is built for iPhone and iPad (device family 1,2; iOS 15 or later) with all four
  orientations, and the icon set has the sizes of the iPad; the package of the workflow is not signed, so that
  installing it on a device needs a developer account, as on the iPhone. Android: one package for telephones and
  tablets (arm64, armv7 and x86-64; Android 7.0, API level 24, or later), with no fixed orientation.
- *Tests.* Four widget tests (group *tablet*): at 744 × 1133 the wide layout, the banner wrapped and nothing in
  the results that scrolls sideways; at 1024 × 768, with the fonts of the development kit because the fit depends
  on the real width of the text, the budget as a table with all its columns; at 600 × 960 the layout for
  telephones; the guide at 744 × 1133 and 1280 × 800 with no table wider than the page. The application has 34
  tests. As in D122, nothing was tried on a device: the sizes are those of the test environment.

## 2026-12-18 (session 26, continued) — Android: the key that signs the package

**D124. Android: one release key signs the package (2026-12-18).** Android installs a version of an application
over an earlier one only if both are signed with the same key. The release build was signed with the debug key
(note of the first packaging, "until a release key exists"), and the debug key is made anew on every machine of the
packaging workflow. The signing certificates were read from two packages: that of v0.1.2 has the SHA-256 digest
`26b7cf57a5fc8180d5df4d960b417e8463f9caed91475fddf61a90eb06d16b6d`, that of the package built from commit 8f5e501
`d346dddce1c8f5d7696e5108798947d7bfc604b779c3c5a708803271d65d6ae0`. No version could therefore be installed over
another: the earlier one had to be removed, and removing the application deletes the projects saved in it with
*Save*, which are in the documents folder of the application.

- *Build.* `app/android/app/build.gradle.kts` reads a release key from the environment (`ANDROID_KEYSTORE_FILE`,
  `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS`, and `ANDROID_KEY_PASSWORD` if the key has a password of its
  own) or from `app/android/key.properties`, which git ignores. With none of the values the release build is
  signed with the debug key as before; with only some of them the build stops and names the missing ones, so that a
  package meant for release is not signed with the debug key by mistake.
- *Workflow.* The job `android` of `package.yml` takes the keystore from the repository secret `ANDROID_KEYSTORE`
  (the file in base64) and the other values from the secrets of the same names. After the build
  `app/tool/android_signature.sh` reads the certificate of the package with `apksigner`: with a key it compares
  the digest with that of the certificate in the keystore and fails the run if they differ; without one it reports
  the debug key in a warning. The digest is written to the summary of the run.
- *The key.* It is created once by the owner of the repository and is in no file of the repository;
  `docs/android-signing.md` says how to create it, which secrets to set and why it has to be kept. Without the
  secrets the packages are signed with the debug key as before.
- *Check.* The package was built here (Android SDK platform 36, build tools 36.0.0, NDK 28.2.13676358, JDK 21).
  Without a key: certificate *CN=Android Debug*. With a key of 4096 bits made for the test and passed as the
  workflow passes it (base64, file, environment): the package carries the certificate of that key, its digest
  equal to the fingerprint `keytool` gives for the keystore and to the digest read from the signing block of the
  package by a separate script. The same certificate with `key.properties` and a relative path. With one or two
  of the values the build stops; with a wrong password it fails; with a key configured and a package signed with
  the debug key the script fails. The four variables set but empty, as in a run without the secrets, give the
  debug key. The test key was discarded.
- *Limits.* Nothing was installed on a device or an emulator: that Android accepts an update with the same
  certificate is the rule of the platform, not a result obtained here. The first version signed with the release
  key does not install over the earlier versions either, which have other keys; the release notes of v0.1.3 say
  so and say how projects are kept (*Save as…*).
- *Correction after the first run of the workflow (same day).* The job built the package and then failed at the
  check: the machines of the workflow have build tools 37, whose `apksigner` writes the lines of the certificate
  in another form ("V2 Signer: certificate …") than that of build tools 36 ("Signer #1 certificate …"), with which
  the script had been tried here. The script reads both forms now, prints what `apksigner` reported if it finds no
  certificate, and was run with build tools 36.0.0, 36.1.0 and 37.0.0 on the two packages built here.

## 2026-12-18 (session 26, continued) — Projects saved on a telephone or tablet

**D125. Telephones and tablets: the projects saved with *Save* are listed and open again (2026-12-18).** On
Android and iOS a project saved with *Save* could not be opened again after its screen was closed, although its
file existed. The defect was found by reading the code and confirmed in two ways, neither of them on a device: by
reading the plug-ins in the versions the application is built with, and by running the code before the change in
the test environment with the folders of a telephone. No calculation, report or reference value is concerned.

- *Where Save wrote.* Android and iOS have no save dialog, and *Save* wrote `<identifier>.json` to the documents
  folder of the application. On Android this is `Context.getDir("flutter", MODE_PRIVATE)`, the folder
  `app_flutter` in the internal storage of the application (`path_provider_android` 2.3.1); on iOS it is the
  `Documents` folder of the application (`path_provider_foundation` 2.6.0), and `Info.plist` has neither
  `UIFileSharingEnabled` nor `LSSupportsOpeningDocumentsInPlace`, so that the Files app does not show it.
- *What Open could reach.* *Open project file* was the only way to a project file. On Android it starts the
  document dialog of the system (`ACTION_OPEN_DOCUMENT`, `file_selector_android` 0.5.2+11), which shows what
  document providers offer; the internal storage of an application is offered by none, and neither the
  application nor its plug-ins declare a documents provider (the provider of the share plug-in serves its own
  cache folder to the share sheet). On iOS it is the document dialog of the system as well (`file_selector_ios`
  0.5.3+7). Nothing in the application listed the documents folder.
- *Two further defects, found while confirming the first.* (1) A new project has no identifier, and the name of
  its file was then `project.json`: every new project saved on a telephone replaced the one saved before it,
  without a question; an example of the library replaced the earlier copy saved under its identifier in the same
  way. (2) On both platforms the document dialog does not return the chosen file but a copy of it in a temporary
  folder of the application (Android: the cache folder; iOS: `asCopy`). The application kept the path of that
  copy, so that *Save* of a project opened with *Open project file* wrote to the copy: neither to the chosen file
  nor to the documents folder.
- *The code before the change, in the test environment* (folders of the test in the place of those of a
  telephone): two new projects saved one after the other left one file, `project.json`, holding the second; a
  file opened with the dialog and saved left the documents folder empty and the copy changed; the message after
  *Save* gave the path of the folder; the home screen had no entry for saved projects.
- *Change.* On Android and iOS the home screen has *Saved projects* (a row above *Open project file* in the layout
  for telephones, a card above the cards of the kinds of evaluation in the wide layout): the `.json` files of the
  documents folder with the title of the project, the name of the file and the date, the one saved last first. A
  project opens from the list, and *Save* then writes to the file it came from; *Share* hands the file to the
  share sheet of the system; *Delete* removes it after a question. A file that cannot be read as a project is
  listed under its name, so that it can be shared or deleted. A project saved for the first time gets a name that
  no saved project has (`project.json`, `project-2.json`, …), so that *Save* never replaces another project. A
  project opened with *Open project file* is opened without the path of the copy and joins the saved projects
  when it is saved. The message after *Save* names the list and the file. A second *Save* is not started while
  one is under way, and a file that cannot be written is reported instead of failing without a message; the last
  two hold on the desktop as well, where nothing else changes and the list is not shown.
- *iOS.* The list is the way to the saved projects there as well. `Info.plist` is unchanged: showing the folder in
  the Files app is a further possibility, which was not taken up because it cannot be tried here and the document
  dialog would still return copies.
- *Projects saved by earlier versions.* A version with the list that is installed over an earlier one shows the
  projects that version saved, as they are in the same folder. This does not help the versions up to v0.1.2: no
  later package installs over them (D124), in them only the project that is open can be sent out of the
  application (*Save as…*), and a project that was saved and closed is lost when the application is removed. The
  release notes of v0.1.3 and `docs/android-signing.md` said that projects to be kept are sent out with *Save
  as…* before; both now state this limit.
- *Documents.* Guide chapters 1, 4, 8 and 12 in both languages (`docs/guide/beginner` written again),
  `app/README.md` (*Where projects are saved*), `docs/android-signing.md`, the release notes of v0.1.3.
- *Tests.* Five widget tests (group *saved projects on a telephone or tablet*), with a folder of the test as the
  documents folder, a file dialog that returns a given file and a share sheet that records what it is given, put
  in through the platform interfaces of the three plug-ins: saving, the list, opening with the content, saving to
  the same file, a second new project beside the first, *Save* pressed twice, sharing and deleting at 412 × 892;
  an example of the library saved twice, in Turkish; at 1024 × 768 the entry of the wide layout, a project left
  in the folder and a file that is no project; a file opened with the dialog and saved; no entry on the desktop.
  The first four fail on the code before the change. The application has 39 tests.
- *Limits.* Nothing was installed on a device or an emulator. That the document dialogs do not reach the
  documents folder, and that the dialogs return copies, is read from the plug-ins and the rules of the two
  systems; what the application does with its folders is tried in the test environment only. To be tried on a
  telephone: *Save*, the list, opening from it, *Share* with the share sheet of the system, and *Open project
  file* followed by *Save*.

## 2026-12-18 (session 26, continued) — Release v0.1.3

**D126. Release v0.1.3 (2026-12-18).** Tag `v0.1.3` on commit d00e275 (merge of the changes of D122–D125),
archived by Zenodo as 10.5281/zenodo.25372991 (all versions: 10.5281/zenodo.24118311). `CITATION.cff` and the README
cite it. The text of the release is `docs/release/v0.1.3.md` of the tag. The release has the packages for Windows,
Linux, Android, macOS and iOS that the workflow `Package` built from the tag. They were read without being run:

- each states version 0.1.3, build 4 (version resource of the Windows executable, `version.json` of the Linux
  bundle, manifest of the Android package, `Info.plist` of the macOS and iOS applications);
- the engine in each carries the version 0.1.3 and the commit of the tag, and has its five entry points;
- the library in each is that of the tag (in the Windows package with the line ends of Windows);
- the Android package has the engine for arm64, armv7 and x86-64 and Android 7.0 (API level 24) as its lowest
  version; the macOS application is built for both processor types; the iOS build is for iPhone and iPad from
  iOS 15 and is not signed.

The Android package of the release is signed with the debug key of its build (SHA-256 of the certificate
`0d97185e0b503c617f466c97d8a8a9c8c1b9644e60f7d865970b3cef45d7ab3c`): the repository held no release key when the
tag was made (D124). The first version signed with the release key will therefore not install over v0.1.3
either. Its release notes have to say so, and that the saved projects are first sent out of v0.1.3 with *Share*
from the list *Saved projects* (D125). `docs/android-signing.md` named v0.1.2 as the last version whose packages
do not install over one another; it names v0.1.3 now.

## 2026-12-18 (session 26, continued) — Earlier editions of UKAS M3003 and EA-4/02: F57 is an error of the coefficient list

**D127. The settled c1 findings are compared with the earlier editions of their documents (2026-12-18).** D109 left
the causes of F57 and F56 open ("one possible cause; not identifiable from the example"). For the technical notes to
the issuing bodies (D90) every number was checked again in the documents themselves, and a note cannot name a
*probable* place of an error. The earlier editions were therefore obtained and compared, and, where an example has a
source, the source. Method: the text of an example is taken from the files of two editions, its numbers are aligned
as two sequences, and every difference is read in its context and, for the entries named below, on the rendered
page. Compared: Appendix K of M3003 (K.1–K.8), Editions 3 → 4, 4 → 5 and 5 → 6; S7 and S13 of EA-4/02, 1999 → 2013 →
2022. The files and their SHA-256 are listed in `docs/research/errata-check.md`; they are not in the repository.

- **F57, UKAS M3003 K.3: the coefficient list of K.3.6 is in error, the result is not.**

  | Edition | s11b | s21b | E5 with the list / dB | Budget / dB | u_c / dB | U / dB | Reported |
  |---|---|---|---|---|---|---|---|
  | 3 (November 2012) | 0.09 | 0.031 | 0.0219 | 0.022 | 0.0246 | 0.0491 | 30.050 dB ± 0.049 dB |
  | 4 (October 2019) | 0.09 | 0.031 | 0.0219 | 0.022 | 0.0245 | 0.0491 | 30.050 dB ± 0.049 dB |
  | 5 (September 2022) | 0.05 | 0.31 | 0.0170 | 0.022 | 0.0245 | 0.0491 | 30.050 dB ± 0.049 dB |
  | 6 (March 2024) | 0.05 | 0.31 | 0.0170 | 0.022 | 0.0245 | 0.0491 | 30.050 dB ± 0.049 dB |

  The other entries of the list (Γ_L = Γ_G = 0.03, s11a = 0.05, s22a = 0.05, s22b = 0.01, s21a = 1), formula E5 and
  the budget are the same in the four editions. Between Editions 4 and 5 the two entries are the only data of
  K.3 that changed (the references to equations and the wording of the paragraph on repeatability changed as
  well); Edition 5 says of itself that "equation fonts have been converted throughout" and that the
  appendices were revised "to address minor errors and to improve clarity" (1.5), and names no change of K.3.
  Edition 4, in contrast, had recomputed the budget: it corrected the u_i of the drift term (0.0016 → 0.0012 dB),
  u_c (0.0246 → 0.0245 dB) and ν_eff (> 500 → > 150), and left the list as it was.
  - The example itself decides for the earlier list, without the editions. (i) With the other coefficients as
    printed, a mismatch term that rounds to 0.022 dB (0.0215 to 0.0225 dB) needs s11b between 0.088 and 0.094, 0.09
    at the digits of the list. (ii) The measured attenuation, 30.05 dB, corresponds to |s21b| = 10^(−30.05/20) =
    0.031; 0.31 is the transmission of a 10 dB step. (iii) ν_eff "> 150" follows from u_c = 0.0245 dB with
    u = 0.009 dB and ν = 3 (165), not from 0.0202 dB (76).
  - s21b has no effect on the result at the printed digits (E5: 0.021 879 dB with 0.031, 0.021 886 dB with 0.31);
    the difference between 0.022 and 0.017 dB is that of s11b.
  - EA-4/02 S7, a measurement of the same kind (30 dB step at 10 GHz), lists s11 = 0,05 and 0,09, s22 = 0,01 and
    0,01, s21 = 0,95 and 0,031 for the 0 dB and 30 dB settings and u(δL_M) = 0,02 dB (E5: 0.0198 dB) in its editions
    of 1999, 2013 and 2022.
  - Conclusion: the printed mismatch term, u_c, U and the reported result of K.3 are the consistent ones; since
    Edition 5 they do not follow from the list printed with them. What the program and the recomputer obtained
    from the list as printed (0.0170 dB, U = 0.040 dB; D108) stands as a computation, and it is not the corrected
    result of the example. D109's "s11 = 0.09 for one of the two coefficients … not identifiable" is settled: s11b.
- **F56, UKAS M3003 K.5: the printed u_c and U are those of the budget of Edition 3.** Edition 3 has ±0.005 mg for
  the rounding at zero (u_i = 0.003 mg); its budget (0.05, 0.058, 0.003, 0.029, 0.115, 0.05 mg) combines to
  0.1500 mg, printed u = 0.150 mg and U = 0.300 mg. Edition 4 changed the limit to ±0.05 mg (u_i = 0.029 mg; its
  clause 1.5.3: "K5.4 has been amended to better reflect common experience") and kept 0.150 and 0.300; with the
  budget printed since then, u_c = 0.153 mg and U = 0.306 mg. Editions 5 and 6 are unchanged in this respect;
  Edition 5 turned the reported result into the error of indication "0.10 mg ± 0.30 mg". D109's "the cause cannot
  be identified" is settled. The finding stands as it is: the result does not follow from the printed budget, and
  here the budget is the later of the two.
- **F58, UKAS M3003 K.6: in all four editions.** The treatment of the two temperature terms (±1.6 nm and ±4 nm,
  added to ±5.6 nm, triangular) is the same in Editions 3 to 6. Edition 5 changed the variation in length from
  ±30 nm to ±42 nm and, with it, u_c from 39.0 nm to 40.7 nm and U from 77.9 nm to 81.5 nm.
- **F21, EA-4/02 S13: since 1999.** The budget S13.10 enters Δl = 49,999 55 mm, while S13.9 prints the mean as
  49,999 54 mm, and δl_P = 0,000 004 mm, while S13.6 prints −0,004 µm, in the editions of December 1999, of 2013
  and of 2022; all three report (90,000 3 ± 0,000 9) mm. The 2022 edition changed u(δl_TA) (0,012 → 0,018 µm),
  u(δl_E) (0,018 → 0,017 µm) and u(d_X) (0,433 → 0,411 µm), and its S13.11 reads "2×0,411 µm ≅ 0,9 µm".
- **F77, F82, JCGM GUM-5 Examples 15 and 4.** The EMUE compendium (2021), the source of Example 1 (F78, where the
  same result is printed), does not contain these two examples. No earlier public version was found; the cause of
  the printed 5 µmol/mol (F82) stays undocumented, as D109 has it.
- **F28, F39, F42.** TN 1900 has one edition. ISO 21748:2010 and ISO 6143:2001 were not available.
- **Limits.** Editions 1 (1997) and 2 (2007) of M3003 were not found. The earlier editions are copies kept by a
  third party, identified by their title pages, running heads and document properties; the file of Edition 6 was
  taken again from UKAS on 2026-12-18 and is identical to the copy used in the audit. No issuing body has yet
  confirmed a finding.

**Consequences for the classification.** F57 stays a settled c1 finding, now by the second part of the criterion,
as F101: the printed result does not follow from the data printed in the document, and the data, not the result,
are in error. It is no longer counted among the findings that change a result. Of the eleven settled c1 findings,
three exceed 0.1 U without rounding (F28 34, F78 0.80, F82 0.21), not four (session 26, first entry); six concern
the last printed digits (F42, F21, F56, F77, F39, F58); in two a printed list or table of data is in error (F57,
F101).

**Changed in the repository.**

- `tools/research/c1_standalone.py`: F57 computes formula E5 with both lists, the two readings of the example that
  decide between them (|s21b| from the measured attenuation, ν_eff) and EA-4/02 S7; its row has no indicator, as
  that of F101. F56 asserts that the budget of Edition 3 gives 0.1500 mg. The assertion on the findings above
  0.1 U names three. `docs/research/c1-standalone.tsv` is written again.
- `docs/research/class-c-impact.tsv` (F21, F56, F57, F58), `recomputation-record.md` (F21, F42, F56, F57, F58, F77,
  F101), `errata-check.md` (new part *Earlier editions and sources*), `validation-matrix.md` (M3003-K3).
- Library: the notes of `m3003-k3-attenuator-30db` and the description, explanation and reference of
  `m3003-k3-attenuator-30db-mismatch-e5` say which list gives which value. No model, input or reference value is
  changed; the second project remains what the list printed in Editions 5 and 6 gives. `tools/generators/m3003.py`,
  the catalogues of the guide and the bundle of the application follow. `library/README.md` is written again by
  `tools/library_index.py` (three rows whose first source had changed earlier).
- `tools/generators/mc6143.py` takes the number of refits as an argument and prints the standard error.

**Corrections of the record.**

- F21 (2026-10-17 and D109): the coaxiality correction is Eq. (S13.4) of EA-4/02; (S13.5) is its uncertainty. The
  recomputation form named (S13.5).
- F39 (2026-10-22): the components 2.4 %, 5.0 % and 3.0 % combine to 6.31 % (6.3056), not "6.30 %".
- F42 (session 26 and `recomputation-record.md`): the Monte Carlo value 0.014 06 µmol/mol was one run of 4000
  refits, with a standard error of 0.000 16. With 200 000 refits the same script gives 0.014 25 ± 0.000 02; the
  analytic value is 0.014 246.
- F77 (`recomputation-record.md`): 15.6.1 of GUM-5 does not attribute the difference between 9.9 kN and 10.1 kN to
  the shape of the distribution. It says that the two "compare well" and that the density of the law of propagation
  of uncertainty is slightly more peaked. With the scale stated in 15.3.1 both values are 9.9 kN.
- F101 (D109, D112 and `recomputation-record.md`): "most likely transcription errors" is replaced by what was
  established. The standard deviations of Table J.5 of 2023 are, digit for digit, those of Table D.5 of 1994 and
  follow exactly from Table D.2 of 1994; the results are those of the 1994 data, and the 2023 Table J.2 differs from
  those data in 15 entries. The clause
  numbers of ISO 5725-2 in D109 are those of the 1994 edition; in ISO 5725-2:2019 the retention of an outlier is
  8.3.3.1, the critical values of Cochran's test are in Table 5, and the rule for a negative between-laboratory
  variance is 8.4.5.4.

The texts of the article in `docs/article/` are those of the submitted version and are not changed.

## 2026-12-19 (session 26, continued) — The tag v0.1.4 precedes its version numbers; the release is v0.1.5

**D128. The release with the corrected record is v0.1.5; v0.1.4 stays as archived (2026-12-19).** The release
`v0.1.4` was published on 2026-12-18 on commit b35ab9b, the merge of the changes of D127, before the commit that
sets the version numbers and adds the release notes (81c94c6) was on the main branch; that commit was merged on
2026-12-19 (f109450). Zenodo archived the tag as 10.5281/zenodo.25385850. The archive was downloaded and compared
with the commit: 872 files, no difference (MD5 of the archive `5cb58be811ef496300a40a800cb31dff`, as Zenodo states
it).

What the tag holds: the code, the library, the tests and the research record after D127, and version 0.1.3 in
`Cargo.toml`, `app/pubspec.yaml` (build 4), `CITATION.cff` (with the DOI of v0.1.3) and the README. A program built
from it reports 0.1.3. It has no `docs/release/v0.1.4.md`. The workflow `Package` built the packages for Windows,
Linux, Android and macOS from the tag; the iOS job was cancelled after fifteen minutes because no runner took it, so
the job that attaches the packages did not run, and the release has none.

An archived version cannot be changed or withdrawn, and a published tag is not moved. *Decision:* the tag and the
archive of v0.1.4 stay as they are, and the release is made again as v0.1.5 from a commit whose version numbers,
citation data and release notes agree with its tag. v0.1.5 differs from the tag `v0.1.4` in `Cargo.toml`,
`Cargo.lock`, `app/pubspec.yaml` (0.1.5, build 6), `CITATION.cff`, the README, `docs/research/status.md`, this
entry and the release notes: `docs/release/v0.1.5.md`, and `docs/release/v0.1.4.md`, which says what v0.1.4 is. No
code, project of the library, reference value or test differs. `CITATION.cff` and the README list
10.5281/zenodo.25385850 as v0.1.4, superseded by v0.1.5. Version 0.1.4 with build number 5 (commits 81c94c6 and
f109450) was not released: no tag points at it.

A release is created only when the commit with its version numbers is on the main branch.

## 2026-12-19 (session 26, continued) — Release v0.1.5

**D129. Release v0.1.5 (2026-12-19).** Tag `v0.1.5` on commit 9320032 (merge of the change of D128), archived by
Zenodo as 10.5281/zenodo.25422790 (all versions: 10.5281/zenodo.24118311). The archive was downloaded and compared
with the commit: 874 files, no difference (MD5 of the archive `8af5bb166eb04e673e6c9e4cbe435b3d`, as Zenodo states
it); its files state version 0.1.5. `CITATION.cff` and the README cite it. The text of the release is
`docs/release/v0.1.5.md` of the tag. The release has the packages for Windows, Linux, Android, macOS and iOS that
the workflow `Package` built from the tag. They were read without being run:

- each states version 0.1.5, build 6 (version resource of the Windows executable, `version.json` of the Linux
  bundle, manifest of the Android package, `Info.plist` of the macOS and iOS applications);
- the engine in each carries the version 0.1.5 and the commit of the tag, and has its five entry points;
- the library in each is that of the tag (in the Windows package with the line ends of Windows);
- the Android package has the engine for arm64, armv7 and x86-64 and Android 7.0 (API level 24) as its lowest
  version; the macOS application is built for both processor types (macOS 12 or later); the iOS build is for
  iPhone and iPad from iOS 15 and is not signed.

The Android package of the release is signed with the debug key of its build (SHA-256 of the certificate
`2f5003a02de0181a0c1e14c7115c474a1170c7fcf0e62c4d362e917d85199196`; the certificate names "Android Debug"): the
repository held no release key when the tag was made (D124). The package does not install over v0.1.3, and the
first version signed with the release key will not install over it either. `docs/android-signing.md` named v0.1.3
as the last version whose packages do not install over one another; it names v0.1.5 now.

`docs/research/findings-index.md` of the tag lists 127 decisions: it was not written again after D128. It is
written again with this entry.

## 2026-12-19 (session 26, continued) — The texts of the article are no longer kept in the repository

**D130. The article and the documents that went with it leave the repository (2026-12-19).** The repository holds
the program, the library, the tests and the research record. The text of the article in the state of release 0.1.1
and the documents that went with it were kept beside them. *Decision:* they are no longer kept here. Removed from
the main branch:

- `docs/article/manuscript.md` and `manuscript.tr.md`, `cover-letter.md` and `cover-letter.tr.md`, `highlights.md`,
  `outline.md` and `measurement-literature.md`;
- `docs/article/figures/` (the figures and the graphical abstract) and `docs/article/supplementary/` (S1 to S8 and
  their list);
- `docs/research/publication-plan.md` and `docs/research/review-2026-11-08.md`.

Kept, and moved to the research notes, is what the scripts generate from the library and the findings:
`docs/article/numbers.md` is now `docs/research/article-numbers.md` and `docs/article/tables.md` is
`docs/research/article-tables.md`; `tools/research/article_stats.py`, `article_figures.py` and `article_docx.py`
write and read them there. The scripts stay. Those that draw the figures, write the supplementary files or put a
document together write to `docs/article/` and read a manuscript from it; that directory is now a local working
directory which the repository ignores (`.gitignore`). Without a manuscript placed there `article_docx.py` and
`submission_package.py` stop at the missing file.

No code of the program, project of the library, reference value or test is changed. The README, the list of the
research notes, `status.md`, `claims-to-code.md`, `documents-needed.md` and the list of the generators name the new
places. Earlier entries of this log name the removed files at the paths they had; the entries are not changed. The
history of the repository and the archived releases up to v0.1.5 are not changed either.

Checked: `article_figures.py` writes `article-tables.md` as it was, apart from the name of the numbers file in its
second line, and draws its figures into the ignored directory; `article_docx.py` reads the three tables from the
new place. `article_stats.py` writes `article-numbers.md` with one row different from the file that was moved; the
cause is older than this change and is the subject of D131.

## 2026-12-19 (session 26, continued) — Two scripts of the article after D127

**D131. The basis of the reference values of the project of F57; the graphical abstract of release 0.1.1
(2026-12-19).** Writing the numbers again for D130 showed two consequences of D127 in the scripts of the article.

*The basis of the reference values.* `tools/research/sources.py` reads the basis of the reference values of a
project from its reference statement (D110). D127 reworded the statement of
`m3003-k3-attenuator-30db-mismatch-e5` from "Recomputed from formula E5 and the data of K.3.6 …; not a printed
result" to "Computed from formula E5 and the list of K.3.6 as printed in Editions 5 and 6 …; not a printed
result. …". The rule looked for "recomput" and therefore placed the project under "printed values":
`article_stats.py` gave 206 projects with 1220 printed values and 57 projects with 474 values of an independent
recomputation, where the stored numbers have 205 with 1217 and 58 with 477. The reference values of this project
are printed nowhere: they are computed from formula E5 and the printed list. The rule now also takes "not a
printed" as the sign of a computed reference. With it every project has the basis it had in v0.1.2, and
`article_stats.py` writes the stored numbers again (205 projects with 1217 values, 58 with 477, 21 with 147);
`near-tolerance.md` is written as it was. At the tag v0.1.5 the stored numbers are right and the rule is not: a
list of the projects written from the tag (`article_supplementary.py`, S1) names "printed values" as the basis of
this one project. No project file is changed.

*The graphical abstract.* `article_figures.py` ended with the graphical abstract of release 0.1.1. The function
checks the counts it prints against `class-c-impact.tsv`: ten of the eleven c1 findings with a shift of the result
or of U, five of them above 0.1 U. Since D127, F57 has no shift (the result of the document is right and its
printed list is in error), the counts are nine and four, and the check stopped the script after it had written the
tables and the figures. The step is no longer run; the function stays in the file as the record of how that picture
was drawn.

Checked: `article_stats.py` and `article_figures.py` run to their end and leave `article-numbers.md`,
`article-tables.md` and `near-tolerance.md` unchanged; `cargo fmt --check`; `tools/research/c1_standalone.py`.

## 2026-12-20 (session 27) — The record of the findings re-examined: F92 withdrawn; classes, statuses and counts

Every class c entry and every entry of class a whose difference is larger than a rounding step was read again
against its document and recomputed with scripts that do not use the program. Four decisions follow. Earlier entries
of this log are not changed; where they disagree with the files named below, the files apply.

**D132. F92 is withdrawn (2026-12-20).** F92 quoted the equation of IUPAC 2024 Example 4I with the left-hand side
[Ag⁺] − [Cl⁻]. The equation as printed (p. 124) is

    K_sp1/√(K_sp2 (V + V_E)/(c(K₂CrO₄) V)) − √(K_sp2 (V + V_E)/(c(K₂CrO₄) V)) = (c(NaCl) V − c(AgNO₃) V_E)/(V + V_E),

that is, [Cl⁻] − [Ag⁺] on the left. This is the mass balance that the library project uses, with both sides
multiplied by −1. Solved as printed it gives c(NaCl) = 9.97601 mmol/L, 0.2399 % below the conventional 10.000 mmol/L:
the "0.24 %" of the document. The value 10.024 mmol/L of F92 follows only from the misquoted left-hand side. There is
no inconsistency in the document, and the question put to Meija et al. [14] does not arise.

- F92 keeps its number and its entry in this log and is listed in `docs/research/withdrawn-findings.tsv`; it is
  removed from `finding-classes.tsv` and `class-c-impact.tsv`. The findings in force are 101 (identifiers F1–F102).
- The note of the project `iupac2024-3a-argentometric-titration-ksp` (and of its generator, the bundled library and
  the two generated lists of examples) stated the misquotation as a property of the document. It now states the
  equation as printed. The model, the inputs, the reference values and the results of the project are not changed.
- Row IUPAC24-4I of the validation matrix: "✅ except F92" becomes "✅".
- `article_stats.py` checks that every F number of this log is either in the register or in the list of withdrawn
  entries, and writes the number of findings from the register, no longer from the largest number in the log.

**D133. Counts and indicators are written by scripts, on stated bases (2026-12-20).**

- *Rows of the validation matrix that name a finding.* `article-numbers.md` gave "227 rows, of which 25 carry a
  finding". The 25 were the rows whose text contains "except" or "; F"; three of them matched by accident ("; Formula
  (12)", "; F 1.563", "; F_U") and most rows that name a finding in their status cell were not counted. The script
  now counts the rows whose status cell names a finding and the different findings named there: 97 rows and 82
  findings before D132, 96 rows and 81 findings after it.
- *Size of the difference on two bases.* For the settled c1 findings `class-c-impact.tsv` carried one indicator per
  finding, for some from the unrounded values and for others from the values rounded to the printed digits (F21:
  0.11; F56: 0.033; F82: 0.20; F42 with the recomputed value as the divisor), while `c1-standalone.tsv` gave both.
  The table now has four columns: |Δy|/U and |ΔU|/U from the unrounded values (`dy_over_U`, `dU_over_U`) and at the
  printed digits (`dy_over_U_printed`, `dU_over_U_printed`). For the settled c1 findings they are the numbers of
  `c1_standalone.py`; `article_stats.py` stops if the two files differ. The recomputed U of F58 is written as 82.1 nm
  (82.06 nm with the second-order term; it was 82.0, the value without it).
- *Thresholds.* The script, not the text, counts the findings above 0.1 on each basis and the size of the others.
  With the thirteen settled c1 findings of D134: eleven have an indicator (F57 and F101 concern a printed list and a
  data table); above 0.1 are four on the unrounded basis (F28, F75, F78, F82) and five at the printed digits (also
  F21); the other seven are at most 7.5 % of the uncertainty on the unrounded basis, five of them below 3 %.
- *Tolerance ratios.* The distribution of |Δ|/tolerance is over the 1743 values with a non-zero tolerance. The other
  98 of the 1841 values are counts and decisions compared for equality, and all are equal; the script now writes both
  numbers.
- *One file of counts.* `article_stats.py` also writes `article-numbers.json`. `article_figures.py` takes the number
  of settled c1 findings from it; scripts that draw figures or build supplements are to read their counts there.
- *Family of F29.* The table of findings by document placed F29 under JCGM 100 (GUM), because the title of the entry
  names a GUM equation; it belongs to NIST TN 1900. The title in the register no longer names the GUM.

**D134. Classes re-examined against their definitions; what counts as a final result (2026-12-20).** The definitions
are those of D12, D73, D84, D112 and D113. One point is made explicit: *a final result is every value that the
document prints as the result of a method it names* — the reported estimate, its standard or expanded uncertainty, a
stated decision, and also a value given as "the result of" a second method beside the adopted one or an uncertainty
formula offered to the user of a certificate. A value that only serves to compute another printed value is
intermediate. The rule is applied to F29, F75, F76 and F98 alike.

| F | was | is | reason |
|---|---|---|---|
| F27 | a | n | the QUAM spreadsheet values are those of the Kragten method; there is no difference to explain |
| F95, F96 | a | n | differences within the Monte Carlo sampling error of the source; not intermediate rounding |
| F47 | a | a,b | Cochran statistics from rounded cell values (a); the text counts four stragglers ("at levels 2 and 4"), while the printed Grubbs statistic of level 4, 0.132, is above the critical value 0.1101: three (b; s_r and s_R unchanged) |
| F48 | a | b | s_R at level 4: 1.915 printed, 1.91755 from the data; no rounding path gives 1.915 (the same value in the 1994 edition); the reported s_R = 1.8 °C is unchanged |
| F49 | a | a,b | slope 0.772 printed, 0.769–0.770 from the data (b); the fitted row follows from s = 0.031 m^0.770 with the rounded factor (a) |
| F50 | a | a,b | the printed "L" is the upper triangular factor, its transpose (b); the area 40.1 follows from k_q rounded to 2.24 (a) |
| F72 | a | c (m) | the workbook follows Eq. (19) of MUPR 2026 as written: in interval I the precision term is not divided by the mean recovery; U = 0.1614 mg/kg at 0.1 mg/kg, against 0.2132 (+32 %) with u(X)/R̄. The printed result follows from the stated method, so it is not c1; the method is not consistent with itself (at the limit of the two intervals the precision term jumps by 1/R̄), so it is a difference of method. Item B6.8 of F17 has the same cause and is not counted as a second finding; F17 stays a,b |
| F75 | b | c (c1) | cg-18 H2.4/A: the intercepts printed for the first-order U(W) of intervals 2 and 3, 10.190 g and 20.311 g, are those of U_gl(W); U(W) at the lower limits is 8.130 g and 15.162 g. A printed uncertainty formula that no other value depends on (slopes, U_gl and R_min are reproduced) |
| F76 | b | c (c1, open) | cg-18 H1.4/B: formula (7.4.4-5) as printed, with the signed quotients of H1.2/B, gives u_rel(δR_Tare) = 1.155 × 10⁻⁶; the printed 5.774 × 10⁻⁷ follows with their magnitudes. With the formula as printed the slope of U_gl(W) is 4.851 instead of 4.479 × 10⁻⁶ (+8.3 %). Open until it is known which reading is meant |
| F98 | a | c (c1, open) | cg-18 H3.4/B: a₁ = 4.287 × 10⁻⁴ and u(a₁) = 1.508 × 10⁻⁴ from the printed E_j and u(E_j), printed 4.280 and 1.485; H3.4/A: u(a₁) 3.637 against 3.627 × 10⁻⁴. The printed values lie outside the range that the rounding of the printed inputs allows, so this is not rounding. Slope of the first-order U(W) 6.113 against 6.127 × 10⁻⁴; U_gl(W) and R_min unchanged. The cause is not known |
| F29 | c (c1, open) | c (c1) | TN 1900 E3 gives 1.11 mPa s as the result of the conventional formula and calls it identical to the Monte Carlo value. The first-order formula gives 1.027 (1.099 with the second-order terms); the output of the NIST Uncertainty Machine shown in its manual (Figure 5) has u(y) = 1 and the same contributions (0.31 %, 31 %, 69 %). 1.11 is the Monte Carlo standard deviation (1.116). The entry "F29 resolved" of session 8 (2026-10-26) had settled it; the impact table still said open |
| F97 | b,c (c1, open) | b,c (c2) | ISRD-01 Table 6: u_c 3.96 × 10⁻⁴ printed, 4.10 × 10⁻⁴ from the inputs; an intermediate value: the assigned purity and U = 0.8 mg/g of the table do not change at the printed digits (U between 0.78 and 0.81 mg/g, whether u_c is combined from the inputs, from the printed c·u, from the printed contributions, or taken as printed) |

F85 and F90 stay open c1, F63 open (m). With F92 withdrawn: 101 findings; a, b, c, n in 28, 38, 34 and 17 findings
(18 a, 9 a,b, 1 a,c, 23 b, 6 b,c, 27 c, 17 n); class c: 29 settled (13 c1, 9 c2, 6 m, 1 e) and 5 open (F63, F76,
F85, F90, F98).

*F97, the count of tables.* The log and the article said "7 of the 11 ¹H tables … by 3–17 %". The range belongs to a
count of 8. `tools/research/qnmr/isrd_budgets.py` now counts the row of the integral ratio by three criteria: the
printed contribution exceeds the product of the printed c and u by more than 3 % in 8 tables (3.2 % to 16.9 %); by
the condition the script applies to all rows (0.03 b + 2 × 10⁻⁷, c recomputed) in 7 (6.3 % to 16.9 %; ISRD-01 Table 6
misses the threshold by 4 × 10⁻⁸); and in 5 (11.1 % to 16.9 %) the intervals allowed by the rounding of the printed
u, c and b do not overlap, so that rounding cannot explain the difference. In ISRD-02 Table 4 and ISRD-03 Table 4,
where u(R) is printed with one digit, rounding can explain all of it.

*Recomputation without the program.* `c1_standalone.py` now recomputes F29 and F75 as well (thirteen findings).

*Errata.* `errata-check.md`: EURAMET lists cg-18 as Version 4.0 (11/2015) without corrigendum or later version, and
the BIPM lists the ISRD reports without erratum or revised version (both read on 2026-12-20).

**D135. "Independently checked" is what the form of D108 records (2026-12-20).** D112 gave the status
"independently checked" to "all 11 settled c1, F40, F80, F81, F87". The form of D108 lists thirteen entries: F21,
F28, F39, F40, F42, F56, F57, F58, F77, F78, F82, F87, F90. F80 and F81 are not on it, and no record of a
recomputation of them by the second person is in this repository; for F101 the record (`recomputation-record.md`,
Table S8.1) is the statement that levels 3–5 of Table J.5 cannot be reproduced from the 2023 data, not a number. The
status of F80, F81 and F101 is therefore "confirmed" until such a record exists. `article-numbers.md` now gives the
class c findings by the kind of confirmation: by the author alone 14 (c1: F29, F75, F101; c2: F5, F33, F41, F81, F89,
F97; m: F69, F72, F73, F79, F80), also by a second person or another author 12 (c1: F21, F28, F39, F42, F56, F57,
F58, F77, F78, F82; c2: F87; m: F40), corrected by an erratum in whole or in part 3 (F10, F12, F14), open 5.

Checked: `python3 -W error tools/research/c1_standalone.py --tsv docs/research/c1-standalone.tsv` (all assertions);
`python3 -I tools/research/qnmr/isrd_budgets.py` (8, 7, 5); `article_stats.py` (the counts above; the checks of the
register against this log and of the two indicator tables); `findings_index.py`; `article_figures.py` runs to its
end. No code of the program, reference value, tolerance or test is changed; one project note is corrected (D132).

**D136. The standalone script also recomputes the power function of ISO 6143 Example 3 (2026-12-20).** For the
exponential function (F42) `c1_standalone.py` had its own errors-in-variables fit and the Gauss–Newton covariance
(JᵀJ)⁻¹. The statement that goes with the finding, "for the power function Table B.12 is reproduced (printed
0.014169, recomputed 0.014171)", rested on the program alone. The script now fits both functions and gives u(x)
with two covariance matrices: Gauss–Newton, and the one that keeps the second derivatives of the residuals,
A⁻¹JᵀJA⁻¹ with A = ½∇²S, which is the propagation of the uncertainties of the data through the fit (Annex A.2).

| Function | u(x), Gauss–Newton | u(x), with second derivatives | printed (Table B.12) |
|---|---|---|---|
| exponential | 0.014246 | 0.0142455 | 0.013280 |
| power | 0.014181 | 0.014171 | 0.014169 |

For the exponential function the two agree to six decimals and the finding does not depend on the choice (the printed
value is 6.8 % below either). For the power function the value with the second derivatives, 0.014171, is the one the
program gives and differs from the printed value by 0.015 %; the Gauss–Newton approximation differs by 0.085 %; both
are inside the "about 1 % relative" that B.2.4 allows for different settings. `c1-standalone.tsv` is unchanged.
Checked: `python3 -W error tools/research/c1_standalone.py` (assertions on x, u(x) and the printed parameters of
both functions).


## 2026-12-20 (session 27, continued) — Reference values: a rule applied to the whole library, an input of EMUE E3.8, origins, completeness of the check, generators, seeds

**D137. A Monte Carlo dispersion statistic is not a reference value where a sampled input has no fourth moment:
the rule applied to the whole library (2026-12-20).** D112 withdrew the Monte Carlo standard deviations and
correlations of the projects of JCGM 102 9.4 and of the two t₃ projects of NIST TN 1900 E13, and named the cause:
inputs that are t-distributed with ν = 3. The rule was applied to the projects in which the seed test had found a
value outside its tolerance, not to every project that the cause covers.

*The rule, written before the scan.* A standard deviation, standard uncertainty, covariance or correlation
obtained from Monte Carlo sampling is not a reference value if one of the sampled inputs of the project comes from
a distribution without a fourth moment (Student t with ν ≤ 4; scaled and shifted t included; a component with
ν ≤ 4 of a Linear Pool included). Estimates, medians and interval endpoints based on quantiles remain. The
program samples a Type A evaluation of n indications as t with ν = n − 1, a pooled evaluation with the pooled ν,
and the indications of a multivariate model as a joint t with ν = n − N; these are inputs in the sense of the
rule.

*The scan.* `tools/research/heavy_tail_targets.py` reads every project, lists the sampled inputs with ν ≤ 4 and
the recorded Monte Carlo values that are dispersion statistics. 29 projects have such an input; 23 of them record
no Monte Carlo value at all. Two recorded values were under the rule, the two that were expected:
`consensus.linear_pool_u` of `nicob-pcb28-sediment-degrees-of-freedom` (1.55 ± 0.1 ng/g; Lab 4 has ν = 2, so the
pool has no variance) and `mcm.standard_uncertainty` of `nist-tn1900-e11-step-attenuator` (0.0224 ± 0.0002 dB;
L_S is t₃). Both are withdrawn as reference values; the program still shows them. The values that remain in
these two projects are means and interval endpoints.

*What the two values did before the withdrawal.* With the eighty seeds of `mc-seeds.md` that set no tolerance the
pool standard deviation of PCB 28 was outside its tolerance once (seed 91008, ∣Δ∣/tolerance 1.04) and the
standard uncertainty of E11 never (largest 0.58). With the seeds 30001–31000 the first was outside 4 times in
1000 (largest ratio 2.85) and the second 8 times in 1000 (largest 2.82). The counts are in
`docs/research/heavy-tail-targets.md`.

*A statistic that is not under the rule.* The first version of the scan also marked `consensus.bootstrap_u` of
the PCB 28 project. The parametric bootstrap of the DerSimonian–Laird procedure draws the laboratory values from
normal distributions and uses ν only for the standard uncertainties that enter the weights
(`core/src/consensus.rs`); its result has all moments. With the seeds 30001–30300 its standard deviation over
seeds was 0.0022 ng/g with a kurtosis of 2.96 and no value outside the tolerance, against a kurtosis of 78.9 for
the pool standard deviation. The scan names the statistics of each kind of evaluation explicitly; the rule text
was not changed.

*For information.* One Monte Carlo mean is recorded in a project with an input of ν ≤ 2:
`consensus.linear_pool_mean` of the PCB 28 project (33.6 ± 0.1 ng/g). The mean of t₂ exists and the rule does
not cover it; with the seeds 30001–30300 it was never outside its tolerance (largest ∣Δ∣/tolerance 0.54, kurtosis
over seeds 2.6). It stays.

*Counts.* The library has 1839 reference values (was 1841), 263 of them Monte Carlo values in 60 projects (was
265). `mc_tolerances.py` names the two values in `HEAVY_TAILED`, so that a later `--write` does not restore them;
the generators of the two projects no longer write them. `kapsam check library`: 284 passed, 1839 values. With the
program of v0.1.5 the results of the two projects are unchanged apart from the comparison that is no longer made;
no other project changes.

Checked: `heavy_tail_targets.py --check` (no value under the rule); all 284 projects before and after with the
same program (1841 and 1839 comparisons, all within tolerance, two files differ, by the withdrawn comparison
only); `mc_resolution.py`; the catalogue of the guide, the beginner's guide and the library bundle of the
application written again by their own tools.

**D138. EMUE E3.8: the uncertainty of the carrier flow as the source states it (2026-12-20).** The project
`emue-e3.8-ammonia-permeation` gave the nitrogen flow as 0.3126 g/min with u = 0.0006 g/min and compared the
combined standard uncertainty with 0.598 µmol/mol, although Table E3.8.5 prints 5.99·10⁻⁷ mol/mol. The source
states the uncertainty of the flow as a relative value, 0.2 %; 0.2 % of 0.3126 g/min is 0.0006252 g/min, and the
project had rounded it to one digit (a relative 0.192 %). The difference between 0.598 and the printed 0.599 came
from this rounding of an input, not from the source and not from the program.

The input is now u(q_m2) = 0.0006252 g/min. Nothing else of the model changes; the seed and the number of trials
stay; no tolerance is changed.

| Reference value | before: reference ± tolerance (program) | after: reference ± tolerance (program) |
|---|---|---|
| `gum.estimate` | 70.796 ± 0.001 (70.795906) | unchanged |
| `gum.standard_uncertainty` | 0.598 ± 0.0015 (0.597828) | **0.599** ± 0.0015 (0.599151) |
| `gum.expanded_uncertainty` | 1.2 ± 0.05 (1.195656) | 1.2 ± 0.05 (1.198302) |
| `mcm.estimate` | 70.796 ± 0.0035 (70.796262) | 70.796 ± 0.0035 (70.796287) |
| `mcm.standard_uncertainty` | 0.598 ± 0.003 (0.597750) | **0.599** ± 0.003 (0.599077) |

The reference for u is now the printed digit. The independent first-order propagation with numerical derivatives
(`tools/research/emue/e38_permeation.py`, NumPy, the program is not used) gives 70.795906 and 0.599151 with the
stated input and 0.597828 with the rounded one. The shares of the variance are 88 % for the permeation rate, 6 %
for the water in the ammonia and 6 % for the carrier flow (was 5 %); the relative standard uncertainty is 0.85 %
(was 0.84 %; the source prints 0.8 %). The explanation of the project, the generator, the validation matrix and
the two rows of the project in `benchmark-suncal.md` follow (Suncal: u = 0.5992, relative difference 0; the other
rows of that record are unchanged, the run times are left as recorded).

Checked: all 284 projects with the same program before and after: 1839 comparisons, all within tolerance; one
project differs, this one. The generator writes the project file as it is in the library apart from the tolerance
of `mcm.estimate` (0.003 in the generator, 0.0035 in the library: D141).

**D139. The origin of every recorded reference value, and what the counts of the classifier mean (2026-12-20).** Question: where does each recorded reference value come from, and do the counts "1364 printed, 477 recomputed"
describe origins?

Done. `tools/research/target_origins.py` writes one row per recorded reference value
(`docs/research/target-origins.tsv`, summary in `target-origins.md`): project, name of the check, value, tolerance,
class of origin, script or program, basis. The classes are: printed in the source; independent script; program
first, then script; external program; origin open. The class comes from the first matching rule of the hand-kept
file `tools/research/target-origins-rules.tsv` (91 rules); a value without a rule is "printed in the source" if the
reference statement of its project names only printed values (`sources.py`, `reference_basis`), and every value of
a project whose statement names a recomputation must have a rule. The script counts the recorded values from the
JSON files without the program and fails unless rows = checks executed = values recorded in every project
(1839 = 1839 = 1839), every rule is used and every script named exists.

Result (library after D137 and D138, engine of v0.1.5):

| Class of origin | Values | Projects |
|---|---:|---:|
| printed in the source | 1520 | 269 |
| independent script | 262 | 51 |
| program first, then script | 30 | 3 |
| external program (Suncal 1.7.1) | 18 | 3 |
| origin open | 9 | 8 |

Against the classifier of reference statements: printed statement 205 projects / 1217 values (1166 printed, 49 by
script, 2 open); printed with Monte Carlo 21 / 146 (135, 5, 6 open); recomputation named 58 / 476 (219 printed, 208
by script, 30 program first, 18 external, 1 open). The statement counts were 1217 / 147 / 477 at v0.1.5 (1364 and
477 of 1841) and are 1217 / 146 / 476 now (1363 and 476 of 1839); no project changed its class. They count
statements of projects, not origins: 62 values of 20 projects with a printed statement are not printed in the
source, and 219 values of 48 projects whose statement names a recomputation are printed. By origin 1520 of 1839
values are printed and 319 are not.

Checked for this entry (each script was run; none calls the program):

- EMUE E3.3, two variants, 11 values: recorded from the program (F90). `e33_wtls.py` (diagonal weights) gives A, B
  and x of both variants. The three values that had no script — u(b0, b1) = −1.3001, u(x) = 4.519 and 4.350 — and
  u(b0), u(b1) are now given by the new `tools/research/emue/e33_propagation.py` (refit, central differences, law of
  propagation with and without the printed covariances of the contents): −1.30009, 4.51941, 4.35027, 16.8893,
  0.0797798, all inside the recorded tolerances; the differences from the program's values are in the sixth digit
  (step of the differences).
- GUM-5 Example 4, 19 values: recorded from the program (generator comment "Analytic derivatives (program)");
  `ex4_composition.py` gives the eight estimates, the eight uncertainties and the three correlation coefficients
  to the digits it prints.
- Three guard-band projects, 18 values: the recorded numbers are the 17-digit output of Suncal 1.7.1
  (`tur_guard_bands.py`, CASES); Suncal 1.7.1 run here returns the same 17 digits, and `tur_risks.py` (SciPy)
  agrees to ten digits. The reference statement of the three projects names the SciPy integration first and
  Suncal second; by origin the order is the reverse.
- `jcgm101-9.4-…-correlated-higher-order`, three projects: `gum.estimate` and `gum.standard_uncertainty` are the
  closed form for bivariate normal inputs, E = x₁² + 2u², V = 4x₁²u² + 4u⁴(1 + r²) with u = 0.005, r = 0.9:
  67.26812, 120.51971, 504.50471 (× 10⁻⁶), now in `tools/research/derived_values.py`.
- New `tools/research/derived_values.py`: 30 values of 14 projects that were neither printed nor computed by a
  script (Table 1 of TR 569: 9; the three projects above: 6; TN 1900 E3 first-order u; TN 1900 E8 trapezoid end
  points; √103 of JCGM 101 9.2.4; s_Rw of TR 569 Example 12; TR 537 §6.1: 2; χ² of MUPR B6; C_m of JCGM 106 7.4;
  IUPAC 5C beta quantiles; IUPAC 4H percentiles by NumPy Monte Carlo; the estimates of M3003 K.5 and EA-4/02 S13).
  The script was written before its first comparison; all 30 values were inside the recorded tolerances at the
  first run.

Findings of this entry (nothing was changed for them):

1. `jcgm101-9.2.3-additive-rectangular`: the interval end points are recorded as "analytic end points ±3.8812".
   The formula quoted in the project's own note, 2√3(2 − (3/5)^(1/4)), gives 3.8794; JCGM 101 Table 3 prints 3.88.
   The difference, 0.0018, is inside the Monte Carlo tolerance (0.016 and 0.018), so the check passes with either
   number; the recorded number is not the analytic one. Class: origin open (2 values).
2. Seven yes/no values `mcm.gum_validated` (TN 1900 E3, E4, E8, E9; NUM §3, §8, §11) are not printed in their
   sources and have no script: the recorded value is the program's outcome. Class: origin open. The five values of
   the same name in the JCGM 101 projects are the entries of the guide's tables.
3. An earlier count, "at least 51 derived values in 12 projects with a printed statement", was a lower bound: it is
   62 values in 20 projects by this table (E3.8 now has 2 instead of 4, since its u is the printed 0.599).
4. The class "printed in the source" of a value without a rule rests on the reference statement of the project;
   the documents were not read again. Two scans support it (values with seven or more significant digits;
   statements with a word of derivation); a value that is recorded with more digits than printed counts as printed
   only if its tolerance is at least half a unit of the last printed digit.

Files: `tools/research/target_origins.py`, `target-origins-rules.tsv`, `derived_values.py`,
`emue/e33_propagation.py`, `tools/research/README.md`; `docs/research/target-origins.tsv`, `target-origins.md`.

**D140. `kapsam check`: a recorded reference value that is not compared is an error (2026-12-20).** A project
records its reference values under `expected`, by kind of evaluation. `kapsam check` compared the sections that
belong to the evaluations a run had made and passed over the others without a word: a section of another kind of
evaluation, Monte Carlo values in a project whose Monte Carlo evaluation is switched off, conformity values in a
project without a conformity assessment. Such a project was reported as passed, and the count of reference values
of the library rested on the assumption that every recorded value is compared.

*The rule, written before the test and before the change.* A recorded reference value is every entry under
`expected` that states a value to be compared: an object with a value and a tolerance, a yes/no outcome, a bare
count; the `level` of a top-down level and the texts are identifiers. For every project the command counts the
recorded values and the comparisons it made. If a recorded value was not compared the project fails, the section
is named and the exit status is 1. With `--no-mcm` the Monte Carlo values are not compared, as documented; the
summary line now says how many.

*The cases* (program of v0.1.5 → required): (a) a measurement model with a correct `expected.gum` and a section
`expected.topdown`: "ok (2 values)", exit 0 → FAIL, the section named, exit 1; (b) a model whose only recorded
values are in `expected.topdown`: "no reference values", exit 0 → FAIL; (c) a model with `"mcm": null` and a
value in `expected.mcm`: ok → FAIL; (d) a model without a conformity assessment and with `expected.conformity`:
ok → FAIL; (e) `--no-mcm` on a project with `expected.mcm`: stays ok, the summary states the number of Monte
Carlo values not compared; (f) a complete project: ok, the summary states "reference values: N recorded, N
compared"; (g) the library: every project passes with recorded = compared.

*Test first.* `cli/tests/check_completeness.rs` holds the cases a to f, `project/tests/library.rs` case g. With
the unmodified program the six tests of the first file fail (a to d by the exit status, e and f by the missing
summary line); with the change they pass.

*A correction of the test, not of the rule.* The first version of the test wrote the analysis of case c as
`{ "gum": { … } }`. Without the key `mcm` the program runs the Monte Carlo method with its defaults
(`project/src/schema.rs`), so the Monte Carlo value was compared and the project passed — correctly; the input was
not case c. The analysis of the cases a to d is now `{ "gum": { … }, "mcm": null }`. The expected behaviour was not
changed; the corrected file was run against the unmodified program again (six tests fail) before it was run
against the change (six pass).

*The change.* `project::recorded_references` lists the recorded values of a project from `expected` as it is
stored, without running anything; `project::completeness` sets them against the comparisons made, section by
section (the Monte Carlo part of a multivariate model and its two validation outcomes are sections of their own);
a section with fewer comparisons than recorded values is reported with both numbers. `kapsam check` prints
`reference value recorded, not compared` under a failing project, counts such a project as failed, and ends with
the line of the totals. The numerical engine (`core/`) is unchanged, and so is every result.

*The library.* `kapsam check library`: 284 passed, 0 failed; reference values: 1839 recorded, 1839 compared.
No project of the library had a value that was not compared: the count 1839 (1841 before D137) was the count of
comparisons and is also the count of recorded values. `kapsam check library --no-mcm`: 281 passed, 3 without a
compared value (TN 1900 E11 and the two Student projects of E13, which record Monte Carlo values only), 1626
compared, 213 Monte Carlo values not compared (150 in `expected.mcm`, 57 in the Monte Carlo part of multivariate
models, 6 validation outcomes of regions; 54 projects). The 263 seed-dependent values under the tolerance rule of
D113 are a different count: they include the bootstrap and Linear Pool values of consensus evaluations, which
`--no-mcm` does not switch off.

Checked: `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings`, `cargo test --no-fail-fast` (the
workspace), `kapsam check library` with and without `--no-mcm`. The guide describes the rule in the section on
`expected` and in the table of commands (English and Turkish).

Files: `project/src/lib.rs`, `cli/src/main.rs`, `cli/tests/check_completeness.rs`, `project/tests/library.rs`,
`docs/guide/en/07-project-files.md`, `docs/guide/tr/07-proje-dosyasi.md`, `docs/guide/en/02-getting-started.md`,
`docs/guide/tr/02-baslarken.md`.

**D141. The generators set against the library (2026-12-20).** The JSON files of `library/` are the maintained
source; the scripts of `tools/generators` wrote them and are kept so that every number can be traced
(`tools/generators/README.md`). Files were corrected by hand after generation, and tolerances were reset by
`mc_tolerances.py --write`, so a generator need not write what the library holds. How far the two differ had not
been recorded, and one generator could not be run.

*The check.* `tools/research/generator_check.py` copies the generators (and the two test files of `core/` that
two of them read) into an empty directory, runs all 38 scripts in a fixed order into an empty copy of the library
and classes each of the 284 library files: identical; texts differ only; model, data or analysis differs; a
tolerance differs; set of reference values differs; not generated. It fails if a generator fails, if a reference
value that both have differs, if a tolerance differs for a value that is not a Monte Carlo or bootstrap value or
is wider from the generator, and, with `--check`, if `docs/research/generator-check.md` is not current. It needs
no program and takes a few seconds.

*Expected, written before the first run* (from a regeneration on the library of v0.1.5): identical 200, texts 23,
tolerances 41 files with 133 values, set 16, not generated 4, no value that differs; and, with the generator of
ISO 5725-3 J.2 made to run, 201 identical and 3 not generated.

*Result.*

| | Files |
|---|---:|
| identical | 201 |
| texts differ only | 23 |
| model, data or analysis differs | 0 |
| a tolerance differs | 41 |
| set of reference values differs | 16 |
| not generated | 3 |

No reference value that the library and a generator both have differs. The two projects of `laboratory/`
(`ume_procedure.py`) are identical. The first run of the script stopped at that generator, because the copy had
no `laboratory/` directory; the directory was added to the check.

*ISO 5725-3 J.2.* `iso5725.py` read the data of level 1 from a file outside the repository. It now holds the 19
triples of the library project (laboratory 20 is removed as an outlier). The expectation "byte for byte" was not
met at the first run: the note of the project had been rewritten by hand in the library after generation, so the
file came out in the class "texts differ only" (200 identical, 24 texts). The note in the generator was replaced
by the note of the library; then the generator writes both ISO 5725-3 files as they are in the library (201 and
23). The library file was not touched.

*Tolerances.* 133 tolerances differ, in 50 files (41 in the class of that name, the others in files that also
differ in the set of values). All belong to Monte Carlo, bootstrap or Linear Pool values and all are wider in the
library: a generator writes the documented tolerance, the library carries max(documented tolerance, h + 5 s over
eleven seeds) (D113). The library is the reference here; no tolerance of the library was changed and the
generators were not edited to carry the wider ones. As a test of the direction, `mc_tolerances.py` was run
without `--write` on the library as it is: 263 Monte Carlo values in 60 projects, 0 tolerances that the rule
would change, 0 values it would remove. The expectation written before that run allowed one change, in EMUE E3.8,
whose input was corrected in D138 while its tolerances were kept; there was none.

*Sets of reference values.* In 9 of the 16 files the library has values that the generator does not write, added
by hand after generation (10 values: the robust mean and standard deviation of ISO 13528 E4; the Kragten
uncertainty of QUAM A1 to A5; the GUM estimate of the three uncorrelated projects of JCGM 101 9.4). In the other
7 the generator still writes values that were withdrawn as reference values (16 values: the ten Monte Carlo
standard deviations and correlations of the two projects of JCGM 102 9.4, the Monte Carlo standard uncertainty of
the two Student projects of TN 1900 E13 and the outcome of the validation of NUM §10 and TN 1900 E1, D112; the
two Monte Carlo values of GUM-5 Example 14, D113). `mc_tolerances.py --write` removes these sixteen by its lists
(`HEAVY_TAILED`, `OTHER_QUANTITY`, `SEED_DEPENDENT_VALIDATION`); this was read in the script, the removal from a
generator's output was not run. The generators of the two projects of D137 no longer write the withdrawn values;
the seven generators of D112 and D113 were not edited in this entry.

*Not generated.* The three projects `jcgm101-9.4-comparison-loss-x0{00,10,50}-correlated-higher-order` have no
generator; their GUM values are in `derived_values.py` (D139).

Consequence for the use of the generators, now in their README: after a generator has written a project with a
Monte Carlo value, `mc_tolerances.py --write` has to be run before the file replaces the one in the library, and
the output has to be compared with the committed file (`generator_check.py` does that for all files at once).

Checked: `generator_check.py` and `generator_check.py --check` (deterministic); `kapsam check library` (284
passed, 1839 values; no library file is changed by this entry).

Files: `tools/research/generator_check.py`, `docs/research/generator-check.md`, `tools/generators/iso5725.py`,
`tools/generators/README.md`, `tools/research/README.md`, `docs/research/README.md`.

**D142. The interval ends of the DerSimonian–Laird bootstrap in the three projects of Koepke et al. (2017) are
derived values (2026-12-20).** The three projects (`koepke2017-newtonian-constant-g`, `koepke2017-half-life-cs137`,
`koepke2017-half-life-sr90`) record the ends of the 95 % interval of the parametric bootstrap. These six values are
not printed numbers: they are the percentiles of an independent NumPy bootstrap of 10⁵ replicates
(`tools/research/consensus/koepke2017.py`, seed 1), rounded. Run again for this entry, the script gives
(6.673224, 6.674354) for G, (29.94668, 30.12882) a for ¹³⁷Cs and (28.50086, 28.95935) a for ⁹⁰Sr; the recorded
values are 6.67322 and 6.67435, 10938.0 and 11004.5 d, 10410.0 and 10577.4 d (× 365.25 d). The source prints an
interval for G only, (6.673 20, 6.674 40), with one digit less; the project of G states it in its reference
statement, the two half-life projects record no printed interval.

The table of origins (`target-origins.tsv`, D139) classes the six values as "independent script". Its rule said
for all three projects that the printed interval is stated separately in the project; that holds for G only. The
rule is split in two and the table written again; no class and no count changes (1520, 262, 30, 18, 9). The seed
report (`mc-seeds.md`, D143) uses the same wording.

What this means for the seed test: such a reference is one sample estimate, rounded to its last digit, and its
tolerance was set in the project (D89 to D93), not by the rule of D113. For G the tolerance is one unit of the
last recorded digit (10⁻⁵), and the rounding of the lower end alone takes 0.4 of it (6.673224 recorded as
6.67322). Over the eighty seeds of the seed report the mean of the program's lower end lies 0.59 tolerances above
the reference with a seed-to-seed standard deviation of 0.29 tolerances; 6 of 80 seeds are outside, 4 of 80 for the
upper end, 1 of 80 for each end of ⁹⁰Sr and none for ¹³⁷Cs. The program and the script agree; the counts describe
a tolerance that is narrow for a reference of this kind. No reference value and no tolerance was changed after
these runs.

Files: `tools/research/target-origins-rules.tsv`, `docs/research/target-origins.md`, `target-origins.tsv`;
`tools/research/mc_seeds.py`, `docs/research/mc-seeds.md`. Three scripts (`target_origins.py`, `derived_values.py`,
`emue/e33_propagation.py`) now close the project files they read, so that they run without a message under
`python3 -W error`.

**D143. The seed test with four blocks of twenty seeds, counted for every seed-dependent reference value
(2026-12-20).** `mc-seeds.md` tested the tolerances of the Monte Carlo values with the twenty seeds 201–210 and
301–310 and counted the values that were given the tolerance rule of D113. Two things were not in it: further
seeds, and the reference values that depend on the seed without being under the rule — the intervals of the
consensus bootstrap, the Bayesian consensus values, degrees of equivalence and a multicomponent risk, whose
tolerances were set in the projects (D89 to D93).

`tools/research/mc_seeds.py` now runs every project with a seed-dependent reference value (61 projects) with the
seeds 101–110 (which enter the tolerances and are no test of them), with the twenty seeds above and with three
further blocks of twenty seeds, 4001–4020, 54001–54020 and 91001–91020, and counts two sets separately: the 263
Monte Carlo values under the rule (60 projects) and the 42 other seed-dependent values (6 projects, 5 of them
also in the first set).

*Expected, written before the run of record.* From a count on the library of v0.1.5 (265 values under the rule):
0, 0, 0 and 2 comparisons outside the tolerance of 5300 per block; for the other values 3, 2, 6 and 3 of 840.
After D137, which withdrew two values under the rule: 263 values, 5260 comparisons per block, 0, 0, 0 and 1
outside (the comparison that goes with the withdrawal is the pool standard deviation of PCB 28, seed 91008); the
other set unchanged, 14 of 3360; 12 yes/no values that never change and 21 values that repeat the sequence of
another value, so 230 distinct sequences; the two Monte Carlo values of EMUE E3.8 (new references, tolerances
kept, D138) inside their tolerance in every seed.

*Result.* As expected in every number.

| Seeds | Under the rule: outside / comparisons | largest ∣Δ∣/tol | Other values: outside / comparisons | largest ∣Δ∣/tol |
|---|---:|---:|---:|---:|
| 201–210, 301–310 | 0 / 5260 | 0.97 | 3 / 840 | 1.02 |
| 4001–4020 | 0 / 5260 | 0.91 | 2 / 840 | 1.15 |
| 54001–54020 | 0 / 5260 | 0.89 | 6 / 840 | 1.27 |
| 91001–91020 | 1 / 5260 | 1.03 | 3 / 840 | 1.07 |
| all eighty | 1 / 21 040 | | 14 / 3360 | |

With the seeds 101–110: 2630 comparisons, none outside, largest ratio 0.88. The one comparison outside under the
rule is a Monte Carlo mean, `multivariate.mcm.estimate[Theta]` of `jcgm102-9.3-polar-x001-correlated` with seed
91004: −0.562973 against −0.556 ± 0.0068. The 14 comparisons of the other set come from five values of three
projects: the lower and the upper end of the bootstrap interval of G (6 and 4 of 80 seeds), the two ends of ⁹⁰Sr
(1 and 1; D142 for the kind of reference these are) and the global consumer risk of EMUE E2.1
(0.0018 ± 0.0001; 2 of 80, the mean of the program's result 0.36 tolerances above the reference, its standard
deviation over seeds 0.31 tolerances). The other 37 values of this set were inside their tolerance in all eighty
seeds. A seed gives the same random stream in every project, so the comparisons of one seed are not independent
trials, and the counts are not estimates of a probability per comparison.

*What was not done.* No tolerance, no seed, no rule and no reference value was changed after these runs. The five
values of the other set have tolerances that were not set from the dispersion over seeds; whether the rule of D113
is to be applied to them is a separate decision, to be taken before a further set of seeds is run, not from these
counts.

Checked: the run of record (15 min on four cores, no run failed); an earlier run of the same script on the same
library gave the same numbers in every table (the two reports differ in the sentence on the Koepke projects only,
which was reworded between them); `kapsam check library`: 284 passed, 1839 values.

Files: `tools/research/mc_seeds.py`, `docs/research/mc-seeds.md`, `tools/research/README.md`,
`docs/research/README.md`.

## 2026-12-20 (session 27, continued) — Known limitations of the program: inputs, a script and a generated record

**D144. The known limitations are kept as a record that a script writes from runs of the program (2026-12-20).**
Until now what the program does wrong or does not check was spread over this log and `robustness.md`. There is now
one list that a user can read and anyone can rerun:

- `docs/research/limitations/`: 46 project files in the program's own format, each the smallest input found that
  shows one behaviour, together with controls just outside the range of each item. Every file that runs the Monte
  Carlo method has a fixed seed.
- `tools/research/known_limitations.py --bin <binary>`: runs the program on these files (119 runs,
  `RAYON_NUM_THREADS=1`), decides for every row whether the limitation is present, and writes the record.
- `docs/research/known-limitations.md`: the record. Per item: the statement, the inputs concerned, a workaround
  where there is one, how the reference is computed; per row: the input file, the command, what the program
  returns, what a correct evaluation gives, the status.

*How a status is decided.* By a predicate on what the program does: the exit status, a named error, a warning, or a
number compared with a reference that the script computes itself (NumPy, SciPy, mpmath; never the program). The
version string is not used, so the same script run with a later build shows which rows that build has removed
(`not present in this build`); a row whose output cannot be read is `not determined`. A row is `present` when the
program returns the wrong result without an error or a warning that says so. The global risks are integrated twice
(Gauss–Legendre with NumPy, tanh-sinh with mpmath at 30 digits; the script stops if they differ by more than 10⁻⁹
relative); t quantiles from SciPy are checked with the incomplete beta function of mpmath; the standard
uncertainties of the small models are in rational arithmetic. The predicates and the expected results were written
down before the program was run on the inputs; none was changed afterwards.

*Result with release 0.1.5* (`KAPSAM 0.1.5 (commit 9320032b8db9, 2026-12-19)`, the binary of the release): 12 items,
39 of 40 rows present, all 12 controls agree, the one workaround that is tested works. This record is kept as
`docs/research/known-limitations-0.1.5.md` and is not written again.

| No | Limitation | Smallest input, what the program returns, and the reference |
|---|---|---|
| 1 | global consumer's risk R_C when u is very small against the range L over which the prior is integrated | gamma prior (mean 1, s.d. 0.5), upper limit 2, u = 0.01 (L/u = 1900): R_C = 5.8 × 10⁻¹⁶, reference 0.0004497337; right at u = 0.011 (L/u = 1727). With a guard band r = 1 wrong at L/u = 1301, r = 2 at 802. Lognormal prior, sdlog 0.45, u at 5 % of the limit: 3.4 × 10⁻¹⁸ against 0.003952; sdlog 1.5: 0 against 0.009995. For a required R_C of 10⁻⁴ (u = 0.01) the limit returned is 2.0000000000000004 where the risk is 4.497 times the requirement (reference limit 1.990309); for 10⁻⁵, 44.97 times (1.980137) |
| 2 | the search for a required R_C is not verified | the same files: printed R_C 1.6 × 10⁻¹⁴, 0.0004497 or 0 against the requirement; rule reported as `guarded_rejection` in three of four; the report still says that r was found for the required risk |
| 3 | P(accept) and R_P with a lognormal prior of large sdlog | sdlog 2.5: R_P 0.007753 against 0.006810; sdlog 3: P(accept) 0.8112, R_P 0.3225 against 0.4993, 0.005676; sdlog 3.5: 110.06 and 109.57. Control sdlog 1.5: R_P off by 9.7 × 10⁻⁹ |
| 4 | coverage factor when every first-order sensitivity is zero (`higher_order`) | Y = X1², X1 ~ N(0, 1): ν_eff −0.0, k = 12.71, U = 17.97 against ∞, 1.96, 2.772; with `dof_rounding: exact` the program panics (exit 101). Mixed case Y = X1² + X2 (ν₂ = 4): ν_eff 4 against 36, U 1.369 times too large. Stating `coverage_factor` works |
| 5 | truncation of ν_eff | two equal components with ν = 1: ν_eff 1.9999999999999993, k = 12.71 against 4.303; a single t₇ input: 6.9999999999999991, k 2.447 against 2.365 |
| 6 | t input with ν < 1 | ν = 0.5: Monte Carlo 95 % interval ±13.0 (it holds 82.2 %), k = 12.71, against ±164.56 |
| 7 | correlations | a matrix with smallest eigenvalue −0.8 passes without Monte Carlo (u = 2.19), error with it; a pair given twice: the last value wins, no message; r = 1 with cancellation and a third input of s.d. 10⁻⁹: GUM u = 0; r = 1 − 10⁻¹³ sampled as 1: Monte Carlo u 1.0 × 10⁻¹³ against 4.47 × 10⁻⁷ (right at 1 − 10⁻¹²) |
| 8 | very small and very large standard deviations | s.d. 10⁻¹⁷⁰ with sensitivity 10¹⁷⁰: GUM u = 0 against 1 (right at 10⁻¹⁵⁰); two correlated inputs with s.d. 10⁷⁸: Monte Carlo u = 0 against 1.732 (right at 10⁷⁷) |
| 9 | beta distribution with a negative standard deviation | s.d. −0.1 accepted, u = 0.1; the normal distribution rejects it |
| 10 | reported result | CMC 1.04 reported as "± 1.0" (1.06 as "± 1.1"); estimate 1.2 with `upper_bound` 1: `bounded.gum_interval` = [1.1804, 1], report "(1.200 +0.000/−0.020)" |
| 11 | what the Monte Carlo warnings cover | atan of a Cauchy input: warning that u must not be reported, although u = 0.9077 against π/√12 = 0.9069; 1/X with X ~ N(1, 0.1): no warning; adaptive procedure with `max_trials` 1000: 10 000 trials |
| 12 | `kapsam check` and `--trials` | a reference value in the section of another project type, or under `expected.mcm` when Monte Carlo does not run, is skipped and the project counts as passed (`ok … (1 values)`) or as having none; `--trials 1000` is not applied to a multicomponent conformity project (20 000 used) |

*The current build.* `docs/research/known-limitations.md` is written with the build of the day and again whenever
the program changes. With the build that has D140 the rows 12.1 to 12.3 (reference values that `kapsam check`
passed over) are no longer present, 36 of 40 rows remain, and item 12 stays for `--trials` (row 12.4).

*Not reproduced.* One row (11.4): that a run of the adaptive procedure which did not converge says so only in the
field `converged` of the JSON output. The Markdown report of 0.1.5 has the line "⚠ the adaptive procedure did not
reach the requested tolerance". What holds is that the list `warnings` of the JSON output has no entry for it. The
row stays in the record with the status `not present in this build`.

*A statement of this log that does not hold for release 0.1.5.* The entry on JCGM GUM-5:2026, Example 16, says of
the intervals of the GUM uncertainty framework with higher-order terms (Table 16.1): "The program gives [−48, 148],
[−69, 369], [1565, 3535]". For the second and third row that is what 0.1.5 gives ([−69.13, 369.13],
[1565.13, 3534.87]). For the first row, x₁ = 0, it gives [−585.31, 685.31]: the estimate 50 and the standard
uncertainty 50 are right, but ν_eff comes out as −0.0 and the coverage factor is 12.71 instead of 1.96 (item 4,
row 4.3, which has the model and the data of `jcgm101-9.4-comparison-loss-x000`). The interval of that row,
[−98, 98] in Table 8 of JCGM 101:2008 and [−48, 148] in Table 16.1 of GUM-5, is therefore not reproduced. The
library does not compare it: the three projects with x₁ = 0 have reference values for the estimate, the standard
uncertainty and the Monte Carlo results only, so `kapsam check` passes. Where the validation matrix lists "G2" for
these cases it means the estimate and the standard uncertainty.

*Note on one reference value.* `emue-e2.1-multicomponent-medication` compares a Monte Carlo result of 2 × 10⁶
trials, the total global consumer's risk, with 0.0018 ± 0.0001. A NumPy run of 4 × 10⁷ trials gives 0.001832
(standard error 0.000007); one run of the program has a standard error of 0.000030, so that a run with another
seed falls outside the interval with a probability of about 1.2 %. With the seed of the file (1) the program gives
0.0017985 and the comparison passes; with the seed 54004 it gives 0.0019055 and fails. Over the 60 seeds
4001–4020, 54001–54020 and 91001–91020: mean 0.001836, 1 outside. This is a property of the tolerance of the
reference value, not of the program; `--trials` cannot raise the number of trials of this project type (item 12).

Checked: `python3 -W error tools/research/known_limitations.py --bin <binary>` exits 0 with the binary of release
0.1.5 (`--out docs/research/known-limitations-0.1.5.md`) and with the current build; two runs with the same
binary give the same file byte for byte. The run takes 3 to 4 minutes of processor time, most of it for the 60 seeds of
the note (four processes at a time; 102 s and 132 s on four cores shared with other jobs); `--quick` leaves that
count out (27 s). No code of the program, reference value, tolerance or test is changed.

## 2026-12-20 (session 27, continued) — The engine: integrals of the conformity assessment, effective degrees of freedom, checks of the inputs

**D145. Six changes of the numerical engine, each with tests that fail before it (2026-12-20).** D144 lists what
the program does wrong. The rows of that list in which the program returns a wrong number without a message, or
stops without an error, are corrected here where they lie in three places: the integration of the global risks
(items 1 to 3), the effective degrees of freedom (rows 4.1 to 4.3) and three checks of the inputs (rows 7.1, 8.2
and 9.1). Three more of the same kinds were found afterwards, by a sweep of values out of range and by examining
what the first changes had left as they were; they are corrected too and are rows 8.6, 13.2 to 13.5 and 14.2 to
14.4 of the list. Nothing else of the engine is changed; what stays is listed at the end of this entry and in
`known-limitations.md`.

*Order of work.* For every change the tests were written first, with reference values computed outside the
program, and run on the code before the change, where they fail (16, 14, 9, 3, 1 and 6 tests for the six changes;
two more tests were added to the second and the third change while they were made, and they fail on the earlier
code too). Then the code was changed. The expected results were written down before the runs. No project of
`library/`, reference value, tolerance, seed or line of an existing test is changed: the difference of the test
directories and of `library/` between the two states has added lines only.

**1. Global risks (JCGM 106:2012, 9.5).** The consumer's and the producer's risk were integrated over the whole
range of the process distribution, with an integrand set to zero on one side of the tolerance limit, break points
at the limits only and an absolute tolerance. When the standard uncertainty u of the measuring system is small
against the width of the process distribution, the consumer's risk comes from a strip of a few u beyond the limit,
and the quadrature did not see it. The four parts (accepted and rejected, inside and outside the tolerance
interval) are now integrated separately over their own regions, with break points at every tolerance and
acceptance limit and at ± k u around them (k up to 8); a lognormal prior is integrated over ln η. Each integral is
refined to a relative accuracy of 10⁻¹⁰ within a budget of 4 000 000 evaluations of the integrand, and an integral
that does not reach it is an error. The parts are compared with the distribution function of the process
distribution (inside and outside the tolerance interval, 10⁻⁹). The search for the guard band of a required
consumer's risk computes the risk again at the limit that it returns and reports an error if it differs from the
requirement by more than 10⁻⁸ relative.

| Input | Release 0.1.5 | This build | Reference |
|---|---|---|---|
| gamma prior (mean 1, s.d. 0.5), upper limit 2, u = 0.01, simple acceptance: R_C | 5.78 × 10⁻¹⁶ | 0.00044973372183416 | 0.0004497337218341521 |
| the same, required R_C = 10⁻⁴: acceptance limit | 2.0000000000000004 (risk 4.497 times the requirement) | 1.9903088284379837 | 1.990309 |
| the same, required R_C = 10⁻⁵: acceptance limit | risk 44.97 times the requirement | 1.9801371439401647 | 1.980137 |
| lognormal prior, sdlog 1.5, u at 5 % of the limit: R_C | 0 | 0.00999546970086894 | 0.009995469700868368 |
| lognormal prior, sdlog 3.5: P(accept) | 110.06 | 0.4994219767151595 | 0.4994219767151313 |

The reference values of the tests are written by three scripts (`tools/research/conformity/`): every integral by
two routes that share no code with the program and none with each other beyond the formulae of the risks (mpmath,
Gauss–Legendre at 40 digits on the original axis; SciPy QUADPACK on a transformed axis with its own break points),
and the roots of R_C(A) = requirement by `brentq` on the second route, evaluated again with the first. Running the
scripts gives the values of the tests digit for digit. Over thirteen inputs (gamma, normal and lognormal priors,
one- and two-sided, with and without a required risk) the largest relative difference between the program and the
reference is 6.0 × 10⁻¹³. `core/tests/global_risks.rs` has 19 tests.

*Inputs that are now refused.* A process distribution that the quadrature does not resolve to 10⁻¹⁰ is an error
that names the integral and the estimated error, and no longer a result. Measured on the input of the first row
with other standard deviations of the gamma prior: s.d. 1.05 and 1.2 (shape 0.91 and 0.69, a density that is
unbounded at zero) are evaluated and agree with the reference to 2 × 10⁻¹³; s.d. 1.3 (shape 0.59) and above are
refused, where release 0.1.5 returned R_C = 3.6 × 10⁻⁹⁰ and smaller (for s.d. 1.2: 3.7 × 10⁻⁷⁷ against
0.000475567) and took 4 s and 16 s for s.d. 2 and 3. On the narrow side, s.d. 0.001 gives R_C = 0 at once and
s.d. 0.0008 and 0.0005 are refused in less than half a second; release 0.1.5 had not ended after 60 s for any of
the three. These limits belong to this input (limit 2, u = 0.01) and are not a rule in terms of the shape.

**2. Effective degrees of freedom without a first-order contribution.** When no input has a first-order
contribution (Y = X1² + X2² at X1 = X2 = 0), the Welch–Satterthwaite formula has no component. The limit
ν_eff ≤ Σ ν_i was then applied with an empty sum, whose value is −0: ν_eff = −0, truncated to 1, k = 12.71 for
95 %; with `dof_rounding: exact` the same value reached the quantile of the t-distribution and the program stopped
with a panic (exit status 101). ν_eff is now infinite when the formula has no component, and k is that of the
normal distribution. The limit and the truncation are unchanged wherever there is a component. Degrees of freedom
of zero that still reach a coverage factor (contributions with finite degrees of freedom that cancel exactly, with
`dof_rounding: exact`, or in the k of a test uncertainty ratio) are an error by name. The case is flagged in every
mode with the warning `zero_sensitivity`; with the higher-order terms the text says that u_c(y) comes from these
terms alone and that the coverage factor is the normal one. An input that the model does not use is not flagged.

**3. Three checks of the inputs.** (a) A beta distribution given by its mean and standard deviation used only the
square of the standard deviation, so that −0.1 was taken as 0.1; a standard deviation that is negative, zero or
not a number is now the error `beta: sd > 0 required`. (b) A correlation matrix that no joint distribution can
have was refused by the Monte Carlo sampler only; the law of propagation of uncertainty used it as given. It is
now checked when the model is built, for one and for several output quantities, in every mode, group by group of
correlated inputs, with the text of the sampler. Singular matrices (|r| = 1) stay valid. (c) The standard
uncertainty of an input was the square root of its variance, and a standard deviation below about 10⁻¹⁵⁴ has a
variance that underflows: Y = 10¹⁷⁰ X with u(X) = 10⁻¹⁷⁰ gave u(y) = 0 and k = 12.7 without a message, and a
standard deviation above 10¹⁵⁴ gave an overflow error for a result of ordinary size. The standard deviation is now
taken from the distribution scaled by a power of two when the variance is not a normal floating-point number; in
the ordinary range the bits are those of before. What cannot be represented is an error by name, and three cases
that were silent are added to it: a product c·u(x) that underflows to zero, second-order terms whose square
underflows, and higher-order terms of an input whose variance is out of range while the model is not linear in
it.

**4. Degrees of freedom and probabilities out of range in a top-down project; zero digits of validation.** Found
by the sweep below and by reading the code that it pointed to. In a top-down project a `coverage_dof` of zero or
less, a `dof` of the recovery of zero or less, a `confidence` of the recovery outside (0, 1), and one recovery
test without repeated results and without `dof` (its significance test then has no degrees of freedom) reached
the quantile of the t-distribution and stopped the program with a panic; `analysis.mcm.validation_ndig` = 0
stopped it at an assertion. All five are now errors that name the field (`coverage_dof > 0 required`,
`dof > 0 required`, `confidence must lie in (0, 1)`, "the significance test of the recovery has no degrees of
freedom (one test without repeated results): give dof", "at least one significant digit is required").

**5. Effective degrees of freedom at extreme scales.** The Welch–Satterthwaite formula was evaluated with fourth
powers. For Y = X1 + X2 with standard uncertainties 3s (ν = 2) and s (ν = 100) the value does not depend on s:
ν_eff = 10000/4051 = 2.4685, k = 4.3027. For s ≥ 10⁷⁷ and s ≤ 10⁻¹⁰⁰ the fourth powers left the range and the
program returned ν_eff = 102 (the limit Σ ν_i), k = 1.9835, without a message, although u_c(y) was right. When a
fourth power or the sum is not a normal floating-point number the formula is now evaluated on the ratios
u_i²(y)/u_c²(y); in the ordinary range the expression and its bits are those of before. A test over nine scales
from 10⁻¹⁵⁰ to 10¹⁵⁰ compares ν_eff to 10⁻¹² relative.

**6. Posterior conformance probability (JCGM 106:2012, 6.2 and Annex A).** With `posterior: true` the conformance
probability of a measured value is the ratio of two integrals of the process distribution times the normal
likelihood. The first change had left this function with the earlier integrator; it was examined afterwards
against the closed form for a normal prior. The integrals were evaluated with an absolute tolerance of 10⁻¹⁵ per
piece, with an integrand set to zero outside the tolerance interval, over a range cut where the bulk of the prior
ends (12 standard deviations of a normal prior or of ln η of a lognormal prior, 40 of a gamma prior). When the
measured value lies far from the process distribution both integrals are very small numbers (10⁻¹¹ at seven
standard deviations of the predictive distribution of the measured value), and the ratio lost its digits; when
the posterior reached the end of the range, the part outside was left out.

| Input | Release 0.1.5 | This build | Reference |
|---|---|---|---|
| prior N(1, 0.1), u = 0.1, upper limit 1.3, measured value 1.71 (5.0 predictive s.d.) | 0.218338316837447 | 0.218338316837446 | 0.218338316837446 |
| prior N(1, 0.02), u = 0.1, upper limit 1.02, measured value 1.82 (8.0 predictive s.d.) | 0.280228 | 0.278149230637371 | 0.278149230637367 |
| prior N(10, 0.05), u = 0.2, tolerance interval [9.95, 10.05], measured value 11.8 (8.7 predictive s.d.) | 0.124800 | 0.123996034060965 | 0.123996034060967 |
| gamma prior (mean 1, s.d. 0.5), u = 0.05, upper limit 21.48, measured value 21.5 (41 s.d. of the prior above its mean) | 1 | 0.418012120568298 | 0.418012120568252 |

For measured values within six standard deviations the earlier values agree with the reference to 10⁻⁹ or better
(first row); the cases that were wrong are measured values that the process distribution makes practically
impossible, where the probability was wrong in the third significant digit, or equal to 1 instead of 0.42 in the
last row. The posterior is now integrated over the tolerance interval and over the rest of the range separately,
on the axis of integration of the process distribution, with the quadrature of the first change: each integral to
a relative accuracy of 10⁻¹⁰ and an error by name if it is not reached. The range is where the likelihood is not
zero in floating-point arithmetic (40 u around the measured value), cut only where the prior is zero (40 standard
deviations of a normal density) or the quantity has no values; break points at ± k u around the measured value
and at the location of the prior ± k times its scale. The earlier integrator has no caller left and is removed.
The reference values are printed by `tools/research/conformity/posterior_reference.py`: two quadratures with
mpmath at 40 digits and, for a normal prior, the closed form of the normal posterior; over 25 cases with normal,
lognormal and gamma priors the three agree to 5 × 10⁻³⁴ relative. `core/tests/posterior_conformance.rs` has ten
tests on these cases and requires every probability within 10⁻⁹ relative. The first form of the change still
differed by 3.7 × 10⁻⁷ in one case (the cut of the range); the tolerance of the test was kept and the range was
changed.

*The sweep.* `tools/research/out_of_range_sweep.py` sets every numeric value that a project of the library states
to 0 and to −1 (names of probabilities also to 1 and 2), one representative per path of the field, and puts each
of the 235 names of numeric fields of the project format, with the same values, into every kind of object of the
library projects, so that optional fields that no project states are reached: 79 427 runs, one value changed per
run. A run is counted as bad when the exit status is not 0, 1 or 2 (101 is a panic) or when it does not end
within 120 s. Release 0.1.5: 20 runs with exit status 101
(`validation_ndig` 0: 4; `coverage_dof` and the `dof` of the recovery at 0 and −1: 8; `confidence` of the recovery
at −1, 0, 1 and 2: 8), 455 with 0 and 78 952 with 2. This build: none with 101, 454 with 0 and 78 973 with 2. The
recovery test without degrees of freedom was not found by the sweep (it needs a list of one test and no `dof`)
but by reading the function that the sweep pointed to. The sweep shows that these values do not stop the program;
it does not show that the results of the runs that end with 0 are right, and it changes one field at a time.

*What changes in the results of the library.* Every project was run with the build before the changes and with
this build (Monte Carlo with the seeds of the files) and the JSON outputs were compared leaf by leaf. 272 of the
284 projects are identical. Nine conformity projects with a process distribution change in the global risks, and
one of them (`gum5-e10-tspm-specific-risks`) also in the posterior conformance probabilities, by at most
2.3 × 10⁻¹² relative (four of `gum5-e10-tspm-*`, `jcgm106-9.5-ball-bearings`, `jcgm106-9.5-precision-resistors`,
three of `tur-guard-band-*`). The three projects
`jcgm101-9.4-comparison-loss-x000*` change in ν_eff, k, U and the interval: U = 98.00, 0 and 131.84 in place of
635.31, 0 and 854.72 (unit 10⁻⁶), and two of them gain the warning. The Monte Carlo results are identical in all
twelve. The changes 3, 4 and 5 change no output. `kapsam check library`: 284 passed, 1839 reference values recorded
and 1839 compared, as before. The chapter of worked examples of the guide (`docs/guide/en|tr/examples.md`,
written by `kapsam catalogue`) prints k and U of the three projects and was generated again; no other line of it
changes.

*The interval of JCGM 101:2008, 9.4.2, for x₁ = 0.* With change 2 the program gives 50 ± 98 (unit 10⁻⁶) for the
GUM uncertainty framework with higher-order terms; builds up to 0.1.5 gave 50 ± 635 (D144). The two sources print
intervals of the same half-width, 1.96 × 50, with different centres: [−98, 98] in Table 8 of JCGM 101:2008
(centre 0) and [−48, 148] in Table 16.1 of JCGM GUM-5:2026 (centre 50). The output quantity is then 50 × 10⁻⁶
times an exponential variable of mean 1, P(δY ≤ b) = 1 − exp(−b/50): the first interval has 85.9 % of it, the
second 94.8 %, and no value of the quantity is negative. Neither interval is taken as a reference value, and no
new one is added: the centre (0 or 50), the half-width and the coverage are stated separately in the row S1-9.4.2
of `validation-matrix.md`, which is the only row of the matrix that changes. The statement of D144 on this row
("not reproduced") holds for release 0.1.5; with this build the interval of GUM-5 is reproduced and that of
JCGM 101 is not.

*The list of known limitations.* The script has a thirteenth item (values out of range that stop the program: rows
13.2 to 13.5 with a control), a fourteenth (the posterior conformance probability: rows 14.2 to 14.4 with a
control) and two more rows in item 8 (the effective degrees of freedom at s = 10⁷⁰, control, and 10⁸⁰). It now has
57 input files (46 before), 130 runs of the program, and decides 48 rows, 15 controls and one workaround. Both
records were written again:

| Record | Program | Items present | Rows present | Controls and workaround |
|---|---|---|---|---|
| `known-limitations-0.1.5.md` | release 0.1.5, the binary of the release | 14 of 14 | 47 of 48 | all 16 agree |
| `known-limitations.md` | this build | 8 of 14 | 14 of 48 | all 16 agree |

D144 says that the record of 0.1.5 "is not written again". It was written again here, with the same binary,
because rows were added to the script; the 40 rows that it had have the status that they had. Of the 47 rows
present in release 0.1.5, 33 are not present with this build: 30 by the six changes of this entry (16, 3, 3, 4, 1
and 3 rows) and 3 by D140 (rows 12.1 to 12.3); row 11.4 is present with neither. With this build the items 1, 2,
3, 9, 13 and 14 are not present. Present are: 4.4 (mixed case Y = X1² + X2, ν_eff 4 against 36), 5.1 and 5.2
(truncation of ν_eff), 6.1 (t input with ν < 1), 7.2, 7.3 and 7.5 (a pair given twice; r = 1 with cancellation; r
= 1 − 10⁻¹³ sampled as 1), 8.4 (two correlated inputs with s.d. 10⁷⁸ in the Monte Carlo method), 10.1 and 10.3
(reported result), 11.1 to 11.3 (what the Monte Carlo warnings cover) and 12.4 (`--trials` in a multicomponent
conformity project).

*Spreadsheets.* `spreadsheet-check.md` written again: 187 workbooks, 4633 compared values, 3651 computed and 982
repeated (4631 and 3649 before), all in agreement. The two more values are in the workbook of
`jcgm101-9.4-comparison-loss-x000-correlated` (10 values, 6 computed; 8 and 4 before). The row of
`iso5725-2-c1-sulfur-in-coal-reml` reads 1.6 × 10⁻⁵ at h (4, 4) in place of 2.3 × 10⁻⁵ at k (4, 2): the build
before the changes of this entry gives the same row in the same environment, so this difference does not come
from them; the committed record had last been written on 2026-11-11. Both values are inside the tolerance of the
check.

*Tests and coverage.* `cargo test`: 333 passed, 0 failed, 1 ignored (267 passed before this entry; 25, 11, 16, 3,
1 and 10 tests added by the six changes). `project/tests/robustness.rs` has 53 tests (24 before); `robustness.md`
has ten rows added or changed. `README.md` gives the number of tests as 333 (it gave 260, the number of release
0.1.5). `test-coverage.md` written again: the tests execute 95.1 % of the lines of the engine (9340 lines; 95.1 %
of 8900 in the record before), 86.4 % of all lines of Rust code (85.7 %) and 92.2 % without the files tested
outside `cargo test` (92.0 %); the command line, 0 % in the record before (written for release 0.1.2, D119), is at
29.9 % through the tests of `kapsam check` (D140). `cargo fmt --check` and `cargo clippy --all-targets -- -D
warnings` are clean. Time of `kapsam check library`, two runs each on the same machine, measured with the build of
the first three changes: 43.4 s and 43.7 s before, 45.2 s and 45.5 s after; the nine conformity projects with a
process distribution together 0.42 s before and 0.14 s after.

*Found and not changed.* (i) The propagation of covariances for several output quantities (JCGM 102) has no guard
for variances out of range. (ii) A product of a mixed second derivative and a covariance can underflow when two
inputs differ by more than about 150 orders of magnitude. (iii) With `dof_rounding: exact`, contributions that
almost cancel give a ν_eff near zero and a coverage factor without practical meaning: Y = X1 − X2, s.d. 1 and
ν = 5 each, r = 0.999999 gives ν_eff = 1.0 × 10⁻¹¹ and k = 1.3 × 10¹⁵⁴, with the warning
`welch_satterthwaite_correlated`; with truncation k = 12.71; r = 1 with `exact` is the error of change 2. (iv) A
`dof` of zero stated for a precision given directly is accepted. (v) The rows of the list that are present in
this build, above. The version number is not changed by this entry.

Checked: the six sets of tests fail on the code before their change and pass after it (logs kept with the working
files, not in the repository); `cargo test --no-fail-fast` exits 0; `kapsam check library` exits 0; `python3 -W
error tools/research/known_limitations.py --bin <binary>` exits 0 with both binaries; `python3
tools/research/out_of_range_sweep.py --bin <binary>` exits 0 with this build and 1 with release 0.1.5; the scripts
of `tools/research/conformity/` (three for the global risks, one for the posterior conformance probability) give
the reference values of the tests.

## 2026-12-20 (session 27, continued) — Test coverage: the record and the continuous-integration job did not measure the same thing

**D146. The coverage record states what it was measured with, and the measurement no longer depends on a setting
of the runner (2026-12-20).** For the code of D145 the `coverage` job of the continuous integration printed
94.6 % of the lines of `core/`; the record written for that code (`test-coverage.md`) says 95.1 %. The job compares its
figure with the limit of 90 % and with nothing else, so it passed. Script, code and tests are the same in both.
The difference was measured apart into two causes:

| Measurement of the code of D145 (cargo-llvm-cov 0.9.4) | Lines of `core/` | `core/`, lines / % | All Rust code, lines / % | Without the files tested outside `cargo test` / % | Warning of the report tool |
|---|---:|---:|---:|---:|---|
| rustc 1.97.0, incremental compilation on (the record of D145) | 9340 | 95.1 | 86.4 | 92.2 | none |
| rustc 1.100.1, incremental compilation on | 8963 | 94.9 | 85.9 | 91.8 | none |
| rustc 1.100.1, incremental compilation off, two builds | 8963 | 94.6 | 85.8 | 91.7 | 238 and 242 functions have mismatched data |
| the job (rustc 1.100.1, incremental compilation off) | not printed | 94.6 | not printed | not printed | not shown by the script |

(i) *The version of the compiler.* The record of D145, like those of D115 and D119, was written on the development
machine with rustc 1.97.0; the runners use the stable compiler of the day, 1.100.1. The compiler decides what
counts as a line. For the same code the two versions count 9340 and 8963 lines in `core/` (the number of lines
differs in 53 of the 56 files), and the share executed is 95.1 % and 94.9 %. The record did not say with which
compiler it had been measured.

(ii) *Incremental compilation.* The action that installs the toolchain on the runners sets `CARGO_INCREMENTAL=0`.
With incremental compilation off, 22 lines that the tests execute are reported as not executed:
`core/src/mcm.rs` 51–60 (`McmOptions::default`, called 292 times according to the profile of the same run),
`project/src/lib.rs` 451 (`Evaluation::model`, 12 and 7 calls in its two builds) and 11 lines of
`core/src/topdown.rs`, which are not the same lines in two builds: `binomial_inhomogeneity_rsd`,
`recovery_difference_statistic` and `target_uncertainty_from_interval` (4, 3 and 3 calls) in one,
`metrological_compatibility` (2 calls) in the other. With incremental compilation off the library built for the
tests holds no code of these functions (no symbol in the library file; with incremental compilation on there is
one): the compiler places their code in the programs that call them. The report tool (`llvm-cov`) then cannot
match the records of some 240 functions with the profile and says so in a warning; for the functions above, lines
that were executed come out with a count of zero. The script kept the output of the tool to itself, so the
warning was never seen.

Two other explanations were tested and rejected, the expected outcome written down before each run. The C library
of the system: the instrumented test programs, run with the loader and the libraries of glibc 2.43 (Ubuntu 26.04,
the system of the runners) in place of glibc 2.39, give a summary that is identical byte for byte. The place of
the checkout and of the target directory: a clone at the path that the runners use gives 94.6 % with incremental
compilation off, and so does the worktree used for the other measurements once incremental compilation is off
there.

The job was added on 2026-12-17. In the 53 runs on pushes since then that printed a figure, it printed 94.5 %
(6 runs), 94.3 % (11) and 94.6 % (36) for successive states of the code, each time with rustc 1.100.1 and
incremental compilation off. The figures written in D115 (95.1 %, 85.3 % and 91.6 %), in D119 (95.1 %, 85.7 % and
92.0 %) and in D145 (95.1 %, 86.4 % and 92.2 %; 29.9 % for the command line) are measurements with rustc 1.97.0
and incremental compilation on. They are right for that compiler; they are not what the job printed for the same
commits, and the records did not say so.

Changed:

- `tools/research/test_coverage.py` measures with incremental compilation on whatever the environment says, stops
  with status 1 if the report tool warns of mismatched data, writes the versions of the compiler and of
  cargo-llvm-cov into the record and prints them, with the figures for `core/` and for all code, where the job
  shows them.
- `test-coverage.md` is written again with rustc 1.100.1, the compiler of the runners: 94.9 % of the 8963 lines of
  `core/`, 85.9 % of the 23 035 lines of Rust code, 91.8 % without the files tested outside `cargo test`; the
  command line 28.0 %.
- No test and no line of the program is changed, and the limit of the job stays at 90 % of the lines of `core/`.

When the stable compiler changes, the figure of the job can again differ from the record in the last digit. The
record now names the compiler it was written with, and the job prints the one it used.

Checked: run as the job runs it, with `CARGO_INCREMENTAL=0` in the environment, the corrected script exits 0, gives
no warning and writes the record of this entry, whose tables are those of the first measurement with rustc
1.100.1; with a stand-in for `cargo` that prints the warning of the report tool it stops with status 1 and writes
no record; with incremental compilation on, each of the six functions named above has a symbol in the library
file of its crate, and with it off none has; the lines and the numbers of calls are read from the line report and
from the profile of each run (`cargo llvm-cov report --lcov`, `llvm-profdata show`). The logs of the runs are kept
with the working files, not in the repository.

## 2026-12-20 (session 27, continued) — Version 0.1.6: the release candidate and its verification

**D147. Version 0.1.6 is prepared, and the records are written again with its build (2026-12-20).** The changes of
D132 to D146 are on the main branch (merge commits 0b7e3e9 and 554b552). The version numbers are set in a commit of
their own (dcb7351: `Cargo.toml`, `Cargo.lock`, `app/pubspec.yaml`; 0.1.6, build 7), so that the program that
writes the records reports this version and a commit without uncommitted changes:
`KAPSAM 0.1.6 (commit dcb7351ace24, 2026-12-20)`. No source file of the program, project of the library, test or
script differs between 9c4d807, the last commit that changed the engine, and dcb7351.

*What was expected* was written down before the run: only the version number differs, so every record has to come
out as it is committed, byte for byte, except the line of `known-limitations.md` that names the build and the run
times in `benchmark-suncal.md`. The run was made on dcb7351 with rustc 1.97.0, in the order of the table; nothing
in the working tree was written before its last row.

| Check | Result |
|---|---|
| `cargo fmt --check`; `cargo clippy --all-targets -- -D warnings` | no message |
| `cargo test --no-fail-fast` | 333 passed, 0 failed, 1 ignored |
| `kapsam check library` | 284 passed, 0 failed; 1839 reference values recorded, 1839 compared |
| outputs of the 284 projects (`kapsam run --format json`, without the block `software`) against the build of 9c4d807 | no leaf differs |
| `c1_standalone.py` | thirteen findings; above 0.1 on the unrounded basis F28, F75, F78, F82, at the printed digits also F21 |
| `heavy_tail_targets.py --check --no-seeds`; `target_origins.py --check`; `derived_values.py --check` | passed; 1839 rows = 1839 checks executed = 1839 values recorded; 30 derived values, none outside its tolerance |
| `heavy_tail_convergence.py --runs 100 --max-exp 6 --correlation --check`; `denominator_sign.py --check` | passed |
| `generator_check.py --check` | passed; the record is as committed |
| `mc_seeds.py` (ten, twenty and three times twenty seeds) | record as committed, byte for byte |
| `mc_resolution.py` | 263 values in 60 projects; record as committed |
| `known_limitations.py` (57 inputs) | 130 runs; 14 of 48 rows present; the record differs from the committed one in the line `Program:` only |
| `out_of_range_sweep.py` | 235 field names, 79 427 runs: 454 end normally and 78 973 with an error message; none stops the program |
| `spreadsheet_check.py` (LibreOffice 24.2.7) | 187 workbooks, 4633 compared values, none outside its tolerance; record as committed |
| `benchmarks/suncal_compare.py` (Suncal 1.7.1) | 164 projects, 169 comparisons; **not as expected**, see below |
| `test_coverage.py` (rustc 1.100.1, cargo-llvm-cov 0.9.4) | no warning; 94.9 % of the lines of `core`, 85.9 % of all lines; record as committed |
| `kapsam catalogue library` in English and Turkish | the example catalogues of the guide are as committed |
| `findings_index.py`; `article_stats.py` | 101 findings, 146 decisions; records as committed |

The 39 tests of the application need Flutter; they are run by continuous integration and not by this run.

*The comparison with Suncal was the one result that was not as expected.* Besides the two rows of run times, nine
rows of the table of conformity assessments differ from the committed record in their last column, the relative
difference between the two programs: the global consumer's and producer's risks of `jcgm106-9.5-ball-bearings`
(producer's risk only), `jcgm106-9.5-precision-resistors` and the three `tur-guard-band-*` projects. The values
shown with six digits are the same; the differences were between 2.2 × 10⁻¹⁵ and 3.1 × 10⁻¹² and are between
6.9 × 10⁻¹⁵ and 2.3 × 10⁻¹². *Cause, tested and not assumed:* the committed record was last written in 948c8c6
(D138), with the engine of v0.1.5, and was not written again after D145. Expected before the test: with the build
of release 0.1.5 (9320032) and the library of today the script gives the committed record again, except for the
run times. It does, byte for byte. The nine differences are therefore the change of the quadrature of the global
risks (D145, item 1), which that entry states as at most 2.3 × 10⁻¹² relative in the outputs of the projects.
`benchmark-suncal.md` is now the output of this run under its unchanged introduction (the first 24 lines are not
written by the script); the run times in it are those of this run: 0.19 s in the median for the program (0.09 s
to 1.16 s) and 0.16 s for Suncal (0.05 s to 9.49 s), where the record of D115 had 0.22 s and 0.20 s.

A second difference was an effect of the run itself: `known_limitations.py` writes into the record the command
that writes it, with the `--out` path if one is given. Written to its own path the record differs in the line
`Program:` only.

*Changed with this entry.* `docs/research/known-limitations.md` is the record of this run and names the build of
0.1.6; `known-limitations-0.1.5.md` stays the record of release 0.1.5. `CITATION.cff`, `.zenodo.json`, the README
and `docs/research/status.md` state version 0.1.6; the abstract of the citation file and the description for the
archive said 1841 reference values and say 1839 (D137). `docs/research/status.md` had kept counts of v0.1.5 (260
tests, eleven settled c1 findings "all independently checked"); it has the counts of the records now (333 tests;
thirteen settled c1 findings, ten of them also recomputed by a second person or confirmed by another author,
D135). A sentence of `robustness.md` on "the 1841 reference values of the library" is put in the past tense: it
describes the library at the time of D115. `docs/release/v0.1.6.md` is the text of the release.
`docs/research/findings-index.md` is written again with this entry, so that the index of the tag is complete
(D129).

*Not covered by this run.* The packages, which the workflow `Package` builds from the tag: they are read after the
release, as in D129. The DOI of the version is assigned by Zenodo when the release is made and is entered
afterwards; until then `CITATION.cff` gives the DOI of all versions. The date of release in `CITATION.cff` is
2026-12-21 and is corrected with the DOI if the release is made on another day.

A release is created only when the commit with its version numbers is on the main branch (D128).

## 2026-12-20 (session 27, continued) — Release v0.1.6

**D148. Release v0.1.6 (dated 2026-12-21).** Tag `v0.1.6` on commit 079ae06 (merge of the change of D147), archived
by Zenodo as 10.5281/zenodo.25466296 (all versions: 10.5281/zenodo.24118311). The archive was downloaded and
compared with the commit: 926 files, no difference (MD5 of the archive `4d0ba9e70a10de2b08d00817b81d16e3`, as
Zenodo states it); its files state version 0.1.6. `CITATION.cff` and the README cite it. The release was published
on 2026-12-20 at 23:23 UTC, which is 02:23 on 2026-12-21 in Türkiye. Zenodo gives 2026-12-21 as the date of
publication, the date that `CITATION.cff` of the tag states; the date stays (D147). The text of the release is
`docs/release/v0.1.6.md` of the tag.

The continuous integration ran on the tag as it had on the same commit of the main branch: 333 tests of the Rust
code (one ignored), 39 tests of the application, line coverage 94.9 % of the engine and 85.9 % of all Rust code
(rustc 1.100.1), 187 workbooks with no value outside a tolerance.

The release has the packages for Windows, Linux, Android, macOS and iOS that the workflow `Package` built from the
tag; the SHA-256 of each downloaded file is the one GitHub states for it. They were read without being run:

- each states version 0.1.6, build 7 (version resource of the Windows executable, `version.json` of the Linux
  bundle, manifest of the Android package, `Info.plist` of the macOS and iOS applications);
- the engine in each carries the version 0.1.6 and the commit of the tag, and has its five entry points;
- the library in each is that of the tag (in the Windows package with the line ends of Windows): 284 projects,
  each equal to its file in `library/`, in which `kapsam check` compares 1839 reference values;
- the Android package has the engine for arm64, armv7 and x86-64 and Android 7.0 (API level 24) as its lowest
  version; the macOS application is built for both processor types (macOS 12 or later); the iOS build is for
  iPhone and iPad from iOS 15 and is not signed.

The Android package of the release is signed with the debug key of its build (SHA-256 of the certificate
`24528ac01b87f66d29f11d5329ad113cbb75428dd80da95d7e677e4782a61073`; the certificate names "Android Debug"): the
repository held no release key when the tag was made (D124), and the author decided to release without one. The
package does not install over v0.1.5 or an earlier version, and the first version signed with the release key will
not install over it either; the text of the release says how saved projects are taken out first.
`docs/android-signing.md` named v0.1.5 as the last version whose packages do not install over one another; it
names v0.1.6 now.

`docs/research/status.md` records the release. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-21 (session 27, continued) — The findings reported to the issuing bodies

**D149. The thirteen settled c1 findings were reported to the issuing bodies on 2026-12-21 (decision of the
author; replaces the time set in D90).** D90 had planned the notes for a later time, so that they could cite a
published record. The author sent them on 21 December 2026 by e-mail, one note for each body; the notes cite the
repository and its scripts instead:

| Note | Sent to | Document | Findings | Questions |
|---|---|---|---|---|
| 1 | the author of the document, at NIST | NIST Technical Note 1900 (2015) | F28, F29 | |
| 2 | JCGM Working Group 1, through the Executive Secretary of the JCGM at the BIPM | JCGM GUM-5:2026 | F77, F78, F82 | F85 |
| 3 | UKAS | M3003, Edition 6 (2024) | F56, F57, F58 | |
| 4 | the Laboratory Committee of EA, through its secretary | EA-4/02 M:2022 | F21 | |
| 5 | the secretariat of ISO/TC 69/SC 6 | ISO 5725-3:2023 and ISO 21748:2017 | F101, F39 | |
| 6 | the secretariat of ISO/TC 158 | ISO 6143:2025 | F42 | |
| 7 | EURAMET TC-M, through the EURAMET Secretariat | Calibration Guide No. 18, Version 4.0 (11/2015) | F75 | F76, F98 |

Each note gives the printed value, the recomputed value and the derivation from the numbers of the document, and
names the script that repeats the recomputation without the program: `tools/research/c1_standalone.py`, and for
Example 11 of JCGM GUM-5 `tools/research/gum5/ex11_fourier_area.py`. Before the notes were sent, the 26 recomputed
values that they quote for the thirteen findings were compared with the output of `c1_standalone.py` at the tag
`v0.1.6`: all agree. The three questions concern findings that are open (F85, F76, F98): the notes ask which of
two printed values or two readings of a formula is intended, or how the printed values were obtained, and do not
state an error.

The persons and addresses were read on the pages and in the documents of the bodies on the day the notes were
sent. The notes on the ISO standards went to the secretariats of the two committees, not through a national
standards body.

No reply had been received when this entry was written. Replies are recorded here with their dates as they
arrive. A reply does not change the class of a finding: that a printed result does not follow from the printed
data is arithmetic that anyone can repeat. What a reply adds is what the issuing body states or plans, and whether
and how a document is corrected is for that body to decide.

`docs/research/status.md` records the report. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-21 (session 27, continued) — F79: eq. (2.3) of JCGM GUM-5 is not the formula of the paper it cites

**D150. F79 was checked against the text of Willink (2007); the attribution of eq. (2.3) in the records is corrected
(2026-12-21).** The entry of F79 left one check open: "the text of Willink (2007), §§3–4". The paper (*Metrologia*
44 (2007) 340–349) has now been read in full, and eq. (2.3) was read again on page 16 of JCGM GUM-5:2026.

- *What the paper states.* Result 1 (Section 4.1): input quantities estimated from the same n repeated simultaneous
  observations form one component of uncertainty with n − 1 degrees of freedom, whatever the correlation and
  sensitivity coefficients, because the sample covariance matrix has a Wishart distribution; Section 4.1.1 is its
  example, H.2 of the GUM. Result 2 (Section 4.2, "Independent estimates of the variances"): after Result 1 has been
  applied, ν_eff = u⁴(y) / Σ_i (Σ_j c_i c_j r_ij u_i u_j)²/ν_i (its eq. 26), not less than 1 (its eq. 27). Result 3:
  the Welch–Satterthwaite formula with the numerator computed as if the inputs were uncorrelated (its eq. 29) is
  "just as accurate unless the sensitivity coefficients and correlation coefficients cause significant cancellation".
- *What JCGM GUM-5 prints.* Eq. (2.3) is introduced with a citation of this paper ("A generalization of the
  Welch–Satterthwaite formula for use with correlated quantities is available [131]") and reads
  ν_eff,r = u⁴(y) / Σ_i Σ_j r_ij² c_i² c_j² u²(x_i) u²(x_j)/ν_i. Each term of the double sum is squared, where eq. (26)
  of the paper squares the sum over j; the two differ by the cross terms of the inner sum whenever an input with
  finite degrees of freedom is correlated with another input. As printed, eq. (2.3) has the form of the expression
  that the paper quotes from Lepek (2003) as one of the alternatives with which it compares its own formula (Section
  4.2.1: denominator Σ_i Σ_j c_i² c_j² r_ij² u_i² u_j²/√(ν_i ν_j), the result kept between min ν_i and Σ ν_i), with ν_i
  in place of √(ν_i ν_j) and without the bounds. Of that alternative the paper reports that its success rate "is low
  in many cases". Lepek's paper itself was not read. Whether the printed form is intended or a transcription cannot
  be told from the two documents.
- *Numbers for Example 2* (`tools/research/review/f79_formulas.py`, from Table 2.1 of GUM-5): G.2b 5.20; eq. (2.3) as
  printed 4.81 (printed result: 4.8); eq. (26) of the paper applied to the four inputs 3.35; eq. (29) 3.08; Result 1,
  then eq. (26): 2.11, which is the value of the ensemble rule of the program (D58). For two components with equal
  shares, r = 0.5 and a common ν, eq. (2.3) gives 3.6ν and eq. (26) 2ν; for estimates from the same data the exact
  value is ν.
- *Corrections of earlier entries.* (i) D112 (R1.3) and the note of F79 in `class-c-impact.tsv` said that eq. (2.3)
  "is Willink's (2007) generalisation for correlated estimates with independently estimated variances (his Section
  4.2)". That generalisation is eq. (26) of the paper, which eq. (2.3) as printed is not; the note is rewritten. The
  form with the squared inner sum, which D112 called a wrong transcription of eq. (2.3), is the formula of the paper.
  (ii) The entry of F79 gave Σ_i (c_i u_i Σ_j r_ij c_j u_j)²/ν_i as the result of "the delta method"; it is eq. (26)
  of the paper, and the value 3.35 given there stands. (iii) D58 cites "§4.1.1, 'Result 2'" for the ensemble rule:
  the rule is Result 1, in Section 4.1. Comments in the code, the guide and the project
  `gum5-e2-benzo-a-pyrene-ensemble` cite §4.1.1, the example of that rule; they stay as they are until those files
  change for another reason.
- *What does not change.* The values of the program (ν_eff = 2.11, k = 4.10), the printed values (4.8 and 2.6), the
  coverage simulation of `f79_coverage.py`, whose "eq. (2.3)" is the printed form, and the class of F79, m: the
  printed result follows from the printed formula and the printed data, so that the finding is not an inconsistency
  of the document with its own data. What the records state in addition is that the printed formula differs from
  that of the cited paper, and that the procedure of that paper gives 2.11 for the example.
- *Not reported.* F79 was not among the findings of the notes of D149.

`docs/research/status.md` and `docs/research/documents-needed.md` record the check. `docs/research/findings-index.md`
is written again with this entry.

**D151. Records completed after the release: two kinds of limitation, what the Monte Carlo comparisons detect, and
the derivations of the c1 findings (2026-12-21).** The records listed below were checked again after the release of
v0.1.6 and completed. The program, the library and the tests are those of the release
(`git diff v0.1.6 -- core project cli ffi app library` is empty); no reference value and no count of the records
changes, except where stated.

- *Two kinds of limitation found after the release* (`tools/research/known_limitations.py`,
  `docs/research/known-limitations.md`, twelve new input files in `docs/research/limitations/`). They are recorded in
  a section "Found after the release", not in the table of the release (48 cases of 14 kinds, unchanged), and are to
  be corrected in the next release. A1: when every first- and second-order derivative of the model is zero at the
  estimates, the law of propagation, also with the higher-order terms, returns u = 0 (or only the contribution of
  the other inputs) without a warning: Y = X1² X2 at x1 = x2 = 0 with standard normal inputs gives 0 against the
  exact √3; X1² X2² gives 0 against √8; the Monte Carlo method gives 1.7320 and its validation of the GUM result
  fails. The higher-order terms of GUM 5.1.2, note, are exact for models of degree two in normal inputs only. A2:
  the global consumer's and producer's risks are integrated in the variable of the measured quantity; with the
  tolerance limit and the process mean at 10¹⁵ u they are 0.61 % too large, at 10¹⁶ u 45 %, without a warning (at
  10¹⁴ u the program stops with an error that names the cause; at 10¹² u and 10¹³ u it agrees with the closed form
  arctan(u/s)/(2π) within 10⁻⁶). Workarounds: the Monte Carlo method (A1); limits given relative to a nominal value
  (A2). No project of the library is concerned. The record of v0.1.5 is unchanged.
- *What the Monte Carlo comparisons detect* (`tools/research/mc_resolution.py`, `docs/research/mc-resolution.md`,
  new Section 2.1). The program's result of every model is shifted by the same multiple d of its u(y), and the
  comparisons that the shifted results would fail are counted. At d = 1 %, 39 (d > 0) and 40 (d < 0) of the 67 means
  and standard deviations fall outside their tolerances; the smallest room is 0.18 % of u(y) upwards and 0.26 %
  downwards; 15 of the 33 means pass a shift of ±1 % in both directions. An error of about 1 % of u(y) common to all
  models would therefore not pass the library; an error of that size in one model could.
- *The tolerance rule of the Monte Carlo values* (`tools/research/mc_tolerances.py`, `tools/research/mc_seeds.py`,
  `docs/research/mc-seeds.md`). The statement of the rule now says that the second term, h + 5 s, is rounded up to two
  significant digits, that h is at most the documented tolerance and that the documented tolerance is the one of the
  project before D112. The script also counts which term is the larger: over the 251 values with a numerical
  tolerance, h + 5 s for 141, the documented tolerance for 102, equal for 8; it still changes no tolerance (263
  values in 60 projects). Its docstring cited the rule as "Section 4.2 of the article"; it is Section 3.4.
- *The closed-form test* (`docs/research/analytical-mc.md`). The expected number of statistics beyond the 95 % point
  is 104 × 0.05 = 5.2 whether or not the statistics are independent; the correlation of the statistics of one case
  makes the count more dispersed than a binomial count, it does not raise its expected value (the earlier text gave
  the correlation as the reason for the excess). The eleven lie in 8 of the 21 cases. The pass criteria are written
  out: at most 4.5 standard errors or at most 10⁻⁴ u per statistic (the endpoint of case D, t = 5.53, passes by the
  second condition only), and at most 15 % of the statistics beyond the 95 % point with a deviation above 10⁻⁴ u
  (9 of 104).
- *Convergence of the Monte Carlo statistics* (`docs/research/robustness.md`,
  `tools/research/heavy_tail_convergence.py`). For 2 < ν < 4 the typical deviation of s from σ falls as
  M^(−(1 − 2/ν)); its root-mean-square deviation, dominated by rare runs, falls only as M^(−(ν − 2)/4). The docstring
  of the script said that the standard deviation of the R values "does not exist either" for ν < 4; it exists (the
  variance of s is finite, D115) but cannot be estimated reliably from 200 runs, which is why the interquartile range
  is used. The endpoints of the shortest coverage interval converge as M^(−1/3) where the interval does not start at
  a bound of the distribution (cube-root asymptotics, Kim and Pollard 1990); the earlier text included them among the
  statistics that converge as M^(−1/2). The output of the script and the numbers of the record do not change.
- *Comparison with Suncal* (`docs/research/benchmark-suncal.md`). Its introduction still said, as in D110, that the
  reference values of the three guard-band projects "no longer come from Suncal"; D139 showed that they are the
  17-digit output of Suncal 1.7.1, reproduced to ten digits by `tur_risks.py`. The paragraph now says so, and that the
  comparison of their global risks with Suncal is therefore not an independent check of those values.
- *Derivations of the c1 findings* (`docs/research/recomputation-record.md`). Added: the two earlier recomputation
  forms (D106, D107) and why they are not counted; F21, the printed total of the budget fixes the certificate value
  used to [40.000 691, 40.000 701) mm, over which the corrected result is 90.000 2 mm throughout; F56, the sign of the
  error of indication (−0.10 mg from the data, 0.10 mg printed; noted, not counted, because the certificate value of
  the standard is not printed); F57, Edition 5 also states that its appendices were "significantly revised to address
  minor errors and to improve clarity", K.5 has an announced change of an input with u_c and U kept (F56), the
  difference of the mismatch term comes from s11b alone, and "show" becomes "indicate"; F58, the assumptions of the
  second-order term; F75, the printed slopes follow with β² between 4.5868 and 4.5871 × 10⁻⁸ rather than with the
  printed 4.589 × 10⁻⁸ (no relative difference changes at its second digit); F82, the printed u_rel of 0.003 % narrows
  the indicator to 0.21–0.28; F101, the twelve entries of level 3 are those of laboratories 7–10, 12–15 and 17–20.
  The remark of Table S8.1 on F101 no longer says "most likely in error": the result table follows exactly from the
  corrected 1994 data, from which the 2023 data table differs in 15 entries.
- *F58 at the printed digits* (`tools/research/c1_standalone.py`, `c1-standalone.tsv`, `class-c-impact.tsv`,
  `article-numbers.md`). The indicator at the printed digits was typed as 0.006; it is now computed from the
  first-order U of the budget at its printed digit, (82.0 − 81.5)/81.5 = 0.0061. The counts do not change (4 findings
  above 0.1 on the unrounded basis, 5 at the printed digits).
- *Values close to their tolerance* (`tools/research/article_stats.py`, `docs/research/near-tolerance.md`). The basis
  "half a unit in the last digit" is a tolerance of at most half a unit in the last digit of the recorded value; the
  header says so and no longer speaks of the printed digit.
- *Origins* (`tools/research/target-origins-rules.tsv`, `target-origins.md` and `.tsv`). The two endpoints ±3.8812 of
  `jcgm101-9.2.3-additive-rectangular`, of origin open, are described as regression values; the analytic value 3.8794
  lies inside their tolerance. The counts (1520 / 262 / 30 / 18 / 9) do not change.
- *Index* (`tools/research/findings_index.py`, `findings-index.md`). A column gives the class in force of every finding
  (`finding-classes.tsv`) and, for class c, its impact class and status (`class-c-impact.tsv`); the title of a finding
  is that of its first entry, so that F29 is still titled "(class c, to be confirmed)" and is listed as c (c1,
  confirmed).
- *Corrections of earlier entries.* D127 gave the range of s11b that rounds the mismatch term to 0.022 dB as 0.088 to
  0.094; the lower limit is 0.0872, that is 0.087 to 0.094.

## 2026-12-21 (session 27, continued) — Names of persons and a folder link removed from the current files

**D152. Names of persons, the link of the author's document folder and the name of a publisher removed from the
current files (decision of the author, 2026-12-21).** None of them is needed to reproduce a result, and the folder
holds licensed documents. Removed:

- the names and affiliations of the five researchers of D105, and of a sixth first proposed there; the entry now
  states only how they were chosen;
- the name of the person thanked in the text of `ACKNOWLEDGEMENTS` in `tools/research/submission_package.py`; the
  author enters it when the package is built;
- the link of the document folder of the author and the identifier of the earlier folder
  (`drive-inventory-2026-11.md`, `sources-provenance.md`, `status.md`);
- the name of the publication to which the article was submitted and of its publisher, in D72, D91, D95, D96, D102,
  D103 and D104, in the release notes of v0.1.0 and v0.1.1, and in comments and fixed texts of
  `submission_package.py`, `cover_letter_docx.py` (the addressee of the letter is now generic), `article_docx.py` and
  `article_figures.py`.

Names of authors in citations of their published work are kept (D98, the literature records). No result, record
value, program file or library project changes. The earlier wording remains in the history of the repository, in
its tags and in the archived copies of the releases, which are not rewritten.

## 2026-12-22 (session 27, continued) — The numerical engine after release 0.1.6, and the record of its limitations

**D153. Changes of the numerical engine after release 0.1.6; the record of known limitations extended to A7
(2026-12-22).** D151 recorded two kinds of input, found after the release, for which the program returns a result
that is wrong or incomplete without saying so (A1, A2), as limitations of the release. A further search of the same
kind — small models with a result in closed form, run with both methods and at the ends of the ranges of their
inputs — found five more (A3 to A7), and the rows that release 0.1.6 still has in the numbered items were taken up
again. The program was changed so that in each of these cases it returns the correct result, a warning that names
what the result lacks, or an error that names the input. The changes are on the working branch. The releases are
not changed; `known-limitations-0.1.6.md` is the record of what release 0.1.6 does, written with its binary.

*GUM uncertainty framework.*

- *Effective degrees of freedom.* The value of the Welch–Satterthwaite formula is kept within the bounds that the
  formula has in exact arithmetic, min(1, smallest ν_i) and Σν_i, and is truncated in one place (`truncated_dof`): a
  value within 10⁻¹² relative of an integer is that integer, a value below 1 is used as it is. Before, two equal
  components with one degree of freedom each gave ν_eff = 1.9999999999999996 and the coverage factor of ν = 1
  (row 5.1: k = 12.706, now 4.303); a single t-distributed input with ν = 7 gave that of ν = 6 (row 5.2: 2.447, now
  2.365). Where every first-order sensitivity coefficient is zero and the terms of higher order carry the
  uncertainty, ν_eff is formed with the combined uncertainty that includes them (row 4.4: ν_eff 4, k = 2.776, U
  1.37 times the reference; now ν_eff 36, k = 2.028).
- *Coverage factor for a very large ν_eff* (item A6, found on 22 December). The quantile of the t-distribution was
  obtained from the incomplete beta function for every finite ν. From about ν = 10¹¹ it lost digits, and from about
  10¹⁵ it was another number: for a normal input beside a t-distributed input with ν = 9 whose standard uncertainty
  is 333 to 10 000 times smaller, the release gives k = 1.959978, 1.957807, 1.75 and 2.828 at ν_eff = 1.1 × 10¹¹,
  9 × 10¹², 1.1 × 10¹⁵ and 9 × 10¹⁶, where 1.959964 is right, with exit status 0 and no warning. For ν ≥ 10⁴ the
  quantile and the density of the t-distribution are now computed from the normal quantile with a Cornish–Fisher
  expansion to the fourth order in 1/ν, and from a Stirling series; the coverage factor agrees with that of SciPy
  to 10⁻¹⁵ relative for ν from 10⁴ to 10¹⁸ (the script of the record checks the SciPy values with the incomplete
  beta function of mpmath, 30 digits). An infinite ν was never concerned. No library project comes near the
  range: the largest finite ν_eff of the library is 3.3 × 10⁷
  (`m3003-k11-probe-calibration`), where only the density of the plotted t-distribution differed, by 1.5 × 10⁻⁸
  relative (a difference of two ln Γ); it now agrees with a 40-digit value to 4 × 10⁻¹⁶.
- *Correlations between input quantities.* The same pair given twice with different coefficients is an error (row
  7.2: the release used one of them, u = 0.447, silently). The correlation matrix is factored after scaling to a
  unit diagonal, and the combined variance is evaluated as an exact quadratic form, so that a full correlation that
  cancels two contributions no longer removes a third one by rounding: Y = X1 − X2 + X3 with r(X1, X2) = 1 and
  u(x₃) = 10⁻⁹ (row 7.3) and Y = 7 X1 − X2 + X3 (row A3.1) gave u = 0, now 10⁻⁹; contributions that are equal
  within rounding (row A3.2) stopped the release with "combined variance is negative" for a valid input, and now
  give u = 1.78 × 10⁻¹⁵ with the warning `cancellation`. In the Monte Carlo method, r = 1 − 10⁻¹³ gave a standard
  deviation of 9.98 × 10⁻¹⁴ where 4.47 × 10⁻⁷ is right (row 7.5: now 4.4705 × 10⁻⁷, GUM 4.47283 × 10⁻⁷), and
  standard deviations of 10⁷⁸ gave 0 (row 8.4: now 1.72853, GUM 1.73205).
- *Terms beyond the second order* (item A1). A model whose first- and second-order terms are all zero at the
  estimates, such as X1² X2 at (0, 0), has u = 0 by the law of propagation with second-order terms although the
  output quantity varies. The program now evaluates the model with all uncertain inputs moved together by one
  standard uncertainty, in directions that follow their correlations and above a floor set by the rounding of the
  model, and gives the warning `beyond_second_order` when the change is not explained by the terms it uses (rows
  A1.1 to A1.4: u = 0, 0.1 and 0.1225 without a warning before). In the library `num-3-ratio-abc` gains the
  warning, and four of the `jcgm102-9.3-polar-*` projects gain it for output quantities (next point).
- *Several output quantities* (items A3 and A5). The covariance matrix of the output quantities is propagated as
  one matrix and is symmetric by construction (row A3.3: u(y₁) 9.9 × 10⁻⁹ and an asymmetric covariance before, now
  10⁻⁹ and symmetric). The warnings of the law of propagation, which the release gave only for a model with one
  output quantity, are given for each output quantity (`zero_sensitivity`, `nonlinear_estimate`,
  `beyond_second_order`; field `multivariate.gum.warnings`), and `not_linear` for an implicit model (rows A5.1 and
  A5.2). The coverage factor of the ellipsoid is not given for a covariance matrix that is singular (five library
  projects: the field is now empty).

*Monte Carlo method.*

- A t-distributed input with fewer than one degree of freedom is sampled as any other (row 6.1, ν = 0.5: the
  release returned the interval ±13.0, which holds 82.2 % of the distribution, and k = 12.71; now ±164 and
  k = 164.56).
- The warning for an output quantity without a finite variance, `infinite_variance_input`, follows from the input
  distributions and from whether the model passes their tails on; it is no longer given for a model that bounds
  them (row 11.1, atan X with ν = 1). Where it is given, the numerical tolerance of the validation is formed from
  the standard uncertainty of the GUM uncertainty framework (`tolerance_from`), and the warning
  `imprecise_standard_uncertainty`, whose advice of more trials does not help there, is not given beside it. In the
  library this concerns the two projects of EA-4/02 with ν = 2; the tolerance of `ea402-s12-water-meter-mean-error`
  changes from 5 × 10⁻⁵ to 5 × 10⁻⁶.
- The adaptive procedure reports `not_converged` when `max_trials` ends it, and refuses a `max_trials` that does
  not allow two batches of max(100/(1 − p), 10⁴) trials (row 11.3: with `max_trials` 1000 the release ran 10 000
  trials without saying so).
- The results give the standard errors of the endpoints of both coverage intervals (`symmetric_interval_se`,
  `shortest_interval_se`).

*Validation of the GUM result* (items A4 and A7; D154). Three verdicts instead of two; a result that is not
validated says so in the statement of the reported result and carries the warning `not_validated`.

*Reporting and conformity.*

- A calibration and measurement capability is compared with the expanded uncertainty after rounding (row 10.1: the
  release reported "1.0 ± 1.0" below a CMC of 1.04, now "1.0 ± 1.1").
- For a bounded quantity whose estimate lies outside the bound, the release returned the interval [1.1804, 1], with
  its ends in the wrong order (row 10.3); the interval is now empty, with `gum_outside` and the warning
  `estimate_outside_bounds`.
- Global risks for limits far from zero (item A2). A normal process distribution is evaluated about its mean, and
  a limit or mean that lies more than about 7 × 10¹⁰ standard uncertainties from zero is refused with an error
  that names it and says how to restate the problem relative to a nominal value (rows A2.2 and A2.3: the release
  returned risks 0.61 % and 45 % too large at 10¹⁵ and 10¹⁶ u). The refusal is on the safe side: at 10¹² and 10¹³ u
  the release was still right to 10⁻⁶ relative (rows A2.5 and A2.6), and the same problem stated relative to the
  limit is evaluated by every build (row A2.4).

*Command line.* `--trials` now sets the number of trials of every Monte Carlo evaluation of a project, also where
the file has `global_trials` (row 12.4: ignored before). `kapsam run --strict` ends with exit status 1 when the
result carries a warning of the GUM uncertainty framework or of the Monte Carlo method, when the estimate lies
outside the bounds of the measurand, or when the comparison with the Monte Carlo method does not validate the
result, be it not validated or inconclusive (`cli/tests/strict.rs`). *Correction:* the message of commit 80fdf92
gives the status as 3; the code, the tests and the user guide have 1.

*The record of limitations* (`tools/research/known_limitations.py`, `docs/research/limitations/`, 89 input
files, 201 runs of the program for a record). Added to the section "Found after the release": A3 (contributions
that cancel through r = ±1), A4 (the reported result of an evaluation that is not validated), A5 (several output
quantities without warnings of the law of propagation), A6 (coverage factor for a very large ν_eff) and A7 (the
verdict of the validation where the trials do not establish the Monte Carlo endpoints), each with inputs, a
reference value computed in the script, and controls or workarounds. The rows of A2 follow the range that the
program accepts: two limits beyond it (errors in the current build, correct values in the release) and two controls
below it. The script now counts the controls and workarounds of these items as well (16 of the numbered items and
12 of the later ones; all agree in both records) and ends with an error status when one of them does not. Result:
release 0.1.6 has items 4, 5, 6, 7, 8, 10, 11 and 12 in 14 of their rows, and A1 to A7 in 17 of their 20 rows; the
current build has one row, 11.2 (Y = 1/X for a normal X far from zero has no finite variance, and no sample of
practical size shows it), which stays a documented limitation.

*What does not change.* The project files of the repository (368 before A6 and A7 were added: the library, the
laboratory examples and the inputs of the records) were run with the binary of release 0.1.6 and with the current
build. No estimate, standard uncertainty, coverage factor, expanded uncertainty or coverage interval of the GUM
uncertainty framework changes in a library or laboratory project, and `kapsam check library` passes as before (284
projects, 1839 reference values). Without the Monte Carlo method 16 library projects differ, all in fields named
above: the new field `gum_outside` in the one project with a bounded quantity (false there), the empty coverage
factor of the ellipsoid in five, the warnings per output quantity in the six `jcgm102-9.3-polar-*` projects,
changed or added warnings in three (`jcgm101-9.4-comparison-loss-x010-correlated`, `-x050-correlated`,
`num-3-ratio-abc`), and the text of a message in one. With the Monte Carlo method the 113 projects that have a
validation gain its new fields.

*Tests.* 391 Rust tests (333 at D147), 87 of them in `project/tests/robustness.rs` (53), and 39 tests of the
application; the line coverage of `core` is 95.1 % (94.9 % at D146) and of all crates 87.0 % (85.9 %), measured as
in D146. `docs/research/robustness.md` lists the nineteen rows that were added or changed.

## 2026-12-22 (session 27, continued) — The verdict of the validation of JCGM 101, clause 8

**D154. Three verdicts for the validation of the GUM result by the Monte Carlo method (2026-12-22).** JCGM
101:2008, 8.1.3, validates the result of the GUM uncertainty framework when the endpoints of its coverage interval
differ from those of the Monte Carlo method by at most the numerical tolerance δ, and 8.2 asks for Monte Carlo
results that are themselves established to δ/5 (the adaptive procedure with that tolerance). The releases applied
the rule of 8.1.3 to whatever the run returned. With the default 10⁶ trials and the shortest coverage interval the
standard error of an endpoint is about 0.012 u(y), while δ for two significant digits lies between 0.005 u(y) and
0.05 u(y): the verdict can then be that of the random numbers (JCGM 101, 9.2.3.4, reports such a case and calls it
"an occasional consequence of the stochastic nature of the Monte Carlo method"). Two properties of the release
follow, recorded as items A7 and A4:

- a sum of two normal quantities with u(y) = 9.7, for which the result of the GUM uncertainty framework is exact,
  is reported as not validated for 16 of the seeds 1 to 20 (row A7.1);
- a result that is not validated says so in the validation section of the report and in `validation.validated`
  only; the statement of the reported result, which a certificate takes over, gives y ± U of the GUM uncertainty
  framework without a word about it (row A4.1).

*The rule now.* Each endpoint difference d is compared with δ given the standard error s of the Monte Carlo
endpoint, estimated in the run. Where 2s ≤ δ/5 the rule of 8.1.3 is applied as printed. Otherwise the result is
validated if d + 2s ≤ δ for both endpoints, not validated if d − 2s > δ for one, and the comparison is
inconclusive in between, or where the trials are too few to estimate s. The results give `verdict`, `s_low`,
`s_high` and `tolerance_from` under `validation`; `validated` is true for the first verdict only, so that a reader
of the earlier field is never told "validated" where the rule of 8.1.3 has not been shown to hold. A result that
is not validated carries the warning `not_validated`, and its statement says that the Monte Carlo method does not
validate it, gives the Monte Carlo result and cites 8.1.1; an inconclusive comparison carries
`validation_inconclusive`, which names what would decide it (more trials or the adaptive procedure with δ/5, the
probabilistically symmetric interval for a symmetric distribution, or one significant digit). The row A7.1 is now
reported as inconclusive for all twenty seeds; a simulation of 100 samples in the script of the record gives an
endpoint beyond δ in 77 of them and beyond δ by more than 2s in 2.

*In the library* (`tools/research/validation_verdicts.py`, `docs/research/validation-verdicts.md`, checked in the
continuous-integration job of the records). 113 projects have a validation. At their recorded seeds 15 are
validated, 58 are not validated (47 of them without another warning of the GUM result) and 40 are inconclusive.
With five other seeds the verdict of 17 projects changes between inconclusive and one of the other two, and of
none between validated and not validated. Under the rule of the release the same runs gave 36 validated and 77 not
validated: 21 and 19 of them are now inconclusive. The library projects with a result that is not validated are
for the most part the examples that their documents give to show where the GUM uncertainty framework fails; the
user guide (chapter 4) quotes the counts from the record.

## 2026-12-22 (session 27, continued) — Origins of the reference values: the class "printed in the source" against the documents

**D155. The class "printed in the source" narrowed, and searched for in the documents (2026-12-22).** D139 put
every reference value into a class of origin; for a value without a rule the class "printed in the source" rested
on the reference statement of its project. Two checks of that class were made.

*Definition.* A value is printed in the source if the number is printed in the cited document, or is a printed
number in another unit or form (a percentage, a factor 10ⁿ, the complement 1 − x, a pair a ± b). A number recorded
with more digits than the document prints, or one that follows from printed numbers by arithmetic (a square root,
half the width of an interval, a mean), is not printed. Read in this way, 68 values in 39 projects were in the
wrong class. They are now in the class "independent script", each recomputed from the printed inputs by a script
that does not call the program (`tools/research/derived_values.py`, 98 values, `--check` compares each with the
recorded value and its tolerance; 43 new rules in `target-origins-rules.tsv`): EURAMET cg-18, 8 values in 6
projects; EMUE, 3 in 2; the Eurachem/CITAC guide on compliance, 11 in 5; JCGM GUM-5, 22 in 10; ILAC P14, 1; the
IUPAC 2024 report, 6 in 4; JCGM 101 9.2.4, 1; Eurachem/CITAC MUPR, 4 in 2; NIST TN 1900 E13, 2 in 2; Nordtest
TR 537, 2; QUAM, 4 in 2; Nordtest TR 569, 3 in 2; Eurachem/CITAC UfS, 1. The counts are now 1452 printed in the
source, 330 independent script, 30 program first then script, 18 external program and 9 of open origin (1520, 262,
30, 18 and 9 at D151). No tolerance changes, and every project passes as before.

*Four recorded values changed to the printed numbers.* Three values of EMUE E2.2 were recorded with a digit more
than the compendium prints, and one of cg-18 H1 as the unrounded value: the conformance probability 0.745 and the
standard uncertainty 0.909 of the correlated case are now 0.75 and 0.91, the probability 0.669 of the case with
the correlation ignored is 0.67, and ν_eff of `cg18-h1-220g-zero` is 4, as H1.3/A prints it (unrounded 4.53),
instead of 4.5. The tolerances (half a unit of the printed digit; 0.6 for ν_eff) are unchanged and the program
passes all four.

*Search in the documents* (`tools/research/printed_digits.py`, `docs/research/printed-digits.md`). The script
reads the numbers out of the text of 21 documents or groups of documents (they are not part of the repository; the
record names them) and looks for every value of the class in the pages of its example, comparing significant
digits and the place of the decimal sign. Of the 1452 values, 676 have three or more significant digits and
belong to a document that was searched: 553 stand in the pages of their example as recorded, 115 with another
power of ten (another unit, a percentage, a factor beside the number), 4 in the document but not in those pages,
and 4 are not found; these 8 were looked up by hand and the record gives what the document prints for each. 265
values have two significant digits; all stand in the pages of their example, which says little for so short a
number and is only counted. 225 values with one significant digit were not searched, and 286 values belong to
projects whose documents were not searched (the record lists the groups). For these 511 values the class still
rests on the reference statements, the rules and the scans named in `target-origins.md`. The search finds digits,
not meaning: a number found in the pages of an example is printed there, but the script does not show that it is
printed as the quantity recorded.

## 2026-12-22 (session 27, continued) — Records: F98, F85, a reference title, terms

**D156. Records brought up to date (2026-12-22).**

- *F98* (EURAMET cg-18 H3.4; `tools/research/cg18/h34_error_function.py`, standard library only, run with
  `--check` in the continuous-integration job of the standalone scripts). The weighted line through zero of
  C2.2-16 is recomputed from the printed errors and uncertainties for both cases, and again for every combination
  of the rounding of the printed uncertainties (2⁶ combinations of ±0.005 in the last digit). H3.4/A: a₁ = 9.377,
  range 9.376 to 9.378, printed 9.379; u(a₁) = 3.637, range 3.635 to 3.638, printed 3.627. H3.4/B: a₁ = 4.286,
  range 4.285 to 4.287, printed 4.280; u(a₁) = 1.508, range 1.507 to 1.510, printed 1.485 (all × 10⁻⁴). Five other
  readings of the fit (the load as abscissa; weights 1/u²(I); the uncertainty of the reference load alone; weights
  1/u(E); equal weights) do not reproduce the printed values either. The note of F98 in `class-c-impact.tsv` gives
  the ranges and says that the fit has no input that the guide leaves open; the finding stays open because the
  cause of the printed values is not known.
- *F85* (JCGM GUM-5 Example 11). The note in `class-c-impact.tsv` now states the open point as it is: the document
  prints the Monte Carlo result of degree 6 twice, 65.4 in 11.5.5 and 65.0 in 11.6.1; the recomputed 65.45 ± 1.55
  lies 0.02 U from the first and 0.14 U from the second. The data are not the open point (the 38 boundary pixels
  are those listed in EMUE E5.1.5, addendum to F85).
- *Correction of D99.* D99 kept the letter R in the title of Delker (2021), NCSLI Measure 13(3) 45–60, "as
  published", from the Crossref and OSTI metadata. The author's accepted version at OSTI (SAND2021-8022J) has
  the title "A comprehensive open-source software for statistical metrology calculations: from uncertainty
  evaluation to risk analysis", without it, and the software it describes is written in Python. The title without
  the letter is the one to cite; no file of the repository holds the other form outside D99.
- *Turkish terms.* One term each in the program, the application, the library and both guides: *tahmin* for
  estimate (before also *kestirim*), *medyan* for median (*ortanca*), *GUM yaklaşımı* for the GUM uncertainty
  framework (*GUM çerçevesi*). The glossaries give the other word in brackets. 21 library projects and their
  generators change in their Turkish texts only.
- *Application.* The results table shows the verdict of the validation and the standard errors of the endpoints
  (a row of its own); the widget tests cover both on a telephone and a tablet.
- *User guide.* Chapters 2, 3, 4, 6, 7, 8, 9, 11 and 13 describe the changes of D153 and D154 in both languages.

## 2026-12-22 (session 27, continued) — Version 0.1.7: the comparison of the two methods, model values, statements, the reading of numbers, one rule for the tolerances; the release candidate and its verification

**D157. Changes of the engine and of the reports after D153; the record of known limitations extended to A11;
the release candidate of version 0.1.7 (2026-12-22).** The search of D153 was continued with the same kind of
input, and the outputs of the program were read as a user meets them: the report in both languages, the JSON
output, the application, the messages of the warnings and the help of the command line. It found four further
kinds of input for which release 0.1.6 returns a result that is wrong or incomplete without saying so, or
refuses a valid input (A8 to A11), a further row of A2, and places where the build of D153 itself said too much
or too little. The program was changed as in D153: the correct result, a warning that names what the result
lacks, or an error that names the input. With the changes of D153 and D154 these form version 0.1.7; the version
numbers were set in a commit of their own (3d06f15). A first candidate, the build of commit de7bebb, was taken
through the chain of checks as far as the spreadsheets, without a failure. It was then given up, because the
points that follow under *Reading of numbers*, *Library* and *Tolerances* change the engine and the library; the
candidate that was verified is the build of commit b694ca0, and the table below is of that build alone.

*Validation of the GUM result by the Monte Carlo method* (item A8).

- *Where the tolerance comes from.* The numerical tolerance δ of JCGM 101, 7.9.2, is formed from the standard
  uncertainty. The release formed it from the standard deviation of the Monte Carlo values, whatever that number
  was. For an output quantity without a variance that number is carried by a few trials: for Y = 1/X with X
  normal, mean 0.3 and standard deviation 0.1, it was 150.6 in 10⁶ trials where u_c(y) = 1.11, the tolerance
  became 5 instead of 0.05, and the result of the GUM uncertainty framework, whose interval differs from the
  exact one by 0.85 and 3.9 at its two ends, was reported as validated (row A8.1; row A8.2 the same for
  1/(1 + X) with a t-distributed X, ν = 2). The warning `imprecise_standard_uncertainty` was given, and the
  verdict did not take it into account. The tolerance is now formed from u_c(y) wherever the Monte Carlo
  standard deviation does not exist or carries that warning (`validation.tolerance_from`), as D153 did for
  `infinite_variance_input` alone; both rows are now "not validated".
- *Differences within the rounding of the arithmetic.* For Y = X1 + X2 + X3 with correlation coefficients of
  −1/2 the output quantity is constant, u_c(y) = 0, and the Monte Carlo values scatter by 1.7 × 10⁻¹⁶, the
  rounding of the sum. The tolerance formed from that is 5 × 10⁻¹⁸, and two intervals whose endpoints differ by
  4.4 × 10⁻¹⁶ were "not validated" (row A8.3). Endpoints that differ by less than 64 ε Σ|c_i u(x_i)| are now
  taken as equal.
- *Advice for a comparison that the trials do not decide.* The warning `validation_inconclusive` said "more
  trials". It now gives a number: the comparison is decided when the standard error s of the difference of the
  endpoints falls to the larger of δ/10 and |d − δ|/2 (D154), and s falls as M^(−1/2) for the probabilistically
  symmetric interval and as M^(−1/3) for the endpoints of the shortest interval, which are found where the
  density is the same at both ends (`trials_factor`, `Validation::trials_for_verdict`). Above 10⁹ trials the
  message says that a run cannot hold them. The advice is a fixed number of trials and not the adaptive
  procedure of JCGM 101, 7.9: its rule bounds the scatter of the average of the batch results, and the endpoints
  of the shortest interval of all values converge more slowly than that average. For the sum of two normal
  quantities with u(y) = 9.7 the procedure stopped at 4.35 × 10⁶ trials, where the standard errors of the
  reported endpoints of the shortest interval were still 0.07, at δ = 0.05.
- *A recorded verdict.* The reference value `mcm.gum_validated` of a library project is shown, in the table of
  reference values of the report, as one of the three verdicts of D154 (`computed_verdict` and
  `expected_verdict` in the JSON output); the build of D153 showed the numbers 0 and 1.

*Law of propagation of uncertainty.*

- *Rounding of the model value* (item A9). A model is evaluated in double precision. Where large terms cancel in
  it, what is left carries their rounding: Y = (X1 + 10⁹) − 10⁹ with x₁ = 0.001 and u(x₁) = 10⁻⁷ gives
  y = 0.00100004673, which is 0.47 u_c(y) from the value, and the Monte Carlo values lie on a grid of 1.2 × 10⁻⁷
  (row A9.1; row A9.2 with constants of 4 × 10¹⁴: 0.18 u_c(y)). The release says nothing. The expression is now
  evaluated together with a running bound of the first order on its rounding error, half a unit in the last place
  for each arithmetic operation and one unit for a library function (`Expr::eval_with_rounding`,
  `Model::rounding_error`), and the warning `model_rounding` is given when the bound exceeds a tenth of u_c(y).
  It has two messages: the arithmetic of the model loses the digits at the estimates, or the estimates are so
  large against their uncertainties that the values near them are rounded when they are formed. The estimate is
  reported as it comes out, and the statement of the result is not changed: the remedy is to write the model so
  that the large terms cancel first (row A9.4), and the warning says so. No library project has the warning.
- *A model without a value near the estimates* (item A10). The law of propagation uses the model at the estimates
  only. For Y = ln X with X normal, mean 1 and standard deviation 1, 16 % of the distribution of X has no model
  value, and the release returned y ± U with the warning `nonlinear_estimate`, which speaks of curvature (rows
  A10.1 to A10.3: ln, the square root, the reciprocal). The model is now evaluated at one and at half a standard
  uncertainty from the estimates, in the directions of the probe of D153 and at values inside the ranges of the
  input distributions (`Distribution::support`), and the warning `undefined_near_estimates` names the inputs for
  which it has no finite value. With the Monte Carlo method such a project ended with an error before, and still
  does (row A10.5).
- *Two false alarms removed.* X1² − X2² at (0, 0) with equal uncertainties and r = ±1 is constant; its
  second-order terms cancel over the joint distribution, which is now tested on the scaled matrix
  (½ tr((AR)²) ≤ 10⁻¹²), and the warning `zero_sensitivity`, which the release gives as well, is no longer
  given. The model of row A9.1, which is linear, had `beyond_second_order` in the build of D153: the rounding of
  its values was taken for a term of a higher order. The floor of that probe now includes the running bound.

*Monte Carlo method.*

- *Correlation coefficients next to ±1* (item A11, and row 7.5). The sampler and the check of the correlation
  matrix both factor the matrix; the check took a pivot below 64 n ε as zero, the sampler one below 4 n ε (the
  release: 10⁻¹² in both). With r(X1, X2) = 1 − 10⁻¹⁴ the coefficients of a third quantity with the two may
  differ by up to 1.2 × 10⁻⁷; the matrix with r(X1, X3) = 0.5 and r(X2, X3) = 0.5 + 5 × 10⁻⁸ has the determinant
  1.25 × 10⁻¹⁴ and was refused as "not positive definite" by the release, by the build of D153 and by the first
  build of this entry (row A11.2; row A11.1, at 1 − 10⁻¹³, by the release only). Both now use one factorization
  of a correlation matrix (`cholesky_of_correlations`): a coefficient that differs from ±1 by more than about
  9 × 10⁻¹⁶ is sampled and checked as it is given, and the variance that it leaves is known to about 3 % just
  above that limit. For Y = 10⁷ (X2 − X1) + X3 the program returns u = 1.9996 (Monte Carlo 1.9979 in 200 000
  trials) with the warning `cancellation`. A matrix with a negative determinant is refused by every build (row
  A11.3). The text of the error is unchanged.
- *Input quantities without a variance, in a model that oscillates.* The probe of D153 follows the model along
  the tail of such an input to decide whether the tail is passed on. For a model such as X sin X single points
  of the tail say nothing; the probe now takes the envelope of the model over 64 points within 0.4 % of each
  distance, and accepts an exponent of growth a hundredth below ν/2. A pole that a heavy tail reaches, as in
  1/(1 + X), is not what the warning `infinite_variance_input` is about: that case is left to
  `imprecise_standard_uncertainty`, and the release gave both.
- *Which numbers exist.* The output has `mcm.estimate_exists` and `mcm.standard_uncertainty_exists`, false where
  the input distributions and the model leave the output quantity without an expectation or without a variance.
- *Run time of the adaptive procedure.* The tolerance was formed after every batch by a pass over all values so
  far, quadratic in the number of batches; it is now formed from sums that are carried along (`sums_about`,
  `pooled_mean_and_sd`). The results are the same numbers.

*Reported result.*

- The report and the application mark a Monte Carlo estimate or standard deviation that does not exist ("does
  not converge and is not to be reported") and a standard deviation with the warning
  `imprecise_standard_uncertainty` ("not determined by the trials"), each with a reference to the warnings, and
  leave out the ratio U/u, which would be formed with that number. The median is given beside them.
- *Calibration and measurement capability.* Where the evaluated expanded uncertainty is smaller than the CMC and
  the CMC is reported (ILAC P14:09/2020, 5.5), the statement now says what the reported number is, and a result
  that is not validated names the interval of the evaluated expanded uncertainty and not that of the CMC.
- The Monte Carlo coverage interval is stated with its own coverage probability (95.45 % for k = 2, where the
  statement of the GUM result says "approximately 95 %").
- Where the estimate lies beyond a bound of the measurand by more than U, the advice of `estimate_outside_bounds`
  no longer sends the user to the Monte Carlo method, which ends with an error there: it says that the estimate
  and the bound contradict each other.

*Conformity assessment* (row A2.9). The search for the guard band of a required global consumer's risk formed the
acceptance limit T − w from the limit as it is given, although the risks themselves have been evaluated about the
mean of a normal process distribution since D153. With limits at 10¹⁰ u from zero the limit moves in steps of
1.2 × 10⁻⁶ u, the risk at the limit that the search returned missed the requirement by 4.8 × 10⁻⁸ relative, more
than the 10⁻⁸ that the search asks for, and the release and the build of D153 stopped with an error for a problem
that has a solution. The search is now made about the mean as well; the guard band is that of the same problem
stated about zero (w = 0.106837514 in both). The acceptance limits that are reported are the floating-point
numbers nearest to T ∓ w and the risks are those at these limits: at 4 × 10¹⁰ u the reported R_C differs from the
requirement by 5 × 10⁻⁶ of its value, which chapter 11 of the user guide now says.

*Command line and application.* `kapsam <command> --help` prints the help (before: "unknown option
'--help'"). The user guide says what `--strict` covers. In the application a card of warnings gave the same key to
every warning of one method (`for (final w in warnings) Text('• $w', key: key)`), which a debug build refuses for
two warnings or more; release packages do not check it. The key is now on the first warning only, and a widget
test has a result with two warnings.

*Reading of numbers.* A project file is JSON. Its numbers were read by the parser of the JSON library in its
fast mode, which does not always return the double nearest to the decimal number: 61 of the 10 319 numbers of the
284 library projects were read one unit in the last place off, input quantities and tolerances alike: 59 numbers
written with sixteen or seventeen significant digits (1.0979999999999999 as 1.098) and two short ones with a large
negative exponent (9.334e-20 as 9.334000000000001e-20, 2.04e-23 as 2.0399999999999998e-23). The count and the
size were measured by reading the library with the parser of release 0.1.6. (The message of commit b694ca0 and a
comment of the new test said "seventeen significant digits" and "one or two units"; no number was two units
off, and the comment is corrected.) They are now read as the nearest double (the feature `float_roundtrip` of `serde_json`, in the three
crates that read a project), as the scripts that compute the reference values read them. The outputs of the 42
library projects with such a number change: in 20 of them a result changes at the level of rounding (the
largest relative change is 3.7 × 10⁻¹³, of a Monte Carlo estimate next to zero), in the other 22 the number is a
reference value or a tolerance (the comparison of the two builds is given below). No
comparison with a reference value changes and no verdict. What does change is the digest of the project as
evaluated, which the report prints: it is the SHA-256 of the project as the program writes it after reading,
and for a file with a number that was not read as the nearest double it differs from that of release 0.1.6.
The digest of the file itself, which `kapsam check` reports, is that of the bytes and is the same.

*A variance made negative by the terms of higher order.* For Y = X1 − X1³/6 at x₁ = 0 with u(x₁) = 2 the
first-order variance is 4 and the terms of higher order of the note to 5.1.2 of JCGM 100 are −16: the Taylor
series does not describe the model over that uncertainty. The program stopped with "combined variance is
negative; check the correlation coefficients", in a project without correlations. The error now names the terms
of higher order, gives the two numbers and advises to evaluate without `higher_order` and to use the Monte Carlo
method. The earlier message remains for a first-order variance that is itself negative.

*Library.*

- *JCGM 101:2008, 9.2.3.* The project recorded the end points of the 95 % interval as ∓3.8812, stated as "analytic
  endpoints". The closed form that the document gives, ±2√3[2 − (3/5)^(1/4)] (formula (E.1)), is 3.879 407; the
  document prints ≈ ±3.88, in Annex E and in the analytical row of Table 3. 3.8812 was the result of the program
  with the default seed. The reference values are now the printed ∓3.88; their tolerances by the rule are 0.021
  and 0.023 (half a unit in the last printed digit, 0.005, and five standard deviations of the end points over
  the eleven seeds, 0.016 and 0.018), and the notes give the difference from the end points of the GUM
  uncertainty framework as 3.920 − 3.879 = 0.041 (before: 0.039). The two values are of the class "printed in
  the source" (1454 values; 7 of open origin, all of them verdicts of the validation, which no source prints).
- *EMUE E2.1.* The note of the project said that the Monte Carlo risks have a standard error of about 10⁻⁶. Over
  eleven seeds the standard deviations of the three specific risks are 3 × 10⁻⁷ to 1.3 × 10⁻⁵ and that of the
  global risk is 2.9 × 10⁻⁵; the note gives these.
- *PCB 28 in sediment, degrees of freedom.* The reference statement gave the tolerance as 3 % of U95 %. For
  laboratory 4, whose uncertainty has two degrees of freedom, five standard deviations of the result over
  eleven seeds are more than that, and the statement says so.

*Tolerances of the values that depend on the seed.* The rule of D113 — the larger of the documented tolerance and
h + 5 s, with h half a unit in the last digit of the reference value and s the standard deviation of the
program's result over the project's own seed and the seeds 101 to 110, rounded up to two digits — had been applied
to the values that are Monte Carlo or bootstrap results by their names (263 values of 60 projects). The record of
the seeds (D143) showed 42 further values of six projects whose result changes with the seed: ten endpoints of
the bootstrap intervals of consensus values, 28 expanded uncertainties of degrees of equivalence (leave-one-out
12, bilateral 7, those of the Bayesian model 9) and the four risks of a multicomponent assessment. (The tools
and the record of the seeds called part of them "Bayesian consensus values"; the consensus value of the
Bayesian model is computed on fixed grids and does not depend on the seed. The texts are corrected.) Their
tolerances were those written in the projects, and 14 of their 3360 comparisons
with eighty other seeds lay outside (largest ratio 1.27). `tools/research/mc_tolerances.py` now finds the
seed-dependent values by running every project with three seeds, and applies the rule to all 305 of them (61
projects: five of the six have Monte Carlo values by name as well, and the risks of EMUE E2.1 are the only
seed-dependent values of their project). Twelve of the 42
tolerances became larger (the largest change: 5 × 10⁻⁵ to 1.2 × 10⁻⁴ for a risk of 0.0117; 0.139 to 0.21 for an
expanded uncertainty of 4.6), thirty are as they were, and the rule reproduces every one of the 263 recorded
tolerances of the other set. The documented tolerances, the first term of the rule, were read from the history
of the repository (the commit before the rule was first applied); they are now a file,
`tools/research/mc-documented-tolerances.tsv`, so that the tool runs on a copy of the repository without its
history. D142 stated that the references were not changed after the runs with the eighty seeds. That holds for
the reference values. For these twelve tolerances it holds no longer, and the reason why this is not a fit to
the test is that none of the eighty seeds enters the rule: the tolerances follow from the eleven seeds that the
rule names. The record of the seeds was written again with these tolerances (`mc-seeds.md`): with the eighty
seeds, one of the 21 040 comparisons of the 263 Monte Carlo values lies outside its tolerance (ratio 1.03; the
value and the seed are those of D143) and none of the 3360 comparisons of the 42 other values (largest ratio
0.70). Of the twelve yes/no outcomes of the comparison of the two methods, eleven were the recorded one with
each of the ninety seeds; for one (the Pitot tube of NIST TN 1900 E4, recorded as not validated) the trials of
two seeds do not decide, and no seed gave the opposite of a recorded outcome.

The statistics of the tolerances (`tools/research/article_stats.py`, `near-tolerance.md`) classed a value as a
Monte Carlo value by its name (263). The class is now that of the rule: the 305 values of the file of documented
tolerances. Written again with the candidate, the classes are 930 values with a tolerance of at most half a unit in
the last digit of the recorded value, 237 of up to one unit, 305 that depend on the seed and 367 with a wider
tolerance (935, 243, 263 and 398 in the committed record, in which 5, 6 and 31 of the 42 other values were
counted in the three other classes). Over the 1741 values with a non-zero tolerance the median of |Δ|/tolerance
is 0.221 (0.222 in the committed record, which was written before the 42 tolerances were set by the rule and
before the numbers were read exactly), the 90 % point 0.792, the 99 % point 0.976 and
the maximum 1.000, as before; `near-tolerance.md` is unchanged (74 values above 0.9 of their tolerance, 52 of
them with a tolerance of at most half a unit). The tool used the debug build when no binary was named, and
that build can be older than the tree; it now takes the binary as an argument, uses the release build
otherwise, and stops when there is none.

The note of the record of limitations on EMUE E2.1 said that the tolerance of one risk of the library (± 0.0001)
was not safe for every seed, and showed seed 54004. With the rule that tolerance is ± 0.0002 and the seed
passes. The note now says what was the case and what is: the earlier tolerance and the seed that fell outside
it (record of release 0.1.5), the tolerance of the rule, and the result with the library as it is. Both records
(of release 0.1.6 and of this version) carry the note in this form, because both runs read the same library.

*Tests of the library.*

- `every_number_of_the_library_is_read_as_the_nearest_double` reads every number of every project file as text
  and as the program reads it (10 319 numbers, 286 of them written with sixteen digits or more). Without the
  feature it fails with the 61 numbers.
- `every_recorded_reference_value_of_the_library_is_compared` held that the number of recorded values equals the
  number of comparisons (1839). It now also changes every recorded value by itself — a number by three times its
  tolerance, a yes or no to the other, a count by one — and requires that exactly one comparison fails. A value
  that is recorded and not compared, or compared under another name, fails this test; the equality of two counts
  did not show it.

*User guide and notices.* 4.3: the shortest and the probabilistically symmetric interval agree for a symmetric
output distribution with a single peak; a symmetric U-shaped one (an arcsine distribution) has two shortest
intervals, each reaching one end, and which of them a run returns depends on the random numbers (seeds 1 to 8
gave [−1, 0.9877] or [−0.9877, 1]). 4.4: the allowance for rounding in the comparison of the two methods is zero
where every sensitivity coefficient is computed as zero; for a model that is constant in exact arithmetic
(sin²X + cos²X) the verdict is "not validated" with u_c(y) = 0 and Monte Carlo values that scatter by 10⁻¹⁶. 6.5
lists the results that need a second look. The comment of `core/tests/global_risks.rs` gives the measured
agreement of the two routes of its reference scripts (1.1 parts in 10¹³ for the values used; 1.6 parts in 10⁷
for a gamma prior of shape 10⁸, which is not used as a reference). `NOTICE` no longer names a version.
`tools/research/generator_check.py` accepts a wider tolerance in the library for the seed-dependent values of
the file named above, not only for the values that are Monte Carlo values by name.

*Decisions.* (a) No `infinite_variance_input` for a pole that a heavy tail reaches (above). (b) U/u is left out,
not replaced by a number from u_c(y), where the Monte Carlo standard deviation is not determined. (c) A
correlation coefficient next to ±1 is used as given, by the sampler and by the check alike; the alternative, to
refuse coefficients closer to ±1 than a stated distance, would refuse inputs whose result the program computes
correctly. (d) The statement of the result is not changed for `model_rounding`. (e) The refusal of a valid
correlation matrix is recorded as an item of its own (A11) and not as a row of item 7, so that the record of
release 0.1.5 is not rewritten. (f) The false alarms and the wording of the advice are corrections of behaviour
that came after release 0.1.6 and have no rows in the record. (g) The text of the error for a matrix that is
not positive definite is unchanged. (h) In the record of limitations a refusal of a valid input inside the
documented range counts as a case that is present. (i) No change of the engine for the guard band of a gamma or
lognormal process distribution far from zero: the documented range excludes it and the error names it. (j)
`undefined_near_estimates` keeps its criterion of one and half a standard uncertainty. (k) No change of the
engine for the verdict "not validated" of a model that is constant in exact arithmetic: it errs to the safe
side, and an allowance formed from the rounding of the model value would validate results that carry
`model_rounding`. (l) No warning for the two shortest intervals of a U-shaped output; the guide describes
them. (m) The reference of JCGM 101 9.2.3 is the printed ±3.88 and not the closed form, since the library
records what a document prints. (n) One rule for every seed-dependent value, with the earlier state kept in the
record of the seeds. (o) The program warns of a t-distributed input with 2 < ν < 4 (`slow_convergence_input`), and the
rule on reference values (D137) leaves out Monte Carlo standard deviations for ν ≤ 4. The two limits differ on
purpose. The rule goes by the fourth moment, which does not exist at ν = 4; the warning goes by the rate of
convergence, which at ν = 4 is M^(−1/2) up to a factor that grows as √(log M) (0.23 % between runs of 10⁶
trials, three times the normal case), too little for a warning in every run. Guide 4.6 and `robustness.md`
state both. (p) The comparison of a
check stays |Δ| ≤ tolerance without an allowance for rounding. One comparison of the library lies at the limit:
UKAS M3003 K.2 prints 93.16 for the mean of four readings, which is 93.155 exactly, and the tolerance is
0.005; in double precision the difference is 4.5 × 10⁻¹⁵ below the tolerance. The numbers of that comparison are
read alike by both parsers, and the sum and the division that give the mean are correctly rounded on every
platform, so that the outcome does not depend on the machine; `near-tolerance.md` lists the comparison first. (q) The
classes of tolerance in the statistics follow the rule and not the name of a value (above). (r)
`article_stats.py` takes the release build, or the binary given to it, and stops where the binary is missing
or a project does not run; before, it took a debug build if there was one, of whatever commit, and left the
statistics of the comparisons out without a message if there was none. (s) The direct test of the two
generators is not repeated for a version in which their code is unchanged (below).

*Left as they are, with the reason.* The printed value of a reference is a number in the project file and the
count of its digits is taken from that number; storing it as text, so that 0.50 and 0.5 differ, changes the
format of the project file and is left for a version that changes the format. No workbook of the spreadsheet
check was opened and recalculated by hand in Microsoft Excel; the check recalculates the formulas with
LibreOffice Calc, and `spreadsheet-check.md` says so. The record of known limitations of release 0.1.5
names the commit of its build and not the tag; the file belongs to that release and is not edited.

*Correction of D156.* D156 gives the number of projects whose Turkish texts were changed as 21; it is 22.

*The record of limitations* (`tools/research/known_limitations.py`; 106 input files, 218 runs of the
program for a record). Added: A8 (the tolerance of the validation), A9 (rounding of the model value), A10 (models
without a value near the estimates), A11 (correlation matrices refused for a coefficient next to ±1), each with
inputs, a reference computed in the script (the exact intervals of A8 from the distribution functions; the
leading principal minors of A11 in rational arithmetic) and controls or workarounds; and rows A2.9 and A2.10 (the
guard band far from zero; reference: the root of the risk as an integral in mpmath on the numbers of the file
less the offset). The record of the candidate (build b694ca0): of the 48 cases of the fourteen numbered items
one is present (11.2, the reciprocal of a normal quantity whose mean lies ten standard deviations from zero: the
output has no variance, and no run of practicable length shows it), of the 31 cases of A1 to A11 none; the 16
and 19 controls and workarounds agree. The record of release 0.1.6, written by the same script with the binary
of the tag: 14 of the 48 and 28 of the 31 present. With the 47 of 48 of release 0.1.5 (its own record, not
written again) this gives 47 + 28 = 75 cases found in a release, of which 74 are not present in the candidate.
Against the records committed with the first candidate, that of this version changes in the line of the
build, in the note on EMUE E2.1 (above) and in the output of case A3.2 (below); that of release 0.1.6 changes in
the note only.

*What was expected of the candidate, stated before the chain was started.* From the comparison of the outputs of
the 284 library projects between the build of D156 (commit 981901e) and the working tree before the version
commit: no number of a library project changes; the two new fields appear in every project that runs the Monte
Carlo method, the message of `validation_inconclusive` changes where that warning is given, and the check rows of
a recorded verdict carry the verdict as a word. `kapsam check library` passes with 284 projects and 1839
reference values; the verdicts over the 113 projects with a validation are 15, 58 and 40 as in D154; the records
that are written by scripts come out as committed, except those of the limitations (new items), of the seeds (the
tool now counts yes/no outcomes and undecided seeds separately) and of the coverage (new code and tests).

*The chain on the candidate.* Run on commit b694ca0 (the tree clean, rustc 1.97.0; the binary reports
`KAPSAM 0.1.7 (commit b694ca08909f, 2026-12-22)`), in the order of the table but for its last two rows; nothing
in the working tree was written by hand before the coverage was measured.

| Check | Result |
|---|---|
| `cargo fmt --all --check`; `cargo clippy --release --workspace --all-targets -- -D warnings` | no message |
| `cargo test --release --workspace --no-fail-fast` | 413 passed, 0 failed, 1 ignored |
| `kapsam check library` | 284 passed; 1839 reference values recorded, 1839 compared |
| `c1_standalone.py`; `cg18/h34_error_function.py --check` | thirteen findings; above 0.1 on the unrounded basis F28, F75, F78, F82, at the printed digits also F21; passed |
| `heavy_tail_targets.py --check --no-seeds`; `target_origins.py --check`; `derived_values.py --check` | passed; 1839 rows = 1839 checks executed = 1839 values recorded (1454, 330, 30, 18, 7); 98 derived values, none outside its tolerance |
| `validation_verdicts.py --check` | 113 projects: 15 validated, 58 not validated (47 without another warning), 40 inconclusive; the record is as committed |
| `heavy_tail_convergence.py --runs 100 --max-exp 6 --correlation --check`; `denominator_sign.py --check` | passed |
| `generator_check.py --check` | passed; the record is as committed |
| `mc_tolerances.py` | 305 seed-dependent values in 61 projects (263 Monte Carlo values by name, 42 others); no tolerance of the library differs from the rule |
| `known_limitations.py` with the candidate and with the binary of release 0.1.6 (106 inputs, 218 runs each) | candidate: 1 of 48 and 0 of 31 present; release 0.1.6: 14 of 48 and 28 of 31; the two records change in the lines named below |
| `mc_seeds.py` (ten, twenty and three times twenty seeds) | 1 of 21 040 and 0 of 3360 comparisons outside; the record changes as described above |
| `mc_resolution.py` | 263 values in 60 projects; two counts differ from the committed record (below) |
| `out_of_range_sweep.py` | 237 field names, 80 075 runs: 454 end normally and 79 621 with an error message; none stops the program |
| `spreadsheet_check.py` (LibreOffice 24.2.7) | 187 workbooks, 4633 compared values, none outside its tolerance; record as committed |
| `benchmarks/calibration_mc.py` | 8 projects, 10⁶ draws each; the record is that committed, character for character |
| `benchmarks/suncal_compare.py` (Suncal 1.7.1) | 32 rows differ from the committed record, each in entries below 10⁻¹² (30 relative differences of u between the two programs, of the order of 10⁻¹⁶, and the two risks of JCGM 106 9.5); the run times are measured again (below) |
| `kapsam catalogue library` in English and Turkish | the two catalogues are those committed |
| `flutter test` in `app` | 40 tests passed |
| `test_coverage.py` (rustc 1.100.1, cargo-llvm-cov 0.9.4) | numerical engine 95.2 % of 10 945 lines (95.1 % of 10 534 in the committed record), all Rust code 87.3 % of 25 591 (87.0 % of 25 015), 92.4 % without the files that are tested outside `cargo test` |
| the long form of the closed-form suite (`analytical_suite_full`, separate build directory) | 104 statistics; the table is that of the committed record, character for character |
| `findings_index.py`; `article_stats.py` | written with this entry (the index to D157; the statistics as described above) |

*The record of the resolution.* Two counts of the table of a shift common to all models changed: interval
endpoints outside at d = +1 %, 8 where the record had 9, and at d = −0.75 %, 0 where it had 1. *Cause, tested and
not assumed:* the committed record was last written in e2d6cf2, before the two endpoints of JCGM 101 9.2.3 were
set to their printed digits (3.88, with the tolerance of the rule). Expected before the test: the binary of
release 0.1.6 on the library of today gives the new record. It does, byte for byte; the engine is not the cause.
The numbers that the user guide and the records quote from it (the medians of the tolerances, 39 of 67 at 1 %)
are unchanged.

*The closed-form suite in its long form.* The table of `analytical-mc.md` is printed by a test that `cargo test`
does not run (`analytical_suite_full`, 20 seeds of 10⁶ trials for each of 21 cases). It was run on the candidate:
the 104 rows and the summary line are, character for character, those of the committed record (largest |t| 5.53,
11 beyond the 95 % point), although the sampler was changed in this version (t-distributions below one degree of
freedom, correlated inputs of very different size). The record stands as it is. The direct test of the two
generators with 2.4 × 10¹⁰ draws (same record) was not repeated: the code of the rectangular and of the Gaussian
generator in `core/src/rng.rs` is as it was when the test was made (17 December 2026); the changes of that file
since then are the branch for t-distributions with less than one degree of freedom and tests.

*What was not as expected.* Four things, each looked into before anything was written:

- *The record of the resolution* (above): two counts, caused by the reference values of JCGM 101 9.2.3 and not
  by the engine.
- *Case A3.2 of the record of limitations* (two fully correlated contributions that are equal within rounding,
  7.905655167855504 × 1.8209619975119054 and 2.7264328288034214 × 5.2801218772063265). The first candidate
  returned u = 1.8 × 10⁻¹⁵ with the warning `cancellation`; the candidate returns u = 0 without a warning. Cause:
  the reading of numbers. With the four numbers read as the nearest doubles the two products are the same
  double (14.395897626098476), and the sum of the quadratic form is exactly zero; in exact arithmetic on these
  doubles u = 5.5 × 10⁻¹⁶, below the rounding of the contributions (1.3 × 10⁻¹⁴) either way. The case stays "not
  present": it was that release 0.1.6 refused this valid input. That a sum which is exactly zero carries no
  warning, while one that rounding leaves above zero carries `cancellation`, is the rule of D153 and is fixed
  by a test (`full_correlation_never_gives_a_negative_variance`); guide 3.4 now says so in both languages, and
  refers to 6.5, which lists a standard uncertainty of zero among the results that need a second look.
  `kapsam run --strict` does not end with status 1 for a zero that comes without a warning; the option is
  described as what it is (warnings, an estimate outside the bounds, a comparison of the two methods that does
  not validate the result).
- *Run time.* The Suncal comparison of the chain ran beside other work on the same machine and gave medians of
  0.35 s for the program and 0.20 s for Suncal (0.19 s and 0.16 s in the committed record). It was repeated on
  the idle machine: 0.33 s (0.20 s to 1.67 s) for the 48 projects with 10⁶ trials, Suncal 0.20 s (0.07 s to
  13.63 s); the record carries these numbers. The binary of release 0.1.6, run in the same way directly
  afterwards: 0.26 s (0.09 s to 1.27 s), Suncal 0.22 s. A run of 10⁶ trials is thus about 0.1 s longer than in
  release 0.1.6 (one project timed alone, Eurachem A1: 0.18 s and 0.32 s). Between the two releases the Monte
  Carlo run gained the standard errors of the endpoints of both coverage intervals, those of the shortest
  interval from blocks of the draws that are sorted separately (D154); how much of the difference each addition
  costs was not measured. The times depend on the machine and are indicative, as the record says.
- *The beginner guide under `docs/guide/beginner`.* Its list of examples still had the reference statements of
  two projects as they were before the version commit (JCGM 101 9.2.3 and the 60Co comparison of the NICOB
  manual): the tool that writes the guide from the texts of the application had not been run. It is run again,
  and a test of the application now fails when the two differ.

*What changes in the outputs of the library projects from release 0.1.6 to the candidate.* The 284 projects were
run with both binaries (`run --format json`) and the outputs compared leaf by leaf, the block `software` left
out. No project differs in its exit status; 125 give the same output. In the other 159:

- New fields: the verdict of the comparison of the two methods, the standard errors of the endpoints and the
  origin of the tolerance (113 projects with one output quantity, 13 with several); the standard errors of the
  endpoints of the Monte Carlo intervals and the two statements on the existence of the moments (120 projects);
  the verdict as a word in the check rows of a recorded outcome (15 projects).
- `validation.validated` is false in 21 projects in which it was true: in all 21 the verdict is now
  "inconclusive" (the other 19 of the 40 inconclusive projects were reported as not validated). The warnings of the GUM
  result change in 98 projects: a result that the Monte Carlo method does not validate, or for which the trials
  do not decide, says so (A4, A7).
- Output quantities that are dependent have no ellipsoid: `k_ellipsoid` is absent in five projects and the
  tolerance for it in four.
- The numerical tolerance of the comparison of one project (EA-4/02 S12, an input with two degrees of freedom)
  is 5 × 10⁻⁶ where it was 5 × 10⁻⁵ (A8: it is no longer formed from a Monte Carlo standard deviation that the
  trials do not determine).
- Numbers. The largest relative change of a result is 1.4 × 10⁻¹⁰: the coverage factor of the t-distribution for
  very large effective degrees of freedom (A6; 2.000 009 443 17 to 2.000 009 443 36 in one project) and the
  expanded uncertainties, intervals and differences of endpoints formed with it. The density of that
  distribution in the plotted curve changes by up to 1.5 × 10⁻⁸. Every other number changes by less than
  10⁻¹² relative to its size (the exact reading of numbers, the order of sums). The computed values of the
  comparisons with the reference values differ in 114 of 1839 cases, by at most 9.1 × 10⁻¹¹.
- The digest of the project changes for the 42 projects with a number that is now read exactly.

The same comparison between the build of the first candidate (commit de7bebb) and this one shows what the exact
reading of numbers changes: between the two the engine differs in this and in the error for a variance made
negative by the terms of higher order, which no library project reaches. 242 projects give the same output; the
42 others are the projects with a number that was read one unit off. In 20 of them a result changes, by at most
3.7 × 10⁻¹³ relative to its size (a Monte Carlo estimate next to zero; 6.6 × 10⁻¹⁶ for the computed values of the
comparisons); in the other 22 the number is a reference value or a tolerance, and only it and the digest of the
project change. No comparison changes its outcome.

*Tests.* `cargo test`: 413 tests pass and one is ignored, the long form of the closed-form suite, which was run
for this entry (above); release 0.1.6 has 333. `project/tests/robustness.rs` has 102 tests (53). They were also
run on the source code of the release before, to see that they test what was changed. The file of the candidate,
compiled against the source of release 0.1.6, has three tests that use an interface which the release does not
have (the verdict of a check, the signals, the number of trials for a verdict); of the other 99, 50 fail there:
45 of the tests added since the release and five that the release has in an earlier form. Every item of the
record with a case corrected in this version has at least one of them (items 4, 5, 6, 7, 8, 10, 11 and 12, and
A1 to A11). The two added tests that pass on the release are a control (models of the first and second order are
not flagged for terms of a higher order) and the global risks for limits up to 6 × 10⁹ u from zero, where the
release is right. Of the seven tests of `cli/tests/strict.rs`, six fail on the release, which does not have the
option. The 53 tests of release 0.1.6, run in the same way on the source of release 0.1.5, give 27 failures.
The copies of the test files were removed from the two checkouts afterwards.

*Texts compared with the code and with the documents.* After the chain the statements of the records, of the
guide and of the project texts about what the program does and what a document prints were compared once more
with the code and with the text of the documents. Corrected with this entry:

- *Eurachem A1.* Three texts of the project `quam-a1-cadmium-standard` called 0.8633 mg/L a value printed in the
  spreadsheet of the guide. Table A1.3 prints the sum of squares, 0.74529, and u(c(Cd)) = 0.9; 0.8633 is the
  square root of the former, and the record of origins has classed the value as derived since D155 ("A1 prints
  0.9 mg/L"). By Kragten's method the program gives 0.86329, with u(P) = 0.0001/√3 where the table uses
  0.000058; it agrees with √0.74529 = 0.86330 to four digits, and the reference statement and the note say this
  now. The other note of the project, `validation-matrix.md` and a comment of `core/tests/eurachem_examples.rs`
  gave the exact first-order value as 0.8638 mg/L;
  it is 0.86368, that is 0.8637, as `benchmark-suncal.md` has it. F27 (D24) is corrected in the same two points:
  "the printed spreadsheet results of QUAM A1 (0.8633 mg/L)" and "A1 0.8638". The values of A2, A4 and A5 named
  there are printed (0.000099, 0.377, 0.001465); that of A3 is the square root of the printed 3.34 × 10⁻⁸, as its
  note says. No number of the project changes; its digest does, and with it the two catalogues of the guide and
  the bundle of the application.
- *The table of statements.* `claims-to-code.md` listed the statements of the text of release 0.1.1. Two of its
  rows said more than the program does: the reports of a project in Markdown, HTML and PDF give the version, the
  commit, the date and the digest of the project, and not the compiler, which the JSON report, the verification
  report and `--version` give; and the verification report gives, for each project, the number of values
  compared, the largest difference relative to its tolerance, the outcome and the first twelve hexadecimal
  digits of the digest of the file, with the whole digest for the set, and lists single values only where one
  lies outside its tolerance. Both rows are corrected, guide 2 names the twelve digits, and a second table lists
  the statements that came with releases 0.1.6 and 0.1.7 (twelve rows, each with the code and the tests; every
  test and function named there was looked up in the code).
- *The build named in a record.* `validation-verdicts.md` named the build of an earlier commit (0.1.6, commit
  7d29436), because the check of the record does not compare that line. It is written again with the build of
  commit b694ca0: the 113 rows and the counts are those of the committed record (15 validated, 58 not validated, 40
  inconclusive), and only the line of the build differs.
- *A statement of the guide on the verification report.* Guide 2 said that the report lists the SHA-256 of
  every file; it lists the first twelve hexadecimal digits for each file and the whole digest for the set. The
  help text of `kapsam check` still says "SHA-256 of every file": it is part of the build of commit b694ca0 and
  is left for the next change of the code, as is the footer of the Markdown, HTML and PDF reports, which does
  not name the compiler.
- *LibreOffice on the integration server.* The texts say that the workbooks are recalculated with LibreOffice
  Calc 24.2 locally and 26.2 on the integration server. The second number had no source in the repository; the
  log of the job `spreadsheets` of the run on the main branch of 21 December 2026 gives the image ubuntu-26.04
  and LibreOffice 26.2.7.3. The local version of the chain is 24.2.7.2.

*After the chain.* The commit that carries this entry changes, against commit b694ca0: the count of tests in
`README.md`, records and texts under `docs/`, the texts of one library project (Eurachem A1, with the generator, the catalogues and the bundle of the
application), texts and options of tools under `tools/` (`article_stats.py`, `known_limitations.py`,
`mc_seeds.py`, `mc_tolerances.py`, the description of `article_figures.py` and the list of the tools), a comment in `project/tests/library.rs` and one in
`core/tests/eurachem_examples.rs`, and in the application the tool that
writes the beginner guide and one test. It changes no file under `core/src`, `project/src`, `cli/src`, `ffi/src`
or `app/lib`. After these changes: `cargo fmt --all --check` and `cargo clippy` without a message, `cargo test`
413 passed and 1 ignored (with `--release` and, as the integration server runs it, without), `kapsam check library` 284 projects and 1839 values, `generator_check.py`,
`target_origins.py --check` and `derived_values.py --check` passed, `flutter analyze` without a message, `flutter test`
41 tests passed; the records
of the limitations and of the verdicts and the two catalogues were written again with the binary of commit
b694ca0.

*Records of the findings* (commit 981901e, after D156). F39: of the three components of the budget only s_L is
computed from data; with it at the upper end of its rounding U is 12.6 %, and 12.7 % with the stated 3.0 % raised
as well, so that the printed 12.8 % is not reached by rounding. F58: the printed values follow from the budget as
printed, and K.6.4 states its treatment in words; the finding is that this is not the model of K.6.1, and the
record names the other class that a reader could give it. Both notes are in `recomputation-record.md`.

**D158. The test of the beginner guide and the line ends of a checkout (2026-12-22).** The test added with D157
compares the files under `docs/guide/beginner` with what the tool writes, character for character. The workflow
that builds the packages runs the tests of the application on Windows as well, where a checkout can convert the
line ends of text files to CR LF. The guide files, and the chapters that the tool reads, would then differ from the
text that the tool forms: in the line ends and, through the first line of a chapter, in the headings of the index.
This was found by reading the workflow, before any run of it. *Tested and not assumed:* on a copy of the chapters
and of the guide files with the line ends converted, the test of D157 fails. The tool now reads the chapters with
the line ends of the repository (`readText` in `app/tool/write_learning_docs.dart`) and the test reads the guide
files in the same way; on the converted copy the test passes. On the tree `flutter analyze` gives no message and
the 41 tests pass. The commit changes the tool and the test only; no file under `app/lib` or of the engine. It was
not tried on a Windows machine: the first run of the packaging workflow shows it.

*Runs of the integration server for the candidate.* The server runs its seven jobs (tests, application, the
findings recomputed without the program, records, coverage, heavy tails, spreadsheets) for every commit sent to
the branch. All seven passed for commit b694ca0 and for commit 029d547, which carries D157. The workflow that
builds the packages ran for commit b694ca0, which changed the engine interface: the packages for Windows, Linux
and Android were built, and the 40 tests of the application passed on Windows. Its jobs for macOS and iOS ended
without a step having run, because no hosted machine took them ("The job was not acquired by Runner of type
hosted even after multiple attempts"); that says nothing about the build for the two systems, which has to be
run again.

## 2026-12-22 (session 27, continued) — EURAMET cg-18 H3.4: F98 settled; the equation cited for the weights of the fit (F103)

**D159. F98 is a settled c1 finding; there are fourteen (2026-12-22; decision of the author).** F98 (EURAMET cg-18
Version 4.0, H3.4/A and H3.4/B: the slope a₁ of the error function of the 30 t weighbridge and its standard
uncertainty u(a₁)) has had the class c1 and the status open since D134, because the cause of the printed values is
not known (D156). The record calls a c1 finding open when the recomputation leaves a question about the data or
about the reading of the document: for F76 which of two readings of a formula is meant, for F85 which of two printed
values is the result, for F90 the unrounded values that the document does not print. No such question remains for
F98: the example prints the data of the fit, Appendix C gives its formulas, and the example says which regression
was used. How the printed values came about is not known; that does not bear on whether they follow from the printed
data. F98 is therefore settled, with the status "confirmed" of a finding recomputed by the author (as F29, F75 and
F101).

*The document, read again for this entry.* The tables of H3.3/A and H3.3/B print, for the six test points of the
certificate, the indication I_j, the error E_j and its standard uncertainty u(E_j), and term by term the budget from
which u(E_j) follows (two further columns, marked with an asterisk, are not reported in the certificate and have no
u(E_j)). H3.4 prints the approximation E_appr(R) = a₁R through zero with a₁ = 9.379 × 10⁻⁴ (A) and 4.280 × 10⁻⁴ (B);
u²(E_appr) = a₁²u²(R) + u²(a₁)R² with u²(a₁) = 1.316 × 10⁻⁷ and 2.204 × 10⁻⁸; and, neglecting the first term,
u(E_appr) = 3.627 × 10⁻⁴ R and 1.485 × 10⁻⁴ R. It states that the condition on the observed chi-squared value
(C2.2-2a) "was checked with positive result" and that the first linear regression was used. The introduction of H3.4
says that the approximated error and its uncertainty "can form part of the certificate". Appendix C2.2.2.2 gives for
the line through zero a₁ = Σp_jI_jE_j/Σp_jI_j² (C2.2-16a), u²(a₁) = 1/Σp_jI_j² (C2.2-16c) and u²(E_appr) (C2.2-16d),
with the weights of the first regression p_j = 1/u²(E_j) (C2.2-18a). The standard deviation of the fit (C2.2-18b)
and the weights 1/(u²(E_j) + std_fit²) (C2.2-18c) belong to a second regression, made only "If (C2.2-2a) is not yet
fulfilled"; (C2.2-2a) is χ²_obs ≤ ν with ν = n − n_par.

*Recomputation* (`tools/research/c1_standalone.py`, function `f98`, from the printed I_j, E_j and u(E_j); NumPy
only). H3.4/A: a₁ = 9.377 × 10⁻⁴, u(a₁) = 3.637 × 10⁻⁴; H3.4/B: a₁ = 4.287 × 10⁻⁴, u(a₁) = 1.508 × 10⁻⁴ (for B:
Σp_jI_j² = 4.3995 × 10⁷, Σp_jI_jE_j = 18 859). χ²_obs is 0.17 (A) and 0.08 (B) with ν = 5: the condition is met and
there is no second regression. With every u(E_j) at either limit of its last printed digit (2⁶ combinations of
±0.005 kg), u(a₁) lies between 3.635 and 3.638 (A) and between 1.506 and 1.509 (B), and a₁ between 9.376 and 9.378
(A) and between 4.286 and 4.288 (B), all × 10⁻⁴. The four printed values lie outside these ranges. The script of
D156 (`tools/research/cg18/h34_error_function.py`), which starts from the printed u(I_j) and the printed parts of
the reference load instead of u(E_j), gives the same within the rounding (A: 9.3772 and 3.6366; B: 4.2863 and
1.5082). Relative to the printed u(a₁) the difference is 0.015 (B) and 0.003 (A); a₁ is shifted by 0.002 (B) and
0.0003 (A) of U = 2u(a₁).

*What the printed values enter.* a₁ and u(a₁) enter the uncertainty of a weighing result U(W) (7.5.1-2b), its
first-order form (7.5.2-3d), the global uncertainty U_gl(W) (7.5.2-3a) and the minimum weight (G-9). The script
first takes the printed a₁ and u(a₁): the β_W², the two slopes and the two minimum weights that each example prints
all follow (A: 1.276 × 10⁻⁶, 1.79 × 10⁻³, 2.73 × 10⁻³, 2 169 kg and, with a safety factor of 2, 6 950 kg; B: 1.960 ×
10⁻⁷, 6.113 × 10⁻⁴, 1.04 × 10⁻³, 1 123 kg and 2 542 kg). The examples are therefore consistent after the fit. With
the recomputed a₁ and u(a₁), in H3.4/B β_W² is 1.967 × 10⁻⁷, the slope of the first-order U(W) 6.127 × 10⁻⁴ (6.128
in the library project, which starts from u(I_j) and the parts of the reference load) and the minimum weight 1 124
kg (1 123.7 kg), with a safety factor of 2 2 543 kg (2 542.9 kg); both minimum weights are 1 kg above the printed
ones for every rounding of the printed u(E_j). In H3.4/A the minimum weight with a safety factor of 2 is 6 951 kg
(between 6 950.9 and 6 951.5 kg with the rounding) against the printed 6 950 kg. β_W² and the slopes of H3.4/A, the
slope of the global line of H3.4/B and the minimum weight of H3.4/A without a safety factor keep their printed
digits. The first entry of F98 and the table of D134 say that the minimum weights agree and that R_min is unchanged.
That holds within the tolerance of the library check (0.1 % of the printed value plus half a unit of its last
digit), not at the printed digit: three of the four printed minimum weights change by 1 kg. The notes of the two
library projects said the same and now give the numbers.

*The cause.* It is not known. `h34_error_function.py` now tries, beside the five other readings of D156, the second
regression of C2.2.2.2 (it gives a larger u(a₁): 3.672 and 1.521 × 10⁻⁴) and, for each of the ten terms of the
budget of H3.3, the factor on its variance with which u(a₁) would be the printed value. The printed value is taken
as the interval that the last digit of u(a₁) and of the printed u²(a₁) allow together. For repeatability, eccentric
loading and the substitution loads the factors of the two examples differ (0.98 and 0.91; 0.98 and 0.81; 0.99 and
0.94); for the six other terms no factor exists. For one term, creep and hysteresis (7.4.4-7), the two examples have
a factor in common: 0.356 to 0.391 (A) and 0.369 to 0.376 (B). With the variance of that term multiplied by 0.372,
that is the term at 0.61 of its printed size, u(a₁) is 3.6272 and 1.4846 × 10⁻⁴: the printed u(a₁) and the printed
u²(a₁) of both examples at every digit. a₁ is then 9.378 and 4.286 × 10⁻⁴ against the printed 9.379 and 4.280. This
is an observation and not an explanation. It suggests that the fit was made with another state of the budget than
the one printed in H3.3, in which the term of 7.4.4-7 was smaller; the guide does not say with which budget the fit
was made, and a₁ of H3.4/B does not follow in this way. No earlier version of the guide was available for
comparison. `--check` fails unless the printed values lie outside the ranges, no other reading reproduces them and
creep and hysteresis is the only term with a common factor.

*Counts.* Of the 34 class-c findings, 30 are settled (14 c1, 9 c2, 6 m, 1 e) and 4 are open (F76, F85 and F90 with
the class c1, F63 with the class m). The fourteen settled c1 findings are F21, F28, F29, F39, F42, F56, F57, F58,
F75, F77, F78, F82, F98 and F101: ten were also recomputed by a second person or another author, and four by the
author alone (F29, F75, F98, F101). Twelve of the fourteen have an indicator (F57 and F101 concern printed data); it
exceeds 0.1 for four on the unrounded basis and for five at the printed digits, as before, and for the other eight
it is at most 7.5 % of the uncertainty (below 3 % for six of them; at the printed digits for four). The thirteen
findings of D149 were reported to the issuing bodies as findings on 2026-12-21; F98 was put to EURAMET as a question
in the same note (note 7 of D149), with the recomputed a₁ and u(a₁). That note says that U_gl(W) and R_min do not
change; at the printed digit this holds for U_gl(W) only (see above). The creep and hysteresis observation, the
minimum weights and F103 were found after the note was sent and are not in it. Nothing further has been sent. The
page of the calibration guidelines of EURAMET lists no corrigendum of Version 4.0 (`errata-check.md`, read on
2026-12-20).

**F103. EURAMET cg-18 H1.4 to H3.4 — the weights of the fit are cited as equation (C2.2-18b) (class b).** The six
examples of the weighing result in use (H1.4/A, H1.4/B, H2.4/A, H2.4/B, H3.4/A, H3.4/B) say that the regression
takes into account "the weighing factors p_j, equation (C2.2-18b)" (H2.4: "the weighing factors p_j of equation
(C2.2-18b)"). In Appendix C2.2.2.2 the weights of the first regression, p_j = 1/u²(E_j), are equation (C2.2-18a);
(C2.2-18b) is the standard deviation of the fit, which belongs to the second regression. That the weights of
(C2.2-18a) are meant follows from the numbers: with them the printed a₁ and u(a₁) of H1.4 and H2.4 are reproduced to
0.1 % (library projects `cg18-h1-*-weighing-result` and `cg18-h2-*-weighing-result`), and all six examples state
that the chi-squared condition was met, so that no second regression was made. No result is affected. Found on
2026-12-22 when the examples were read again for D159. There are now 102 findings (F1 to F103 without the withdrawn
F92); class b alone has 24.

The texts of this repository had taken the reference over from the examples. It is now (C2.2-18a) in the generator
`tools/generators/cg18inuse.py`, in the six projects that it writes, in the rules of the origins
(`tools/research/target-origins-rules.tsv`), in `tools/research/derived_values.py` and in the docstring of
`h34_error_function.py`. The six projects also name the finding that their recomputed values belong to (F76 for
H1.4/B, F75 for H2.4/A, F98 for H3.4/A and H3.4/B; the statement of the reference values said "F75/F76" for all
four), and their Turkish method texts name the instrument and the budget in Turkish. Earlier entries of this log
keep "(C2.2-18b)" as written.

*Records changed with this entry.* `class-c-impact.tsv` (F98: status and note), `finding-classes.tsv` (F98; F103),
`c1-standalone.tsv` (fourteen rows), `recomputation-record.md` (the derivation of F98), `errata-check.md`,
`article-numbers.md` and `.json`, `findings-index.md`, `target-origins.md` and `.tsv`, `status.md`, the two README
files of the research records and tools, the release note of version 0.1.7; the six library projects named above
(texts only: no input, reference value, tolerance or seed), the bundle of the application and the two catalogues of
the guide. No file of the engine, of the command line or of the application's code is changed: the differences from
commit b694ca0 under `core/src`, `project/src`, `cli/src`, `ffi/src` and `app/lib` are empty, so the results of the
verification of D157 stand.

*Checks after the change* (binary of commit b694ca0): `kapsam check library` 284 passed, 1839 of 1839 reference
values compared; `target_origins.py --check` 1839 rows with the origins 1454, 330, 30, 18 and 7 as before;
`derived_values.py --check` 98 values, none outside its tolerance; `validation_verdicts.py --check` 15, 58 and 40 as
before; `c1_standalone.py` and `h34_error_function.py --check` exit 0 with warnings as errors; `cargo fmt --check`
gives no message and `cargo test` passes its 413 tests; `flutter analyze` gives no message and the 41 tests of the
application pass.

*Addendum to D158: the packaging workflow.* For the commit of the main branch that carries D153 to D158 (01fb998)
all five jobs of the packaging workflow passed: Windows, Linux, Android, macOS and iOS. The 41 tests of the
application passed on Windows and on macOS, the first runs on those systems of the test changed with D158. The two
jobs that no hosted machine had taken for the earlier commits ran here.

*Addendum to D159: the form of the row of F98.* In `class-c-impact.tsv` the row of F98 now gives the unit 10⁻⁴ with
the quantity, and the printed and recomputed a₁ and u(a₁) as 4.280; 1.485 and 4.287; 1.508, the form of the row of
F75. No value changed, and no other record changed with it.

## 2026-12-22 (session 27, continued) — Release v0.1.7; the author among the authors of five source documents

**D160. Release v0.1.7 (2026-12-22).** Tag `v0.1.7` on commit 4860165 of the main branch (the merge that carries
D159), archived by Zenodo as 10.5281/zenodo.25524179 (all versions: 10.5281/zenodo.24118311). The archive was
downloaded and compared with the commit: 985 files, no difference (MD5 of the archive
`3869819b51a61e40bcceb8598101d993`, as Zenodo states it); its files state version 0.1.7. `CITATION.cff` and the
README cite it. The release was published on 2026-12-22 at 11:25 UTC, which is 14:25 in Türkiye; Zenodo gives
2026-12-22 as the date of publication, the date that `CITATION.cff` of the tag states. The text of the release is
`docs/release/v0.1.7.md` of the tag.

The integration server ran on the tag as it had on the same commit of the main branch: 413 tests of the Rust code
(one ignored), 41 tests of the application, line coverage 95.2 % of the engine and 87.3 % of all Rust code (rustc
1.100.1), 187 workbooks with no value outside a tolerance.

The release has the packages for Windows, Linux, Android, macOS and iOS that the workflow `Package` built from the
tag; the SHA-256 and the size of each downloaded file are those GitHub states for it. They were read without being
run:

- each states version 0.1.7, build 8 (version resource of the Windows executable, `version.json` of the Linux
  bundle, manifest of the Android package, `Info.plist` of the macOS and iOS applications);
- the engine in each carries the version 0.1.7 and the commit of the tag, and has its five entry points;
- the 27 files that the application carries with it (the library, the guide, the logo) are in each those of the
  tag, in the Windows package with the line ends of Windows; the library is 284 projects, each equal to its file
  in `library/`;
- the Android package has the engine for arm64, armv7 and x86-64 and Android 7.0 (API level 24) as its lowest
  version; the macOS application is built for both processor types (macOS 12 or later); the iOS build is for
  iPhone and iPad from iOS 15 and is not signed.

One engine was also run, a step that the release of D148 did not have. The engine of the Linux package evaluated
the 284 projects of the library that the package carries, and so did an engine built from the tag on another
machine with another compiler (rustc 1.97.0; the package states rustc 1.100.1). The replies of the two engines —
the results, the reported statements, the warnings and the Markdown report of every project — have the same
structure and the same texts but for the name of the compiler, and their 81 665 numbers are equal; 120 of the
projects have results of the Monte Carlo method among them. The command-line program built from the tag compared
1839 of 1839 reference values in the library taken out of the package. The engines of the other four packages
could not be run on the machine at hand and were read only.

The Android package of the release is again signed with the debug key of its build (SHA-256 of the certificate
`8e4dbc86bc2e581904250c32866ba7c79e74ddca2f3187060b5998d369082001`; the certificate names "Android Debug"; that of
v0.1.6 was another, D148): the repository holds no release key (D124). The package does not install over v0.1.6 or
an earlier version, and the first version signed with the release key will not install over it either; the text of
the release says how saved projects are taken out first. `docs/android-signing.md` named v0.1.6 as the last version
whose packages do not install over one another; it names v0.1.7 now.

*The author and five source documents.* The author of this software is among the authors of five of the seven BIPM
reports on internal standards for qNMR that were read for D69: ISRD-01, -02, -03, -06 and -07, as their title pages
state; not of ISRD-08 and ISRD-09. The records had not said so. In the text copies of the documents held for this
work the name of the author occurs in these five source documents only. Two parts of the record are concerned.

- *Finding F97.* The eight ¹H budget tables in which the printed component of the integral ratio exceeds the
  product of the printed sensitivity coefficient and standard uncertainty by more than 3 % (D69, item 1, with the
  count of D134) are all in these five reports, and so is the combined uncertainty of Table 6 of ISRD-01, which
  does not follow from its inputs (class c2). F97 is to that extent a finding on documents of the author's own; its
  classes and its numbers do not change.
- *The origin of the reference values.* Of the 1454 reference values with the origin "printed in the source"
  (`target-origins.tsv`), 17, in eight projects, are printed in four of these reports: ISRD-01 4, ISRD-02 4,
  ISRD-06 5 and ISRD-07 4 (no project is built from ISRD-03). These values are external to the program but not to
  its author: an agreement with them shows that the program reproduces the printed budget, not that a second party
  arrived at the number. The class and the counts of `target-origins.md` stay as they are; the qualification is
  this entry.

`docs/research/status.md` records the release. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-23 (session 28) — F28: a later article by the authors of the note prints the recomputed value

**D161. The value that follows from the equation of NIST TN 1900 E4 was printed by the authors of the note in
2017; the errata record is completed (2026-12-23).** A. Possolo and H. K. Iyer, "Invited Article: Concepts and
tools for the evaluation of measurement uncertainty", *Rev. Sci. Instrum.* 88, 011301 (2017),
doi:10.1063/1.4974274 (published online on 31 January 2017), repeats the airspeed example of TN 1900 E4. Two parts
were read on 2026-12-23: Sec. VI A 2 (pp. 011301-12 and -13), which has the description of the Pitot tube and the
measurement equation of E4, v = √(2ΔR_sT/p), and Sec. VII A 6 (p. 011301-24), which has the numbers.

| | TN 1900 E4 (2015) | Possolo and Iyer (2017), Sec. VII A 6 | program v0.1.7, project `nist-tn1900-e4-pitot-tube` |
|---|---|---|---|
| Δ, p, T | 1.993 kPa, 101.4 kPa, 292.8 K | the same | the same |
| U95(Δ), U95(p), U95(T) | 0.025 kPa, 2.1 kPa, 0.11 K | 0.025 kPa, 2.1 kPa, 0.22 K | those of the note |
| v | 40.64 m/s | 57.48 m/s | 57.480 m/s |
| u(v) | 0.25 m/s | 0.35 m/s | 0.348 m/s |
| v ± 2u(v) | 40.15 to 41.14 m/s | 56.78 to 58.18 m/s | 56.78 to 58.18 m/s |
| Monte Carlo, 2.5th and 97.5th percentiles, 10⁶ trials | 40.17 to 41.13 m/s | 56.81 to 58.17 m/s | 56.81 to 58.17 m/s |

The four results of the later article are those of the note multiplied by √2, at the printed digits, and they
are the values recorded for F28. Both texts take the standard uncertainties as one half of the expanded ones. For
the temperature the later article states U95(T) = 0.22 K where the note states 0.11 K; with u(T) = 0.11 K instead
of 0.055 K the program gives u(v) = 0.34811 m/s instead of 0.34798 m/s and the same two intervals at the printed
digits, so this difference does not concern F28.

The later article does not mention the values printed in the note; it cites the note for other examples. The note
has one edition and no erratum (`errata-check.md`) and prints 40.64 m/s. F28 therefore stays as it is: class c1, a
printed result that does not follow from the stated equation and inputs. What changes is the record of what was
known: the value that follows from the equation was in print four years before the report of Delker (2021), and
by the authors of the note themselves.

*How it came to notice, and the limit of the errata record.* The check of D112 looked for errata, corrigenda,
amendments and later editions listed by the issuing bodies. It did not search later publications of the authors of
the documents, and it did not find this article. The article came to notice on 2026-12-23 through a reply to note 1
of D149; the reply itself is entered in this log only with the consent of its sender. Later publications of the
authors of the other documents have not been searched; `errata-check.md` says so under "Not checked".

*F29.* The later article has no example of the falling-ball viscometer (E3 of the note). Nothing changes for F29.

Records changed: `errata-check.md` (the row of TN 1900, a paragraph on what was known, the list of what was not
checked), `class-c-impact.tsv` (the note of F28), `recomputation-record.md` (F28) and `literature-review.md`. The
project and its reference values are unchanged. `docs/research/findings-index.md` is written again with this entry.

**D162. D161 names the authors of the later article wrongly; the wording is corrected (2026-12-23).** NIST TN 1900
has one author. The article of D161 has two: the author of the note and a second author. The heading of D161, its
title and the last sentence of its paragraph on what was known say "the authors of the note"; they are to be read
as "the author of the note, with a co-author". The same wording stood in three places of the records written with
D161 and is corrected there: the note of F28 in `class-c-impact.tsv`, the paragraph added to `errata-check.md` and
the paragraph of F28 in `recomputation-record.md`. The row of TN 1900 in `errata-check.md` and the row of the
article in `literature-review.md` already had it right. Nothing else of D161 changes: the numbers of the table,
the class of F28 and the limit of the errata record stand. The error was found on the day of D161, on reading the
title pages of the two texts again, before any other text used the entry.

## 2026-12-30 (session 29) — The first reply to the notes of D149: the author of NIST TN 1900

**D163. The author of NIST TN 1900 replied to note 1 of D149 that both examples should be corrected in a future
edition of the note; the reply is entered with the consent of its sender (2026-12-30).** Note 1 of D149 reported
F28 (Example E4, the Pitot tube) and F29 (Example E3, the falling-ball viscometer) to the author of the note on
2026-12-21. The reply came by e-mail and was with the author of the program on 2026-12-23, the day of D161; the
date of the e-mail itself was not recorded. D161 said that the reply would be entered in this log only with the
consent of its sender. The sender has given it, as the author of the program reported on 2026-12-30. The reply is
summarised here, not quoted:

- Both examples should be corrected in a future edition of NIST Technical Note 1900.
- For Example E4 the reply points to a later article in which the example appears with the value that follows
  from the equation. This is the article of D161 (Possolo and Iyer 2017). What was read there is in D161:
  Sec. VII A 6 gives v = 57.48 m/s and u(v) = 0.35 m/s, where the note prints 40.64 m/s and 0.25 m/s.

*What the reply changes.* Nothing in the classes or in the counts. D149 set the rule that a reply does not change
the class of a finding, and the rule is applied here: F28 and F29 stay settled findings of class c1. The record
of how each was checked also stays. F28 was reported earlier by another author (Delker 2021) and, as D161 found,
the value that follows from the equation is in print in the later article. F29 has been recomputed by the author
of the program only. That the author of a document states that an example should be corrected is neither a
recomputation by a second person nor a published erratum; it is recorded as what D149 says a reply adds, namely
what the issuing side states or plans. `errata-check.md` therefore keeps "No erratum" for the note and has the
reply as an added paragraph. The counts are as before: 102 findings, 14 settled findings of class c1, 4 of them
above 0.1 U.

*The other notes.* This is the first reply entered in this log. Replies to notes 2 to 7 of D149 are entered in the
same way, each with the consent of its sender.

Records changed: `errata-check.md` (a paragraph on the reply) and `status.md`. In `literature-review.md` two rows
are brought up to date with this entry: the older row of the article of D161 now says that the article was read
in part, and the row of GUM Workbench states what the documentation of version 2.4 says about the Monte Carlo
method (documentation read on 2026-12-17). `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — The lint step of the job `test` with rustc 1.101.0

**D164. With rustc 1.101.0 the lint step of the job `test` names two lines of `core/`; the source of the program
stays as released, and this one lint is set aside in the job until the next version (2026-12-30).** The job
`test` runs `cargo fmt --check`, `cargo clippy --all-targets -- -D warnings` and `cargo test` with the stable
compiler of the day (D146). On the push of D163 the runners had rustc 1.101.0 for the first time; the runs of
2026-12-23 had rustc 1.100.1. The lint step failed, before the tests ran: clippy 0.1.101 reports
`unnecessary_lazy_evaluations` at `core/src/consensus.rs:157` and `core/src/pt.rs:510`, where a closure is given
to `bool::then` and `then_some` with the value would do. This is a lint of style. Both expressions are arithmetic
on floating-point numbers without side effects, and the two forms return the same value.

The failure does not come from the commit of D163, which changes records only. Repeated on the development machine
with the unchanged tree: with rustc 1.100.1 `cargo fmt --check` and the lint step pass; with rustc 1.101.0 the lint
step reports these two places, and no other in any crate or test target.

*Decision.* The two lines are not changed now. The source of the program on this branch is identical to the
release v0.1.7 (`git diff v0.1.7` is empty for `core/`, `project/`, `cli/`, `ffi/`, `app/` and the two Cargo
files), and it stays so until the next version is prepared. The job sets this one lint aside
(`-A clippy::unnecessary_lazy_evaluations`); every other lint still fails the job, and the formatting check and
the tests run as before with the compiler of the day. With the next version of the program the two lines are
changed to `then_some` and the exception is removed from the job. The packaging workflow is not changed.

*Checked with rustc 1.101.0.* On the development machine: `cargo fmt --check` passes, the lint step with the
exception passes, and `cargo test --no-fail-fast` gives 413 tests passed, none failed and one ignored
(`analytical_suite_full`, as marked), the same totals as the run of the job on 2026-12-23 with rustc 1.100.1. On
the runners, the other six jobs of the push of D163 passed with rustc 1.101.0 where they use the compiler: among
them `records`, in which the program built with this compiler compares the 1839 reference values, and `coverage`,
which printed 95.2 % of the lines of `core/` and 87.3 % of all Rust code, the figures of the record written with
rustc 1.100.1.

Records changed: `.github/workflows/ci.yml` (the lint step, with a comment) and `status.md` (the two lines are in
the list of what is deferred in the program). `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — A reply to note 7 of D149 (EURAMET), recorded as received

**D165. EURAMET replied to note 7 of D149; the reply is recorded as received, and its content is not entered
(2026-12-30; decision of the author).** Note 7 of D149 reported F75 to EURAMET TC-M on 2026-12-21 and put two
questions, on F76 and on F98; F98 was settled the next day (D159). A reply from the committee was with the author
of the program on 2026-12-30; the date of the e-mail itself was not recorded. D161 and D163 say that a reply is
entered in this log only with the consent of its sender. For this reply the consent has not been asked, by decision
of the author, and its content is therefore not entered: this entry records that the reply was received and from
whom.

*What it changes.* Nothing in the classes or in the counts, by the rule of D149. F75 and F98 stay settled findings
of class c1, both recomputed by the author alone (D159), and F76 stays open. The counts are as before: 102
findings, 14 settled findings of class c1, 4 of them above 0.1 U.

*State of the notes.* Two replies to the seven notes of D149 are recorded so far: to note 1 (D163) and to note 7
(this entry).

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — An addition to note 7 of D149 was sent to EURAMET

**D166. An addition to note 7 of D149 was sent to EURAMET on 2026-12-30; it corrects one sentence of the note and
adds F103 (decision of the author of 2026-12-22).** D159 found that one sentence of note 7 was not exact, and
recorded that nothing further had been sent. The author sent an addition of one page on 2026-12-30, after the reply
of D165 had been received. It has two items:

1. *Correction to item 3 of the note (H3.4).* The note says that with the recomputed a₁ and u(a₁) "U_gl(W) and
   R_min do not change". This holds for U_gl(W) at its printed digits, not for the minimum weight. In H3.4/B the
   minimum weight is 1 123.7 kg, and 2 542.9 kg with a safety factor of 2, where the guide prints 1 123 kg and
   2 542 kg. In H3.4/A it is 6 951.2 kg with a safety factor of 2, where the guide prints 6 950 kg (between
   6 950.9 kg and 6 951.5 kg for every rounding of the printed u(E_j)); without a safety factor it is 2 169 kg, as
   printed. With the printed a₁ and u(a₁) the four printed minimum weights are reproduced. The addition leaves the
   question of the note, how the printed a₁ and u(a₁) were obtained, as it was put; it does not say that F98 has
   been settled since (D159).
2. *The equation cited for the weights of the fit (F103).* The six examples H1.4/A to H3.4/B cite equation
   (C2.2-18b) for the weights of the fit; in Appendix C2.2.2.2 the weights p_j = 1/u²(E_j) are equation (C2.2-18a).
   No result is affected.

The addition names the two scripts, `tools/research/c1_standalone.py` and
`tools/research/cg18/h34_error_function.py`. On the day it was sent its numbers were compared with the output of
`c1_standalone.py`: all agree. The observation of D159 on the term of creep and hysteresis is not in the addition;
D159 calls it an observation and not an explanation.

The addition changes no class and no count. It reports no further finding that concerns a final printed result:
F98 was put to EURAMET in note 7 with the printed and the recomputed values, and F103 is of class b.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — A reply to note 2 of D149 (JCGM Working Group 1), recorded as received

**D167. JCGM Working Group 1 replied to note 2 of D149; the reply is recorded as received (2026-12-30).** Note 2 of
D149 reported F77, F78 and F82 to JCGM Working Group 1 on 2026-12-21, through the Executive Secretary of the JCGM
at the BIPM, and put one question, on F85. A reply from the working group was with the author of the program on
2026-12-30; the date of the e-mail itself was not recorded. A reply is entered in this log only with the consent
of its sender (D161, D163). The sender of this reply has not given it so far, and its content is not entered: this
entry records that the reply was received and from whom.

*What it changes.* Nothing in the classes or in the counts, by the rule of D149. F77, F78 and F82 stay settled
findings of class c1, each also recomputed by a second person, and F85 stays open. The counts are as before: 102
findings, 14 settled findings of class c1, 4 of them above 0.1 U.

*State of the notes.* Three replies to the seven notes of D149 are recorded so far: to note 1 (D163), to note 7
(D165) and to note 2 (this entry).

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — The smaller observations on JCGM GUM-5:2026 read again in the document

**D168. The entries on JCGM GUM-5:2026 that are not in note 2 of D149 (F78, F80 to F85) were compared again with
the text of the document and recomputed; two values of earlier entries are corrected, and F78, F82 and F85 are
extended (2026-12-30).** Note 2 of D149 offered JCGM Working Group 1 a list of the smaller observations on the
examples. For that list every point was read again in its clause, table or figure of the document, and the
calculations were repeated. `tools/research/gum5/smaller_observations.py` is new and prints the values of this
entry; the other scripts of that folder were run again and give the values of their entries.

*Two corrections of earlier entries.*

- *F80, point 2 (Example 10, 10.6.3.4).* The entry says that a global producer's risk of 0.1 % needs
  A_U ≈ 0.223 mg/m³. With the joint PDF as printed, the producer's risk is 0.115 % at A_U = 0.22 mg/m³, as the
  entry has it, and falls below 0.1 % at A_U = 0.2211 mg/m³; at 0.223 mg/m³ it is 0.080 %. The point stays one of
  rounding of A_U (class a).
- *F83 (Example 9, 9.5.1.4).* The entry says that the interval is the same at four decimals. With ν_eff = 13.31
  the interval of the weighted least-squares estimate is [1.006 846, 1.010 144], and with the printed ν_eff = 14 it
  is [1.006 854, 1.010 136]. The limits differ by 8 × 10⁻⁶. The lower limit rounds to 1.0068 in the first case and
  to 1.0069, the printed value, in the second, so that the interval is not the same at four decimals. The class
  stays a.

*F78 (Example 1), extended.* 1.10.3.5 lists the five contributions to u(pH_X) of 1.8.1 as 0.0004, 0.0001, 0.0038,
0.0013 and 0.0004. The three potentials together give 0.0006 and the two pH standards 0.0040: the values that the
entry of F78 recomputed for 1.10.2.2 follow from the numbers printed in the document itself. For the data of 1.9.1
the value without the uncertainties of the standards is also 0.0006. 1.10.3.5 refers to "the data in subclause
1.7"; the data are in 1.8.1.

*F82 (Example 4), extended.*

- The printed y_H₂O = 0.379 µmol/mol follows from 1.85 µmol/mol of H₂O in the carbon dioxide gas (0.3786), which
  Table 4.3 prints as 1.9 µmol/mol. The point can therefore be the rounding of a printed input, and not a
  transcription slip as the entry supposed. The document does not print the unrounded value, and the class of the
  point is not changed.
- With u(r̂_j) = 2 mg for the three weighings (D109) the four correlations that differ from the printed matrix
  become −0.502, −0.881, −0.090 and 0.045 for r(Ar, N₂), r(CO₂, N₂), r(CO₂, O₂) and r(Ar, CO₂). Printed: −0.50,
  −0.86, −0.08 and 0.04. With Table 4.2: −0.552, −0.854, −0.103 and 0.051. This weighing uncertainty reproduces
  r(Ar, N₂) but not r(CO₂, N₂), and the cause of the printed matrix stays unknown.

*F85 (Example 11), extended.*

- *Text (class b), two further points.* (a) In 11.3.8 the second form of the expression for χ²_obs has the factor
  1/12 before the sum. With u₀ = 1/(2√3), as the clause gives it, 1/u₀² is 12. (b) 11.6.1 says that the result was
  obtained "employing Monte Carlo as in section 11.4"; the Monte Carlo calculation is in 11.5.4.
- *Information criteria.* The relation between the printed columns of Table 11.1 holds for the fifteen rows:
  RMSR²(m − 2n − 1) + 2(2n + 1) with the printed RMSR and m = 38 is 38.3, 23.1, 25.2, 23.4, 27.0, 29.8, 33.7,
  37.2, 41.0, 44.9, 48.8, 52.5, 56.1, 59.4 and 63.0, against the printed AIC of 38, 23, 25, 23, 27, 30, 33, 37, 41,
  45, 49, 52, 56, 59 and 63. With the formulas as stated (χ²_obs weighted by 12, 2m data, 4n + 2 parameters) the
  smallest AIC is at n = 6 when the curve parameter is normalised with the closing chord, the choice that
  reproduces the printed areas, as the entry has it; it is at n = 4 when the parameter is normalised by t_m as
  11.3.8 writes it. AICc and BIC are smallest at n = 4 in both cases. RMSR by (11.5) is then 2.3, 1.4, 1.4, 1.0,
  1.0 and 0.9 for n = 1 to 6 and between 0.9 and 1.05 up to n = 14.

*Checked and unchanged.* F81 (the mode of τ and expression (12.5)), F84 (Tables 5.1 to 5.3 and 5.4.14), the areas
and the Monte Carlo results of F85 (65.93 ± 1.51, 65.45 ± 1.55 and 65.40 ± 1.57 for n = 5, 6 and 7) and the global
risks of F80 at the three acceptance limits.

*What does not change.* No class and no count. The points added to F78, F82 and F85 belong to findings that exist:
102 findings, 14 settled findings of class c1, 4 of them above 0.1 U.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — Two observations on method (F79, F80) read again and added to the list

**D169. F79 and the first and third points of F80 were read again in the document and, for F79, in the paper it
cites, and were recomputed by a second calculation; by decision of the author they are added to the list that note 2
of D149 offered (2026-12-30).** `tools/research/gum5/method_observations.py` is new and prints the values of this
entry.

- *F79 (Example 2).* Read again: 2.3.4 (page 14), 2.4.1.3 with eq. (2.3) (pages 15 and 16), Table 2.3 and 2.6.2
  (pages 17 and 18) of JCGM GUM-5:2026; Result 1, eq. (26) and Section 4.2.1 of Willink (2007). The values of D150
  are reproduced: ν_eff = 5.20 by G.2b, 4.81 by eq. (2.3) as printed, 3.35 by eq. (26) of the paper for the four
  inputs, and 2.11 by Result 1 followed by eq. (26), with k = 4.10 and U = 0.0083 ng. Two values are added. The
  areas A_E and A_ISE together give 97.4 % of u²(m_E). With ν_eff = 2.11 the interval of the GUF is
  [0.006, 0.022] ng, and the Monte Carlo interval of Table 2.3, [≈ 0, 0.032] ng, is 1.9 times as wide; 2.6.2 gives
  3.2 times for the printed interval [0.009, 0.019] ng.
- *F80, point 1 (Example 10, joint PDF).* Read again: 10.6.2.2, the code of 10.6.3.1 and 10.6.3.2 (pages 69 and
  70). The integral over the measured value of the normal factor with standard deviation 0.07ρ̂ is 1.004 974 for
  every true value ρ, which is the integral 1.005 of the entry and the reason for the constant C of 10.6.3.2. The
  global risks of both forms are reproduced: 0.0020 % and 5.78 %, 0.498 % and 0.909 %, 1.69 % and 0.115 % with
  0.07ρ̂; 0.0103 % and 5.37 %, 0.579 % and 0.739 %, 1.80 % and 0.055 % with 0.07ρ.
- *F80, point 3 (specific risks).* Read again: the last paragraph of 10.6.4 (page 71) and 10.7.2 (page 72). With
  the posterior of 10.6.4.3 the producer's risk at ρ̂ = 0.225 mg/m³ is 11.33 % and the consumer's risk at
  0.190 mg/m³ is 14.26 %; with the normal distribution alone they are 5.62 % and 22.61 %, as the entry has it. Over
  the measured values of Figure 10.3 the two calculations differ by factors between 1.3 (at T_U) and 2.8 (at
  0.24 mg/m³). The entry says that the prior falls by a factor of about 3 over 0.19–0.23 mg/m³; the factor is 2.62.
  4.96 % of the probability of the prior lies above T_U.
- *The list.* The two observations stand in the list under a heading of their own, which says that they are not
  slips: the printed values follow from the printed formula and code, and the observations concern the choice of a
  formula and of a model. The item on F79 also gives the coverage of `tools/research/review/f79_coverage.py` (94 %
  with eq. (2.3) as printed, 93 % with the procedure of the paper, ν_eff computed from each data set) and says that
  neither rule covers better in the example. D150 recorded that F79 was not among the findings of the notes of
  D149; that stays true of the notes. The list had not been sent when this entry was written.
- *What does not change.* The classes of F79 and F80 (m) and every count.

Records changed: `tools/research/README.md` (the row of `gum5/` names the two new scripts), `status.md`.
`docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — The list of further observations on JCGM GUM-5:2026 was sent

**D170. The list that note 2 of D149 offered was sent to JCGM Working Group 1 on 2026-12-30, with the two
observations on method of D169 (2026-12-30).** The author reported the sending on the same day. The list has sixteen
items, ordered by example; each was read again in the document and recomputed before it was sent (D168, D169).

| Items | Example | Finding | Subject |
|---|---|---|---|
| 1, 2 | 1 (pH) | F78, the two points that are not in note 2 | 1.10.3.5 gives the standard uncertainties of 1.8.1 with the estimate printed in 1.9 (7.0109); in 1.10.2.2 the value 0.0040 is the one without the uncertainties of the potentials |
| 3, 4 | 4 (gas mixture) | F82, points 3 and 4 | y_H₂O of Table 4.6 (0.379 against 0.389 µmol/mol); four correlations of 4.3.6.9 |
| 5, 6 | 5 (greenhouse gas inventory) | F84 | E₁ and the total of Table 5.2 against Table 5.1; u_rel(A) in 5.4.14 |
| 7 | 9 (torque) | F83 | ν_eff of the weighted least-squares estimate, 13.3 against 14 |
| 8 | 10 (particulate matter) | F80, point 2 | the acceptance limit for a producer's risk of 0.1 %, 0.221 against 0.22 mg/m³ |
| 9 to 12 | 11 (area of a tumour section) | F85, points 2 to 4 | slips in the text; the factor 1/12 in the expression for χ²_obs; RMSR and the information criteria of Table 11.1; the Monte Carlo results for n = 5 and n = 7 |
| 13, 14 | 12 (homogeneity) | F81 | the mode of τ; expression (12.5) |
| 15 | 2 (benzo[a]pyrene) | F79 | eq. (2.3) against eq. (26) of the paper it cites; the procedure of that paper for the two areas |
| 16 | 10 (particulate matter) | F80, points 1 and 3 | the standard deviation in the joint PDF; the last paragraph of 10.6.4 |

- *Items 1 to 14* stand under the heading of their example. The list says of them that they are slips in the text,
  rounding, and printed values that could not be reproduced but are not the reported result of an example.
- *Items 15 and 16* stand under a heading of their own, "Two observations on method". The list says that they are
  not slips, that the printed values follow from the printed formula and code, and that they concern the choice of a
  formula and of a model.
- *Scripts named in the list*, all on the main branch: `ex4_composition.py`, `ex9_bayes.py`, `ex10_risks.py`,
  `ex11_fourier_area.py` and `ex12_posterior.py` of `tools/research/gum5/`, and `f79_formulas.py` and
  `f79_coverage.py` of `tools/research/review/`. The two scripts of D168 and D169 print the same values and the
  values of the other items.
- *F79 and F80.* D150 recorded that F79 was not among the findings of the notes of D149. That stays true of the
  notes; with this list F79 and the first and third points of F80 have been put to the working group as
  observations on method. Their class stays m.
- *The reply of D167.* The message that carried the list did not ask for consent to enter that reply here; its
  content stays out of this log.
- *What does not change.* No class and no count: 102 findings, 14 settled findings of class c1. The text of the
  list is not changed after its sending.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — A reply to note 4 of D149 (EA), recorded as received

**D171. The Laboratory Committee of EA replied to note 4 of D149; the reply is recorded as received (2026-12-30).**
Note 4 of D149 reported F21 (EA-4/02 M:2022, Example S13) to the Laboratory Committee of EA on 2026-12-21, through
its secretary. A reply written on behalf of the committee was with the author of the program on 2026-12-30; the
date of the e-mail itself was not recorded. A reply is entered in this log only with the consent of its sender
(D161, D163). The sender of this reply has not given it so far, and its content is not entered: this entry records
that the reply was received and from whom.

*What it changes.* Nothing in the classes or in the counts, by the rule of D149. F21 stays a settled finding of
class c1, also recomputed by a second person. The counts are as before: 102 findings, 14 settled findings of class
c1, 4 of them above 0.1 U.

*State of the notes.* Four replies to the seven notes of D149 are recorded so far: to note 1 (D163), to note 7
(D165), to note 2 (D167) and to note 4 (this entry). The first is entered with its content; of the other three the
log records only that they were received.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — A reply to note 3 of D149 (UKAS), recorded as received

**D172. UKAS replied to note 3 of D149; the reply is recorded as received (2026-12-30).** Note 3 of D149 reported
F56, F57 and F58 (M3003 Edition 6, examples K.5, K.3 and K.6) to UKAS on 2026-12-21. A reply was with the author
of the program on 2026-12-30; the date of the e-mail itself was not recorded. A reply is entered in this log only
with the consent of its sender (D161, D163). The content of this reply is not entered here so far: this entry
records that the reply was received and from whom.

*What it changes.* Nothing in the classes or in the counts, by the rule of D149. F56, F57 and F58 stay settled
findings of class c1. The counts are as before: 102 findings, 14 settled findings of class c1, 4 of them above
0.1 U.

*State of the notes.* Five replies to the seven notes of D149 are recorded so far: to note 1 (D163), to note 7
(D165), to note 2 (D167), to note 4 (D171) and to note 3 (this entry). The first is entered with its content; of
the other four the log records only that they were received.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — The entries on UKAS M3003 read again in the document; F59, F60 and F61 corrected

**D173. The entries on UKAS M3003 Edition 6 that are not in note 3 of D149 (F55, F59, F60, F61) were compared again
with the document, and every summary table of Appendix K and of L.3 was recomputed; F59, F60 and F61 are corrected,
F59 becomes class a,b, and F61 is extended (2026-12-30).** Note 3 of D149 offered UKAS a list of the smaller
observations on Appendix K. For that list every point was read again in the document. The points that depend on
a symbol (µ, ±, a superscript) were read on the image of the page, not in the text extracted from the file, in
which the first reading had been made. Every summary table of K.1 to K.11 and of L.3 was recomputed from its
printed columns, in two ways: from the printed limits, divisors and sensitivity coefficients, and from the printed
u_i column. `tools/research/m3003/summary_tables.py` is new and prints the values of this entry (`--check`,
standard library only). Editions 3 (November 2012), 4 (October 2019) and 5 (September 2022) were read in the
copies of D127.

*Three corrections of earlier entries.*

- *F59 (K.7).* The entry says that the printed u_c = 25.9 µV and U = 51.9 µV "follow from the rounded
  sensitivities 38.5 and 26.3" and that the exact ones give 25.84 µV and 51.7 µV. The printed totals follow from
  neither. The u_i column of K.7.20 (24.65, 2.89, 1.00, 1.15, 1.52, 1.60, 0.29 and 6.66 µV) combines to 25.84 µV,
  doubled 51.68 µV. Its rows are computed with the coefficients of K.7.6, 0.026 °C/µV and 0.038 °C/µV
  (0.641/0.026 = 24.65), which the c_i column prints as 38.5 and 26.3 µV/°C; with these printed c_i the values are
  25.87 µV and 51.73 µV. The printed totals are those of Editions 3 and 4. There the table lists c_i = 38.6 and
  26.1 µV/°C and u_i = 24.7, 1.48 and 6.686 µV in the three rows that depend on them, and its rows give 25.93 µV
  and 51.9 µV. Edition 5 changed the two sensitivities and the three rows, and kept the totals. The reported
  ±52 µV follows in every case. The first part of the entry stands: the EMF is corrected by scaling to
  36 229.9 µV (K.7.15), and the sensitivity of the budget gives 36 228.8 µV. The finding therefore has two parts,
  rounding (the rows against the printed c_i, and the EMF) and totals that were not updated with the rows, which
  is class b. **The class of F59 becomes a,b.**
- *F60 (K.8).* The entry says that u_c is 43.0 ppm either way. With the mass term treated as K.8.16 treats it
  (normal, divisor 2: 3.65 ppm) the rows give u_c = 43.01 ppm and U = 86.0 ppm, as printed. With the term treated
  as the sentence of K.8.5.1 says (rectangular: 7.3/√3 = 4.21 ppm) they give 43.06 ppm and 86.1 ppm. The two
  differ in the last digit of the table; the reported ±86 ppm (±170 Pa) is the same. The 7.3 ppm is the sum of
  the four expanded uncertainties (k = 2) of the certificates divided by the total mass, so that the treatment of
  the budget is the one that follows from the derivation; the slip is in the sentence. Editions 3 and 4 do not
  have the sentence; it is in the text since Edition 5, where K.8.5.2 ends with the same words. The class stays b.
- *F61, two points withdrawn and one restated.* The page of C.5 prints the limit of the drift and temperature
  term as "±50 µV", and K.8.17 prints "(34 Pa ± 170 Pa)". The µ and the ± are missing only in the extracted text.
  These two points were not slips of the document and are withdrawn. In L.3.15 the page prints
  Q[a, b] = [a² + a^b]^½, with b as a superscript of the second a, not "a² + ab" as the entry has it; it should
  be [a² + b²]^½, as the entry says. The other four points were read again and stand: the heading of the budget
  of L.3 and the note of Appendix Q on the image of the page, K.4.1 (which also has "measured weight difference
  weight") and K.9.12 in the text.

*F61, extended.* Seen in the same reading; none affects a reported result.

- K.3.9 heads the column of the standard uncertainties "u_i(K_X) / dB". The measurand of K.3 is A_X; K_X is the
  calibration factor of K.2.
- The note in K.11.10 says that U_95 %(ΔT_L) = 0.084 °C is established "in K10.9". It is established in K.11.9;
  K.10.9 is the reported result of the example before it.
- K.11.17 prints u_c(T_g) = 0.086 38 °C and U = 0.172 76 °C. Its rows give 0.086 35 °C and 0.1727 °C, from the
  printed limits and from the printed u_i column alike. The reported ±0.17 °C does not change. The validation
  matrix already has the recomputed 0.086 35 °C in the row of this example.
- Entries that differ in their last digit from the printed limit, divisor and coefficient, with totals that do
  not change at their printed digits: K.2.9 has 0.116 % in two rows for 0.2/√3 = 0.1155 %; K.6.10 has 17.2 nm for
  42/√6 = 17.15 nm; K.9.10 has c_Tm = −0.043 L s⁻¹ K⁻¹ for −Q_s/T_m = −12.53/295.1 = −0.0424 L s⁻¹ K⁻¹.

Two entries of the u_i columns follow from unrounded limits and are not slips: 0.001 35 mm in K.10.8 (the limit
0.002 33 mm of K.10.6, printed as 0.0023) and 0.002 69 °C in K.11.17 (0.004 67 °C of K.11.13, printed as 0.0047).

*What stands.* F55 (K.4.7 gives υ = (m − 1) = 10 for m = 10, and K.4.10 uses 9) and the note on k = 2 after F61
were read again and stand. F56, F57 and F58, the findings of note 3, are not touched by this entry. All other
summary tables reproduce their printed totals at the printed digits: K.1.8, K.2.9, K.3.9, K.4.10, K.6.10, K.7.19,
K.8.16, K.9.6, K.9.7.3, K.9.8.3, K.9.10, K.10.8, K.11.9, the two tables of L.3.12 and the budget at 0.95 V.

*Counts.* 102 findings, as before. By class: a 17 (18 before), a,b 10 (9 before); b 24, c 27, n 17, a,c 1 and
b,c 6 as before. The findings with a class-a component are 28, those with a class-c component 34, the settled
findings of class c1 are 14, as before.

*Not changed with this entry.* The notes of four library projects (`m3003-k7-thermocouple-emf`,
`m3003-k8-pressure-indicator-2mpa`, `m3003-c5-dvm-dominant-rectangular`, `m3003-l3-dmm-1v-range-095v`), the lines
of the example catalogues of the guide that are written from them, and the generator `tools/generators/m3003.py`
repeat the statements corrected above. They are part of version 0.1.7 and are corrected with the next version. No
input, reference value or tolerance of a project depends on them: the checks of the library compare the same
1839 values as before.

Records changed: `finding-classes.tsv` (F59), `article-numbers.md` and `.json`, `findings-index.md`, `status.md`,
the README of the research tools; new: `tools/research/m3003/summary_tables.py`.

**D174. One sentence of D173 on F59 is restated: the printed u_c of K.7.20 follows from the printed c_i, the printed
U does not (2026-12-30).** D173 says that the printed totals of K.7.20 "follow from neither" the u_i column nor the
printed c_i. This holds for U and is too wide for u_c. From the printed limits, divisors and c_i (38.5 and
26.3 µV/°C) u_c is 25.87 µV, which is the printed 25.9 µV at its printed digit; from the printed u_i column it is
25.84 µV. U is 51.73 µV and 51.68 µV, 51.7 µV in both cases, and twice the printed u_c is 51.8 µV; the table prints
51.9 µV. The entry of F59 was therefore right for u_c with the rounded sensitivities, and wrong for U. The printed
pair, 25.9 µV and 51.9 µV, is that of Editions 3 and 4, as D173 says; there both values follow from the rows
(25.93 µV and 51.86 µV).

The class a,b of D173 stands. The reason for b is the one of F48 in D134: a printed value that no rounding path
gives and that is the same in an earlier edition, with the reported result unchanged. The check of
`tools/research/m3003/summary_tables.py` has these values as written here. The counts of D173 are unchanged.

Records changed: none. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — The reply of UKAS to note 3 of D149, entered with its content

**D175. The reply of UKAS to note 3 of D149 is entered with its content: the three points are to be dealt with in
the next edition of M3003 (2026-12-30).** D172 recorded that UKAS had replied to note 3 (F56, F57 and F58; M3003
Edition 6, examples K.5, K.3 and K.6) and left the content out. The reply itself says that it and the corrections
it plans may be mentioned in the article on the program. On that ground the author of the program decided on
2026-12-30 that the reply is entered in this log. It is summarised here, not quoted, and no person is named. It
was written by a member of the staff of UKAS and states what is intended for the next edition.

- All points of the note were considered and are to be dealt with in the next edition of M3003, which is in
  preparation; the reply expects it by the middle of 2027.
- *K.3 (F57).* A typographical error, which came in when the document was set anew. The next edition is to have
  s11b = 0.09 and s21b = 0.031 again. These are the values of Editions 3 and 4 (D127) and of the note.
- *K.5 (F56).* Also a typographical error. The next edition is to print u_c = 0.153 mg and U = 0.306 mg, to state
  the value of the reference weight, 200.0000 g, and to give the error of indication with its sign, −0.1 mg. The
  limit of ±0.05 mg for the rounding at zero stays in the evaluation; that a further digit may be available at
  zero stays as a note. The result stays reported as the error of indication with its uncertainty.
- *K.6 (F58).* No typographical error. The reply agrees that the two terms that depend on temperature are not
  treated as good practice asks, and refers to EA-4/02 and to JCGM 100, H.1.7. It is not decided whether the
  example is taken out of the document or its explanation is replaced by one with a term of higher order, as in
  H.1.7. According to the reply the example has been in the document since Edition 2.
- *Editions.* As far as the sender knows, each edition was published in one version only, so that a copy taken
  from the page of UKAS is the edition. The reply names a place where, it says, Editions 1 and 2 may be obtained.
- The reply asks for the list of smaller observations that note 3 had offered. This is the list of D173; at the
  time of this entry it has not been sent.

*Compared with the records.* What the reply plans for K.3 and K.5 is what the note and the records state: the
values of s11b and s21b of the earlier editions; u_c = 0.153 mg and U = 0.306 mg (`recomputation-record.md`:
0.1528 mg from the stated limits and divisors); −0.1 mg. One statement of the reply differs from the record of
D127. The reply places the change of K.5 in the preparation of Edition 5. In the copy of Edition 4 (October 2019)
read for D127 the limit of the rounding at zero is already ±0.05 mg, with u_c = 0.150 mg and U = 0.300 mg kept,
and clause 1.5.3 of that edition says that K5.4 has been amended; Edition 3 has ±0.005 mg. The three copies were
read again on 2026-12-30, and the record stands as written: the inconsistency of K.5 is first in Edition 4. This
does not touch the finding, which concerns Edition 6. The copies of Editions 4 and 5 come from a third party
(`errata-check.md` has their digests); the reply does not say that these files are the ones UKAS published.

*The place named for earlier editions.* It is a page of britishcalibrationservice.com, a site on the history of
the British Calibration Service, and was opened on 2026-12-30. The page offers two versions of the document. One
is the publication of April 1977 from which M3003 descends (British Calibration Service, 3003, "The expression of
uncertainty in electrical measurements", a scan of 16 pages). It was not read beyond its list of contents, which
has examples of electrical measurements only; K.5 (a weighing machine) and K.6 (a gauge block) are not of that
kind. The other is the edition of November 2012, which is Edition 3 of M3003. Its text is the text of the copy of Edition 3 read for D127: the
text extracted from the two files is identical, byte for byte (82 pages, both produced on 29 October 2012); the
files themselves differ, the copy of D127 having been saved again on 31 October 2012. Edition 3 is thereby read
in two copies from two places. Editions 1 (1997) and 2 (2007) of M3003 are not among the files offered on that
page, so that the sentence of `errata-check.md` stands: they were not found and were not read. That K.6 has been in the
document since Edition 2 is therefore the statement of the reply, not a reading of this work.

*What the reply changes.* Nothing in the classes or in the counts, by the rule of D149. F56, F57 and F58 stay
settled findings of class c1; each was also recomputed by a second person. A statement of what the next edition
is to contain is not a published erratum: the row of M3003 in `errata-check.md` stays "No erratum or later
edition", and the reply is added there as a paragraph. The counts are as after D173: 102 findings, 14 settled
findings of class c1, 4 of them above 0.1 U.

*State of the notes.* Five replies to the seven notes of D149 are recorded. Two are entered with their content,
each on the ground of what its sender allowed: to note 1 (D163) and to note 3 (this entry). Of the other three
the log records only that they were received: to note 7 (D165), to note 2 (D167) and to note 4 (D171).

Records changed: `errata-check.md` (a paragraph on the reply; a second copy of Edition 3 in the table of copies)
and `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — The list of smaller observations on UKAS M3003 was sent

**D176. The list that note 3 of D149 offered, and that the reply of UKAS asked for (D175), was sent to UKAS on
2026-12-30.** The author reported the sending on the same day. The list has thirteen items under three headings.
Each was read again in Edition 6 of the document, and the summary tables were recomputed, before it was sent
(D173, D174). The list is addressed to the sender of the reply.

| Items | Clause of M3003 | Finding | Subject |
|---|---|---|---|
| 1 | K.7.20 | F59 | the expanded uncertainty of the summary table: 51.9 µV printed, 51.7 µV from its rows; the printed pair is that of Editions 3 and 4 |
| 2 | K.11.17 | F61 (D173) | u_c and U of the summary table: 0.086 38 °C and 0.172 76 °C printed, 0.086 35 °C and 0.1727 °C from its rows |
| 3 | K.2.9, K.6.10, K.9.10 | F61 (D173) | last digits of single entries |
| 4 | K.7.15 | F59 | the EMF at 1000 °C: 36 229.9 µV by the ratio of the text, 36 228.8 µV with the sensitivity of the budget |
| 5 | K.8.5.1, K.8.16 | F60 | the uncertainty of the load: rectangular in the text, normal with divisor 2 in the table (43.1 ppm against 43.0 ppm) |
| 6 | K.4.7, K.4.10 | F55 | degrees of freedom of the repeatability: 10 in the text, 9 in the table |
| 7 | K.9.12 | F61 | the standard temperature: 293 K in the result, 293.15 K in the calculation |
| 8 | K.3.9 | F61 (D173) | the heading of the column of standard uncertainties |
| 9 | K.4.1 | F61 | the list of symbols |
| 10 | K.11.10 | F61 (D173) | the cross-reference of the note |
| 11 | L.3.19 | F61 | the heading of the budget |
| 12 | L.3.15 | F61 | the function Q[a, b] as printed |
| 13 | Appendix Q | F61 | the note after Q.1.3 |

- *Headings.* Items 1 to 3 stand under "Totals of the summary tables", items 4 to 7 under "Text and summary
  table", items 8 to 13 under "Symbols, formulae and cross-references". The list says that none of the items
  changes a reported result.
- *What the list names.* The example projects of the library (`library/`, files `m3003-*.json`), in which each
  example can be opened and recomputed. It names no script; `tools/research/m3003/summary_tables.py` prints the
  values of items 1 to 5.
- *What is not in the list.* The two points of F61 withdrawn in D173, and differences of spelling and of the
  numbering of clauses, which are too small for a list.
- *What does not change.* No class and no count: 102 findings, 14 settled findings of class c1. The text of the
  list is not changed after its sending.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — A message on note 6 of D149 (ISO/TC 158), recorded as received

**D177. A message of the secretariat of ISO/TC 158 on note 6 of D149 was received; it is not an answer to the
note and is recorded as received (2026-12-30).** Note 6 of D149 reported F42 (ISO 6143:2025, Annex B, Example 3)
to the secretariat of ISO/TC 158 on 2026-12-21. On 2026-12-30 the author of the program had a message of the
secretariat that concerns the note; the date of the e-mail itself was not recorded. The message is not addressed
to the author and gives no answer to the note. It shows that the note has been received by the secretariat. A
reply is entered in this log only with the consent of its sender (D161, D163). No consent was asked or given for
this message, and its content is not entered: this entry records that it was received and from whom.

*How it is counted.* Not among the replies to the notes. These remain five, as in D175: to notes 1 and 3, entered
with their content (D163, D175), and to notes 7, 2 and 4, of which the log records only that they were received
(D165, D167, D171). On note 5 (ISO/TC 69/SC 6) nothing has been received.

*What it changes.* Nothing in the classes or in the counts. F42 stays a settled finding of class c1, also
recomputed by a second person. The counts are as before: 102 findings, 14 settled findings of class c1, 4 of them
above 0.1 U.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — An acknowledgement of note 5 of D149 (ISO/TC 69/SC 6), recorded as received

**D178. The secretariat of ISO/TC 69/SC 6 acknowledged note 5 of D149; the message is not an answer to the note
and is recorded as received (2026-12-30).** Note 5 of D149 reported F101 (ISO 5725-3:2023, Tables J.2 and J.5) and
F39 (ISO 21748:2017, C.3) to the secretariat of ISO/TC 69/SC 6 on 2026-12-21. On 2026-12-30 the author of the
program had a message of the secretariat, addressed to the author, that acknowledges the note; the date of the
e-mail itself was not recorded. It gives no answer to the note. A reply is entered in this log only with the
consent of its sender (D161, D163). No consent was asked or given for this message, and its content is not
entered: this entry records that it was received and from whom.

*How it is counted.* As the message of D177: not among the replies to the notes. These remain five: to notes 1
and 3, entered with their content (D163, D175), and to notes 7, 2 and 4, of which the log records only that they
were received (D165, D167, D171). With this entry something has been received on each of the seven notes of D149:
the five replies and, from the secretariats of the two ISO committees, two messages that show that the notes were
received (D177 and this entry). The sentence of D177 that nothing had been received on note 5 was true when it
was written.

*What it changes.* Nothing in the classes or in the counts. F39 and F101 stay settled findings of class c1, both
also recomputed by a second person. The counts are as before: 102 findings, 14 settled findings of class c1, 4 of
them above 0.1 U.

Records changed: `status.md`. `docs/research/findings-index.md` is written again with this entry.

## 2026-12-30 (session 29, continued) — Three findings classed c; what the 227 rows of the matrix are; records corrected

**D179. F36, F45 and F46 are class c by the definitions of the classes; the count 227 is a count of rows of the
verification matrix; a sentence of D178 is corrected (2026-12-30).** The records were read again, entry by entry,
against the text of the article in its final form. Four points were found; none concerns the program.

*1. Three findings of class b do not meet the definition of class b.* Class b is a misprint or a slip of
transcription that is identified and has no effect on the result (D12, D73). An inconsistency between the data of
an example and a result that it prints is class c; it is open as long as its cause is not known, and it is a
difference of method where the printed result follows from a formula of the document that is not the one its
text states (D84, D112, D134). D134 compared the classes with these definitions and did not take up these three
findings, whose headings carry "class b" from the sessions in which they were written, two of them with the
words "to clarify" and "to verify".

| F | was | is | reason |
|---|---|---|---|
| F36 | b | c (c1, open) | ISO 13528:2022, E.4: Table E.6 gives the flag "a" to the reported uncertainties of laboratories L05 and L09; with the limit of 9.8.3, u_min = u(x_pt) = 0.0041 mg/kg, both would have the flag "b". No misprint is identified, and it is not known which limits the table uses. A flag is a stated decision and so a final result in the sense of D134. The scores of Table E.7 are reproduced. Open until the limits are known |
| F45 | b | c (m) | JCGM 106:2012, 9.5.4: the text and the integrand of R_C give the acceptance interval as 0 ≤ Y_m ≤ A; Formula (24) for R_P has no lower acceptance limit. The printed R_P, "about 7.5 %" for r = 0.65, follows from the formula as printed (7.47 %); with the interval of the text R_P = 8.85 %. Both values were computed again on this date by numerical integration outside the program (SciPy) at r = 0.65; the values of the entry F45, 7.55 % and 8.94 %, are those at r = 0.656. As for F72 in D134: the printed result follows from the formula that the document prints, so it is not c1; the formula is not the one that the stated interval gives, so it is a difference of method. R_C, r ≈ 0.65 and A ≈ 1.7 µm are the same either way |
| F46 | b | c (c1, open) | Mateos et al. (2020), Tables 2 and 3: the relative uncertainty of Interval II follows from the listed components in two of the eight cases, and the printed U′ of naphthalene, 9.9 %, lies outside the range that the printed components allow (9.99 % to 10.16 %). No cause is identified; the values have not been compared with the electronic supplement of that article. Open until they are. No library project is made from that article, which is not one of the 36 primary sources |

*Counts after the change.* By class: a 17, a,b 10, a,c 1, b 21 (was 24), b,c 6, c 30 (was 27), n 17; 102 findings
as before. Rounding or misprints only (a, b and a,b): 48 (was 51). Findings with a class-c component: 37 (was 34),
of which 31 are settled (was 30: 14 c1, 9 c2, 7 differences of method, 1 erratum) and 6 open (was 4: F36, F46, F76,
F85, F90 of kind c1 and F63 of kind m). By the kind of confirmation: by the author alone 16 (F45 added), also by a
second person or another author 12, corrected by an erratum in whole or in part 3, open 6. The fourteen settled
findings of class c1, their indicators and the four above 0.1 U are not changed, and no reference value,
tolerance or test is changed: the library project of JCGM 106 9.5.4 already compares with the values of
Formula (24) and states the point in its note, and the flags of F36 and the tables of F46 are not compared by
any project.

*Errata of the three documents.* Read on 2026-12-30: the BIPM page of the JCGM publications lists JCGM 106:2012
with no erratum, corrected version or later edition; the Crossref record of the article of Mateos et al. names no
correction. The ISO page of ISO 13528:2022 could not be read on that date (the server refused the request); no
check is recorded for that standard (`errata-check.md`).

*2. What the count 227 is.* `article_stats.py` counts the rows of the verification matrix that carry the mark ✅.
They are 227 of the 231 rows of the tables that have a status column. The four rows without the mark are EU-A2c
(not tested, F10), M3003-K5 (the printed result is not reproduced, F56), GUM5-11 (computed by a script only, F85)
and UFS-A1R (the method is not published, F63). The rows are worked examples, variants of one example and printed
tables of factors and critical values; the rows marked "core" and those of Magnusson and Ellison (2008) are tests
of the engine without a library project, and the rows of Magnusson and Ellison and the constructed case TUR-GB
are not from the 36 primary sources of the library. Where the status of a row names a finding, the value compared may be
the recomputed one and not the printed one (TN-E4 with F28): the mark says that the test passes against the
reference value whose origin is recorded in `target-origins.tsv`, not that every printed value of the example is
reproduced. The count is therefore not a number of worked examples of the 36 sources. The row of
`article-numbers.md` that was labelled "Worked examples reproduced" is now "Rows of the verification matrix marked
as reproduced", with the total 231 beside it, `article-numbers.json` has the total and the four rows, and the
matrix says in its introduction what its rows are. The article gives the 284 projects and the 1839 compared
values as its counts and describes the matrix in these words.

*3. A sentence of D178 corrected.* D178 says of F39 and F101 that both were "also recomputed by a second person".
That holds for F39. For F101 the entry of the second person is the statement that the result table cannot be
reproduced from the data table, not a recomputed number, and F101 is counted among the findings recomputed by
the author alone (D135; `class-c-impact.tsv`, status "confirmed"). D178 changed no class or count, and this
correction changes none.

*4. Records corrected.* `recomputation-record.md`: for F58, why the finding is not a difference of method (K.6.4
explains the budget in words and states no second model equation; the recomputation follows the equation of
K.6.1); for F98, that the errors E_j are taken as printed when the uncertainties are varied within their last
digit; for F101, the sentence of point 3; for F56, that the budget prints U = 0.300 mg and the reported result
± 0.30 mg. `errata-check.md`: F98 is added to the list of the findings not found as known (it was settled on
2026-12-22, D159, after the list was written), and the paragraph on the three documents above is added.
`robustness.md`: the Monte Carlo standard uncertainty of TN 1900 E11 is named with that of E13 among the
withdrawn reference values, as `heavy-tail-targets.md` lists it.

*For the next version of the program.* The program, its library and its guide are those of version 0.1.7 and are
not changed here. To be changed with the next version: the sentence of the guide that the program "is validated
against 284 published examples" (chapter 12; the 284 are project files, three of them constructed, and the word
of these records is "verified", VIM 2.44); the status cells of the matrix rows EA-S13, which names F18 and not
F21, and ISO5725-3-J.2, which does not name F101; and the points of D164 and D173.

Records changed: `finding-classes.tsv`, `class-c-impact.tsv`, `recomputation-record.md`, `errata-check.md`,
`robustness.md`, `validation-matrix.md`, `status.md`, `tools/research/article_stats.py`; written again by their scripts:
`article-numbers.md`, `article-numbers.json`, `article-tables.md`, `findings-index.md`.

Checked: `article_stats.py` (the counts above; the register against this log; the two indicator tables),
`findings_index.py`, `article_figures.py` (the tables), and the four checks of the job `records`
(`heavy_tail_targets.py --check --no-seeds`, `target_origins.py --check`: 1839 values, `derived_values.py --check`:
98 values, `validation_verdicts.py --check`). `c1_recheck.py`, which writes the form of D108 and is not run by the
job, has stopped at its count of thirteen settled findings since D159 (there are fourteen); it is left as it is,
the form being a dated record. No code of the program, reference value, tolerance or test is changed.

## 2026-12-30 (session 29, continued) — Two records worded as the evidence supports

**D180. The comparison with Suncal no longer says that the other project types "have no counterpart in Suncal",
and the standalone table gives the narrower range of the indicator of F82 (2026-12-30).** Two statements of the
records said more, or less, than the records themselves support.

*1. `benchmark-suncal.md`.* Its first paragraph said that the project types that are not compared (top-down
evaluation, proficiency testing, precision experiments, control charts, sampling, consensus values, error
functions of weighing instruments) "have no counterpart in Suncal". The literature record of this work
(`literature-review.md`) notes for Suncal a one-way analysis of variance that gives s_r and s_R, and the
documentation of Suncal was not searched for control charts, sampling or the error of
indication of weighing instruments. The sentence now says only that these project types are not compared. The
reason given for the one skipped project of a compared type ("multicomponent conformity (no counterpart in
Suncal)") is a statement about one function and stays. No number of the comparison changes: 164 projects.

*2. `c1-standalone.tsv`, F82.* The column of the basis said "printed to one digit: 0.12 to 0.28 for a printed
value in [4.5, 5.5)". `recomputation-record.md` gives the narrower range since D162: the example also prints the
relative uncertainty, 0.003 %, of y_CO₂ = 200 345 µmol/mol, which restricts the value behind the printed 5 to
between 5.0 and 5.5 µmol/mol, so that the relative change lies between 0.21 and 0.28 (5.009: 0.209; 5.5: 0.280).
`c1_standalone.py` now writes this basis. The indicator itself, 0.21 from the printed 5 and the recomputed 3.96,
and the value at the printed digits, 0.20, are unchanged, and so are the four findings above 0.1.

Neither change touches a class, a count, a reference value or a result of the program.

Records changed: `benchmark-suncal.md`, `tools/research/c1_standalone.py`; written again by its script:
`c1-standalone.tsv`. `docs/research/findings-index.md` is written again with this entry.

Checked: `c1_standalone.py` (run with warnings as errors; fourteen findings, four above 0.1 without rounding and
five at the printed digits, as before) and `cg18/h34_error_function.py --check`.
