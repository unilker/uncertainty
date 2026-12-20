"""Recomputes the qNMR purity budgets of the BIPM ISRD documents (ISRD-01, -02, -03, -06, -07, -08) from the
printed values: w_A = R (N_S/N_A)(M_A/M_S)(m_S/m_A) w_S. For each table: the estimate, u_c from the printed
standard uncertainties, u_c from the printed contributions, and nu_eff for nu(R) = 3, 4 and 5; then the number of
tables in which the printed contribution of the integral ratio exceeds c·u(R), by three criteria (8, 7 and 5).
Usage: python3 -I isrd_budgets.py
"""
import math
from decimal import Decimal
from fractions import Fraction

# (label, R, u_R, N_A, u, N_S, u, M_A, u, M_S, u, m_A, u, m_S, u, w_S, u, contributions..., printed w, u_c, nu_eff)
T = {
 "ISRD-01 T4 DMSO2/MA D2O": ((5.4919, .00096), (5.9934, .0003), (1.9994, .0002), (94.136, .005), (116.0724, .0025), (3.5063, .00124), (2.3545, .00124), (.9995, .0003),
                              [1.95e-4, 4.99e-5, 9.98e-5, 5.22e-5, 2.15e-5, 3.53e-4, 5.26e-4, 2.99e-4], .9973, 7.30e-4, 784),
 "ISRD-01 T6 DMTP/MA DMSO-d6": ((.7501, .00012), (3.9968, .0002), (1.9994, .0002), (194.184, .006), (116.072, .0025), (20.3108, .00337), (32.3521, .00337), (.9995, .0003),
                                [1.65e-4, 5.00e-5, 1.00e-4, 3.09e-5, 2.15e-5, 1.66e-4, 1.04e-4, 3.00e-4], .9995, 3.96e-4, 131),
 "ISRD-02 T4 MA/DMSO2 D2O": ((.1821, .00003), (1.9996, .0003), (5.9988, .0003), (116.080, .004), (94.1284, .0062), (2.3545, .00124), (3.5063, .00124), (.9965, .0004),
                             [1.75e-4, 1.50e-4, 5.00e-5, 3.44e-5, 6.61e-5, 5.28e-4, 3.54e-4, 4.01e-4], .9997, 7.91e-4, 1655),
 "ISRD-02 T6 DMTP/DMSO2 CDCl3": ((.7154, .00009), (5.9988, .0003), (5.9988, .0003), (194.194, .008), (94.1284, .0062), (8.5689, .00124), (5.8213, .00124), (.9964, .0004),
                                 [1.28e-4, 5.00e-5, 5.00e-5, 4.37e-5, 6.61e-5, 1.45e-4, 2.13e-4, 4.01e-4], .9990, 5.05e-4, 967),
 "ISRD-03 T4 MA/KHP D2O": ((.2405, .00004), (1.9996, .0003), (3.9992, .0003), (116.072, .004), (204.222, .0059), (2.5469, .00124), (9.3139, .00124), (.99991, .00007),
                           [1.80e-4, 1.50e-4, 7.50e-5, 3.44e-5, 2.90e-5, 4.88e-4, 1.33e-4, 7.00e-5], .9995, 5.68e-4, 394),
 "ISRD-06 T4 DMSO2/BTMSB-d4 DMSO-d6": ((.8173, .00011), (5.9988, .0003), (17.9964, .0003), (94.128, .007), (226.5024, .0125), (2.6524, .00124), (2.5969, .00124), (.9991, .0004),
                                       [1.49e-4, 4.98e-5, 1.66e-5, 7.34e-5, 5.52e-5, 4.67e-4, 4.77e-4, 3.99e-4], .9967, 7.97e-4, None),
 "ISRD-06 T6 BA/BTMSB-d4 CD3OD": ((1.5000, .00026), (4.9990, .0003), (17.9964, .0003), (122.123, .0054), (226.502, .0125), (6.4659, .00124), (2.2223, .00124), (.9991, .0004),
                                  [1.95e-4, 6.00e-5, 1.67e-5, 4.46e-5, 5.54e-5, 1.92e-4, 5.59e-4, 4.00e-4], .9998, 7.44e-4, None),
 "ISRD-07 T4 DMSO2/DSS-d6 D2O": ((4.5173, .00057), (5.9988, .0003), (8.9982, .0003), (94.128, .0069), (224.3544, .0081), (3.2520, .00124), (1.2351, .00124), (.9227, .00045),
                                 [1.47e-4, 4.98e-5, 3.32e-5, 7.33e-5, 3.62e-5, 3.81e-4, 1.00e-3, 4.86e-4], .9962, 1.19e-3, None),
 "ISRD-07 T6 MA/DSS-d6 D2O": ((1.7512, .00031), (1.9996, .0003), (8.9982, .0003), (116.072, .0040), (224.354, .0081), (5.1383, .00124), (1.3641, .00124), (.9227, .00045),
                              [1.99e-4, 1.50e-4, 3.33e-5, 3.44e-5, 3.63e-5, 2.41e-4, 9.10e-4, 4.87e-4], .9987, 1.08e-3, None),
 "ISRD-08 T2 BTMSB-d4/BA CD3OD": ((1.4313, .00032), (17.9964, .0003), (1.9996, .0003), (226.502, .0130), (122.123, .0060), (2.2271, .00029), (7.5422, .00029), (.99992, .000025),
                                  [2.24e-4, 1.67e-5, 1.50e-4, 5.73e-5, 4.91e-5, 1.29e-4, 3.28e-5, 2.50e-5], .9988, 3.1e-4, None),
 "ISRD-08 T4 MA/BA acetone-d6": ((1.1842, .00039), (1.9996, .0003), (1.9996, .0003), (116.072, .0040), (122.123, .0060), (3.0115, .00029), (2.9642, .00029), (.99992, .000025),
                                 [3.26e-4, 1.50e-5, 1.50e-5, 3.44e-5, 4.90e-5, 9.56e-5, 9.71e-5, 2.49e-5], .9974, 4.2e-4, None),
}

# The row of the integral ratio R as printed in each table: u(R), its sensitivity coefficient and its contribution
# (strings, to keep the printed digits).
R_ROW = {
 "ISRD-01 T4 DMSO2/MA D2O": ("0.00096", "0.181587363", "1.95E-04"),
 "ISRD-01 T6 DMTP/MA DMSO-d6": ("0.00012", "1.3324", "1.65E-04"),
 "ISRD-02 T4 MA/DMSO2 D2O": ("0.00003", "5.490168296", "1.75E-04"),
 "ISRD-02 T6 DMTP/DMSO2 CDCl3": ("0.00009", "1.396509056", "1.28E-04"),
 "ISRD-03 T4 MA/KHP D2O": ("0.00004", "4.156567996", "1.80E-04"),
 "ISRD-06 T4 DMSO2/BTMSB-d4 DMSO-d6": ("0.00011", "1.219529875", "1.49E-04"),
 "ISRD-06 T6 BA/BTMSB-d4 CD3OD": ("0.00026", "0.666514833", "1.95E-04"),
 "ISRD-07 T4 DMSO2/DSS-d6 D2O": ("0.00057", "0.220540149", "1.47E-04"),
 "ISRD-07 T6 MA/DSS-d6 D2O": ("0.00031", "0.570282686", "1.99E-04"),
 "ISRD-08 T2 BTMSB-d4/BA CD3OD": ("0.00032", "0.69785800", "2.24E-04"),
 "ISRD-08 T4 MA/BA acetone-d6": ("0.00039", "0.84225477", "3.26E-04"),
}


def half(text):
    """Half a unit in the last printed digit."""
    d = Decimal(text)
    return Fraction(1, 2) * Fraction(10) ** d.as_tuple().exponent


def integral_ratio_counts():
    """In how many of the eleven tables the printed contribution b of the integral ratio exceeds c·u(R), by three
    criteria that are counted separately (research log D134):
      raw       b exceeds the product of the printed c and the printed u by more than 3 %;
      script    the condition used below for all rows, |c·u − b| > 0.03 b + 2e-7 with c = w/R recomputed, b the larger;
      interval  the intervals that the rounding of the printed u, c and b allows do not overlap, so that rounding
                cannot explain the difference."""
    raw, script, interval = [], [], []
    for name, (R, NA, NS, MA, MS, mA, mS, wS, contrib, *_rest) in T.items():
        u_s, c_s, b_s = R_ROW[name]
        u, c, b = (Fraction(Decimal(v)) for v in (u_s, c_s, b_s))
        assert float(u) == R[1] and float(b) == contrib[0], name
        excess = float(b / (c * u)) - 1
        if excess > 0.03:
            raw.append((name.split()[0] + " " + name.split()[1], excess))
        w = R[0] * NS[0] / NA[0] * MA[0] / MS[0] * mS[0] / mA[0] * wS[0]
        cu = w / R[0] * R[1]
        if abs(cu - contrib[0]) > 0.03 * contrib[0] + 2e-7 and contrib[0] > cu:
            script.append((name.split()[0] + " " + name.split()[1], contrib[0] / cu - 1))
        if (u + half(u_s)) * (c + half(c_s)) < b - half(b_s):
            interval.append((name.split()[0] + " " + name.split()[1], excess))
    return raw, script, interval


if __name__ == "__main__":
    for name, (R, NA, NS, MA, MS, mA, mS, wS, contrib, w_p, uc_p, nu_p) in T.items():
        w = R[0] * NS[0] / NA[0] * MA[0] / MS[0] * mS[0] / mA[0] * wS[0]
        c = [w / R[0], -w / NA[0], w / NS[0], w / MA[0], -w / MS[0], -w / mA[0], w / mS[0], w / wS[0]]
        us = [R[1], NA[1], NS[1], MA[1], MS[1], mA[1], mS[1], wS[1]]
        cu = [abs(a * b) for a, b in zip(c, us)]
        uc = math.sqrt(sum(v * v for v in cu))
        uc2 = math.sqrt(sum(v * v for v in contrib))
        bad = [(i, round(cu[i], 7), contrib[i]) for i in range(8) if abs(cu[i] - contrib[i]) > 0.03 * contrib[i] + 2e-7]
        nus = {nu: round(nu * (uc2 / contrib[0]) ** 4) for nu in (3, 4, 5)}
        print(f"{name}: w = {w:.5f} (printed {w_p}); u_c from u = {uc:.3e}, from contributions = {uc2:.3e} (printed {uc_p:.3e});"
              f" nu_eff(nu_R) {nus} (printed {nu_p}); mismatched c·u: {bad}")
    raw, script, interval = integral_ratio_counts()
    for label, rows in (("raw", raw), ("script", script), ("interval", interval)):
        print(f"integral ratio, criterion {label}: {len(rows)} of {len(T)} tables "
              f"({min(v for _, v in rows):.1%} to {max(v for _, v in rows):.1%}): {', '.join(k for k, _ in rows)}")
    assert (len(raw), len(script), len(interval)) == (8, 7, 5)
