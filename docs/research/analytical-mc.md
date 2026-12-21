# Monte Carlo method against analytically known distributions

The worked examples of the library test the program against printed values, and such a test cannot detect an error
smaller than the last printed digit (a median tolerance of about 1 % to 3.5 % of the standard uncertainty for the
Monte Carlo values of the library). This record gives the complementary test: output distributions that are known in
closed form, for which the mean, the standard deviation, the endpoints of the coverage intervals and the coverage
factors of multivariate regions have exact values.

- Test: `core/tests/analytical_mcm.rs`. The default test (16 seeds of 2.5 × 10⁵ trials per case) runs with
  `cargo test` and in CI. The table below is printed by the ignored test `analytical_suite_full` (20 seeds of
  10⁶ trials per case): `cargo test --release -p uncertainty-core --test analytical_mcm -- --ignored --nocapture`.
- Exact values: `tools/research/analytical_reference.py` (closed forms, or numerical integration with SciPy); the
  program is not used.
- Every case has its own seeds, so the cases are independent; the statistics of one case come from the same runs
  and are correlated.
- t is the deviation of the mean over the seeds from the exact value, divided by the standard error of that mean,
  which is estimated from the spread over the seeds (19 degrees of freedom). Bias / u is the same deviation divided
  by the exact standard deviation of the output quantity (for the multivariate rows, the deviation itself).

## Result

104 statistics; largest |t| 5.53; beyond the 95 % point of t (2.093): 11 (expected 5.2); largest |bias| 5.6e-3 u; largest standard error 3.8e-3 u.

The largest |t| belongs to the lower endpoint of the shortest interval of the two distributions whose density is
largest at the boundary of the support (cases D and K, exact endpoint 0): the estimate is the smallest of the 10⁶
draws, which lies above 0 by about 2/M. This is a property of any estimate from a finite sample, of 10⁻⁶ u here, and
the test admits it explicitly (deviations below 10⁻⁴ u pass). No other statistic deviates by more than 2.9 standard
errors. The number of statistics beyond the 95 % point, 11, is larger than its expected value, 104 × 0.05 = 5.2
(the expected value does not depend on whether the statistics are independent); the statistics of one case come
from the same runs and are correlated, so that this count is more dispersed than a binomial count would be (three
of the eleven belong to case C, and the eleven lie in 8 of the 21 cases). A direct test of the generators with
2.4 × 10¹⁰ draws (below) shows no bias in the quantities concerned.

**Pass criteria** (`core/tests/analytical_mcm.rs`, `T_LIMIT`, `FLOOR` and the end of `check`): a statistic passes
if it deviates from its exact value by at most 4.5 standard errors or by at most 10⁻⁴ u; the lower endpoint of the
shortest interval of case D (t = 5.53, deviation about 10⁻⁶ u) passes by the second condition only. In addition, at
most 15 % of the statistics may lie beyond the 95 % point of t with a deviation above 10⁻⁴ u; in the run above these
are 9 of 104.

**Resolution.** What the test resolves is given by the standard error of a comparison, stated here as a fraction of
the standard uncertainty (largest value over the cases); a bias below a few standard errors is not excluded:

| Statistic | Cases | Beyond the 95 % point | Largest standard error / u | Largest deviation / u |
|---|---|---|---|---|
| mean | 17 | 1 | 2.7e-04 | 4.7e-04 |
| standard deviation | 17 | 2 | 3.8e-04 | 8.5e-04 |
| 2.5 % quantile | 15 | 2 | 1.1e-03 | 1.2e-03 |
| 97.5 % quantile | 15 | 1 | 1.5e-03 | 2.7e-03 |
| shortest interval, low | 12 | 3 | 3.8e-03 | 3.8e-03 |
| shortest interval, high | 12 | 1 | 3.7e-03 | 5.6e-03 |
| k of the ellipsoid | 4 | 0 | 2.9e-04 | 3.5e-04 |
| k of the rectangle | 4 | 0 | 2.8e-04 | 2.0e-04 |
| u(y1) | 4 | 1 | 2.1e-04 | 3.6e-04 |
| r(y1, y2) | 4 | 0 | 2.7e-04 | 2.2e-04 |

The program's Monte Carlo results are therefore unbiased to within about 0.1 % of the standard uncertainty for the
mean, the standard deviation and the multivariate coverage factors, about 0.5 % for the endpoints of the
probabilistically symmetric interval and about 1 % for those of the shortest interval, at 2 × 10⁷ draws per case.
Not covered: models with more than three outputs, the smallest coverage region of JCGM 102 7.7.4, implicit models and
the adaptive procedure; these are tested against printed values only.

## Direct test of the random number generators

`core/examples/rng_check.rs` draws from the rectangular generator (enhanced Wichmann–Hill, JCGM 101 Table C.2) and
the Gaussian generator (Box–Muller, Table C.3) directly, over independent streams:
`cargo run --release -p uncertainty-core --example rng_check -- <streams> <draws per stream> <first stream>`.

| Run | Draws | Mean of Z (z-score) | Variance of Z | Pr(Z > 1.96) | Pr(Z < −1.96) | E exp(Z/2) |
|---|---|---|---|---|---|---|
| streams 0–79 | 4.0 × 10⁹ | +6.1 × 10⁻⁶ (+0.39) | 0.999 972 0 (−1.25) | 0.024 994 9 (−2.08) | 0.024 997 2 (−1.13) | — |
| streams 1000–1319 | 1.6 × 10¹⁰ | −2.5 × 10⁻⁶ (−0.32) | 0.999 984 8 (−1.36) | 0.025 000 1 (+0.07) | 0.024 999 3 (−0.54) | — |
| streams 20000–20079 | 4.0 × 10⁹ | +3.4 × 10⁻⁵ (+2.17) | 1.000 008 0 (+0.36) | 0.025 000 7 (+0.30) | 0.024 996 2 (−1.53) | 1.133 170 0 (+2.26; exact 1.133 148 5) |

Values in parentheses are the deviations from the exact value in standard errors. Over the three runs (2.4 × 10¹⁰
draws) the mean of Z is +5.1 × 10⁻⁶ (standard error 6.5 × 10⁻⁶) and the variance 0.999 986 5 (standard error
9.1 × 10⁻⁶): no bias of the generators is detectable at the level of 10⁻⁵.

## Table

| Case | Statistic | Exact | Mean of 20 runs | Standard error | t | Bias / u |
|---|---|---|---|---|---|---|
| A  sum of four N(0, 1) | mean | 0.000000 | -0.000514 | 4.5e-4 | -1.14 | -2.6e-4 |
| A  sum of four N(0, 1) | standard deviation | 2.000000 | 1.999787 | 3.2e-4 | -0.66 | -1.1e-4 |
| A  sum of four N(0, 1) | 2.5 % quantile | -3.919928 | -3.920741 | 1.1e-3 | -0.71 | -4.1e-4 |
| A  sum of four N(0, 1) | 97.5 % quantile | 3.919928 | 3.918521 | 1.2e-3 | -1.18 | -7.0e-4 |
| A  sum of four N(0, 1) | shortest interval, low | -3.919928 | -3.919665 | 5.5e-3 | +0.05 | +1.3e-4 |
| A  sum of four N(0, 1) | shortest interval, high | 3.919928 | 3.918278 | 5.7e-3 | -0.29 | -8.3e-4 |
| B  sum of four rectangular (Irwin–Hall) | mean | 0.000000 | 0.000251 | 3.9e-4 | +0.65 | +1.3e-4 |
| B  sum of four rectangular (Irwin–Hall) | standard deviation | 2.000000 | 1.999820 | 3.2e-4 | -0.57 | -9.0e-5 |
| B  sum of four rectangular (Irwin–Hall) | 2.5 % quantile | -3.879407 | -3.879756 | 9.8e-4 | -0.36 | -1.7e-4 |
| B  sum of four rectangular (Irwin–Hall) | 97.5 % quantile | 3.879407 | 3.879668 | 1.3e-3 | +0.20 | +1.3e-4 |
| B  sum of four rectangular (Irwin–Hall) | shortest interval, low | -3.879407 | -3.881016 | 4.8e-3 | -0.34 | -8.0e-4 |
| B  sum of four rectangular (Irwin–Hall) | shortest interval, high | 3.879407 | 3.877130 | 5.1e-3 | -0.45 | -1.1e-3 |
| C  exp(X), X ~ N(0, 0.5²) (lognormal) | mean | 1.133148 | 1.132864 | 1.3e-4 | -2.19 | -4.7e-4 |
| C  exp(X), X ~ N(0, 0.5²) (lognormal) | standard deviation | 0.603901 | 0.603389 | 1.8e-4 | -2.85 | -8.5e-4 |
| C  exp(X), X ~ N(0, 0.5²) (lognormal) | 2.5 % quantile | 0.375318 | 0.375241 | 1.2e-4 | -0.61 | -1.3e-4 |
| C  exp(X), X ~ N(0, 0.5²) (lognormal) | 97.5 % quantile | 2.664408 | 2.662785 | 8.7e-4 | -1.86 | -2.7e-3 |
| C  exp(X), X ~ N(0, 0.5²) (lognormal) | shortest interval, low | 0.261652 | 0.261135 | 6.1e-4 | -0.84 | -8.6e-4 |
| C  exp(X), X ~ N(0, 0.5²) (lognormal) | shortest interval, high | 2.318079 | 2.316025 | 7.7e-4 | -2.67 | -3.4e-3 |
| D  X1² + X2², independent N(0, 1) (χ², ν = 2) | mean | 2.000000 | 2.000768 | 5.0e-4 | +1.53 | +3.8e-4 |
| D  X1² + X2², independent N(0, 1) (χ², ν = 2) | standard deviation | 2.000000 | 1.999474 | 6.7e-4 | -0.78 | -2.6e-4 |
| D  X1² + X2², independent N(0, 1) (χ², ν = 2) | 2.5 % quantile | 0.050636 | 0.050669 | 7.5e-5 | +0.45 | +1.7e-5 |
| D  X1² + X2², independent N(0, 1) (χ², ν = 2) | 97.5 % quantile | 7.377759 | 7.374546 | 3.0e-3 | -1.06 | -1.6e-3 |
| D  X1² + X2², independent N(0, 1) (χ², ν = 2) | shortest interval, low | 0.000000 | 0.000002 | 4.3e-7 | +5.53 | +1.2e-6 |
| D  X1² + X2², independent N(0, 1) (χ², ν = 2) | shortest interval, high | 5.991465 | 5.993893 | 1.6e-3 | +1.49 | +1.2e-3 |
| E  X1 − X2, r = 0.9 | mean | 0.000000 | 0.000026 | 1.0e-4 | +0.24 | +5.7e-5 |
| E  X1 − X2, r = 0.9 | standard deviation | 0.447214 | 0.447237 | 6.0e-5 | +0.39 | +5.2e-5 |
| E  X1 − X2, r = 0.9 | 2.5 % quantile | -0.876523 | -0.876531 | 2.5e-4 | -0.04 | -2.0e-5 |
| E  X1 − X2, r = 0.9 | 97.5 % quantile | 0.876523 | 0.876388 | 2.4e-4 | -0.55 | -3.0e-4 |
| E  X1 − X2, r = 0.9 | shortest interval, low | -0.876523 | -0.875972 | 1.0e-3 | +0.55 | +1.2e-3 |
| E  X1 − X2, r = 0.9 | shortest interval, high | 0.876523 | 0.876675 | 9.7e-4 | +0.16 | +3.4e-4 |
| F  t, ν = 5 | mean | 0.000000 | -0.000429 | 3.4e-4 | -1.25 | -3.3e-4 |
| F  t, ν = 5 | standard deviation | 1.290994 | 1.290843 | 4.0e-4 | -0.38 | -1.2e-4 |
| F  t, ν = 5 | 2.5 % quantile | -2.570582 | -2.571986 | 1.5e-3 | -0.96 | -1.1e-3 |
| F  t, ν = 5 | 97.5 % quantile | 2.570582 | 2.568007 | 9.7e-4 | -2.66 | -2.0e-3 |
| F  t, ν = 5 | shortest interval, low | -2.570582 | -2.575454 | 4.9e-3 | -0.99 | -3.8e-3 |
| F  t, ν = 5 | shortest interval, high | 2.570582 | 2.563325 | 4.8e-3 | -1.51 | -5.6e-3 |
| G  arc sine on [−1, 1] | mean | 0.000000 | 0.000014 | 1.4e-4 | +0.10 | +2.0e-5 |
| G  arc sine on [−1, 1] | standard deviation | 0.707107 | 0.707143 | 5.4e-5 | +0.67 | +5.1e-5 |
| G  arc sine on [−1, 1] | 2.5 % quantile | -0.996917 | -0.996921 | 8.3e-6 | -0.39 | -4.5e-6 |
| G  arc sine on [−1, 1] | 97.5 % quantile | 0.996917 | 0.996913 | 8.2e-6 | -0.55 | -6.4e-6 |
| H  triangular on [−1, 1] | mean | 0.000000 | -0.000005 | 9.3e-5 | -0.06 | -1.3e-5 |
| H  triangular on [−1, 1] | standard deviation | 0.408248 | 0.408370 | 5.2e-5 | +2.37 | +3.0e-4 |
| H  triangular on [−1, 1] | 2.5 % quantile | -0.776393 | -0.776894 | 1.7e-4 | -2.87 | -1.2e-3 |
| H  triangular on [−1, 1] | 97.5 % quantile | 0.776393 | 0.776646 | 1.5e-4 | +1.73 | +6.2e-4 |
| H  triangular on [−1, 1] | shortest interval, low | -0.776393 | -0.775794 | 7.0e-4 | +0.85 | +1.5e-3 |
| H  triangular on [−1, 1] | shortest interval, high | 0.776393 | 0.777559 | 6.5e-4 | +1.78 | +2.9e-3 |
| I  X1·X2, N(1, 0.1²) and N(2, 0.3²) | mean | 2.000000 | 1.999915 | 1.0e-4 | -0.84 | -2.3e-4 |
| I  X1·X2, N(1, 0.1²) and N(2, 0.3²) | standard deviation | 0.361801 | 0.361735 | 3.7e-5 | -1.81 | -1.8e-4 |
| J  X1² + X2², r = 0.9 | mean | 2.000000 | 1.999485 | 5.0e-4 | -1.03 | -1.9e-4 |
| J  X1² + X2², r = 0.9 | standard deviation | 2.690725 | 2.689880 | 1.0e-3 | -0.81 | -3.1e-4 |
| J  X1² + X2², r = 0.9 | 2.5 % quantile | 0.022439 | 0.022421 | 3.8e-5 | -0.49 | -6.9e-6 |
| J  X1² + X2², r = 0.9 | 97.5 % quantile | 9.648687 | 9.645424 | 3.4e-3 | -0.95 | -1.2e-3 |
| K  exponential, mean 2 | mean | 2.000000 | 1.999978 | 4.8e-4 | -0.05 | -1.1e-5 |
| K  exponential, mean 2 | standard deviation | 2.000000 | 2.000388 | 6.8e-4 | +0.57 | +1.9e-4 |
| K  exponential, mean 2 | 2.5 % quantile | 0.050636 | 0.050649 | 6.5e-5 | +0.21 | +6.8e-6 |
| K  exponential, mean 2 | 97.5 % quantile | 7.377759 | 7.378344 | 2.5e-3 | +0.23 | +2.9e-4 |
| K  exponential, mean 2 | shortest interval, low | 0.000000 | 0.000002 | 4.0e-7 | +4.31 | +8.7e-7 |
| K  exponential, mean 2 | shortest interval, high | 5.991465 | 5.990138 | 1.9e-3 | -0.69 | -6.6e-4 |
| L  gamma, shape 3, scale 2 | mean | 6.000000 | 5.999426 | 9.2e-4 | -0.63 | -1.7e-4 |
| L  gamma, shape 3, scale 2 | standard deviation | 3.464102 | 3.463922 | 8.5e-4 | -0.21 | -5.2e-5 |
| L  gamma, shape 3, scale 2 | 2.5 % quantile | 1.237344 | 1.235378 | 6.8e-4 | -2.88 | -5.7e-4 |
| L  gamma, shape 3, scale 2 | 97.5 % quantile | 14.449375 | 14.442950 | 4.3e-3 | -1.49 | -1.9e-3 |
| L  gamma, shape 3, scale 2 | shortest interval, low | 0.607001 | 0.602884 | 4.2e-3 | -0.98 | -1.2e-3 |
| L  gamma, shape 3, scale 2 | shortest interval, high | 12.802444 | 12.795819 | 5.3e-3 | -1.24 | -1.9e-3 |
| M  beta(2, 5) on [0, 1] | mean | 0.285714 | 0.285718 | 2.7e-5 | +0.13 | +2.2e-5 |
| M  beta(2, 5) on [0, 1] | standard deviation | 0.159719 | 0.159754 | 2.6e-5 | +1.32 | +2.2e-4 |
| M  beta(2, 5) on [0, 1] | 2.5 % quantile | 0.043272 | 0.043293 | 3.8e-5 | +0.55 | +1.3e-4 |
| M  beta(2, 5) on [0, 1] | 97.5 % quantile | 0.641235 | 0.641417 | 1.2e-4 | +1.54 | +1.1e-3 |
| M  beta(2, 5) on [0, 1] | shortest interval, low | 0.017827 | 0.018165 | 1.5e-4 | +2.32 | +2.1e-3 |
| M  beta(2, 5) on [0, 1] | shortest interval, high | 0.590617 | 0.590994 | 2.0e-4 | +1.86 | +2.4e-3 |
| N  trapezoid on [−1, 1], β = 0.5 | mean | 0.000000 | -0.000121 | 9.4e-5 | -1.28 | -2.6e-4 |
| N  trapezoid on [−1, 1], β = 0.5 | standard deviation | 0.456435 | 0.456344 | 5.3e-5 | -1.74 | -2.0e-4 |
| N  trapezoid on [−1, 1], β = 0.5 | 2.5 % quantile | -0.806351 | -0.806336 | 1.7e-4 | +0.09 | +3.3e-5 |
| N  trapezoid on [−1, 1], β = 0.5 | 97.5 % quantile | 0.806351 | 0.806122 | 1.2e-4 | -1.92 | -5.0e-4 |
| N  trapezoid on [−1, 1], β = 0.5 | shortest interval, low | -0.806351 | -0.806396 | 5.8e-4 | -0.08 | -9.8e-5 |
| N  trapezoid on [−1, 1], β = 0.5 | shortest interval, high | 0.806351 | 0.805919 | 6.0e-4 | -0.72 | -9.5e-4 |
| O  curvilinear trapezoid on [−1, 1], d = 0.3 | mean | 0.000000 | -0.000106 | 1.5e-4 | -0.69 | -1.8e-4 |
| O  curvilinear trapezoid on [−1, 1], d = 0.3 | standard deviation | 0.585947 | 0.585912 | 7.2e-5 | -0.48 | -5.9e-5 |
| P  X1 + 2 X2 − X3, three correlated N(0, 1) | mean | 0.000000 | 0.000336 | 5.9e-4 | +0.57 | +1.2e-4 |
| P  X1 + 2 X2 − X3, three correlated N(0, 1) | standard deviation | 2.863564 | 2.863894 | 5.0e-4 | +0.66 | +1.2e-4 |
| P  X1 + 2 X2 − X3, three correlated N(0, 1) | 2.5 % quantile | -5.612483 | -5.612604 | 1.7e-3 | -0.07 | -4.2e-5 |
| P  X1 + 2 X2 − X3, three correlated N(0, 1) | 97.5 % quantile | 5.612483 | 5.612711 | 1.5e-3 | +0.15 | +8.0e-5 |
| P  X1 + 2 X2 − X3, three correlated N(0, 1) | shortest interval, low | -5.612483 | -5.603716 | 6.8e-3 | +1.28 | +3.1e-3 |
| P  X1 + 2 X2 − X3, three correlated N(0, 1) | shortest interval, high | 5.612483 | 5.619795 | 7.1e-3 | +1.04 | +2.6e-3 |
| Q  X², X ~ N(3, 0.5²) (non-central χ²) | mean | 9.250000 | 9.250279 | 6.0e-4 | +0.46 | +9.2e-5 |
| Q  X², X ~ N(3, 0.5²) (non-central χ²) | standard deviation | 3.020761 | 3.020232 | 5.8e-4 | -0.92 | -1.8e-4 |
| Q  X², X ~ N(3, 0.5²) (non-central χ²) | 2.5 % quantile | 4.080473 | 4.080014 | 8.4e-4 | -0.54 | -1.5e-4 |
| Q  X², X ~ N(3, 0.5²) (non-central χ²) | 97.5 % quantile | 15.840257 | 15.837204 | 2.4e-3 | -1.26 | -1.0e-3 |
| R  two outputs, normal, r = 0 | k of the ellipsoid | 2.447747 | 2.447395 | 2.9e-4 | -1.22 | -3.5e-4 |
| R  two outputs, normal, r = 0 | k of the rectangle | 2.236477 | 2.236337 | 1.7e-4 | -0.82 | -1.4e-4 |
| R  two outputs, normal, r = 0 | u(y1) | 1.414214 | 1.414169 | 2.2e-4 | -0.21 | -4.4e-5 |
| R  two outputs, normal, r = 0 | r(y1, y2) | 0.000000 | -0.000067 | 1.7e-4 | -0.40 | -6.7e-5 |
| S  two outputs, normal, r = −0.6 | k of the ellipsoid | 2.447747 | 2.447861 | 2.9e-4 | +0.39 | +1.1e-4 |
| S  two outputs, normal, r = −0.6 | k of the rectangle | 2.198718 | 2.198597 | 2.6e-4 | -0.46 | -1.2e-4 |
| S  two outputs, normal, r = −0.6 | u(y1) | 1.000000 | 1.000356 | 1.4e-4 | +2.61 | +3.6e-4 |
| S  two outputs, normal, r = −0.6 | r(y1, y2) | -0.600000 | -0.600223 | 1.4e-4 | -1.56 | -2.2e-4 |
| T  three outputs, normal, independent | k of the ellipsoid | 2.795483 | 2.795484 | 2.7e-4 | +0.00 | +4.7e-7 |
| T  three outputs, normal, independent | k of the rectangle | 2.387738 | 2.387938 | 2.8e-4 | +0.71 | +2.0e-4 |
| T  three outputs, normal, independent | u(y1) | 1.000000 | 1.000046 | 1.9e-4 | +0.24 | +4.6e-5 |
| T  three outputs, normal, independent | r(y1, y2) | 0.000000 | 0.000167 | 1.7e-4 | +0.96 | +1.7e-4 |
| U  two outputs, rectangular, independent | k of the ellipsoid | 2.075185 | 2.075080 | 1.2e-4 | -0.88 | -1.1e-4 |
| U  two outputs, rectangular, independent | k of the rectangle | 1.688194 | 1.688354 | 1.4e-4 | +1.15 | +1.6e-4 |
| U  two outputs, rectangular, independent | u(y1) | 1.000000 | 0.999854 | 9.3e-5 | -1.57 | -1.5e-4 |
| U  two outputs, rectangular, independent | r(y1, y2) | 0.000000 | -0.000129 | 2.7e-4 | -0.48 | -1.3e-4 |
