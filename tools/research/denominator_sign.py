#!/usr/bin/env python3
"""How probable is a change of sign of a random denominator in the two examples with t₃ inputs?

A measurement model that divides by a quantity whose probability density is not zero at zero has, strictly, an
output without a mean or a variance, whatever the distribution of the inputs.  Whether this matters for a Monte
Carlo run depends on how often a trial comes near that point.  This script computes, from the data of the two
library projects, the probability per trial that a denominator is zero or has the wrong sign:

* JCGM 102 Example 9.4 (resistance and reactance): R = V/I·cos φ, X = V/I·sin φ, Z = V/I, with the joint
  t-distribution of JCGM 102 5.3.2 for the mean of n = 6 indications of N = 3 quantities, ν = n − N = 3.  The
  marginal distribution of I is a scaled and shifted t with ν degrees of freedom and scale
  √((n − 1)/(n − N))·s(I)/√n.
* NIST TN 1900 Example E13 (thermal expansion): α = (L₁ − L₀)/(L₀(T₁ − T₀)), four independent inputs with
  scaled and shifted t-distributions of 3 degrees of freedom.

For comparison it gives the same probability for normal inputs with the same standard deviations, as a base-10
logarithm, because the value is far below the smallest floating-point number.

NumPy and SciPy only; the program is not used.  Usage: denominator_sign.py [--check]
  --check   exit with status 1 unless every probability agrees within 2 % with the leading term of the tail of
            the t-distribution, P(T ≤ −x) ≈ 6/(π√3·x³) for ν = 3, summed over the inputs of a difference.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import integrate, stats

ROOT = Path(__file__).resolve().parents[2]
JCGM = ROOT / "library/electrical/jcgm102-9.4-resistance-reactance.json"
TN = ROOT / "library/physical/nist-tn1900-e13-thermal-expansion-student-95.json"


def tail3(x):
    """Leading term of P(T ≤ −x) for a t-distribution with 3 degrees of freedom."""
    return 6 / (math.pi * math.sqrt(3) * x**3)


def log10_normal_tail(z):
    """log10 of P(Z ≤ −z) for a standard normal Z and large z."""
    return (-z * z / 2 - math.log(z * math.sqrt(2 * math.pi))) / math.log(10)


def difference_not_positive(m1, s1, m0, s0, nu):
    """P(A − B ≤ 0) for independent A ~ t_ν(m1, s1) and B ~ t_ν(m0, s0) with m1 > m0, by numerical integration
    of f_B(b)·F_A(b) over b; the integral is split at the midpoint so that each part has one narrow feature."""
    a, b = stats.t(nu, m1, s1), stats.t(nu, m0, s0)
    mid = (m0 + m1) / 2
    far = 50 * (m1 - m0)

    def f(x):
        return b.pdf(x) * a.cdf(x)

    lower = integrate.quad(f, m0 - far, mid, points=[m0], epsabs=0, epsrel=1e-10, limit=400)[0]
    upper = integrate.quad(f, mid, m1 + far, points=[m1], epsabs=0, epsrel=1e-10, limit=400)[0]
    # Beyond the limits: b below m0 − far, where F_A is smaller still, and b above m1 + far, where F_A is 1.
    rest = b.sf(m1 + far) + b.cdf(m0 - far) * a.cdf(m0 - far)
    return lower + upper + rest


def main():
    rows, bad = [], []

    proj = json.loads(JCGM.read_text(encoding="utf-8"))["multivariate"]["indications"][0]
    values = np.array(proj["values"])
    n, big_n = values.shape
    nu = n - big_n
    col = proj["inputs"].index("I")
    mean, s = values[:, col].mean(), values[:, col].std(ddof=1)
    scale = math.sqrt((n - 1) / (n - big_n)) * s / math.sqrt(n)
    x = mean / scale
    p = stats.t.cdf(-x, nu)
    sd = scale * math.sqrt(nu / (nu - 2))
    rows.append(("JCGM 102 Example 9.4", f"I ≤ 0 (I: t with ν = {nu}, mean {mean:.3f} mA, scale {scale:.5f} mA)",
                 p, tail3(x), log10_normal_tail(mean / sd)))

    inputs = {q["name"]: q["distribution"] for q in json.loads(TN.read_text(encoding="utf-8"))["model"]["inputs"]}
    t0, t1, l0 = inputs["T_0"], inputs["T_1"], inputs["L_0"]
    assert all(d["type"] == "t" and d["dof"] == 3 for d in (t0, t1, l0))
    d = t1["mean"] - t0["mean"]
    p = difference_not_positive(t1["mean"], t1["scale"], t0["mean"], t0["scale"], 3)
    sd = math.sqrt(3) * math.hypot(t0["scale"], t1["scale"])
    rows.append(("NIST TN 1900 E13", f"T₁ − T₀ ≤ 0 (difference of two t with ν = 3, mean {d:.2f} K)",
                 p, tail3(d / t0["scale"]) + tail3(d / t1["scale"]), log10_normal_tail(d / sd)))
    x = l0["mean"] / l0["scale"]
    rows.append(("NIST TN 1900 E13", f"L₀ ≤ 0 (t with ν = 3, mean {l0['mean']} m, scale {l0['scale']:.3e} m)",
                 stats.t.cdf(-x, 3), tail3(x), log10_normal_tail(l0["mean"] / (math.sqrt(3) * l0["scale"]))))

    print("Probability per Monte Carlo trial that a denominator of the model is zero or changes sign.\n")
    print("| example | event | probability | leading term of the tail | log10 of the probability for normal "
          "inputs of the same standard deviation |")
    print("|---|---|---:|---:|---:|")
    for name, event, p, lead, lg in rows:
        print(f"| {name} | {event} | {p:.3g} | {lead:.3g} | {lg:.3g} |")
        if abs(p / lead - 1) > 0.02:
            bad.append(f"{name}, {event}: {p:.4g} against {lead:.4g}")
    total = rows[1][2] + rows[2][2]
    print(f"\nNIST TN 1900 E13, either denominator: {total:.3g} per trial; expected number of such trials in "
          f"10⁷: {total * 1e7:.1g}.  JCGM 102 Example 9.4: {rows[0][2] * 1e7:.1g} in 10⁷.")
    if "--check" in sys.argv:
        print("\ncheck:", "passed" if not bad else "FAILED")
        for line in bad:
            print(" ", line)
        if bad:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
