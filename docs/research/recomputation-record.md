# S8. Recomputation record of the c1 findings

This supplement gives, for every finding that was classed c1 at some stage, the value printed in the document, the
value computed by the program and the value of the recomputation by a person who had not seen the code (Table S8.1),
and, for every settled c1 finding, the inputs from the document, the expression used and the result (Section 3). The
complete derivations, with the history of each finding, are in the research log of the repository
(`docs/research/research-log.md`; findings F…, decisions D106–D112, D127, D132–D136, D156, D159).

Three of the settled c1 findings were classed c1 after the recomputation described in Section 1, so they are not
in Tables S8.1 and S8.2: F29 and F75 on 2026-12-20, when every record was examined again against the definition of
a final result (research log D134), and F98 on 2026-12-22, after its recomputation had shown that the fit of the
example leaves no input open (D156, D159). Section 3 gives their derivations, and the script named under
Table S8.1 recomputes them with the others.

## 1. How the recomputation was made

The recomputer is a metrologist of the same institute as the author, not an author of the paper, who had not seen the
program's code or its results. For each finding, a form gave the document, the example, the printed quantity and the
point at which to start (Table S8.2); the start was always the data of the example, not a total or table printed after
them, because a recomputation that starts from a printed total reproduces it by construction. The program's values
were in a separate key, opened after the form had been filled in. The recomputer worked from the documents alone,
with hand calculation, Python (NumPy, SciPy) and Monte Carlo simulation up to 10⁷ trials, and wrote every
intermediate step on the form. An AI assistant of the Claude family (Anthropic), the family of the assistant with which
the program was written, was used in this work; the form does not record which steps it performed. The author checked
every written step against the document before comparing the result with the program (research log D108, D109).

The recomputation is therefore independent of the program's code and of its author, but not of the assistant. For
this reason Section 3 gives each settled c1 finding as a few lines of arithmetic with the numbers printed in the
document, which a reader can repeat by hand.

Two earlier forms are not counted (research log D106, D107). Another colleague of the institute filled in a first
form, which did not name the point at which to start, and a second, which did; both marked all thirteen printed
values as reproduced, mostly without intermediate steps. In nine rows of the first form the value was taken from a
total or table printed in the document, that is from the value whose derivation the finding questions, and in four
rows the arithmetic written on the form gives the program's value, not the printed one. The recomputation of this
supplement is the third form.

## 2. Printed, program and recomputed values

**Table S8.1.** The 13 findings of the recomputation form (classed c1 when the form was written) and F101, which was
split from F40 afterwards. Printed: the value in the document; program: KAPSAM; recomputer: the value written on the
form. Class: after the recomputation and the second internal review.

| F | Document | Quantity | Printed | Program | Recomputer | Class | Remark |
|---|---|---|---|---|---|---|---|
| F21 | EA-4/02 S13 | d_X / mm | 90.0003 | 90.000 23 | 90.000 23 | c1 | |
| F28 | NIST TN 1900 E4 | v / (m/s) | 40.64 | 57.48 | 57.48 (u 0.35) | c1 | |
| F39 | ISO 21748 C.3 | U(flour) / % | 12.8 | 12.6 | 12.6 | c1 | |
| F42 | ISO 6143:2025 Ex. 3 | u(x) / (µmol/mol) | 0.013280 | 0.014246 | 0.014246 | c1 | the recomputer's own errors-in-variables fit |
| F56 | UKAS M3003 K.5 | U / mg | 0.30 | 0.31 (u_c 0.1528) | 0.31 (u_c 0.1528) | c1 | 0.1525 from the rounded u_i column of K.5.9 |
| F57 | UKAS M3003 K.3 | U / dB | 0.049 | 0.040 | 0.040 | c1 | from the list of K.3.6 as printed; the printed 0.049 follows from the list of Editions 3 and 4 (Section 3) |
| F58 | UKAS M3003 K.6 | U / nm | 81.5 | 82.06 | 82.06 | c1 | 82.03 without the second-order term; effect on U 0.0068 of U |
| F77 | GUM-5 Ex. 15 | MCM s.d. / kN | 10.1 | 9.93 | 9.93 (t, ν = 5); 9.91 (normal) | c1 | |
| F78 | GUM-5 Ex. 1 | pH_X | 7.0109 | 7.0043 | 7.0043 | c1 | |
| F82 | GUM-5 Ex. 4 | u(y_CO₂) / (µmol/mol) | 5 | 3.96 → 4 | 3.91 → 4 | c1 | program from Table 4.2, recomputer from Table 4.1 |
| F40 | ISO 5725-3:2023 J.5, level 6 | s_R / (% × 10⁻³) | 15.962 | 16.331 | 15.962, 16.331 or 16.781 | m | three defensible treatments of a negative variance (Section 4) |
| F87 | EMUE E3.4 | U(Pb) / (mg/kg) | 2.8 | 2.9 | 2.87 → 2.9 | c2 | with u′ rounded to 5 %, as the example rounds, 2.8 follows too |
| F90 | EMUE E3.3 | u (validation) / (nmol/mol) | 4.7 | 4.52 | 4.47 | open | the printed (rounded) inputs allow 4.14–4.78 |
| F101 | ISO 5725-3:2023 J.2/J.5, level 5 | s_r / (% × 10⁻³) | 6.237 | 14.715 (2023 data); 6.237 (1994 data) | not reproducible from the 2023 data | c1 | the result table does not follow from the data table printed with it; it follows exactly from the corrected 1994 data, from which the 2023 data table differs in 15 entries |

The recomputer's value equals the program's at the printed digits in all rows except F40, where it gives the three
treatments, F82, where the two start from different tables of the document and agree after rounding, and F90, where
both lie inside the range that the printed inputs allow. Every settled c1 finding, F29, F75 and F98 included, is also recomputed by a script that
does not use the program (`tools/research/c1_standalone.py`, NumPy only); its values agree with this table.
For F101 the entry of the recomputer is a statement that the values of the result table cannot be reproduced from the
data table, not a recomputed number; F101 is therefore counted among the findings recomputed by the author only
(research log, D135).

**Table S8.2.** Where the form asked the recomputation to start.

| F | Start |
|---|---|
| F21 | Δl as the mean of the five observations and the coaxiality correction from Eq. (S13.4; the form named S13.5); not the values entered in the budget S13.10. |
| F28 | The equation printed in E4 with the printed Δ, p, T and R_s, evaluated by hand; not the NUM example file. |
| F39 | The flour components of Table C.4, combined by the formula of C.3. |
| F40 | The raw data of Table J.2 with the stated outlier exclusions; not the summary in Table J.5. |
| F42 | Formula (15) for y = 4950.6 with the parameters and their covariances of the example; not Table B.12. |
| F56 | Each u_i of K.5.9 from its stated limit and distribution, then their combination; not the printed u_c. |
| F57 | The mismatch term from formula E5 (E.9.5) with the coefficients of K.3.6, then u_c and U. |
| F58 | The sensitivity coefficients from the model of K.6.1, −L(α·Δt + Δα·ΔT), then u_c and U. |
| F77 | An own Monte Carlo evaluation with the input distributions stated in the example. |
| F78 | The measured data of the example and its measurement model; not the pH value printed in the result. |
| F82 | The input quantities of the example (Table 4.1), propagated by the law of propagation of uncertainty. |
| F87 | The column u(δ̂)/x_ref of Table E3.4.2 summarised as the text says (root mean square), then U for Pb. |
| F90 | Eq. (E3.3.19) with the inputs of the example; the result to three significant digits. |

## 3. Derivations of the settled c1 findings

The criterion (Section 3.5 of the paper): a final printed result either changes at its printed digits when the
inconsistency is corrected, even with the document's own rounding, or does not follow from the data printed in the
document itself (F57, F101). A final result is every value that a document prints as the result of a method it
names; this includes a value given as the result of a second method beside the adopted one (F29) and an uncertainty
formula offered to the user of a certificate (F75, F98).

**F21. EA-4/02 S13 (gauge block, diameter of a ring).** Data: five observations of Δl with mean 49.999 536 mm; the
coaxiality correction of Eq. (S13.4), δl_P = −0.0037 µm. The budget S13.10 enters Δl = 49.999 55 mm and
δl_P = +0.000 004 mm and obtains d_X = 40.0007 + 49.999 55 + 0.000 004 = 90.000 25 mm, reported as
(90.000 3 ± 0.000 9) mm. With the data: d_X = 40.0007 + 49.999 536 − 0.000 004 = 90.000 232 mm → (90.000 2 ± 0.000 9)
mm. The printed digit changes (0.1 µm = 0.11 U). The printed total of the budget, 90.000 25 mm, fixes the
certificate value that the budget used to between 40.000 691 and 40.000 701 mm (a value of 40.000 72 mm would give
90.000 27 mm); over that whole range the corrected result is 90.000 2 mm, so an unprinted digit of the certificate
value does not explain the difference. The text of the example itself prints the mean as 49,999 54 mm
(S13.9) and δl_P ≅ −0,004 µm (S13.6). The entries of the budget are the same in the editions of December 1999 and
of 2013 (earlier editions: the last table of this supplement).

**F28. NIST TN 1900 E4 (Pitot tube).** Stated equation v = √(2ΔR_sT/p) with Δ = 1.993 kPa, p = 101.4 kPa,
T = 292.8 K, R_s = 287.058 J kg⁻¹ K⁻¹: v = √(2 × 1993 × 287.058 × 292.8 / 101 400) = 57.48 m/s. Printed
v = 40.64 m/s = 57.48/√2, the value of √(ΔR_sT/p); the printed u(v) = 0.25 m/s and the intervals scale in the same
way (relative uncertainty 0.61 % in both). Reported independently by Delker (2021, footnote 1). The author of
the note, with a co-author, gives v = 57.48 m/s and u(v) = 0.35 m/s for the same example, with the same Δ, p and T, in a later article
(Possolo and Iyer, *Rev. Sci. Instrum.* 88, 011301, 2017, Sec. VII A 6), which does not mention the values printed
in the note (research log D161).

**F29. NIST TN 1900 E3 (viscosity, falling-ball viscometer).** Measurement equation
μ_M = μ_C·[(ρ_B − ρ_M)/(ρ_B − ρ_C)]·(t_M/t_C) with μ_C = 4.63 mPa s (u = 0.01 μ_C), ρ_B = 2217 kg/m³,
ρ_M = 1180 kg/m³, ρ_C = 810 kg/m³ (u = 0.5 kg/m³ each), t_M = 61 s (u = 0.10 t_M) and t_C = 36.6 s (u = 0.15 t_C):
μ_M = 4.63 × (1037/1407) × (61/36.6) = 5.687 mPa s. The inputs are independent, and the relative sensitivity
coefficients of μ_C, t_M and t_C are 1, 1 and −1; the three densities add 3.7 × 10⁻⁷ to the relative variance.
By the law of propagation of uncertainty, u(μ_M)/μ_M = √(0.01² + 0.10² + 0.15² + 3.7 × 10⁻⁷) = 0.18056 and
u(μ_M) = 1.027 mPa s, with the shares 69 % (t_C), 31 % (t_M) and 0.31 % (μ_C) of the variance. The example gives
1.11 mPa s as the result of this formula (Equation (13) of the GUM) and calls it identical to the result of the
Monte Carlo method. 1.11 is the Monte Carlo standard deviation (1.116 with 2 × 10⁶ trials); with the second-order
terms the formula gives 1.099. The manual of the NIST Uncertainty Machine shows for this example u(y) = 1 with
the same three shares (its Figure 5). The value is given as the result of a named method; the result that the
example adopts, 5.82 mPa s with u = 1.11 mPa s from the Monte Carlo method, stands. Relative change of the
standard uncertainty: (1.11 − 1.027)/1.11 = 0.075.

**F39. ISO 21748 C.3 (flour).** Table C.4 components 2.4 %, 5.0 % and 3.0 %: u = √(2.4² + 5.0² + 3.0²) = 6.31 %
(6.29 % with the unrounded s_L), U = 2u = 12.6 %. Printed u = 6.4 %, U = 12.8 %; the intervals of Table C.5 follow from
12.8 % (with 12.6 % the flour interval is 80 to 282 CFU, not 79 to 285). Shrimp (7.8 %) and vegetables (8.9 %) are
reproduced from the same table. The rounding of the components does not explain the printed value: of the three,
only s_L = 2.4 % is computed (from the collaborative data 5.8 % and 5.3 % of Table C.2); the 5.0 % is the limit
that C.3.4 states for the repeatability of the laboratory ("5 % or less") and the 3.0 % the contribution that
C.3.5.1 states for sample preparation. With s_L at the upper limit of its rounding (2.45 %), u = 6.32 % and
U = 12.6 %; with the 3.0 % taken as 3.05 % as well, u = 6.35 % and U = 12.7 %.

**F42. ISO 6143:2025 Example 3 (exponential function).** The standard states (B.1, B.2.4) that its program B_LEAST gives
incorrect parameter uncertainties for the exponential function and prints them (u(b) = 8.1404 × 10⁻², 7.3965 × 10⁻²,
3.7068 × 10⁻¹¹); the errors-in-variables fit of the printed calibration data gives 3.18, 3.17 and 1.274 × 10⁻⁶
(identical with ODRPACK). Formula (15) for the sample at y = 4950.6 with the correct covariance matrix gives
u(x) = 0.014 246 µmol/mol; Table B.12 prints 0.013 280, which follows from the printed (incorrect) covariances
(0.013 283). The printed u(x) is 6.8 % too low; the standard does not correct it. A Monte Carlo simulation of the
calibration with 200 000 refits gives 0.014 25 ± 0.000 02 (`tools/generators/mc6143.py 200000`; the run with 4000
refits quoted earlier gave 0.014 06 ± 0.000 16).

**F56. UKAS M3003 K.5 (mass).** The u_i column of K.5.9: 0.05, 0.058, 0.029, 0.029, 0.115, 0.05 mg.
Σu_i² = 0.0025 + 0.003 364 + 0.000 841 + 0.000 841 + 0.013 225 + 0.0025 = 0.023 271 mg², u_c = 0.1525 mg, U = 2u_c =
0.305 → 0.31 mg. From the stated limits and divisors, without the rounding of the u_i column (0.1/2, 0.1/√3, 0.05/√3
twice, 0.2/√3, 0.05 mg), u_c = 0.1528 mg and U = 0.3055 → 0.31 mg; this is the value of the program and of the
recomputer. Printed u_c = 0.150 mg, U = 0.30 mg (0.300 mg in the budget, ± 0.30 mg in the reported result). These are the values of Edition 3 (November 2012), in which the
rounding at zero was ±0.005 mg (u_i = 0.003 mg) and the budget combined to 0.1500 mg. Edition 4 (October 2019) changed
this limit to ±0.05 mg (u_i = 0.029 mg; its clause 1.5.3: "K5.4 has been amended to better reflect common experience")
and kept u_c and U; Editions 5 and 6 print the budget of Edition 4 with the same u_c and U (earlier editions: the last table of this supplement).
A second point is noted and not counted: with the data of the example (indication 199.999 9 g with the 200 g standard
applied) the model gives an error of indication of −0.10 mg, and the example reports 0.10 mg; the certificate value
of the standard is not printed, so the sign cannot be decided from the example.

**F57. UKAS M3003 K.3 (attenuator, mismatch).** Formula E5 of E.9.5 with the coefficients listed in K.3.6 of
Edition 6 (Γ_G = Γ_L = 0.03, s11a = s11b = 0.05, s22a = 0.05, s22b = 0.01, s21a = 1, s21b = 0.31) gives a mismatch
standard deviation M = 0.0170 dB; the budget uses 0.022 dB. With 0.0170 dB and the other components of the budget
unchanged, u_c = 0.0202 dB and U = 0.040 dB; printed U = 0.049 dB. This is the value of the program and of the
recomputer. The earlier editions indicate that the list, not the result, is in error:

| Edition | s11b | s21b | E5 with the list / dB | Budget / dB | u_c / dB | U / dB | Reported |
|---|---|---|---|---|---|---|---|
| 3 (November 2012) | 0.09 | 0.031 | 0.0219 | 0.022 | 0.0246 | 0.0491 | 30.050 dB ± 0.049 dB |
| 4 (October 2019) | 0.09 | 0.031 | 0.0219 | 0.022 | 0.0245 | 0.0491 | 30.050 dB ± 0.049 dB |
| 5 (September 2022) | 0.05 | 0.31 | 0.0170 | 0.022 | 0.0245 | 0.0491 | 30.050 dB ± 0.049 dB |
| 6 (March 2024) | 0.05 | 0.31 | 0.0170 | 0.022 | 0.0245 | 0.0491 | 30.050 dB ± 0.049 dB |

The other six entries of the list, formula E5 and the budget are the same in the four editions (Edition 4 corrected
the u_i of the drift term, 0.0016 dB to 0.0012 dB, and with it u_c and ν_eff). In Appendix K.3, the two entries are
the only data of the example that differ between Editions 4 and 5 (the references to equations and the wording of
the paragraph on repeatability differ as well); Edition 5 states that its equation fonts were converted throughout
and that its appendices, K among them, were "significantly revised to address minor errors and to improve clarity"
(1.5); it names no change of K.3. In K.5, Edition 4 changed an input and left u_c and U as they were, and announced
that change (F56); the change of K.3 in Edition 5 is not announced. The difference between 0.017 dB and 0.022 dB
comes from s11b alone (0.0170 dB with s11b = 0.05 and s21b = 0.031; 0.0219 dB with s11b = 0.09 and s21b = 0.31).
Three facts of the example itself agree with the earlier list. With the other
coefficients as printed, a mismatch term that rounds to 0.022 dB requires s11b between 0.087 and 0.094. The measured
attenuation, 30.05 dB, corresponds to |s21b| = 10^(−30.05/20) = 0.031; 0.31 is the transmission of a 10 dB step. The
effective degrees of freedom printed since Edition 4, "> 150", follow from u_c = 0.0245 dB with the repeatability
0.009 dB and ν = 3 (165), not from 0.0202 dB (76). EA-4/02 S7, a measurement of the same kind, lists s11 = 0,09 and
s21 = 0,031 for the 30 dB setting in its editions of 1999, 2013 and 2022. The printed mismatch term, u_c, U and the
reported result are therefore the consistent ones, and they do not follow from the list printed with them since
Edition 5.

**F58. UKAS M3003 K.6 (gauge block).** The model contains −L(α·Δt + Δα·ΔT). By the model, the temperature difference
Δt = ±0.08 °C acts through L·α = 115 nm/°C: ±9.2 nm, rectangular, u = 5.3 nm; the product Δα·ΔT has zero first-order
sensitivity and contributes L·u(Δα)·u(ΔT) = 0.94 nm through the second-order term. The budget instead evaluates Δt
through Δα (±1.6 nm) and adds it linearly to the ΔT term (±4 nm) as "correlated" (±5.6 nm, triangular). With the
model's coefficients, u_c = 41.03 nm and U = 82.06 nm (41.02 nm and 82.03 nm without the second-order term); printed
u_c = 40.7 nm, U = 81.5 nm (0.7 % of U). The second-order term assumes that Δα and ΔT are independent and centred on
zero, as their rectangular distributions in the budget are; without it U is 82.03 nm instead of 82.06 nm, 0.7 % above
the printed value either way. EA-4/02 S4 evaluates the same model as the stated model requires. The
treatment of the two temperature terms is the same in Editions 3 to 6 (Editions 3 and 4, with ±30 nm for the
variation in length: u_c = 39.0 nm, U = 77.9 nm). The printed values follow from the budget as it is printed
(u_c = 40.74 nm, U = 81.47 nm), and K.6.4 describes its treatment in words: the difference of the expansion
coefficients is said to act on both temperature differences. The finding is that this is not the model of K.6.1,
in which the temperature difference between the two blocks acts through the mean coefficient α. It is classed c1
because the reported result (± 0.081 µm; 0.082 µm from the model) does not follow from the model that the example
states. K.6.4 explains in words how the budget was computed; it states no second model equation, and the
recomputation follows the method that the example states, which is the equation of K.6.1 (rule 2 of Section 3.3 of
the article). The case is therefore not one of two readings of the model, which rule 3 would leave open or class
as a difference of method. In its reply (research log D175) UKAS agrees that the two terms that depend on
temperature are not treated as good practice asks. Of the settled c1 findings that change a result it has the smallest effect (0.7 % of U).

**F75. EURAMET cg-18 Version 4.0, H2.4, first situation (multi-interval instrument).** For the intervals 2 and 3
(12 000 g to 30 000 g and 30 000 g to 60 000 g) the example gives the expanded uncertainty of a weighing result as
U(W) = 2√(α² + β²R²), with β² = 4.589 × 10⁻⁸ and α² = 9.917 g² and 16.167 g², and then a formula "simplified to
first order" by (7.5.2-3f): U(W) ≈ U(Max_{i−1}) + [(U(Max_i) − U(Max_{i−1}))/(Max_i − Max_{i−1})]·(R − Max_{i−1}).
The first formula gives, at the limits of interval 2, U = 8.130 g and 14.313 g, and at those of interval 3,
15.162 g and 26.935 g. The slopes are therefore 3.435 × 10⁻⁴ and 3.924 × 10⁻⁴, as printed (3.434 and 3.923), and
the constants are 8.130 g and 15.162 g. (The printed slopes follow at their printed digits with β² between 4.5868 × 10⁻⁸
and 4.5871 × 10⁻⁸ rather than with the printed 4.589 × 10⁻⁸; with β² = 4.587 × 10⁻⁸ the constant of interval 3 is 15.159 g, and none of the relative differences below changes at its
second digit.) The example prints 10.190 g and 20.311 g. These are the constants of the
global uncertainty U_gl(W) = U(W) + |E_appr(R)| of the same example, with E_appr = 1.717 × 10⁻⁴·R:
8.130 + 1.717 × 10⁻⁴ × 12 000 = 10.190 g and 15.162 + 1.717 × 10⁻⁴ × 30 000 = 20.313 g; the printed slopes of
U_gl(W), 5.151 × 10⁻⁴ and 5.641 × 10⁻⁴, are the slopes above plus 1.717 × 10⁻⁴. The first-order formula of U(W) as
printed is therefore too large by 2.06 g in interval 2 and by 5.15 g in interval 3, at every reading. Relative to
the printed constant: (20.311 − 15.162)/20.311 = 0.25 (interval 2: 0.20).

**F77. JCGM GUM-5 Example 15 (wire rope).** 15.3.1 assigns to F a t-distribution with mean 10 005.7 kN, scale
u(F̄) = s/√6 = 0.7 kN and ν = 5. The Monte Carlo standard deviation is then √(u_c² − u²(F̄) + u²(F̄)·ν/(ν − 2)) =
9.93 kN (10⁶ trials: 9.93 kN); 15.5.2 prints 10.1 kN. 10.1 kN follows if the scale is the standard deviation of one
test, s = 1.75 kN, instead of that of the mean. 15.6.1 compares 9.9 kN (law of propagation of uncertainty) with
10.1 kN (Monte Carlo); with the scale stated in 15.3.1 both are 9.9 kN.

**F78. JCGM GUM-5 Example 1 (pH).** 1.9.1 obtains pH_X,T1 = 7.0002 and pH_X,T2 = 7.0161 and, by the third
interpolation, pH_X = 7.0043; it then states "pH_X = 7.0109, u(pH_X) = 0.0041". 7.0109 does not follow from the data;
the document prints the correct intermediate value 7.0043 itself (0.80 U).

**F82. JCGM GUM-5 Example 4 (gas mixture).** The law of propagation of uncertainty with the inputs of Table 4.2
(20 inputs; dominated by the atomic weights of N, C and O) gives u(y_CO₂) = 3.96 µmol/mol, which rounds to 4; with the
means and standard deviations of the means of Table 4.1 it gives 3.91 → 4. Printed: 5 µmol/mol (u_rel 0.003 %,
recomputed 0.0020 %). With u(r̂_j) = 2 mg for the three weighings the result would be 4.50 → 5; the document does
not state such a value. The printed relative uncertainty, 0.003 %, of y_CO₂ = 200 345 µmol/mol restricts the
unrounded value behind the printed 5 to between 5.0 and 5.5 µmol/mol, so that the relative change lies between
0.21 and 0.28. u(y_N₂) = 4.72 → 5 agrees with the printed value.

**F98. EURAMET cg-18 Version 4.0, H3.4, both situations (30 t weighbridge calibrated with substitution loads).** The
example approximates the errors by the line E_appr = a₁R through zero (C2.2-16) and gives the standard uncertainty of
the approximated error as u(E_appr) = u(a₁)·R; the guide allows both to form part of the certificate. With the
weights p_j = 1/u²(E_j) of the first regression (C2.2-18a), a₁ = Σp_jI_jE_j/Σp_jI_j² (C2.2-16a) and
u²(a₁) = 1/Σp_jI_j² (C2.2-16c). The tables of H3.3 print I_j, E_j and u(E_j) for the six points of the certificate.
Second situation (H3.4/B): I = 5 002, 10 005, 15 007, 20 008, 25 020, 30 022 kg; E = 2, 5, 7, 8, 10, 12 kg;
u(E) = 3.08, 3.39, 6.12, 6.47, 9.24, 9.62 kg. Then Σp_jI_j² = 4.3995 × 10⁷ and Σp_jI_jE_j = 18 859, so that
a₁ = 4.287 × 10⁻⁴ and u(a₁) = 1.508 × 10⁻⁴; the example prints 4.280 × 10⁻⁴ and 1.485 × 10⁻⁴ (and
u²(a₁) = 2.204 × 10⁻⁸ in the formula of u²(E_appr)). First situation (H3.4/A): I = 5 002, 10 010, 15 015, 20 018,
25 035, 30 040 kg; E = 2, 10, 15, 18, 25, 30 kg; u(E) = 7.08, 7.98, 14.60, 15.64, 22.79, 23.85 kg; a₁ = 9.377 × 10⁻⁴
and u(a₁) = 3.637 × 10⁻⁴ against the printed 9.379 × 10⁻⁴ and 3.627 × 10⁻⁴. With every u(E_j) at either limit of its
last printed digit (the errors E_j are differences of whole indications and loads and are taken as printed; u(a₁)
does not depend on them), u(a₁) lies between 1.506 and 1.509 (B) and between 3.635 and 3.638 (A), and a₁ between 4.286 and
4.288 (B) and between 9.376 and 9.378 (A), all × 10⁻⁴: the four printed values lie outside these ranges. The
chi-squared condition (C2.2-2a) is met by this regression (χ² = 0.08 and 0.17 with five degrees of freedom), as the
example states, so that the second regression of C2.2.2.2 does not apply; it would give a larger u(a₁). a₁ and
u(a₁) enter the uncertainty of a weighing result U(W), the global uncertainty U_gl(W) and the minimum weight
(Appendix G). The values that H3.4 prints for these follow from the printed a₁ and u(a₁). With the recomputed ones,
in the second situation β_W² is 1.967 × 10⁻⁷ instead of 1.960 × 10⁻⁷, the slope of the first-order U(W) 6.127 × 10⁻⁴
instead of 6.113 × 10⁻⁴, and the minimum weight for a requirement of 1 % is 1 124 kg instead of 1 123 kg (2 543 kg
instead of 2 542 kg with a safety factor of 2), for every rounding of the printed u(E_j); in the first situation the
minimum weight with a safety factor of 2 is 6 951 kg instead of 6 950 kg. The lines of the first situation, the
global line of the second and the minimum weight of the first situation without a safety factor keep their printed
digits. Relative to the printed u(a₁): (1.508 − 1.485)/1.485 = 0.015 (first situation: 0.003). The fit has no input that the guide leaves open, and no other weighting or abscissa reproduces
the printed values. The cause is not known. The printed u(a₁) of both situations follows at every printed digit if
the creep and hysteresis term of the budget of H3.3 (7.4.4-7) is taken at 0.61 of its printed size, and no other
term of the budget has a factor common to both situations (`tools/research/cg18/h34_error_function.py`); this
suggests a fit made with another state of the budget, but the guide does not say so, and a₁ of the second situation
does not follow in this way. The examples refer to the weights as (C2.2-18b), which in Appendix C is the standard
deviation of the fit.

**F101. ISO 5725-3:2023 Tables J.2 and J.5 (vanadium in steel).** Table J.2 of the 2023 edition differs from Table D.2
of the 1994 edition in 15 entries: 12 at level 3 (laboratories 7–10, 12–15 and 17–20, where the second day-1 result
of 2023 repeats the first; for laboratories 11 and 16 the two results are equal in 1994 as well), 1 at
level 4 (laboratory 18) and 2 at level 5 (laboratories 2 and 3). Table J.5, carried over unchanged, is reproduced
exactly from the 1994 data with the stated exclusions, but not from the 2023 Table J.2: at level 5, s_r = 14.715 ×
10⁻³ % from the 2023 data against the printed 6.237 × 10⁻³ %; at level 3, 0.652 against 1.739. The printed results do
not follow from the document's own data. The 1994 edition as corrected by its technical corrigendum (ISO 5725-3:1994/
Cor 1:2001, consolidated BSI copy of 15 March 2002) prints Table D.2 identical to the data used here, and Table D.5,
identical to the 2023 Table J.5, follows from it exactly. The results of Table J.5 are therefore those of the 1994
data, and the 2023 Table J.2 differs in 15 entries from the data from which they were computed (12 of the entries
repeat the first day-1 result at level 3); the printed 6.237 is the consistent value.

## 4. Findings reclassified or open

**F40 (class m).** At level 6 of ISO 5725-3 J.5, the mean squares MS₀ = 617.90, MS₁ = 55.39 and MS_e = 91.11 (× 10⁻⁶)
give a negative day variance s₍₁₎² = −26.79 × 10⁻⁶. The printed s_R = 15.962 × 10⁻³ % = √((MS₀ + MS₁ + MS_e)/3) applies
the formulas as printed and equals the REML estimate with variances ≥ 0; 16.331 sets s₍₁₎² = 0 throughout (the
program); 16.781 sets it to zero in the sum only (ISO 5725-2, 8.4.5.4). All three are defensible, so the finding
concerns the consistency of the printed row (s_I(T) = s_r with s₍₁₎² = 0, s_R with it kept), not a final result.

**F87 (class c2).** The text calls 3.3 % the root mean square of the relative bias uncertainties of Table E3.4.2; it is
their arithmetic mean (3.28 %), the root mean square is 3.50 %. With x = 27.8 mg/kg, U = 2.87 → 2.9 mg/kg; with u′
rounded to 5 %, as the example rounds it, the printed 2.8 mg/kg follows either way.

**F90 (open).** Eq. (E3.3.19) with the printed (rounded) inputs gives values between 4.14 and 4.78 nmol/mol, because
three large terms cancel; the printed 4.7 lies in this range. With the unrounded parameters of a full weighted total
least-squares fit, u = 4.52 (4.35 without the covariances). Whether the printed 4.7 follows from the document's own
unrounded values cannot be decided from the example; the finding is open and not counted.
