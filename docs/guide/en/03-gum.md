# 3. The GUM uncertainty framework

This chapter summarises the evaluation of measurement uncertainty according to JCGM 100:2008 (the GUM), as
implemented in the program. Clause numbers refer to the GUM unless stated otherwise.

## 3.1 Measurand and measurement model

The first step is to define the **measurand** — the quantity intended to be measured — and to express it by a
**measurement model**

$$Y = f(X_1, X_2, \dots, X_N),$$

where the input quantities Xᵢ include everything that influences the result: readings, calibration values,
corrections for systematic effects, reference values, physical constants (GUM 4.1). A correction whose best
estimate is zero is still an input quantity, because its uncertainty contributes to that of Y.

In a project file the model is typed as a formula:

```json
"output": { "name": "c_Cd", "unit": "mg/L", "expression": "1000 * m * P / V" }
```

Expressions may use `+ - * /`, powers (`^` or `**`, or `pow(x, y)`), parentheses, the constant `pi`, and the
functions `sqrt`, `exp`, `ln`, `log10`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `sinh`, `cosh`, `tanh`,
`abs` and the four-quadrant inverse tangent `atan2(y, x)`. Names may contain letters of any alphabet, digits and `_` (e.g. `ρ_a`, `dV_cal`). Long models are
easier to read with **intermediate quantities**, which are expanded into the model symbolically (no
approximation is involved):

```json
"intermediates": [ { "name": "V", "expression": "V_nom + dV_cal + dV_rep + dV_temp" } ]
```

## 3.2 Standard uncertainties of the inputs

Each input quantity is described by a probability distribution that expresses the available knowledge about it;
its estimate xᵢ is the expectation and its **standard uncertainty** u(xᵢ) the standard deviation of that
distribution (GUM 4.1.6, 3.3.5).

### Type A evaluation

For n independent observations q₁ … qₙ of a quantity under the same conditions (GUM 4.2):

$$\bar q = \frac{1}{n}\sum q_k,\qquad s(q) = \sqrt{\frac{\sum (q_k-\bar q)^2}{n-1}},\qquad u(\bar q) = \frac{s(q)}{\sqrt n},\qquad \nu = n-1.$$

If the standard deviation is known from an earlier, larger study (a pooled standard deviation s_p with ν_p
degrees of freedom), the uncertainty of the mean of the current n observations is s_p/√n with ν_p degrees of
freedom (GUM 4.2.4). In the program: `"type": "type_a", "observations": [...]` or
`"type": "type_a_pooled", "mean": ..., "pooled_sd": ..., "pooled_dof": ..., "n": ...`.

### Type B evaluation

Other information — certificates, specifications, handbooks, experience — is converted to a standard
uncertainty through an assumed distribution (GUM 4.3). With a the half-width of the limits:

| Information | Distribution | Standard uncertainty | `type` |
|---|---|---|---|
| expanded uncertainty U with coverage factor k (certificate) | normal | U/k | `normal` with `expanded`, `k` |
| standard uncertainty stated | normal | u | `normal` with `sd` |
| limits ±a, every value equally probable | rectangular | a/√3 | `rectangular` |
| limits ±a, values near the centre more probable | triangular | a/√6 | `triangular` |
| limits ±a, flat top of half-width βa | trapezoidal | a√((1 + β²)/6) | `trapezoidal` (`beta`) |
| limits ±a known only to ±d | curvilinear trapezoid (JCGM 101 6.4.3) | √(a²/3 + d²/9) | `curvilinear_trapezoid` (`d`) |
| sinusoidal variation between ±a (e.g. cyclic temperature, RF mismatch) | arc sine (U-shaped) | a/√2 | `arcsine` |
| t-distributed knowledge (scale s, ν degrees of freedom) | scaled and shifted t | s (GUM framework) | `t` |
| non-negative quantity with known expectation only | exponential | equal to the expectation | `exponential` |
| non-negative quantity, shape α and scale θ | gamma | √α · θ | `gamma` |
| exactly known (defined constant) | — | 0 | `constant` |

Limits can be entered as `"lower"`/`"upper"` or as `"value"`/`"half_width"`.

**Reliability of a Type B uncertainty.** If the standard uncertainty itself is only known to a relative
precision Δu/u, assign the degrees of freedom ν ≈ ½ (Δu/u)⁻² (GUM G.4.2): 10 % → ν = 50, 25 % → ν = 8,
50 % → ν = 2. In a project file this is the field `"dof"` of the input.

## 3.3 Sensitivity coefficients

The sensitivity coefficient cᵢ = ∂f/∂Xᵢ, evaluated at the estimates, converts the uncertainty of an input into
a contribution to the uncertainty of the output (GUM 5.1.3). The program differentiates the model
**symbolically**, so the coefficients are exact (spreadsheet methods such as Kragten's use finite differences,
which differ slightly for non-linear models; see the notes of QUAM A4 and A5). The symbolic expression of each
coefficient is included in the JSON results.

**Kragten view.** Many published examples (EURACHEM/CITAC QUAM in particular) were computed with Kragten's
spreadsheet method (QUAM Appendix E.2), which replaces the derivative by the finite difference
Δᵢ = f(…, xᵢ + u(xᵢ), …) − f(x). With `"gum": { "kragten": true }` the program adds this column to the budget
and reports the Kragten u_c next to the exact first-order value. For the QUAM spreadsheet examples (A1–A5) it
reproduces the printed values to all printed digits, which shows that the small differences between those values
and the exact law of propagation come only from the finite differences.

For a pure product or quotient Y = c · X₁^{p₁} X₂^{p₂} ⋯ the relative uncertainties combine directly:
(u(y)/y)² = Σ pᵢ² (u(xᵢ)/xᵢ)² (GUM 5.1.6).

## 3.4 The law of propagation of uncertainty

For a model that is sufficiently linear over the range of the input uncertainties (GUM 5.1.2, 5.2.2):

$$u_c^2(y) = \sum_{i=1}^{N} c_i^2\,u^2(x_i) + 2\sum_{i=1}^{N-1}\sum_{j=i+1}^{N} c_i c_j\, u(x_i)\,u(x_j)\, r(x_i,x_j).$$

The **uncertainty budget** lists for each input the contribution uᵢ(y) = cᵢ u(xᵢ) and its share of the
combined variance, uᵢ²(y)/u_c²(y). The largest shares show where an improvement of the measurement is worth the
effort. Where the project gives units, the budget shows the unit of each input, the unit of each sensitivity
coefficient (output unit divided by input unit, for example (mg/L)/mg; the output unit for an input with the
unit one, `"unit": "1"`) and, in the heading of the contributions, the output unit. The JSON results give them
as `unit` and `sensitivity_unit` of each line of the budget. An input without a unit is not taken as
dimensionless: its sensitivity coefficient is shown without a unit.

**Correlations.** Inputs that depend on common effects (the same balance, the same reference standard, a
common temperature) are correlated. Enter the correlation coefficients in `"correlations"`. Often a correlation
is better removed by modelling the common effect explicitly as an input quantity of its own — the IDMS example
(QUAM A7) does this with the mass-bias factors. The coefficients must form a correlation matrix (positive
semi-definite within 10⁻¹², for coefficients given to a few digits); a matrix that is not one, or a pair given
twice with different values, is an error. The check takes a coefficient next to ±1 as it is given, as the Monte
Carlo method does (4.1).

**Contributions that cancel.** With r = ±1 two contributions can cancel: Y = X₁ − X₂ with equal uncertainties
has u_c(y) = 0. The program forms the products of the sum above without rounding error and adds them without
rounding between them, so that a small third contribution is not lost beside two large ones that cancel. What
remains is the rounding of the contributions cᵢu(xᵢ) themselves; when fewer than six significant digits of
u_c(y) are left, the result carries the warning `cancellation` with the number of digits that remain. A sum that
is exactly zero carries no warning: u_c(y) = 0 is then the result of the law of propagation for the numbers
given, and a standard uncertainty of zero is itself a sign to look at (6.5).

## 3.5 Non-linear models and second-order terms

When the model is significantly non-linear, the first-order law of propagation can be inadequate. The GUM
(note to 5.1.2) gives the most important second-order terms for independent, normally distributed inputs:

$$u_c^2(y) = \sum_i c_i^2 u^2(x_i) + \sum_i\sum_j \left[\tfrac12\left(\frac{\partial^2 f}{\partial x_i\,\partial x_j}\right)^2 + \frac{\partial f}{\partial x_i}\frac{\partial^3 f}{\partial x_i\,\partial x_j^2}\right] u^2(x_i)\,u^2(x_j).$$

These terms matter in particular when a **sensitivity coefficient is zero** at the estimates although the input
has an uncertainty — typically a product of two quantities whose expectations are zero, such as a temperature
deviation and a difference of expansion coefficients (GUM H.1, EA-4/02 S4 and S13, JCGM 101 9.3). The
first-order result then ignores the contribution entirely. **The program detects this case:** when an uncertain
input has a zero sensitivity coefficient but contributes through second-order terms, the report warns and states
the share of the variance the first-order evaluation misses (12 % in GUM H.1). Enable the terms with
`"gum": { "higher_order": true }`; the program then warns that the note assumes Gaussian inputs. In such cases the
Monte Carlo method (chapter 4) is the reliable check.

**The estimate.** Amendment 1 of the GUM (JCGM 100:2008/Amd.1:2026) adds note 1 to 4.1.4: when the nonlinearity is
significant, the second-order term of the Taylor series must also be added to the estimate,

$$y = f(x_1, \dots, x_N) + \tfrac12\sum_i\sum_j \frac{\partial^2 f}{\partial x_i\,\partial x_j}\,u(x_i, x_j),$$

which is GUM Equation (H.10); for independent inputs only the terms ∂²f/∂xᵢ² u²(xᵢ) remain. The program always
evaluates this term (`second_order_estimate_term` in the JSON results). With `"higher_order": true` it adds the term
to y and centres the interval on the corrected estimate. Without it, the report warns when the term exceeds a tenth
of u_c(y). For the comparison loss δY = X₁² + X₂² of JCGM 101 9.4 the corrected estimate equals the analytic mean
(50·10⁻⁶ at x₁ = 0), where the first-order estimate 0 is invalid (JCGM 101 9.4.2.2.8). In GUM H.1 the term is zero,
as Amd.1 states.

**Correlated inputs.** The GUM gives the higher-order variance terms for independent inputs only, and GUM-5
Example 16 therefore does not apply them to correlated reflection coefficients. For normally distributed inputs with
covariance matrix Σ the same Taylor expansion gives

$$u_c^2(y) = \mathbf c^\top\Sigma\,\mathbf c + \tfrac12\,\mathrm{tr}\big((H\Sigma)^2\big) + \sum_{i,j,k,l} c_l\,f_{ijk}\,\Sigma_{li}\,\Sigma_{jk}$$

(Mana & Pennecchi, *Metrologia* 44 (2007) 246), with H the matrix of second derivatives and f_ijk the third
derivatives. The program uses it whenever `"higher_order": true`; for independent inputs it reduces to the 5.1.2
note. For the comparison loss with r = 0.9 it gives u = 67, 121 and 505·10⁻⁶ at x₁ = 0, 0.010 and 0.050, the
analytic values of GUM-5 Table 16.2.

**Where the series fails.** The terms of higher order are the next terms of a series, and they can be negative.
For Y = X − X³/6 at x = 0 with u(x) = 2 the first-order variance is 4 and the term with the third derivative is
−16: the sum is not a variance. The program then stops with an error that gives the two numbers. Such a model is
evaluated without `"higher_order": true`, where the warning `beyond_second_order` is given (3.9), and with the
Monte Carlo method.

## 3.6 Degrees of freedom and the Welch–Satterthwaite formula

The **effective degrees of freedom** of the combined standard uncertainty (GUM G.4.1, Eq. G.2b):

$$\nu_\text{eff} = \frac{u_c^4(y)}{\sum_i u_i^4(y)/\nu_i}.$$

Inputs with ν = ∞ (most Type B evaluations) contribute nothing to the denominator. By default the program
truncates ν_eff to the next lower integer before looking up the t-distribution, one of the two ways that the
GUM gives (G.4.1 note 1: interpolation or truncation); `"dof_rounding": "exact"` uses the fractional value.
Three details. A value that differs from an integer only by the rounding of the arithmetic (within 10⁻¹² of it,
such as 3.9999999999999996 for 4) is that integer, not the one below. A value below 1 is used as it is, since
truncation would give 0 degrees of freedom. And ν_eff is kept within the limits that hold for independent
components: not above Σνᵢ (Eq. G.2c) and not below the smallest νᵢ, or 1 where every input has at least one
degree of freedom. The formula leaves these limits only where correlated inputs with finite ν cancel in
u_c(y) — the case below, for which it is not valid and the program warns — and its value there (for example
ν_eff = 0.1, with a coverage factor of 1.7 × 10¹² at 95 %) would say nothing about the measurement.

**Correlated inputs.** Eq. G.2b assumes independent inputs. If two inputs with finite ν are correlated, the
program applies it anyway and warns. One case is handled exactly: inputs evaluated from the **same set of
data**, such as the means of paired indications of an analyte and its internal standard, form an *ensemble*
with a common ν. Declared in the model as `"ensembles": [["AE", "AISE"]]`, the ensemble counts as one
component of the denominator. Its variance is Σ_{i,j∈E} c_i c_j u(x_i, x_j), the covariances included, and its
degrees of freedom is the common ν (Willink, *Metrologia* 44 (2007) 340, §4.1.1). A single ensemble therefore
gives exactly its own ν, whatever the correlation. Correlations inside an ensemble, or between two inputs of
infinite ν, raise no warning. The library projects `gum5-e2-benzo-a-pyrene` and
`gum5-e2-benzo-a-pyrene-ensemble` show the difference: ν_eff = 5.2 against 2.1, k = 2.5 against 4.1.

## 3.7 Coverage factor and expanded uncertainty

The **expanded uncertainty** U = k u_c(y) defines an interval y ± U expected to contain a large fraction p of
the values that could reasonably be attributed to the measurand (GUM 6.2, 6.3).

* With `"coverage_probability": 0.95` (the default) k = t_p(ν_eff), the two-sided Student t quantile
  (GUM G.3, G.4). For ν_eff = ∞, k = 1.96.
* EA-4/02 uses p = 95.45 %, for which t(∞) = 2 exactly; its Table E.1 is reproduced by
  `"coverage_probability": 0.9545`.
* With `"coverage_factor": 2` the factor is fixed and the program states the corresponding coverage
  probability under the normal assumption (95.45 %).

**When the normal assumption fails.** If one non-Gaussian component dominates, the output distribution is far
from normal and k = 2 can be badly wrong. EA-4/02 (S9, S10) gives the rule for one or two dominant rectangular
contributions (trapezoidal output, k = 1.65 for one rectangular term, 1.83 for β = 0.33), but the general and
more reliable remedy is the Monte Carlo method, which gives the coverage interval directly.

UKAS M3003 (Appendix C) treats the common case of one dominant rectangular term, such as the resolution of a
digital indicator, with the other terms taken as normal. With `"dominant_rectangular": true` the program finds
the largest rectangular contribution u_R, sets u_N = √(u_c² − u_R²) and solves P(|R + N| ≤ k u_c) = p for the
convolution of the two distributions. This reproduces the table of M3003 C.7 for p = 95.45 %: k = 1.65 when
u_N = 0, 1.77 for u_N/u_R = 0.35, 1.90 for 0.70, and 2.00 when the rectangular term no longer dominates. The
report names the input and the ratio. In the example of M3003 C.5 (library project
`m3003-c5-dvm-dominant-rectangular`), the Monte Carlo interval agrees with the resulting y ± U.

## 3.8 Reading the budget

* A **share of variance** close to 100 % for one input means that the result is as good as that input; the
  others are irrelevant. Improving a 2 % contribution changes nothing.
* A **zero sensitivity coefficient** for an uncertain input is a warning sign: check whether second-order
  terms or the Monte Carlo method are needed (3.5). Where the second-order term vanishes as well although
  the model value changes when the input varies by one standard uncertainty (a kink such as |x| at 0, a step,
  x³ at 0), the program warns that the law of propagation does not see the contribution
  (`unseen_dependence`); only the Monte Carlo method evaluates it.
* **Contributions with a sign** (cᵢu(xᵢ) < 0) matter only through correlations; their squares add.
* **Effective degrees of freedom** below about 10 increase the coverage factor noticeably; more observations
  of the dominant Type A input reduce it.

Examples to study: QUAM A1–A3 (products and quotients), A7 (a large model with 33 inputs), GUM H.1
(degrees of freedom and 99 % coverage), EA-4/02 S4 and S13 (second-order terms), S12 (Welch–Satterthwaite).

## 3.9 Warnings of the GUM result

The law of propagation gives a number for every model that can be differentiated at the estimates. The
conditions under which that number is not to be relied on are reported with the result: in the report under
"Warnings", in the machine-readable results as `gum.warnings`, each with a `code` and a `message`.

| Warning (code) | Condition | What to do |
|---|---|---|
| `zero_sensitivity` | an input with an uncertainty has a sensitivity coefficient of zero at the estimates and the model is curved there; without the higher-order terms the message gives the share of the variance that the first-order evaluation misses (3.5) | enable the higher-order terms or use the Monte Carlo method |
| `zero_sensitivity` (with the higher-order terms) | u_c(y) comes from the higher-order terms alone: they have no degrees of freedom in the Welch–Satterthwaite formula, and the coverage factor is that of the normal distribution, which the output quantity need not follow | validate the coverage interval with the Monte Carlo method |
| `nonlinear_estimate` | the second-order term of the estimate exceeds a tenth of u_c(y) and the higher-order terms are not enabled (with them the term is part of the estimate, 3.5) | enable the higher-order terms or use the Monte Carlo method |
| `unseen_dependence` | the model value changes by more than a tenth of u_c(y) when an input varies by one standard uncertainty, but its first and second derivatives are zero at the estimates: a kink (\|x\| at 0), a step, x³ at 0 | use the Monte Carlo method |
| `beyond_second_order` | terms of the third or a higher order change the model value by more than a tenth of u_c(y) when inputs vary by one standard uncertainty, singly, in pairs or all together (X₁²·X₂ at zero: every first and second derivative vanishes, and u_c(y) = 0 with or without the higher-order terms) | use the Monte Carlo method; the higher-order terms of the GUM contain only a part of these terms |
| `cancellation` | contributions cancel through their correlation and fewer than six significant digits of u_c(y) remain (3.4) | check the correlation coefficients, or state the model in the quantity that does not cancel |
| `model_rounding` | the rounding error of the model value exceeds a tenth of u_c(y): large terms cancel in the model (X₁ − X₂ with estimates near 10¹⁵ u), or the estimates are so large against their uncertainties that floating-point numbers, which carry about 16 significant digits, do not resolve the uncertainties | state the model and the inputs in differences from a reference value; the message gives the size of the error, by which the estimate and the model values of the Monte Carlo method are uncertain |
| `undefined_near_estimates` | the model has no finite value at a point one standard uncertainty, or half of one, from the estimates, at values that the input quantities can take (√X or ln X with an estimate less than one standard uncertainty above zero; 1/X with the estimate one standard uncertainty from zero) | revise the model or the distributions of the inputs, for example with a distribution that is bounded; the law of propagation uses the model at the estimates only, and the Monte Carlo method stops at a trial without a finite model value |
| `higher_order_non_gaussian` | higher-order terms requested with inputs that are not normal (3.5) | validate with the Monte Carlo method |
| `welch_satterthwaite_correlated` | the Welch–Satterthwaite formula applied to correlated inputs with finite degrees of freedom (3.6) | the effective degrees of freedom are approximate |
| `estimate_outside_bounds` | the estimate lies outside the physical bounds given for the measurand (`lower_bound`, `upper_bound` of the output, 6.3b) | the interval y ± U is cut at the bounds or, where no part of it lies within them, not given; consider reporting the Monte Carlo result restricted to the bounds. Where the Monte Carlo method was not run and the estimate lies outside the bounds by more than U, the model and the bounds contradict each other: examine the model, the inputs and the bounds (a Monte Carlo run needs model values within the bounds and ends with an error without them) |
| `not_validated` | the Monte Carlo method was run and does not validate the coverage interval (4.4) | consider using the Monte Carlo result instead, as JCGM 101 8.1.1 advises; the statement of the result says so and gives that result |
| `validation_inconclusive` | the Monte Carlo method was run, and its trials do not decide whether the coverage interval is validated (4.4) | the message estimates the number of trials at which a verdict is expected: give that as a fixed number of trials, use the probabilistically symmetric interval where it is offered, or ask for fewer significant digits; the result of the GUM uncertainty framework stands |

`unseen_dependence` and `beyond_second_order` are found without derivatives, by evaluating the model one
standard uncertainty (and half of one) away from the estimates: for each input, for each pair of inputs with
both relative signs (up to 48 inputs with an uncertainty) and, with three or more such inputs, for all of them
together and for fifteen further fixed patterns of signs. They are probes, not proofs: a term that vanishes in
every direction examined is not found, and a model can be far from linear further out than one standard
uncertainty. The comparison with the Monte Carlo method (4.4) remains the check of the GUM result. For a model
with several output quantities the same warnings are given for each output, and `not_linear` for an implicit
model (13.2). `kapsam run --strict` ends with exit status 1 when a result carries one of these warnings (2.2).
