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

The tolerances are set by the number of digits to which the documents print their values (half a unit in
the last digit) far more often than by the sampling error: the median tolerance is many standard errors
wide. A systematic error of the Monte Carlo implementation of about one per cent of u(y) in a mean or a
standard deviation, or of a few per cent in an interval endpoint, would pass these comparisons. They show that
the program reproduces the published results to their printed digits. Whether the implementation is biased
beyond a few of its own sampling standard errors is tested separately, against closed forms
(`analytical-mc.md` gives the standard errors and the largest deviations); a smaller bias is not excluded.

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
