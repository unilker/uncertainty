# Known limitations

Written by `tools/research/known_limitations.py`; nothing below is typed by hand except the descriptions. Each item is a property of the program that a user should know, with the smallest project files that show it (`docs/research/limitations/`), the command, what the program returns, what a correct evaluation gives, and a workaround where there is one.

Program: `KAPSAM 0.1.7 (commit b694ca08909f, 2026-12-22)`.

*How the status is decided.* For every row the script evaluates a predicate on what the program does: the exit status, a named error, a warning, or a number compared with a reference value that the script computes itself with NumPy, SciPy and mpmath (never with the program). The version of the program is not used. A deterministic number agrees with its reference within 10⁻⁶ relative (probabilities: or within 10⁻¹² absolute); Monte Carlo numbers within the fraction stated in the item. A row is `present` when the program returns the wrong result without an error or a warning that says so; when the program stops with a named error instead, the row is `not present in this build` and the error is shown. An item is `present` when one of its rows is. Controls are inputs just outside the range of an item; there the program and the reference must agree in every build.

*Commands.* Run from the root of the repository, with `kapsam` for the binary and the environment variable `RAYON_NUM_THREADS=1`. Every input that runs the Monte Carlo method has a fixed seed. To write this file again: `python3 -W error tools/research/known_limitations.py --bin <binary>`.

| No | Limitation | Rows present | Status |
|---|---|---|---|
| 1 | Global consumer's risk when the measurement uncertainty is very small | 0 of 9 | not present in this build |
| 2 | The result of the search for a required consumer's risk is not verified | 0 of 4 | not present in this build |
| 3 | Probability of acceptance and producer's risk with a lognormal prior of large sdlog | 0 of 3 | not present in this build |
| 4 | Coverage factor when every first-order sensitivity coefficient is zero | 0 of 4 | not present in this build |
| 5 | Truncation of the effective degrees of freedom to an integer | 0 of 2 | not present in this build |
| 6 | t-distributed input with fewer than one degree of freedom | 0 of 1 | not present in this build |
| 7 | Correlations between input quantities | 0 of 4 | not present in this build |
| 8 | Very small and very large standard deviations | 0 of 3 | not present in this build |
| 9 | Beta distribution with a negative standard deviation | 0 of 1 | not present in this build |
| 10 | Reported result: calibration and measurement capability, and an estimate outside a bound | 0 of 2 | not present in this build |
| 11 | What the Monte Carlo warnings cover | 1 of 4 | present |
| 12 | `kapsam check` compares only the reference values of the project's own type | 0 of 4 | not present in this build |
| 13 | Values out of range that stop the program instead of an error | 0 of 4 | not present in this build |
| 14 | Posterior conformance probability when the measured value lies far from the process distribution | 0 of 3 | not present in this build |

Rows that are not present in this build: 1.2, 1.4, 1.6, 1.8, 1.9, 1.11, 1.12, 1.13, 1.14, 2.2, 2.3, 2.4, 2.5, 3.2, 3.3, 3.4, 4.1, 4.2, 4.3, 4.4, 5.1, 5.2, 6.1, 7.1, 7.2, 7.3, 7.5, 8.2, 8.4, 8.6, 9.1, 10.1, 10.3, 11.1, 11.3, 11.4, 12.1, 12.2, 12.3, 12.4, 13.2, 13.3, 13.4, 13.5, 14.2, 14.3, 14.4.

Controls and workarounds: all 16 agree.

Found after the release (21 and 22 December 2026; section "Found after the release", not counted in the table): A1 models whose first- and second-order terms are all zero at the estimates: not present in this build; A2 global risks for tolerance limits far from zero: not present in this build; A3 contributions that cancel through a correlation coefficient of ±1: not present in this build; A4 the reported result of an evaluation that the Monte Carlo method does not validate: not present in this build; A5 several output quantities: no warnings of the law of propagation: not present in this build; A6 coverage factor for a very large number of effective degrees of freedom: not present in this build; A7 verdict of the validation when the trials do not establish the Monte Carlo endpoints: not present in this build; A8 numerical tolerance of the validation formed from a Monte Carlo standard deviation that does not measure the output quantity: not present in this build; A9 model values rounded by an amount comparable to the standard uncertainty: not present in this build; A10 models that have no finite value within one standard uncertainty of the estimates: not present in this build; A11 correlation matrices that a joint distribution has, refused for a coefficient next to ±1: not present in this build.
Their controls and workarounds: all 19 agree.

## 1. Global consumer's risk when the measurement uncertainty is very small

**Status: not present in this build.**

*Limitation.* The global consumer's risk R_C of a conformity project with a process (prior) distribution, and what is derived from it — the guard band found for `target_consumer_risk`, the acceptance limit and the name of the rule — can be wrong when the standard uncertainty u of the measuring system is very small against the distance L from the tolerance limit to the end of the range over which the program integrates the prior (mean ± 12 s.d. for a normal prior, mean + 40 s.d. for a gamma prior, exp(meanlog + 12 sdlog) for a lognormal prior). The program then returns an R_C near zero, or an acceptance limit at which the true risk is a multiple of the required one, with exit status 0 and without a warning.

*Inputs concerned.* Whether R_C is right depends on the ratio L/u and on the guard band. The rows below give L/u for each input; the controls are inputs just outside the range, and the paragraph after the rows says between which values of L/u the result changes in these inputs. With the gamma prior, R_C is wrong in no row of this build. No row has a normal prior; its range of integration is shorter, so that the same L/u means a smaller u. A lognormal prior meets the limitation with a larger u, because L grows as exp(12 sdlog): R_C is wrong in no row of this build.

*Workaround.* The four probabilities that the program prints must satisfy P(accept) − P(conform) + R_P − R_C = 0. If this residual is not zero (in the controls 1.1–1.7 it is at most 5.3e−13), R_C is wrong; where P(accept) and R_P are right, the residual is the missing risk (last paragraph of this section; for a lognormal prior with a large sdlog see item 3). For a required R_C, check also that the R_C printed with the limit equals the requirement (item 2).

*Reference.* R_C from the integral of the header of the script, at the acceptance limit that follows from the input (the tolerance limit, the tolerance limit less 2ru, or the limit given). For a required R_C: the acceptance limit at which the integral equals the requirement (root by brentq), and the integral at the limit that the program returns.

**1.1** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.011; acceptance limit = tolerance limit; L/u = 1727

- Input: `docs/research/limitations/01-gamma-simple-u0.011.json`
- Command: `kapsam run docs/research/limitations/01-gamma-simple-u0.011.json --format json`
- The program returns: exit status 0; acceptance limit 2; R_C = 0.000493939; residual P(accept) − P(conform) + R_P − R_C = −3.612e−13; warnings: none
- A correct evaluation gives: R_C = 0.000493939
- Status: control: agrees

**1.2** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.01; acceptance limit = tolerance limit; L/u = 1900

- Input: `docs/research/limitations/01-gamma-simple-u0.010.json`
- Command: `kapsam run docs/research/limitations/01-gamma-simple-u0.010.json --format json`
- The program returns: exit status 0; acceptance limit 2; R_C = 0.0004497337; residual P(accept) − P(conform) + R_P − R_C = −3.249e−13; warnings: none
- A correct evaluation gives: R_C = 0.0004497337
- Status: not present in this build

**1.3** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.016; guard band r = 1; L/u = 1188

- Input: `docs/research/limitations/01-gamma-r1-u0.0160.json`
- Command: `kapsam run docs/research/limitations/01-gamma-r1-u0.0160.json --format json`
- The program returns: exit status 0; acceptance limit 1.968; R_C = 1.534654e−5; residual P(accept) − P(conform) + R_P − R_C = −5.268e−13; warnings: none
- A correct evaluation gives: R_C = 1.534654e−5
- Status: control: agrees

**1.4** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.0146; guard band r = 1; L/u = 1301

- Input: `docs/research/limitations/01-gamma-r1-u0.0146.json`
- Command: `kapsam run docs/research/limitations/01-gamma-r1-u0.0146.json --format json`
- The program returns: exit status 0; acceptance limit 1.9708; R_C = 1.402024e−5; residual P(accept) − P(conform) + R_P − R_C = −4.746e−13; warnings: none
- A correct evaluation gives: R_C = 1.402024e−5
- Status: not present in this build

**1.5** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.0272; guard band r = 2; L/u = 698.5

- Input: `docs/research/limitations/01-gamma-r2-u0.0272.json`
- Command: `kapsam run docs/research/limitations/01-gamma-r2-u0.0272.json --format json`
- The program returns: exit status 0; acceptance limit 1.8912; R_C = 2.193089e−8; residual P(accept) − P(conform) + R_P − R_C = −3.066e−14; warnings: none
- A correct evaluation gives: R_C = 2.193089e−8
- Status: control: agrees

**1.6** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.0237; guard band r = 2; L/u = 801.7

- Input: `docs/research/limitations/01-gamma-r2-u0.0237.json`
- Command: `kapsam run docs/research/limitations/01-gamma-r2-u0.0237.json --format json`
- The program returns: exit status 0; acceptance limit 1.9052; R_C = 1.914474e−8; residual P(accept) − P(conform) + R_P − R_C = −2.348e−14; warnings: none
- A correct evaluation gives: R_C = 1.914474e−8
- Status: not present in this build

**1.7** — lognormal prior, meanlog 0, sdlog 0.4; upper limit 1.93; u = 0.0965; acceptance limit = tolerance limit; L/u = 1239

- Input: `docs/research/limitations/01-lognormal-sdlog0.40.json`
- Command: `kapsam run docs/research/limitations/01-lognormal-sdlog0.40.json --format json`
- The program returns: exit status 0; acceptance limit 1.93; R_C = 0.004424263; residual P(accept) − P(conform) + R_P − R_C = 4.816e−14; warnings: none
- A correct evaluation gives: R_C = 0.004424263
- Status: control: agrees

**1.8** — lognormal prior, meanlog 0, sdlog 0.45; upper limit 2.1; u = 0.105; acceptance limit = tolerance limit; L/u = 2089

- Input: `docs/research/limitations/01-lognormal-sdlog0.45.json`
- Command: `kapsam run docs/research/limitations/01-lognormal-sdlog0.45.json --format json`
- The program returns: exit status 0; acceptance limit 2.1; R_C = 0.003952328; residual P(accept) − P(conform) + R_P − R_C = 2.93e−14; warnings: none
- A correct evaluation gives: R_C = 0.003952328
- Status: not present in this build

**1.9** — lognormal prior, meanlog 0, sdlog 1.5; upper limit 1; u = 0.1; acceptance limit = tolerance limit; L/u = 6.57e8

- Input: `docs/research/limitations/01-lognormal-sdlog1.5.json`
- Command: `kapsam run docs/research/limitations/01-lognormal-sdlog1.5.json --format json`
- The program returns: exit status 0; acceptance limit 1; R_C = 0.00999547; residual P(accept) − P(conform) + R_P − R_C = 1.111e−14; warnings: none
- A correct evaluation gives: R_C = 0.00999547
- Status: not present in this build

**1.10** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.02; required R_C 0.0001; L/u = 950.0

- Input: `docs/research/limitations/01-target-1e-4-u0.020.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.020.json --format json`
- The program returns: exit status 0; acceptance limit 1.9738001813427914; r = 0.655; printed R_C = 0.0001; residual −9.984e−14; warnings: none
- A correct evaluation gives: acceptance limit 1.973800 (r = 0.6550), where R_C = 0.0001; at the limit that the program returns the risk is 0.0001 (ratio to the requirement 1.000)
- Status: control: agrees

**1.11** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.012; required R_C 0.0001; L/u = 1583

- Input: `docs/research/limitations/01-target-1e-4-u0.012.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.012.json --format json`
- The program returns: exit status 0; acceptance limit 1.9872404891339763; r = 0.5316; printed R_C = 0.0001; residual −2.914e−13; warnings: none
- A correct evaluation gives: acceptance limit 1.987240 (r = 0.5316), where R_C = 0.0001; at the limit that the program returns the risk is 0.0001 (ratio to the requirement 1.000)
- Status: not present in this build

**1.12** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.01; required R_C 0.0001; L/u = 1900

- Input: `docs/research/limitations/01-target-1e-4-u0.010.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.010.json --format json`
- The program returns: exit status 0; acceptance limit 1.9903088284379837; r = 0.4846; printed R_C = 0.0001; residual −2.483e−13; warnings: none
- A correct evaluation gives: acceptance limit 1.990309 (r = 0.4846), where R_C = 0.0001; at the limit that the program returns the risk is 0.0001 (ratio to the requirement 1.000)
- Status: not present in this build

**1.13** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.01; required R_C 1e−5; L/u = 1900

- Input: `docs/research/limitations/01-target-1e-5-u0.010.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-5-u0.010.json --format json`
- The program returns: exit status 0; acceptance limit 1.9801371439401647; r = 0.9931; printed R_C = 1e−5; residual −2.991e−13; warnings: none
- A correct evaluation gives: acceptance limit 1.980137 (r = 0.9931), where R_C = 1e−5; at the limit that the program returns the risk is 1e−5 (ratio to the requirement 1.000)
- Status: not present in this build

**1.14** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.001; required R_C 1e−5; L/u = 19000

- Input: `docs/research/limitations/01-target-1e-5-u0.001.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-5-u0.001.json --format json`
- The program returns: exit status 0; acceptance limit 1.999025449977053; r = 0.4873; printed R_C = 1e−5; residual −3.182e−14; warnings: none
- A correct evaluation gives: acceptance limit 1.999025 (r = 0.4873), where R_C = 1e−5; at the limit that the program returns the risk is 1e−5 (ratio to the requirement 1.000)
- Status: not present in this build

*Where the result changes in these inputs.* gamma prior, no guard band: R_C agrees at L/u = 1727 (1.1) and agrees at 1900 (1.2); guard band r = 1: R_C agrees at L/u = 1188 (1.3) and agrees at 1301 (1.4); guard band r = 2: R_C agrees at L/u = 698.5 (1.5) and agrees at 801.7 (1.6); lognormal prior, no guard band: R_C agrees at L/u = 1239 (1.7) and agrees at 2089 (1.8). With sdlog 1.5 (1.9) it agrees.

*The residual as a diagnostic.* No row 1.1–1.9 has a wrong R_C in this build, so there is nothing to diagnose.

## 2. The result of the search for a required consumer's risk is not verified

**Status: not present in this build.**

*Limitation.* With `target_consumer_risk` the program searches the guard-band multiplier r by bisection and reports the result without checking that the risk at that r equals the requirement. The R_C printed with the result can differ from the requirement, and the rule can be reported as `guarded_rejection` (with |r| below 1e-10) although the input asks for `guarded_acceptance`; the report nevertheless states that r was found for the required risk.

*Inputs concerned.* The inputs of item 1 with `target_consumer_risk`: the search fails where R_C itself is wrong.

*Workaround.* Compare the printed R_C with the requirement and the printed rule with the rule of the input; if either differs, the result is not valid.

*Reference.* None is needed: the requirement and the rule are those of the input file.

**2.1** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.02; required R_C 0.0001; L/u = 950.0

- Input: `docs/research/limitations/01-target-1e-4-u0.020.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.020.json --format json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.020.json`
- The program returns: exit status 0; printed R_C = 0.0001 against the requirement 0.0001; rule `guarded_acceptance`, r = 0.655; warnings: none; the Markdown report says: "The guard-band multiplier r was found for the required global consumer's risk 0.01 %."
- A correct evaluation gives: R_C = 0.0001 with the rule `guarded_acceptance`, or an error that the requirement cannot be met
- Status: control: agrees

**2.2** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.012; required R_C 0.0001; L/u = 1583

- Input: `docs/research/limitations/01-target-1e-4-u0.012.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.012.json --format json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.012.json`
- The program returns: exit status 0; printed R_C = 0.0001 against the requirement 0.0001; rule `guarded_acceptance`, r = 0.5316; warnings: none; the Markdown report says: "The guard-band multiplier r was found for the required global consumer's risk 0.01 %."
- A correct evaluation gives: R_C = 0.0001 with the rule `guarded_acceptance`, or an error that the requirement cannot be met
- Status: not present in this build

**2.3** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.01; required R_C 0.0001; L/u = 1900

- Input: `docs/research/limitations/01-target-1e-4-u0.010.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.010.json --format json`
- Command: `kapsam run docs/research/limitations/01-target-1e-4-u0.010.json`
- The program returns: exit status 0; printed R_C = 0.0001 against the requirement 0.0001; rule `guarded_acceptance`, r = 0.4846; warnings: none; the Markdown report says: "The guard-band multiplier r was found for the required global consumer's risk 0.01 %."
- A correct evaluation gives: R_C = 0.0001 with the rule `guarded_acceptance`, or an error that the requirement cannot be met
- Status: not present in this build

**2.4** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.01; required R_C 1e−5; L/u = 1900

- Input: `docs/research/limitations/01-target-1e-5-u0.010.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-5-u0.010.json --format json`
- Command: `kapsam run docs/research/limitations/01-target-1e-5-u0.010.json`
- The program returns: exit status 0; printed R_C = 1e−5 against the requirement 1e−5; rule `guarded_acceptance`, r = 0.9931; warnings: none; the Markdown report says: "The guard-band multiplier r was found for the required global consumer's risk < 0.01 %."
- A correct evaluation gives: R_C = 1e−5 with the rule `guarded_acceptance`, or an error that the requirement cannot be met
- Status: not present in this build

**2.5** — gamma prior, mean 1, s.d. 0.5; upper limit 2; u = 0.001; required R_C 1e−5; L/u = 19000

- Input: `docs/research/limitations/01-target-1e-5-u0.001.json`
- Command: `kapsam run docs/research/limitations/01-target-1e-5-u0.001.json --format json`
- Command: `kapsam run docs/research/limitations/01-target-1e-5-u0.001.json`
- The program returns: exit status 0; printed R_C = 1e−5 against the requirement 1e−5; rule `guarded_acceptance`, r = 0.4873; warnings: none; the Markdown report says: "The guard-band multiplier r was found for the required global consumer's risk < 0.01 %."
- A correct evaluation gives: R_C = 1e−5 with the rule `guarded_acceptance`, or an error that the requirement cannot be met
- Status: not present in this build

## 3. Probability of acceptance and producer's risk with a lognormal prior of large sdlog

**Status: not present in this build.**

*Limitation.* With a lognormal prior the global producer's risk R_P carries an error that grows in proportion to the upper end of the integration range, exp(meanlog + 12 sdlog), and the probability of acceptance fails once that range is too long for the depth of the quadrature. For a large sdlog both are wrong in the first digits and can exceed 1; exit status 0, no warning.

*Inputs concerned.* Lognormal prior with sdlog from about 2.5–3. The rows show sdlog 2.5, 3.0 and 3.5 for the tolerance limit 1 and u = 0.1. The control is sdlog 1.5, where the error of R_P is at the limit of what counts as agreement here (10⁻⁶ relative).

*Workaround.* None in the program. A probability outside [0, 1] shows the failure, a smaller error does not; the residual of item 1 is not zero in these rows.

*Reference.* R_P and R_C from the integrals of the header of the script; P(accept) = G(T) − R_P + R_C.

**3.1** — lognormal prior, meanlog 0, sdlog 1.5; upper limit 1; u = 0.1; acceptance limit = tolerance limit; L/u = 6.57e8

- Input: `docs/research/limitations/01-lognormal-sdlog1.5.json`
- Command: `kapsam run docs/research/limitations/01-lognormal-sdlog1.5.json --format json`
- The program returns: exit status 0; P(accept) = 0.4986589; R_P = 0.01133652 (differences from the reference 1.08e−14 and 9.63e−16); residual 1.111e−14; warnings: none
- A correct evaluation gives: P(accept) = 0.4986589; R_P = 0.01133652
- Status: control: agrees

**3.2** — lognormal prior, meanlog 0, sdlog 2.5; upper limit 1; u = 0.1; acceptance limit = tolerance limit; L/u = 1.07e14

- Input: `docs/research/limitations/03-lognormal-sdlog2.5.json`
- Command: `kapsam run docs/research/limitations/03-lognormal-sdlog2.5.json --format json`
- The program returns: exit status 0; P(accept) = 0.4991918; R_P = 0.006810176 (differences from the reference 1.17e−14 and 6.58e−16); residual 1.199e−14; warnings: none
- A correct evaluation gives: P(accept) = 0.4991918; R_P = 0.006810176
- Status: not present in this build

**3.3** — lognormal prior, meanlog 0, sdlog 3; upper limit 1; u = 0.1; acceptance limit = tolerance limit; L/u = 4.31e16

- Input: `docs/research/limitations/03-lognormal-sdlog3.0.json`
- Command: `kapsam run docs/research/limitations/03-lognormal-sdlog3.0.json --format json`
- The program returns: exit status 0; P(accept) = 0.499326; R_P = 0.005676333 (differences from the reference −3e−13 and 5.62e−16); residual −2.992e−13; warnings: none
- A correct evaluation gives: P(accept) = 0.499326; R_P = 0.005676333
- Status: not present in this build

**3.4** — lognormal prior, meanlog 0, sdlog 3.5; upper limit 1; u = 0.1; acceptance limit = tolerance limit; L/u = 1.74e19

- Input: `docs/research/limitations/03-lognormal-sdlog3.5.json`
- Command: `kapsam run docs/research/limitations/03-lognormal-sdlog3.5.json --format json`
- The program returns: exit status 0; P(accept) = 0.499422; R_P = 0.004866042 (differences from the reference 2.83e−14 and 4.89e−16); residual 2.865e−14; warnings: none
- A correct evaluation gives: P(accept) = 0.499422; R_P = 0.004866042
- Status: not present in this build

## 4. Coverage factor when every first-order sensitivity coefficient is zero

**Status: not present in this build.**

*Limitation.* When all first-order sensitivity coefficients are zero at the estimates and the standard uncertainty comes from the higher-order terms (`higher_order: true`), the effective degrees of freedom come out as −0.0 instead of infinite. The coverage factor for 95 % is then that of one degree of freedom, 12.71 instead of 1.96, so that the expanded uncertainty and the coverage interval of the GUM uncertainty framework are 6.48 times too wide, without a warning; the estimate and the standard uncertainty are right. With `dof_rounding: exact` the program crashes instead of returning a result. A related case: when an input with zero sensitivity contributes only through the higher-order terms, ν_eff is limited to the sum of the degrees of freedom of the other components, and the expanded uncertainty is too large.

*Inputs concerned.* Models evaluated at a point where every first derivative is zero, for example Y = X1² + X2² at x1 = x2 = 0: the three library projects of JCGM 101:2008, 9.4, with x1 = 0 (`jcgm101-9.4-comparison-loss-x000`, `-x000-correlated`, `-x000-correlated-higher-order`). Row 4.3 has the model and the data of the first of them. Its consequence: the 95 % coverage interval of the GUM uncertainty framework with higher-order terms that the documents print for this row — half-width 98 × 10⁻⁶ = 1.96 × 50 × 10⁻⁶, [−98, 98] × 10⁻⁶ in Table 8 of JCGM 101:2008 and [−48, 148] × 10⁻⁶ in Table 16.1 of JCGM GUM-5:2026 — is not reproduced; the estimate and the standard uncertainty of that row are, and the library compares only these and the Monte Carlo results.

*Workaround.* State the coverage factor in the project (`analysis.gum.coverage_factor`, row 4.5), or report the Monte Carlo coverage interval, which is not affected.

*Reference.* ν_eff is infinite when no input has finite degrees of freedom, and the coverage factor is then the normal quantile z₀.₉₇₅ (SciPy). The standard uncertainty of a sum of squares of normal quantities with mean zero is √(2 tr Σ²) and its mean tr Σ (NumPy). Row 4.4: Welch–Satterthwaite formula with the combined variance, in rational arithmetic.

**4.1** — Y = X1², X1 normal with mean 0 and s.d. 1, higher-order terms

- Input: `docs/research/limitations/04-zero-sensitivity.json`
- Command: `kapsam run docs/research/limitations/04-zero-sensitivity.json --format json`
- The program returns: exit status 0; y = 1; u = 1.41421; ν_eff = ∞; k = 1.95996; U = 2.77181; interval [−1.77181, 3.77181]; warnings: `zero_sensitivity`
- A correct evaluation gives: y = 1; u = 1.41421; ν_eff = ∞; k = 1.95996; U = 2.77181
- Status: not present in this build

**4.2** — the same with `dof_rounding: exact`

- Input: `docs/research/limitations/04-zero-sensitivity-exact.json`
- Command: `kapsam run docs/research/limitations/04-zero-sensitivity-exact.json --format json`
- The program returns: exit status 0; y = 1; u = 1.41421; ν_eff = ∞; k = 1.95996; U = 2.77181; interval [−1.77181, 3.77181]; warnings: `zero_sensitivity`
- A correct evaluation gives: y = 1; u = 1.41421; ν_eff = ∞; k = 1.95996; U = 2.77181
- Status: not present in this build

**4.3** — δY = 10⁶ (X1² + X2²), x1 = x2 = 0, u(x1) = u(x2) = 0.005, higher-order terms (unit 10⁻⁶)

- Input: `docs/research/limitations/04-comparison-loss-x1-0.json`
- Command: `kapsam run docs/research/limitations/04-comparison-loss-x1-0.json --format json`
- The program returns: exit status 0; y = 50; u = 50; ν_eff = ∞; k = 1.95996; U = 97.9982; interval [−47.9982, 147.998]; warnings: `zero_sensitivity`; half-width 1 times the reference
- A correct evaluation gives: y = 50; u = 50; ν_eff = ∞; k = 1.95996; U = 97.9982; interval [−47.9982, 147.998]
- Status: not present in this build

**4.4** — Y = X1² + X2, both normal with mean 0 and s.d. 1, X2 with 4 degrees of freedom, higher-order terms

- Input: `docs/research/limitations/04-zero-sensitivity-mixed.json`
- Command: `kapsam run docs/research/limitations/04-zero-sensitivity-mixed.json --format json`
- The program returns: exit status 0; y = 1; u = 1.73205; ν_eff = 35.999999999999993; k = 2.02809; U = 3.51276; interval [−2.51276, 4.51276]; warnings: none; U 1 times the reference
- A correct evaluation gives: u = 1.73205; ν_eff = 36; k = 2.02809; U = 3.51276
- Status: not present in this build

**4.5** — as 4.1 with `coverage_factor: 2`

- Input: `docs/research/limitations/04-zero-sensitivity-k2.json`
- Command: `kapsam run docs/research/limitations/04-zero-sensitivity-k2.json --format json`
- The program returns: exit status 0; y = 1; u = 1.41421; ν_eff = ∞; k = 2; U = 2.82843; interval [−1.82843, 3.82843]; warnings: `zero_sensitivity`
- A correct evaluation gives: U = 2u = 2.82843
- Status: the workaround works

## 5. Truncation of the effective degrees of freedom to an integer

**Status: not present in this build.**

*Limitation.* By default the effective degrees of freedom are truncated to the next lower integer before the coverage factor is taken from the t-distribution. When the Welch–Satterthwaite formula gives an integer in exact arithmetic, rounding in floating point can leave the computed value one unit in the last place below that integer, and the coverage factor is then that of ν − 1.

*Inputs concerned.* A single component with finite degrees of freedom, or equal components; whether the last place is lost depends on the numbers. The error is on the safe side (k too large): by a factor of 2.95 for ν = 2, by 3.5 % for ν = 7, less for larger ν.

*Workaround.* `dof_rounding: exact` uses the value without truncation; or state the coverage factor.

*Reference.* ν from the Welch–Satterthwaite formula in rational arithmetic on the numbers of the file; k = t₀.₉₇₅(ν) from SciPy, checked with mpmath.

**5.1** — Y = X1 + X2, both with u = 0.45 and 1 degree of freedom

- Input: `docs/research/limitations/05-two-equal-components.json`
- Command: `kapsam run docs/research/limitations/05-two-equal-components.json --format json`
- The program returns: exit status 0; ν_eff = 1.9999999999999993; k = 4.30265, 1 times the reference; warnings: none
- A correct evaluation gives: ν_eff = 2; k = 4.30265
- Status: not present in this build

**5.2** — Y = X1, a t-distribution with 7 degrees of freedom and scale 0.45

- Input: `docs/research/limitations/05-single-t-dof7.json`
- Command: `kapsam run docs/research/limitations/05-single-t-dof7.json --format json`
- The program returns: exit status 0; ν_eff = 6.9999999999999991; k = 2.36462, 1 times the reference; warnings: none
- A correct evaluation gives: ν_eff = 7; k = 2.36462
- Status: not present in this build

## 6. t-distributed input with fewer than one degree of freedom

**Status: not present in this build.**

*Limitation.* A t-distribution with ν < 1 is accepted, but the Monte Carlo sampler and the coverage factor of the GUM uncertainty framework treat it as ν = 1: the Monte Carlo coverage interval and k are those of one degree of freedom. The warning that the program gives (no finite variance) says that the coverage interval remains valid, which is not the case here.

*Inputs concerned.* Inputs of type `t` with `dof` below 1.

*Workaround.* None; do not use ν < 1.

*Reference.* The 97.5 % quantile of the t-distribution with ν degrees of freedom (SciPy, checked with mpmath) is the half-width of the 95 % interval of Y = X and the coverage factor. From 1 000 000 trials the quantile has a relative standard error of 1.2 % (√(p(1 − p)/M) over the density at the quantile); the predicate allows 10 %.

**6.1** — Y = X, X a t-distribution with ν = 0.5 and scale 1; 1 000 000 trials, seed 777

- Input: `docs/research/limitations/06-t-dof0.5.json`
- Command: `kapsam run docs/research/limitations/06-t-dof0.5.json --format json`
- The program returns: exit status 0; Monte Carlo 95 % interval [−164.338, 163.878], which holds 95.0 % of the distribution; k = 164.558; warnings: `validation_inconclusive`, `infinite_variance_input`
- A correct evaluation gives: interval ±164.558; k = 164.558 (for comparison, one degree of freedom: 12.7062)
- Status: not present in this build

## 7. Correlations between input quantities

**Status: not present in this build.**

*Limitation.* (a) Whether the correlation matrix is positive semi-definite is checked only when the Monte Carlo method runs; without it the GUM uncertainty framework accepts a matrix that is no correlation matrix. (b) When the same pair of quantities is given twice, the last value is used without a message. (c) With a correlation coefficient of exactly ±1 and a model in which the two contributions cancel, the combined variance is the sum of the squared contributions plus a correlation term that removes it again; a third contribution that is small against the two is rounded away in the sum, and the GUM standard uncertainty can be 0. (d) In the Monte Carlo method the factorisation of the covariance matrix treats a pivot below 10⁻¹² (relative) as zero: a correlation with 1 − r² ≤ 10⁻¹² is sampled as exactly ±1, so that the standard uncertainty of a difference of the two quantities is wrong.

*Inputs concerned.* (a) projects without Monte Carlo (`"mcm": null` or `--no-mcm`); (b) any project; (c) |r| = 1 with a third contribution whose variance is below about 2.2e−16 (the spacing of double-precision numbers) of the two that cancel: it is lost entirely, a larger one in part; (d) 1 − r² ≤ 10⁻¹², that is |r| closer to 1 than about 5 × 10⁻¹³, where the result depends on the difference of the correlated quantities.

*Workaround.* (a) run the Monte Carlo method once, which reports the error; (b) give each pair once; (c), (d) compare the GUM and the Monte Carlo standard uncertainty: in the rows below they differ where one of them is wrong, and the validation of the GUM result (JCGM 101, clause 8) then fails.

*Reference.* Eigenvalues of the correlation matrix (NumPy). Standard uncertainty of a sum or difference with correlation, u² = Σ u_i² + 2 Σ r_ij s_i s_j u_i u_j, in rational arithmetic on the numbers of the file. The predicate allows 5 % for Monte Carlo values. From 200 000 trials a Monte Carlo standard uncertainty has a relative standard error of 0.16 % (1/√(2(M − 1)), normal output).

**7.1** — Y = X1 + X2 + X3, s.d. 1 each, r = 0.9, 0.9, −0.9

- Input: `docs/research/limitations/07-not-positive-definite.json`
- Command: `kapsam run docs/research/limitations/07-not-positive-definite.json --no-mcm --format json`
- Command: `kapsam run docs/research/limitations/07-not-positive-definite.json --format json`
- The program returns: without Monte Carlo: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/07-not-positive-definite.json: invalid correlation: the covariance matrix of X1, X2, X3 is not positive definite [JCGM 101 C.5.2 note 2]`; with Monte Carlo: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/07-not-positive-definite.json: invalid correlation: the covariance matrix of X1, X2, X3 is not positive definite [JCGM 101 C.5.2 note 2]`
- A correct evaluation gives: an error in both runs: the smallest eigenvalue of the matrix is −0.8
- Status: not present in this build

**7.2** — Y = X1 + X2, s.d. 1 each, r(X1, X2) = 0.9 and r(X2, X1) = −0.9

- Input: `docs/research/limitations/07-pair-given-twice.json`
- Command: `kapsam run docs/research/limitations/07-pair-given-twice.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/07-pair-given-twice.json: invalid correlation: r(X2, X1) is given twice, as 0.9 and as -0.9`
- A correct evaluation gives: an error: the two values contradict each other (u = 1.94936 with the first, 0.447214 with the second)
- Status: not present in this build

**7.3** — Y = X1 − X2 + X3, s.d. 1, 1 and 10⁻⁹, r(X1, X2) = 1

- Input: `docs/research/limitations/07-full-correlation-cancellation.json`
- Command: `kapsam run docs/research/limitations/07-full-correlation-cancellation.json --format json`
- The program returns: exit status 0; GUM u = 1e−9; Monte Carlo u = 1.00079e−9; warnings: `validation_inconclusive`
- A correct evaluation gives: u = 1e−9
- Status: not present in this build

**7.4** — Y = X1 − X2, s.d. 1 each, r = 0.999999999999 (1 − r² = 2e−12)

- Input: `docs/research/limitations/07-correlation-1-1e-12.json`
- Command: `kapsam run docs/research/limitations/07-correlation-1-1e-12.json --format json`
- The program returns: exit status 0; GUM u = 1.4142e−6; Monte Carlo u = 1.41346e−6; warnings: `cancellation`, `validation_inconclusive`
- A correct evaluation gives: u = 1.4142e−6
- Status: control: agrees

**7.5** — Y = X1 − X2, s.d. 1 each, r = 0.9999999999999 (1 − r² = 2e−13)

- Input: `docs/research/limitations/07-correlation-1-1e-13.json`
- Command: `kapsam run docs/research/limitations/07-correlation-1-1e-13.json --format json`
- The program returns: exit status 0; GUM u = 4.47283e−7; Monte Carlo u = 4.4705e−7; warnings: `cancellation`, `validation_inconclusive`
- A correct evaluation gives: u = 4.47283e−7
- Status: not present in this build

## 8. Very small and very large standard deviations

**Status: not present in this build.**

*Limitation.* (a) The standard uncertainty of an input is taken from the variance of its distribution. When the square of the standard deviation is below the range of normal double-precision numbers it loses digits and then becomes zero; the input is then treated as exactly known and the GUM standard uncertainty is 0, without a warning, also when the sensitivity coefficient is so large that the contribution is of ordinary size. (b) The Monte Carlo sampling of correlated inputs multiplies two variances; when that product overflows, the samples have no spread and the Monte Carlo standard uncertainty is 0. (c) The Welch–Satterthwaite formula has the fourth powers of the standard uncertainties; when they overflow or underflow, the effective degrees of freedom are returned as the sum of the degrees of freedom of the inputs, without a warning, and the coverage factor is too small.

*Inputs concerned.* (a) standard deviations below about 1.49e−154 (the square root of the smallest normal double); the square is zero below about 1.6e−162. (b) correlated inputs with standard deviations above about 1.16e77 (the fourth root of the largest double). (c) inputs with finite degrees of freedom and a combined standard uncertainty above about 1.16e77 or below about 1.22e−77. Quantities expressed in ordinary units are far from all three.

*Workaround.* Express the quantities in other units. In both cases the GUM and the Monte Carlo standard uncertainty differ, and the validation of the GUM result fails.

*Reference.* u(y) = |c| u(x) for Y = cX and u(y) = c √(u₁² + u₂² + 2 r u₁ u₂) for Y = c (X1 + X2), with mpmath (30 digits) on the numbers of the file. The predicate allows 5 % for Monte Carlo values (200 000 trials). For (c): ν_eff from the Welch–Satterthwaite formula in rational arithmetic on the numbers of the file, truncated to an integer; k = t₀.₉₇₅(ν) from SciPy, checked with mpmath.

**8.1** — Y = 1e150 · X, X normal with s.d. 1e−150

- Input: `docs/research/limitations/08-sd-1e-150.json`
- Command: `kapsam run docs/research/limitations/08-sd-1e-150.json --format json`
- The program returns: exit status 0; GUM u = 1; Monte Carlo u = 0.999264; warnings: `validation_inconclusive`
- A correct evaluation gives: u = 1
- Status: control: agrees

**8.2** — Y = 1e170 · X, X normal with s.d. 1e−170

- Input: `docs/research/limitations/08-sd-1e-170.json`
- Command: `kapsam run docs/research/limitations/08-sd-1e-170.json --format json`
- The program returns: exit status 0; GUM u = 1; Monte Carlo u = 0.999264; warnings: `validation_inconclusive`
- A correct evaluation gives: u = 1
- Status: not present in this build

**8.3** — Y = 1e−77 · (X1 + X2), both normal with s.d. 1e77, r = 0.5

- Input: `docs/research/limitations/08-sd-1e77-correlated.json`
- Command: `kapsam run docs/research/limitations/08-sd-1e77-correlated.json --format json`
- The program returns: exit status 0; GUM u = 1.73205; Monte Carlo u = 1.72853; warnings: `validation_inconclusive`
- A correct evaluation gives: u = 1.73205
- Status: control: agrees

**8.4** — Y = 1e−78 · (X1 + X2), both normal with s.d. 1e78, r = 0.5

- Input: `docs/research/limitations/08-sd-1e78-correlated.json`
- Command: `kapsam run docs/research/limitations/08-sd-1e78-correlated.json --format json`
- The program returns: exit status 0; GUM u = 1.73205; Monte Carlo u = 1.72853; warnings: `validation_inconclusive`
- A correct evaluation gives: u = 1.73205
- Status: not present in this build

**8.5** — Y = X1 + X2, normal with s.d. 3e70 and 1e70, 2 and 100 degrees of freedom

- Input: `docs/research/limitations/08-dof-sd-1e70.json`
- Command: `kapsam run docs/research/limitations/08-dof-sd-1e70.json --format json`
- The program returns: exit status 0; ν_eff = 2.46853; k = 4.30265, 1 times the reference; warnings: none
- A correct evaluation gives: ν_eff = 42659345880287604079336616641834456899051442353529474334290807172/17281301016104507355813603793466343388262136157280301004952857961 = 2.46853; k = 4.30265
- Status: control: agrees

**8.6** — Y = X1 + X2, normal with s.d. 3e80 and 1e80, 2 and 100 degrees of freedom

- Input: `docs/research/limitations/08-dof-sd-1e80.json`
- Command: `kapsam run docs/research/limitations/08-dof-sd-1e80.json --format json`
- The program returns: exit status 0; ν_eff = 2.46853; k = 4.30265, 1 times the reference; warnings: none
- A correct evaluation gives: ν_eff = 33299958654878352593201622320494499617509080574521558736143363932900/13489813251091220399316601752886834939480542386781415064675426983041 = 2.46853; k = 4.30265
- Status: not present in this build

## 9. Beta distribution with a negative standard deviation

**Status: not present in this build.**

*Limitation.* A beta distribution given by its mean and standard deviation is accepted with a negative standard deviation; the result is that of the absolute value. Other distributions reject a negative standard deviation with an error (control).

*Inputs concerned.* Inputs of type `beta` given by `mean` and `sd`.

*Workaround.* None needed beyond a correct input; a sign error in the file is not detected.

*Reference.* None: a negative number is not a standard deviation, so the correct outcome is an error.

**9.1** — Y = X, X a beta distribution with mean 0.5 and s.d. −0.1

- Input: `docs/research/limitations/09-beta-negative-sd.json`
- Command: `kapsam run docs/research/limitations/09-beta-negative-sd.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/09-beta-negative-sd.json: invalid distribution: X: beta: sd > 0 required`
- A correct evaluation gives: an error that names the standard deviation
- Status: not present in this build

**9.2** — Y = X, X normal with mean 0.5 and s.d. −0.1

- Input: `docs/research/limitations/09-normal-negative-sd.json`
- Command: `kapsam run docs/research/limitations/09-normal-negative-sd.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/09-normal-negative-sd.json: invalid distribution: X: normal: mean must be finite and sd ≥ 0`
- A correct evaluation gives: an error that names the standard deviation
- Status: control: agrees

## 10. Reported result: calibration and measurement capability, and an estimate outside a bound

**Status: not present in this build.**

*Limitation.* (a) When the evaluated expanded uncertainty is smaller than the laboratory's calibration and measurement capability (CMC), the CMC is reported instead. It is then rounded to two significant digits by the rule for expanded uncertainties (ordinary rounding unless that lowers the value by more than 5 %), so that a CMC given with more digits can be reported up to 5 % below its own value. (b) When the estimate lies outside a physical bound of the measurand (`lower_bound`, `upper_bound`), the interval y ± U truncated at the bound is written with its lower end above its upper end. The report says in the same sentence that the estimate lies outside the bounds and that the Monte Carlo result restricted to the bounds should be reported.

*Inputs concerned.* (a) a CMC given with more than two significant digits whose rounding to two digits goes down (1.04 → 1.0; 1.06 → 1.1 is the control); (b) an estimate beyond a bound by more than U.

*Workaround.* (a) give the CMC with two significant digits; (b) report the Monte Carlo result, as the report says.

*Reference.* (a) the CMC of the file; a reported expanded uncertainty must not be below it. (b) the two ends of the interval as the program prints them.

**10.1** — Y = X1, normal with mean 1 and s.d. 0.01; CMC 1.04 as an expanded uncertainty

- Input: `docs/research/limitations/10-cmc-1.04.json`
- Command: `kapsam run docs/research/limitations/10-cmc-1.04.json`
- Command: `kapsam run docs/research/limitations/10-cmc-1.04.json --format json`
- The program returns: exit status 0; evaluated U = 0.0196; the Markdown report gives "Y = (1.0 ± 1.1)"
- A correct evaluation gives: a reported U not below the CMC 1.04: 1.1 with two significant digits
- Status: not present in this build

**10.2** — Y = X1, normal with mean 1 and s.d. 0.01; CMC 1.06 as an expanded uncertainty

- Input: `docs/research/limitations/10-cmc-1.06.json`
- Command: `kapsam run docs/research/limitations/10-cmc-1.06.json`
- Command: `kapsam run docs/research/limitations/10-cmc-1.06.json --format json`
- The program returns: exit status 0; evaluated U = 0.0196; the Markdown report gives "Y = (1.0 ± 1.1)"
- A correct evaluation gives: a reported U not below the CMC 1.06: 1.1 with two significant digits
- Status: control: agrees

**10.3** — Y = X1, normal with mean 1.2 and s.d. 0.01; `upper_bound` 1

- Input: `docs/research/limitations/10-estimate-outside-bound.json`
- Command: `kapsam run docs/research/limitations/10-estimate-outside-bound.json --format json`
- Command: `kapsam run docs/research/limitations/10-estimate-outside-bound.json`
- The program returns: exit status 0; `bounded.gum_interval` = null; `bounded.gum_outside` = true; y ± U = [1.1804, 1.2196]; the Markdown report gives "Y = (1.200 ± 0.020)"
- A correct evaluation gives: no interval whose lower end is above its upper end: the whole of y ± U lies beyond the bound
- Status: not present in this build

## 11. What the Monte Carlo warnings cover

**Status: present.**

*Limitation.* (a) The warning that the Monte Carlo standard uncertainty does not converge is given from the inputs: it appears for every t-distributed input with ν ≤ 2, also when the output is bounded and its standard deviation is finite. (b) A model that divides by a quantity whose density is not zero at zero has no variance, but a warning appears only when the sample shows it (a large kurtosis), that is, when trials come near zero. (c) In the adaptive procedure the trials are run in batches of 10 000; a `max_trials` below that is exceeded by the first batch. (d) Row 11.4 checks whether a run of the adaptive procedure that did not converge says so anywhere but in the field `converged` of the JSON output.

*Inputs concerned.* (a) bounded functions (atan, a saturating response) of heavy-tailed inputs; (b) denominators many standard deviations away from zero; (c) `adaptive` with `max_trials` below 10 000.

*Workaround.* (a) the warning can be disregarded when the output is known to be bounded; (b) see the record `robustness.md` for the probability of a denominator near zero; (c) give at least 10 000.

*Reference.* (a) atan of a standard Cauchy quantity is rectangular on (−π/2, π/2), standard deviation π/√12. (b) P(X ≤ 0) and the density of X at zero from the normal distribution (SciPy). (c) the `max_trials` of the file.

**11.1** — Y = atan(X), X a t-distribution with ν = 1 and scale 1; 200 000 trials

- Input: `docs/research/limitations/11-atan-t1.json`
- Command: `kapsam run docs/research/limitations/11-atan-t1.json --format json`
- The program returns: exit status 0; Monte Carlo u = 0.907714; warnings: none
- A correct evaluation gives: u = π/√12 = 0.9069, a finite standard deviation that the sample estimates; no warning that it must not be reported
- Status: not present in this build

**11.2** — Y = 1/X, X normal with mean 1 and s.d. 0.1; 200 000 trials

- Input: `docs/research/limitations/11-reciprocal-normal.json`
- Command: `kapsam run docs/research/limitations/11-reciprocal-normal.json --format json`
- The program returns: exit status 0; Monte Carlo u = 0.10416; warnings: none
- A correct evaluation gives: 1/X has no variance: the density of X at zero is 7.69e−22, not zero. P(X ≤ 0) = 7.62e−24, so that 200 000 trials do not come near zero and the sample cannot show it
- Status: present

**11.3** — Y = X, X normal; adaptive procedure, `ndig` 2, `max_trials` 1000

- Input: `docs/research/limitations/11-adaptive-max-trials-1000.json`
- Command: `kapsam run docs/research/limitations/11-adaptive-max-trials-1000.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/11-adaptive-max-trials-1000.json: invalid option: the adaptive procedure runs batches of 10000 trials and needs at least two of them (JCGM 101 7.9.4): max_trials = 1000 is too small — allow at least 20000 trials or give a fixed number`
- A correct evaluation gives: at most 1000 trials, or an error that `max_trials` is smaller than one block
- Status: not present in this build

**11.4** — Y = X, X normal; adaptive procedure, `ndig` 2, `max_trials` 20000: where the program says that the procedure did not converge

- Input: `docs/research/limitations/11-adaptive-max-trials-20000.json`
- Command: `kapsam run docs/research/limitations/11-adaptive-max-trials-20000.json --format json`
- Command: `kapsam run docs/research/limitations/11-adaptive-max-trials-20000.json`
- The program returns: JSON: trials = 20000; `converged` = false, warnings: `not_converged`; Markdown report: "- ⚠ the adaptive procedure did not reach the requested tolerance"
- A correct evaluation gives: the report says that the procedure did not converge
- Status: not present in this build
- Remark: Not reproduced with the input above: the program says it where the row quotes it, in the Markdown report and in the list `warnings` of the JSON output.

## 12. `kapsam check` compares only the reference values of the project's own type

**Status: not present in this build.**

*Limitation.* `kapsam check` compares the results with the section of `expected` that belongs to the type of the project (`gum` and `mcm` for a measurement model, `topdown` for a top-down evaluation, and so on). Reference values in another section, and Monte Carlo reference values of a project whose Monte Carlo evaluation does not run, are skipped without a message: the project counts as passed, or as having no reference values. Separately, `--trials` of `kapsam run` is not applied to the total global risks of a multicomponent conformity project (`--seed` is).

*Inputs concerned.* Project files written by hand, where a reference value can end up in the wrong section. In the library every reference value is in the section of its project type.

*Workaround.* Count the values: the line `ok … (n values)` gives the number compared; it must equal the number of reference values in the file. For the trials, set `global_trials` in the file.

*Reference.* The number of reference values in the file (rows 12.1–12.3 hold one value that cannot be right, 900 ± 0, so a complete comparison fails); the number of trials asked for on the command line.

**12.1** — a model project with `expected.gum.estimate` 0 ± 0 and `expected.topdown.components.test` 900 ± 0

- Input: `docs/research/limitations/12-check-other-section.json`
- Command: `kapsam check docs/research/limitations/12-check-other-section.json`
- The program returns: exit status 1; output: `FAIL  docs/research/limitations/12-check-other-section.json` / `expected.topdown.components.test: reference value recorded, not compared` / `0 passed, 1 failed, 0 without reference values (1 files)` / `reference values: 2 recorded, 1 compared, 1 not compared`
- A correct evaluation gives: a failure (the value 900 is not the result), or a message that names the value that was not compared; the file holds 2 reference values
- Status: not present in this build

**12.2** — a model project with only `expected.topdown.components.test` 900 ± 0

- Input: `docs/research/limitations/12-check-only-other-section.json`
- Command: `kapsam check docs/research/limitations/12-check-only-other-section.json`
- The program returns: exit status 1; output: `FAIL  docs/research/limitations/12-check-only-other-section.json` / `expected.topdown.components.test: reference value recorded, not compared` / `0 passed, 1 failed, 0 without reference values (1 files)` / `reference values: 1 recorded, 0 compared, 1 not compared`
- A correct evaluation gives: a failure (the value 900 is not the result), or a message that names the value that was not compared; the file holds 1 reference value
- Status: not present in this build

**12.3** — a model project with `"mcm": null`, `expected.gum.estimate` 0 ± 0 and `expected.mcm.estimate` 900 ± 0

- Input: `docs/research/limitations/12-check-mcm-not-run.json`
- Command: `kapsam check docs/research/limitations/12-check-mcm-not-run.json`
- The program returns: exit status 1; output: `FAIL  docs/research/limitations/12-check-mcm-not-run.json` / `expected.mcm.estimate: reference value recorded, not compared` / `0 passed, 1 failed, 0 without reference values (1 files)` / `reference values: 2 recorded, 1 compared, 1 not compared`
- A correct evaluation gives: a failure (the value 900 is not the result), or a message that names the value that was not compared; the file holds 2 reference values
- Status: not present in this build

**12.4** — two components, `global_trials` 20000 in the file, `--trials 1000` on the command line

- Input: `docs/research/limitations/12-multicomponent-trials.json`
- Command: `kapsam run docs/research/limitations/12-multicomponent-trials.json --trials 1000 --format json`
- The program returns: exit status 0; trials = 1000
- A correct evaluation gives: trials = 1000
- Status: not present in this build

## 13. Values out of range that stop the program instead of an error

**Status: not present in this build.**

*Limitation.* Four values of a project file that are outside the range of what they stand for reach a routine that does not accept them, and the program stops with a panic (exit status 101 and a message of the Rust runtime) instead of an error that names the field: degrees of freedom of zero or below for the coverage factor of a top-down evaluation (`coverage_dof`) and for the significance test of its recovery (`dof`), a confidence of that test outside (0, 1), and zero significant digits for the validation of the GUM result (`validation_ndig`). A recovery block with one test without repeated results has no degrees of freedom for the significance test (Σ(nᵢ − 1) = 0 and N − 1 = 0) and stops in the same way, although every value of the file is in range.

*Inputs concerned.* Top-down projects with `coverage_probability` and `coverage_dof`, or with a `recovery` block; projects with one or several output quantities that state `validation_ndig`. No result is returned, so no wrong number is reported.

*Workaround.* State values in range; for a single recovery test without repeated results state `dof` of the recovery block.

*Reference.* None is needed for the four values out of range: the correct outcome is an error that names the field. Control: the coverage factor for 19 degrees of freedom, t₀.₉₇₅(19) from SciPy, checked with mpmath.

**13.1** — top-down evaluation with `coverage_probability` 0.95 and `coverage_dof` 19

- Input: `docs/research/limitations/13-topdown-coverage-dof-19.json`
- Command: `kapsam run docs/research/limitations/13-topdown-coverage-dof-19.json --format json`
- The program returns: exit status 0; k = 2.09302
- A correct evaluation gives: k = 2.09302
- Status: control: agrees

**13.2** — the same with `coverage_dof` 0

- Input: `docs/research/limitations/13-topdown-coverage-dof-0.json`
- Command: `kapsam run docs/research/limitations/13-topdown-coverage-dof-0.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/13-topdown-coverage-dof-0.json: input 'c': coverage_dof > 0 required`
- A correct evaluation gives: an error that names `coverage_dof`
- Status: not present in this build

**13.3** — the same without `coverage_dof`, with one recovery test given by its recovery and standard uncertainty

- Input: `docs/research/limitations/13-recovery-one-test.json`
- Command: `kapsam run docs/research/limitations/13-recovery-one-test.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/13-recovery-one-test.json: input 'u(R)': the significance test of the recovery has no degrees of freedom (one test without repeated results): give dof`
- A correct evaluation gives: an error that says that the test has no degrees of freedom
- Status: not present in this build

**13.4** — two recovery tests, `confidence` 1 for the significance test

- Input: `docs/research/limitations/13-recovery-confidence-1.json`
- Command: `kapsam run docs/research/limitations/13-recovery-confidence-1.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/13-recovery-confidence-1.json: input 'u(R)': confidence must lie in (0, 1)`
- A correct evaluation gives: an error that names `confidence`
- Status: not present in this build

**13.5** — Y = X1 + X2 with the Monte Carlo method and `validation_ndig` 0

- Input: `docs/research/limitations/13-validation-ndig-0.json`
- Command: `kapsam run docs/research/limitations/13-validation-ndig-0.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/13-validation-ndig-0.json: input 'analysis.mcm.validation_ndig': at least one significant digit is required`
- A correct evaluation gives: an error that names `validation_ndig`
- Status: not present in this build

## 14. Posterior conformance probability when the measured value lies far from the process distribution

**Status: not present in this build.**

*Limitation.* With `posterior: true` the conformance probability of a measured value is the ratio of two integrals of the process distribution (the prior) times the normal likelihood of the measured value. The integrals are evaluated with an absolute tolerance, over a range that is cut where the bulk of the prior ends (12 standard deviations of a normal prior, 12 of ln η of a lognormal prior, 40 of a gamma prior). When the measured value lies far from the process distribution both integrals are very small numbers and their ratio loses digits: from about 7 standard deviations of the predictive distribution of the measured value the probability is wrong in the third significant digit. When the posterior reaches the end of the range the part of it outside is left out, and the probability returned is that of the part inside.

*Inputs concerned.* Conformity projects with a process distribution, `posterior: true` and a measured value that the process distribution makes practically impossible (at 7 standard deviations of the predictive distribution the probability of a value that far is below 10⁻¹¹). Such a value puts the process distribution or the measurement in doubt before it says anything about the item; the program gives no message about it. For measured values within 6 standard deviations the probability agrees with the reference to 10⁻⁹ or better (control 14.1; tests of `core/tests/posterior_conformance.rs`).

*Workaround.* None in the program. For a normal prior the posterior is normal, with mean and variance by precision weighting, and the probability can be computed by hand.

*Reference.* Normal prior: the closed form of the normal posterior. Gamma prior: Gauss–Legendre quadrature of prior times likelihood with mpmath at 30 digits, the integrand divided by its largest value on a grid.

**14.1** — prior N(1, 0.1), u = 0.1, upper limit 1.3, measured value 1.71 (5.0 predictive standard deviations from the process mean)

- Input: `docs/research/limitations/14-posterior-normal-5sd.json`
- Command: `kapsam run docs/research/limitations/14-posterior-normal-5sd.json --format json`
- The program returns: exit status 0; conformance probability 0.218338317, relative difference from the reference 2.5e-15; warnings: none
- A correct evaluation gives: conformance probability 0.218338317
- Status: control: agrees

**14.2** — prior N(1, 0.02), u = 0.1, upper limit 1.02, measured value 1.82 (8.0 predictive standard deviations)

- Input: `docs/research/limitations/14-posterior-normal-8sd.json`
- Command: `kapsam run docs/research/limitations/14-posterior-normal-8sd.json --format json`
- The program returns: exit status 0; conformance probability 0.278149231, relative difference from the reference 1.3e-14; warnings: none
- A correct evaluation gives: conformance probability 0.278149231
- Status: not present in this build

**14.3** — prior N(10, 0.05), u = 0.2, tolerance interval [9.95, 10.05], measured value 11.8 (8.7 predictive standard deviations)

- Input: `docs/research/limitations/14-posterior-two-sided.json`
- Command: `kapsam run docs/research/limitations/14-posterior-two-sided.json --format json`
- The program returns: exit status 0; conformance probability 0.123996034, relative difference from the reference 1.5e-14; warnings: none
- A correct evaluation gives: conformance probability 0.123996034
- Status: not present in this build

**14.4** — gamma prior with mean 1 and s.d. 0.5, u = 0.05, upper limit 21.48, measured value 21.5 (41 standard deviations of the prior above its mean)

- Input: `docs/research/limitations/14-posterior-gamma-41sd.json`
- Command: `kapsam run docs/research/limitations/14-posterior-gamma-41sd.json --format json`
- The program returns: exit status 0; conformance probability 0.418012121, relative difference from the reference 1.1e-13; warnings: none
- A correct evaluation gives: conformance probability 0.418012121
- Status: not present in this build

## Found after the release

The items below were found by further searches after the release of version 0.1.6 (21 and 22 December 2026). They are recorded in the same way as the items above but are not counted in the table at the top, which is the record of the search made for that release; the status of each says whether the build named at the top still has it. No reference value of the library is concerned.

### A1. Models whose first- and second-order terms are all zero at the estimates

**Status: not present in this build.**

*Limitation.* When every first- and second-order partial derivative of the model is zero at the estimates, the law of propagation, also with the higher-order terms (`higher_order: true`), returns a standard uncertainty of zero, or only the contribution of the other inputs, with exit status 0 and without a warning. The higher-order terms of the program are those of GUM 5.1.2, note: second derivatives and the third derivatives that come with them; they are exact for a model of degree two in normal inputs, not for a model of higher degree. The warning `zero_sensitivity` is given only when the higher-order terms are not zero (control A1.5).

*Inputs concerned.* Models of degree three or more in which every input appears at a power whose derivatives vanish at its estimate, for example Y = X1² X2 or X1² X2² at x1 = x2 = 0; near such a point (row A1.4) the result is too small as well. No project of the library has such a model.

*Workaround.* Run the Monte Carlo method as well: its standard uncertainty is right, and the validation of the GUM result (JCGM 101, clause 8) then fails and says so (row A1.6).

*Reference.* Exact variances of products of powers of independent normal quantities from their raw moments, E Xᵏ = μ E Xᵏ⁻¹ + (k − 1) σ² E Xᵏ⁻², in rational arithmetic: Var(X1² X2) = E X1⁴ E X2² = μ1⁴ + 6μ1²σ1² + 3σ1⁴ for x2 = 0 and σ2 = 1, and Var(X1² X2²) = 9 − 1 = 8 for standard normal inputs.

**A1.1** — Y = X1² X2, X1 and X2 normal with mean 0 and s.d. 1, higher-order terms

- Input: `docs/research/limitations/A1-x1sq-x2.json`
- Command: `kapsam run docs/research/limitations/A1-x1sq-x2.json --format json`
- The program returns: exit status 0; y = 0; u = 0; warnings: `beyond_second_order`
- A correct evaluation gives: u = 1.73205
- Status: not present in this build

**A1.2** — Y = X1² X2², as A1.1

- Input: `docs/research/limitations/A1-x1sq-x2sq.json`
- Command: `kapsam run docs/research/limitations/A1-x1sq-x2sq.json --format json`
- The program returns: exit status 0; y = 0; u = 0; warnings: `beyond_second_order`
- A correct evaluation gives: u = 2.82843
- Status: not present in this build

**A1.3** — Y = X1² X2 + 0.1 X3, all normal with mean 0 and s.d. 1, first order

- Input: `docs/research/limitations/A1-x1sq-x2-plus-x3.json`
- Command: `kapsam run docs/research/limitations/A1-x1sq-x2-plus-x3.json --format json`
- The program returns: exit status 0; y = 0; u = 0.1; warnings: `beyond_second_order`
- A correct evaluation gives: u = 1.73494
- Status: not present in this build

**A1.4** — Y = X1² X2 with x1 = 0.05, higher-order terms

- Input: `docs/research/limitations/A1-x1sq-x2-at-0.05.json`
- Command: `kapsam run docs/research/limitations/A1-x1sq-x2-at-0.05.json --format json`
- The program returns: exit status 0; y = 0; u = 0.1225; warnings: `beyond_second_order`
- A correct evaluation gives: u = 1.73638
- Status: not present in this build

**A1.5** — Y = X1 X2 at x1 = x2 = 0, higher-order terms: the second-order terms are exact

- Input: `docs/research/limitations/A1-x1-x2.json`
- Command: `kapsam run docs/research/limitations/A1-x1-x2.json --format json`
- The program returns: exit status 0; y = 0; u = 1; warnings: `zero_sensitivity`
- A correct evaluation gives: u = 1
- Status: control: agrees

**A1.6** — A1.1 with the Monte Carlo method (1 000 000 trials, fixed seed)

- Input: `docs/research/limitations/A1-x1sq-x2-mcm.json`
- Command: `kapsam run docs/research/limitations/A1-x1sq-x2-mcm.json --format json`
- The program returns: law of propagation u = 0; Monte Carlo u = 1.73202; validation of the GUM result: failed
- A correct evaluation gives: Monte Carlo u within 1 % of 1.73205; the validation fails
- Status: the workaround works

### A2. Global risks for tolerance limits far from zero

**Status: not present in this build.**

*Limitation.* The global risks of a conformity project are evaluated by quadrature in the variable of the measured quantity. When the tolerance limit and the process distribution lie far from zero compared with the measurement uncertainty, the points of the quadrature lose digits in double precision: the global consumer's and producer's risks lose accuracy, at first slightly, then, beyond about 10¹⁴ times the measurement uncertainty, by per cent, with exit status 0 and without a warning. In between, the program stops with an error that names the cause (row A2.1). A build in which this item is not present evaluates a normal process distribution about its mean and refuses, with an error by name, a limit or a mean that lies more than about 7 × 10¹⁰ measurement uncertainties from zero: there the distance between neighbouring floating-point numbers exceeds 1/65536 of the measurement uncertainty, and a number of the project file is rounded, when it is read, by an amount that nothing shows. Rows A2.5 and A2.6 lie beyond that distance and below the one at which the risks lose accuracy; the controls A2.7 and A2.8 lie below both. The search for the guard band of a required consumer's risk (item 2) fails much nearer to zero: the acceptance limit T − w is formed from the limit as it is given and moves in steps of the distance between neighbouring floating-point numbers at T, the risk at the limit that the search returns then misses the requirement by more than the 10⁻⁸ that the program asks for, and the program stops with an error although the problem has a solution (row A2.9, at 10¹⁰ u). A build in which this is not present searches about the mean of the process distribution as well, and finds the guard band of the same problem about zero (row A2.10). The acceptance limits that it prints are the floating-point numbers nearest to T ∓ w, and the risk that it prints is the risk at these limits.

*Inputs concerned.* Projects in which the tolerance limits and the process distribution are given in a unit in which they are about 10¹⁴ times the measurement uncertainty or more (a wrong number), or about 7 × 10¹⁰ times or more (an error by name in a build that refuses them). The rows have u = 0.1, a normal process distribution with s.d. 1, and an upper limit equal to the process mean b; the risks do not depend on b.

*Workaround.* Give the limits and the process distribution relative to a reference value near them, for example as deviations from a nominal value (row A2.4).

*Reference.* With the limit at the process mean, R_C = R_P = arctan(u/s)/(2π) = 0.0158627587153 for every b (closed form, and the integral ∫₀^∞ φ(x) Φ(−x/u) dx with mpmath; they agree within 10⁻¹²). For rows A2.9 and A2.10: the guard band w at which the consumer's risk of the acceptance interval [T_L + w, T_U − w] equals the requirement, with the risk as an integral in mpmath (30 digits) and the root by brentq, on the numbers of the file less b in rational arithmetic. Row A2.9 counts as present when the program does not return this guard band, be it another number or an error.

**A2.1** — b = 10¹³, that is 10¹⁴ u

- Input: `docs/research/limitations/A2-limit-1e13.json`
- Command: `kapsam run docs/research/limitations/A2-limit-1e13.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A2-limit-1e13.json: input 'conformity': unsupported: conformity: the upper tolerance limit 10000000000000 lies 1.0 × 10¹⁴ measurement uncertainties (u = 0.1) from zero, where floating-point numbers no longer carry the uncertainty; state the limits, the process PDF and the measured values relative to a value near them (for example as deviations from the nominal value)`
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: not present in this build
- Remark: The program refuses the input with an error by name instead of a number.

**A2.2** — b = 10¹⁴

- Input: `docs/research/limitations/A2-limit-1e14.json`
- Command: `kapsam run docs/research/limitations/A2-limit-1e14.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A2-limit-1e14.json: input 'conformity': unsupported: conformity: the upper tolerance limit 100000000000000 lies 1.0 × 10¹⁵ measurement uncertainties (u = 0.1) from zero, where floating-point numbers no longer carry the uncertainty; state the limits, the process PDF and the measured values relative to a value near them (for example as deviations from the nominal value)`
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: not present in this build
- Remark: The program refuses the input with an error by name instead of a number.

**A2.3** — b = 10¹⁵

- Input: `docs/research/limitations/A2-limit-1e15.json`
- Command: `kapsam run docs/research/limitations/A2-limit-1e15.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A2-limit-1e15.json: input 'conformity': unsupported: conformity: the upper tolerance limit 1000000000000000 lies 1.0 × 10¹⁶ measurement uncertainties (u = 0.1) from zero, where floating-point numbers no longer carry the uncertainty; state the limits, the process PDF and the measured values relative to a value near them (for example as deviations from the nominal value)`
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: not present in this build
- Remark: The program refuses the input with an error by name instead of a number.

**A2.4** — b = 0: the same project relative to b

- Input: `docs/research/limitations/A2-limit-0.json`
- Command: `kapsam run docs/research/limitations/A2-limit-0.json --format json`
- The program returns: exit status 0; R_C = 0.0158627587; R_P = 0.0158627587 (+2e-12 % of the reference); warnings: none
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: the workaround works

**A2.5** — b = 10¹¹, that is 10¹² u

- Input: `docs/research/limitations/A2-limit-1e11.json`
- Command: `kapsam run docs/research/limitations/A2-limit-1e11.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A2-limit-1e11.json: input 'conformity': unsupported: conformity: the upper tolerance limit 100000000000 lies 1.0 × 10¹² measurement uncertainties (u = 0.1) from zero, where floating-point numbers no longer carry the uncertainty; state the limits, the process PDF and the measured values relative to a value near them (for example as deviations from the nominal value)`
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: not present in this build
- Remark: The program refuses the input with an error by name instead of a number.

**A2.6** — b = 10¹²

- Input: `docs/research/limitations/A2-limit-1e12.json`
- Command: `kapsam run docs/research/limitations/A2-limit-1e12.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A2-limit-1e12.json: input 'conformity': unsupported: conformity: the upper tolerance limit 1000000000000 lies 1.0 × 10¹³ measurement uncertainties (u = 0.1) from zero, where floating-point numbers no longer carry the uncertainty; state the limits, the process PDF and the measured values relative to a value near them (for example as deviations from the nominal value)`
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: not present in this build
- Remark: The program refuses the input with an error by name instead of a number.

**A2.7** — b = 10⁹, that is 10¹⁰ u

- Input: `docs/research/limitations/A2-limit-1e9.json`
- Command: `kapsam run docs/research/limitations/A2-limit-1e9.json --format json`
- The program returns: exit status 0; R_C = 0.0158627587; R_P = 0.0158627587 (+2e-12 % of the reference); warnings: none
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: control: agrees

**A2.8** — b = 6 × 10⁹, that is 6 × 10¹⁰ u

- Input: `docs/research/limitations/A2-limit-6e9.json`
- Command: `kapsam run docs/research/limitations/A2-limit-6e9.json --format json`
- The program returns: exit status 0; R_C = 0.0158627587; R_P = 0.0158627587 (+2e-12 % of the reference); warnings: none
- A correct evaluation gives: R_C = R_P = 0.0158627587
- Status: control: agrees

**A2.9** — guard band for R_C = 0.001; limits b − 2 and b + 2, process mean b + 0.5, b = 10⁹, that is 10¹⁰ u

- Input: `docs/research/limitations/A2-target-1e9.json`
- Command: `kapsam run docs/research/limitations/A2-target-1e9.json --format json`
- The program returns: exit status 0; guard band w = 0.1068375135; acceptance limits 999999998.1068375 and 1000000001.8931625, at which R_C = 0.001000000048; warnings: none
- A correct evaluation gives: guard band w = 0.1068375135, at which R_C = 0.001
- Status: not present in this build

**A2.10** — the project of row A2.9 relative to b

- Input: `docs/research/limitations/A2-target-0.json`
- Command: `kapsam run docs/research/limitations/A2-target-0.json --format json`
- The program returns: exit status 0; guard band w = 0.1068375135; acceptance limits -1.8931624864707997 and 1.8931624864707997, at which R_C = 0.001; warnings: none
- A correct evaluation gives: guard band w = 0.1068375135, at which R_C = 0.001
- Status: the workaround works

### A3. Contributions that cancel through a correlation coefficient of ±1

**Status: not present in this build.**

*Limitation.* With r(X1, X2) = ±1 and sensitivity coefficients for which the two contributions cancel, the combined variance (c1 u1 ∓ c2 u2)² was formed as the sum c1²u1² + c2²u2² ∓ 2 c1 u1 c2 u2 of rounded products. (a) When the two contributions are not the same floating-point number (7 × 0.1 and 0.7), the rounding of the products is of the size of a third, small contribution: it is lost or replaced by rounding error, without a warning (row 7.3 has the case in which the two are the same number). (b) The sum can come out negative by a few units in the last place; the program then stops with the error that the combined variance is negative and refuses a valid input. In a search over 400 models of this kind with random numbers this happened for 19. (c) The covariance matrix of several output quantities (JCGM 102) is formed by matrix products in the same way: its diagonal can carry the rounding error instead of the small contribution, and the matrix is not exactly symmetric.

*Inputs concerned.* Models with a correlation coefficient of exactly ±1 between inputs whose contributions cancel (differences of fully correlated quantities).

*Workaround.* State the model in the quantity that does not cancel (the difference itself as one input), or run the Monte Carlo method, whose standard uncertainty is right; the validation of the GUM result then fails.

*Reference.* The contributions c_i s_i in rational arithmetic on the numbers of the file as double-precision numbers: u² = (c1 s1 − c2 s2)² + s3². A standard uncertainty that should be zero is taken as right when it is below 4ε = 8.9e−16 of one of the contributions that cancel.

**A3.1** — Y = 7 X1 − X2 + X3, s.d. 0.1, 0.7 and 10⁻⁹, r(X1, X2) = 1

- Input: `docs/research/limitations/A3-rounded-contributions.json`
- Command: `kapsam run docs/research/limitations/A3-rounded-contributions.json --format json`
- The program returns: exit status 0; u = 1e−9; warnings: none
- A correct evaluation gives: u = 1e−9
- Status: not present in this build

**A3.2** — Y = 7.905655167855504 X1 − 2.7264328288034214 X2, s.d. 1.8209619975119054 and 5.2801218772063265, r = 1: c1 s1 = c2 s2 within rounding

- Input: `docs/research/limitations/A3-full-correlation-valid.json`
- Command: `kapsam run docs/research/limitations/A3-full-correlation-valid.json --format json`
- The program returns: exit status 0; u = 0; warnings: none
- A correct evaluation gives: a result, not an error: u = 5.52417e−16 in exact arithmetic on these numbers, zero within their rounding (below 1.3e−14)
- Status: not present in this build

**A3.3** — the inputs of A3.1 with two output quantities, Y1 = 7 X1 − X2 + X3 and Y2 = X1 + X2

- Input: `docs/research/limitations/A3-several-outputs.json`
- Command: `kapsam run docs/research/limitations/A3-several-outputs.json --format json`
- The program returns: exit status 0; u(Y1) = 1e−9; covariance matrix symmetric
- A correct evaluation gives: u(Y1) = 1e−9
- Status: not present in this build

### A4. The reported result of an evaluation that the Monte Carlo method does not validate

**Status: not present in this build.**

*Limitation.* When the Monte Carlo method does not validate the result of the GUM uncertainty framework (JCGM 101:2008, clause 8), the report says so in its section on the validation, and the JSON output in the field `validation.validated`. The statement of the reported result, which is what a certificate takes over, gives y ± U of the GUM uncertainty framework without a word about it, and the list `gum.warnings` of the JSON output has no entry.

*Inputs concerned.* Every project that runs both methods and whose GUM result is not validated; in the library these are the projects that show this on purpose.

*Workaround.* Read the validation section of the report, or the field `validation.validated`, before the statement is used (row A4.2).

*Reference.* The law of propagation in closed form for Y = a b / c: y = 28.8, u = 8.69, interval [11.77, 45.83]; a NumPy Monte Carlo run of 1 000 000 draws with a fixed seed gives u = 12.53 and the 95 % interval [18.26, 67.19]. The endpoints differ by far more than the numerical tolerance 0.5 (two significant digits of u), so that the result is not validated.

**A4.1** — Y = a b / c, a and b normal, c triangular on [0.265, 1.735]; 200 000 trials, fixed seed

- Input: `docs/research/limitations/A4-not-validated.json`
- Command: `kapsam run docs/research/limitations/A4-not-validated.json`
- Command: `kapsam run docs/research/limitations/A4-not-validated.json --format json`
- The program returns: exit status 0; `validation.validated` = false; the statement of the reported result gives "Y = (29 ± 17)" and says that the Monte Carlo method does not validate it; `gum.warnings` has the entry `not_validated`
- A correct evaluation gives: the statement of the reported result says that the result of the GUM uncertainty framework is not validated and gives the Monte Carlo result (JCGM 101:2008, 8.1.3)
- Status: not present in this build

**A4.2** — the same run: the field `validation.validated` of the JSON output

- Input: `docs/research/limitations/A4-not-validated.json`
- Command: `kapsam run docs/research/limitations/A4-not-validated.json --format json`
- The program returns: `validation.validated` = false
- A correct evaluation gives: `validation.validated` = false
- Status: the workaround works

### A5. Several output quantities: no warnings of the law of propagation

**Status: not present in this build.**

*Limitation.* For a model with one output quantity the law of propagation warns when it cannot see the uncertainty: a sensitivity coefficient of zero at the estimates of a model that is curved there, a dependence that the derivatives do not show, terms beyond the second order, and contributions that cancel. A model with several output quantities (JCGM 102:2011) is evaluated by the first-order law of propagation without these checks: a standard uncertainty of zero for an output such as Y1 = X1² at x1 = 0 is returned without a warning, for an explicit model (row A5.1) and for an implicit one (row A5.2).

*Inputs concerned.* Projects with several output quantities (`multivariate`) that are evaluated without the Monte Carlo method and whose outputs are not close to linear over the uncertainties of the inputs.

*Workaround.* Run the Monte Carlo method (row A5.3): its results do not depend on the linearisation, and the comparison of JCGM 102:2011, 8.3, then fails, which the report shows (`kapsam run --strict` exits with status 1 where the program has that option); JCGM 102:2011, 8.1, then advises that the use of the Monte Carlo results be considered. Or evaluate the output in question as a model with one output quantity, where the warnings are given.

*Reference.* Y1 = X1² with X1 standard normal has the standard deviation √2.

**A5.1** — Y1 = X1², Y2 = X1 + X2, X1 and X2 normal with mean 0 and s.d. 1; without the Monte Carlo method

- Input: `docs/research/limitations/A5-several-outputs.json`
- Command: `kapsam run docs/research/limitations/A5-several-outputs.json --format json`
- The program returns: exit status 0; u(Y1) = 0; warnings: `zero_sensitivity`
- A correct evaluation gives: u(Y1) = 1.41421, or a warning that the law of propagation gives zero for it
- Status: not present in this build

**A5.2** — the same as an implicit model, Y1 − X1² = 0 and Y2 − X1 − X2 = 0, X1 and X2 normal with mean 0 and s.d. 1; without the Monte Carlo method

- Input: `docs/research/limitations/A5-several-outputs-implicit.json`
- Command: `kapsam run docs/research/limitations/A5-several-outputs-implicit.json --format json`
- The program returns: exit status 0; u(Y1) = 0; warnings: `not_linear`
- A correct evaluation gives: u(Y1) = 1.41421, or a warning that the law of propagation gives zero for it
- Status: not present in this build

**A5.3** — the explicit model with the Monte Carlo method (200 000 trials, fixed seed)

- Input: `docs/research/limitations/A5-several-outputs-mcm.json`
- Command: `kapsam run docs/research/limitations/A5-several-outputs-mcm.json --format json`
- The program returns: law of propagation u(Y1) = 0; Monte Carlo u(Y1) = 1.40531; comparison of the two: failed
- A correct evaluation gives: Monte Carlo u(Y1) within 2 % of 1.41421; the comparison fails
- Status: the workaround works

### A6. Coverage factor for a very large number of effective degrees of freedom

**Status: not present in this build.**

*Limitation.* The coverage factor is the quantile of the t-distribution with the effective degrees of freedom. For a very large finite number of degrees of freedom the quantile loses accuracy and then fails: from about ν_eff = 10¹¹ the coverage factor differs from its value in the fifth digit, near 10¹³ in the third, and from about 10¹⁵ it is another number (1.75 or 2.83 instead of 1.96 at 95 %), with exit status 0 and without a warning. An infinite number of degrees of freedom, for which the normal quantile is used, is not concerned.

*Inputs concerned.* Models in which u_c(y) comes from inputs without degrees of freedom and the only inputs with finite ν contribute very little: ν_eff = ν_i (u_c/u_i)⁴ exceeds 10¹¹ when u_c/u_i exceeds about 330 for ν_i = 9, and 10¹⁵ when it exceeds about 3300 — a Type A evaluation of ten readings whose standard uncertainty is three thousand times smaller than the combined one. The rows are Y = X1 + X2 with X1 normal, s.d. 1, and X2 t-distributed with 9 degrees of freedom and the scale given, which the GUM uncertainty framework takes as its standard uncertainty.

*Workaround.* State the coverage factor (`coverage_factor`, row A6.8), or give the negligible input without degrees of freedom, as a normal distribution with the same standard uncertainty (row A6.7).

*Reference.* ν_eff from the Welch–Satterthwaite formula in rational arithmetic on the numbers of the file; k = t₀.₉₇₅(ν_eff) from SciPy, checked with the regularized incomplete beta function of mpmath (30 digits).

**A6.1** — scale 0.003: u_c/u(x₂) = 333, ν_eff = 1.11e11

- Input: `docs/research/limitations/A6-large-dof-scale-0.003.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-scale-0.003.json --format json`
- The program returns: exit status 0; ν_eff = 1.11e11; k = 1.959963985 (+8.9e-14 % of the reference); U = 1.959972804; warnings: none
- A correct evaluation gives: k = 1.959963985; U = 1.959972804
- Status: not present in this build

**A6.2** — scale 0.001: u_c/u(x₂) = 1e3, ν_eff = 9e12

- Input: `docs/research/limitations/A6-large-dof-scale-0.001.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-scale-0.001.json --format json`
- The program returns: exit status 0; ν_eff = 9e12; k = 1.959963985 (+8.9e-14 % of the reference); U = 1.959964965; warnings: none
- A correct evaluation gives: k = 1.959963985; U = 1.959964965
- Status: not present in this build

**A6.3** — scale 0.0003: u_c/u(x₂) = 3.33e3, ν_eff = 1.11e15

- Input: `docs/research/limitations/A6-large-dof-scale-0.0003.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-scale-0.0003.json --format json`
- The program returns: exit status 0; ν_eff = 1.11e15; k = 1.959963985 (+8.9e-14 % of the reference); U = 1.959964073; warnings: none
- A correct evaluation gives: k = 1.959963985; U = 1.959964073
- Status: not present in this build

**A6.4** — scale 0.0001: u_c/u(x₂) = 1e4, ν_eff = 9e16

- Input: `docs/research/limitations/A6-large-dof-scale-0.0001.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-scale-0.0001.json --format json`
- The program returns: exit status 0; ν_eff = 9e16; k = 1.959963985 (+8.9e-14 % of the reference); U = 1.959963994; warnings: none
- A correct evaluation gives: k = 1.959963985; U = 1.959963994
- Status: not present in this build

**A6.5** — scale 0.03: u_c/u(x₂) = 33.3, ν_eff = 1.11e7

- Input: `docs/research/limitations/A6-large-dof-scale-0.03.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-scale-0.03.json --format json`
- The program returns: exit status 0; ν_eff = 1.11e7; k = 1.959964198 (+2e-13 % of the reference); U = 1.960845983; warnings: none
- A correct evaluation gives: k = 1.959964198; U = 1.960845983
- Status: control: agrees

**A6.6** — scale 0.01: u_c/u(x₂) = 100, ν_eff = 9e8

- Input: `docs/research/limitations/A6-large-dof-scale-0.01.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-scale-0.01.json --format json`
- The program returns: exit status 0; ν_eff = 9e8; k = 1.959963987 (+8.9e-14 % of the reference); U = 1.960061983; warnings: none
- A correct evaluation gives: k = 1.959963987; U = 1.960061983
- Status: control: agrees

**A6.7** — the inputs of A6.3 with X2 as a normal distribution of the same standard uncertainty

- Input: `docs/research/limitations/A6-large-dof-normal.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-normal.json --format json`
- The program returns: exit status 0; k = 1.959963985; U = 1.959964073
- A correct evaluation gives: k = 1.959963985; U = 1.959964073
- Status: the workaround works

**A6.8** — the inputs of A6.3 with `coverage_factor` 2

- Input: `docs/research/limitations/A6-large-dof-k2.json`
- Command: `kapsam run docs/research/limitations/A6-large-dof-k2.json --format json`
- The program returns: exit status 0; k = 2; U = 2.00000009
- A correct evaluation gives: k = 2; U = 2.00000009
- Status: the workaround works

### A7. Verdict of the validation when the trials do not establish the Monte Carlo endpoints

**Status: not present in this build.**

*Limitation.* The validation compares the endpoints of the coverage intervals of the two methods with the numerical tolerance δ (JCGM 101:2008, 8.1.3) and reports the result as validated or not validated (`validation.validated`), whatever the number of trials. The rule supposes Monte Carlo results that are themselves established to δ/5 (8.2). With fewer trials the endpoints of the Monte Carlo interval scatter by more than δ, and a GUM result that is exact is reported as not validated for most seeds: the verdict is that of the random numbers (JCGM 101, 9.2.3.4, shows such a case).

*Inputs concerned.* Projects that run both methods with a fixed number of trials. With the default 10⁶ trials and the shortest coverage interval the standard error of an endpoint is about 0.012 u(y), while δ for two significant digits lies between 0.005 u(y) and 0.05 u(y), according to the leading digits of u(y). The row has a sum of two normal quantities with u(y) = 9.7, for which δ = 0.05 is 0.005 u(y); its output quantity is normal, so that the result of the GUM uncertainty framework is exact.

*Workaround.* Compare to one significant digit (`validation_ndig: 1`, row A7.2), for which δ is ten times larger; or let the adaptive procedure run until the results are established (`adaptive` with `tolerance_divisor: 5`), which for this row needs far more than 10⁶ trials.

*Reference.* The exact 95 % interval is y ± 1.959964 u = [−3.991434, 33.99143], that of the GUM uncertainty framework; δ = 0.05 from u = 9.6897. With 1 000 000 trials the standard error of an endpoint of the probabilistically symmetric interval is √(a(1 − a)/M) divided by the density, 0.0259, so that even there twice the standard error exceeds δ. A NumPy simulation of 100 samples of 1 000 000 normal draws (fixed seed) gives for the endpoints of the shortest interval a root-mean-square error of 0.111 (0.0115 u), an endpoint beyond δ in 77 of the 100 samples, and an endpoint beyond δ by more than twice that error in 2. A verdict that allows for the dispersion of the Monte Carlo endpoints therefore reports this exact result as not validated for a few seeds in a hundred at most; the row counts as present when more than 2 of the 20 seeds are reported as not validated.

**A7.1** — Y = X1 + X2, normal with s.d. 7 and 6.7; 1 000 000 trials, seeds 1 to 20

- Input: `docs/research/limitations/A7-linear-normal.json`
- Command: `kapsam run docs/research/limitations/A7-linear-normal.json --seed N --format json for N = 1 to 20`
- The program returns: exit status 0 for the 20 seeds; the result is reported as not validated for 0 of them (verdicts over the 20 seeds: `inconclusive` for 20); an endpoint differs by more than δ = 0.05 for 16
- A correct evaluation gives: reported as not validated for at most 2 of the 20 seeds: the result of the GUM uncertainty framework is exact for this model
- Status: not present in this build

**A7.2** — the same project with `validation_ndig` 1 (δ = 0.5), seeds 1 to 20

- Input: `docs/research/limitations/A7-linear-normal-ndig1.json`
- Command: `kapsam run docs/research/limitations/A7-linear-normal-ndig1.json --seed N --format json for N = 1 to 20`
- The program returns: exit status 0 for the 20 seeds; `validation.validated` = true for 20 of them
- A correct evaluation gives: `validation.validated` = true for the 20 seeds
- Status: the workaround works

### A8. Numerical tolerance of the validation formed from a Monte Carlo standard deviation that does not measure the output quantity

**Status: not present in this build.**

*Limitation.* The numerical tolerance δ of the validation (JCGM 101:2008, 7.9.2 and 8.1.3) is formed from the standard deviation of the Monte Carlo values, whatever that number is. (a) An output quantity without a variance has no standard deviation: the number from the sample is carried by a few trials and is far larger than u_c(y), the tolerance formed from it is correspondingly wide, and a result of the GUM uncertainty framework whose interval differs from the Monte Carlo interval by a large fraction of its length is reported as validated. The warning `imprecise_standard_uncertainty` is given, but the verdict does not take it into account. (b) An output quantity that is constant has a Monte Carlo standard deviation of a few units in the last place of its value, the rounding of the arithmetic; the tolerance formed from it is smaller still, and two results that are both zero within that rounding are reported as not validated.

*Inputs concerned.* (a) models with a denominator whose distribution includes zero, with both methods run; (b) models whose contributions cancel exactly through their correlations.

*Workaround.* (a) do not use the verdict where the warning `imprecise_standard_uncertainty` is given (row A8.4), and compare the endpoints of the two intervals directly; (b) none is needed for the result, which is right: u_c(y) = 0.

*Reference.* (a) The quantiles of a reciprocal from those of the quantity (SciPy). For Y = 1/X with X normal, mean 0.3 and s.d. 0.1: P(X < 0) = 0.00135, and for y > 0, P(Y ≤ y) = P(X < 0) + P(X ≥ 1/y), so that the probabilistically symmetric 95 % interval of Y is [2.00658, 9.41064]; the density of X at zero is 0.0443, not zero, so that Y has no variance. For Y = 1/(1 + X) with X a t-distribution of ν = 2 and scale 0.1: P(X < −1) = 0.00493, the interval is [0.673888, 1.6398], and the density of X at −1 is 0.00971. The tolerance of the reference is formed from u_c(y), which exists: for two significant digits δ = ½ × 10^l with u_c(y) = c × 10^l and c an integer of two digits. The rule of 8.1.3 validates when both endpoints differ by δ at most. (b) The variance of the sum in rational arithmetic on the numbers of the file is 0; a sum of three terms of magnitude 1 is rounded by less than 64 ε Σ|c_i u(x_i)| = 4.3e−14 (ε the spacing of double-precision numbers at 1), and endpoints that differ by less than this agree.

**A8.1** — Y = 1/X1, X1 normal with mean 0.3 and s.d. 0.1; 1 000 000 trials, probabilistically symmetric interval

- Input: `docs/research/limitations/A8-reciprocal-normal.json`
- Command: `kapsam run docs/research/limitations/A8-reciprocal-normal.json --format json`
- The program returns: exit status 0; `validation.validated` = false with the tolerance 0.05; GUM y = 3.33333, u_c(y) = 1.11111, interval [1.1556, 5.51107]; Monte Carlo standard deviation 150.6, interval [2.00626, 9.40986]; warnings: `imprecise_standard_uncertainty`
- A correct evaluation gives: not validated: the endpoints of y ± U differ from those of the exact interval [2.00658, 9.41064] by 0.851 and 3.9, which is 17 and 78 times the tolerance δ = 0.05 formed from u_c(y)
- Status: not present in this build

**A8.2** — Y = 1/(1 + X1), X1 a t-distribution with ν = 2 and scale 0.1; 1 000 000 trials, probabilistically symmetric interval

- Input: `docs/research/limitations/A8-reciprocal-t2.json`
- Command: `kapsam run docs/research/limitations/A8-reciprocal-t2.json --format json`
- The program returns: exit status 0; `validation.validated` = false with the tolerance 0.005; GUM y = 1, u_c(y) = 0.1, interval [0.569735, 1.43027]; Monte Carlo standard deviation 20.87, interval [0.674136, 1.639]; warnings: `imprecise_standard_uncertainty`
- A correct evaluation gives: not validated: the endpoints of y ± U differ from those of the exact interval [0.673888, 1.6398] by 0.104 and 0.21, which is 21 and 42 times the tolerance δ = 0.005 formed from u_c(y)
- Status: not present in this build

**A8.3** — Y = X1 + X2 + X3, s.d. 1 each, correlation coefficients −1/2; 200 000 trials

- Input: `docs/research/limitations/A8-constant-sum.json`
- Command: `kapsam run docs/research/limitations/A8-constant-sum.json --format json`
- The program returns: exit status 0; `validation.validated` = true with the tolerance 5e−18; GUM u_c(y) = 0; Monte Carlo standard deviation 1.7e−16; the endpoints differ by 4.4e−16 and 2.2e−16
- A correct evaluation gives: validated: u_c(y) = 0, and the endpoints of the two intervals agree within the rounding of the sum
- Status: not present in this build

**A8.4** — the runs of rows A8.1 and A8.2: the warning on the Monte Carlo standard deviation

- Input: `docs/research/limitations/A8-reciprocal-normal.json, docs/research/limitations/A8-reciprocal-t2.json`
- Command: `kapsam run docs/research/limitations/A8-reciprocal-normal.json --format json`
- Command: `kapsam run docs/research/limitations/A8-reciprocal-t2.json --format json`
- The program returns: `imprecise_standard_uncertainty` in `mcm.warnings` of 2 of the 2 runs
- A correct evaluation gives: the warning in both runs
- Status: the workaround works

### A9. Model values rounded by an amount comparable to the standard uncertainty

**Status: not present in this build.**

*Limitation.* A model is evaluated in double-precision arithmetic, which carries about 16 significant digits. Where large terms cancel in the model, the value that is left has the rounding error of the large terms; if that error is comparable to the standard uncertainty, the estimate is off by a fraction of u_c(y), and the Monte Carlo values lie on a grid of that spacing. The program gives the estimate as it comes out, without a warning.

*Inputs concerned.* Models in which a small quantity is added to a number about 10⁹ times larger than its standard uncertainty or more and the large number is taken off again: offsets (a temperature in kelvin of which a reference is subtracted, a frequency near a carrier), constants entered as quantities without uncertainty.

*Workaround.* Write the model so that the large terms cancel first, or in differences from a reference value (row A9.4).

*Reference.* The value of the model in rational arithmetic on the numbers of the file, which has no rounding; the standard uncertainty is that of the one input with an uncertainty, since its sensitivity coefficient is 1. The spacing of double-precision numbers at the large term is given with each row (NumPy). A row counts as present when the estimate differs from the exact value by more than 0.05 u_c(y), half a unit of the second significant digit of the uncertainty, and no warning says that the model value is rounded.

**A9.1** — Y = (X1 + 10⁹) − 10⁹, X1 normal with mean 0.001 and s.d. 10⁻⁷

- Input: `docs/research/limitations/A9-offset-1e9.json`
- Command: `kapsam run docs/research/limitations/A9-offset-1e9.json --format json`
- The program returns: exit status 0; y = 0.00100004673004, which differs from the exact value by 0.467 u_c(y); u_c(y) = 1e−7; warnings: `model_rounding`; the spacing of double-precision numbers at 1e9 is 1.19e−7
- A correct evaluation gives: y = 0.001, u_c(y) = 1e−7
- Status: not present in this build

**A9.2** — Y = X3 + K1 − K2, X3 normal with mean 0.3 and s.d. 0.07, K1 = K2 = 4 × 10¹⁴ without uncertainty

- Input: `docs/research/limitations/A9-constants-4e14.json`
- Command: `kapsam run docs/research/limitations/A9-constants-4e14.json --format json`
- The program returns: exit status 0; y = 0.3125, which differs from the exact value by 0.179 u_c(y); u_c(y) = 0.07; warnings: `model_rounding`; the spacing of double-precision numbers at 4e14 is 0.0625
- A correct evaluation gives: y = 0.3, u_c(y) = 0.07
- Status: not present in this build

**A9.3** — the model of row A9.1 with s.d. 10⁻³, which the arithmetic resolves

- Input: `docs/research/limitations/A9-offset-1e9-u1e-3.json`
- Command: `kapsam run docs/research/limitations/A9-offset-1e9-u1e-3.json --format json`
- The program returns: exit status 0; y = 0.00100004673004, which differs from the exact value by 4.67e−5 u_c(y); u_c(y) = 0.001; warnings: none; the spacing of double-precision numbers at 1e9 is 1.19e−7
- A correct evaluation gives: y = 0.001, u_c(y) = 0.001
- Status: control: agrees

**A9.4** — the quantities of row A9.1 with the model Y = X1 + (10⁹ − 10⁹)

- Input: `docs/research/limitations/A9-offset-rewritten.json`
- Command: `kapsam run docs/research/limitations/A9-offset-rewritten.json --format json`
- The program returns: exit status 0; y = 0.001, which differs from the exact value by 0 u_c(y); u_c(y) = 1e−7; warnings: none
- A correct evaluation gives: y = 0.001, u_c(y) = 1e−7
- Status: the workaround works

### A10. Models that have no finite value within one standard uncertainty of the estimates

**Status: not present in this build.**

*Limitation.* The law of propagation uses the model at the estimates only (JCGM 100:2008, 5.1.2). A model that has no finite value for values of the input quantities within one standard uncertainty of their estimates — the logarithm or the square root of a quantity that can be negative, a denominator that can be zero — defines no output quantity for a substantial part of the distribution assigned to the inputs. Without the Monte Carlo method the program returns y ± U for it; the warning `nonlinear_estimate`, which it gives, speaks of the curvature of the model and not of this.

*Inputs concerned.* Projects evaluated with the GUM uncertainty framework alone (`"mcm": null` or `--no-mcm`) whose model has a boundary of its domain, or a pole, within one standard uncertainty of the estimates.

*Workaround.* Run the Monte Carlo method, which stops with a named error at a trial without a finite model value (row A10.5); then revise the model or the distributions of the inputs.

*Reference.* The probability that the input lies where the model has no value, from the normal distribution (SciPy), and the density of the input at a pole. A row counts as present when the program returns a result and none of its warnings says that the model has no finite value there.

**A10.1** — Y = ln(X1), X1 normal with mean 1 and s.d. 1; GUM uncertainty framework alone

- Input: `docs/research/limitations/A10-ln.json`
- Command: `kapsam run docs/research/limitations/A10-ln.json --format json`
- The program returns: exit status 0; y = 0, u_c(y) = 1, U = 1.95996; warnings: `nonlinear_estimate`, `undefined_near_estimates`; one of them says that the model has no finite value near the estimates
- A correct evaluation gives: a warning or an error: the logarithm has no value for X1 ≤ 0; P(X1 ≤ 0) = 0.159, and the density of X1 at 0 is 0.242
- Status: not present in this build

**A10.2** — Y = sqrt(X1), X1 normal with mean 1 and s.d. 1.01; GUM uncertainty framework alone

- Input: `docs/research/limitations/A10-sqrt.json`
- Command: `kapsam run docs/research/limitations/A10-sqrt.json --format json`
- The program returns: exit status 0; y = 1, u_c(y) = 0.505, U = 0.989782; warnings: `nonlinear_estimate`, `undefined_near_estimates`; one of them says that the model has no finite value near the estimates
- A correct evaluation gives: a warning or an error: the square root has no value for X1 < 0; P(X1 ≤ 0) = 0.161, and the density of X1 at 0 is 0.242
- Status: not present in this build

**A10.3** — Y = 1/X1, X1 normal with mean 1 and s.d. 1; GUM uncertainty framework alone

- Input: `docs/research/limitations/A10-reciprocal.json`
- Command: `kapsam run docs/research/limitations/A10-reciprocal.json --format json`
- The program returns: exit status 0; y = 1, u_c(y) = 1, U = 1.95996; warnings: `nonlinear_estimate`, `undefined_near_estimates`; one of them says that the model has no finite value near the estimates
- A correct evaluation gives: a warning or an error: the reciprocal has a pole at X1 = 0, where the density of X1 is not zero, so that Y has neither an expectation nor a variance; P(X1 ≤ 0) = 0.159, and the density of X1 at 0 is 0.242
- Status: not present in this build

**A10.4** — Y = ln(X1), X1 normal with mean 1 and s.d. 0.1; GUM uncertainty framework alone

- Input: `docs/research/limitations/A10-ln-defined.json`
- Command: `kapsam run docs/research/limitations/A10-ln-defined.json --format json`
- The program returns: exit status 0; y = 0, u_c(y) = 0.1, U = 0.195996; warnings: none
- A correct evaluation gives: y = 0, u_c(y) = 0.1 without such a warning: P(X1 ≤ 0) = 7.62e−24
- Status: control: agrees

**A10.5** — the project of row A10.1 with the Monte Carlo method, 200 000 trials

- Input: `docs/research/limitations/A10-ln-mcm.json`
- Command: `kapsam run docs/research/limitations/A10-ln-mcm.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A10-ln-mcm.json: 31508 of 200000 Monte Carlo trials gave a non-finite model value; the model is not defined over the whole support of the input distributions`
- A correct evaluation gives: an error that says that the model is not defined over the support of the inputs
- Status: the workaround works

### A11. Correlation matrices that a joint distribution has, refused for a coefficient next to ±1

**Status: not present in this build.**

*Limitation.* The check that a correlation matrix is positive semi-definite factors the matrix and takes a pivot below 10⁻¹² as zero (item 7 (d)): two quantities with a correlation coefficient closer to ±1 than about 5 × 10⁻¹³ are then taken as fully correlated, and the coefficients of a third quantity with the two have to be equal. A matrix in which they differ by the small amount that the coefficient allows is positive definite, and the program stops with the error that it is not.

*Inputs concerned.* Three or more correlated quantities of which two have a coefficient closer to ±1 than about 5 × 10⁻¹³, where the coefficients of another quantity with the two differ by more than 10⁻¹². With r(X1, X2) = 1 − d the coefficients of X3 may differ by up to √(2d (1 − r²(X1, X3))): 3.9 × 10⁻⁷ for d = 10⁻¹³ and r(X1, X3) = 0.5.

*Workaround.* None within the program. The standard uncertainty of a linear model follows from u² = Σ c_i c_j r_ij u_i u_j outside it. Stating the coefficient further from ±1 is another problem.

*Reference.* A symmetric matrix is positive definite if and only if its leading principal minors are positive (Sylvester's criterion); the minors, and the variance u² = Σ c_i c_j r_ij u_i u_j of the linear model, are computed in rational arithmetic on the numbers of the file. A row counts as present when the matrix is positive definite and the program stops with an error, or returns a standard uncertainty that differs from the reference (5 % are allowed for the Monte Carlo value).

**A11.1** — Y = 10⁶ (X2 − X1) + X3, s.d. 1 each, r(X1, X2) = 0.9999999999999, r(X1, X3) = 0.5, r(X2, X3) = 0.5000001; 200 000 trials

- Input: `docs/research/limitations/A11-coefficient-1e-13.json`
- Command: `kapsam run docs/research/limitations/A11-coefficient-1e-13.json --format json`
- The program returns: exit status 0; GUM u = 1.18324; Monte Carlo u = 1.18328; warnings: `cancellation`, `validation_inconclusive`
- A correct evaluation gives: u = 1.18324: the matrix is positive definite (the leading principal minors are 1, 2e−13 and 1.4e−13)
- Status: not present in this build

**A11.2** — Y = 10⁷ (X2 − X1) + X3, s.d. 1 each, r(X1, X2) = 0.99999999999999, r(X1, X3) = 0.5, r(X2, X3) = 0.50000005; 200 000 trials

- Input: `docs/research/limitations/A11-coefficient-1e-14.json`
- Command: `kapsam run docs/research/limitations/A11-coefficient-1e-14.json --format json`
- The program returns: exit status 0; GUM u = 1.9996; Monte Carlo u = 1.99785; warnings: `cancellation`, `validation_inconclusive`
- A correct evaluation gives: u = 1.9996: the matrix is positive definite (the leading principal minors are 1, 2e−14 and 1.25e−14)
- Status: not present in this build

**A11.3** — Y = 10⁶ (X2 − X1) + X3, s.d. 1 each, r(X1, X2) = 0.9999999999999, r(X1, X3) = 0.5, r(X2, X3) = 0.500001; 200 000 trials

- Input: `docs/research/limitations/A11-not-a-correlation-matrix.json`
- Command: `kapsam run docs/research/limitations/A11-not-a-correlation-matrix.json --format json`
- The program returns: the program stopped with an error: exit status 2; standard error: `error: docs/research/limitations/A11-not-a-correlation-matrix.json: invalid correlation: the covariance matrix of X1, X2, X3 is not positive definite [JCGM 101 C.5.2 note 2]`
- A correct evaluation gives: an error: no joint distribution has this matrix (the leading principal minors are 1, 2e−13 and −8.5e−13)
- Status: control: agrees

## Note. One Monte Carlo reference value of the library and other seeds

This is a statement about a reference value of the library, not about the program. The project `library/chemistry/emue-e2.1-multicomponent-medication.json` (EMUE compendium, Example E2.1) compares the total global consumer's risk, a Monte Carlo result of 2 000 000 trials, with the value 0.0018 of the document, within ± 0.0002. An independent Monte Carlo run with NumPy (40 × 10⁶ trials, fixed seed) gives 0.001832 with a standard error of 0.000007, above the middle of that interval. One run of the program has a standard error of 0.000030, so that the upper end of the interval, 0.002, is 5.6 standard errors away: a run with another seed falls outside the interval with a probability of 0.0 % (0.0 % to 0.0 % when the NumPy value is moved by two of its standard errors).

The tolerance ± 0.0002 is that of the rule for the values whose result depends on the seed, which was applied to this value with research log D157 (`tools/research/mc_tolerances.py`). Before, the project stated ± 0.0001: the end of that interval, 0.0019, is 2.3 standard errors away, a run with another seed fell outside it with a probability of 1.2 %, and the seed 54004 did (the record of release 0.1.5). The runs below are compared with the tolerance of the library as it is.

With the seed of the project file (1):

- Command: `kapsam run library/chemistry/emue-e2.1-multicomponent-medication.json --seed 1 --format json`
- The program returns: total global consumer's risk 0.0017985; the comparison with 0.0018 ± 0.0002 passes

With the seed 54004:

- Command: `kapsam run library/chemistry/emue-e2.1-multicomponent-medication.json --seed 54004 --format json`
- The program returns: total global consumer's risk 0.0019055; the comparison with 0.0018 ± 0.0002 passes
- Status: the comparison passes with the tolerance of the library as it is (± 0.0002)

Over the 60 seeds 4001–4020, 54001–54020, 91001–91020 (60 runs returned a value): mean 0.001836, smallest 0.0017670, largest 0.0019055; 0 outside the interval.
