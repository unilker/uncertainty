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
the standard deviation of the R values, although finite, is dominated by rare
samples: it falls only as M^(-(ν-2)/4) and cannot be estimated reliably from
R = 200 samples.  The interquartile range measures the typical deviation,
which falls as M^(-(1-2/ν)).

A correlation coefficient is bounded and its variance is always finite, but it
converges no faster: the sample covariance of two quantities that share a
heavy-tailed input contains the same mean of squares.  With --correlation the
script adds the spread of the sample correlation coefficient of Y1 = X + E1
and Y2 = X + E2, where X has unit variance (t with ν = 3 degrees of freedom,
or normal) and E1, E2 are independent standard normal, so that the
correlation coefficient of Y1 and Y2 is 0.5.

NumPy only.  Usage: heavy_tail_convergence.py [--runs R] [--max-exp E] [--correlation] [--check]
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


def correlation(rng, nu, m):
    """Sample correlation coefficient of Y1 = X + E1 and Y2 = X + E2 from m
    trials, accumulated in blocks; X has unit variance."""
    block = 1_000_000
    n = 0
    s = np.zeros(5)  # sums of y1, y2, y1², y2², y1·y2
    while n < m:
        b = min(block, m - n)
        x = rng.standard_normal(b) if math.isinf(nu) else rng.standard_t(nu, b) / math.sqrt(nu / (nu - 2))
        y1 = x + rng.standard_normal(b)
        y2 = x + rng.standard_normal(b)
        s += [y1.sum(), y2.sum(), (y1 * y1).sum(), (y2 * y2).sum(), (y1 * y2).sum()]
        n += b
    c11 = s[2] - s[0] * s[0] / m
    c22 = s[3] - s[1] * s[1] / m
    c12 = s[4] - s[0] * s[1] / m
    return c12 / math.sqrt(c11 * c22)


def correlation_table(runs, ms):
    """Spread between runs of the correlation coefficient of two quantities
    that share one input; returns the fitted exponents by ν."""
    print()
    print(
        "Correlation coefficient of Y1 = X + E1 and Y2 = X + E2 (X of unit variance, E1 and E2 standard normal; "
        f"exact value 0.5): spread between {runs} samples (PCG64 seeded with the triple: 100 + index of ν, "
        "index of M, sample).\n"
    )
    print("| distribution of X | " + " | ".join(f"M = 10^{int(math.log10(m))}" for m in ms) + " | fitted exponent | theory |")
    print("|---|" + "---:|" * (len(ms) + 2))
    fitted = {}
    for k, nu in enumerate([3.0, math.inf]):
        v = []
        for j, m in enumerate(ms):
            r = [correlation(np.random.Generator(np.random.PCG64([100 + k, j, i])), nu, m) for i in range(runs)]
            v.append(spread(np.array(r)))
        b = np.polyfit(np.log(ms), np.log(v), 1)[0]
        fitted[nu] = (b, v[ms.index(10**6)] if 10**6 in ms else float("nan"))
        name = "normal" if math.isinf(nu) else f"t, ν = {nu:g}"
        th = "−0.500" if math.isinf(nu) else f"−{1 - 2 / nu:.3f}"
        fit = f"{b:+.3f}".replace("-", "−")
        print(f"| {name} | " + " | ".join(f"{x:.2e}" for x in v) + f" | {fit} | {th} |")
    return fitted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--max-exp", type=int, default=7)
    ap.add_argument("--correlation", action="store_true")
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
    corr = correlation_table(a.runs, ms) if a.correlation else None
    if a.check:
        bad = []
        if corr:
            b3, s3 = corr[3.0]
            bn, sn = corr[math.inf]
            if abs(bn + 0.5) > 0.12:
                bad.append(f"correlation, normal: exponent {bn:+.3f}, expected −0.5")
            if not -0.45 < b3 < -0.20:
                bad.append(f"correlation, ν = 3: exponent {b3:+.3f}, expected −1/3")
            if s3 / sn < 3:
                bad.append(f"correlation, ν = 3 against normal at M = 10^6: ratio of spreads {s3 / sn:.1f}, expected more than 3")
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
