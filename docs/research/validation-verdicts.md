# Verdicts of the validation of the GUM result by the Monte Carlo method

Written by `tools/research/validation_verdicts.py`; nothing below is typed by hand. For every project of the library whose result has a validation (JCGM 101:2008, clause 8: one output quantity, the GUM uncertainty framework and the Monte Carlo method) the program was run as the project is recorded and with the seeds 101, 102, 103, 104, 105. The verdict is *validated* (V) when both endpoint differences are within the numerical tolerance δ, *not validated* (N) when one exceeds it by more than twice the standard error of the Monte Carlo endpoint, and *inconclusive* (?) otherwise (user guide, 4.4).

Program: `KAPSAM 0.1.6 (commit e586f0c7b1d5-modified, 2026-12-21)`.

- projects with a validation: 113
- at the recorded seed: validated 15, not validated 58, inconclusive 40
- not validated at the recorded seed without any other warning of the GUM result: 47
- the same verdict with all six seeds: 96; changing: 17
- changing between validated and not validated: 0

d/δ is the larger of the two endpoint differences and 2s/δ twice the larger standard error of a Monte Carlo endpoint, both at the recorded seed and in units of δ.

| Project | n_dig | Trials | Recorded seed | Other seeds | d/δ | 2s/δ | Other warnings |
|---|---:|---:|:---:|:---:|---:|---:|---|
| `cg18-h1-100g-option2` | 2 | 200000 | N | NNNNN | 8.60 | 4.31 |  |
| `cg18-h1-220g-max-option1-delta-t` | 2 | 200000 | ? | NNNNN | 4.89 | 5.46 |  |
| `cg18-h1-220g-max-option1` | 2 | 200000 | N | NNNNN | 13.75 | 0.56 |  |
| `cg18-h1-220g-max-option2` | 2 | 200000 | N | NNNNN | 8.19 | 1.94 |  |
| `cg18-h1-220g-zero` | 2 | 200000 | ? | N???? | 1.67 | 1.68 |  |
| `cg18-h2-60kg-10kg-option1` | 2 | 200000 | N | NNNNN | 8.46 | 2.37 |  |
| `cg18-h2-60kg-max-adjusted` | 2 | 200000 | ? | NNNNN | 6.37 | 8.39 |  |
| `cg18-h2-60kg-max-option1-delta-t` | 2 | 200000 | N | NNNNN | 13.35 | 5.47 |  |
| `cg18-h2-60kg-max-option1` | 2 | 200000 | N | NNNNN | 11.80 | 5.02 |  |
| `cg18-h2-60kg-max-option2` | 2 | 200000 | N | NNNNN | 14.24 | 6.00 |  |
| `cg18-h2-60kg-zero` | 2 | 200000 | N | NNNN? | 3.77 | 1.75 |  |
| `cg18-h3-30t-10t-weights` | 2 | 200000 | N | NNNNN | 19.57 | 8.92 |  |
| `cg18-h3-30t-15t-substitution` | 2 | 200000 | N | NNNNN | 10.06 | 1.56 |  |
| `cg18-h3-30t-max-substitution` | 2 | 200000 | N | NNNNN | 13.70 | 4.58 |  |
| `cg18-h3-30t-zero` | 2 | 200000 | ? | ????? | 2.11 | 15.12 |  |
| `cg19-ex1-flask-1000ml` | 2 | 200000 | N | ?NN?? | 2.65 | 1.46 |  |
| `cg19-ex2-pycnometer-100ml` | 2 | 200000 | ? | ????? | 1.10 | 0.84 |  |
| `ea402-s12-water-meter-error` | 2 | 1000000 | ? | ????? | 1.59 | 3.41 |  |
| `ea402-s12-water-meter-mean-error` | 2 | 1000000 | N | NNNNN | 182.51 | 10.64 |  |
| `ea402-s12-water-meter-volume` | 2 | 1000000 | V | VVVVV | 0.12 | 0.48 |  |
| `ea402-s13-ring-gauge-90mm` | 2 | 1000000 | N | NNNNN | 10.09 | 2.56 |  |
| `ea402-s13-ring-gauge-temperature` | 2 | 1000000 | N | NNNNN | 2.97 | 0.58 | `higher_order_non_gaussian` |
| `ea402-s2-weight-10kg` | 2 | 1000000 | ? | ????? | 0.10 | 1.51 |  |
| `ea402-s3-resistor-10kohm` | 2 | 1000000 | N | NNNNN | 8.24 | 3.62 |  |
| `ea402-s4-gauge-block-50mm` | 2 | 1000000 | ? | ??N?? | 2.45 | 1.84 | `higher_order_non_gaussian` |
| `ea402-s5-thermocouple-emf` | 2 | 1000000 | ? | ????? | 1.20 | 1.14 |  |
| `ea402-s5-thermocouple-furnace` | 2 | 1000000 | N | NNNNN | 23.74 | 2.69 |  |
| `ea402-s6-power-sensor-18ghz` | 2 | 1000000 | N | NNNNN | 7.55 | 0.74 |  |
| `ea402-s7-step-attenuator-30db` | 2 | 1000000 | N | NNNNN | 12.15 | 1.31 |  |
| `emue-e3.4-soil-lead-iso21748-rms-bias` | 2 | 1000000 | N | NNNNN | 1.19 | 0.17 |  |
| `emue-e3.4-soil-lead-iso21748` | 2 | 1000000 | N | NNNNN | 1.15 | 0.17 |  |
| `emue-e3.8-ammonia-permeation` | 2 | 1000000 | ? | ?VVV? | 0.66 | 0.67 |  |
| `gum-h1-end-gauge` | 2 | 1000000 | N | NNNNN | 13.68 | 2.70 | `zero_sensitivity` |
| `gum-h2-impedance` | 2 | 1000000 | V | VVVVV | 0.18 | 0.26 |  |
| `gum-h2-reactance` | 2 | 1000000 | V | VVVVV | 0.16 | 0.33 |  |
| `gum-h2-resistance` | 2 | 1000000 | ? | ????? | 0.49 | 0.79 |  |
| `gum5-e1-ph-temperature-interpolation-correlated` | 2 | 1000000 | V | VVVVV | 0.38 | 0.42 |  |
| `gum5-e1-ph-temperature-interpolation` | 2 | 1000000 | V | VVVVV | 0.47 | 0.36 |  |
| `gum5-e1-ph-two-point-25c-correlated-standards` | 2 | 1000000 | V | VVVVV | 0.39 | 0.55 |  |
| `gum5-e1-ph-two-point-25c` | 2 | 1000000 | V | VVVVV | 0.19 | 0.45 |  |
| `gum5-e14-radioactive-decay-bi207` | 2 | 1000000 | N | NNNNN | 3.77 | 0.62 |  |
| `gum5-e15-wire-rope-breaking-force` | 2 | 1000000 | N | NNNNN | 4.17 | 0.93 |  |
| `gum5-e3-molar-mass-glucose` | 2 | 1000000 | N | NNNNN | 11.74 | 0.25 |  |
| `gum5-e5-ghg-inventory-agriculture-shared-activity` | 2 | 1000000 | ? | ????? | 0.49 | 0.97 |  |
| `gum5-e5-ghg-inventory-agriculture` | 2 | 1000000 | ? | ????? | 0.24 | 0.92 |  |
| `ilac-p14-cmc-floor-weight-10kg` | 2 | 1000000 | ? | ????? | 0.10 | 1.51 |  |
| `iso13528-e5-los-angeles-reference-value` | 2 | 1000000 | N | NNNNN | 5.68 | 1.67 |  |
| `iso21748-c2-meat-content` | 2 | 1000000 | ? | ????? | 0.97 | 0.97 |  |
| `iupac2024-4a-water-hardness` | 2 | 1000000 | ? | ????? | 0.87 | 1.53 |  |
| `iupac2024-4h-cadmium-standard-beta-mcm` | 2 | 1000000 | N | NNNNN | 5.16 | 0.82 |  |
| `iupac2024-4i-argentometric-titration` | 2 | 1000000 | V | VVVVV | 0.08 | 0.29 |  |
| `iupac2024-5c-benzoic-acid-purity-beta` | 2 | 1000000 | N | NNNNN | 22.56 | 0.46 |  |
| `jcgm101-9.2.2-additive-gaussian` | 2 | 1000000 | V | VVVVV | 0.15 | 0.21 |  |
| `jcgm101-9.2.3-additive-rectangular` | 2 | 2000000 | V | VVVVV | 0.89 | 0.13 |  |
| `jcgm101-9.2.4-additive-dominant-rectangular` | 2 | 2000000 | N | NNNNN | 5.75 | 0.03 |  |
| `jcgm101-9.3-mass-calibration-higher-order` | 1 | 2000000 | V | VVVVV | 0.58 | 0.06 | `higher_order_non_gaussian` |
| `jcgm101-9.3-mass-calibration` | 1 | 2000000 | N | NNNNN | 8.85 | 0.06 | `zero_sensitivity` |
| `jcgm101-9.4-comparison-loss-x000-correlated-higher-order` | 2 | 2000000 | N | NNNNN | 163.69 | 2.42 | `zero_sensitivity` |
| `jcgm101-9.4-comparison-loss-x000-correlated` | 2 | 2000000 | N | NNNNN | 370.29 | 2.42 | `zero_sensitivity` |
| `jcgm101-9.4-comparison-loss-x000` | 2 | 2000000 | N | NNNNN | 96.00 | 1.33 | `zero_sensitivity` |
| `jcgm101-9.4-comparison-loss-x010-correlated-higher-order` | 2 | 2000000 | N | NNNNN | 19.75 | 0.37 |  |
| `jcgm101-9.4-comparison-loss-x010-correlated` | 2 | 2000000 | N | NNNNN | 21.71 | 0.37 | `zero_sensitivity`, `nonlinear_estimate` |
| `jcgm101-9.4-comparison-loss-x010` | 2 | 2000000 | N | NNNNN | 13.83 | 0.25 |  |
| `jcgm101-9.4-comparison-loss-x050-correlated-higher-order` | 2 | 2000000 | N | NNNNN | 11.65 | 2.31 |  |
| `jcgm101-9.4-comparison-loss-x050-correlated` | 2 | 2000000 | N | NNNNN | 19.88 | 2.31 | `zero_sensitivity` |
| `jcgm101-9.4-comparison-loss-x050` | 2 | 2000000 | N | NNNNN | 5.81 | 2.97 |  |
| `jcgm101-9.5-gauge-block-approximate` | 2 | 1000000 | ? | ????? | 0.53 | 2.20 | `zero_sensitivity` |
| `jcgm101-9.5-gauge-block-nonlinear` | 2 | 1000000 | ? | ????? | 0.29 | 2.20 |  |
| `m3003-c5-dvm-dominant-rectangular` | 2 | 200000 | ? | ????? | 0.52 | 1.46 |  |
| `m3003-k1-resistor-10kohm` | 2 | 200000 | ? | ????? | 2.01 | 3.54 |  |
| `m3003-k10-sheet-thickness` | 2 | 200000 | N | NNNNN | 5.47 | 0.91 |  |
| `m3003-k11-gas-temperature` | 2 | 200000 | N | ??NNN | 10.03 | 7.02 |  |
| `m3003-k11-probe-calibration` | 2 | 200000 | N | NNNNN | 7.44 | 4.31 |  |
| `m3003-k2-power-sensor-18ghz` | 2 | 200000 | ? | ????? | 0.72 | 1.43 |  |
| `m3003-k3-attenuator-30db-mismatch-e5` | 2 | 200000 | N | NNNNN | 12.89 | 1.95 |  |
| `m3003-k3-attenuator-30db` | 2 | 200000 | N | NNNNN | 12.09 | 2.33 |  |
| `m3003-k4-weight-10kg` | 2 | 200000 | ? | NN??? | 2.36 | 1.81 |  |
| `m3003-k5-weighing-machine-200g` | 2 | 200000 | ? | ????? | 1.80 | 1.25 |  |
| `m3003-k6-gauge-block-10mm-temperature-model` | 2 | 200000 | ? | ????? | 2.37 | 4.30 | `higher_order_non_gaussian` |
| `m3003-k6-gauge-block-10mm` | 2 | 200000 | ? | ????? | 2.54 | 3.42 |  |
| `m3003-k7-thermocouple-emf` | 2 | 200000 | N | NNNNN | 6.70 | 1.61 |  |
| `m3003-k7-thermocouple-furnace` | 2 | 200000 | N | NNNNN | 21.00 | 4.08 |  |
| `m3003-k8-pressure-indicator-2mpa` | 2 | 200000 | ? | ????? | 2.20 | 6.95 |  |
| `m3003-k9-flowrate-standard-conditions` | 2 | 200000 | ? | ??N?? | 2.20 | 2.52 |  |
| `m3003-l3-dmm-1v-range-095v` | 2 | 200000 | N | N?NNN | 5.70 | 4.10 |  |
| `m3003-l3-dmm-1v-range-1v-dominant` | 2 | 200000 | N | NNNNN | 9.12 | 5.91 |  |
| `m3003-l3-dmm-1v-range-500mv` | 2 | 200000 | ? | ????? | 1.26 | 2.54 |  |
| `nist-tn1900-e1-weighing` | 2 | 1000000 | ? | ??V?? | 0.75 | 0.79 |  |
| `nist-tn1900-e13-thermal-expansion-gaussian-95` | 2 | 4000000 | V | VVVVV | 0.06 | 0.10 |  |
| `nist-tn1900-e13-thermal-expansion-gaussian-99` | 2 | 4000000 | V | VVVVV | 0.17 | 0.17 |  |
| `nist-tn1900-e2-surface-temperature` | 2 | 1000000 | ? | ????? | 0.52 | 1.04 |  |
| `nist-tn1900-e3-falling-ball-viscometer` | 2 | 2000000 | N | NNNNN | 13.88 | 0.14 | `nonlinear_estimate` |
| `nist-tn1900-e4-pitot-tube` | 2 | 1000000 | N | NNNNN | 1.88 | 0.38 |  |
| `nist-tn1900-e8-molecular-weight-co2` | 2 | 1000000 | N | NNNNN | 11.59 | 3.51 |  |
| `nist-tn1900-e9-cadmium-standard` | 2 | 1000000 | N | NNNNN | 5.21 | 0.83 |  |
| `num-10-resistance` | 2 | 1000000 | ? | ????? | 0.57 | 0.77 |  |
| `num-11-stefan-boltzmann` | 2 | 1000000 | V | VVVVV | 0.07 | 0.22 |  |
| `num-3-ratio-abc` | 2 | 2000000 | N | NNNNN | 42.34 | 0.23 | `nonlinear_estimate`, `beyond_second_order` |
| `num-8-end-gauge-gaussian` | 2 | 2000000 | N | NNNNN | 13.98 | 0.51 | `zero_sensitivity` |
| `possolo-meija-2022-plasma-anion-gap` | 2 | 1000000 | ? | ????? | 0.46 | 0.93 |  |
| `possolo-meija-2022-storage-tank-volume` | 2 | 1000000 | ? | N???? | 1.07 | 0.58 |  |
| `possolo-meija-2022-wheatstone-bridge` | 2 | 1000000 | ? | ????? | 0.70 | 4.35 |  |
| `quam-a1-cadmium-standard-volume` | 2 | 2000000 | N | NNNNN | 3.69 | 0.60 |  |
| `quam-a1-cadmium-standard` | 2 | 1000000 | ? | ????? | 0.49 | 4.12 |  |
| `quam-a2-naoh-standardisation-submodels` | 2 | 1000000 | V | V?V?V | 0.54 | 0.44 |  |
| `quam-a2-naoh-standardisation` | 2 | 1000000 | ? | ????? | 1.92 | 4.50 |  |
| `quam-a3-hcl-titration` | 2 | 1000000 | ? | ????V | 0.70 | 0.86 |  |
| `quam-a4-pesticides-combination` | 2 | 1000000 | N | NNNNN | 7.17 | 1.53 |  |
| `quam-a5-cadmium-release` | 2 | 1000000 | ? | ????? | 1.04 | 0.70 |  |
| `quam-a7-assay-standard` | 2 | 1000000 | ? | ????? | 0.81 | 1.37 |  |
| `quam-a7-lead-double-idms` | 2 | 1000000 | ? | ?V??? | 0.13 | 0.91 |  |
| `ufs-a6-cadmium-soil` | 2 | 200000 | N | NNNNN | 22.96 | 2.89 |  |
| `ufs-a6-phosphorus-soil` | 2 | 200000 | N | NNNN? | 2.88 | 1.04 |  |
