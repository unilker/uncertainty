"""JCGM GUM-5:2026: values for two observations on method, Examples 2 and 10 (research log F79, F80, D150, D169).

Example 2   nu_eff of u(m_E) from Table 2.1 by the Welch-Satterthwaite formula (G.2b), by eq. (2.3) as printed,
            by eq. (26) of Willink (Metrologia 44 (2007) 340) for the four inputs, and by Result 1 of that paper
            (A_E and A_ISE, estimated from the same three runs, as one component with two degrees of freedom)
            followed by eq. (26); coverage factors, expanded uncertainties and intervals; the width of the Monte
            Carlo interval of Table 2.3 relative to that of each interval.
Example 10  the integral over the measured value of the normal factor of the joint PDF of 10.6.3.1; global risks
            with a standard deviation of 0.07 times the measured value (as printed) and of 0.07 times the true
            value; specific risks with the posterior of 10.6.4.3 and with the normal distribution alone; the prior
            near T_U.

Run: python3 -I tools/research/gum5/method_observations.py (numpy, scipy; about two minutes).
"""
import numpy as np
from scipy import integrate, stats

print("== Example 2 (benzo[a]pyrene)")
f, mI, AE, AI = 0.616, 0.2455, 85114.0, 917546.0                          # Table 2.1
u = np.array([0.017, 0.0036, 9564.0, 44492.0]); nu = np.array([9.0, np.inf, 2.0, 2.0])
m = f * mI * AE / AI                                                      # model (2.1)
c = np.array([m / f, m / mI, m / AE, -m / AI])
R = np.eye(4); R[0, 1] = R[1, 0] = -3.3e-5 / (u[0] * u[1]); R[2, 3] = R[3, 2] = -2.03e8 / (u[2] * u[3])
V = np.outer(u, u) * R; u2 = c @ V @ c
a = np.array([sum(c[i] * c[j] * R[i, j] * u[i] * u[j] for j in range(4)) for i in range(4)])     # u2 = sum(a)
g2b = u2 ** 2 / sum((c[i] * u[i]) ** 4 / nu[i] for i in range(4))
e23 = u2 ** 2 / sum(sum(R[i, j] ** 2 * c[i] ** 2 * c[j] ** 2 * u[i] ** 2 * u[j] ** 2 for j in range(4)) / nu[i] for i in range(4))
e26 = u2 ** 2 / sum(a[i] ** 2 / nu[i] for i in range(4))
areas = c[2:] @ V[2:, 2:] @ c[2:]
r1 = u2 ** 2 / (areas ** 2 / 2 + a[0] ** 2 / nu[0])
print(" m_E %.5f ng, u(m_E) %.5f ng; r(f, m_ISE) %.2f, r(A_E, A_ISE) %.2f; share of the two areas in u2: %.1f %%"
      % (m, np.sqrt(u2), R[0, 1], R[2, 3], 100 * areas / u2))
for label, v in (("G.2b", g2b), ("eq. (2.3) as printed", e23), ("eq. (26) of the paper, four inputs", e26),
                 ("Result 1 of the paper, then eq. (26)", r1)):
    k = stats.t.ppf(0.975, v); U = k * np.sqrt(u2)
    print(" %-37s nu_eff %.2f, k %.2f, U %.4f ng, [%.4f, %.4f] ng; Monte Carlo interval of Table 2.3 %.1f times as wide"
          % (label, v, k, U, m - U, m + U, 0.032 / (2 * U)))
print(" printed: nu_eff 4.8, k 2.6, U 0.0052 ng, [0.009, 0.019] ng; Monte Carlo interval [~0, 0.032] ng, 3.2 times")

print("== Example 10 (suspended particulate matter)")
mu, s, TU, ur = -2.325, 0.434, 0.2, 0.07
g0 = lambda r: stats.lognorm.pdf(r, s, scale=np.exp(mu))
for r in (0.05, 0.1, 0.2):
    print(" integral over the measured value of N(measured; true, (0.07 measured)^2) at true = %.2f: %.6f"
          % (r, integrate.quad(lambda rh: stats.norm.pdf(rh, r, ur * rh), 1e-9, 3, points=[r])[0]))
def glob(AU, printed):
    P = lambda rh, r: g0(r) * stats.norm.pdf(rh, r, ur * (rh if printed else r))
    C = integrate.dblquad(P, 1e-9, 3, 1e-9, 3, epsabs=1e-12)[0]
    return C, integrate.dblquad(P, TU, 3, 1e-9, AU, epsabs=1e-12)[0] / C, integrate.dblquad(P, 1e-9, TU, AU, 3, epsabs=1e-12)[0] / C
for printed in (True, False):
    for AU in (0.17, 0.20, 0.22):
        C, rc, rp = glob(AU, printed)
        print(" s.d. 0.07 x %s, A_U %.2f: integral of the joint PDF %.6f, consumer's risk %.4f %%, producer's risk %.4f %%"
              % ("measured value" if printed else "true value    ", AU, C, 100 * rc, 100 * rp))
print(" printed: 0.002 % and 5.8 % (0.17); 0.5 % and 0.9 % (0.20); 1.7 % and smaller than 0.1 % (0.22)")
def spec(rh, consumer, prior):
    P = (lambda r: g0(r) * stats.norm.pdf(rh, r, ur * rh)) if prior else (lambda r: stats.norm.pdf(rh, r, ur * rh))
    num = integrate.quad(P, TU, 5)[0] if consumer else integrate.quad(P, 0, TU, points=[rh] if rh < TU else None)[0]
    return num / integrate.quad(P, 0, 5, points=[rh])[0]
print(" specific consumer's risk, posterior of 10.6.4.3 | normal distribution alone:")
for rh in (0.17, 0.18, 0.19, 0.20):
    print("   measured %.3f: %6.2f %% | %6.2f %%" % (rh, 100 * spec(rh, True, True), 100 * spec(rh, True, False)))
print(" specific producer's risk, posterior of 10.6.4.3 | normal distribution alone:")
for rh in (0.20, 0.21, 0.22, 0.225, 0.23, 0.24):
    print("   measured %.3f: %6.2f %% | %6.2f %%" % (rh, 100 * spec(rh, False, True), 100 * spec(rh, False, False)))
print(" printed (10.7.2): producer's risk about 11 % at 0.225")
print(" prior: probability above T_U %.2f %%; density at 0.19 over density at 0.23: %.2f"
      % (100 * (1 - stats.lognorm.cdf(TU, s, scale=np.exp(mu))), g0(0.19) / g0(0.23)))
