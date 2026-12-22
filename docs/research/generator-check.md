# The generators and the library

Written by `tools/research/generator_check.py`. The JSON files of `library/` are the maintained source; the generators of `tools/generators` wrote them and are kept so that every number can be traced. Every generator was run into an empty copy of the library and its 284 files were compared with what the generators write. A file with several kinds of difference is counted once, under the last kind that applies in the order of the table.

| Result | Files |
|---|---:|
| identical | 200 |
| texts differ only | 23 |
| model, data or analysis differs | 0 |
| a tolerance differs | 42 |
| set of reference values differs | 16 |
| not generated | 3 |
| all | 284 |

84 files are not identical. No reference value that the library and a generator both have differs. 145 tolerances differ, in 51 files; all of them belong to seed-dependent values (Monte Carlo and bootstrap values, consensus intervals, multicomponent risks) and are wider in the library: the library carries the tolerance of the rule max(documented tolerance, h + 5 s over eleven seeds) (`tools/research/mc_tolerances.py --write`, D113), a generator writes the documented tolerance. After a generator has written a project with such a value, `mc_tolerances.py --write` has to be run before the file replaces the one in the library.

The 2 projects of `laboratory/` are written by `ume_procedure.py`: ume-procedure-19-1-dmm-10v-calibration identical; ume-procedure-19-2-qnmr-purity-internal-standard identical.

## Not generated (3)

| Project |
|---|
| jcgm101-9.4-comparison-loss-x000-correlated-higher-order |
| jcgm101-9.4-comparison-loss-x010-correlated-higher-order |
| jcgm101-9.4-comparison-loss-x050-correlated-higher-order |

## Set of reference values differs (16)

| Project | Only in the library | Only from the generator | Tolerances that differ | Also |
|---|---|---|---|---|
| iso13528-e4-mercury-feed | `proficiency.robust_mean`, `proficiency.robust_sd` | – | 0 | text |
| quam-a1-cadmium-standard | `gum.kragten_uncertainty` | – | 0 | text, model |
| quam-a2-naoh-standardisation | `gum.kragten_uncertainty` | – | 0 | text, model |
| quam-a3-hcl-titration | `gum.kragten_uncertainty` | – | 0 | text, model |
| quam-a4-pesticides-combination | `gum.kragten_uncertainty` | – | 0 | text, model |
| quam-a5-cadmium-release | `gum.kragten_uncertainty` | – | 0 | text, model |
| jcgm101-9.4-comparison-loss-x000 | `gum.estimate` | – | 3 | text, tolerance |
| jcgm101-9.4-comparison-loss-x010 | `gum.estimate` | – | 4 | text, tolerance |
| jcgm101-9.4-comparison-loss-x050 | `gum.estimate` | – | 3 | text, tolerance |
| jcgm102-9.4-resistance-reactance-alternative | – | `multivariate.mcm.correlations[0]`, `multivariate.mcm.correlations[1]`, `multivariate.mcm.standard_uncertainty.R`, `multivariate.mcm.standard_uncertainty.X`, `multivariate.mcm.standard_uncertainty.Z` | 1 | tolerance |
| jcgm102-9.4-resistance-reactance | – | `multivariate.mcm.correlations[0]`, `multivariate.mcm.correlations[1]`, `multivariate.mcm.standard_uncertainty.R`, `multivariate.mcm.standard_uncertainty.X`, `multivariate.mcm.standard_uncertainty.Z` | 1 | tolerance |
| num-10-resistance | – | `mcm.gum_validated` | 1 | tolerance |
| nist-tn1900-e1-weighing | – | `mcm.gum_validated` | 4 | tolerance |
| gum5-e14-radioactive-decay-bi207 | – | `mcm.estimate`, `mcm.standard_uncertainty` | 0 | – |
| nist-tn1900-e13-thermal-expansion-student-95 | – | `mcm.standard_uncertainty` | 3 | tolerance |
| nist-tn1900-e13-thermal-expansion-student-99 | – | `mcm.standard_uncertainty` | 3 | tolerance |

## A tolerance differs (42)

| Project | Values: tolerance in the library (from the generator) | Also |
|---|---|---|
| bipm-isrd-06-qnmr-ba-btmsb-d4-cd3od | `mcm.bounded_high` 1.4e-07 (1e-07); `mcm.bounded_standard_uncertainty` 3.6e-06 (3e-06) | text |
| emue-e2.1-multicomponent-medication | `multicomponent_conformity.global_consumer_risk` 0.0002 (0.0001); `multicomponent_conformity.results.c_m = T_L.risk` 0.00012 (5e-05); `multicomponent_conformity.results.c_m = T_U.risk` 5.2e-05 (5e-05); `multicomponent_conformity.results.c_m = m.risk` 6.5e-05 (5e-05) | – |
| emue-e3.8-ammonia-permeation | `mcm.estimate` 0.0035 (0.003) | – |
| gum5-e5-ghg-inventory-agriculture-shared-activity | `mcm.estimate` 5 (3) | – |
| iupac2024-4h-cadmium-standard-beta-mcm | `mcm.estimate` 5.5e-05 (5e-05); `mcm.standard_uncertainty` 5.3e-05 (5e-05) | – |
| iupac2024-4i-argentometric-titration | `mcm.estimate` 0.0003 (0.0002) | – |
| nicob-pcb28-sediment-degrees-of-freedom | `consensus.doe.linear_pool.unilateral.Lab 3.d` 0.031 (0.03); `consensus.interval_lower` 0.14 (0.1); `consensus.leave_one_out.Lab 4.expanded` 0.21 (0.138597) | – |
| nist-tn1900-e9-cadmium-standard | `mcm.interval_high` 0.06 (0.05); `mcm.interval_low` 0.057 (0.05) | – |
| jcgm101-9.4-comparison-loss-x000-correlated | `mcm.estimate` 0.3 (0.2); `mcm.interval_high` 1.7 (1.1); `mcm.interval_low` 0.0011 (0.001) | text |
| jcgm101-9.4-comparison-loss-x010-correlated | `mcm.estimate` 0.63 (0.5); `mcm.interval_high` 4.7 (2.5); `mcm.standard_uncertainty` 0.94 (0.6) | text |
| jcgm101-9.4-comparison-loss-x050-correlated | `mcm.interval_low` 27 (25); `mcm.standard_uncertainty` 2.1 (1.2) | text |
| jcgm102-9.3-polar-x001-correlated | `multivariate.mcm.correlations[0]` 0.0098 (0.004); `multivariate.mcm.estimate.Theta` 0.0068 (0.006) | – |
| jcgm102-9.3-polar-x001 | `multivariate.mcm.correlations[0]` 0.0084 (0.004); `multivariate.mcm.estimate.Theta` 0.0082 (0.006) | – |
| jcgm102-9.3-polar-x010-correlated | `multivariate.mcm.correlations[0]` 0.0052 (0.004) | – |
| jcgm102-9.3-polar-x010 | `multivariate.mcm.correlations[0]` 0.009 (0.004); `multivariate.mcm.estimate.Theta` 0.012 (0.006) | – |
| jcgm102-9.3-polar-x100-correlated | `multivariate.mcm.standard_uncertainty.R` 0.00065 (0.0006) | – |
| jcgm102-9.3-polar-x100 | `multivariate.mcm.correlations[0]` 0.0071 (0.004); `multivariate.mcm.estimate.Theta` 0.0065 (0.006); `multivariate.mcm.standard_uncertainty.R` 0.00065 (0.0006) | – |
| nist-tn1900-e11-step-attenuator | `mcm.estimate` 0.00059 (0.0005); `mcm.interval_high` 0.00066 (0.0005); `mcm.interval_low` 0.00059 (0.0005) | – |
| jcgm101-9.2.2-additive-gaussian | `mcm.estimate` 0.021 (0.01); `mcm.interval_high` 0.038 (0.02); `mcm.interval_low` 0.035 (0.02); `mcm.standard_uncertainty` 0.011 (0.005) | text |
| jcgm101-9.2.3-additive-rectangular | `mcm.interval_high` 0.023 (0.01); `mcm.interval_low` 0.021 (0.01); `mcm.standard_uncertainty` 0.0096 (0.005) | text |
| jcgm101-9.2.4-additive-dominant-rectangular | `mcm.interval_high` 0.092 (0.06); `mcm.interval_low` 0.099 (0.06) | text |
| jcgm102-9.2.2-additive-gaussian | `multivariate.mcm.correlations[0]` 0.0065 (0.003); `multivariate.mcm.estimate.Y1` 0.014 (0.00707); `multivariate.mcm.estimate.Y2` 0.017 (0.00707); `multivariate.mcm.k_ellipsoid` 0.014 (0.01); `multivariate.mcm.k_rectangle` 0.011 (0.01); `multivariate.mcm.standard_uncertainty.Y1` 0.0044 (0.002121); `multivariate.mcm.standard_uncertainty.Y2` 0.0034 (0.002121) | – |
| jcgm102-9.2.3-additive-rectangular | `multivariate.mcm.correlations[0]` 0.0068 (0.003); `multivariate.mcm.estimate.Y1` 0.014 (0.00707); `multivariate.mcm.estimate.Y2` 0.015 (0.00707); `multivariate.mcm.k_ellipsoid` 0.011 (0.01); `multivariate.mcm.k_rectangle` 0.011 (0.01); `multivariate.mcm.standard_uncertainty.Y1` 0.0064 (0.002121); `multivariate.mcm.standard_uncertainty.Y2` 0.0049 (0.002121) | – |
| jcgm102-9.2.4-additive-dominant-rectangular | `multivariate.mcm.correlations[0]` 0.0038 (0.003); `multivariate.mcm.estimate.Y1` 0.033 (0.01581); `multivariate.mcm.estimate.Y2` 0.033 (0.01581); `multivariate.mcm.standard_uncertainty.Y1` 0.0086 (0.004743); `multivariate.mcm.standard_uncertainty.Y2` 0.0079 (0.004743) | – |
| num-3-ratio-abc | `mcm.estimate` 0.086 (0.05); `mcm.interval_high` 0.86 (0.5); `mcm.standard_uncertainty` 0.56 (0.5) | – |
| jcgm101-9.5-gauge-block-approximate | `mcm.estimate` 0.71 (0.5); `mcm.interval_high` 3.2 (1.5); `mcm.interval_low` 3 (1.5); `mcm.standard_uncertainty` 0.62 (0.5) | text |
| jcgm101-9.5-gauge-block-nonlinear | `mcm.estimate` 0.71 (0.5); `mcm.interval_high` 3.1 (1.5); `mcm.interval_low` 3 (1.5); `mcm.standard_uncertainty` 0.62 (0.5) | text |
| num-8-end-gauge-gaussian | `mcm.standard_uncertainty` 0.15 (0.1) | – |
| possolo-meija-2022-storage-tank-volume | `mcm.estimate` 0.75 (0.5); `mcm.standard_uncertainty` 0.73 (0.5) | – |
| jcgm101-9.3-mass-calibration-higher-order | `mcm.interval_low` 0.00075 (0.0006) | text |
| jcgm101-9.3-mass-calibration | `mcm.estimate` 0.00024 (0.0002); `mcm.interval_low` 0.00075 (0.0006) | text |
| gum5-e15-wire-rope-breaking-force | `mcm.standard_uncertainty` 0.026 (0.02) | – |
| koepke2017-half-life-cs137 | `consensus.linear_pool_mean` 6.6 (5); `consensus.linear_pool_u` 7.6 (4.1) | – |
| koepke2017-half-life-sr90 | `consensus.bootstrap_u` 0.72 (0.4); `consensus.interval_lower` 2.2 (1.5); `consensus.interval_upper` 2.7 (1.5); `consensus.linear_pool_mean` 6.7 (4.5); `consensus.linear_pool_u` 7.5 (3.7); `consensus.linear_pool_upper` 56 (20) | – |
| koepke2017-newtonian-constant-g | `consensus.interval_lower` 2e-05 (1e-05); `consensus.interval_upper` 2.3e-05 (1e-05); `consensus.linear_pool_lower` 6.1e-05 (3e-05); `consensus.linear_pool_mean` 2.5e-05 (6e-06); `consensus.linear_pool_u` 1.2e-05 (6e-06) | – |
| merkatas2019-newtonian-constant-g-shades | `consensus.linear_pool_lower` 7.6e-05 (3e-05); `consensus.linear_pool_mean` 2.2e-05 (8e-06); `consensus.linear_pool_u` 1.4e-05 (8e-06) | – |
| nicob-co60-activity-leave-one-out-bilateral | `consensus.doe.linear_pool.bilateral.Lab 1|Lab 9.d` 0.8 (0.7); `consensus.doe.linear_pool.unilateral.Lab 1.d` 0.64 (0.5); `consensus.doe.linear_pool.unilateral.Lab 12.d` 0.58 (0.5); `consensus.interval_lower` 0.81 (0.6); `consensus.interval_upper` 0.8 (0.6); `consensus.linear_pool_lower` 1.9 (1.5); `consensus.linear_pool_mean` 1.2 (1); `consensus.linear_pool_u` 1.1 (0.7); `consensus.linear_pool_upper` 1.8 (1.5) | – |
| nist-tn1900-e13-thermal-expansion-gaussian-95 | `mcm.estimate` 0.055 (0.05); `mcm.interval_high` 0.062 (0.06); `mcm.interval_low` 0.061 (0.06); `mcm.standard_uncertainty` 0.052 (0.05) | – |
| nist-tn1900-e13-thermal-expansion-gaussian-99 | `mcm.estimate` 0.055 (0.05); `mcm.interval_high` 0.074 (0.06); `mcm.interval_low` 0.063 (0.06); `mcm.standard_uncertainty` 0.052 (0.05) | – |
| nist-tn1900-e3-falling-ball-viscometer | `mcm.interval_high` 0.022 (0.02); `mcm.interval_low` 0.011 (0.01) | – |
| num-11-stefan-boltzmann | `mcm.interval_low` 7.5e-07 (5e-07) | – |
| nist-tn1900-e2-surface-temperature | `mcm.interval_high` 0.065 (0.05); `mcm.interval_low` 0.06 (0.05) | – |

## Texts differ only (23)

| Project | Fields |
|---|---|
| quam-a1-cadmium-standard-volume | `reference` |
| quam-a2-naoh-standardisation-submodels | `reference` |
| quam-a7-assay-standard | `reference` |
| quam-a7-lead-double-idms | `reference` |
| ea402-s3-resistor-10kohm | `reference` |
| ea402-s6-power-sensor-18ghz | `reference` |
| ea402-s7-step-attenuator-30db | `reference` |
| ea402-s9-dmm-100v | `reference` |
| ea402-s12-water-meter-error | `reference` |
| ea402-s12-water-meter-mean-error | `reference` |
| ea402-s12-water-meter-volume | `reference` |
| tur-guard-band-dobbert-tur2-5 | `reference`, `metadata.sources.0.document`, `metadata.sources.0.section`, `metadata.sources.0.url` and 4 more |
| tur-guard-band-rp10-tur2-0 | `reference`, `metadata.sources.0.document`, `metadata.sources.0.section`, `metadata.sources.0.url` and 4 more |
| tur-guard-band-rss-tur1-5 | `reference`, `metadata.sources.0.document`, `metadata.sources.0.section`, `metadata.sources.0.url` and 4 more |
| ea402-s10-vernier-calliper | `reference` |
| ea402-s13-ring-gauge-90mm | `reference` |
| ea402-s13-ring-gauge-temperature | `reference` |
| ea402-s4-gauge-block-50mm | `reference` |
| gum-h1-end-gauge | `reference` |
| ea402-s2-weight-10kg | `reference` |
| ea402-s11-block-calibrator-180c | `reference` |
| ea402-s5-thermocouple-emf | `reference` |
| ea402-s5-thermocouple-furnace | `reference` |
