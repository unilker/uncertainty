# Monte Carlo dispersion statistics and inputs without a fourth moment

Written by `tools/research/heavy_tail_targets.py` (D137). Rule: a standard deviation, standard uncertainty, covariance or correlation obtained from Monte Carlo sampling is not a reference value if one of the sampled inputs of the project is t-distributed with ν ≤ 4 degrees of freedom (no fourth moment; Type A evaluations of at most five indications, pooled evaluations with ν ≤ 4, the joint t-distribution of JCGM 102 5.3.2 and components of a Linear Pool included). Means, medians and interval endpoints based on quantiles remain reference values.

Projects with such an input: 29. Recorded values under the rule: **0**.

| Project | Sampled inputs with ν ≤ 4 | Recorded Monte Carlo values | Of them under the rule |
|---|---|---:|---|
| nicob-pcb28-sediment-degrees-of-freedom | Lab 2 (measured value of a consensus project, ν = 4); Lab 4 (measured value of a consensus project, ν = 2) | 15 | — |
| ufs-a6-cadmium-soil | x_sqr (Type A, ν = 4) | 0 | — |
| ufs-a6-phosphorus-soil | x_sqr (Type A, ν = 4) | 0 | — |
| ea402-s3-resistor-10kohm | r (Type A, ν = 4) | 0 | — |
| ea402-s6-power-sensor-18ghz | p (Type A, ν = 2) | 0 | — |
| ea402-s7-step-attenuator-30db | L_S (Type A, ν = 3) | 0 | — |
| jcgm102-9.4-resistance-reactance-alternative | (V, I, phi) (joint t of the indications, ν = 3) | 3 | — |
| jcgm102-9.4-resistance-reactance | (V, I, phi) (joint t of the indications, ν = 3) | 3 | — |
| m3003-k1-resistor-10kohm | r (Type A, ν = 4) | 0 | — |
| m3003-k2-power-sensor-18ghz | K_obs (Type A, ν = 3) | 0 | — |
| m3003-k3-attenuator-30db-mismatch-e5 | A_obs (Type A, ν = 3) | 0 | — |
| m3003-k3-attenuator-30db | A_obs (Type A, ν = 3) | 0 | — |
| nist-tn1900-e11-step-attenuator | L_S (t, ν = 3) | 3 | — |
| ea402-s12-water-meter-mean-error | de_X (Type A, ν = 2) | 0 | — |
| ea402-s13-ring-gauge-90mm | dl (Type A, ν = 4) | 0 | — |
| m3003-k10-sheet-thickness | w_ave (Type A, ν = 4) | 0 | — |
| cg18-h1-100g-option2 | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h1-220g-max-option1-delta-t | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h1-220g-max-option1 | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h1-220g-max-option2 | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h1-220g-zero | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h2-60kg-10kg-option1 | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h2-60kg-max-adjusted | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h2-60kg-max-option1-delta-t | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h2-60kg-max-option1 | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h2-60kg-max-option2 | dI_rep (pooled Type A, ν = 4) | 0 | — |
| cg18-h2-60kg-zero | dI_rep (pooled Type A, ν = 4) | 0 | — |
| nist-tn1900-e13-thermal-expansion-student-95 | L_0 (t, ν = 3); L_1 (t, ν = 3); T_0 (t, ν = 3); T_1 (t, ν = 3) | 3 | — |
| nist-tn1900-e13-thermal-expansion-student-99 | L_0 (t, ν = 3); L_1 (t, ν = 3); T_0 (t, ν = 3); T_1 (t, ν = 3) | 3 | — |

Most of these projects record no Monte Carlo value at all: their reference values are the printed GUM results. For information, Monte Carlo means recorded in projects with an input of ν ≤ 2 (the rule does not cover them; the mean of the input exists, its variance does not): nicob-pcb28-sediment-degrees-of-freedom: consensus.linear_pool_mean.

## The values withdrawn by this rule, under other seeds

Each withdrawn value was computed with other seeds and compared with its former reference value and tolerance. The counts show why a fixed tolerance does not hold; they are the record of the comparisons that were made before the withdrawal.

| Project | Value | Former reference ± tolerance | Seeds | Outside | Largest ∣Δ∣/tol | Median | Largest |
|---|---|---|---|---:|---:|---:|---:|
| nicob-pcb28-sediment-degrees-of-freedom | consensus.linear_pool_u | 1.55 ± 0.1 | 201–210, 301–310, 4001–4020, 54001–54020, 91001–91020 (the eighty seeds of mc-seeds.md) | 1 of 80 | 1.04 | 1.51285 | 1.65372 |
| nicob-pcb28-sediment-degrees-of-freedom | consensus.linear_pool_u | 1.55 ± 0.1 | 30001–31000 | 4 of 1000 | 2.85 | 1.51176 | 1.83454 |
| nist-tn1900-e11-step-attenuator | mcm.standard_uncertainty | 0.0224 ± 0.0002 | 201–210, 301–310, 4001–4020, 54001–54020, 91001–91020 (the eighty seeds of mc-seeds.md) | 0 of 80 | 0.58 | 0.0224324 | 0.022515 |
| nist-tn1900-e11-step-attenuator | mcm.standard_uncertainty | 0.0224 ± 0.0002 | 30001–31000 | 8 of 1000 | 2.82 | 0.0224334 | 0.0229634 |

Origin of the former reference values: nicob-pcb28-sediment-degrees-of-freedom: NIST Consensus Builder manual, Exhibit 7 (Lab 4 has ν = 2: the pool has no variance); nist-tn1900-e11-step-attenuator: NIST TN 1900 E11, Exhibit 17 (L_S is t-distributed with ν = 3).
