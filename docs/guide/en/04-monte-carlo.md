# 4. The Monte Carlo method

JCGM 101:2008 (GUM Supplement 1) replaces the propagation of *uncertainties* by the propagation of
*distributions*: values are drawn at random from the probability distribution of every input, the model is
evaluated for each draw, and the resulting values of the output describe its probability distribution. No
linearisation, no assumption of a normal output and no effective degrees of freedom are needed.

## 4.1 Steps (JCGM 101 clause 7)

1. Assign a probability distribution to every input quantity (the same information as in chapter 3; JCGM 101
   clause 6 gives the rules).
2. Choose the number of trials M.
3. Draw M vectors of input values; correlated Gaussian inputs are drawn jointly (Cholesky factor of the
   covariance matrix).
4. Evaluate the model for each vector.
5. From the M output values compute the estimate (mean), the standard uncertainty (standard deviation) and a
   coverage interval for the required coverage probability.

The program uses the random-number generator recommended by JCGM 101 (enhanced Wichmann–Hill, Annex C.3),
the Box–Muller transform for Gaussian values and the generators of Annex C for the other distributions. Every
run is **reproducible**: the seed (`"seed"`, default 1) and the number of trials are printed in the report.

### Type A inputs in the Monte Carlo method

For n observations JCGM 101 (6.4.9) assigns a scaled and shifted t-distribution with n − 1 degrees of
freedom, mean x̄ and scale s/√n. Its standard deviation is (s/√n)·√((n − 1)/(n − 3)), larger than s/√n, and for
n ≤ 3 its variance is infinite: the Monte Carlo standard deviation is then unstable although the coverage
interval is well defined (see EA-4/02 S6 in the library).

NIST TN 1900 uses another convention: it rescales the t-distribution so that its standard deviation equals
s/√n (scale s/√n · √((n − 3)/(n − 1))). The two conventions give different Monte Carlo results for the same
data. To reproduce TN 1900, enter the rescaled scale in a `t` input; since the GUM framework takes the scale
of a `t` input as its standard uncertainty, such projects run the Monte Carlo method only (TN 1900 E11 and
E13 in the library).

### Correlated inputs

Correlations are supported for Gaussian inputs. The program refuses to propagate correlations between
non-Gaussian inputs instead of silently ignoring them (JCGM 101 gives no general method; model the common
effect explicitly instead). The correlated inputs are drawn with the Cholesky factor of their correlation
matrix and then scaled with their standard uncertainties, so that neither a very small nor a very large
standard uncertainty costs digits. A coefficient of exactly ±1 makes one input a multiple of the other; a
coefficient close to it, such as 1 − 10⁻¹⁴, is used as given and not taken as 1. The limit is the rounding of
the factorization: a coefficient closer to ±1 than about 9 × 10⁻¹⁶ (for two quantities), which is ±1 to
fifteen significant digits, is sampled as ±1, and just above that limit the variance that the coefficient
leaves, 1 − r², is known to about 3 %. Where a result depends on so small a difference from ±1, the law of
propagation loses digits as well and says so with the warning `cancellation` (3.9).

## 4.2 Number of trials

* **Fixed:** `"trials": 1000000` (the default). JCGM 101 7.2.2 notes that M = 10⁶ can often be expected to
  give a 95 % coverage interval correct to one or two significant decimal digits.
* **Adaptive** (JCGM 101 7.9): `"adaptive": { "ndig": 2 }`. Trials are added in batches of
  max(100/(1 − p), 10⁴) until twice the standard deviation of the average of the batch results is no larger
  than δ for the estimate, the standard uncertainty and both interval endpoints (7.9.4), where δ is the
  numerical tolerance of u(y) to `ndig` significant digits. `"tolerance_divisor": 5` asks for δ/5 instead, as
  JCGM 101 8.2 does for results that serve to validate the GUM uncertainty framework. The procedure needs two
  batches: a `max_trials` below that is an error, not a result of one batch. It stops when a further batch
  would exceed `max_trials` (default 10⁷); if the results have not stabilized by then, the result carries the
  warning `not_converged` (4.6).

The rule of 7.9.4 bounds the scatter of the average of the batch results; the results reported are those of
all values together (7.9.4 k). For the estimate, the standard uncertainty and the endpoints of the
probabilistically symmetric interval the two agree. For the shortest interval they do not: the endpoints of
the interval of all values converge as M^(−1/3) (4.3), more slowly than the average of the batch endpoints.
For the sum of two normal quantities with u(y) = 9.7 (δ = 0.05) the procedure stopped at 4.35 × 10⁶ trials,
where the standard errors of the reported endpoints were still 0.07. The results state these standard errors
(4.3), and the comparison of 4.4 uses them, so that a run that has stabilized by the rule can still leave the
comparison undecided.

The Monte Carlo results carry sampling noise. In the validation of the program, tolerances for Monte Carlo
values are about five standard deviations of this noise, measured by repeated runs
(`core/examples/mcm_dispersion.rs`). For the endpoints of the coverage intervals the results state this noise
themselves (4.3).

## 4.3 Coverage intervals

* **Probabilistically symmetric** interval: the 2.5 % and 97.5 % quantiles for p = 95 % (JCGM 101 7.7.2).
* **Shortest** interval: the shortest of all intervals containing the fraction p of the values. For an
  asymmetric distribution it differs from the symmetric one — for a quantity bounded below by zero (JCGM 101
  9.4, comparison loss) its lower end can be zero.

Choose with `"interval": "shortest"` (default) or `"symmetric"`. For a symmetric output distribution with a
single peak both estimate the same interval, but the symmetric one has much less sampling noise; the library
uses it where the distribution is known to be symmetric (JCGM 101 9.2, 9.3). A symmetric distribution whose
density is largest at its two ends (U-shaped: the sine of a phase that can take any value, or an output
dominated by such an input) has two shortest intervals. Each reaches one end of the distribution and leaves
the fraction 1 − p at the other, and which of the two a run gives depends on the random numbers. Ask for the
probabilistically symmetric interval for such an output.

By default the coverage probability of the Monte Carlo method equals that of the GUM result (95 % with the
t-distribution, 95.45 % with k = 2), so that both can be compared.

**Standard errors of the endpoints.** The endpoints of a Monte Carlo interval are estimates, and the results
give their standard errors (`mcm.symmetric_interval_se`, `mcm.shortest_interval_se`; in the report on the
validation line):

* for the probabilistically symmetric interval, the standard error of a quantile, √(a(1 − a)/M) divided by the
  probability density there, with the density taken from the sorted values within four standard errors of the
  rank;
* for the shortest interval, from the scatter of the endpoints of the shortest intervals of blocks of the
  sample, taken for three block sizes and extended to the whole sample. With fewer than 8 × 100/(1 − p)
  trials (16 000 for p = 95 %) there are too few blocks, and no standard error is given.

The endpoints of the symmetric interval converge as M^(−1/2). Those of the shortest interval, which is found
by a search over the sample, converge only as M^(−1/3) for a smooth distribution, and not at all where the
probability density is flat: every interval of the right length within a rectangular distribution is a
shortest one. For a normal output and 10⁶ trials the standard errors are about 0.003 u(y) for the symmetric
and 0.012 u(y) for the shortest interval.

## 4.4 Validation of the GUM result (JCGM 101 clause 8)

The GUM result is **validated** if the endpoints of its interval y ± U differ from the endpoints of the Monte
Carlo interval by no more than the numerical tolerance δ (JCGM 101 8.1.3):

* write u(y) with n_dig significant digits as c × 10ˡ; then δ = ½ × 10ˡ;
* d_low = |y − U − y_low|, d_high = |y + U − y_high|;
* validated if d_low ≤ δ and d_high ≤ δ.

n_dig is set by `"validation_ndig"` (default 2). u(y) is that of the Monte Carlo method. Where the output
quantity has no finite variance (4.6) there is none, and where the trials do not determine it (warning
`imprecise_standard_uncertainty`, 4.6) another run would give another: in both cases δ is formed from u_c(y)
of the GUM uncertainty framework, which the report says.

The rule supposes Monte Carlo results that are themselves established: JCGM 101 8.2 asks for them to a
numerical tolerance of δ/5. Without that the verdict is that of the random numbers. JCGM 101 9.2.3.4 shows
it — one adaptive run validates the model, another does not — and calls it "an occasional consequence of the
stochastic nature of the Monte Carlo method". With 10⁶ trials and the shortest interval the standard error of
an endpoint (4.3) is 0.012 u(y), while δ for two significant digits lies between 0.005 u(y) and 0.05 u(y). By
the rule alone the sum of two normal quantities with u(y) = 9.7 (δ = 0.05), for which the GUM result is exact,
is "not validated" for 16 of the seeds 1 to 20. The program therefore compares each difference d with δ given
the standard error s of the Monte Carlo endpoint, and gives one of three verdicts:

| Verdict | Condition for the endpoints |
|---|---|
| validated | both are within the tolerance: d ≤ δ where 2s ≤ δ/5, d + 2s ≤ δ otherwise |
| not validated | one is beyond it: d > δ where 2s ≤ δ/5, d − 2s > δ otherwise |
| inconclusive | neither is shown: a difference lies within 2s of δ, or the trials are too few for a standard error |

Where the Monte Carlo results meet the requirement of 8.2 this is the rule of 8.1.3 as printed. A difference
no larger than the rounding error of the two results, 64 ε Σ|c_i u(x_i)| with ε = 2.2 × 10⁻¹⁶, is within the
tolerance whatever δ is: two results that are zero to rounding agree, also where u(y), and with it δ, is zero.
The allowance is itself zero where every sensitivity coefficient is computed as zero: for a model that is
constant in exact arithmetic (sin²X + cos²X) u_c(y) is zero, the Monte Carlo values scatter by the rounding of
the model value, about 10⁻¹⁶ of it, and the verdict is “not validated” for two results that are both zero to
rounding. The report prints δ, d_low, d_high, the standard errors and the verdict; the machine-readable
results give them under `validation`, with `verdict` (`validated`, `not_validated` or `inconclusive`;
`validated` is `true` for the first only).

A comparison that is **inconclusive** is no evidence against the GUM result. The statement of the reported
result is unchanged, and the result carries the warning `validation_inconclusive` (3.9), which names what
would decide the comparison. It estimates the number of trials at which a verdict is expected, from the
standard errors of this run and the rate at which they fall — M^(−1/2) for the probabilistically symmetric
interval, M^(−1/3) for the shortest (4.3) — and advises to give that number as a fixed number of trials; a
number above 10⁹ is stated as more than a run can hold. Where the shortest interval was asked for it names the
probabilistically symmetric interval, which estimates the same interval for a symmetric output distribution
with a single peak, with much smaller standard errors, and where more than one significant digit was asked for
it names fewer digits (δ is ten times larger for one digit less). The adaptive procedure is not the remedy for
the shortest interval: its rule does not bound these standard errors (4.2).

For a result that is **not validated** JCGM 101 8.1.1 advises that "consideration should be given to using MCM
or another appropriate approach instead". The program does not decide this for the user: the statement of the
reported result still gives y ± U of the GUM uncertainty framework, followed by a sentence that says that the
Monte Carlo method does not validate the interval, cites the advice and gives the Monte Carlo result: its
estimate, its standard uncertainty and its coverage interval with the coverage probability of that interval.
The result also carries the warning `not_validated` (3.9), which gives the two differences and δ and names
the endpoint that differs. The same holds for several output quantities (13.4).

With two significant digits the comparison is strict. Of the 113 measurement models of the example library
whose GUM result is compared with the Monte Carlo method, 15 are validated, 58 are not validated — 47 of
them without any other warning of the GUM result — and 40 are inconclusive with the seeds and the numbers of
trials recorded in the projects. With five other seeds 17 models change between inconclusive and one of the
two verdicts; none changes between validated and not validated (record
`docs/research/validation-verdicts.md`).

## 4.5 When the GUM framework fails

The library contains the classical cases:

| Situation | Example | What happens |
|---|---|---|
| one dominant rectangular input | JCGM 101 9.2.4; EA-4/02 S9, S10 | the output is nearly rectangular; ±2u is too wide for 95 % |
| sensitivity coefficients zero at the estimate | JCGM 101 9.3 (mass), 9.4 (comparison loss) | first-order GUM misses most of the uncertainty |
| strongly asymmetric output | JCGM 101 9.4 | symmetric ±U is meaningless; the shortest interval starts at zero |
| large relative uncertainties in a quotient | QUAM A4 | the output is skewed; mean and median differ |

In these cases the GUM result is not reliable, the comparison of 4.4 shows it, and the Monte Carlo result is
the one to consider (JCGM 101 8.1.1); the GUM result remains useful as a check of the model and to read the
budget.

## 4.6 Warnings of the Monte Carlo result

The Monte Carlo method gives a number for every model that can be evaluated. Four conditions under which
these numbers are not to be trusted, the first three of them for the standard uncertainty, are reported with
the result (in the report under "Warnings", in the machine-readable results as `mcm.warnings`, and by
`kapsam run --strict`, 2.2):

| Warning (code) | Condition | Meaning |
|---|---|---|
| `infinite_variance_input` | an input has a t-distribution with ν ≤ 2 (a Type A evaluation of two or three observations) and the model passes its tails on | the variance does not exist (JCGM 101 6.4.9.4 defines it for ν > 2 only): the standard deviation of the model values does not converge and is not a standard uncertainty, so the report marks it and the statement of the result gives none; for ν ≤ 1 the same holds for the average, and the median is given; the coverage interval remains valid |
| `slow_convergence_input` | an input has a t-distribution with 2 < ν < 4 | the fourth moment does not exist: u(y) converges as M^(−(1 − 2/ν)) instead of M^(−1/2), that is M^(−1/3) for ν = 3; with 10⁶ trials u of a t₃ quantity varies between runs by about 0.9 % (0.08 % for a normal quantity); the estimate and the coverage interval converge as usual |
| `imprecise_standard_uncertainty` | the standard error of u(y), u·√((κ + 2)/(4M)) with the excess kurtosis κ of the model values, exceeds 1 % of u(y), and the first warning is not given (there more trials do not help) | too few trials for the tails of the output (with the default 10⁶ trials: κ > 398); a very large κ that grows with M indicates an output without a finite variance, typically a denominator whose distribution includes zero |
| `not_converged` | the adaptive procedure stopped before the results had stabilized, because a further batch would have exceeded `max_trials` | the results are not established to the `ndig` significant digits asked for: allow more trials |

The first two follow from the input distributions; the third is estimated from the model values and also
finds heavy tails produced by the model. For ν = 4 the slowdown is only logarithmic and no warning is given.
`tools/research/heavy_tail_convergence.py` measures these rates; `docs/research/robustness.md` gives the
table.

What the report gives follows the moments that exist. Without a finite variance the standard uncertainty is
marked as a number that does not converge, the half-width of the interval about the estimate is given
without the ratio U/u, and the tolerance of the comparison with the GUM result is formed from u_c(y) (4.4).
Without an expectation (ν ≤ 1) the estimate and the half-width about it are marked as well, and the median
is given. With the third warning the standard uncertainty is a number that another run would give
differently: it is marked as not determined by the trials, the ratio U/u is left out, the statement of the
result does not give it, and the tolerance of the comparison is formed from u_c(y) too.

For ν ≤ 2 the model is examined as well, because a model can bound what such an input contributes: arctan(X),
or a saturating response, has a finite variance whatever the tails of X. The program evaluates the model far
out in both tails of the input (10⁶ to 10¹² scale parameters from the estimate, with the other inputs at their
estimates and one standard uncertainty to either side) and gives the warning when the model value keeps
growing there at least as |ξ|^(ν/2), the rate at which the variance diverges. At each distance the largest
change over 64 nearby points is taken, so that a model that oscillates is judged by its envelope: X·sin X
passes the tails on although it has zeros at every distance, and sin X does not. For the inputs of a model
with several output quantities this examination is not made, and the message states the condition instead.
A t-distribution with fewer than one degree of freedom (a `t` input with `dof` below 1) is sampled as any
other.

The warnings are found from the inputs and from the sample; a condition that neither shows is not reported.
The reciprocal of a normal quantity whose distribution includes zero only far in its tail (1/X with x = 1 and
u = 0.1) has no variance, but a sample of 10⁶ draws contains no value near zero and shows none of it. The
record of known limitations (`docs/research/known-limitations.md`, item 11) gives the case.

Two cases end in an error instead of a number: a model value that is not finite in one or more trials (the
model is not defined over the whole support of the inputs; the message gives the count), and a mean or
standard deviation outside the range of floating-point numbers.
