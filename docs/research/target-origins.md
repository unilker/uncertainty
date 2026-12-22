# Origin of the reference values

Written by `tools/research/target_origins.py` from the project files, the program's checks and the hand-kept rules of `tools/research/target-origins-rules.tsv`; the rows are in `target-origins.tsv` (one row per recorded reference value: project, name of the check, value, tolerance, class of origin, script or program, basis).

- library projects: 284, of them with reference values: 284
- reference values recorded in the project files: 1839
- checks executed by the program: 1839
- rows of the table: 1839

The script fails unless these three numbers are equal in every project.

## Classes of origin

| Class | Values | Projects |
|---|---:|---:|
| printed in the source | 1452 | 265 |
| independent script | 330 | 81 |
| program first, then script | 30 | 3 |
| external program | 18 | 3 |
| origin open | 9 | 8 |
| all | 1839 | 284 |

*Printed in the source*: the number is printed in the cited document, or is a printed number in another unit or form (a percentage, a factor 10ⁿ, the complement 1 − x, a pair a ± b). A number that is recorded with more digits than the document prints, or that follows from printed numbers by arithmetic (a square root, half the width of an interval, a mean), is not printed. *Independent script*: computed from the data of the source by a script of this repository that does not call the program. *Program first, then script*: the value was recorded from the program's own result and a script that does not call the program reproduces it; such a value was not independent when it was recorded. *External program*: the output of another program. *Origin open*: none of these can be shown.

What the classes rest on. For a value without a rule the class "printed in the source" rests on the reference statement of its project. The rules were written from the reference statements and notes of the projects, the generators and the research scripts, from scans of the statements (reference values with seven or more significant digits; statements with a word of derivation; statements that show a number with fewer digits than the record holds), and from a search of the documents themselves: `tools/research/printed_digits.py` looks for each printed value in the text of the document its project cites, and `printed-digits.md` gives the result, the documents searched and the groups of projects whose documents were not searched. For the latter the class rests on the reference statement alone. The yes/no values and counts are classed like the other values. The scripts named in the rules were run for this table where the next sections say so; for the other rules the script named is the place of the computation as the project states it.

## The classifier of reference statements and the classes of origin

`tools/research/sources.py` (`reference_basis`) reads the reference statement of a project and puts the project, with all its values, into one of three classes. The table sets these classes against the origin of the single values.

| Reference statement of the project | Projects | Values | printed in the source | independent script | program first, then script | external program | origin open |
|---|---:|---:|---:|---:|---:|---:|---:|
| printed values | 205 | 1217 | 1112 | 103 | 0 | 0 | 2 |
| printed values, some of them Monte Carlo or MCMC estimates | 21 | 146 | 133 | 7 | 0 | 0 | 6 |
| partly or wholly an independent recomputation | 58 | 476 | 207 | 220 | 30 | 18 | 1 |
| all | 284 | 1839 | 1452 | 330 | 30 | 18 | 9 |

The two classes of printed statements hold 1363 values, the class that names a recomputation 476. These are counts of projects' statements, not of origins: 118 values of 50 projects with a printed statement are not printed in the source, and 207 values of 48 projects whose statement names a recomputation are printed. By origin, 1452 of the 1839 values are printed in the source and 387 are not.

History of the statement counts. v0.1.5: 205 projects with 1217 values, 21 with 147 and 58 with 477 (1364 and 477 of 1841). D137 withdrew one value of `nist-tn1900-e11-step-attenuator` (printed statement, some Monte Carlo) and one of `nicob-pcb28-sediment-degrees-of-freedom` (recomputation named); D138 changed a value, not a count. No project changed its class.

## Values recorded from the program or from another program

30 values were recorded from the program's own result and are reproduced by a script that does not call it; 18 values are the output of Suncal 1.7.1. The three scripts and Suncal 1.7.1 were run for this table: `e33_wtls.py` and `e33_propagation.py --check` give the eleven values of EMUE E3.3 within their tolerances (the fit to all printed digits, the uncertainties to five digits, a difference of the step of the central differences); `ex4_composition.py` gives the nineteen values of GUM-5 Example 4 to the digits it prints; `suncal.risk` of Suncal 1.7.1 gives the guard-band factors and risks to the seventeen digits recorded, and `tur_risks.py` to ten.

| Project | Values | Class | Script or program | Basis |
|---|---|---|---|---|
| emue-e3.3-no2-analyser-dynamic-dilution | `calibration.u(b0)`, `calibration.u(b1)`, `calibration.u(b0, b1)`, `calibration.samples[validation].u` | program first, then script | `tools/research/emue/e33_propagation.py` | recorded from the program (F90); propagation through the refit by central differences reproduces them within the tolerance |
| emue-e3.3-no2-analyser-dynamic-dilution | `calibration.b0`, `calibration.b1`, `calibration.samples[validation].x` | program first, then script | `tools/research/emue/e33_wtls.py`; `tools/research/emue/e33_propagation.py` | recorded from the program (F90); the weighted total least-squares fit with diagonal weights reproduces them |
| emue-e3.3-no2-analyser-dynamic-dilution-covariances-ignored | `calibration.samples[validation].u` | program first, then script | `tools/research/emue/e33_propagation.py` | recorded from the program (F90); propagation through the refit by central differences reproduces them within the tolerance |
| emue-e3.3-no2-analyser-dynamic-dilution-covariances-ignored | `calibration.b0`, `calibration.b1`, `calibration.samples[validation].x` | program first, then script | `tools/research/emue/e33_wtls.py`; `tools/research/emue/e33_propagation.py` | recorded from the program (F90); the weighted total least-squares fit with diagonal weights reproduces them |
| gum5-e4-gravimetric-gas-mixture | 19 values: `multivariate.gum.estimate[y_Ar]`, `multivariate.gum.estimate[y_CH4]`, … | program first, then script | `tools/research/gum5/ex4_composition.py` | recorded from the program (analytic derivatives); the NumPy computation with central differences agrees to the digits it prints |
| tur-guard-band-dobbert-tur2-5 | 6 values: `conformity.acceptance_lower`, `conformity.acceptance_upper`, … | external program | Suncal 1.7.1 | guard-band factor and PFA_norm/PFR_norm of Suncal 1.7.1 (17 digits, tools/generators/tur_guard_bands.py); the SciPy integration of tools/research/conformity/tur_risks.py reproduces them to ten digits; no printed worked example |
| tur-guard-band-rp10-tur2-0 | 6 values: `conformity.acceptance_lower`, `conformity.acceptance_upper`, … | external program | Suncal 1.7.1 | guard-band factor and PFA_norm/PFR_norm of Suncal 1.7.1 (17 digits, tools/generators/tur_guard_bands.py); the SciPy integration of tools/research/conformity/tur_risks.py reproduces them to ten digits; no printed worked example |
| tur-guard-band-rss-tur1-5 | 6 values: `conformity.acceptance_lower`, `conformity.acceptance_upper`, … | external program | Suncal 1.7.1 | guard-band factor and PFA_norm/PFR_norm of Suncal 1.7.1 (17 digits, tools/generators/tur_guard_bands.py); the SciPy integration of tools/research/conformity/tur_risks.py reproduces them to ten digits; no printed worked example |

## Values without a shown origin

These values are neither printed in the source nor reproduced by a script of the repository.

| Project | Values | Class | Script or program | Basis |
|---|---|---|---|---|
| jcgm101-9.2.3-additive-rectangular | `mcm.interval_low`, `mcm.interval_high` | origin open |  | stated as the analytic end points ±3.8812; the formula quoted in the project note, 2√3(2 − (3/5)^(1/4)), gives 3.8794 and Table 3 prints 3.88; the difference of 0.0018 is inside the tolerance. Without a shown origin the two values serve as regression values: they detect a change of the program's result beyond the tolerance, and the analytic value lies inside that tolerance |
| nist-tn1900-e3-falling-ball-viscometer | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |
| nist-tn1900-e4-pitot-tube | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |
| nist-tn1900-e8-molecular-weight-co2 | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |
| nist-tn1900-e9-cadmium-standard | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |
| num-11-stefan-boltzmann | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |
| num-3-ratio-abc | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |
| num-8-end-gauge-gaussian | `mcm.gum_validated` | origin open |  | yes/no outcome of the comparison of JCGM 101 clause 8; not printed in the source, no script: the recorded value is the program's outcome |

## Values of projects with a printed statement that are not printed in the source

`tools/research/derived_values.py --check` recomputes the values it is named for and compares them with the recorded values and tolerances; it was run for this table and all its values agree.

| Project | Values | Class | Script or program | Basis |
|---|---|---|---|---|
| cg18-h1-a-weighing-result | `error_function.coefficients[0]` | independent script | `tools/research/derived_values.py` | weighted fit through zero (C2.2-16, C2.2-18b), unrounded; the guide prints four digits (H1.4/B without the sign) |
| cg18-h4-400g-error-function | `error_function.u_coefficients[0]` | independent script | `tools/research/derived_values.py` | square root of the printed variance of a₁, 5.109 × 10⁻⁸ (mg/g)²; the guide prints u(a₁) = 0.000 23 mg/g |
| emue-e2.2-vacuum-gauge-sum-model-correlated | `gum.estimate` | independent script | `tools/generators/emue.py` | Δp from the printed readings, computed in the generator |
| emue-e2.2-vacuum-gauge-sum-model-correlation-ignored | `gum.estimate` | independent script | `tools/generators/emue.py` | Δp from the printed readings, computed in the generator |
| emue-e3.4-soil-lead-iso21748 | `gum.standard_uncertainty`, `gum.expanded_uncertainty` | independent script | `tools/research/derived_values.py` | w·√(Σ relative variances) and 2u; the example prints u′² = 0.002 526, u′ ≈ 5 % and (27.8 ± 2.8) mg/kg |
| emue-e3.8-ammonia-permeation | `gum.estimate`, `mcm.estimate` | independent script | `tools/research/emue/e38_permeation.py` | unrounded estimate; E3.8.6 prints 7.08 × 10⁻⁵ mol/mol |
| emue-e6.5-ephedrine-wada-decision-limit | `conformity.acceptance_upper` | independent script | `tools/research/derived_values.py` | T + z₀.₉₅·u; the example sets the decision limit at 11 µg/mL |
| eurachem-compliance-b1-nickel-steel | `conformity.acceptance_lower`, `conformity.acceptance_upper`, `conformity.results[batch].conformance_probability` | independent script | `tools/research/derived_values.py` | limits and conformance probability of the normal distribution; the example prints the acceptance zone 16.2 % to 17.8 % Ni |
| eurachem-compliance-b2-upper-limit-t | `conformity.acceptance_upper`, `conformity.results[batch].conformance_probability` | independent script | `tools/research/derived_values.py` | limit and probability of the t distribution with ν = 8; the example prints k = 1.86, g = 4.1 ng/g and the limit 204.1 ng/g |
| eurachem-compliance-b3-banned-substance-lognormal | `conformity.acceptance_upper`, `conformity.results[sample].conformance_probability` | independent script | `tools/research/derived_values.py` | limit and probability of the lognormal or normal distribution; the example prints the limits 3.6 ng/g (lognormal) and 3.2 ng/g (normal) |
| eurachem-compliance-b3-banned-substance-lognormal-exact | `conformity.acceptance_upper`, `conformity.results[sample].conformance_probability` | independent script | `tools/research/derived_values.py` | limit and probability of the lognormal or normal distribution; the example prints the limits 3.6 ng/g (lognormal) and 3.2 ng/g (normal) |
| eurachem-compliance-b3-banned-substance-normal | `conformity.acceptance_upper`, `conformity.results[sample].conformance_probability` | independent script | `tools/research/derived_values.py` | limit and probability of the lognormal or normal distribution; the example prints the limits 3.6 ng/g (lognormal) and 3.2 ng/g (normal) |
| gum5-e10-tspm-global-risks-acceptance-0.17 | `conformity.conforming`, `conformity.consumer_risk`, `conformity.producer_risk` | independent script | `tools/research/derived_values.py` | conforming fraction and global risks by quadrature for the measuring-system distribution conditional on the true value; the guide prints 95 % and the risks of another reading (F80) |
| gum5-e10-tspm-global-risks-acceptance-0.22 | `conformity.conforming`, `conformity.consumer_risk`, `conformity.producer_risk` | independent script | `tools/research/derived_values.py` | conforming fraction and global risks by quadrature for the measuring-system distribution conditional on the true value; the guide prints 95 % and the risks of another reading (F80) |
| gum5-e10-tspm-global-risks-shared-risk | `conformity.conforming`, `conformity.consumer_risk`, `conformity.producer_risk` | independent script | `tools/research/derived_values.py` | conforming fraction and global risks by quadrature for the measuring-system distribution conditional on the true value; the guide prints 95 % and the risks of another reading (F80) |
| gum5-e10-tspm-specific-risks | `conformity.results[ρ̂ = 0.190].conformance_probability`, `conformity.results[ρ̂ = 0.225].conformance_probability` | independent script | `tools/research/derived_values.py` | posterior conformance probability by quadrature; the guide prints about 11 % for 0.225 mg/m³ |
| gum5-e2-benzo-a-pyrene | `gum.standard_uncertainty` | independent script | `tools/research/derived_values.py` | square root of the variance of 2.4.1.2 (4.1 × 10⁻⁶ ng²); the text prints u = 0.002 ng |
| gum5-e5-ghg-inventory-agriculture | `mcm.estimate`, `mcm.standard_uncertainty` | independent script | `tools/research/derived_values.py` | exact expectation and standard deviation of the sum of products; the guide evaluates the law of propagation only (4282.04 kt, 835.16 kt) |
| gum5-e5-ghg-inventory-agriculture-shared-activity | `mcm.estimate`, `mcm.standard_uncertainty` | independent script | `tools/research/derived_values.py` | exact expectation and standard deviation of the sum of products; the guide evaluates the law of propagation only (4282.04 kt, 835.16 kt) |
| gum5-e9-torque-slope-ols | `gum.effective_dof` | independent script | `tools/research/derived_values.py` | Welch–Satterthwaite formula for the slope; 9.5.1.4 prints 2.7 |
| gum5-e9-torque-slope-ols | `gum.expanded_uncertainty` | independent script | `tools/research/derived_values.py` | half the width of the interval of Table 9.3, which prints no U |
| ilac-p14-cmc-floor-weight-10kg | `gum.reported_expanded_uncertainty` | independent script | `tools/research/derived_values.py` | the larger of U and the CMC of the project (ILAC P14, 5.5); the CMC is an illustrative number, not one of a source |
| iupac2024-3a-argentometric-titration-ksp | `multivariate.gum.estimate[c_NaCl]`, `multivariate.gum.u[c_NaCl]` | independent script | `tools/research/derived_values.py` | mass balance at the endpoint in closed form and its law of propagation; the example prints the relative difference from the conventional estimate, 0.24 %, and u = 0.026 mmol/L |
| iupac2024-4a-water-hardness | `gum.estimate` | independent script | `tools/research/derived_values.py` | the measurement model with the printed inputs; the example prints u(H) ≈ 3 mg/L |
| iupac2024-4b-silicon-isotopic-abundances | `multivariate.gum.r(x28, x29)`, `multivariate.gum.r(x28, x30)` | independent script | `tools/research/derived_values.py` | law of propagation with the analytic Jacobian; the example prints the abundances and their standard uncertainties |
| iupac2024-4i-argentometric-titration | `mcm.standard_uncertainty` | independent script | `tools/research/derived_values.py` | NumPy Monte Carlo, 10⁷ draws; the example prints u = 0.026 mmol/L |
| jcgm101-9.2.4-additive-dominant-rectangular | `mcm.standard_uncertainty` | independent script | `tools/research/derived_values.py` | √103, the standard deviation of the output distribution; Table 4 prints 10.1 |
| jcgm101-9.2.4-additive-dominant-rectangular | `gum.standard_uncertainty` | independent script | `tools/research/derived_values.py` | √103; Table 4 prints 10.1 |
| jcgm101-9.4-comparison-loss-x000 | 5 values: `gum.estimate`, `mcm.estimate`, … | independent script | `validation/reference_values.py` | analytic solution (non-central χ², Annex F), computed with SciPy |
| jcgm101-9.4-comparison-loss-x000-correlated-higher-order | `gum.estimate`, `gum.standard_uncertainty` | independent script | `tools/research/derived_values.py` | closed form for bivariate normal inputs: E = x₁² + 2u², V = 4x₁²u² + 4u⁴(1 + r²); GUM-5 Table 16.2 prints two digits |
| jcgm101-9.4-comparison-loss-x000-correlated-higher-order | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64), as in the first-order project |
| jcgm101-9.4-comparison-loss-x010 | 5 values: `gum.estimate`, `mcm.estimate`, … | independent script | `validation/reference_values.py` | analytic solution (non-central χ², Annex F), computed with SciPy |
| jcgm101-9.4-comparison-loss-x010-correlated-higher-order | `gum.estimate`, `gum.standard_uncertainty` | independent script | `tools/research/derived_values.py` | closed form for bivariate normal inputs: E = x₁² + 2u², V = 4x₁²u² + 4u⁴(1 + r²); GUM-5 Table 16.2 prints two digits |
| jcgm101-9.4-comparison-loss-x010-correlated-higher-order | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64), as in the first-order project |
| jcgm101-9.4-comparison-loss-x050 | 5 values: `gum.estimate`, `mcm.estimate`, … | independent script | `validation/reference_values.py` | analytic solution (non-central χ², Annex F), computed with SciPy |
| jcgm101-9.4-comparison-loss-x050-correlated-higher-order | `gum.estimate`, `gum.standard_uncertainty` | independent script | `tools/research/derived_values.py` | closed form for bivariate normal inputs: E = x₁² + 2u², V = 4x₁²u² + 4u⁴(1 + r²); GUM-5 Table 16.2 prints two digits |
| jcgm101-9.4-comparison-loss-x050-correlated-higher-order | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64), as in the first-order project |
| jcgm106-7.4-motor-oil-viscosity | `conformity.capability_index` | independent script | `tools/research/derived_values.py` | C_m from Formula (12); the example prints p_c |
| mupr-b1-nitrate | `topdown.recovery.mean_percent` | independent script | `tools/research/derived_values.py` | 0.389/0.4; the guide prints fewer digits |
| mupr-b1-nitrate | `topdown.recovery.statistic` | independent script | `tools/research/derived_values.py` | |1 − R̄|/u(R̄) with R̄ = 0.389/0.4; Eq. (B1.3) prints 0.982, with R̄ rounded to 0.972 |
| nist-tn1900-e13-thermal-expansion-gaussian-95 | `gum.estimate` | independent script | `tools/research/derived_values.py` | the measurement model with the printed inputs; TN 1900 prints 1.73 × 10⁻⁵ K⁻¹ |
| nist-tn1900-e13-thermal-expansion-gaussian-99 | `gum.estimate` | independent script | `tools/research/derived_values.py` | the measurement model with the printed inputs; TN 1900 prints 1.73 × 10⁻⁵ K⁻¹ |
| nist-tn1900-e3-falling-ball-viscometer | `gum.standard_uncertainty` | independent script | `tools/research/derived_values.py` | first-order law of propagation; TN 1900 gives the Monte Carlo value 1.11 mPa s |
| nist-tn1900-e4-pitot-tube | `gum.estimate`, `gum.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `tools/generators/tn1900.py` | printed values × √2 (the factor 2 missing in the example, see the project note) |
| nordtest-8-bod-pt | `topdown.bias[u(bias)].rms`, `topdown.level[relative].relative_expanded_percent` | independent script | `tools/research/derived_values.py` | root mean square of the biases of Table 6 (the handbook prints 3.76) and U = 2u_c (the handbook prints 9.7 → 10 %) |
| quam-a1-cadmium-standard | `gum.standard_uncertainty`, `gum.kragten_uncertainty` | independent script | `tools/research/derived_values.py` | law of propagation and Kragten's spreadsheet method; A1 prints 0.9 mg/L |
| quam-a3-hcl-titration | `gum.standard_uncertainty`, `gum.kragten_uncertainty` | independent script | `tools/research/derived_values.py` | law of propagation and Kragten's spreadsheet method; Table A3.3 prints u(y)² = 3.34 × 10⁻⁸ and u_c = 0.00018 mol/L |
| tr569-ex12-pooling-sr-srw | `control_chart.precision.s_r`, `control_chart.precision.s_between` | independent script | `tools/research/derived_values.py` | one-way analysis of variance of the eight runs; footnote 24 prints both ten times too small (F53) |
| tr569-ex12-pooling-sr-srw | `control_chart.precision.s_rw` | independent script | `tools/research/derived_values.py` | √(s_r² + s_between²); footnote 24 prints 0.0272 (F53) |
| tr569-ex8-copper-r-review | `control_chart.review.f` | independent script | `tools/research/derived_values.py` | 0.0975²/0.0957² = 1.0380; the example prints 1.037 |
| tr569-table1-zinc | 9 values: `control_chart.mean`, `control_chart.sd`, … | independent script | `tools/research/derived_values.py` | mean, s, limits and counts from the values of Table 1; TR 569 prints the chart without the numbers |
| ufs-a4-vitamin-a-porridge-4g | `sampling.mean` | independent script | `tools/research/derived_values.py` | mean of the forty values of Table A4.3; the guide prints 341 µg/100 g |

## Values computed by a script in projects whose statement names a recomputation

The script named is the place of the computation as the project states it. Run for this table: `derived_values.py --check`, `e38_permeation.py`, `koepke2017.py`, `isrd06_bounded.py`, `ex12_posterior.py`, `odr_check.py` and `c1_standalone.py`, each of which gives the recorded values it is named for; the stored results of `validation/reference_values.py` and `nicob_doe.py` (`reference_values.json`, `nicob_doe.json`) hold the recorded values. The generators named were not run one by one for this table; `tools/research/generator_check.py` compares what every generator writes with the library.

| Project | Values | Class | Script or program | Basis |
|---|---|---|---|---|
| bettencourt2026-fluoranthene-arithmetic | 13 values: `topdown.recovery.mean_percent`, `topdown.recovery.standard_uncertainty_percent`, … | independent script | `tools/generators/bettencourt2026.py` | recomputed in the generator from the data of Supplementary Material 06; χ², s(R) and the weighted mean agree with the workbook |
| bettencourt2026-fluoranthene-weighted | 13 values: `topdown.recovery.mean_percent`, `topdown.recovery.standard_uncertainty_percent`, … | independent script | `tools/generators/bettencourt2026.py` | recomputed in the generator from the data of Supplementary Material 06; χ², s(R) and the weighted mean agree with the workbook |
| bipm-isrd-06-qnmr-ba-btmsb-d4-cd3od | 5 values: `mcm.bounded_fraction`, `mcm.bounded_estimate`, … | independent script | `tools/research/qnmr/isrd06_bounded.py` | NumPy Monte Carlo, 10⁷ draws |
| bipm-isrd-06-qnmr-ba-btmsb-d4-cd3od | `gum.estimate` | independent script | `tools/research/qnmr/isrd_budgets.py` | recomputed from the printed inputs; the printed integral ratio has two digits |
| cg18-h1-b-weighing-result | `error_function.in_use.slope[0]`, `error_function.in_use.global_slope[0]`, `error_function.in_use.beta_squared`, `error_function.in_use.minimum_weight` | independent script | `tools/generators/cg18inuse.py` | recomputed with the formulas of the guide; the printed values differ (F75, F76) |
| cg18-h1-b-weighing-result | `error_function.coefficients[0]` | independent script | `tools/research/derived_values.py` | weighted fit through zero (C2.2-16, C2.2-18b), unrounded; the guide prints four digits (H1.4/B without the sign) |
| cg18-h2-a-weighing-result | `error_function.in_use.expanded_at_lower[1]`, `error_function.in_use.expanded_at_lower[2]` | independent script | `tools/generators/cg18inuse.py` | recomputed with the formulas of the guide; the printed values differ (F75, F76) |
| cg18-h2-a-weighing-result | `error_function.coefficients[0]` | independent script | `tools/research/derived_values.py` | weighted fit through zero (C2.2-16, C2.2-18b), unrounded; the guide prints four digits without the sign |
| cg18-h3-a-weighing-result | `error_function.u_coefficients[0]` | independent script | `tools/generators/cg18inuse.py` | weighted fit of C2.2-18b; the printed value differs (F98) |
| cg18-h3-a-weighing-result | `error_function.in_use.expanded_at_lower[0]`, `error_function.in_use.global_at_lower[0]` | independent script | `tools/research/derived_values.py` | U(W) at zero load, 2√α_W² (7.4.1-6); the guide prints α_W² = 62.133 kg² |
| cg18-h3-a-weighing-result | `error_function.coefficients[0]` | independent script | `tools/research/derived_values.py` | weighted fit through zero (C2.2-16, C2.2-18b), unrounded; the guide prints four digits (H1.4/B without the sign) |
| cg18-h3-b-weighing-result | `error_function.u_coefficients[0]`, `error_function.in_use.slope[0]`, `error_function.in_use.beta_squared` | independent script | `tools/generators/cg18inuse.py` | recomputed with the formulas of the guide; the printed values differ (F75, F76, F98) |
| cg18-h3-b-weighing-result | `error_function.coefficients[0]` | independent script | `tools/research/derived_values.py` | weighted fit through zero (C2.2-16, C2.2-18b), unrounded; the guide prints four digits (H1.4/B without the sign) |
| ea402-s13-ring-gauge-90mm | `gum.estimate` | independent script | `tools/research/derived_values.py` | estimate from the observations, 0.7 − 0.464 − 0.0037 µm; the budget of S13 obtains 90.000 25 mm |
| emue-e3.4-soil-lead-iso21748-rms-bias | `gum.standard_uncertainty`, `gum.expanded_uncertainty` | independent script | `tools/generators/emue.py` | variant with the root mean square of the bias uncertainties (F87), computed in the generator |
| emue-e6.5-ephedrine-wada-topdown | `topdown.component[u(Rw), mean of 3]`, `topdown.component[u(bias)]`, `topdown.level[10].relative_standard_percent` | independent script | `tools/generators/emue.py` | unrounded values computed in the generator; the table prints 2.4 %, 3.0 % and 3.8 % (F91) |
| gum5-e1-ph-temperature-interpolation | `gum.standard_uncertainty`, `mcm.standard_uncertainty` | independent script | `tools/generators/gum5.py` | u for independent inputs, computed in the generator; the guide prints 0.0041 |
| gum5-e12-between-bottle-homogeneity-bayes | `proficiency.homogeneity.s_s`, `proficiency.homogeneity.u_bb_star` | independent script | `tools/generators/gum5.py` | analysis of variance of the printed data, computed in the generator |
| gum5-e12-between-bottle-homogeneity-bayes | `proficiency.homogeneity.tau_hpd_upper`, `proficiency.homogeneity.sigma_hpd_lower`, `proficiency.homogeneity.sigma_hpd_upper` | independent script | `tools/research/derived_values.py` | limits of Table 12.3, printed relative to µ, times the mean of the data |
| gum5-e12-between-bottle-homogeneity-bayes | `proficiency.homogeneity.tau_median`, `proficiency.homogeneity.tau_mode` | independent script | `tools/research/gum5/ex12_posterior.py` | grid posterior in NumPy; the guide prints the median with two digits |
| gum5-e15-wire-rope-breaking-force | `mcm.standard_uncertainty` | independent script | `tools/generators/gum5.py` | standard deviation for the stated inputs, computed in the generator; the guide prints 10.1 kN |
| gum5-e2-benzo-a-pyrene-ensemble | `gum.standard_uncertainty`, `gum.effective_dof` | independent script | `tools/generators/gum5.py` | unrounded u and the ensemble degrees of freedom (Willink 2007), computed in the generator |
| gum5-e9-torque-slope-wls | `gum.effective_dof` | independent script | `tools/generators/gum5.py` | Welch–Satterthwaite formula computed in the generator; the guide prints 14 (F83) |
| gum5-e9-torque-slope-wls | `gum.expanded_uncertainty` | independent script | `tools/research/derived_values.py` | half the width of the interval of Table 9.3, which prints no U |
| iso13528-e3-atrazine-algorithm-a | `proficiency.scores[1].z`, `proficiency.scores[34].z` | independent script | `tools/generators/iso13528.py` | z = (x − x*)/s* from the printed robust values |
| iso21748-c3-aerobic-plate-count-flour | `topdown.level[relative].relative_standard_percent`, `topdown.level[relative].relative_expanded_percent` | independent script | `tools/generators/iso21748.py` | √(2.4² + 5.0² + 3.0²) from the printed inputs, computed in the generator; Table C.4 prints 6.4 % and 12.8 % |
| iso6143-b3-no-ndir-exponential | `calibration.u(b0)`, `calibration.u(b1)`, `calibration.u(b2)`, `calibration.samples[S1].u` | independent script | `tools/generators/odr_check.py` | ODRPACK (scipy.odr, cov_beta) for the same data; the printed u(b) of B_LEAST are about 39 times too small |
| iupac2024-4h-cadmium-standard-beta-mcm | `mcm.interval_low`, `mcm.interval_high` | independent script | `tools/research/derived_values.py` | percentiles by NumPy Monte Carlo, 10⁷ draws; the example prints U95 = 0.0017 mg/mL |
| iupac2024-5c-benzoic-acid-purity-beta | `mcm.interval_low`, `mcm.interval_high` | independent script | `tools/research/derived_values.py` | quantiles of the beta distribution (SciPy) |
| jcgm101-9.3-mass-calibration | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64) |
| jcgm101-9.3-mass-calibration-higher-order | `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64) |
| jcgm101-9.4-comparison-loss-x000-correlated | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64) |
| jcgm101-9.4-comparison-loss-x010-correlated | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64) |
| jcgm101-9.4-comparison-loss-x050-correlated | `mcm.estimate`, `mcm.standard_uncertainty`, `mcm.interval_low`, `mcm.interval_high` | independent script | `validation/reference_values.py` | NumPy Monte Carlo with 2 × 10⁸ trials (PCG64) |
| koepke2017-half-life-cs137 | `consensus.interval_lower`, `consensus.interval_upper` | independent script | `tools/research/consensus/koepke2017.py` | derived (independent NumPy bootstrap, 10⁵ replicates); the project records no printed interval |
| koepke2017-half-life-cs137 | 5 values: `consensus.tau`, `consensus.q`, … | independent script | `tools/research/consensus/koepke2017.py` | independent NumPy computation |
| koepke2017-half-life-sr90 | `consensus.interval_lower`, `consensus.interval_upper` | independent script | `tools/research/consensus/koepke2017.py` | derived (independent NumPy bootstrap, 10⁵ replicates); the project records no printed interval |
| koepke2017-half-life-sr90 | 5 values: `consensus.tau`, `consensus.q`, … | independent script | `tools/research/consensus/koepke2017.py` | independent NumPy computation |
| koepke2017-newtonian-constant-g | `consensus.interval_lower`, `consensus.interval_upper` | independent script | `tools/research/consensus/koepke2017.py` | derived (independent NumPy bootstrap, 10⁵ replicates); the printed interval, which has fewer digits, is stated separately in the project |
| koepke2017-newtonian-constant-g | 6 values: `consensus.tau`, `consensus.q`, … | independent script | `tools/research/consensus/koepke2017.py` | independent NumPy computation |
| m3003-k3-attenuator-30db-mismatch-e5 | `gum.standard_uncertainty`, `gum.expanded_uncertainty` | independent script | `tools/research/c1_standalone.py` | formula E5 with the list of K.3.6 as printed in Editions 5 and 6 (F57) |
| m3003-k5-weighing-machine-200g | `gum.standard_uncertainty`, `gum.expanded_uncertainty` | independent script | `tools/research/c1_standalone.py` | root sum of squares of the contributions of K.5.9 (F56); M3003 prints 0.150 mg and 0.300 mg |
| m3003-k5-weighing-machine-200g | `gum.estimate` | independent script | `tools/research/derived_values.py` | I_X − W_S by the model of K.5.1; M3003 reports 0.10 mg (F56) |
| m3003-k6-gauge-block-10mm-temperature-model | `gum.standard_uncertainty`, `gum.expanded_uncertainty` | independent script | `tools/research/c1_standalone.py` | data of K.6 with the model of K.6.1 (F58) |
| mupr-b6-sediment-22-pt | `topdown.level[20].value` | independent script | `tools/generators/gen_topdown.py` | 20 mg/kg divided by the printed mean recovery |
| mupr-b6-sediment-22-pt | `topdown.recovery.mean_percent`, `topdown.recovery.sd_percent` | independent script | `tools/research/derived_values.py` | mean and standard deviation of the fifteen recoveries of Table B6.3; the guide prints the mean as 0.9174 |
| mupr-b6-sediment-22-pt | `topdown.recovery.chi_squared` | independent script | `tools/research/derived_values.py` | χ² about the weighted mean of Eq. (16); Eq. (B6.7) prints 8.80 |
| nicob-co60-activity-leave-one-out-bilateral | 56 values: `consensus.leave_one_out[Lab 1].d`, `consensus.leave_one_out[Lab 1].expanded`, … | independent script | `tools/research/consensus/nicob_doe.py` | NumPy port of the NICOB source, 10⁶ draws; the manual prints the degrees of equivalence as a figure |
| nicob-pcb28-sediment-degrees-of-freedom | 28 values: `consensus.leave_one_out[Lab 1].d`, `consensus.leave_one_out[Lab 1].expanded`, … | independent script | `tools/research/consensus/nicob_doe.py` | NumPy port of the NICOB source, 10⁶ draws; the manual prints the degrees of equivalence as a figure |
| nist-tn1900-e8-molecular-weight-co2 | `mcm.interval_low`, `mcm.interval_high` | independent script | `tools/research/derived_values.py` | closed form of the trapezoidal distribution; TN 1900 prints [44.0080, 44.0108] |
| nordtest-6.1-one-crm | `topdown.component[u(bias)]`, `topdown.bias[u(bias)].mean_u_reference` | independent script | `tools/research/derived_values.py` | unrounded values of the handbook's formulas; the handbook prints 2.17 % and 4.1 % |

## Scripts and the number of values they are named for

| Script or program | Values |
|---|---:|
| Suncal 1.7.1 | 18 |
| `tools/generators/bettencourt2026.py` | 26 |
| `tools/generators/cg18inuse.py` | 10 |
| `tools/generators/emue.py` | 7 |
| `tools/generators/gen_topdown.py` | 1 |
| `tools/generators/gum5.py` | 8 |
| `tools/generators/iso13528.py` | 2 |
| `tools/generators/iso21748.py` | 2 |
| `tools/generators/odr_check.py` | 4 |
| `tools/generators/tn1900.py` | 4 |
| `tools/research/c1_standalone.py` | 6 |
| `tools/research/consensus/koepke2017.py` | 22 |
| `tools/research/consensus/nicob_doe.py` | 84 |
| `tools/research/derived_values.py` | 98 |
| `tools/research/emue/e33_propagation.py` | 11 |
| `tools/research/emue/e33_wtls.py` | 6 |
| `tools/research/emue/e38_permeation.py` | 2 |
| `tools/research/gum5/ex12_posterior.py` | 2 |
| `tools/research/gum5/ex4_composition.py` | 19 |
| `tools/research/qnmr/isrd06_bounded.py` | 5 |
| `tools/research/qnmr/isrd_budgets.py` | 1 |
| `validation/reference_values.py` | 46 |

A value with two scripts is counted for both.
