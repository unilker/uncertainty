# Monte Carlo results under other seeds

Written by `tools/research/mc_seeds.py`. Each of the 60 library projects with a Monte Carlo check was run with the ten seeds 101–110 instead of its own, and every Monte Carlo result was compared with its reference value and tolerance.

- comparisons: 2630 (263 Monte Carlo values × 10 seeds); runs that failed: 0
- |Δ|/tolerance: median 0.133, 90 % 0.488, 99 % 0.851, maximum 0.876
- outside the tolerance: 0

The rule (D113): tolerance = max(documented tolerance, h + 5 s), the second term rounded up to two significant digits, where the documented tolerance is the one stated in the project before D112 (half a unit in the last printed digit and, for a reference that is itself a Monte Carlo or MCMC estimate, its sampling error), h is half a unit in the last digit of the reference value, at most the documented tolerance, and s is the standard deviation of the program's result over the project's own seed and the seeds 101–110 (`tools/research/mc_tolerances.py`, which also states which of the two terms is the larger). No term depends on the distance between the program's result and the reference value. Because the seeds 101–110 enter the tolerance, the run above is not a test of it; the test is the run with seeds that set no tolerance, below.

History. D110: the first run of this test found 20 comparisons from 7 values outside their tolerance; their tolerances had been set from the program's own seed and were reset from eleven seeds. D112: a test with the seeds 201–210 found 31 comparisons outside tolerance, 24 of them from the Monte Carlo standard deviations and correlations of JCGM 102 9.4, whose inputs are t-distributed with ν = 3 (their sample standard deviations converge as M^(−1/3) and single seeds differ by a factor of two, D115), and 3 changes of the GUM validation outcome of NUM §10; these values were withdrawn as reference values (14 values, finding F102), and a rule that added the program's distance from the reference was applied to every value. D113: that distance term was removed (it lets any systematic difference pass); the GUM-5 Example 14 comparison of the Monte Carlo result with the printed GUM estimate, a different quantity, was withdrawn; and `--seed` now reaches the consensus bootstrap and the multicomponent risks, which earlier runs of this test had left at their own seed.

D137: the rule that a Monte Carlo standard deviation or correlation is not a reference value where a sampled input is t-distributed with ν ≤ 4 was applied to every project (`tools/research/heavy_tail_targets.py`, `heavy-tail-targets.md`). Two more values were withdrawn: the standard deviation of the Linear Pool of `nicob-pcb28-sediment-degrees-of-freedom` (one laboratory has ν = 2) and the Monte Carlo standard uncertainty of `nist-tn1900-e11-step-attenuator` (t₃ input). With these two values the test had 265 values and the four blocks of twenty seeds of the last section gave 0, 0, 0 and 2 comparisons outside the tolerance of 5300 each (2 of 21 200); one of the two was the pool standard deviation (seed 91008, ∣Δ∣/tolerance 1.04). The other, a Monte Carlo mean, is still in the table below. D138: the input u(q_m2) of `emue-e3.8-ammonia-permeation` was corrected to the value the source states; the references of its two Monte Carlo values follow the printed digits and their tolerances are unchanged.

## Seeds not used to set any tolerance

The same projects with the twenty seeds 201–210 and 301–310 (D112, D113), which were not used to set any tolerance:

- comparisons: 5260 (263 Monte Carlo values × 20 seeds); runs that failed: 0
- |Δ|/tolerance: median 0.132, 90 % 0.494, 99 % 0.847, maximum 0.973
- outside the tolerance: 0

The seven values whose tolerances were reset in D110 (largest |Δ|/tolerance over the twenty seeds):

| Project | Value | max ∣Δ∣/tol |
|---|---|---|
| gum5-e14-radioactive-decay-bi207 | mcm.estimate | withdrawn as reference values (compared with the printed GUM estimate) |
| gum5-e15-wire-rope-breaking-force | mcm.estimate | 0.36 |
| num-3-ratio-abc | mcm.interval_low | 0.83 |
| num-8-end-gauge-gaussian | mcm.estimate | 0.97 |
| nist-tn1900-e8-molecular-weight-co2 | mcm.interval_high | 0.58 |
| jcgm102-9.4-resistance-reactance | multivariate.mcm.r( | withdrawn as reference values (t₃ inputs) |
| jcgm102-9.4-resistance-reactance-alternative | multivariate.mcm.r( | withdrawn as reference values (t₃ inputs) |

## Further seeds, and the seed-dependent values outside the rule

Besides the 263 Monte Carlo values above, 42 recorded values of 6 projects depend on the seed: intervals of the consensus bootstrap, Bayesian consensus values, degrees of equivalence and a multicomponent risk. Their tolerances were not set by the rule above (they were set in the project from the sampling error of the reference and of the program, D89 to D93). 5 of these projects also hold values under the rule, so that 61 projects have a seed-dependent value. The table counts the comparisons outside the tolerance in the twenty seeds above and in three further blocks of twenty seeds, for the two sets separately. A seed gives the same random stream in every project, so the comparisons of one seed are not independent trials.

| Seeds | Values under the rule: outside / comparisons | largest ∣Δ∣/tol | Other seed-dependent values: outside / comparisons | largest ∣Δ∣/tol |
|---|---:|---:|---:|---:|
| 201–210, 301–310 | 0 / 5260 | 0.97 | 3 / 840 | 1.02 |
| 4001–4020 | 0 / 5260 | 0.91 | 2 / 840 | 1.15 |
| 54001–54020 | 0 / 5260 | 0.89 | 6 / 840 | 1.27 |
| 91001–91020 | 1 / 5260 | 1.03 | 3 / 840 | 1.07 |
| all eighty seeds | 1 / 21040 | | 14 / 3360 | |

Of the 263 values under the rule, 12 did not change with the seed in any of these runs (the yes/no outcomes of the GUM validation), and 21 carry exactly the same sequence of results as another value (the same Monte Carlo sample in a variant of the project): 230 sequences are distinct.

Comparisons outside the tolerance in the eighty seeds:

| Project | Seed | Value | Set | Computed | Reference | Tolerance | ∣Δ∣/tol |
|---|---|---|---|---|---|---|---|
| emue-e2.1-multicomponent-medication | 205 | multicomponent_conformity.global_consumer_risk | other | 0.001902 | 0.0018 | 0.0001 | 1.02 |
| koepke2017-newtonian-constant-g | 305 | consensus.interval_lower | other | 6.67323 | 6.67322 | 1e-05 | 1.00 |
| koepke2017-half-life-sr90 | 309 | consensus.interval_lower | other | 10411.5 | 10410 | 1.5 | 1.01 |
| koepke2017-newtonian-constant-g | 4003 | consensus.interval_lower | other | 6.67323 | 6.67322 | 1e-05 | 1.15 |
| koepke2017-newtonian-constant-g | 4012 | consensus.interval_upper | other | 6.67436 | 6.67435 | 1e-05 | 1.10 |
| emue-e2.1-multicomponent-medication | 54004 | multicomponent_conformity.global_consumer_risk | other | 0.0019055 | 0.0018 | 0.0001 | 1.06 |
| koepke2017-newtonian-constant-g | 54004 | consensus.interval_lower | other | 6.67323 | 6.67322 | 1e-05 | 1.04 |
| koepke2017-newtonian-constant-g | 54005 | consensus.interval_lower | other | 6.67323 | 6.67322 | 1e-05 | 1.04 |
| koepke2017-newtonian-constant-g | 54011 | consensus.interval_upper | other | 6.67436 | 6.67435 | 1e-05 | 1.05 |
| koepke2017-half-life-sr90 | 54019 | consensus.interval_upper | other | 10579.1 | 10577.4 | 1.5 | 1.16 |
| koepke2017-newtonian-constant-g | 54020 | consensus.interval_lower | other | 6.67323 | 6.67322 | 1e-05 | 1.27 |
| jcgm102-9.3-polar-x001-correlated | 91004 | multivariate.mcm.estimate[Theta] | under the rule | -0.562973 | -0.556 | 0.0068 | 1.03 |
| koepke2017-newtonian-constant-g | 91009 | consensus.interval_lower | other | 6.67323 | 6.67322 | 1e-05 | 1.07 |
| koepke2017-newtonian-constant-g | 91012 | consensus.interval_upper | other | 6.67436 | 6.67435 | 1e-05 | 1.06 |
| koepke2017-newtonian-constant-g | 91017 | consensus.interval_upper | other | 6.67436 | 6.67435 | 1e-05 | 1.05 |

The values outside the rule with a comparison outside the tolerance; the mean and the standard deviation are those of the program's result over the 80 seeds:

| Project | Value | Reference ± tolerance | Outside, of 80 seeds | largest ∣Δ∣/tol | (mean − reference)/tol | s.d./tol |
|---|---|---|---:|---:|---:|---:|
| emue-e2.1-multicomponent-medication | multicomponent_conformity.global_consumer_risk | 0.0018 ± 0.0001 | 2 | 1.06 | +0.36 | 0.31 |
| koepke2017-half-life-sr90 | consensus.interval_lower | 10410 ± 1.5 | 1 | 1.01 | +0.21 | 0.36 |
| koepke2017-half-life-sr90 | consensus.interval_upper | 10577.4 ± 1.5 | 1 | 1.16 | -0.09 | 0.38 |
| koepke2017-newtonian-constant-g | consensus.interval_lower | 6.67322 ± 1e-05 | 6 | 1.27 | +0.59 | 0.29 |
| koepke2017-newtonian-constant-g | consensus.interval_upper | 6.67435 ± 1e-05 | 4 | 1.10 | +0.32 | 0.33 |

The interval endpoints of the DerSimonian–Laird bootstrap in the projects of Koepke et al. (2017) are derived values: they are compared with an independent NumPy bootstrap of 10⁵ replicates (`tools/research/consensus/koepke2017.py`), not with a printed interval (the project of G states the printed interval, which has fewer digits, separately; the two half-life projects record none). Such a reference is one sample estimate, rounded to its last digit; the last two columns give the distance of the program's mean from it and the program's seed-to-seed standard deviation in units of the tolerance. The references and the tolerances were not changed after these runs (D142).

The seed-dependent values outside the rule:

| Project | Values |
|---|---|
| emue-e2.1-multicomponent-medication | multicomponent_conformity.global_consumer_risk, multicomponent_conformity.results[c_m = T_L].risk, multicomponent_conformity.results[c_m = T_U].risk, multicomponent_conformity.results[c_m = m].risk |
| nicob-pcb28-sediment-degrees-of-freedom | consensus.bilateral[Lab 1|Lab 2].expanded, consensus.bilateral[Lab 5|Lab 6].expanded, consensus.interval_lower, consensus.interval_upper, consensus.leave_one_out[Lab 1].expanded, consensus.leave_one_out[Lab 2].expanded, consensus.leave_one_out[Lab 3].expanded, consensus.leave_one_out[Lab 4].expanded, consensus.leave_one_out[Lab 5].expanded, consensus.leave_one_out[Lab 6].expanded |
| koepke2017-half-life-cs137 | consensus.interval_lower, consensus.interval_upper |
| koepke2017-half-life-sr90 | consensus.interval_lower, consensus.interval_upper |
| koepke2017-newtonian-constant-g | consensus.interval_lower, consensus.interval_upper |
| nicob-co60-activity-leave-one-out-bilateral | consensus.bilateral[Lab 1|Lab 2].expanded, consensus.bilateral[Lab 1|Lab 9].expanded, consensus.bilateral[Lab 7|Lab 15].expanded, consensus.bilateral[Lab 7|Lab 16].expanded, consensus.bilateral[Lab 7|Lab 9].expanded, consensus.doe.bayes.bilateral[Lab 7|Lab 9].expanded, consensus.doe.bayes.bilateral[Lab 9|Lab 12].expanded, consensus.doe.bayes.bilateral[Lab 9|Lab 17].expanded, consensus.doe.bayes.unilateral[Lab 12].expanded, consensus.doe.bayes.unilateral[Lab 17].expanded, consensus.doe.bayes.unilateral[Lab 1].expanded, consensus.doe.bayes.unilateral[Lab 6].expanded, consensus.doe.bayes.unilateral[Lab 7].expanded, consensus.doe.bayes.unilateral[Lab 9].expanded, consensus.interval_lower, consensus.interval_upper, consensus.leave_one_out[Lab 12].expanded, consensus.leave_one_out[Lab 17].expanded, consensus.leave_one_out[Lab 1].expanded, consensus.leave_one_out[Lab 6].expanded, consensus.leave_one_out[Lab 7].expanded, consensus.leave_one_out[Lab 9].expanded |
