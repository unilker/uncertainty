"""UKAS M3003 Edition 6 (2024), Appendix K and L.3: every summary table recomputed from its printed columns
(research log D173; findings F56, F59, F60, F61).

For each table the script combines (i) limit / divisor x c_i, as printed, and (ii) the printed u_i column, and
compares both with the printed combined and expanded uncertainty at the digits that the table prints. It lists
the rows whose printed u_i differs from (i) in its last digit. Then:

K.7   the totals of K.7.20 with the rows of Editions 3 and 4 (November 2012 and October 2019), typed from those
      editions; the EMF at 1000 degC by proportional scaling (K.7.15) and with the sensitivity of the budget.
K.8   the combined uncertainty with the mass term treated as K.8.5.1 says and as K.8.16 treats it.
K.9   the sensitivity coefficients of K.9.10 from the values of K.9.11.
K.10, K.11  the drift entries from the unrounded averages of K.10.6 and K.11.13.

Run: python3 -I tools/research/m3003/summary_tables.py [--check]   (standard library only)
"""
import sys
from decimal import Decimal
from math import sqrt

R2, R3, R6 = sqrt(2), sqrt(3), sqrt(6)
# name: (rows of (limit or uncertainty, divisor, c_i, printed u_i), printed u_c, printed U or None, unit)
TABLES = {
    "K.1.8": ([(0.5, 2, 1, "0.25"), (0.5, R3, 1, "0.289"), (0.1, R3, 2.5, "0.144"), (0.2, R3, 1, "0.115"),
               (0.2, R3, 1, "0.115"), (0.071, 1, 1, "0.071")], "0.445", "0.891", "ppm"),
    "K.2.9": ([(1.1, 2, 1, "0.55"), (0.2, R3, 1, "0.116"), (0.1, 2, 1, "0.05"), (0.2, R3, 1, "0.116"),
               (0.08, R2, 1, "0.06"), (0.08, R2, 1, "0.06"), (1.40, R2, 1, "0.99"), (1.68, R2, 1, "1.19"),
               (0.37, 1, 1, "0.37")], "1.69", "3.39", "%"),
    "K.3.9": ([(0.005, 2, 1, "0.0025"), (0.002, R3, 1, "0.0012"), (0.006, R3, 1, "0.0035"), (0.010, R6, 1, "0.0041"),
               (0.022, 1, 1, "0.022"), (0.001, R3, 1, "0.0006"), (0.009, 1, 1, "0.009")], "0.0245", "0.0491", "dB"),
    "K.4.10": ([(30, 2, 1, "15.0"), (30, R3, 1, "17.32"), (10, R6, 1, "4.08"), (3, R3, 1, "1.73"),
                (10, R3, 1, "5.77"), (8.7 / R3, 1, 1, "5.02")], "24.56", "49.12", "mg"),
    "K.5.9": ([(0.1, 2, 1, "0.05"), (0.1, R3, 1, "0.058"), (0.05, R3, 1, "0.029"), (0.05, R3, 1, "0.029"),
               (0.2, R3, 1, "0.115"), (0.05, 1, 1, "0.05")], "0.150", "0.300", "mg"),
    "K.6.10": ([(30, 2, 1, "15.0"), (15, R6, 1, "6.1"), (50, R3, 1, "28.9"), (5.0, R3, 1, "2.9"),
                (5.6, R6, 1, "2.3"), (42, R6, 1, "17.2"), (16, 1, 1, "16.0")], "40.7", "81.5", "nm"),
    "K.7.19": ([(0.3, 2, 1, "0.150"), (0.3, R3, 1, "0.173"), (2.0, 2, 0.077, "0.077"), (2.0, R3, 0.077, "0.089"),
                (0.1, R3, 0.407, "0.024"), (0.1, 1, 1, "0.100"), (0.5, R3, 0.077, "0.022"),
                (1.0, R3, 1, "0.577")], "0.641", None, "degC"),
    "K.7.20": ([(0.641, 1, 38.5, "24.65"), (5.0, R3, 1, "2.89"), (2.0, 2, 1, "1.00"), (2.0, R3, 1, "1.15"),
                (0.1, R3, 26.3, "1.52"), (1.6, 1, 1, "1.60"), (0.5, R3, 1, "0.29"),
                (0.3, R3, 38.5, "6.66")], "25.9", "51.9", "uV"),
    "K.8.16": ([(32.2, 2, 1, "16.1"), (1.0, 2, 1, "0.500"), (30, R3, 1, "17.32"), (7.3, 2, 1, "3.65"),
                (7.6, R3, 1, "4.39"), (0.5, R3, 23, "6.64"), (3.0, 2, 1, "1.50"), (13, R3, 1, "7.51"),
                (13.5, R3, 1, "7.79"), (2.0, R3, 1, "1.15"), (3.4, R3, 1, "1.96"), (50, R3, 1, "28.9"),
                (16, 1, 1, "16.0")], "43.0", "86.0", "ppm"),
    "K.9.6": ([(0.26, 2, 1, "0.13"), (0.23, R3, 1, "0.133"), (0.11, R3, 1, "0.064"),
               (0.021, 2, 6.25, "0.066")], "0.207", None, "L/s"),
    "K.9.7.3": ([(0.5, R3, 1, "0.289"), (1.8, 2, 1, "0.9"), (0.056, R3, 1, "0.032"), (1.25, R3, 1, "0.722"),
                 (1, R3, 1, "0.577")], "1.322", None, "hPa"),
    "K.9.8.3": ([(0.05, R3, 1, "0.029"), (0.055, 2, 1, "0.028"), (0.02, R3, 1, "0.012"), (0.13, R3, 1, "0.075"),
                 (0.2, R3, 1, "0.115")], "0.144", None, "K"),
    "K.9.10": ([(0.207, 1, 0.998, "0.207"), (1.322, 1, 0.012, "0.016"), (0.144, 1, 0.043, "0.006"),
                (0.18, 1, 1, "0.18")], "0.275", "0.55", "L/s"),
    "K.10.8": ([(0.0051, 1, 1, "0.00510"), (0.005, R3, 1, "0.00289"), (0.015, 2, 1, "0.00750"),
                (0.0023, R3, 1, "0.00135"), (0.001, R3, 1, "0.00058"), (10, R3, 3.6e-5, "0.00021")],
               "0.00963", "0.019", "mm"),
    "K.11.9": ([(0.05, R3, 1, "0.02887"), (0.005, R3, 1, "0.00289"), (0.024, 2, 1, "0.012"),
                (0.005, R3, 1, "0.00289"), (0.0080, R3, 1, "0.00462"), (0.048, R3, 1, "0.02771"),
                (0.00123, 1, 1, "0.00123")], "0.04225", "0.08449", "degC"),
    "K.11.17": ([(0.05, R3, 1, "0.02887"), (0.08449, 2, 1, "0.04225"), (0.012, R3, 1, "0.00693"),
                 (0.0047, R3, 1, "0.00269"), (0.1, R3, 1, "0.05774"), (0.004, R3, 1, "0.00231"),
                 (0.038, 1, 1, "0.038")], "0.08638", "0.17276", "degC"),
    "L.3.12 relative": ([(2.8, 2, 1, "1.40"), (8.0, R3, 1, "4.62"), (2.5, 1, 1, "2.5")], "5.44", "10.9", "ppm"),
    "L.3.12 absolute": ([(0.5, 2, 1, "0.25"), (2.0, R3, 1, "1.15"), (1.0, R3, 1, "0.58"), (1.0, R3, 1, "0.58"),
                         (0.5, R3, 1, "0.29")], "1.46", "2.9", "uV"),
    "L.3 at 0.95 V": ([(2.8 * 0.95, 2, 1, "1.33"), (8.0 * 0.95, R3, 1, "4.39"), (2.5 * 0.95, 1, 1, "2.38"),
                       (0.5, 2, 1, "0.25"), (2.0, R3, 1, "1.15"), (1.0, R3, 1, "0.58"), (1.0, R3, 1, "0.58"),
                       (0.5, R3, 1, "0.29")], "5.37", "10.73", "uV"),
}


def places(s):
    return max(0, -Decimal(s).as_tuple().exponent)


def agrees(x, s):
    """x equals the printed s at the digits of s."""
    return abs(abs(x) - abs(float(s))) <= 0.5 * 10 ** -places(s) * (1 + 1e-9)


def rss(v):
    return sqrt(sum(x * x for x in v))


results = {}
print("Summary tables: u_c from limit / divisor x c_i, from the printed u_i column, and as printed")
for name, (rows, uc, U, unit) in TABLES.items():
    exact = rss([v / d * c for v, d, c, _ in rows])
    printed = rss([float(p) for *_, p in rows])
    odd = [(i + 1, v / d * c, p) for i, (v, d, c, p) in enumerate(rows) if not agrees(v / d * c, p)]
    ok_uc = agrees(exact, uc) or agrees(printed, uc)
    ok_U = U is None or agrees(2 * exact, U) or agrees(2 * printed, U)
    results[name] = (exact, printed, ok_uc, ok_U, odd)
    line = f"  {name:16s} {exact:.6g} | {printed:.6g} | {uc} {unit}" + ("" if ok_uc else "   <- does not follow")
    if U:
        line += f";  U: {2 * exact:.6g} | {2 * printed:.6g} | {U}" + ("" if ok_U else "   <- does not follow")
    print(line)
    for i, x, p in odd:
        print(f"      row {i}: {x:.6g} from the printed limit, divisor and c_i; printed {p}")

print("\nK.7.20 with the rows of Editions 3 and 4 (c_i = 38.6 and 26.1 uV/degC)")
old = [(0.641, 1, 38.6, "24.7"), (5.0, R3, 1, "2.89"), (2.0, 2, 1, "1.0"), (2.0, R3, 1, "1.155"),
       (0.1, R3, 26.1, "1.48"), (1.6, 1, 1, "1.6"), (0.5, R3, 1, "0.29"), (0.3, R3, 38.6, "6.686")]
old_exact = rss([v / d * c for v, d, c, _ in old])
old_printed = rss([float(p) for *_, p in old])
print(f"  u_c {old_exact:.4f} | {old_printed:.4f} uV, U {2 * old_exact:.4f} | {2 * old_printed:.4f} uV; "
      "printed in Editions 3 to 6: 25.9 and 51.9 uV")
k7_exact, k7_printed = results["K.7.20"][:2]
print(f"  rows of Editions 5 and 6: u_c {k7_exact:.4f} | {k7_printed:.4f} uV, U {2 * k7_exact:.4f} | "
      f"{2 * k7_printed:.4f} uV; reported +/-52 uV either way")
print(f"  u_i of the first row: 0.641 x 38.5 = {0.641 * 38.5:.3f}, 0.641 / 0.026 = {0.641 / 0.026:.3f}; printed 24.65")
scaled, by_sens = 36248 * 1000 / 1000.5, 36248 - 0.5 * 38.5
print(f"  EMF at 1000 degC: by scaling (K.7.15) {scaled:.2f} uV, with 38.5 uV/degC {by_sens:.2f} uV, "
      f"difference {scaled - by_sens:.2f} uV")

print("\nK.8: the mass term 7.3 ppm")
rows8 = TABLES["K.8.16"][0]
rect = rss([(v / R3 if i == 3 else v / d) * c for i, (v, d, c, _) in enumerate(rows8)])
k8 = results["K.8.16"][0]
print(f"  relative value: (10 + 10 + 50 + 50) mg / 16.449 39 kg = {120e-6 / 16.44939 * 1e6:.3f} ppm")
print(f"  as an expanded uncertainty, k = 2 (K.8.16): u_c {k8:.3f} ppm, U {2 * k8:.2f} ppm")
print(f"  as the semi-range of a rectangular distribution (K.8.5.1): u {7.3 / R3:.3f} ppm, u_c {rect:.3f} ppm, "
      f"U {2 * rect:.2f} ppm; reported +/-86 ppm either way")

print("\nK.9: sensitivity coefficients from the values of K.9.11")
Qm, Pm, Tm, Ps, Ts = 6.25 * 6.0 - 24.95, 1018.0, 295.1, 1013.25, 293.15
Qs = Qm * (Pm / Ps) * (Ts / Tm)
print(f"  Q_m {Qm:.2f}, Q_s {Qs:.4f} L/s; c_Qm {Pm / Ps * Ts / Tm:.4f}, c_Pm {Qs / Pm:.5f}, c_Tm {-Qs / Tm:.5f} "
      "(printed 0.998, 0.012, -0.043)")

print("\nK.10 and K.11: drift entries")
d10, d11 = (0.002 + 0.004 + 0.001) / 3, (0.003 + 0.007 + 0.004) / 3
print(f"  K.10.8: {d10:.5f} / sqrt(3) = {d10 / R3:.5f} mm (printed limit 0.0023, u_i 0.00135)")
print(f"  K.11.17: {d11:.5f} / sqrt(3) = {d11 / R3:.5f} degC (printed limit 0.0047, u_i 0.00269)")

if "--check" in sys.argv:
    bad = sorted(n for n, r in results.items() if not (r[2] and r[3]))
    # The tables whose printed totals follow neither from the printed limits nor from the printed u_i column.
    assert bad == ["K.11.17", "K.5.9", "K.7.20"], bad
    assert f"{results['K.5.9'][1]:.3f}" == "0.153" and f"{2 * results['K.5.9'][1]:.3f}" == "0.305"
    assert f"{k7_printed:.2f}" == "25.84" and f"{k7_exact:.2f}" == "25.87" and f"{2 * k7_printed:.1f}" == "51.7"
    assert f"{old_exact:.2f}" == "25.93" and f"{2 * old_exact:.1f}" == "51.9"
    assert f"{k8:.1f}" == "43.0" and f"{rect:.1f}" == "43.1" and round(2 * k8) == round(2 * rect) == 86
    assert f"{results['K.11.17'][0]:.5f}" == "0.08635" and f"{2 * results['K.11.17'][0]:.2f}" == "0.17"
    assert f"{scaled:.1f}" == "36229.9" and f"{by_sens:.2f}" == "36228.75"
    assert f"{-Qs / Tm:.4f}" == "-0.0424"
    print("\ncheck: all statements of the research log on these tables hold")
