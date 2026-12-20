"""EMUE E3.3 (NO2 analyser, dynamic dilution): uncertainties of the straight-line analysis function and of the
validation sample, without the program (NumPy and SciPy only).

The line x = A + B·y is fitted by weighted total least squares with the standard uncertainties of the contents x
and of the responses y (ISO 6143, Formula A.3; the weights are diagonal, as in `e33_wtls.py`, "diag only"). The
estimates A and B are functions of the six input values; their derivatives are taken by central differences of the
refit (the procedure of ISO 6143 A.2), and the covariance matrix of (A, B) follows from the law of propagation with
the covariance matrix of the inputs: with the printed covariances of the contents (E3.3.18 uses them) and without.
The content of the validation sample is x = A + B·y_s with u²(x) = g V g' + B² u²(y_s), g = (1, y_s).

    python3 tools/research/emue/e33_propagation.py [--check]

`--check` compares the results with the reference values recorded in the two library projects
(`emue-e3.3-no2-analyser-dynamic-dilution`, `…-covariances-ignored`) and fails outside their tolerances.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

X = np.array([708.1, 974.1, 1290.1])          # contents of the three mixtures, nmol/mol
Y = np.array([146.6, 213.7, 285.0])           # responses, a.u.
UY = np.array([0.75, 0.67, 1.53])
VX = np.array([[39.5, 1.7, 2.2], [1.7, 37.0, 3.0], [2.2, 3.0, 41.2]])   # covariance matrix of the contents
YS, UYS = 213.33, 0.11                        # validation sample


def fit(x, y):
    """A, B of x = A + B·y; the true responses are parameters of the fit."""
    ux = np.sqrt(np.diag(VX))

    def res(p):
        return np.r_[(x - (p[0] + p[1] * p[2:])) / ux, (y - p[2:]) / UY]
    b1 = (x[-1] - x[0]) / (y[-1] - y[0])
    r = least_squares(res, np.r_[x[0] - b1 * y[0], b1, y], xtol=1e-15, ftol=1e-15, gtol=1e-15)
    return r.x[:2]


def results(v_x):
    z0 = np.r_[X, Y]
    b = fit(X, Y)
    jac = np.empty((2, 6))
    for i in range(6):
        h = 1e-4 * z0[i]
        up, dn = z0.copy(), z0.copy()
        up[i] += h
        dn[i] -= h
        jac[:, i] = (fit(up[:3], up[3:]) - fit(dn[:3], dn[3:])) / (2 * h)
    v_in = np.zeros((6, 6))
    v_in[:3, :3] = v_x
    v_in[3:, 3:] = np.diag(UY ** 2)
    v = jac @ v_in @ jac.T
    g = np.array([1.0, YS])
    xs = b[0] + b[1] * YS
    us = float(np.sqrt(g @ v @ g + (b[1] * UYS) ** 2))
    return {"b0": b[0], "b1": b[1], "u(b0)": float(np.sqrt(v[0, 0])), "u(b1)": float(np.sqrt(v[1, 1])),
            "u(b0, b1)": float(v[0, 1]), "x": float(xs), "u": us}


CASES = {"emue-e3.3-no2-analyser-dynamic-dilution": VX,
         "emue-e3.3-no2-analyser-dynamic-dilution-covariances-ignored": np.diag(np.diag(VX))}
bad = 0
for stem, v_x in CASES.items():
    r = results(v_x)
    print(stem)
    print("  " + ", ".join(f"{k} = {v:.10g}" for k, v in r.items()))
    if "--check" in sys.argv:
        e = json.loads(Path(f"library/chemistry/{stem}.json").read_text(encoding="utf-8"))["expected"]["calibration"]
        pairs = [("b0", e["params"][0]), ("b1", e["params"][1]), ("x", e["samples"]["validation"]["x"]),
                 ("u", e["samples"]["validation"]["u"])]
        if "u_params" in e:
            pairs += [("u(b0)", e["u_params"][0]), ("u(b1)", e["u_params"][1])]
        if "cov_params" in e:
            pairs += [("u(b0, b1)", e["cov_params"][0])]
        for k, t in pairs:
            ok = abs(r[k] - t["value"]) <= t["tolerance"]
            bad += not ok
            print(f"    {k}: recorded {t['value']} ± {t['tolerance']}, here {r[k]:.10g}: {'ok' if ok else 'OUTSIDE'}")
sys.exit(1 if bad else 0)
