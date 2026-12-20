#!/usr/bin/env python3
"""Further independent reference values (same two routes as global_risks_reference.py; no KAPSAM code).

Usage (from this directory): python3 global_risks_reference_more.py > reference_more.json
"""
import json
import sys
import warnings

from scipy import optimize

from global_risks_reference import both, prior, risks_mp, risks_sp

warnings.simplefilter("always")


def root2(pr, TL, TU, u, target):
    """Guard band w = 2 r u on every limit with R_C = target."""
    acc = lambda r: (None if TL is None else TL + 2 * r * u, None if TU is None else TU - 2 * r * u)
    f = lambda r: risks_sp(pr, TL, TU, *acc(r), u)["consumer"] - target
    r = optimize.brentq(f, -10, 10, xtol=1e-15, rtol=1e-15, maxiter=500)
    al, au = acc(r)
    chk = risks_mp(pr, TL, TU, al, au, u)
    return dict(r=r, acceptance_lower=al, acceptance_upper=au, consumer_mpmath_at_root=chk["consumer"],
                rel_to_target=abs(chk["consumer"] - target) / target, producer=chk["producer"], accepted=chk["accepted"])


def main():
    out = {}
    n = prior("normal", mean=0.0, sd=1.0)
    out["normal_two_sided_u0.005"] = both(n, -2.5, 2.5, -2.5, 2.5, 0.005)
    out["normal_two_sided_u0.005_target1e-5"] = root2(n, -2.5, 2.5, 0.005, 1e-5)
    n10 = prior("normal", mean=10.0, sd=1.0)
    out["normal_lower_only_u0.01"] = both(n10, 8.0, None, 8.0, None, 0.01)
    out["normal_lower_only_u0.01_target1e-4"] = root2(n10, 8.0, None, 0.01, 1e-4)
    g1 = prior("gamma", mean=1.0, sd=1.0)
    out["gamma_shape1_u0.1"] = both(g1, None, 2.0, None, 2.0, 0.1)
    gn = prior("gamma", mean=100.0, sd=0.01)
    out["gamma_narrow_prior"] = both(gn, None, 100.02, None, 100.02, 0.005)
    try:
        gq = prior("gamma", mean=1.0, sd=2.0)
        out["gamma_shape0.25_u0.1"] = both(gq, None, 2.0, None, 2.0, 0.1)
    except Exception as e:  # noqa: BLE001
        out["gamma_shape0.25_u0.1"] = dict(error=repr(e))
    json.dump(out, sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
