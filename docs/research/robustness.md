# Behaviour outside the worked examples

The reference values of the library test the program on models that their authors chose because they work. This
record states what the program does elsewhere: with invalid input, with models that are not defined where they
are evaluated, with heavy-tailed distributions, with degenerate data and with results that floating-point
numbers cannot represent. The rule is that every such case ends in one of three ways: an error that names the
cause, a result with a warning, or the correct result. The cases are tests (`project/tests/robustness.rs`, run by
`cargo test`); the closed-form tests of the two propagation methods are in `analytical-mc.md`.

## 1. Cases and outcomes

| Case | Law of propagation | Monte Carlo method |
|---|---|---|
| model not defined at the estimates (x₁/0, ln of a negative number, negative base with a fractional exponent) | error "model not defined: f(x) = … at the input estimates" | same |
| sensitivity coefficient not finite at the estimates (√x at 0) | error naming the input | — |
| model not defined on part of the support (√X with X ~ N(0.1, 0.1²)) | result (only the estimates are used) | error stating how many trials gave a non-finite value |
| model without a finite value at one standard uncertainty, or half of one, from the estimates, at values that the inputs can take (ln X, √X and 1/X with u(x) ≥ x) | result with `undefined_near_estimates`, which names the inputs | error stating how many trials gave a non-finite value |
| model value rounded by an amount comparable to u_c(y): large terms that cancel in the model ((X + 10⁹) − 10⁹ with u(x) = 10⁻⁷; a constant of 4 × 10¹⁴ added and subtracted), or estimates so large against their uncertainties that double-precision numbers do not resolve them | result with `model_rounding` when a running bound on the rounding error of the model value exceeds a tenth of u_c(y); the estimate is given as it comes out | the model values lie on the grid of that rounding; the warning of the law of propagation says so |
| output without a finite variance (1/X with X ~ N(0.3, 0.1²); tan X near a pole) | result with `nonlinear_estimate` | result with `imprecise_standard_uncertainty` |
| t input with ν ≤ 2, including a Type A evaluation of three observations | result (u = s/√n by the GUM's convention) | result with `infinite_variance_input` where the model passes the tails of the input on; a model that bounds the input (arctan X, a saturating response) is examined far in both tails and is not flagged |
| t input with ν ≤ 2 in a model that oscillates (X·sin X) | result | `infinite_variance_input`: the model is judged by its envelope along the tail, not by single points |
| t input with ν < 1 | result; the coverage factor is that of ν, not of one degree of freedom | sampled with its own ν |
| t input with 2 < ν < 4 | result | result with `slow_convergence_input` |
| joint t-distribution of indications with ν = n − N ≤ 2 as input covariance | error (the covariance matrix does not exist) | error; with the covariance of the mean: `infinite_variance_input` |
| kink, step or stationary point of higher order at the estimates (\|x\| at 0, x/\|x\| near 0, x³ at 0) | result with `unseen_dependence` | correct result |
| zero sensitivity coefficient with non-zero curvature (x² at 0, product of two corrections with zero estimates) | result with `zero_sensitivity` and the share of the variance missed | correct result |
| zero sensitivity coefficient with non-zero curvature and the higher-order terms enabled, when no input has a first-order contribution | result with `zero_sensitivity` in its second form: u_c(y) comes from these terms alone, ν_eff = ∞ and k is that of the normal distribution | correct result |
| curvature that cancels over the joint distribution (X₁² − X₂² at zero with r = ±1 and equal uncertainties: the output quantity is constant) | u_c = 0 without `zero_sensitivity` | correct result |
| terms of the third or a higher order that neither the first nor the second derivatives show (X₁²·X₂ at zero; X³ with a large uncertainty) | result with `beyond_second_order`, with and without the higher-order terms | correct result |
| terms of higher order that make the combined variance negative (X − X³/6 at zero with u(x) = 2: first-order variance 4, terms of higher order −16) | with the higher-order terms: error that names them and gives the two numbers; without them: result with `beyond_second_order` | correct result |
| Welch–Satterthwaite value below one degree of freedom, from correlated inputs with finite ν that cancel (X₁ − X₂ with r = 0.9, 0.999999 and 1; 7·X₁ − X₂ with r = 1) | ν_eff is not taken below 1, or below the smallest νᵢ where an input has less than one, and not above Σνᵢ (GUM G.2c); result with `welch_satterthwaite_correlated`, in both ways of rounding (u_c = 0 gives U = 0) | — |
| effective degrees of freedom that differ from an integer by the rounding of the arithmetic (3.9999999999999996) | truncated to that integer, not to the one below; a value below 1 is not truncated to 0 | — |
| very large finite effective degrees of freedom (10⁷ to 10²¹: a dominant input without degrees of freedom beside one with ν = 9 and a standard uncertainty 30 to 10⁵ times smaller) | coverage factor of the t-distribution to 10⁻¹², falling monotonically to that of the normal distribution; for ν ≥ 10⁴ the quantile is computed from the normal quantile | — |
| correlation matrix not positive semi-definite; \|r\| > 1; correlation with an unknown quantity; a pair given twice with different values | error, also in a project without the Monte Carlo method and for several output quantities | error |
| correlated inputs that are not Gaussian | result (the covariance is all the law needs) | error "unsupported" with JCGM 101 6.4.8 |
| r = 0.999999 and r = ±1 | exact result (u = 0 for X₁ − X₂ with r = 1) | exact result; a coefficient such as 1 − 10⁻¹³ is used as given, not as 1 |
| correlation matrix of three quantities with a coefficient next to ±1 (r₁₂ = 1 − 10⁻¹⁴, r₁₃ = 0.5, r₂₃ = 0.5 + 5 × 10⁻⁸: positive definite) | accepted, and the result is exact; the matrix with r₂₃ = 0.5 + 2 × 10⁻⁷, which no joint distribution has, is an error | sampled as given; the check and the sampler factor the matrix in the same way |
| contributions that cancel through r = ±1 (7·X₁ − X₂ + X₃ with u = 0.1, 0.7 and 10⁻⁹) | the combined variance is a sum of products formed and added without rounding error: the small contribution is kept (u_c = 10⁻⁹), a valid input is not refused for a variance that rounding made negative; `cancellation` when fewer than six significant digits of u_c(y) remain | correct result |
| negative standard deviation (also of a beta distribution given by mean and standard deviation), limits in the wrong order, ν ≤ 0, negative scale, fewer than two observations | error naming the input | error |
| unknown quantity, syntax error, empty expression, quantity defined twice, malformed file | error | error |
| too few trials for the coverage probability | — | error |
| adaptive procedure that stops, because a further batch would exceed `max_trials`, before the results have stabilized | — | result with `not_converged`; a `max_trials` that does not allow two batches (eleven for several output quantities) is an error |
| GUM result that the Monte Carlo method does not validate | result with `not_validated`; the statement of the reported result says so and gives the Monte Carlo result | — |
| comparison of the two methods that the trials do not decide: a difference within two standard errors of the Monte Carlo endpoint of its tolerance, where these exceed a fifth of the tolerance (an exactly linear model with the shortest interval and 10⁶ trials) | result with `validation_inconclusive`; the result of the GUM uncertainty framework stands. More trials or fewer significant digits decide it | the standard errors of the endpoints are part of the result |
| comparison of the two methods where the Monte Carlo standard deviation does not exist or is not determined by the trials (1/X with X ~ N(0.3, 0.1²); 1/(1 + X) with a t-distributed X, ν = 2) | the numerical tolerance is formed from u_c(y), not from the standard deviation of the trials (`validation.tolerance_from`) | the report marks the standard deviation and leaves out the ratio U/u |
| comparison of the two methods for an output quantity that is constant (X₁ + X₂ + X₃ with correlation coefficients of −1/2) | u_c = 0; endpoints that differ by less than the rounding of the arithmetic are equal, and the result is validated | standard deviation of the size of that rounding |
| estimate outside a physical bound of the measurand | result with `estimate_outside_bounds`; where y ± U lies wholly outside, no truncated interval is given (`bounded.gum_outside`) and the statement says that the framework gives no interval here | result restricted to the bounds |
| expanded uncertainty below the CMC, CMC given with more than two significant digits (1.04) | the CMC is reported and rounded upwards where the stated rule would print a number below it (1.1, not 1.0) | — |
| no uncertainty at all (constants, identical observations) | u = 0 | u = 0 |
| combined variance above 10³⁰⁸ or below 10⁻³⁰⁸ (u outside about 10^±154) | error "result not representable" | error "result not representable" |
| standard deviation of an input below 10⁻¹⁵⁴ or above 10¹⁵⁴ with a result of ordinary size (Y = 10¹⁷⁰ X, u(x) = 10⁻¹⁷⁰) | correct result; a contribution or a higher-order term that underflows to zero is an error "not representable" | correct result |
| standard uncertainties with finite degrees of freedom at scales from 10⁻¹⁵⁰ to 10¹⁵⁰ | ν_eff and k as at ordinary scale | — |
| magnitudes from 10⁻⁷⁰ to 10⁷⁰ in a product | result equal to the scaled reference to 10⁻⁹ | same |
| interlaboratory data: empty cell | laboratory left out at that level | |
| interlaboratory data: single result in a cell | counts in the mean, not in s_r (ISO 5725-2, 8.4.3) | |
| interlaboratory data: one laboratory; no cell with two results; number of cells ≠ number of laboratories | error | |
| interlaboratory data: all results identical | s_r = s_L = s_R = 0, h = 0 | |
| interlaboratory data: gross error in one cell | Cochran's and Grubbs' tests report an outlier; nothing is excluded without the user's decision | |
| conformity: global risks (JCGM 106 9.5) with a measurement uncertainty that is small against the process PDF, or a lognormal process with a large σ | correct result to 10⁻¹⁰ relative; the acceptance limit for a required consumer's risk is evaluated again and must give the requirement to 10⁻⁸ | |
| conformity: limits far from zero compared with the measurement uncertainty (a 1 kg weight with limits of ±0.5 mg, stated in kilograms) | a normal process PDF is evaluated about its mean: the same risks as for the deviations from the nominal value; the guard band for a required consumer's risk is searched about the mean as well (limits at 10¹⁰ measurement uncertainties from zero give the guard band of the same problem about zero) | |
| conformity: a limit, a measured value or the mean of the process PDF more than 2⁻¹⁶/ε = 6.9 × 10¹⁰ measurement uncertainties from zero, where a number read with sixteen digits no longer carries the uncertainty; a limit that far from the mean of a normal process PDF; a lognormal process PDF whose logarithmic axis does not resolve the uncertainty | error that names the number and, for a normal process PDF, the remedy (deviations from a value near the limits) | |
| several output quantities (JCGM 102): contributions that cancel; outputs that are not linear over the uncertainties | covariance matrix formed without rounding error, symmetric by construction; each output carries the warnings of a model with one output quantity (`zero_sensitivity`, `nonlinear_estimate`, `unseen_dependence`, `beyond_second_order`, `cancellation`); an implicit model is solved one standard uncertainty away from the estimates and compared with its sensitivity coefficients (`not_linear`) | correct result; a coverage region that is not validated is a signal of `kapsam run --strict` |
| several output quantities: output quantities that depend on each other (Y₂ = 2·Y₁; Z² = R² + X², JCGM 102 9.4.2.3 note 2) or one whose standard uncertainty is zero | no hyper-ellipsoid: the report states that the covariance matrix is singular instead of a coverage factor (`k_ellipsoid` is `null`) and gives the hyper-rectangle | the same where the covariance matrix of the trials is singular; k_p is then left out of the comparison of the two methods, and no area of a smallest region is given |
| several output quantities: results of the GUM uncertainty framework that the Monte Carlo method does not validate, or a comparison that the trials do not decide | the results are stated as for one output quantity: those of the framework, followed by those of the Monte Carlo method where it does not validate them, with `not_validated` naming the quantities that differ (JCGM 102 8.1, 8.3); `validation_inconclusive` where the standard errors of the Monte Carlo results leave the comparison open | the standard errors of the estimates, the standard uncertainties, λ_max, k_p and k_q are part of the result |
| conformity: a process PDF that the quadrature does not resolve to that accuracy (measured on the input of D145, a gamma PDF of mean 1 with an upper limit of 2 and u = 0.01: refused for a shape of 0.59 and below and for a relative standard deviation of 0.08 % and below; shapes of 0.91 and 0.69 are evaluated and agree with the reference) | error "the quadrature of the global risks did not converge … the process PDF cannot be resolved" | |
| top-down evaluation: `coverage_dof` or `dof` of the recovery of zero or below; `confidence` outside (0, 1); one recovery test without repeated results and without `dof` | error naming the field; the last says that the significance test has no degrees of freedom | |
| validation of the GUM result with `validation_ndig` 0 | error naming the field | error |

Four of these outcomes were added with this record. Before it, a t input with ν ≤ 2 and a model such as 1/X
across zero gave a Monte Carlo standard uncertainty without any warning (3.16 for a t₂ input of scale 1 with
2 × 10⁵ trials; 156 for 1/X); magnitudes near 10^±150 gave an infinite or a zero standard uncertainty; \|x\| at 0
gave u = 0 from the law of propagation without a warning; and identical interlaboratory results gave
s_L = 1.2 × 10⁻¹⁶ and h = 0.94 for every laboratory from the rounding of the general mean. None of the 1841
reference values that the library had then was affected: the library ran unchanged.

Ten rows of the table were added or changed with D145 (research log): the two on the higher-order terms and on
ν_eff = 0, the correlation matrix in a project without the Monte Carlo method, the beta distribution, the two on
scales, the two on the global risks, and those on the top-down evaluation and on the validation. Before it the
program returned a number without a warning for the coverage factor of the first of these rows (k = 12.7 for
95 %), for the correlation matrix, for the beta distribution, in the two rows on scales and in the first row on
the global risks; it stopped with a panic for ν_eff = 0, for the fields of the top-down evaluation and for
`validation_ndig` 0. `known-limitations-0.1.5.md` shows each of these with the smallest input found, and
`known-limitations.md` what remains. `project/tests/robustness.rs` had 53 tests then (24 before D145); the tests
of the global risks are in `core/tests/global_risks.rs` and those of the posterior conformance probability in
`core/tests/posterior_conformance.rs`.

Nineteen rows were added or changed with D153: the t input with ν ≤ 2 and with ν < 1, the terms of higher order,
the three on the effective degrees of freedom, the pair of quantities given twice, r close to ±1, the contributions
that cancel, the adaptive procedure, the result that is not validated and the comparison that is not decided, the
estimate outside a bound, the CMC, the two on the distance of the limits from zero and the three on several
output quantities. Before it the program returned in these rows a result that was wrong or incomplete without a
warning that says so; in the row of the t input with ν ≤ 2 it was the warning that was wrong, given also for a
model whose output has a finite variance (atan X); and in the row of the comparison it was the verdict: an
exactly linear model with the shortest coverage interval and 10⁶ trials was reported as not validated for 16
of the seeds 1 to 20, from the dispersion of the Monte Carlo endpoints alone (JCGM 101 8.2 asks for a numerical
accuracy of one fifth of the tolerance, 9.2.3.4 names the cause), and is now reported as not decided for all
twenty. In addition the program could refuse a valid input with r = ±1 for a variance that rounding had made
negative. `known-limitations-0.1.6.md` shows every case with the smallest input found, and
`known-limitations.md` what remains. `project/tests/robustness.rs` had 87 tests then; `kapsam run --strict` (exit
status 1 for a result with a warning, with an estimate outside its bounds, or with a comparison that does not
validate it, be it not validated or not decided) is tested in `cli/tests/strict.rs`.

Nine rows were added or changed with D157: the model without a finite value near the estimates, the rounded
model value, the t input with ν ≤ 2 in a model that oscillates, the curvature that cancels, the correlation
matrix with a coefficient next to ±1, the two on the comparison where the Monte Carlo standard deviation does not
measure the output quantity and where the output quantity is constant, the search for the guard band in the
row on the distance of the limits from zero, and the terms of higher order that make the variance negative. Before it the program returned a result without a warning that says
so in the first two of these rows; the build of D153 did not give `infinite_variance_input` in the third, which
release 0.1.6 gives for every t input with ν ≤ 2; the program gave `zero_sensitivity` in the fourth, where the
output quantity is constant and u_c = 0 is the result; it refused a valid matrix in the fifth and stopped with an
error for a guard band that exists in the last; and in the two rows on the comparison the verdict came from a
tolerance without a meaning: validated with a tolerance of 5 where u_c(y) = 1.11, and not validated for
endpoints that differ by 4.4 × 10⁻¹⁶. `known-limitations-0.1.6.md` shows these as items A8 to A11 and row A2.9. The ninth row is not an item of
that record: the program stopped with an error there before as well, and the error named the correlation
coefficients in a project that has none. `project/tests/robustness.rs` has 102 tests.

## 2. Warnings of the Monte Carlo method

**Inputs.** A t-distribution with ν degrees of freedom has a variance only for ν > 2 and a fourth moment only for
ν > 4. The standard uncertainty of the Monte Carlo method is the standard deviation s of the M model values, and
s² is a mean of squares. If a t-distributed input dominates, the squares have tail index ν/2:

- ν > 4: the central limit theorem holds for s² and s converges to σ as M^(−1/2);
- ν = 4: the same up to a factor that grows as √(log M) (no warning);
- 2 < ν < 4: s² is attracted to a stable law of index ν/2, and the typical deviation of s from σ (measured, for
  example, by the interquartile range between runs) falls as M^(−(1 − 2/ν)), that is M^(−1/3) for ν = 3
  (`slow_convergence_input`). The variance of s² is infinite; the variance of s is finite, because E s² = σ², but it
  is dominated by rare runs, and the root-mean-square deviation of s falls only as M^(−(ν − 2)/4);
- ν ≤ 2: σ does not exist and s grows with M (`infinite_variance_input`).

The mean (for ν > 2) and the quantiles, hence the estimate and the probabilistically symmetric coverage interval,
converge as M^(−1/2) in all these cases. The endpoints of the shortest coverage interval converge more slowly, as
M^(−1/3), for any output whose shortest interval does not start at a bound of its distribution: they are located by
minimising the width of an interval over the sorted values, an estimator with cube-root asymptotics (Kim and
Pollard, Ann. Statist. 18 (1990) 191–219). This is why the closed-form test resolves them less well than the other
statistics (`analytical-mc.md`).

**Model values.** Heavy tails can also come from the model. For M independent values with excess kurtosis κ the
standard error of s is about s·√((κ + 2)/(4M)). The program computes it with the sample kurtosis and warns when it
exceeds 1 % of s (`imprecise_standard_uncertainty`). For a normal output the standard error is 0.07 % with the
default M = 10⁶ and reaches 1 % only below 5000 trials, where the warning is a statement about M; with M = 10⁶ it
needs κ > 398. Where the fourth moment does not exist the sample kurtosis grows with M and the formula
understates the real dispersion; this is why the inputs are tested separately.

**Library.** With its own seeds, 11 of the 284 projects carry a warning of the Monte Carlo method:

| Projects | Input | Warning |
|---|---|---|
| EA-4/02 S6 (power sensor), S12 (water meter) | Type A evaluation of three observations, ν = 2 | `infinite_variance_input` (excess kurtosis of the model values 3.5 × 10⁵ and 1.1 × 10⁵ with 10⁶ trials; the sample-based warning, which would state a standard error of u of about 30 % and 17 % and ask for more trials, is not given beside it: more trials do not help) |
| EA-4/02 S7; M3003 K2, K3 (two projects); NIST TN 1900 E11, E13 (two projects) | t-distribution with ν = 3 | `slow_convergence_input` |
| JCGM 102 9.4 (two projects) | joint t-distribution of V, I, φ with ν = 3 | `slow_convergence_input` |

None of these projects has a Monte Carlo standard uncertainty among its reference values: those of JCGM 102 9.4
and of TN 1900 E11 and E13 were withdrawn as reference values (finding F102; `heavy-tail-targets.md`), the others
are compared with the printed GUM results only. The sample-based warning alone would have found the two ν = 2 projects and none of the ν = 3
projects (their standard errors by the formula are 0.8 % at most).

## 3. Convergence rates measured

`tools/research/heavy_tail_convergence.py` (NumPy only, independent of the program) draws R samples of M values
of a t-distributed quantity and reports the spread of three summaries between the samples, measured by the
interquartile range divided by 1.349, and the exponent of the fitted power law.

R = 200 samples for each ν and M (PCG64 seeded with the triple: index of ν, index of M, sample). Spreads are relative to σ = √(ν/(ν − 2)), and to the scale for ν = 2.

| ν | summary | M = 10^4 | M = 10^5 | M = 10^6 | M = 10^7 | fitted exponent | theory |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 | mean | 3.07e-02 | 1.16e-02 | 3.99e-03 | 1.35e-03 | −0.453 | −0.5 (log factor) |
| 2 | standard deviation | 6.33e-01 | 5.06e-01 | 4.55e-01 | 4.19e-01 | −0.058 | grows |
| 2 | 97.5 % quantile | 1.34e-01 | 4.78e-02 | 1.56e-02 | 4.11e-03 | −0.503 | −0.500 |
| 2 | median s (σ does not exist) | 3.14 | 3.48 | 3.73 | 4.05 | | |
| 3 | mean | 1.01e-02 | 3.38e-03 | 9.48e-04 | 3.36e-04 | −0.498 | −0.500 |
| 3 | standard deviation | 3.79e-02 | 1.90e-02 | 8.85e-03 | 3.20e-03 | −0.355 | −0.333 |
| 3 | 97.5 % quantile | 4.61e-02 | 1.67e-02 | 4.17e-03 | 1.52e-03 | −0.505 | −0.500 |
| 3 | median s / σ | 0.9855 | 0.9916 | 0.9959 | 0.9980 | | |
| 3.5 | mean | 1.05e-02 | 3.07e-03 | 1.04e-03 | 3.21e-04 | −0.502 | −0.500 |
| 3.5 | standard deviation | 2.35e-02 | 8.62e-03 | 3.65e-03 | 1.43e-03 | −0.402 | −0.429 |
| 3.5 | 97.5 % quantile | 4.14e-02 | 1.30e-02 | 4.53e-03 | 1.50e-03 | −0.478 | −0.500 |
| 3.5 | median s / σ | 0.9982 | 0.9982 | 0.9994 | 0.9998 | | |
| 4 | mean | 1.03e-02 | 3.31e-03 | 1.08e-03 | 2.82e-04 | −0.517 | −0.500 |
| 4 | standard deviation | 1.63e-02 | 7.18e-03 | 2.30e-03 | 8.22e-04 | −0.439 | −0.5 (log factor) |
| 4 | 97.5 % quantile | 4.74e-02 | 1.44e-02 | 3.68e-03 | 1.23e-03 | −0.535 | −0.500 |
| 4 | median s / σ | 0.9967 | 1.0003 | 0.9998 | 1.0000 | | |
| 5 | mean | 1.02e-02 | 3.30e-03 | 1.08e-03 | 3.01e-04 | −0.508 | −0.500 |
| 5 | standard deviation | 1.18e-02 | 4.53e-03 | 1.30e-03 | 4.52e-04 | −0.479 | −0.500 |
| 5 | 97.5 % quantile | 3.92e-02 | 1.48e-02 | 4.01e-03 | 1.29e-03 | −0.502 | −0.500 |
| 5 | median s / σ | 0.9982 | 0.9996 | 1.0000 | 1.0000 | | |
| 8 | mean | 1.15e-02 | 2.74e-03 | 9.11e-04 | 3.43e-04 | −0.506 | −0.500 |
| 8 | standard deviation | 8.06e-03 | 3.21e-03 | 9.02e-04 | 3.01e-04 | −0.483 | −0.500 |
| 8 | 97.5 % quantile | 3.52e-02 | 1.23e-02 | 3.53e-03 | 9.84e-04 | −0.520 | −0.500 |
| 8 | median s / σ | 0.9999 | 1.0004 | 1.0001 | 1.0000 | | |
| ∞ (normal) | mean | 9.48e-03 | 3.35e-03 | 9.30e-04 | 2.96e-04 | −0.507 | −0.500 |
| ∞ (normal) | standard deviation | 7.08e-03 | 2.24e-03 | 7.69e-04 | 2.27e-04 | −0.495 | −0.500 |
| ∞ (normal) | 97.5 % quantile | 2.71e-02 | 9.45e-03 | 2.42e-03 | 9.66e-04 | −0.494 | −0.500 |
| ∞ (normal) | median s / σ | 1.0008 | 0.9999 | 1.0000 | 1.0000 | | |

- For ν = 3 the standard deviation of 10⁶ values varies between samples by 0.89 % of σ, about twelve times the
  0.077 % of a normal quantity, and ten times more trials reduce it to 0.32 %, not to 0.28 %. The fitted exponent
  is −0.355 against −1/3; for ν = 3.5 it is −0.40 against −0.43; for the standard deviation with ν ≥ 5, and for
  the mean and the quantile of every ν > 2, it is −0.5 within 0.04.
- The distribution of s is skewed for ν = 3: the median of s is below σ (0.4 % at M = 10⁶) while rare samples
  lie far above it. This is how single seeds of JCGM 102 9.4 give u(R) = 0.249 Ω where most give 0.13 Ω.
- For ν = 2 the spread of s between samples does not decrease and the median of s grows with M.
- For ν = 4 the standard deviation of 10⁶ values varies by 0.23 %, three times the normal case: the boundary
  case needs no warning for two significant digits.

**Correlation coefficients.** A correlation coefficient is bounded, so its variance is finite for any input. It
converges no faster for that: the sample covariance of two quantities that share a heavy-tailed input contains the
same mean of squares. With `--correlation` the script measures the spread of the sample correlation coefficient of
Y₁ = X + E₁ and Y₂ = X + E₂, where X has unit variance and E₁, E₂ are independent standard normal (exact value 0.5),
between 200 samples (PCG64 seeded with the triple: 100 + index of ν, index of M, sample):

| distribution of X | M = 10^4 | M = 10^5 | M = 10^6 | M = 10^7 | fitted exponent | theory |
|---|---:|---:|---:|---:|---:|---:|
| t, ν = 3 | 2.30e-02 | 8.70e-03 | 4.21e-03 | 1.97e-03 | −0.351 | −0.333 |
| normal | 7.24e-03 | 2.37e-03 | 6.95e-04 | 2.48e-04 | −0.493 | −0.500 |

With a t₃ input the correlation coefficient from 10⁶ trials varies between samples by 0.004, six times the normal
case, and ten times more trials reduce the spread by a factor of 2.1, not 3.2. The Monte Carlo correlation
coefficients of JCGM 102 Example 9.4 are therefore no better suited as reference values than its standard
deviations.

**Denominators.** A model that divides by a quantity whose probability density is not zero at zero has, strictly,
an output without a mean or a variance, whatever the distribution of the inputs. Both examples with t₃ inputs
divide by such a quantity. `tools/research/denominator_sign.py` (NumPy and SciPy, independent of the program)
computes from the data of the two library projects the probability per trial that a denominator is zero or has
the wrong sign:

| example | event | probability per trial | expected number in 10⁷ trials |
|---|---|---:|---:|
| JCGM 102 Example 9.4 | I ≤ 0 (t with ν = 3, mean 19.661 mA, scale 0.00998 mA) | 1.44e-10 | 0.001 |
| NIST TN 1900 E13 | T₁ − T₀ ≤ 0 (difference of two t with ν = 3, mean 84.95 K) | 4.6e-11 | 0.0005 |
| NIST TN 1900 E13 | L₀ ≤ 0 (t with ν = 3, mean 1.4999 m, scale 5.77e-05 m) | 6.3e-14 | 6e-07 |

With normal inputs of the same standard deviations the probabilities are below 10^(−280 000). The division
therefore has no effect on a run of 10⁶ or 10⁷ trials: the slow convergence of the two examples comes from the
tails of the t₃ inputs in the numerators and denominators near their estimates, not from trials near a pole.

The short version of this experiment (R = 100, M up to 10⁶, with `--correlation`) and the script of the
denominators run in continuous integration with `--check`.

## 4. Limits

- The warnings of the Monte Carlo method concern the standard uncertainty. No test is made of whether a coverage
  interval is meaningful for a multimodal or a discrete output.
- `unseen_dependence` probes each input at ±1 standard uncertainty about the estimates, one at a time;
  `beyond_second_order` (and `not_linear` for an implicit model with several outputs) also probes every pair of
  inputs with equal and with opposite signs (up to 48 inputs) and, with three or more inputs that have an
  uncertainty, all of them together and fifteen further fixed patterns of signs. These are probes, not bounds: a term that vanishes in all these directions, or a dependence that
  appears only beyond one standard uncertainty, is not seen; the comparison with the Monte Carlo method
  (JCGM 101 clause 8) is the general test.
- `undefined_near_estimates` evaluates the model at one and at half a standard uncertainty from the estimates, in
  the directions of `beyond_second_order`. A model that loses its value farther out (ln X with u(x) = 0.9 x), or
  whose domain ends exactly one standard uncertainty away at a point where it still has a value (√X with
  u(x) = x), is not named by it; both carry `nonlinear_estimate`, and the Monte Carlo method stops at a trial
  without a model value.
- `model_rounding` is a bound of the first order on the rounding of the arithmetic of the expression, with one
  unit in the last place for each library function. It is a bound and not the error: a model can be more
  accurate than it says.
- The warning for a t input with ν ≤ 2 reads the growth of the model up to 10¹² scale parameters from the
  estimate; a model that starts to grow beyond that is not found by it. A model that divides by a quantity
  whose density is not zero at zero has no variance, and a warning appears only when the sample shows it
  (`known-limitations.md`, row 11.2).
- Correlated inputs are sampled as jointly Gaussian or, for indications, jointly t-distributed. Other joint
  distributions (copulas) are not supported; the program refuses instead of approximating.
- The tests of this record are cases chosen by reasoning about where the methods break down. They are not a
  search of the input space by random or adversarial testing, and they do not replace a review of the code by a
  second person.
