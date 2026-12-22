# Resolution of the Monte Carlo comparisons of the library

Written by `tools/research/mc_resolution.py`. The library compares Monte Carlo results with reference values
within a tolerance (rule: `mc-seeds.md`). This record states what those comparisons can and cannot detect.

263 Monte Carlo reference values in 60 projects.

## 1. Reference values by kind of statistic

| Statistic | Reference values |
|---|---:|
| mean | 64 |
| standard deviation | 63 |
| interval endpoint | 80 |
| coverage factor or region | 6 |
| correlation | 9 |
| outcome of the validation of the GUM result (yes or no) | 12 |
| other | 29 |

## 2. Tolerance relative to the standard uncertainty and to the sampling error

For the means, standard deviations and interval endpoints of models with one output quantity, where u(y)
and M are those of the project.
The sampling standard error assumes a normal output.

| Statistic | Values | Tolerance / u(y): median | 90 % | largest | Tolerance / standard error: median | smallest |
|---|---:|---:|---:|---:|---:|---:|
| mean | 33 | 1 % | 3.1 % | 7.7 % | 12 | 3.6 |
| standard deviation | 34 | 0.75 % | 3 % | 6.1 % | 13 | 3.4 |
| interval endpoint | 62 | 3.6 % | 7.4 % | 8.9 % | 16 | 3.0 |

8 values of outputs at a bound of their distribution (a shortest interval that starts at zero, a quantity restricted to an interval) are not in the table: there the normal formula for the standard error does not apply.

The tolerance is set by the number of digits to which a document prints its value (half a unit in the last
digit) or by the dispersion of the program between seeds (`mc-seeds.md`); in the median it is many standard
errors wide, and for an output that is not normal the measured dispersion between seeds can be larger than
the normal formula gives.

### 2.1 A shift common to all models

The program's result (with the project's own seed) is shifted by d·u(y), the same d for every model, and the
table counts the comparisons that the shifted results would fail: of the 67 means and standard
deviations of the table above, and of its 62 interval endpoints.

| d | means and standard deviations outside: d > 0 | d < 0 | interval endpoints outside: d > 0 | d < 0 |
|---:|---:|---:|---:|---:|
| 0.1 % | 0 | 0 | 0 | 0 |
| 0.2 % | 1 | 0 | 1 | 0 |
| 0.3 % | 7 | 7 | 1 | 0 |
| 0.5 % | 18 | 17 | 1 | 0 |
| 0.75 % | 32 | 34 | 4 | 0 |
| 1 % | 39 | 40 | 8 | 4 |
| 2 % | 51 | 55 | 19 | 20 |
| 3 % | 57 | 60 | 31 | 28 |

The smallest room of a mean or standard deviation is 0.18 % of u(y) upwards and 0.26 % downwards: a shift common to all models is detected from about this size.
An error confined to one model is detected only if it exceeds that model's own room: 15 of the
33 means pass a shift of ±1 % of u(y) in both directions.

The comparisons with the library therefore show that the program reproduces the published results to their
printed digits; an error of about one per cent of u(y) common to all models would not pass them, an error of
that size in one model could. Whether the implementation is biased beyond a few of its own sampling standard
errors is tested separately, against closed forms (`analytical-mc.md` gives the standard errors and the largest
deviations); a smaller bias is not excluded.

## 3. What the projects with Monte Carlo reference values cover

| Feature | Projects |
|---|---:|
| model with one output quantity | 43 |
| — all inputs normal | 25 |
| — t-distributed input (Type A or stated ν) | 7 |
| — rectangular, triangular or trapezoidal input | 14 |
| — arcsine (U-shaped) input | 3 |
| — exponential, gamma or beta input | 2 |
| — correlated inputs | 8 |
| — Monte Carlo u differs from the first-order u by more than 5 % | 8 |
| — skewed output (skewness beyond ±0.2) | 14 |
| — output far from normal in the tails (excess kurtosis beyond ±0.5) | 14 |
| other evaluation: consensus | 6 |
| other evaluation: multivariate | 11 |

A project can have several features.
