"""Effective degrees of freedom of JCGM GUM-5:2026 Example 2 by each formula (research log F79, D150).

Inputs: Table 2.1 of GUM-5 (estimates, standard uncertainties, degrees of freedom and the two covariances).
With t_i = c_i u(x_i) and a_ij = r_ij t_i t_j, so that u^2(y) = sum_ij a_ij:

  G.2b                 u^4 / sum_i t_i^4/nu_i                           GUM-5 eq. (2.2)
  eq. (2.3)            u^4 / sum_i sum_j a_ij^2 / nu_i                  GUM-5, as printed
  Willink eq. (26)     u^4 / sum_i (sum_j a_ij)^2 / nu_i                Metrologia 44 (2007) 340, Section 4.2
  Willink eq. (29)     (sum_i t_i^2)^2 / sum_i t_i^4/nu_i               the same paper, Result 3
  Lepek form           u^4 / sum_i sum_j a_ij^2 / sqrt(nu_i nu_j)       as quoted in Section 4.2.1 of the paper
  Result 1, eq. (26)   A_E and A_ISE combined into one component with nu = 2 (Section 4.1), then eq. (26)
  ensemble rule        the program: u^4 / (t_f^4/nu_f + u_E^4/2)

The last lines give eq. (2.3) and eq. (26) for two components with equal shares and a common nu, as multiples
of nu; for estimates from the same data the exact value is nu.

Run: python3 tools/research/review/f79_formulas.py
"""
import math

f, m, AE, AI = 0.616, 0.2455, 85114.0, 917546.0
u = [0.017, 0.0036, 9564.0, 44492.0]
nu = [9.0, math.inf, 2.0, 2.0]
cov_fm, cov_EI = -3.3e-5, -2.03e8
c = [AE / AI * m, f * AE / AI, f / AI * m, -f * AE / AI**2 * m]
n = 4
R = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
R[0][1] = R[1][0] = cov_fm / (u[0] * u[1])
R[2][3] = R[3][2] = cov_EI / (u[2] * u[3])
t = [c[i] * u[i] for i in range(n)]
A = [[R[i][j] * t[i] * t[j] for j in range(n)] for i in range(n)]
u2 = sum(map(sum, A))
block = A[2][2] + A[2][3] + A[3][2] + A[3][3]

values = {
    "G.2b": u2**2 / sum(t[i]**4 / nu[i] for i in range(n)),
    "eq. (2.3) of GUM-5, as printed": u2**2 / sum(sum(a * a for a in A[i]) / nu[i] for i in range(n)),
    "Willink eq. (26), four inputs": u2**2 / sum(sum(A[i])**2 / nu[i] for i in range(n)),
    "Willink eq. (29)": sum(x * x for x in t)**2 / sum(t[i]**4 / nu[i] for i in range(n)),
    "Lepek form": u2**2 / sum(A[i][j]**2 / math.sqrt(nu[i] * nu[j]) for i in range(n) for j in range(n)),
    "Willink Result 1, then eq. (26)": u2**2 / ((A[0][0] + A[0][1])**2 / nu[0] + block**2 / 2),
    "ensemble rule of the program": u2**2 / (t[0]**4 / nu[0] + block**2 / 2),
}
expected = {"G.2b": 5.20, "eq. (2.3) of GUM-5, as printed": 4.81, "Willink eq. (26), four inputs": 3.35,
            "Willink eq. (29)": 3.08, "Lepek form": 4.81, "Willink Result 1, then eq. (26)": 2.11,
            "ensemble rule of the program": 2.11}

print(f"m_E = {f * AE / AI * m:.5f} ng; u2 = {u2:.3e} ng2; r(f, m_ISE) = {R[0][1]:.2f}; r(A_E, A_ISE) = {R[2][3]:.2f}")
for name, x in values.items():
    assert abs(x - expected[name]) < 0.005, (name, x)
    print(f"{name:34s} nu_eff = {x:.3f}")
for r in (-0.5, 0.0, 0.5, 0.9):
    B = [[1.0, r], [r, 1.0]]
    s = sum(map(sum, B))
    printed = s**2 / sum(sum(b * b for b in row) for row in B)
    paper = s**2 / sum(sum(row)**2 for row in B)
    print(f"two equal components, r = {r:+.1f}: eq. (2.3) {printed:.2f} nu; eq. (26) {paper:.2f} nu; same data: 1 nu")
