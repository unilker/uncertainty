#!/usr/bin/env python3
"""EURAMET cg-18 v4.0, H3.4/A and H3.4/B: the slope a₁ of the error function and its uncertainty (finding F98).

    python3 tools/research/cg18/h34_error_function.py [--check]

The guide approximates the errors of the weighbridge by the line E = a₁·I through zero, fitted with the weights
p_j = 1/u²(E_j) (C2.2-18b): a₁ = Σ p_j I_j E_j / Σ p_j I_j², u²(a₁) = 1/Σ p_j I_j². The data are the indications
I_j, the errors E_j and the uncertainties of H3.3: u(I_j) and the parts of the reference load, u(m_ref) and
u(L_sub), all printed to 0.01 kg. The script gives

* a₁ and u(a₁) from the printed values;
* the range of both when every printed uncertainty is varied by half a unit of its last digit (the errors E_j,
  differences of whole indications and loads, are taken as printed) — the 2⁶ combinations in which all the
  uncertainties of a point are raised or lowered together, which bound u(E_j);
* a₁ and u(a₁) for other readings of the fit: the load instead of the indication, weights from u(I_j) alone or
  from the reference load alone, weights 1/u(E_j), equal weights.

With `--check` the script fails unless the printed values of the guide lie outside the ranges and no other
reading reproduces them to the printed digits. It uses the standard library only and does not call the program.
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
HALF = 0.005  # half a unit of the last printed digit of the uncertainties, kg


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
    if "--check" in sys.argv and bad:
        sys.exit("the result differs from the record of F98")


if __name__ == "__main__":
    main()
