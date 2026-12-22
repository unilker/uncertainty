#!/usr/bin/env python3
"""EURAMET cg-18 v4.0, H3.4/A and H3.4/B: the slope a₁ of the error function and its uncertainty (finding F98).

    python3 tools/research/cg18/h34_error_function.py [--check]

The guide approximates the errors of the weighbridge by the line E = a₁·I through zero, fitted with the weights
p_j = 1/u²(E_j): a₁ = Σ p_j I_j E_j / Σ p_j I_j² (C2.2-16a), u²(a₁) = 1/Σ p_j I_j² (C2.2-16c). Appendix C numbers
the weights (C2.2-18a); the examples H1.4 to H3.4 refer to them as (C2.2-18b), which in Appendix C is the standard
deviation of the fit, used only when the chi-squared condition (C2.2-2a) is not met; the examples state that it
was met by the first regression. The data are the indications I_j, the errors E_j and the uncertainties of H3.3:
u(I_j) and the parts of the reference load, u(m_ref) and u(L_sub), all printed to 0.01 kg. The script gives

* a₁ and u(a₁) from the printed values;
* the range of both when every printed uncertainty is varied by half a unit of its last digit (the errors E_j,
  differences of whole indications and loads, are taken as printed) — the 2⁶ combinations in which all the
  uncertainties of a point are raised or lowered together, which bound u(E_j);
* a₁ and u(a₁) for other readings of the fit: the load instead of the indication, weights from u(I_j) alone or
  from the reference load alone, weights 1/u(E_j), equal weights, and the second regression of C2.2.2.2 with the
  weights 1/(u²(E_j) + std_fit²) (C2.2-18c);
* for each of the ten terms of the budget of H3.3, the factor on its variance with which u(a₁) would be the
  printed value, in both examples. The printed value is taken as the interval that its last digit allows, and so
  is the u²(a₁) that the guide prints in the formula of u²(E_appr) (1.316 × 10⁻⁷ and 2.204 × 10⁻⁸). For one term
  only, creep and hysteresis (7.4.4-7), the two examples have a factor in common, about 0.37: with a term of 0.61
  times the printed size the printed u(a₁) of both examples follows at every printed digit. a₁ is then 9.378
  (printed 9.379) and 4.286 (printed 4.280) × 10⁻⁴. The guide does not say with which budget the fit was made.

With `--check` the script fails unless the printed values of the guide lie outside the ranges, no other reading
reproduces them to the printed digits and creep and hysteresis is the only term with a common factor. It uses the
standard library only and does not call the program.
"""
import itertools
import math
import sys

# indication I_j, error E_j, parts of the uncertainty of the reference load, u(I_j); all in kg (H3.1 to H3.3)
POINTS = {
    "H3.4/A": [(5002.0, 2.0, (0.22,), 7.08), (10010.0, 10.0, (0.44,), 7.97), (15015.0, 15.0, (0.22, 11.28), 9.27),
               (20018.0, 18.0, (0.44, 11.28), 10.82), (25035.0, 25.0, (0.22, 19.02), 12.54),
               (30040.0, 30.0, (0.44, 19.02), 14.38)],
    "H3.4/B": [(5002.0, 2.0, (0.21,), 3.08), (10005.0, 5.0, (0.42,), 3.37), (15007.0, 7.0, (0.21, 4.78), 3.81),
               (20008.0, 8.0, (0.42, 4.78), 4.34), (25020.0, 10.0, (0.21, 7.80), 4.95),
               (30022.0, 12.0, (0.42, 7.80), 5.61)],
}
PRINTED = {"H3.4/A": (9.379e-4, 3.627e-4), "H3.4/B": (4.280e-4, 1.485e-4)}  # a₁, u(a₁)
PRINTED_U2 = {"H3.4/A": 1.316e-7, "H3.4/B": 2.204e-8}  # u²(a₁) as printed in the formula of u²(E_appr) (C2.2-16d)
HALF = 0.005  # half a unit of the last printed digit of the uncertainties, kg

# The budget of H3.3 for the six points of the certificate, term by term as printed, in kg.
TERMS = ("repeatability", "resolution at zero", "resolution at load", "eccentricity", "creep and hysteresis",
         "standard weights u(m_c)", "drift of the standard weights", "buoyancy of the standard weights",
         "substitution loads", "buoyancy of the substitution loads")
BUDGET = {
    "H3.4/A": [(6.74, 0.29, 0.29, 2.08, 0.38, 0.14, 0.14, 0.08, 0.00, 0.00),
               (6.74, 0.29, 0.29, 4.16, 0.77, 0.29, 0.29, 0.16, 0.00, 0.00),
               (6.74, 0.29, 0.29, 6.24, 1.16, 0.14, 0.14, 0.08, 11.28, 0.16),
               (6.74, 0.29, 0.29, 8.32, 1.54, 0.29, 0.29, 0.16, 11.28, 0.16),
               (6.74, 0.29, 0.29, 10.40, 1.93, 0.14, 0.14, 0.08, 19.02, 0.32),
               (6.74, 0.29, 0.29, 12.48, 2.31, 0.29, 0.29, 0.16, 19.02, 0.32)],
    "H3.4/B": [(2.94, 0.29, 0.29, 0.69, 0.39, 0.14, 0.14, 0.04, 0.00, 0.00),
               (2.94, 0.29, 0.29, 1.39, 0.77, 0.29, 0.29, 0.07, 0.00, 0.00),
               (2.94, 0.29, 0.29, 2.08, 1.16, 0.14, 0.14, 0.04, 4.78, 0.07),
               (2.94, 0.29, 0.29, 2.77, 1.54, 0.29, 0.29, 0.07, 4.78, 0.07),
               (2.94, 0.29, 0.29, 3.47, 1.93, 0.14, 0.14, 0.04, 7.80, 0.14),
               (2.94, 0.29, 0.29, 4.16, 2.31, 0.29, 0.29, 0.07, 7.80, 0.14)],
}


def fit(points, weight, shift=None, load=False):
    s_xx = s_xe = 0.0
    for j, (ind, err, ref, u_ind) in enumerate(points):
        d = 0.0 if shift is None else shift[j] * HALF
        x = ind - err if load else ind
        p = weight(u_ind + d, [r + d for r in ref])
        s_xx += p * x * x
        s_xe += p * x * err
    return s_xe / s_xx, 1 / math.sqrt(s_xx)


def by_u_e(u_ind, ref):
    return 1 / (u_ind ** 2 + sum(r * r for r in ref))


def second_regression(points):
    """C2.2.2.2: the regression repeated with the weights 1/(u²(E_j) + std_fit²) (C2.2-18b, C2.2-18c)."""
    a, _ = fit(points, by_u_e)
    std2 = sum((a * ind - err) ** 2 for ind, err, _, _ in points) / (len(points) - 1)
    return fit(points, lambda u_ind, ref: 1 / (u_ind ** 2 + sum(r * r for r in ref) + std2))


def from_terms(case, term=None, factor=1.0):
    """a₁ and u(a₁) from the terms of the budget, the variance of one term multiplied by a factor."""
    s_xx = s_xe = 0.0
    for (ind, err, _, _), row in zip(POINTS[case], BUDGET[case]):
        p = 1 / sum((factor if k == term else 1.0) * v * v for k, v in enumerate(row))
        s_xx += p * ind * ind
        s_xe += p * ind * err
    return s_xe / s_xx, 1 / math.sqrt(s_xx)


def printed_interval(case):
    """The interval of u(a₁) that the printed u(a₁) and the printed u²(a₁) allow together."""
    u, u2 = PRINTED[case][1], PRINTED_U2[case]
    step = 0.5e-3 * 10 ** math.floor(math.log10(u2))  # half a unit of the fourth digit of u²
    return max(u - 0.5e-7, math.sqrt(u2 - step)), min(u + 0.5e-7, math.sqrt(u2 + step))


def factor_interval(case, term):
    """The factors on the variance of a term, between 0 and 50, with which u(a₁) lies in the printed interval."""
    lo_u, hi_u = printed_interval(case)
    u_at = lambda f: from_terms(case, term, f)[1]  # grows with the factor
    if u_at(0.0) > hi_u or u_at(50.0) < lo_u:
        return None

    def solve(target):
        lo, hi = 0.0, 50.0
        for _ in range(200):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if u_at(mid) < target else (lo, mid)
        return lo
    return solve(max(lo_u, u_at(0.0))), solve(min(hi_u, u_at(50.0)))


READINGS = [
    ("weights 1/u²(E_j), abscissa the load", by_u_e, True),
    ("weights 1/u²(I_j)", lambda u_ind, ref: 1 / u_ind ** 2, False),
    ("weights from the reference load alone", lambda u_ind, ref: 1 / sum(r * r for r in ref), False),
    ("weights 1/u(E_j)", lambda u_ind, ref: math.sqrt(by_u_e(u_ind, ref)), False),
    ("equal weights", lambda u_ind, ref: 1.0, False),
]


def digits(x):
    return f"{x * 1e4:.3f}"


def main():
    bad = 0
    for case, points in POINTS.items():
        a, u = fit(points, by_u_e)
        runs = [fit(points, by_u_e, s) for s in itertools.product((-1, 1), repeat=len(points))]
        lo_a, hi_a = min(r[0] for r in runs), max(r[0] for r in runs)
        lo_u, hi_u = min(r[1] for r in runs), max(r[1] for r in runs)
        p_a, p_u = PRINTED[case]
        # a printed value x stands for the interval x ± half a unit of its last digit (0.0005 × 10⁻⁴)
        out_a = p_a + 0.5e-7 < lo_a or p_a - 0.5e-7 > hi_a
        out_u = p_u + 0.5e-7 < lo_u or p_u - 0.5e-7 > hi_u
        print(f"{case}, in units of 10⁻⁴:")
        print(f"  a₁    = {a * 1e4:.4f}, range {lo_a * 1e4:.4f} to {hi_a * 1e4:.4f}; printed {digits(p_a)}: "
              f"{'outside' if out_a else 'inside'}")
        print(f"  u(a₁) = {u * 1e4:.4f}, range {lo_u * 1e4:.4f} to {hi_u * 1e4:.4f}; printed {digits(p_u)}: "
              f"{'outside' if out_u else 'inside'}")
        bad += (not out_a) + (not out_u)
        for name, weight, load in READINGS:
            a2, u2 = fit(points, weight, load=load)
            same = digits(a2) == digits(p_a) and digits(u2) == digits(p_u)
            print(f"  {name}: a₁ = {a2 * 1e4:.4f}, u(a₁) = {u2 * 1e4:.4f}{'  = printed' if same else ''}")
            bad += same
        a2, u2 = second_regression(points)
        same = digits(a2) == digits(p_a) and digits(u2) == digits(p_u)
        print(f"  second regression (C2.2-18c): a₁ = {a2 * 1e4:.4f}, u(a₁) = {u2 * 1e4:.4f}{'  = printed' if same else ''}")
        bad += same
    print("factor on the variance of one term of the budget with which u(a₁) is the printed value:")
    common = []
    for k, name in enumerate(TERMS):
        iv = {case: factor_interval(case, k) for case in POINTS}
        text = ", ".join(f"{case} " + ("none" if v is None else f"{v[0]:.3f} to {v[1]:.3f}") for case, v in iv.items())
        both = None not in iv.values() and max(v[0] for v in iv.values()) <= min(v[1] for v in iv.values())
        if both:
            common.append((name, max(v[0] for v in iv.values()), min(v[1] for v in iv.values())))
        print(f"  {name}: {text}{'  common to both' if both else ''}")
    for name, lo, hi in common:
        mid = (lo + hi) / 2
        print(f"with the variance of {name} multiplied by {mid:.3f} (the term by {math.sqrt(mid):.2f}): "
              + "; ".join(f"{case} a₁ = {from_terms(case, TERMS.index(name), mid)[0] * 1e4:.4f}, "
                          f"u(a₁) = {from_terms(case, TERMS.index(name), mid)[1] * 1e4:.4f}" for case in POINTS))
    bad += [c[0] for c in common] != ["creep and hysteresis"] or not 0.36 < common[0][1] <= common[0][2] < 0.38
    if "--check" in sys.argv and bad:
        sys.exit("the result differs from the record of F98")


if __name__ == "__main__":
    main()
