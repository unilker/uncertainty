"""Exact reference values of the analytical Monte Carlo test suite (core/tests/analytical_mcm.rs).

    python3 tools/research/analytical_reference.py

Prints, for every case of the suite, the mean, the standard deviation, the 2.5 % and 97.5 % quantiles and, where it
is unique, the shortest 95 % interval, computed from closed forms or by numerical integration with SciPy. The
program is not used. The values are entered as literals in the Rust test; this script is the record of where they
come from. Needs numpy and scipy.
"""
import math
from math import comb, factorial

from scipy import integrate, optimize, stats

P = 0.95
S3 = math.sqrt(3)


def shortest(dist, lo_hint=None):
    """Shortest interval of probability P of a unimodal scipy distribution: equal densities at the endpoints."""
    def length(a_prob):
        return dist.ppf(a_prob + P) - dist.ppf(a_prob)
    res = optimize.minimize_scalar(length, bounds=(1e-12, 1 - P - 1e-12), method="bounded", options={"xatol": 1e-14})
    return dist.ppf(res.x), dist.ppf(res.x + P)


def irwin_hall_quantile(p, n=4, half=S3):
    def cdf(x):
        t = (x + n * half) / (2 * half)
        return sum((-1) ** k * comb(n, k) * max(t - k, 0.0) ** n for k in range(n + 1)) / factorial(n)
    return optimize.brentq(lambda x: cdf(x) - p, -n * half, n * half, xtol=1e-14)


def weighted_chi2_quantile(p, w1=1.9, w2=0.1):
    """Quantile of w1 Z1² + w2 Z2² (Z standard normal): X1² + X2² with r = 0.9, eigenvalues 1.9 and 0.1."""
    def cdf(y):
        lim = math.sqrt(y / w2)
        f = lambda z: stats.chi2.cdf((y - w2 * z * z) / w1, 1) * stats.norm.pdf(z)
        return 2 * integrate.quad(f, 0, min(lim, 12), epsabs=1e-14, epsrel=1e-13, limit=500)[0]
    return optimize.brentq(lambda y: cdf(y) - p, 1e-9, 80, xtol=1e-13)


def trapezoid_quantile(p, a=1.0, beta=0.5):
    """Symmetric trapezoid on [−a, a] with top semi-width βa: quantile by the piecewise CDF."""
    h = 1 / (a * (1 + beta))                           # height of the density
    edge = 0.5 * h * a * (1 - beta)                    # probability of one sloping part
    q = min(p, 1 - p)
    if q <= edge:
        x = -a + math.sqrt(2 * q * a * (1 - beta) / h)
    else:
        x = -beta * a + (q - edge) / h
    return x if p <= 0.5 else -x


def rectangle_factor_bivariate_normal(rho):
    """k with Pr(|Z1| ≤ k, |Z2| ≤ k) = P for a standard bivariate normal with correlation ρ."""
    mvn = stats.multivariate_normal(mean=[0, 0], cov=[[1, rho], [rho, 1]])

    def prob(k):
        return mvn.cdf([k, k]) - mvn.cdf([-k, k]) - mvn.cdf([k, -k]) + mvn.cdf([-k, -k])
    if rho == 0:
        return stats.norm.ppf((1 + math.sqrt(P)) / 2)

    def prob_quad(k):                                  # one-dimensional integral, more accurate than mvn.cdf
        s = math.sqrt(1 - rho * rho)
        f = lambda z: stats.norm.pdf(z) * (stats.norm.cdf((k - rho * z) / s) - stats.norm.cdf((-k - rho * z) / s))
        return integrate.quad(f, -k, k, epsabs=1e-14, epsrel=1e-13)[0]
    k = optimize.brentq(lambda k: prob_quad(k) - P, 1.5, 3.5, xtol=1e-13)
    assert abs(prob(k) - P) < 1e-4
    return k


def circle_in_square_factor(half=S3):
    """k with Pr(X1² + X2² ≤ k²) = P for independent rectangular X on [−√3, √3] (standard deviation 1)."""
    def prob(k):
        if k <= half:
            return math.pi * k * k / (4 * half * half)
        f = lambda x: 2 * min(math.sqrt(max(k * k - x * x, 0.0)), half)
        return integrate.quad(f, -half, half, epsabs=1e-14, epsrel=1e-13, points=[-math.sqrt(k * k - half * half),
                                                                                    math.sqrt(k * k - half * half)])[0] \
            / (4 * half * half)
    return optimize.brentq(lambda k: prob(k) - P, 1.0, half * math.sqrt(2), xtol=1e-13)


def main():
    z = stats.norm.ppf(0.975)
    rows = []

    def row(name, mean, sd, lo, hi, short=None):
        rows.append((name, mean, sd, lo, hi, short))

    row("A sum of four N(0, 1)", 0.0, 2.0, -2 * z, 2 * z, (-2 * z, 2 * z))
    row("B sum of four R(−√3, √3)", 0.0, 2.0, irwin_hall_quantile(0.025), irwin_hall_quantile(0.975),
        (irwin_hall_quantile(0.025), irwin_hall_quantile(0.975)))
    ln = stats.lognorm(s=0.5)
    row("C exp(X), X ~ N(0, 0.5²)", math.exp(0.125), math.sqrt((math.exp(0.25) - 1) * math.exp(0.25)),
        math.exp(-0.5 * z), math.exp(0.5 * z), shortest(ln))
    row("D X1² + X2², N(0, 1)", 2.0, 2.0, -2 * math.log(0.975), -2 * math.log(0.025), (0.0, -2 * math.log(0.05)))
    row("E X1 − X2, r = 0.9", 0.0, math.sqrt(0.2), -math.sqrt(0.2) * z, math.sqrt(0.2) * z,
        (-math.sqrt(0.2) * z, math.sqrt(0.2) * z))
    t5 = stats.t.ppf(0.975, 5)
    row("F t, ν = 5", 0.0, math.sqrt(5 / 3), -t5, t5, (-t5, t5))
    row("G arc sine on [−1, 1]", 0.0, math.sqrt(0.5), -math.sin(0.475 * math.pi), math.sin(0.475 * math.pi))
    row("H triangular on [−1, 1]", 0.0, math.sqrt(1 / 6), -(1 - math.sqrt(0.05)), 1 - math.sqrt(0.05),
        (-(1 - math.sqrt(0.05)), 1 - math.sqrt(0.05)))
    row("I X1·X2, N(1, 0.1²), N(2, 0.3²)", 2.0, math.sqrt(0.09 + 0.04 + 0.0009), None, None)
    row("J X1² + X2², r = 0.9", 2.0, math.sqrt(2 * (1.9 ** 2 + 0.1 ** 2)), weighted_chi2_quantile(0.025),
        weighted_chi2_quantile(0.975))
    row("K exponential, mean 2", 2.0, 2.0, -2 * math.log(0.975), -2 * math.log(0.025), (0.0, -2 * math.log(0.05)))
    g = stats.gamma(a=3, scale=2)
    row("L gamma, shape 3, scale 2", 6.0, math.sqrt(12), g.ppf(0.025), g.ppf(0.975), shortest(g))
    b = stats.beta(2, 5)
    row("M beta(2, 5) on [0, 1]", 2 / 7, math.sqrt(10 / (49 * 8)), b.ppf(0.025), b.ppf(0.975), shortest(b))
    row("N trapezoid on [−1, 1], β = 0.5", 0.0, math.sqrt(1.25 / 6), trapezoid_quantile(0.025),
        trapezoid_quantile(0.975), (trapezoid_quantile(0.025), trapezoid_quantile(0.975)))
    row("O curvilinear trapezoid, [−1, 1], d = 0.3", 0.0, math.sqrt(4 / 12 + 0.09 / 9), None, None)
    a = [1.0, 2.0, -1.0]
    r = [[1, 0.5, 0.3], [0.5, 1, -0.2], [0.3, -0.2, 1]]
    var = sum(a[i] * a[j] * r[i][j] for i in range(3) for j in range(3))
    row("P X1 + 2 X2 − X3, three correlated N(0, 1)", 0.0, math.sqrt(var), -math.sqrt(var) * z, math.sqrt(var) * z,
        (-math.sqrt(var) * z, math.sqrt(var) * z))
    row("Q X², X ~ N(3, 0.5²)", 9.25, math.sqrt(4 * 9 * 0.25 + 2 * 0.0625),
        *[stats.ncx2.ppf(p, 1, 36) * 0.25 for p in (0.025, 0.975)])

    for name, mean, sd, lo, hi, short in rows:
        f = lambda v: "—" if v is None else f"{v:.12g}"
        s = "—" if short is None else f"[{short[0]:.12g}, {short[1]:.12g}]"
        print(f"{name:44s} mean {f(mean):>16s}  sd {f(sd):>16s}  q [{f(lo)}, {f(hi)}]  shortest {s}")

    print("\nmultivariate coverage factors (p = 0.95)")
    print(f"  ellipsoid, 2 outputs, normal: {math.sqrt(stats.chi2.ppf(P, 2)):.12g}")
    print(f"  ellipsoid, 3 outputs, normal: {math.sqrt(stats.chi2.ppf(P, 3)):.12g}")
    print(f"  rectangle, 2 outputs, normal, r = 0:    {rectangle_factor_bivariate_normal(0):.12g}")
    print(f"  rectangle, 2 outputs, normal, r = −0.6: {rectangle_factor_bivariate_normal(-0.6):.12g}")
    print(f"  rectangle, 3 outputs, normal, r = 0:    {stats.norm.ppf((1 + P ** (1 / 3)) / 2):.12g}")
    print(f"  rectangle, 2 outputs, rectangular:      {S3 * math.sqrt(P):.12g}")
    print(f"  ellipsoid, 2 outputs, rectangular:      {circle_in_square_factor():.12g}")


if __name__ == "__main__":
    main()
