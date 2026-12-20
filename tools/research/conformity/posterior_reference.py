#!/usr/bin/env python3
"""Independent reference values for the posterior conformance probability of JCGM 106 (no KAPSAM code).

p_c = int_{T} g0(eta) h(y | eta) d eta / int g0(eta) h(y | eta) d eta, with the process PDF g0 as prior and a normal
likelihood h of standard deviation u (JCGM 106:2012, 6.2 and Annex A; JCGM GUM-5:2026, 10.6.4).

Two quadratures for every value, and for a normal prior the closed form as a third route:
  A  mpmath Gauss-Legendre at 40 digits on the axis of eta, pieces split at y + k u/2 (normal prior: also at
     points of the prior);
  B  mpmath tanh-sinh on the axis of ln(eta) (lognormal and gamma priors) or of eta (normal prior), pieces split
     at other points than route A;
  C  normal prior only: the normal posterior, mean and variance by precision weighting.
The integrand is divided by its largest value on a grid before it is integrated: mpmath stops a piece at an
absolute error of 1e-40, and the unscaled integrand is of the order of 1e-30 when the measured value lies ten
standard deviations from the process PDF.
The distance of the measured value from the process PDF is printed in standard deviations of the predictive
distribution of y (normal prior: sqrt(s0^2 + u^2)).

The values are the reference values of core/tests/posterior_conformance.rs.

Usage (from this directory; about a minute): python3 posterior_reference.py > posterior_reference.json
The routes are compared on the standard error stream; the script stops if they differ by more than 1e-20
relative.
"""
import json
import sys

import mpmath as mp

mp.mp.dps = 40
F = mp.mpf


def log_prior(kind, a, b):
    a, b = F(a), F(b)
    if kind == "normal":
        return lambda x: -((x - a) / b) ** 2 / 2 - mp.log(b)
    if kind == "lognormal":
        return lambda x: -((mp.log(x) - a) / b) ** 2 / 2 - mp.log(b * x)
    if kind == "gamma":  # a = mean, b = standard deviation
        k, rate = (a / b) ** 2, a / b**2
        return lambda x: k * mp.log(rate) + (k - 1) * mp.log(x) - rate * x - mp.loggamma(k)
    raise ValueError(kind)


def window(kind, y, u, lo, hi):
    """Range of integration: where the likelihood is not negligible at 40 digits, cut at the support."""
    a, b = y - 60 * u, y + 60 * u
    if kind != "normal":
        a = max(a, F(0))
    return max(a, lo) if lo is not None else a, min(b, hi) if hi is not None else b


def scaled_posterior(kind, a, b, y, u):
    """g0(eta) h(y | eta) divided by its largest value on a grid, so that the absolute accuracy of the quadrature
    (1e-40) is a relative one however far the measured value lies from the process PDF."""
    lg = log_prior(kind, a, b)
    lp = lambda x: lg(x) - ((x - y) / u) ** 2 / 2
    lo, hi = window(kind, y, u, None, None)
    grid = [lo + (hi - lo) * i / 4800 for i in range(1, 4800)]
    if kind == "normal":
        grid += [F(a) + j * F(b) / 4 for j in range(-240, 241) if lo < F(a) + j * F(b) / 4 < hi]
    top = max(lp(x) for x in grid)
    return lambda x: mp.exp(lp(x) - top) if x > 0 or kind == "normal" else F(0)


def limits(tl, tu):
    return (None if tl is None else F(tl)), (None if tu is None else F(tu))


def closed_form(a, b, y, u, tl, tu):
    """Normal prior: the posterior is normal, mean and variance by precision weighting."""
    m0, s0, y, u = F(a), F(b), F(y), F(u)
    tl, tu = limits(tl, tu)
    var = 1 / (1 / s0**2 + 1 / u**2)
    mean, sd = var * (m0 / s0**2 + y / u**2), mp.sqrt(var)
    upper = mp.erfc(-(tu - mean) / sd / mp.sqrt(2)) / 2 if tu is not None else F(1)
    lower = mp.erfc(-(tl - mean) / sd / mp.sqrt(2)) / 2 if tl is not None else F(0)
    return upper - lower


def route_a(kind, a, b, y, u, tl, tu):
    y, u = F(y), F(u)
    tl, tu = limits(tl, tu)
    post = scaled_posterior(kind, a, b, y, u)

    def integral(p, q):
        if not p < q:
            return F(0)
        xs = {p, q} | {y + k * u / 2 for k in range(-119, 120)}
        if kind == "normal":  # points of the prior too, so that a prior much narrower than u is resolved
            xs |= {F(a) + j * F(b) for j in range(-60, 61)}
        return mp.quad(post, sorted(x for x in xs if p <= x <= q))

    return integral(*window(kind, y, u, tl, tu)) / integral(*window(kind, y, u, None, None))


def route_b(kind, a, b, y, u, tl, tu):
    y, u = F(y), F(u)
    tl, tu = limits(tl, tu)
    post = scaled_posterior(kind, a, b, y, u)
    if kind == "normal":
        f, to_axis = post, (lambda x: x)
    else:
        f, to_axis = (lambda z: post(mp.exp(z)) * mp.exp(z)), (lambda x: mp.log(x))

    def integral(p, q):
        if not p < q:
            return F(0)
        xs = {p, q} | {y + u / 3 + k * u / 3 for k in range(-180, 180)}
        if kind == "normal":
            xs |= {F(a) + F(b) / 3 + j * F(b) / 2 for j in range(-120, 121)}
        xs = sorted(x for x in xs if p <= x <= q)
        if kind != "normal" and xs[0] == 0:
            xs[0] = min(F("1e-60"), xs[1] / 2)
        return mp.quadts(f, [to_axis(x) for x in xs])

    return integral(*window(kind, y, u, tl, tu)) / integral(*window(kind, y, u, None, None))


CASES = [
    # name, prior, a, b, y, u, lower limit, upper limit
    ("normal_wide_2", "normal", "1", "0.1", "1.28", "0.1", None, "1.3"),
    ("normal_wide_5", "normal", "1", "0.1", "1.71", "0.1", None, "1.3"),
    ("normal_wide_7", "normal", "1", "0.1", "1.99", "0.1", None, "1.3"),
    ("normal_wide_8_5", "normal", "1", "0.1", "2.2", "0.1", None, "1.3"),
    ("normal_wide_10", "normal", "1", "0.1", "2.41", "0.1", None, "1.3"),
    ("normal_wide_12", "normal", "1", "0.1", "2.7", "0.1", None, "1.3"),
    ("normal_narrow_2", "normal", "1", "0.02", "1.2", "0.1", None, "1.02"),
    ("normal_narrow_6", "normal", "1", "0.02", "1.61", "0.1", None, "1.02"),
    ("normal_narrow_8", "normal", "1", "0.02", "1.82", "0.1", None, "1.02"),
    ("normal_narrow_10", "normal", "1", "0.02", "2.02", "0.1", None, "1.02"),
    ("normal_narrow_12", "normal", "1", "0.02", "2.22", "0.1", None, "1.02"),
    ("normal_narrow_30", "normal", "1", "0.02", "4.06", "0.1", None, "1.02"),
    ("normal_spike_near", "normal", "1", "0.0001", "1.05", "0.1", None, "1.0001"),
    ("normal_spike_far", "normal", "1", "0.0001", "1.71234", "0.1", None, "1.0001"),
    ("normal_two_sided_near", "normal", "10", "0.05", "10.1", "0.2", "9.95", "10.05"),
    ("normal_two_sided_far", "normal", "10", "0.05", "11.8", "0.2", "9.95", "10.05"),
    ("normal_small_probability", "normal", "1", "1", "3", "0.1", None, "2.3"),
    ("lognormal_gum5_e10_0_190", "lognormal", "-2.325", "0.434", "0.19", "0.0133", None, "0.2"),
    ("lognormal_gum5_e10_0_225", "lognormal", "-2.325", "0.434", "0.225", "0.01575", None, "0.2"),
    ("lognormal_far", "lognormal", "-2.325", "0.434", "1.5", "0.105", None, "1.4"),
    ("lognormal_very_far", "lognormal", "-2.325", "0.434", "4", "0.28", None, "3.5"),
    ("lognormal_near_12_sdlog", "lognormal", "-2.325", "0.434", "16.5", "1.155", None, "14"),
    ("gamma_near", "gamma", "1", "0.5", "1.9", "0.05", None, "2"),
    ("gamma_far", "gamma", "1", "0.5", "6", "0.05", None, "5.98"),
    ("gamma_beyond_40_sd", "gamma", "1", "0.5", "21.5", "0.05", None, "21.48"),
]

out, worst = {}, F(0)
for name, kind, a, b, y, u, tl, tu in CASES:
    pa, pb = route_a(kind, a, b, y, u, tl, tu), route_b(kind, a, b, y, u, tl, tu)
    rel = abs(pa - pb) / pa
    where = ""
    if kind == "normal":
        pc = closed_form(a, b, y, u, tl, tu)
        rel = max(rel, abs(pa - pc) / pc)
        distance = abs(F(y) - F(a)) / mp.sqrt(F(b) ** 2 + F(u) ** 2)
        where = f"closed form {mp.nstr(pc, 20)}; {mp.nstr(distance, 4)} predictive s.d. from the process mean"
    worst = max(worst, rel)
    print(f"{name:26s} A {mp.nstr(pa, 20)}  B {mp.nstr(pb, 20)}  rel {mp.nstr(rel, 3)}  {where}", file=sys.stderr)
    out[name] = {"prior": kind, "a": float(a), "b": float(b), "y": float(y), "u": float(u),
                 "lower": None if tl is None else float(tl), "upper": None if tu is None else float(tu),
                 "conformance_probability": mp.nstr(pa, 17)}
print(f"largest relative difference between the routes: {mp.nstr(worst, 3)}", file=sys.stderr)
if worst > F("1e-20"):
    sys.exit("the routes differ by more than 1e-20 relative")
json.dump(out, sys.stdout, indent=1)
print()
