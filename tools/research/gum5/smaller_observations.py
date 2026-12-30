"""JCGM GUM-5:2026: checks for the list of smaller observations on Examples 1, 4, 5, 9, 10 and 11 (research
log D168). Each block recomputes, from the data printed in the document, the values that the list gives.

Example 1  u(pH_X) of 1.8.1 and 1.9.1 with the standard uncertainties of the pH standards, or of the three
           potentials, set to zero (1.10.2.2), and with fully correlated standards (1.10.3.5).
Example 4  y_H2O and the correlation matrix of 4.3.6.9 with Tables 4.2 to 4.4, with u(r_j) = 2 mg, and with
           1.85 umol/mol of H2O in the carbon dioxide gas.
Example 5  the total of Table 5.2 from Table 5.1, and the budget of Table 5.3.
Example 9  nu_eff of the weighted least-squares estimate and the interval for nu_eff = 13.31 and 14.
Example 10 the acceptance limit at which the global producer's risk is 0.1 % (10.6.3.4).
Example 11 RMSR and AIC, AICc, BIC of Table 11.1 with the formulas as stated in 11.3.8 and 11.3.9, for both
           normalisations of the curve parameter, and the relation between the printed columns RMSR and AIC.

Run: python3 -I tools/research/gum5/smaller_observations.py (numpy, scipy; about half a minute).
"""
import numpy as np
from scipy import integrate, optimize, stats

print("== Example 1 (pH)")
EX, ES1, ES2 = -1.875, 6.15, -26.35
q = (EX - ES1) / (ES2 - ES1)
print(" 1.8.1: pH_X %.4f" % (6.8640 + q * (7.4157 - 6.8640)))
def u18(uE=(0.0250, 0.0289, 0.0289), uS=(0.0051, 0.0051), rho=0.0):
    b = (7.4157 - 6.8640) / (ES2 - ES1)
    vE = b * b * (uE[0] ** 2 + (1 - q) ** 2 * uE[1] ** 2 + q ** 2 * uE[2] ** 2)
    vS = (1 - q) ** 2 * uS[0] ** 2 + q ** 2 * uS[1] ** 2 + 2 * rho * q * (1 - q) * uS[0] * uS[1]
    return np.sqrt(vE + vS)
print(" 1.8.1: u %.4f; standards' u = 0: %.4f; potentials' u = 0: %.4f; standards fully correlated: %.4f"
      % (u18(), u18(uS=(0, 0)), u18(uE=(0, 0, 0)), u18(rho=1.0)))
def ph19(x):
    TX, EX_, E1, E2, a1, a2, b1, b2 = x                      # a: 25 C (S1, S2), b: 20 C (S1, S2)
    qq = (EX_ - E1) / (E2 - E1); p25 = a1 + qq * (a2 - a1); p20 = b1 + qq * (b2 - b1)
    return p25 + (TX - 25) / (20 - 25) * (p20 - p25)
x0 = np.array([23.7, EX, ES1, ES2, 6.8640, 7.4157, 6.8796, 7.4323])
u0 = np.array([0.0058, 0.025, 0.029, 0.029, 0.0051, 0.0051, 0.0051, 0.0051])
c = np.array([(ph19(x0 + np.eye(8)[i] * 1e-6) - ph19(x0 - np.eye(8)[i] * 1e-6)) / 2e-6 for i in range(8)])
def u19(u, correlated=False):
    V = np.diag(u ** 2)
    if correlated:                                           # each standard: 20 C and 25 C fully correlated
        V[4, 6] = V[6, 4] = u[4] * u[6]; V[5, 7] = V[7, 5] = u[5] * u[7]
    return np.sqrt(c @ V @ c)
no_std = u0.copy(); no_std[4:] = 0; no_pot = u0.copy(); no_pot[1:4] = 0
print(" 1.9.1: pH_X %.4f; independent inputs: u %.4f, standards' u = 0: %.4f, potentials' u = 0: %.4f"
      % (ph19(x0), u19(u0), u19(no_std), u19(no_pot)))
print("        standards correlated between the temperatures: u %.4f, potentials' u = 0: %.4f"
      % (u19(u0, True), u19(no_pot, True)))

print("== Example 4 (gas mixture)")
comp = ['Ar', 'CH4', 'CO', 'CO2', 'H2', 'H2O', 'N2', 'O2']
nu_at = {'Ar': [0, 0, 0, 0, 1], 'CH4': [4, 1, 0, 0, 0], 'CO': [0, 1, 0, 1, 0], 'CO2': [0, 1, 0, 2, 0], 'H2': [2, 0, 0, 0, 0],
         'H2O': [2, 0, 0, 1, 0], 'N2': [0, 0, 2, 0, 0], 'O2': [0, 0, 0, 2, 0]}
AW = [(1.00784, 1.00811), (12.0096, 12.0116), (14.00643, 14.00728), (15.99903, 15.99977), (39.792, 39.963)]
def ex4(label, ur=None, h2o1=1.9):
    imp1 = {'CH4': (0.10, 0.06), 'CO': (0.5, 0.3), 'H2O': (h2o1, 0.1), 'N2': (4.3, 2.1), 'O2': (5.3, 2.6)}
    imp2 = {'Ar': (5.0, 3.0), 'CH4': (0.008, 0.005), 'CO': (0.015, 0.009), 'CO2': (0.010, 0.006), 'H2': (0.025, 0.015),
            'H2O': (0.010, 0.006), 'O2': (0.005, 0.003)}
    r = [(-152.0243, 0.0005), (93.4951, 0.0008), (717.2740, 0.0007)]
    if ur is not None: r = [(v, ur) for v, _ in r]
    xv = [v for v, _ in r] + [(a + b) / 2 for a, b in AW] + [v * 1e-6 for v, _ in imp1.values()] + [v * 1e-6 for v, _ in imp2.values()]
    uv = [s for _, s in r] + [(b - a) / np.sqrt(12) for a, b in AW] + [s * 1e-6 for _, s in imp1.values()] + [s * 1e-6 for _, s in imp2.values()]
    k1, k2 = list(imp1), list(imp2)
    def f(x):
        r0, r1, r2 = x[0:3]; Av = np.array(x[3:8]); i1 = x[8:13]; i2 = x[13:20]
        M = {cc: np.dot(nu_at[cc], Av) for cc in comp}
        x1 = {cc: 0.0 for cc in comp}; x2 = {cc: 0.0 for cc in comp}
        for cc, v in zip(k1, i1): x1[cc] = v
        for cc, v in zip(k2, i2): x2[cc] = v
        x1['CO2'] = 1 - sum(i1); x2['N2'] = 1 - sum(i2)
        MP1 = sum(x1[cc] * M[cc] for cc in comp); MP2 = sum(x2[cc] * M[cc] for cc in comp)
        n = {cc: (r1 - r0) * x1[cc] / MP1 + (r2 - r1) * x2[cc] / MP2 for cc in comp}; nt = sum(n.values())
        return np.array([n[cc] / nt * 1e6 for cc in comp])
    xv = np.array(xv); uv = np.array(uv); y = f(xv); J = np.zeros((8, len(xv)))
    for i in range(len(xv)):
        e = np.zeros(len(xv)); e[i] = uv[i] * 1e-3; J[:, i] = (f(xv + e) - f(xv - e)) / (2 * e[i])
    V = J @ np.diag(uv ** 2) @ J.T; s = np.sqrt(np.diag(V)); R = V / np.outer(s, s); ix = {cc: i for i, cc in enumerate(comp)}
    print(" %s: y_H2O %.4f, u(y_CO2) %.2f, u(y_N2) %.2f; r(Ar,N2) %+.3f, r(CO2,N2) %+.3f, r(CO2,O2) %+.3f, r(Ar,CO2) %+.3f"
          % (label, y[ix['H2O']], s[ix['CO2']], s[ix['N2']], R[ix['Ar'], ix['N2']], R[ix['CO2'], ix['N2']],
             R[ix['CO2'], ix['O2']], R[ix['Ar'], ix['CO2']]))
ex4("Tables 4.2 to 4.4"); ex4("u(r_j) = 2 mg", ur=0.002); ex4("H2O in the CO2 gas 1.85", h2o1=1.85)
print(" printed: y_H2O 0.379, u 5 and 5; -0.50, -0.86, -0.08, 0.04")

print("== Example 5 (greenhouse gas inventory)")
A = [56317.0920] * 3 + [67.1856] * 3; UA = [38.6, 1.6, 1.6, 50.7, 1.6, 1.6]
F = [2.0438e-2, 3.5368e-6, 3.0984e-6, 1.9127e-2, 4.8654e-5, 3.3578e-7]; UF = [2.7, 80.0, 216.3, 2.0, 80.0, 216.3]
sc = [11 / 3, 25, 298, 11 / 3, 25, 298]
E = [s_ * a * f_ for s_, a, f_ in zip(sc, A, F)]
con = [e * np.hypot(ua, uf) / 100 / 1.96 for e, ua, uf in zip(E, UA, UF)]
print(" from Table 5.1: E1 %.4f kt, total %.4f kt (Table 5.2: 1150.9806 and 4282.0409); F1 for 1150.9806 kt: %.5e"
      % (A[0] * F[0], sum(E), 1150.9806 / A[0]))
print(" budget:", " ".join("%.4f" % v for v in con), "u %.2f (Table 5.3: 833.1844 ... 835.16)" % np.sqrt(sum(v * v for v in con)))

print("== Example 9 (torque)")
x = np.array([0.101, 0.201, 0.305, 0.501, 1.001, 3.000, 4.001, 5.007]); y = np.array([0.0950, 0.1966, 0.3016, 0.4983, 1.0083, 3.0266, 4.0466, 5.0666])
sd = np.array([0.0055, 0.0052, 0.0041, 0.0041, 0.0098, 0.0082, 0.0121, 0.0379]); n = np.array([6, 6, 6, 6, 6, 6, 6, 3])
for label, uu in (("u = s/sqrt(n), Table 9.1", sd / np.sqrt(n)), ("u of Table 9.2", np.array([0.0022, 0.0021, 0.0017, 0.0017, 0.0040, 0.0033, 0.0049, 0.0219]))):
    w = 1 / uu ** 2; b = (w * x * y).sum() / (w * x * x).sum(); ui = w * x * uu / (w * x * x).sum(); uc = np.sqrt((ui ** 2).sum())
    ne = uc ** 4 / (ui ** 4 / (n - 1)).sum()
    print(" WLS, %s: nu_eff %.2f;" % (label, ne), "; ".join("nu %.2f: [%.6f, %.6f]" % (v, b - stats.t.ppf(0.975, v) * uc, b + stats.t.ppf(0.975, v) * uc) for v in (ne, 14)))
print(" printed: nu_eff 14, [1.0069, 1.0101]")

print("== Example 10 (suspended particulate matter)")
g0 = lambda r: stats.lognorm.pdf(r, 0.434, scale=np.exp(-2.325)); TU = 0.2
joint = lambda rh, r: g0(r) * stats.norm.pdf(rh, r, 0.07 * rh)          # as in the code of 10.6.3.1
def dbl(rlo, rhi, hlo, hhi):
    inner = lambda r: integrate.quad(lambda rh: joint(rh, r), hlo, hhi, limit=200, points=[r] if hlo < r < hhi else None)[0]
    return integrate.quad(inner, rlo, rhi, limit=200, points=[TU] if rlo < TU < rhi else None)[0]
C = 1 / dbl(1e-9, 3.0, 1e-9, 3.0)
risk_p = lambda AU: C * dbl(1e-9, TU, AU, 3.0); risk_c = lambda AU: C * dbl(TU, 3.0, 1e-9, AU)
for AU in (0.17, 0.20, 0.22, 0.223):
    print(" A_U %.3f: consumer's risk %.4f %%, producer's risk %.4f %%" % (AU, 100 * risk_c(AU), 100 * risk_p(AU)))
print(" producer's risk 0.1 %% at A_U = %.4f mg/m3" % optimize.brentq(lambda a: risk_p(a) - 0.001, 0.215, 0.235, xtol=1e-5))

print("== Example 11 (area of a tumour section)")
G = ["................", "................", "..#######.......", "..#.....#####...", "..#.........#...", "..#.........#...",
     "..#........##...", "..#......###....", "..##....##......", "...#....#.......", "...##..##.......", "....####........", "................"]
cells = {(i + 1, 14 - j) for j, row in enumerate(G) for i, ch in enumerate(row) if ch == '#'}
path = [(3, 12)]; left = set(cells) - {(3, 12)}
while left:
    px, py = path[-1]; nb = [(px + 1, py), (px, py - 1), (px - 1, py), (px, py + 1)]
    if len(path) == 1: nb = [(4, 12)]
    cand = [p for p in nb if p in left] or [p for p in [(px + 1, py - 1), (px - 1, py - 1), (px - 1, py + 1), (px + 1, py + 1)] if p in left]
    if not cand: break
    path.append(cand[0]); left.discard(cand[0])
assert len(path) == 38
P = np.array(path, float); m = 38
def ssq(deg, closed):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = d / (d[-1] + np.hypot(*(P[0] - P[-1]))) if closed else d / d[-1]
    cols = [np.ones_like(t)]
    for r in range(1, deg + 1): cols += [np.cos(2 * np.pi * r * t), np.sin(2 * np.pi * r * t)]
    M = np.array(cols).T
    bx, *_ = np.linalg.lstsq(M, P[:, 0], rcond=None); by, *_ = np.linalg.lstsq(M, P[:, 1], rcond=None)
    return ((P[:, 0] - M @ bx) ** 2).sum() + ((P[:, 1] - M @ by) ** 2).sum()
printed = {1: (0.96, 38), 2: (0.63, 23), 3: (0.60, 25), 4: (0.43, 23), 5: (0.43, 27), 6: (0.39, 30), 7: (0.40, 33), 8: (0.39, 37),
           9: (0.40, 41), 10: (0.41, 45), 11: (0.43, 49), 12: (0.44, 52), 13: (0.44, 56), 14: (0.40, 59), 15: (0.37, 63)}
for closed in (True, False):
    rows = []
    for deg in range(1, 16):
        S = ssq(deg, closed); N = 2 * m; k = 4 * deg + 2; chi = 12 * S             # 1/u0^2 = 12
        rows.append((deg, S, np.sqrt(chi / (N - k)), chi + 2 * k, chi + 2 * k + 2 * k * (k + 1) / (N - k - 1), chi + k * np.log(N)))
    print(" curve parameter normalised %s:" % ("with the closing chord" if closed else "by t_m, as 11.3.8 writes it"))
    print("   RMSR by (11.5), n = 1..15:", " ".join("%.2f" % r[2] for r in rows))
    print("   smallest AIC at n = %d, AICc at n = %d, BIC at n = %d (printed: n = 2 for the three)"
          % tuple(min(rows, key=lambda r: r[j])[0] for j in (3, 4, 5)))
    print("   unweighted, sqrt(S/(m - 2n - 1)), n = 1..8:", " ".join("%.2f" % np.sqrt(r[1] / (m - 2 * r[0] - 1)) for r in rows[:8]))
print(" printed RMSR, n = 1..8:", " ".join("%.2f" % printed[d][0] for d in range(1, 9)))
print(" from the printed table alone, RMSR^2 (m - 2n - 1) + 2(2n + 1):", " ".join("%.1f" % (printed[d][0] ** 2 * (m - 2 * d - 1) + 2 * (2 * d + 1)) for d in range(1, 16)))
print(" printed AIC:                                                 ", " ".join(str(printed[d][1]) for d in range(1, 16)))
