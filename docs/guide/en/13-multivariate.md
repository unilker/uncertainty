# 13. Several output quantities (JCGM 102)

Many measurements give more than one result from the same input quantities. Examples are the resistance and
reactance of an impedance, the magnitude and phase of a complex quantity, and several temperatures measured
with one calibrated thermometer. Their estimates are correlated, and a later calculation that uses them needs
the covariances as well as the standard uncertainties. The `multivariate` section implements JCGM 102:2011
(GUM Supplement 2) for this purpose. It is validated against the examples of clauses 6, 7 and 9 of that
Supplement (library projects `jcgm102-*`).

## 13.1 Models

- **Explicit model** Y = f(X): each output has its own measurement function, as in `model`.
- **Implicit model** h(Y, X) = 0 (`"implicit": true`): each output has an equation in the inputs and the
  outputs that equals zero, together with a starting value. The program solves the equations by Newton's
  method, using exact derivatives. An example is the resistance thermometer, R₀(1 + Aθ + Bθ²) − r R_S = 0,
  which need not be rewritten as a formula for θ (9.5.2.4 note).

Input quantities are specified as in a model project. In addition, inputs can come from a series of n sets
of simultaneous indication values (`indications`, 5.3.2). Their estimates are the averages. The matrix M of
sums of squares and products gives the covariance matrix:

- for the GUM framework, U_x = M/(n(n − 1)) (`"covariance": "mean"`), or the covariance matrix of the
  multivariate t-distribution, M/((ν − 2)n) with ν = n − N (`"covariance": "t"`, 9.4.2.5);
- for the Monte Carlo method, draws from the multivariate t-distribution t_ν(x̄, S/n) with S = M/ν (5.3.2.4).

The expressions may use `atan2(y, x)`, the four-quadrant inverse tangent. It gives the phase of a complex
quantity in (−π, π] (9.3.1.1 note).

## 13.2 GUM uncertainty framework (clause 6)

U_y = C_x U_x C_xᵀ, where C_x is the m × N matrix of sensitivity coefficients ∂f_j/∂X_i (formula 3). For an
implicit model, C_y U_y C_yᵀ = C_x U_x C_xᵀ with C_y = ∂h/∂Y and C_x = ∂h/∂X (formula 8). The program
obtains the sensitivities ∂Y/∂X = −C_y⁻¹ C_x by solving the linear system, not by inverting C_y (Annex B).

The report gives:

- the estimates and their standard uncertainties;
- the correlation matrix;
- the sensitivity matrix;
- two 95 % coverage regions for the Gaussian distribution N(y, U_y) (6.5):
  - the **hyper-ellipsoid** (η − y)ᵀ U_y⁻¹ (η − y) ≤ k_p², with k_p² the p-quantile of χ²_m (Table 1:
    2.45 for m = 2);
  - the **hyper-rectangle** y_j ± k_q u(y_j), whose m intervals each have coverage probability
    q = 1 − (1 − p)/m (Table 2: 2.24 for m = 2). This region has coverage probability at least p.

For two outputs the areas of both regions are given as well.

The elements of U_y are sums of products that can cancel (Y = X₁ − X₂ with r(X₁, X₂) = 1). They are formed as
for one output quantity (3.4): each product without rounding error, the sum without rounding between its
terms. U_y is then symmetric by construction, and a variance is not negative by the rounding of its terms.

**Warnings.** The law of propagation is of the first order here; JCGM 102 gives no higher-order terms. What it
cannot see is reported for each output with the warnings of a model with one output quantity (3.9), each
message beginning with the name of the output: `zero_sensitivity`, `nonlinear_estimate`, `unseen_dependence`,
`beyond_second_order` and `cancellation`. An implicit model has no expression for Y_j that could be
differentiated twice. It is solved one standard uncertainty away from the estimates instead, in the same
directions (each input, pairs of inputs, all together), and each output is compared with what its sensitivity
coefficients give; a difference above a tenth of u(y_j), or any difference where u(y_j) = 0, is reported as
`not_linear`. In the machine-readable results the warnings are `multivariate.gum.warnings`, each with `output`,
`code` and `message`; the messages name the standard uncertainty of the output, u(Y_j). The remedy is the Monte
Carlo method, except for `cancellation` (3.9), which asks for the correlation coefficients or the form of the
model to be checked. The coordinate transformation of JCGM 102 9.3 shows them: at the point (0.001, 0) with
u = 0.01 the magnitude carries `nonlinear_estimate` and `beyond_second_order`, the phase `zero_sensitivity` and
`unseen_dependence`, and the Monte Carlo method validates neither coverage region.

## 13.3 Monte Carlo method (clause 7)

The same draws of the inputs are evaluated for all outputs, so the correlations between the outputs follow
directly from the draws. The estimate and the covariance matrix are the average and the sample covariance
matrix of the draws (7.6). The coverage factors are found as follows:

- **k_p** (7.7.2): each draw is transformed to ẙ_r = L⁻¹(y_r − y), with U_y = LLᵀ. k_p is the distance
  |ẙ_r| that a fraction p of the draws does not exceed.
- **k_q** (7.7.3): the same, with the distance max_j |y_j,r − y_j|/u(y_j).
- **smallest coverage region**, for two outputs (7.7.4): the area is approximated on a 100 × 100 mesh.
- **coverage of the GUM regions**: the fraction of the Monte Carlo draws that falls inside them.

The adaptive procedure (7.8.3) runs at least eleven batches of max(10⁴, 100/(1 − p)) trials each. It stops
when twice the standard deviation of the average of the batch results is within the numerical tolerance for
every result: the estimates, the standard uncertainties, the largest eigenvalue of the correlation matrix, k_p
and k_q. A `max_trials` that does not allow eleven batches is an error; a procedure that stops because a
further batch would exceed `max_trials`, before the results have stabilized, gives the warning
`not_converged` (4.6).

## 13.4 Validation (clause 8)

When both methods are run with the same coverage probability, the GUM results are compared with the Monte
Carlo results (8.3). The quantities compared are y_j, u(y_j), λ_max of the correlation matrix, k_p and k_q. The
tolerances are formed from the Monte Carlo values with `validation_ndig` significant digits (default 2).

As for one output quantity (4.4), a difference is compared with its tolerance given the standard error that
the trials leave in the Monte Carlo result; JCGM 102 8.3 note 3 asks for Monte Carlo results to one fifth of
the tolerances. The standard errors are found from blocks of the draws: each block is summarized as the whole
run is, and the standard deviation of the block results divided by the square root of their number is the
standard error (up to 64 blocks of at least 100/(1 − p) draws; with fewer than eight such blocks there is no
standard error, and nothing is decided). The table of the report gives the difference, the tolerance, the
standard error and the outcome of every comparison — within the tolerance, beyond it, or not decided — and
the report states the verdict for the hyper-ellipsoid and for the hyper-rectangle: validated, not validated or
inconclusive. The verdict for a region covers the estimates, the standard uncertainties and λ_max as well as
its coverage factor. In the additive model with a rectangular common effect (9.2.3), for example, the
estimates, uncertainties and correlation agree, but neither coverage region does: the GUM k_p of 2.45 compares
with 2.38 from the Monte Carlo method.

The results are stated as for one output quantity: those of the GUM uncertainty framework, and beside them
those of the Monte Carlo method where it does not validate them, with the warning `not_validated`
(`multivariate.gum.warnings`, with `"output": null`), which names the quantities that differ and cites the
advice of JCGM 102 8.1 to consider the Monte Carlo results. A comparison that is inconclusive leaves the
results of the GUM uncertainty framework standing and gives the warning `validation_inconclusive`, which names
the quantities not decided and estimates the number of trials at which a verdict is expected (these standard
errors fall as M^(−1/2)); it advises that number as a fixed number of trials or fewer significant digits.
`kapsam run --strict` ends with exit status 1 for either, as for any other warning.

## 13.5 Points to note

- When an output depends exactly on the others, U_y is singular and no hyper-ellipsoid exists. An example is
  Z² = R² + X² for the impedance (9.4.2.3 note 2). The same holds when the law of propagation gives an output
  a standard uncertainty of zero. The program then reports the singularity rather than a coverage factor
  (`k_ellipsoid` is `null`), leaves k_p out of the comparison and states the hyper-rectangle. A covariance
  matrix that is singular for the GUM uncertainty framework only leaves the hyper-ellipsoid of the Monte Carlo
  method in place.
- With few indication values the multivariate t-distribution has heavy tails. For ν < 4 the Monte Carlo
  standard deviations and correlations converge as M^(−(1 − 2/ν)) instead of M^(−1/2): in 9.4 (ν = 3), the
  seeds 1–6 give u(R) between 0.128 Ω and 0.136 Ω with 10⁶ trials, and single seeds give much more (0.249 Ω
  with seed 207). The program names the inputs in a warning (4.6); for ν ≤ 2 the covariance matrix does not
  exist.
- Near a singularity of the model, the GUM results can be wrong by orders of magnitude, as for the phase of a
  complex quantity close to zero (9.3). Ellipses and rectangles are then not suitable coverage regions
  (9.3.4.4).
- Findings in the Supplement are recorded in the research log (F50, F51):
  - the matrices printed in the 7.7.2 example are the transposes of the Cholesky factor and of its inverse;
  - set 6 of Table 8 is the rounded average of sets 1 to 5.
