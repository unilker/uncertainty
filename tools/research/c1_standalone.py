"""Standalone recomputation of the fourteen settled c1 findings (supplement S8 of the article).

    python3 tools/research/c1_standalone.py [--tsv OUT.tsv]

Every finding is recomputed here from the data printed in the document, with NumPy only. The script does not call
KAPSAM, does not read its library and shares no code with it: the derivatives are numerical (complex step), the
errors-in-variables fit of F42, the weighted line of F98 and the analysis of variance of F101 are written out
below. It prints, for each
finding, the printed value, the value that follows from the document's own data and the size of the difference on
two bases:

  dy/U  the change of the reported value, divided by the expanded uncertainty printed in the document (where the
        document prints a standard uncertainty only, U = 2u; stated in the column "basis");
  dU/U  the change of the reported (expanded or standard) uncertainty, divided by the printed one.

Both are absolute values, computed from the unrounded values wherever the document prints enough digits; the
column "rounded_basis" gives the same indicator from the values rounded to the digits the document prints. The
script counts the findings above 0.1 on either basis. The assertions fix the numbers quoted in the article; a
failed assertion means that the article and this script disagree.
"""
import itertools
import math
import sys

import numpy as np

SQ3, SQ6 = math.sqrt(3), math.sqrt(6)


def rss(values):
    return math.sqrt(sum(v * v for v in values))


def close(a, b, tol):
    assert abs(a - b) <= tol, (a, b, tol)


# --------------------------------------------------------------------------------------------------------------
def f21():
    """EA-4/02 M:2022, S13: diameter of a 90 mm ring gauge."""
    d_s = 40.0007                                      # mm, setting ring
    obs = [49.99935, 49.99911, 49.99972, 49.99954, 49.99996]  # mm, the five observations of the example
    dl = sum(obs) / len(obs)                           # 49.999 536 mm; the budget S13.10 enters 49.999 55
    u2_dc = 0.020 ** 2 / 3                             # mm², coaxiality within ±20 µm, rectangular
    dl_p = 2 * (1 / 90 - 1 / 40) * u2_dc               # mm, Eq. (S13.4): −0.0037 µm; the budget enters +0.000 004 mm
    d_x = d_s + dl + dl_p
    printed_sum = 40.0007 + 49.99955 + 0.000004        # 90.000 254 mm, reported as 90.000 3 mm
    close(dl, 49.999536, 5e-7)
    close(dl_p * 1e3, -0.003704, 5e-6)
    close(d_x, 90.000232, 5e-7)
    U = 0.0009
    return dict(F="F21", document="EA-4/02 S13", quantity="d_X / mm", printed="90.0003 (sum 90.000 254)",
                recomputed=f"{d_x:.6f}", dy_over_U=(printed_sum - d_x) / U, dU_over_U=None,
                basis="unrounded sum of the budget against the data; U = 0.9 µm as printed",
                rounded=f"0.11 (90.0003 − 90.0002 at the printed digits)")


def f28():
    """NIST TN 1900, Example E4: airspeed from a Pitot tube."""
    delta, p, t, r_s = 1993.0, 101400.0, 292.8, 287.058      # Pa, Pa, K, J/(kg K)
    v = math.sqrt(2 * delta * r_s * t / p)
    close(v, 57.48, 0.005)
    close(v / math.sqrt(2), 40.64, 0.005)              # the printed value is the stated equation without the factor 2
    u_rel = 0.5 * rss([0.0125 / 1.993, 1.05 / 101.4, 0.055 / 292.8])
    close(u_rel * v, 0.348, 0.0005)
    close(u_rel * v / math.sqrt(2), 0.25, 0.005)
    U = 2 * 0.25                                       # the document prints u(v) = 0.25 m/s and 95 % intervals ±0.49
    return dict(F="F28", document="NIST TN 1900 E4", quantity="v / (m/s)", printed="40.64",
                recomputed=f"{v:.2f}", dy_over_U=(v - 40.64) / U, dU_over_U=None,
                basis="U = 2 × printed u(v) = 0.50 m/s", rounded="34")


def f29():
    """NIST TN 1900, Example E3: viscosity from a falling-ball viscometer, μ_M = μ_C (ρ_B − ρ_M)/(ρ_B − ρ_C) t_M/t_C."""
    x = [4.63, 2217.0, 1180.0, 810.0, 61.0, 36.6]      # μ_C / (mPa s); ρ_B, ρ_M, ρ_C / (kg/m³); t_M, t_C / s
    u = [0.01 * 4.63, 0.5, 0.5, 0.5, 0.10 * 61.0, 0.15 * 36.6]

    def model(v):
        return v[0] * (v[1] - v[2]) / (v[1] - v[3]) * v[4] / v[5]

    def deriv(i):                                      # complex step
        v = [complex(a) for a in x]
        v[i] += 1e-30j
        return model(v).imag / 1e-30

    y = model(x)
    c = [deriv(i) for i in range(6)]
    u1 = rss([ci * ui for ci, ui in zip(c, u)])        # GUM Eq. (10), independent inputs
    share = [100 * (ci * ui / u1) ** 2 for ci, ui in zip(c, u)]
    rng = np.random.default_rng(3)
    sd_mc = float(model([rng.normal(a, b, 2_000_000) for a, b in zip(x, u)]).std(ddof=1))
    close(y, 5.69, 0.005)
    close(u1, 1.027, 0.0005)
    for got, want in zip((share[0], share[4], share[5]), (0.31, 31.0, 69.0)):   # the shares printed by the NUM
        close(got, want, 0.5)
    close(sd_mc, 1.116, 0.004)                         # the document's Monte Carlo result: u = 1.11 mPa s
    assert round(u1, 2) == 1.03
    return dict(F="F29", document="NIST TN 1900 E3", quantity="u(μ_M) attributed to the conventional formula / (mPa s)",
                printed="1.11", recomputed=f"{u1:.3f} (first order; Monte Carlo, 2e6 trials: {sd_mc:.2f})",
                dy_over_U=None, dU_over_U=(1.11 - u1) / 1.11,
                basis="standard uncertainties; 1.11 is given as the result of GUM Eq. (13), the adopted result is "
                      "the Monte Carlo one",
                rounded="0.072 (1.11 − 1.03 at the printed digits)")


def f75():
    """EURAMET cg-18 v4.0, H2.4/A: multi-interval instrument, U(W) "simplified to first order" (7.5.2-3f)."""
    beta2, a1 = 4.589e-8, 1.717e-4                     # β² and |a₁| of the example
    alpha2 = {2: 9.917, 3: 16.167}                     # g², intervals 2 and 3
    limits = {2: (12000.0, 30000.0), 3: (30000.0, 60000.0)}   # g
    printed = {2: (10.190, 3.434e-4, 5.151e-4), 3: (20.311, 3.923e-4, 5.641e-4)}   # intercept / g, slopes of U and U_gl
    out = {}
    for i in (2, 3):
        lo, hi = limits[i]
        u_lo, u_hi = (2 * math.sqrt(alpha2[i] + beta2 * r * r) for r in (lo, hi))
        slope = (u_hi - u_lo) / (hi - lo)
        close(slope, printed[i][1], 2e-7)              # the printed slopes of U(W) are reproduced
        close(slope + a1, printed[i][2], 2e-7)         # and those of U_gl(W)
        close(u_lo + a1 * lo, printed[i][0], 2e-3)     # the printed intercept is that of U_gl(W)
        out[i] = u_lo
    close(out[2], 8.130, 0.0005)
    close(out[3], 15.162, 0.0005)
    ratio = max((printed[i][0] - out[i]) / printed[i][0] for i in (2, 3))
    return dict(F="F75", document="EURAMET cg-18 H2.4/A",
                quantity="intercepts of the first-order U(W), intervals 2 and 3 / g", printed="10.190; 20.311",
                recomputed=f"{out[2]:.3f}; {out[3]:.3f}", dy_over_U=None, dU_over_U=ratio,
                basis="U(W) at the lower limit of the interval; the larger of the two (interval 3; interval 2: 0.20)",
                rounded="0.25")


def f39():
    """ISO 21748:2017, C.3: aerobic plate count, flour."""
    s_R, s_r, s_lab, u_prep = 5.8, 5.3, 5.0, 3.0       # % of log10(count), Tables C.3 and C.4
    s_L = math.sqrt(s_R ** 2 - s_r ** 2)               # 2.36 %, printed 2.4
    u = rss([s_L, s_lab, u_prep])                      # 6.29 %
    u_rounded = rss([2.4, 5.0, 3.0])                   # 6.31 % with the table's rounded s_L
    close(u, 6.289, 0.0005)
    close(u_rounded, 6.306, 0.0005)
    assert round(2 * u, 1) == 12.6 and round(2 * u_rounded, 1) == 12.6
    return dict(F="F39", document="ISO 21748 C.3", quantity="U(flour) / %", printed="12.8",
                recomputed=f"{2 * u:.2f} ({2 * u_rounded:.2f} with the rounded s_L)", dy_over_U=None,
                dU_over_U=(12.8 - 2 * u_rounded) / 12.8, basis="12.8 % against 12.61 %", rounded="0.016")


def eiv_fit(x, ux, y, uy, g, dg_db, dg_dy, b_start, b_scale):
    """Least squares with uncertainties in both variables (ISO 6143:2025, Annex A): minimises
    S = Σ((g(b, ŷ_i) − x_i)/u(x_i))² + Σ((ŷ_i − y_i)/u(y_i))² over the parameters b and the ŷ_i (Levenberg–Marquardt).

    Returns θ = (b, ŷ), S and two covariance matrices of θ: the Gauss–Newton one, (JᵀJ)⁻¹, and the one that keeps the
    second derivatives of the residuals, A⁻¹ JᵀJ A⁻¹ with A = ½∇²S. The second is the propagation of the uncertainties
    of the data through the fit (the derivative of the fitted parameters with respect to each datum, A.2): the fitted θ
    satisfies Jᵀr = 0, the Jacobian J does not depend on the data, and so dθ/d(datum) = A⁻¹Jᵀ/u(datum). A is obtained by
    central differences of the analytic gradient Jᵀr."""
    n, m = len(x), len(b_start)

    def residuals(theta):
        b, yh = theta[:m], theta[m:]
        return np.concatenate([(g(b, yh) - x) / ux, (yh - y) / uy])

    def jacobian(theta):
        b, yh = theta[:m], theta[m:]
        jac = np.zeros((2 * n, m + n))
        jac[:n, :m] = (dg_db(b, yh) / ux).T
        jac[:n, m:] = np.diag(dg_dy(b, yh) / ux)
        jac[n:, m:] = np.diag(1 / uy)
        return jac

    theta = np.concatenate([b_start, y])
    scale = np.concatenate([b_scale, np.full(n, 1.0)])   # the parameters differ by orders of magnitude: scaled
    lam = 1e-3
    s = float(residuals(theta) @ residuals(theta))
    while lam < 1e10:                                  # Levenberg–Marquardt; ends when no step improves S
        r, jac = residuals(theta), jacobian(theta) * scale
        a, grad = jac.T @ jac, jac.T @ r
        step = np.linalg.solve(a + lam * np.diag(np.diag(a)), -grad) * scale
        with np.errstate(over="ignore", invalid="ignore"):                  # a rejected trial step may overflow
            s_new = float(residuals(theta + step) @ residuals(theta + step))
        if s_new < s:
            theta, s, lam = theta + step, s_new, lam / 3
        else:
            lam *= 5
    jac = jacobian(theta)
    outer = np.outer(scale, scale)
    jtj = jac.T @ jac
    cov_gn = np.linalg.inv(jtj * outer) * outer
    hess = np.zeros((m + n, m + n))
    for j in range(m + n):
        h = 1e-5 * max(abs(theta[j]), scale[j])
        d = np.zeros(m + n)
        d[j] = h
        hess[:, j] = (jacobian(theta + d).T @ residuals(theta + d) - jacobian(theta - d).T @ residuals(theta - d)) / (2 * h)
    a_inv = np.linalg.inv((hess + hess.T) / 2 * outer) * outer
    return theta, s, cov_gn, a_inv @ jtj @ a_inv


def f42():
    """ISO 6143:2025, Example 3 (B.2.4): exponential analysis function x = b0 + b1 exp(b2 y); as a control, the power
    function x = b0 + b1 y^(1 + b2) of the same example, whose u(x) in Table B.12 is reproduced."""
    x = np.array([1.0006, 1.0010, 1.9995, 3.0018, 3.9982, 4.0043, 4.9981, 5.9961, 7.9974, 7.9995, 9.9980, 10.006])
    ux = np.array([0.00134, 0.0011, 0.0032, 0.0034, 0.0058, 0.0058, 0.0058, 0.0078, 0.0084, 0.0100, 0.0120, 0.0104])
    y = np.array([963.7988, 966.2585, 1912.5692, 2846.9306, 3754.9386, 3764.5905, 4647.1511, 5529.9991, 7246.0082,
                  7240.4767, 8884.6955, 8902.6916])
    uy = np.array([14, 12.5, 16.8, 11.6, 10.8, 12.1, 14.4, 12.1, 11.9, 10.7, 10.1, 14.1])
    ys, u_ys = 4950.6, 11.0                            # the mixture of Table B.12

    def u_of_x(grad_b, slope, cov_b):                  # Formula (15)
        return math.sqrt((slope * u_ys) ** 2 + grad_b @ cov_b @ grad_b)

    # --- exponential function (the finding)
    def g(b, yy):
        return b[0] + b[1] * np.exp(b[2] * yy)

    def dg_db(b, yy):
        e = np.exp(b[2] * yy)
        return np.array([np.ones_like(yy), e, b[1] * yy * e])

    def dg_dy(b, yy):
        return b[1] * b[2] * np.exp(b[2] * yy)

    # start: quadratic polynomial a0 + a1 y + a2 y², matched to the expansion of the exponential
    a2, a1, a0 = np.polyfit(y, x, 2)
    b2 = 2 * a2 / a1
    b1 = a1 / b2
    theta, s, cov, cov_full = eiv_fit(x, ux, y, uy, g, dg_db, dg_dy, [a0 - b1, b1, b2], [1.0, 1.0, 1e-6])
    b = theta[:3]
    close(b[0], -47.963, 0.1), close(b[1], 47.969, 0.1), close(b[2], 2.1283e-5, 5e-8)   # parameters as printed
    close(s, 0.6572, 0.002)                            # S_res as printed
    u_b = np.sqrt(np.diag(cov[:3, :3]))
    close(u_b[0], 3.18, 0.02), close(u_b[1], 3.17, 0.02), close(u_b[2], 1.274e-6, 1e-8)
    xs = float(g(b, ys))
    grad_b, slope = dg_db(b, np.array(ys)), float(dg_dy(b, ys))
    u_x = u_of_x(grad_b, slope, cov[:3, :3])           # Gauss–Newton covariance
    u_x_full = u_of_x(grad_b, slope, cov_full[:3, :3])  # with the second derivatives (Annex A.2)
    close(xs, 5.3357, 0.0006)
    close(u_x, 0.014246, 0.00005)
    close(u_x_full, 0.0142455, 5e-7)                   # the two covariances agree to six decimals here

    # --- power function (control: Table B.12 prints 5.3456 and 0.014169)
    def gp(b, yy):
        return b[0] + b[1] * yy ** (1 + b[2])

    def dgp_db(b, yy):
        pw = yy ** (1 + b[2])
        return np.array([np.ones_like(yy), pw, b[1] * pw * np.log(yy)])

    def dgp_dy(b, yy):
        return b[1] * (1 + b[2]) * yy ** b[2]

    slope_log, icpt_log = np.polyfit(np.log(y), np.log(x), 1)               # start: x ≈ b1 y^(1 + b2)
    with np.errstate(invalid="ignore"):                                     # a rejected trial step may give ŷ < 0
        tp, sp, cov_p, cov_p_full = eiv_fit(x, ux, y, uy, gp, dgp_db, dgp_dy,
                                            [0.0, math.exp(icpt_log), slope_log - 1], [0.1, 1e-4, 0.01])
    bp = tp[:3]
    close(bp[0], 0.1213, 0.0003), close(bp[1], 5.1211e-4, 2e-7), close(bp[2], 0.08499, 0.0002)   # as printed
    xp = float(gp(bp, ys))
    grad_p, slope_p = dgp_db(bp, np.array(ys)), float(dgp_dy(bp, ys))
    u_p_gn = u_of_x(grad_p, slope_p, cov_p[:3, :3])
    u_p = u_of_x(grad_p, slope_p, cov_p_full[:3, :3])
    close(xp, 5.3456, 0.0006)
    close(u_p, 0.014171, 5e-7)                         # printed 0.014169: reproduced to 0.015 %
    close(u_p_gn, 0.014181, 5e-7)                      # the Gauss–Newton approximation differs in the fifth digit
    return dict(F="F42", document="ISO 6143:2025 Example 3", quantity="u(x) / (µmol/mol)", printed="0.013280",
                recomputed=f"{u_x:.6f}", dy_over_U=None, dU_over_U=(u_x - 0.013280) / 0.013280,
                basis="standard uncertainties, six printed digits (the printed value is 6.8 % below the recomputed)",
                rounded="0.073",
                extra=f"u(b) = {u_b[0]:.3f}, {u_b[1]:.3f}, {u_b[2]:.3e} (printed 8.1404e-2, 7.3965e-2, 3.7068e-11); "
                      f"with the second derivatives of the residuals u(x) = {u_x_full:.7f}; power function of the "
                      f"same example: x = {xp:.4f}, u(x) = {u_p:.6f} (printed 5.3456 and 0.014169; Gauss–Newton "
                      f"{u_p_gn:.6f})")


def f56():
    """UKAS M3003 ed. 6, K.5: weighing machine at 200 g; u_c and U are those of the budget of Edition 3."""
    limits = [0.1 / 2, 0.1 / SQ3, 0.05 / SQ3, 0.05 / SQ3, 0.2 / SQ3, 0.05]   # certificate (k = 2), drift, rounding
    #                                                   at zero, rounding at load, buoyancy, repeatability; mg
    column = [0.05, 0.058, 0.029, 0.029, 0.115, 0.05]  # the u_i column as printed in K.5.9
    u_c, u_col = rss(limits), rss(column)
    close(u_c, 0.15275, 0.00001)
    close(u_col, 0.15255, 0.00001)
    assert round(2 * u_c, 2) == 0.31 and round(2 * u_col, 2) == 0.31
    # Edition 3 (2012) has ±0.005 mg for the rounding at zero (u_i 0.003 mg) and prints u_c = 0.150 mg, U = 0.300 mg,
    # which follow from that budget. Edition 4 (2019) changed the limit to ±0.05 mg (u_i 0.029 mg) and kept both.
    u_ed3 = rss([0.1 / 2, 0.1 / SQ3, 0.005 / SQ3, 0.05 / SQ3, 0.2 / SQ3, 0.05])
    close(u_ed3, 0.1500, 0.00005)
    assert round(rss([0.05, 0.058, 0.003, 0.029, 0.115, 0.05]), 3) == 0.150   # the u_i column of Edition 3
    return dict(F="F56", document="UKAS M3003 K.5", quantity="U / mg", printed="0.30 (u_c 0.150)",
                recomputed=f"{2 * u_c:.4f} (u_c {u_c:.4f}; {u_col:.4f} from the rounded u_i column)", dy_over_U=None,
                dU_over_U=(2 * u_c - 0.300) / 0.300, basis="0.3055 mg against the printed 0.300 mg",
                rounded="0.033 (0.31 − 0.30 at the printed digits)")


def f57():
    """UKAS M3003, K.3: 30 dB attenuator, mismatch by formula E5 of E.9.5; the coefficient list of K.3.6 by edition.

    The budget (mismatch 0.022 dB), U = 0.0491 dB and the reported ±0.049 dB are the same in Editions 3 (2012),
    4 (2019), 5 (2022) and 6 (2024). The list of K.3.6 is not: Editions 3 and 4 print s11b = 0.09 and s21b = 0.031,
    Editions 5 and 6 print s11b = 0.05 and s21b = 0.31. The budget value follows from the earlier list only.
    """
    def e5(s11b, s21b, gam_g=0.03, gam_l=0.03, s11a=0.05, s22a=0.05, s22b=0.01, s21a=1.0):
        m_g = gam_g ** 2 * (s11a ** 2 + s11b ** 2)
        m_l = gam_l ** 2 * (s22a ** 2 + s22b ** 2)
        m_gl = gam_g ** 2 * gam_l ** 2 * (s21a ** 4 + s21b ** 4)
        return 8.686 / math.sqrt(2) * math.sqrt(m_g + m_l + m_gl)             # dB

    m_now = e5(0.05, 0.31)                             # the list of Editions 5 and 6
    m_old = e5(0.09, 0.031)                            # the list of Editions 3 and 4
    close(m_now, 0.0170, 0.00005)
    close(m_old, 0.0219, 0.00005)                      # the 0.022 dB of the budget
    close(e5(0.09, 0.31), 0.02189, 0.000005)           # s11b carries the difference; s21b changes the fifth decimal
    close(e5(0.05, 0.031), 0.01699, 0.000005)
    close(-20 * math.log10(0.031), 30.2, 0.05)         # |s21| of a 30 dB step is 0.0316; 0.31 would be 10.2 dB
    close(-20 * math.log10(0.31), 10.2, 0.05)
    # EA-4/02 S7 (the same kind of attenuator, 10 GHz; editions of 1999, 2013 and 2022): s11 0.05, 0.09; s22 0.01,
    # 0.01; s21 0.95, 0.031; printed u(δL_M) = 0.02 dB.
    close(e5(0.09, 0.031, s22a=0.01, s21a=0.95), 0.0198, 0.00005)
    readings = [30.04, 30.07, 30.03, 30.06]
    mean = sum(readings) / 4
    s = math.sqrt(sum((v - mean) ** 2 for v in readings) / 3)
    others = [s / 2, 0.005 / 2, 0.002 / SQ3, 0.006 / SQ3, 0.01 / SQ6, 0.001 / SQ3]   # K.3.9 without the mismatch
    u_printed, u_now, u_old = rss(others + [0.022]), rss(others + [m_now]), rss(others + [m_old])
    close(2 * u_printed, 0.0491, 0.00005)              # the budget as printed is reproduced
    close(2 * u_now, 0.0404, 0.00005)
    close(2 * u_old, 0.0489, 0.00005)                  # ±0.049 dB, as reported
    # The effective degrees of freedom printed since Edition 4, "> 150", agree with the budget value only.
    nu = [3 * (u / (s / 2)) ** 4 for u in (u_printed, u_now)]
    assert nu[0] > 150 > nu[1], nu
    return dict(F="F57", document="UKAS M3003 K.3", quantity="U / dB", printed="0.049",
                recomputed=f"{2 * u_now:.4f} from the list of K.3.6 as printed (Editions 5 and 6); "
                           f"{2 * u_old:.4f} from the list of Editions 3 and 4",
                dy_over_U=None, dU_over_U=None, basis="the coefficient list, not the result, is in error",
                rounded="—", extra=f"mismatch by formula E5: {m_now:.4f} dB with the list of Editions 5 and 6, "
                                    f"{m_old:.4f} dB with that of Editions 3 and 4; budget 0.022 dB in all four")


def f58():
    """UKAS M3003 ed. 6, K.6: 10 mm gauge block; model term −L(α·Δt + Δα·ΔT)."""
    nm = 1e6                                           # mm → nm
    common = [30 / 2, 15 / SQ6, 50 / SQ3, 5 / SQ3, 42 / SQ6, 16.0]           # nm: L_S, drift, comparator, coefficient,
    #                                                   variation in length, repeatability (K.6.10)
    u_printed = rss(common + [5.6 / SQ6])              # ±5.6 nm triangular, as in the budget
    length, alpha = 10.0, 11.5e-6                      # mm, 1/°C
    u_dt = length * alpha * nm * 0.08 / SQ3            # Δt = ±0.08 °C through L·α = 115 nm/°C
    u_prod = length * nm * (2e-6 / SQ6) * (0.2 / SQ3)  # second order: L·u(Δα)·u(ΔT)
    u_first, u_model = rss(common + [u_dt]), rss(common + [u_dt, u_prod])
    close(u_printed, 40.74, 0.01)                      # printed u_c = 40.7 nm
    close(u_dt, 5.31, 0.005)
    close(u_prod, 0.94, 0.005)
    close(2 * u_first, 82.03, 0.005)
    close(2 * u_model, 82.06, 0.005)
    at_digits = round(2 * u_first, 1)                  # the budget is first order: 82.03 -> 82.0 at the printed digit
    return dict(F="F58", document="UKAS M3003 K.6", quantity="U / nm", printed="81.5",
                recomputed=f"{2 * u_model:.2f} ({2 * u_first:.2f} without the second-order term)", dy_over_U=None,
                dU_over_U=(2 * u_model - 81.5) / 81.5, basis="82.06 nm against the printed 81.5 nm",
                rounded=f"{(at_digits - 81.5) / 81.5:.2g} ({at_digits:.1f} − 81.5 at the printed digit, first order "
                        f"as in the budget)")


def f77():
    """JCGM GUM-5:2026, Example 15: breaking force of a wire rope."""
    obs = [10006, 10007, 10005, 10008, 10003, 10005]   # kN
    n = len(obs)
    mean = sum(obs) / n
    s = math.sqrt(sum((v - mean) ** 2 for v in obs) / (n - 1))
    u_mean, nu = s / math.sqrt(n), n - 1
    half = [6.8, 8.2, 8.7, 10.2]                       # kN, rectangular corrections
    u_rect = rss([h / SQ3 for h in half])
    u_guf = rss([u_rect, u_mean])
    sd_stated = rss([u_rect, u_mean * math.sqrt(nu / (nu - 2))])              # t with scale u(F̄), as 15.3.1 states
    sd_single = rss([u_rect, s * math.sqrt(nu / (nu - 2))])                   # t with scale s
    rng = np.random.default_rng(15)
    m = 2_000_000
    f0 = mean + u_mean * rng.standard_t(nu, m)
    for h in half:
        f0 -= rng.uniform(-h, h, m)
    sd_mc = float(f0.std(ddof=1))
    close(u_guf, 9.91, 0.005)
    close(sd_stated, 9.93, 0.005)
    close(sd_mc, sd_stated, 0.03)
    close(sd_single, 10.14, 0.02)                      # 10.1 kN follows with the scale s
    return dict(F="F77", document="JCGM GUM-5 Example 15", quantity="MCM s.d. / kN", printed="10.1",
                recomputed=f"{sd_stated:.2f} (Monte Carlo, 2e6 trials: {sd_mc:.2f})", dy_over_U=None,
                dU_over_U=(10.1 - sd_stated) / 10.1, basis="standard deviations, three printed digits",
                rounded="0.017")


def f78():
    """JCGM GUM-5:2026, Example 1: pH by two-point calibration with interpolation in temperature."""
    e_x, e_s1, e_s2 = -1.875, 6.15, -26.35             # mV
    ph_s1_t1, ph_s2_t1 = 6.8640, 7.4157                # 25 °C
    ph_s1_t2, ph_s2_t2 = 6.8796, 7.4323                # 20 °C
    t_x, t1, t2 = 23.7, 25.0, 20.0
    w = (e_x - e_s1) / (e_s2 - e_s1)
    ph_t1 = ph_s1_t1 + (ph_s2_t1 - ph_s1_t1) * w
    ph_t2 = ph_s1_t2 + (ph_s2_t2 - ph_s1_t2) * w
    ph_x = ph_t1 + (ph_t2 - ph_t1) * (t_x - t1) / (t2 - t1)
    close(ph_t1, 7.0002, 0.00005)
    close(ph_t2, 7.0161, 0.00005)
    close(ph_x, 7.0043, 0.00005)                       # the document prints this value itself, then reports 7.0109
    U = 2 * 0.0041                                     # the document prints u(pH_X) = 0.0041 and no U
    return dict(F="F78", document="JCGM GUM-5 Example 1", quantity="pH_X", printed="7.0109",
                recomputed=f"{ph_x:.4f}", dy_over_U=(7.0109 - ph_x) / U, dU_over_U=None,
                basis="U = 2 × printed u = 0.0082 (1.0 with u = 0.0032 for independent inputs)", rounded="0.80")


def f82():
    """JCGM GUM-5:2026, Example 4: gravimetric CO2/N2 mixture; u(y_CO2) by the law of propagation (Table 4.2)."""
    comp = ["Ar", "CH4", "CO", "CO2", "H2", "H2O", "N2", "O2"]
    nu = {"Ar": [0, 0, 0, 0, 1], "CH4": [4, 1, 0, 0, 0], "CO": [0, 1, 0, 1, 0], "CO2": [0, 1, 0, 2, 0],
          "H2": [2, 0, 0, 0, 0], "H2O": [2, 0, 0, 1, 0], "N2": [0, 0, 2, 0, 0], "O2": [0, 0, 0, 2, 0]}   # H C N O Ar
    atomic = [(1.00784, 1.00811), (12.0096, 12.0116), (14.00643, 14.00728), (15.99903, 15.99977), (39.792, 39.963)]
    imp1 = {"CH4": (0.10, 0.06), "CO": (0.5, 0.3), "H2O": (1.9, 0.1), "N2": (4.3, 2.1), "O2": (5.3, 2.6)}
    imp2 = {"Ar": (5.0, 3.0), "CH4": (0.008, 0.005), "CO": (0.015, 0.009), "CO2": (0.010, 0.006),
            "H2": (0.025, 0.015), "H2O": (0.010, 0.006), "O2": (0.005, 0.003)}         # µmol/mol
    k1, k2 = list(imp1), list(imp2)

    def model(v):
        r0, r1, r2 = v[0:3]
        a = v[3:8]
        mm = {c: sum(k * a[i] for i, k in enumerate(nu[c])) for c in comp}
        x1 = dict.fromkeys(comp, 0.0)
        x2 = dict.fromkeys(comp, 0.0)
        for c, val in zip(k1, v[8:13]):
            x1[c] = val * 1e-6
        for c, val in zip(k2, v[13:20]):
            x2[c] = val * 1e-6
        x1["CO2"] = 1 - sum(x1[c] for c in k1)
        x2["N2"] = 1 - sum(x2[c] for c in k2)
        mp1 = sum(x1[c] * mm[c] for c in comp)
        mp2 = sum(x2[c] * mm[c] for c in comp)
        m1, m2 = r1 - r0, r2 - r1
        amount = {c: m1 * x1[c] / mp1 + m2 * x2[c] / mp2 for c in comp}
        total = sum(amount.values())
        return [1e6 * amount[c] / total for c in comp]

    def propagate(weighings):
        x0 = [w[0] for w in weighings] + [(lo + hi) / 2 for lo, hi in atomic] \
            + [v[0] for v in imp1.values()] + [v[0] for v in imp2.values()]
        u = [w[1] for w in weighings] + [(hi - lo) / math.sqrt(12) for lo, hi in atomic] \
            + [v[1] for v in imp1.values()] + [v[1] for v in imp2.values()]
        y = model(x0)
        var = [0.0] * len(comp)
        for i in range(len(x0)):                       # complex-step derivative, exact to rounding
            xc = [complex(v) for v in x0]
            xc[i] += 1e-30j
            for j, val in enumerate(model(xc)):
                var[j] += (val.imag / 1e-30 * u[i]) ** 2
        return y, [math.sqrt(v) for v in var]

    y, u = propagate([(-152.0243, 0.0005), (93.4951, 0.0008), (717.2740, 0.0007)])    # Table 4.2
    i_co2, i_n2 = comp.index("CO2"), comp.index("N2")
    close(y[i_co2], 200345.27, 0.01)
    close(u[i_co2], 3.96, 0.005)
    close(u[i_n2], 4.72, 0.005)
    _, u_2mg = propagate([(-152.0243, 0.002), (93.4951, 0.002), (717.2740, 0.002)])
    close(u_2mg[i_co2], 4.50, 0.01)                    # the printed 5 would follow with u(r) = 2 mg
    return dict(F="F82", document="JCGM GUM-5 Example 4", quantity="u(y_CO2) / (µmol/mol)", printed="5",
                recomputed=f"{u[i_co2]:.2f} (u(y_N2) = {u[i_n2]:.2f}, printed 5)", dy_over_U=None,
                dU_over_U=(5 - u[i_co2]) / 5, basis="printed to one digit; with the printed relative uncertainty, "
                "0.003 %, the value behind it lies in [5.0, 5.5): 0.21 to 0.28", rounded="0.20")


VANADIUM_1994 = [  # ISO 5725-3:1994 Table D.2 (with Cor 1:2001), levels 2–6, (y1, y2 on day 1, y3 on day 2), % V
    [(0.0382, 0.0388, 0.0385), (0.101, 0.103, 0.102), (0.214, 0.211, 0.21), (0.514, 0.51, 0.513), (0.755, 0.753, 0.751)],
    [(0.041, 0.041, 0.039), (0.111, 0.111, 0.108), (0.22, 0.22, 0.215), (0.52, 0.54, 0.54), (0.8, 0.755, 0.75)],
    [(0.039, 0.038, 0.037), (0.108, 0.11, 0.107), (0.213, 0.215, 0.215), (0.5, 0.514, 0.504), (0.738, 0.73, 0.724)],
    [(0.0374, 0.0361, 0.0382), (0.109, 0.106, 0.104), (0.214, 0.222, 0.201), (0.519, 0.518, 0.518), (0.744, 0.742, 0.732)],
    [(0.035, 0.037, 0.037), (0.103, 0.103, 0.11), (0.21, 0.21, 0.205), (0.495, 0.5, 0.512), (0.743, 0.753, 0.75)],
    [(0.0368, 0.0368, 0.0377), (0.106, 0.106, 0.108), (0.232, 0.24, 0.221), (0.526, 0.532, 0.513), (0.733, 0.74, 0.746)],
    [(0.0376, 0.038, 0.0384), (0.107, 0.105, 0.108), (0.215, 0.215, 0.216), (0.521, 0.519, 0.526), (0.754, 0.756, 0.756)],
    [(0.0379, 0.0366, 0.0379), (0.108, 0.107, 0.108), (0.193, 0.195, 0.21), (0.507, 0.493, 0.511), (0.732, 0.729, 0.732)],
    [(0.0365, 0.037, 0.0367), (0.104, 0.106, 0.105), (0.211, 0.205, 0.213), (0.509, 0.515, 0.515), (0.734, 0.738, 0.747)],
    [(0.037, 0.0375, 0.038), (0.105, 0.11, 0.105), (0.21, 0.22, 0.225), (0.52, 0.52, 0.525), (0.76, 0.76, 0.765)],
    [(0.038, 0.038, 0.0375), (0.102, 0.102, 0.102), (0.213, 0.211, 0.214), (0.513, 0.516, 0.514), (0.746, 0.748, 0.746)],
    [(0.039, 0.039, 0.039), (0.101, 0.108, 0.105), (0.208, 0.215, 0.21), (0.509, 0.528, 0.51), (0.758, 0.748, 0.75)],
    [(0.0375, 0.0375, 0.0375), (0.103, 0.104, 0.108), (0.212, 0.222, 0.215), (0.51, 0.52, 0.505), (0.735, 0.755, 0.75)],
    [(0.0374, 0.0374, 0.0389), (0.104, 0.106, 0.11), (0.218, 0.218, 0.212), (0.52, 0.528, 0.522), (0.74, 0.735, 0.742)],
    [(0.0381, 0.0375, 0.0392), (0.109, 0.106, 0.107), (0.214, 0.21, 0.211), (0.51, 0.51, 0.515), (0.749, 0.729, 0.744)],
    [(0.0373, 0.0377, 0.0397), (0.105, 0.105, 0.104), (0.215, 0.212, 0.218), (0.519, 0.517, 0.531), (0.754, 0.751, 0.759)],
    [(0.0389, 0.0382, 0.0373), (0.107, 0.108, 0.104), (0.214, 0.21, 0.209), (0.517, 0.515, 0.514), (0.735, 0.728, 0.741)],
    [(0.0382, 0.038, 0.0374), (0.103, 0.104, 0.103), (0.224, 0.218, 0.217), (0.515, 0.514, 0.517), (0.788, 0.798, 0.787)],
    [(0.0383, 0.0375, 0.0366), (0.11, 0.109, 0.104), (0.217, 0.215, 0.215), (0.53, 0.525, 0.52), (0.755, 0.745, 0.74)],
    [(0.037, 0.0408, 0.0369), (0.104, 0.106, 0.107), (0.214, 0.214, 0.203), (0.518, 0.518, 0.481), (0.73, 0.737, 0.658)],
]


def vanadium_2023():
    """Table J.2 of ISO 5725-3:2023: the 1994 table with the 15 entries in which the 2023 edition differs."""
    data = [[list(cell) for cell in lab] for lab in VANADIUM_1994]
    changed = 0
    for lab in range(7, 21):                           # level 3: the second day-1 result repeats the first
        cell = data[lab - 1][3 - 2]
        changed += cell[1] != cell[0]
        cell[1] = cell[0]
    data[18 - 1][4 - 2][0] = 0.214                     # level 4, laboratory 18 (1994: 0.224)
    data[2 - 1][5 - 2][0] = 0.529                      # level 5, laboratory 2 (1994: 0.520)
    data[3 - 1][5 - 2][0] = 0.599                      # level 5, laboratory 3 (1994: 0.500)
    assert changed == 12
    return data


def staggered(rows):
    """ISO 5725-3:2023 Annex C.1: s_r, s_I(T), s_R of a two-factor staggered-nested design."""
    p = len(rows)
    lab_means = [sum(r) / 3 for r in rows]
    grand = sum(lab_means) / p
    ms0 = 3 * sum((m - grand) ** 2 for m in lab_means) / (p - 1)
    ms1 = 2 / 3 * sum(((r[0] + r[1]) / 2 - r[2]) ** 2 for r in rows) / p
    mse = 0.5 * sum((r[0] - r[1]) ** 2 for r in rows) / p
    var_1 = 0.75 * (ms1 - mse)
    var_0 = (ms0 - mse - 5 / 3 * var_1) / 3
    return math.sqrt(mse), math.sqrt(mse + var_1), math.sqrt(mse + var_1 + var_0)


def f101():
    """ISO 5725-3:2023, Tables J.2 and J.5: vanadium in steel."""
    printed = {3: ([], (1.739, 2.305, 2.650)), 4: ([6, 8], (3.524, 4.710, 4.826)), 5: ([20], (6.237, 6.436, 9.412))}
    new = vanadium_2023()
    out = {}
    for level, (excluded, values) in printed.items():
        def rows(data):
            return [data[i][level - 2] for i in range(20) if i + 1 not in excluded]
        old = [1e3 * v for v in staggered(rows(VANADIUM_1994))]
        for got, want in zip(old, values):             # Table J.5 follows exactly from the 1994 data
            close(got, want, 0.0005)
        out[level] = 1e3 * staggered(rows(new))[0]
    close(out[3], 0.652, 0.0005)
    close(out[5], 14.715, 0.0005)
    return dict(F="F101", document="ISO 5725-3:2023 J.2/J.5", quantity="s_r at level 5 / (% × 10⁻³)",
                printed="6.237", recomputed=f"{out[5]:.3f} from the 2023 Table J.2; 6.237 from the 1994 data",
                dy_over_U=None, dU_over_U=None, basis="the data table, not a result, is in error",
                rounded="—", extra=f"level 3: {out[3]:.3f} against 1.739; level 4: {out[4]:.3f} against 3.524")


def f98():
    """EURAMET cg-18 Version 4.0, H3.4/A and H3.4/B: slope of the error function of a 30 t weighbridge."""
    # indications I_j, errors E_j and standard uncertainties u(E_j) of the six points of the certificate (tables of
    # H3.3/A and H3.3/B), in kg; then the printed a₁ and u(a₁) of H3.4
    cases = {
        "A": ([5002, 10010, 15015, 20018, 25035, 30040], [2, 10, 15, 18, 25, 30],
              [7.08, 7.98, 14.60, 15.64, 22.79, 23.85], 9.379e-4, 3.627e-4),
        "B": ([5002, 10005, 15007, 20008, 25020, 30022], [2, 5, 7, 8, 10, 12],
              [3.08, 3.39, 6.12, 6.47, 9.24, 9.62], 4.280e-4, 1.485e-4),
    }
    got = {}
    for case, (ind, err, u_e, a_printed, u_printed) in cases.items():
        ind, err, u_e = np.array(ind, float), np.array(err, float), np.array(u_e)

        def line(u):
            p = 1 / u ** 2                                 # weights of the first regression (C2.2-18a)
            s_xx = np.sum(p * ind ** 2)
            return np.sum(p * ind * err) / s_xx, 1 / math.sqrt(s_xx)     # (C2.2-16a), (C2.2-16c)

        a1, u_a1 = line(u_e)
        # the chi-squared condition (C2.2-2a) is met by this regression, as the example states: no second step
        assert np.sum(((a1 * ind - err) / u_e) ** 2) < len(ind) - 1
        # every u(E_j) at either limit of its last printed digit; a₁ and u(a₁) are monotonic in each weight
        runs = [line(u_e + 0.005 * np.array(s)) for s in itertools.product((-1, 1), repeat=len(ind))]
        lo_a, hi_a = min(r[0] for r in runs), max(r[0] for r in runs)
        lo_u, hi_u = min(r[1] for r in runs), max(r[1] for r in runs)
        # the printed values, with half a unit of their last digit, lie outside these ranges
        assert a_printed + 0.5e-7 < lo_a or a_printed - 0.5e-7 > hi_a, (case, lo_a, hi_a)
        assert u_printed + 0.5e-7 < lo_u, (case, lo_u)
        got[case] = (a1, u_a1, lo_u, hi_u)
    close(got["A"][0] * 1e4, 9.3769, 5e-5), close(got["A"][1] * 1e4, 3.6366, 5e-5)
    close(got["B"][0] * 1e4, 4.2867, 5e-5), close(got["B"][1] * 1e4, 1.5076, 5e-5)
    close(got["A"][2] * 1e4, 3.6352, 5e-5), close(got["A"][3] * 1e4, 3.6379, 5e-5)
    close(got["B"][2] * 1e4, 1.5063, 5e-5), close(got["B"][3] * 1e4, 1.5090, 5e-5)

    # a₁ and u(a₁) enter the uncertainty of a weighing result, U(W) = 2√(α_W² + β_W²R²) (7.5.1-2b), its first-order
    # form (7.5.2-3d), the global uncertainty U_gl(W) = U(W) + |a₁|R (7.5.2-3a) and the minimum weight for a
    # requirement of 1 % (G-9). α_W² and the other relative terms (temperature, adjustment, tare, eccentricity) are
    # the printed ones of H3.4.
    use = {"A": (62.133, (2.309e-5, 5.774e-4, 3.457e-4, 8.311e-4)), "B": (25.333, (2.309e-5, 2.887e-4, 1.154e-4, 2.770e-4))}

    def in_use(case, a1, u_a1):
        alpha2, terms = use[case]
        beta2 = u_a1 ** 2 + sum(t * t for t in terms)
        u_w = lambda r: 2 * math.sqrt(alpha2 + beta2 * r * r)
        slope = (u_w(30000.0) - u_w(0.0)) / 30000.0
        r_min = [u_w(0.0) * sf / (0.01 - (slope + a1) * sf) for sf in (1, 2)]
        return beta2, slope, slope + a1, r_min

    # with the printed a₁ and u(a₁), the printed β_W², lines and minimum weights follow
    b2, sl, gl, rm = in_use("A", 9.379e-4, 3.627e-4)
    assert (f"{b2 * 1e6:.3f}", f"{sl * 1e3:.2f}", f"{gl * 1e3:.2f}", f"{rm[0]:.0f}", f"{rm[1]:.0f}") == \
        ("1.276", "1.79", "2.73", "2169", "6950")
    b2, sl, gl, rm = in_use("B", 4.280e-4, 1.485e-4)
    assert (f"{b2 * 1e7:.3f}", f"{sl * 1e4:.3f}", f"{gl * 1e3:.2f}", f"{rm[0]:.0f}", f"{rm[1]:.0f}") == \
        ("1.960", "6.113", "1.04", "1123", "2542")
    # with the recomputed ones: in H3.4/A the minimum weight with a safety factor of 2, in H3.4/B β_W², the slope
    # of the first-order U(W) and both minimum weights change at their printed digits
    b2_a, sl_a, gl_a, rm_a = in_use("A", got["A"][0], got["A"][1])
    assert (f"{b2_a * 1e6:.3f}", f"{sl_a * 1e3:.2f}", f"{gl_a * 1e3:.2f}", f"{rm_a[0]:.0f}", f"{rm_a[1]:.0f}") == \
        ("1.276", "1.79", "2.73", "2169", "6951")
    b2_b, sl_b, gl_b, rm_b = in_use("B", got["B"][0], got["B"][1])
    assert (f"{b2_b * 1e7:.3f}", f"{sl_b * 1e4:.3f}", f"{gl_b * 1e3:.2f}", f"{rm_b[0]:.0f}", f"{rm_b[1]:.0f}") == \
        ("1.967", "6.127", "1.04", "1124", "2543")
    # and for every rounding of the printed u(E_j): the minimum weights of H3.4/B stay 1 kg above the printed ones
    for case, (ind, err, u_e, _, _) in cases.items():
        ind, err, u_e = np.array(ind, float), np.array(err, float), np.array(u_e)
        r_all = []
        for sgn in itertools.product((-1, 1), repeat=len(ind)):
            p = 1 / (u_e + 0.005 * np.array(sgn)) ** 2
            s_xx = np.sum(p * ind ** 2)
            r_all.append(in_use(case, np.sum(p * ind * err) / s_xx, 1 / math.sqrt(s_xx))[3])
        got[case] += (min(r[0] for r in r_all), max(r[0] for r in r_all), min(r[1] for r in r_all), max(r[1] for r in r_all))
    assert {f"{v:.0f}" for v in got["B"][4:6]} == {"1124"} and {f"{v:.0f}" for v in got["B"][6:8]} == {"2543"}
    assert got["A"][6] > 6950.5                             # H3.4/A with a safety factor of 2: above the printed 6 950 kg
    a_b, u_b = got["B"][0], got["B"][1]
    a_a, u_a = got["A"][0], got["A"][1]
    assert f"{(u_b * 1e4 - 1.485) / 1.485:.4f}" == "0.0152" and f"{(u_a * 1e4 - 3.627) / 3.627:.4f}" == "0.0026"
    assert f"{(a_b * 1e4 - 4.280) / (2 * 1.485):.4f}" == "0.0022"
    return dict(F="F98", document="EURAMET cg-18 H3.4/B", quantity="a₁; u(a₁) of the error function / 10⁻⁴",
                printed="4.280; 1.485",
                recomputed=f"{a_b * 1e4:.3f}; {u_b * 1e4:.3f} (H3.4/A: {a_a * 1e4:.3f}; {u_a * 1e4:.3f} against the "
                           f"printed 9.379; 3.627)",
                dy_over_U=None, dU_over_U=(u_b - 1.485e-4) / 1.485e-4,
                basis="u(a₁) against the printed one (H3.4/A: 0.0026); a₁ is shifted by 0.0022 U with U = 2u(a₁)",
                rounded="0.015 (1.508 − 1.485 at the printed digits)",
                extra=f"u(a₁) between {got['B'][2] * 1e4:.4f} and {got['B'][3] * 1e4:.4f} for every rounding of the "
                      f"printed u(E_j) (H3.4/A: {got['A'][2] * 1e4:.4f} to {got['A'][3] * 1e4:.4f}); with it in H3.4/B "
                      f"β_W² = {b2_b * 1e7:.3f} × 10⁻⁷, the slope of the first-order U(W) {sl_b * 1e4:.3f} × 10⁻⁴ and the "
                      f"minimum weight {rm_b[0]:.1f} kg, {rm_b[1]:.1f} kg with a safety factor of 2 (printed 1.960, "
                      f"6.113, 1 123 kg and 2 542 kg); in H3.4/A the minimum weight is {rm_a[0]:.1f} kg and "
                      f"{rm_a[1]:.1f} kg (printed 2 169 kg and 6 950 kg; between {got['A'][6]:.1f} and "
                      f"{got['A'][7]:.1f} kg with the rounding)")


FINDINGS = [f21, f28, f29, f39, f42, f56, f57, f58, f75, f77, f78, f82, f98, f101]


def main():
    rows = [f() for f in FINDINGS]
    assert len(rows) == 14

    def num(v):
        return "—" if v is None else f"{v:.2g}" if abs(v) < 10 else f"{v:.0f}"

    for r in rows:
        print(f"{r['F']:5s} {r['document']:26s} {r['quantity']}")
        print(f"      printed    {r['printed']}")
        print(f"      recomputed {r['recomputed']}")
        print(f"      dy/U {num(r['dy_over_U'])}   dU/U {num(r['dU_over_U'])}   [{r['basis']}]")
        if r.get("extra"):
            print(f"      {r['extra']}")
    for r in rows:
        for key in ("dy_over_U", "dU_over_U"):
            r[key] = None if r[key] is None else abs(r[key])
    over = [r["F"] for r in rows if max(r["dy_over_U"] or 0, r["dU_over_U"] or 0) > 0.1]
    print(f"\nmore than 0.1 on the unrounded basis: {', '.join(over)} ({len(over)} of {len(rows)})")
    assert over == ["F28", "F75", "F78", "F82"], over
    over_r = [r["F"] for r in rows if r["rounded"] != "—" and float(r["rounded"].split()[0]) > 0.1]
    print(f"more than 0.1 at the printed digits: {', '.join(over_r)} ({len(over_r)} of {len(rows)})")
    assert over_r == ["F21", "F28", "F75", "F78", "F82"], over_r
    if "--tsv" in sys.argv:
        path = sys.argv[sys.argv.index("--tsv") + 1]
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("F\tdocument\tquantity\tprinted\trecomputed\tdy_over_U\tdU_over_U\tbasis\trounded_basis\n")
            for r in rows:
                fh.write("\t".join([r["F"], r["document"], r["quantity"], r["printed"], r["recomputed"],
                                    num(r["dy_over_U"]), num(r["dU_over_U"]), r["basis"], r["rounded"]]) + "\n")
        print("wrote", path)


if __name__ == "__main__":
    main()
