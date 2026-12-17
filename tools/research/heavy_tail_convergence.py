#!/usr/bin/env python3
"""How fast do Monte Carlo summaries converge when an input has heavy tails?

For a quantity with a t-distribution of ν degrees of freedom the script draws
R independent samples of M values and reports, for the sample mean, the sample
standard deviation and the 97.5 % quantile, the spread between the R samples
relative to the scale of the distribution, and the exponent b of the fitted
law spread ∝ M^b.

Theory.  The sample variance is a mean of squares; squares of t_ν values have
tail index ν/2.  For ν > 4 the central limit theorem applies and the spread of
the standard deviation falls as M^(-1/2).  For 2 < ν < 4 the sum of squares is
attracted to a stable law of index ν/2 and the spread falls as M^(-(1 - 2/ν)),
that is M^(-1/3) for ν = 3; ν = 4 is the boundary (M^(-1/2) up to a factor
that grows as the square root of log M).  For ν ≤ 2 the variance does not
exist and the sample standard deviation grows with M.  The mean (for ν > 2)
and the quantiles (for every ν) converge as M^(-1/2).

The spread is measured by the interquartile range of the R values divided by
1.349 (equal to the standard deviation for a normal law), because for ν < 4
the standard deviation of the R values does not exist either.

NumPy only.  Usage: heavy_tail_convergence.py [--runs R] [--max-exp E] [--check]
  --check   exit with status 1 unless the fitted exponents separate the cases:
            M^(-1/2) within ±0.12 for the mean and the quantile of every ν > 2
            and for the standard deviation of ν ≥ 5; the standard deviation of
            ν = 3 between −0.45 and −0.22 and at M = 10^6 at least five times
            as variable as for a normal quantity; no convergence for ν = 2.
"""
import argparse
import math

import numpy as np

NUS = [2.0, 3.0, 3.5, 4.0, 5.0, 8.0, math.inf]


def sample(rng, nu, m):
    if math.isinf(nu):
        return rng.standard_normal(m)
    return rng.standard_t(nu, m)


def summaries(rng, nu, m):
    """Mean, standard deviation and 97.5 % quantile of one sample of m values,
    accumulated in blocks."""
    block = 1_000_000
    if m <= block:
        x = sample(rng, nu, m)
        return x.mean(), x.std(ddof=1), np.quantile(x, 0.975)
    s1 = s2 = 0.0
    parts = []
    for _ in range(m // block):
        x = sample(rng, nu, block)
        s1 += x.sum()
        s2 += (x * x).sum()
        parts.append(np.sort(x)[-40_000:])  # upper 4 % of each block
    mean = s1 / m
    sd = math.sqrt((s2 - m * mean * mean) / (m - 1))
    top = np.sort(np.concatenate(parts))
    q = top[-int(round(0.025 * m))]
    return mean, sd, q


def spread(v):
    q1, q3 = np.quantile(v, [0.25, 0.75])
    return (q3 - q1) / 1.349


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--max-exp", type=int, default=7)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    fitted, at_1e6 = {}, {}
    ms = [10**e for e in range(4, a.max_exp + 1)]
    print(
        f"R = {a.runs} samples for each ν and M (PCG64 seeded with the triple: index of ν, index of M, sample). "
        "Spreads are relative to σ = √(ν/(ν − 2)), and to the scale for ν = 2.\n"
    )
    head = "| ν | summary | " + " | ".join(f"M = 10^{int(math.log10(m))}" for m in ms) + " | fitted exponent | theory |"
    print(head)
    print("|---|---|" + "---:|" * (len(ms) + 2))
    for k, nu in enumerate(NUS):
        res = {"mean": [], "standard deviation": [], "97.5 % quantile": []}
        med_sd = []
        for j, m in enumerate(ms):
            vals = np.array(
                [summaries(np.random.Generator(np.random.PCG64([k, j, r])), nu, m) for r in range(a.runs)]
            )
            res["mean"].append(spread(vals[:, 0]))
            res["standard deviation"].append(spread(vals[:, 1]))
            res["97.5 % quantile"].append(spread(vals[:, 2]))
            med_sd.append(np.median(vals[:, 1]))
        nu_s = "∞ (normal)" if math.isinf(nu) else f"{nu:g}"
        true_sd = 1.0 if math.isinf(nu) else math.sqrt(nu / (nu - 2)) if nu > 2 else math.inf
        unit = true_sd if math.isfinite(true_sd) else 1.0
        for name, v in res.items():
            v = [x / unit for x in v]
            b = np.polyfit(np.log(ms), np.log(v), 1)[0]
            fitted[(nu, name)] = b
            at_1e6[(nu, name)] = v[ms.index(10**6)]
            if name == "standard deviation":
                if nu <= 2:
                    th = "grows"
                elif nu < 4:
                    th = f"−{1 - 2 / nu:.3f}"
                elif nu == 4:
                    th = "−0.5 (log factor)"
                else:
                    th = "−0.500"
            elif name == "mean" and nu <= 2:
                th = "−0.5 (log factor)"
            else:
                th = "−0.500"
            fit = f"{b:+.3f}".replace("-", "−")
            print(f"| {nu_s} | {name} | " + " | ".join(f"{x:.2e}" for x in v) + f" | {fit} | {th} |")
        ratio = " | ".join(f"{x / true_sd:.4f}" if math.isfinite(true_sd) else f"{x:.2f}" for x in med_sd)
        label = "median s / σ" if math.isfinite(true_sd) else "median s (σ does not exist)"
        print(f"| {nu_s} | {label} | {ratio} | | |")
    if a.check:
        bad = []
        for (nu, name), b in fitted.items():
            usual = name != "standard deviation" and nu > 2 or name == "standard deviation" and nu >= 5
            if usual and abs(b + 0.5) > 0.12:
                bad.append(f"ν = {nu}, {name}: exponent {b:+.3f}, expected −0.5")
        b3 = fitted[(3.0, "standard deviation")]
        if not -0.45 < b3 < -0.22:
            bad.append(f"ν = 3, standard deviation: exponent {b3:+.3f}, expected −1/3")
        ratio = at_1e6[(3.0, "standard deviation")] / at_1e6[(math.inf, "standard deviation")]
        if ratio < 5:
            bad.append(f"ν = 3 against normal at M = 10^6: ratio of spreads {ratio:.1f}, expected more than 5")
        if fitted[(2.0, "standard deviation")] < -0.2:
            bad.append(f"ν = 2, standard deviation: exponent {fitted[(2.0, 'standard deviation')]:+.3f}")
        print()
        print("check:", "passed" if not bad else "FAILED")
        for line in bad:
            print(" ", line)
        if bad:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
