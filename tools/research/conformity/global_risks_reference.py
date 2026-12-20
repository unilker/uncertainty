#!/usr/bin/env python3
"""Independent reference values for the global risks of JCGM 106 9.5 (no KAPSAM code).

Two routes for every integral:
  A  mpmath Gauss-Legendre at 40 digits on the original axis, pieces split at the limits and at +-k*u around them;
  B  SciPy QUADPACK on a transformed axis (z = ln(eta) for the lognormal prior, the prior's probability scale is
     not used), with its own break points.
Roots of R_C(A) = target: SciPy brentq on route B, re-evaluated with route A.

Risks (normal measuring system with standard uncertainty u, acceptance interval [A_L, A_U], tolerance [T_L, T_U]):
  P(accept) = int g0(eta) Pa(eta) d eta,   Pa(eta) = Phi((A_U-eta)/u) - Phi((A_L-eta)/u)
  R_C       = int_{eta outside T} g0 Pa,   R_P = int_{eta inside T} g0 (1 - Pa)

The values are the reference values of core/tests/global_risks.rs.

Usage (from this directory; about half a minute): python3 global_risks_reference.py > reference.json
The two routes are printed side by side; the agreement is on the standard error stream.
"""
import json
import math
import sys

import mpmath as mp
from scipy import integrate, optimize, special, stats

mp.mp.dps = 40


# ----------------------------------------------------------------------------- priors
def prior(kind, **p):
    if kind == "gamma":  # mean, sd  ->  shape (mean/sd)^2, rate mean/sd^2
        a = (p["mean"] / p["sd"]) ** 2
        rate = p["mean"] / p["sd"] ** 2
        d = stats.gamma(a, scale=1.0 / rate)

        def pdf_mp(x):
            x = mp.mpf(x)
            if x <= 0:
                return mp.mpf(0)
            am, rm = (mp.mpf(p["mean"]) / mp.mpf(p["sd"])) ** 2, mp.mpf(p["mean"]) / mp.mpf(p["sd"]) ** 2
            return mp.exp(am * mp.log(rm) + (am - 1) * mp.log(x) - rm * x - mp.loggamma(am))

        return dict(kind=kind, d=d, pdf_mp=pdf_mp, lo=0.0, hi=float(d.isf(1e-70)), p=p)
    if kind == "normal":
        d = stats.norm(p["mean"], p["sd"])

        def pdf_mp(x):
            return mp.npdf(mp.mpf(x), mp.mpf(p["mean"]), mp.mpf(p["sd"]))

        return dict(kind=kind, d=d, pdf_mp=pdf_mp, lo=p["mean"] - 45 * p["sd"], hi=p["mean"] + 45 * p["sd"], p=p)
    if kind == "lognormal":
        d = stats.lognorm(p["sdlog"], scale=math.exp(p["meanlog"]))

        def pdf_mp(x):
            x = mp.mpf(x)
            if x <= 0:
                return mp.mpf(0)
            return mp.npdf(mp.log(x), mp.mpf(p["meanlog"]), mp.mpf(p["sdlog"])) / x

        return dict(kind=kind, d=d, pdf_mp=pdf_mp, lo=0.0, hi=math.exp(p["meanlog"] + 45 * p["sdlog"]), p=p)
    raise ValueError(kind)


def Phi_mp(z):
    return mp.erfc(-z / mp.sqrt(2)) / 2


# ----------------------------------------------------------------------------- route A (mpmath)
def pieces(lo, hi, centres, u):
    pts = {lo, hi}
    for c in centres:
        if c is None:
            continue
        for k in (0, 0.25, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 30, 45):
            for s in (-1, 1):
                x = c + s * k * u
                if lo < x < hi:
                    pts.add(x)
    return sorted(pts)


def risks_mp(pr, TL, TU, AL, AU, u):
    """u: a number (fixed) or a function eta -> u(eta)."""
    ufun = (lambda x: mp.mpf(u)) if not callable(u) else (lambda x: mp.mpf(u(float(x))))
    uscale = (lambda c: u) if not callable(u) else u

    def pa(x):
        uu = ufun(x)
        hi = mp.mpf(1) if AU is None else Phi_mp((mp.mpf(AU) - x) / uu)
        lo = mp.mpf(0) if AL is None else Phi_mp((mp.mpf(AL) - x) / uu)
        return hi - lo

    g = pr["pdf_mp"]
    lo, hi = pr["lo"], pr["hi"]
    pts = set()
    for c in (TL, TU, AL, AU):
        if c is not None:
            pts.update(pieces(lo, hi, [c], uscale(c)))
    # geometric points so that a wide prior is resolved as well
    x = 1e-12 if lo == 0.0 else None
    while x is not None and x < hi:
        if lo < x < hi:
            pts.add(x)
        x *= 2.0
    if pr["kind"] != "lognormal" and lo == 0.0:
        pass
    pts.update({lo, hi})
    pts = sorted(pts)
    tl = -mp.inf if TL is None else mp.mpf(TL)
    tu = mp.inf if TU is None else mp.mpf(TU)
    acc = rc = rp = mp.mpf(0)
    for a, b in zip(pts[:-1], pts[1:]):
        am, bm = mp.mpf(a), mp.mpf(b)
        inside = (am >= tl) and (bm <= tu)
        outside = (bm <= tl) or (am >= tu)
        assert inside or outside, (a, b, TL, TU)
        v = mp.quad(lambda t: g(t) * pa(t), [am, bm])
        acc += v
        if outside:
            rc += v
        else:
            rp += mp.quad(lambda t: g(t) * (1 - pa(t)), [am, bm])
    conf = (pr["d"].cdf(TU) if TU is not None else 1.0) - (pr["d"].cdf(TL) if TL is not None else 0.0)
    return dict(accepted=float(acc), consumer=float(rc), producer=float(rp), conforming=float(conf))


# ----------------------------------------------------------------------------- route B (SciPy, transformed axis)
def risks_sp(pr, TL, TU, AL, AU, u):
    ufun = (lambda x: u) if not callable(u) else u
    d = pr["d"]

    def pa(x):
        uu = ufun(x)
        hi = 1.0 if AU is None else special.ndtr((AU - x) / uu)
        lo = 0.0 if AL is None else special.ndtr((AL - x) / uu)
        return hi - lo

    def pr_rej(x):  # 1 - pa without cancellation for an upper limit only
        uu = ufun(x)
        if AL is None:
            return special.ndtr((x - AU) / uu)
        if AU is None:
            return special.ndtr((AL - x) / uu)
        return special.ndtr((x - AU) / uu) + special.ndtr((AL - x) / uu)

    if pr["kind"] == "lognormal":
        ml, sl = pr["p"]["meanlog"], pr["p"]["sdlog"]
        to_x = math.exp
        dens = lambda z: stats.norm.pdf(z, ml, sl)  # density of ln(eta)
        zlo, zhi = ml - 40 * sl, ml + 40 * sl
        tz = lambda v: None if v is None else (math.log(v) if v > 0 else None)
        centres = []
        for c in (TL, TU, AL, AU):
            if c is not None and c > 0:
                w = ufun(c) / c
                centres += [math.log(max(c + k * ufun(c), 1e-300)) for k in (-40, -20, -10, -6, -4, -2, -1, 0, 1, 2, 4, 6, 10, 20, 40) if c + k * ufun(c) > 0]
        f_acc = lambda z: dens(z) * pa(to_x(z))
        f_rej = lambda z: dens(z) * pr_rej(to_x(z))
        zl, zu = tz(TL), tz(TU)
    else:
        dens = d.pdf
        zlo, zhi = pr["lo"], pr["hi"]
        centres = []
        for c in (TL, TU, AL, AU):
            if c is not None:
                centres += [c + k * ufun(c) for k in (-40, -20, -10, -6, -4, -2, -1, 0, 1, 2, 4, 6, 10, 20, 40)]
        f_acc = lambda z: dens(z) * pa(z)
        f_rej = lambda z: dens(z) * pr_rej(z)
        zl, zu = TL, TU

    def quad(f, a, b):
        if not a < b:
            return 0.0
        pts = sorted({a, b} | {c for c in centres if a < c < b})
        tot = 0.0
        for p, q in zip(pts[:-1], pts[1:]):
            v, _ = integrate.quad(f, p, q, epsabs=0, epsrel=1e-13, limit=500)
            tot += v
        return tot

    a_in = zlo if zl is None else max(zl, zlo)
    b_in = zhi if zu is None else min(zu, zhi)
    rc = 0.0
    if zl is not None:
        rc += quad(f_acc, zlo, a_in)
    if zu is not None:
        rc += quad(f_acc, b_in, zhi)
    acc_in = quad(f_acc, a_in, b_in)
    rp = quad(f_rej, a_in, b_in)
    conf = (d.cdf(TU) if TU is not None else 1.0) - (d.cdf(TL) if TL is not None else 0.0)
    return dict(accepted=acc_in + rc, consumer=rc, producer=rp, conforming=float(conf))


def both(pr, TL, TU, AL, AU, u):
    a = risks_mp(pr, TL, TU, AL, AU, u)
    b = risks_sp(pr, TL, TU, AL, AU, u)
    rel = {k: (abs(a[k] - b[k]) / abs(a[k]) if a[k] != 0 else abs(b[k])) for k in a}
    return dict(mpmath=a, scipy=b, rel_diff=rel)


def root(pr, TU, u, target):
    """Upper acceptance limit A = T_U - 2 r u with R_C(A) = target (one-sided upper tolerance)."""
    f = lambda r: risks_sp(pr, None, TU, None, TU - 2 * r * u, u)["consumer"] - target
    r = optimize.brentq(f, -10, 10, xtol=1e-15, rtol=1e-15, maxiter=500)
    A = TU - 2 * r * u
    chk = risks_mp(pr, None, TU, None, A, u)
    return dict(r=r, acceptance_upper=A, consumer_mpmath_at_root=chk["consumer"],
                rel_to_target=abs(chk["consumer"] - target) / target, producer=chk["producer"],
                accepted=chk["accepted"])


def main():
    out = {}
    g = prior("gamma", mean=1.0, sd=0.5)  # shape 4, scale 0.25
    out["gamma_u0.01_A2"] = both(g, None, 2.0, None, 2.0, 0.01)
    out["gamma_u0.01_target1e-4"] = root(g, 2.0, 0.01, 1e-4)
    out["gamma_u0.01_target1e-5"] = root(g, 2.0, 0.01, 1e-5)
    # limits returned by v0.1.5 for the two further cases, and the correct roots
    out["gamma_u0.012_A_v015"] = both(g, None, 2.0, None, 1.9905916765922227, 0.012)
    out["gamma_u0.012_target1e-4"] = root(g, 2.0, 0.012, 1e-4)
    out["gamma_u0.001_A2"] = both(g, None, 2.0, None, 2.0, 0.001)
    out["gamma_u0.001_target1e-5"] = root(g, 2.0, 0.001, 1e-5)
    for s in (0.434, 1.5, 3.0, 3.5):
        ln = prior("lognormal", meanlog=0.0, sdlog=s)
        out[f"lognormal_s{s}_T1_A1_u0.1"] = both(ln, None, 1.0, None, 1.0, 0.1)
    json.dump(out, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
