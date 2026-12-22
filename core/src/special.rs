//! Special functions needed for uncertainty evaluation.
//!
//! All functions are implemented here (no external numerical library) so that
//! their accuracy can be documented and tested directly. Reference values used
//! in the unit tests were produced independently with SciPy 1.x
//! (`scipy.stats.t.ppf`, `scipy.special.erf`, ...); see
//! `docs/research/validation-matrix.md`.

use crate::error::UncError;
use std::f64::consts::PI;

const LANCZOS_G: f64 = 7.0;
const LANCZOS_COEF: [f64; 9] = [
    0.999_999_999_999_809_9,
    676.520_368_121_885_1,
    -1_259.139_216_722_402_8,
    771.323_428_777_653_1,
    -176.615_029_162_140_6,
    12.507_343_278_686_905,
    -0.138_571_095_265_720_12,
    9.984_369_578_019_572e-6,
    1.505_632_735_149_311_6e-7,
];

/// Natural logarithm of the gamma function, ln Γ(x), for x > 0
/// (Lanczos approximation, g = 7, n = 9; relative accuracy about 1e-15).
pub fn ln_gamma(x: f64) -> f64 {
    if x < 0.5 {
        // Reflection formula: Γ(x) Γ(1 − x) = π / sin(πx).
        PI.ln() - (PI * x).sin().abs().ln() - ln_gamma(1.0 - x)
    } else {
        let x = x - 1.0;
        let t = x + LANCZOS_G + 0.5;
        let mut a = LANCZOS_COEF[0];
        for (i, c) in LANCZOS_COEF.iter().enumerate().skip(1) {
            a += c / (x + i as f64);
        }
        0.5 * (2.0 * PI).ln() + (x + 0.5) * t.ln() - t + a.ln()
    }
}

const EPS: f64 = 1e-16;
const FPMIN: f64 = 1e-300;
const MAX_ITER: usize = 10_000;

/// Regularized lower incomplete gamma function P(a, x).
pub fn gamma_p(a: f64, x: f64) -> f64 {
    assert!(a > 0.0, "gamma_p requires a > 0");
    if x <= 0.0 {
        0.0
    } else if x < a + 1.0 {
        gamma_series(a, x)
    } else {
        1.0 - gamma_continued_fraction(a, x)
    }
}

/// Regularized upper incomplete gamma function Q(a, x) = 1 − P(a, x).
pub fn gamma_q(a: f64, x: f64) -> f64 {
    assert!(a > 0.0, "gamma_q requires a > 0");
    if x <= 0.0 {
        1.0
    } else if x < a + 1.0 {
        1.0 - gamma_series(a, x)
    } else {
        gamma_continued_fraction(a, x)
    }
}

fn gamma_series(a: f64, x: f64) -> f64 {
    let mut ap = a;
    let mut sum = 1.0 / a;
    let mut del = sum;
    for _ in 0..MAX_ITER {
        ap += 1.0;
        del *= x / ap;
        sum += del;
        if del.abs() < sum.abs() * EPS {
            break;
        }
    }
    sum * (-x + a * x.ln() - ln_gamma(a)).exp()
}

/// Modified Lentz evaluation of the continued fraction for Q(a, x).
fn gamma_continued_fraction(a: f64, x: f64) -> f64 {
    let mut b = x + 1.0 - a;
    let mut c = 1.0 / FPMIN;
    let mut d = 1.0 / b;
    let mut h = d;
    for i in 1..MAX_ITER {
        let an = -(i as f64) * (i as f64 - a);
        b += 2.0;
        d = an * d + b;
        if d.abs() < FPMIN {
            d = FPMIN;
        }
        c = b + an / c;
        if c.abs() < FPMIN {
            c = FPMIN;
        }
        d = 1.0 / d;
        let del = d * c;
        h *= del;
        if (del - 1.0).abs() < EPS {
            break;
        }
    }
    (-x + a * x.ln() - ln_gamma(a)).exp() * h
}

/// Error function erf(x).
pub fn erf(x: f64) -> f64 {
    if x == 0.0 {
        0.0
    } else if x > 0.0 {
        gamma_p(0.5, x * x)
    } else {
        -gamma_p(0.5, x * x)
    }
}

/// Complementary error function erfc(x) = 1 − erf(x), accurate in the tails.
pub fn erfc(x: f64) -> f64 {
    if x >= 0.0 {
        gamma_q(0.5, x * x)
    } else {
        1.0 + gamma_p(0.5, x * x)
    }
}

/// Standard normal distribution function Φ(z).
pub fn normal_cdf(z: f64) -> f64 {
    0.5 * erfc(-z / std::f64::consts::SQRT_2)
}

/// Standard normal probability density φ(z).
pub fn normal_pdf(z: f64) -> f64 {
    (-0.5 * z * z).exp() / (2.0 * PI).sqrt()
}

/// Quantile Φ⁻¹(p) of the standard normal distribution, 0 < p < 1.
///
/// Acklam's rational approximation followed by one Halley refinement step
/// using the accurate `erfc`, giving close to full double precision.
pub fn normal_quantile(p: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "normal_quantile requires 0 < p < 1");
    const A: [f64; 6] = [
        -3.969_683_028_665_376e1,
        2.209_460_984_245_205e2,
        -2.759_285_104_469_687e2,
        1.383_577_518_672_69e2,
        -3.066_479_806_614_716e1,
        2.506_628_277_459_239,
    ];
    const B: [f64; 5] = [
        -5.447_609_879_822_406e1,
        1.615_858_368_580_409e2,
        -1.556_989_798_598_866e2,
        6.680_131_188_771_972e1,
        -1.328_068_155_288_572e1,
    ];
    const C: [f64; 6] = [
        -7.784_894_002_430_293e-3,
        -3.223_964_580_411_365e-1,
        -2.400_758_277_161_838,
        -2.549_732_539_343_734,
        4.374_664_141_464_968,
        2.938_163_982_698_783,
    ];
    const D: [f64; 4] =
        [7.784_695_709_041_462e-3, 3.224_671_290_700_398e-1, 2.445_134_137_142_996, 3.754_408_661_907_416];
    const P_LOW: f64 = 0.024_25;
    let x = if p < P_LOW {
        let q = (-2.0 * p.ln()).sqrt();
        (((((C[0] * q + C[1]) * q + C[2]) * q + C[3]) * q + C[4]) * q + C[5])
            / ((((D[0] * q + D[1]) * q + D[2]) * q + D[3]) * q + 1.0)
    } else if p <= 1.0 - P_LOW {
        let q = p - 0.5;
        let r = q * q;
        (((((A[0] * r + A[1]) * r + A[2]) * r + A[3]) * r + A[4]) * r + A[5]) * q
            / (((((B[0] * r + B[1]) * r + B[2]) * r + B[3]) * r + B[4]) * r + 1.0)
    } else {
        let q = (-2.0 * (1.0 - p).ln()).sqrt();
        -(((((C[0] * q + C[1]) * q + C[2]) * q + C[3]) * q + C[4]) * q + C[5])
            / ((((D[0] * q + D[1]) * q + D[2]) * q + D[3]) * q + 1.0)
    };
    // Halley refinement.
    let e = normal_cdf(x) - p;
    let u = e * (2.0 * PI).sqrt() * (0.5 * x * x).exp();
    x - u / (1.0 + 0.5 * x * u)
}

/// Regularized incomplete beta function I_x(a, b).
pub fn beta_inc(a: f64, b: f64, x: f64) -> f64 {
    assert!(a > 0.0 && b > 0.0, "beta_inc requires a, b > 0");
    if x <= 0.0 {
        return 0.0;
    }
    if x >= 1.0 {
        return 1.0;
    }
    let ln_front = ln_gamma(a + b) - ln_gamma(a) - ln_gamma(b) + a * x.ln() + b * (1.0 - x).ln();
    let front = ln_front.exp();
    if x < (a + 1.0) / (a + b + 2.0) {
        front * beta_continued_fraction(a, b, x) / a
    } else {
        1.0 - front * beta_continued_fraction(b, a, 1.0 - x) / b
    }
}

/// Continued fraction for the incomplete beta function (modified Lentz).
fn beta_continued_fraction(a: f64, b: f64, x: f64) -> f64 {
    let qab = a + b;
    let qap = a + 1.0;
    let qam = a - 1.0;
    let mut c = 1.0;
    let mut d = 1.0 - qab * x / qap;
    if d.abs() < FPMIN {
        d = FPMIN;
    }
    d = 1.0 / d;
    let mut h = d;
    for m in 1..MAX_ITER {
        let m = m as f64;
        let m2 = 2.0 * m;
        let aa = m * (b - m) * x / ((qam + m2) * (a + m2));
        d = 1.0 + aa * d;
        if d.abs() < FPMIN {
            d = FPMIN;
        }
        c = 1.0 + aa / c;
        if c.abs() < FPMIN {
            c = FPMIN;
        }
        d = 1.0 / d;
        h *= d * c;
        let aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2));
        d = 1.0 + aa * d;
        if d.abs() < FPMIN {
            d = FPMIN;
        }
        c = 1.0 + aa / c;
        if c.abs() < FPMIN {
            c = FPMIN;
        }
        d = 1.0 / d;
        let del = d * c;
        h *= del;
        if (del - 1.0).abs() < EPS {
            break;
        }
    }
    h
}

/// Degrees of freedom from which Student's t-distribution is evaluated through its expansion about the normal
/// distribution. The incomplete beta function takes ν/(ν + t²), which loses the digits of t²/ν as ν grows, its
/// continued fraction needs a number of terms of the order of √ν, and the logarithms of gamma functions of the
/// order of ν ln ν are subtracted: at ν = 10⁴ these still give eleven digits, at ν = 10¹¹ four, and from
/// ν = 10¹⁵ none. The expansions in 1/ν below (terms up to 1/ν⁴) leave an error that grows with |t| and falls
/// as ν⁻⁵. Against values computed with 60 digits, the relative error of a tail probability at ν = 10⁴ is
/// 3 × 10⁻¹⁶ at |t| = 3, 1 × 10⁻¹² at 6, 4 × 10⁻¹¹ at 8, 5 × 10⁻¹⁰ at 10 and 2 × 10⁻⁶ at 20 (a probability of
/// 10⁻⁸⁸); at ν = 10⁵ it is 10⁵ times smaller. The quantiles, which are those of probabilities within the range
/// of |t| ≤ 3, are exact to the last digits.
const LARGE_NU: f64 = 1e4;

/// The value z of a standard normal quantity with the same probability as t under Student's t-distribution with
/// ν degrees of freedom, Pr(Z ≤ z) = Pr(T ≤ t), for large ν (Abramowitz and Stegun, 26.7.5 inverted; Hill 1970):
/// the series in 1/ν to the fourth order. It works on the scale of the quantile, so that the tail probability
/// Pr(Z > z) keeps its relative accuracy.
fn student_t_as_normal(t: f64, nu: f64) -> f64 {
    let t2 = t * t;
    let c1 = -(t2 + 1.0) / 4.0;
    let c2 = ((13.0 * t2 + 8.0) * t2 + 3.0) / 96.0;
    let c3 = -(((35.0 * t2 + 19.0) * t2 + 1.0) * t2 - 15.0) / 384.0;
    let c4 = ((((6271.0 * t2 + 3224.0) * t2 - 102.0) * t2 - 1680.0) * t2 - 945.0) / 92160.0;
    t * (1.0 + (c1 + (c2 + (c3 + c4 / nu) / nu) / nu) / nu)
}

/// Quantile of Student's t-distribution for large ν from the normal quantile z of the same probability
/// (Cornish–Fisher expansion, Abramowitz and Stegun 26.7.5), to the fourth order in 1/ν.
fn student_t_quantile_large_nu(z: f64, nu: f64) -> f64 {
    let z2 = z * z;
    let g1 = (z2 + 1.0) / 4.0;
    let g2 = ((5.0 * z2 + 16.0) * z2 + 3.0) / 96.0;
    let g3 = (((3.0 * z2 + 19.0) * z2 + 17.0) * z2 - 15.0) / 384.0;
    let g4 = ((((79.0 * z2 + 776.0) * z2 + 1482.0) * z2 - 1920.0) * z2 - 945.0) / 92160.0;
    z * (1.0 + (g1 + (g2 + (g3 + g4 / nu) / nu) / nu) / nu)
}

/// Upper tail probability Pr(T > t) of Student's t-distribution with ν degrees
/// of freedom (ν may be non-integer).
pub fn student_t_sf(t: f64, nu: f64) -> f64 {
    assert!(nu > 0.0, "degrees of freedom must be positive");
    if nu.is_infinite() {
        return normal_cdf(-t);
    }
    if nu >= LARGE_NU {
        return normal_cdf(-student_t_as_normal(t, nu));
    }
    let x = nu / (nu + t * t);
    let tail = if x < f64::MIN_POSITIVE {
        // ν/(ν + t²) is below the smallest normal number (a small fraction of a degree of freedom, or |t| beyond
        // 10¹⁵⁴): the leading term of I_x(a, ½) for x → 0, x^a Γ(a + ½)/(Γ(a + 1) Γ(½)), with ln x taken as
        // ln ν − 2 ln|t|. The next term is smaller by the factor x.
        let a = 0.5 * nu;
        0.5 * (a * (nu.ln() - 2.0 * t.abs().ln()) + ln_gamma(a + 0.5) - ln_gamma(a + 1.0) - ln_gamma(0.5)).exp()
    } else {
        0.5 * beta_inc(0.5 * nu, 0.5, x)
    };
    if t >= 0.0 {
        tail
    } else {
        1.0 - tail
    }
}

/// Distribution function Pr(T ≤ t) of Student's t-distribution.
pub fn student_t_cdf(t: f64, nu: f64) -> f64 {
    if t > 0.0 {
        1.0 - student_t_sf(t, nu)
    } else {
        student_t_sf(-t, nu)
    }
}

/// Probability density of Student's t-distribution.
pub fn student_t_pdf(t: f64, nu: f64) -> f64 {
    if nu.is_infinite() {
        return normal_pdf(t);
    }
    if nu >= LARGE_NU {
        // ln Γ(a + ½) − ln Γ(a) = ½ ln a − 1/(8a) + 1/(192a³) − … with a = ν/2 (Stirling's series): the two
        // logarithms of the gamma function, each of the order of ν ln ν, are not subtracted.
        let ln_ratio = -1.0 / (4.0 * nu) + 1.0 / (24.0 * nu * nu * nu);
        return (ln_ratio - 0.5 * (2.0 * PI).ln() - 0.5 * (nu + 1.0) * (t * t / nu).ln_1p()).exp();
    }
    (ln_gamma(0.5 * (nu + 1.0))
        - ln_gamma(0.5 * nu)
        - 0.5 * (nu * PI).ln()
        - 0.5 * (nu + 1.0) * (1.0 + t * t / nu).ln())
    .exp()
}

/// Quantile of Student's t-distribution: the value t with Pr(T ≤ t) = p.
///
/// Solved by safeguarded Newton iteration on the upper tail probability, which
/// keeps full relative accuracy for p close to 1.
pub fn student_t_quantile(p: f64, nu: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "student_t_quantile requires 0 < p < 1");
    assert!(nu > 0.0, "degrees of freedom must be positive");
    if nu.is_infinite() {
        return normal_quantile(p);
    }
    if p < 0.5 {
        return -student_t_quantile(1.0 - p, nu);
    }
    if p == 0.5 {
        return 0.0;
    }
    if nu >= LARGE_NU {
        return student_t_quantile_large_nu(normal_quantile(p), nu);
    }
    let target = 1.0 - p; // upper tail probability to match
                          // Bracket the root: sf is decreasing in t.
    let mut lo = 0.0_f64;
    let mut hi = normal_quantile(p).max(1.0);
    while student_t_sf(hi, nu) > target {
        lo = hi;
        hi *= 2.0;
        // The quantile of a distribution with a small fraction of a degree of freedom can exceed every
        // representable number (t₀.₉₇₅ = 10²¹⁵ for ν = 0.006 and 10³²³ for ν = 0.004).
        if hi > 1e300 {
            return f64::INFINITY;
        }
    }
    let mut t = 0.5 * (lo + hi);
    for _ in 0..200 {
        let f = student_t_sf(t, nu) - target;
        if f > 0.0 {
            lo = t;
        } else {
            hi = t;
        }
        // Newton step: d(sf)/dt = −pdf.
        let pdf = student_t_pdf(t, nu);
        let mut next = if pdf > 0.0 { t + f / pdf } else { f64::NAN };
        if !(next > lo && next < hi) {
            next = 0.5 * (lo + hi);
        }
        if (next - t).abs() <= 1e-15 * t.abs().max(1.0) {
            return next;
        }
        t = next;
    }
    t
}

/// Quantile of Student's t-distribution as [`student_t_quantile`], with an
/// error in place of a panic where there is none: p outside (0, 1), or
/// degrees of freedom that are zero, negative or not a number.
pub fn try_student_t_quantile(p: f64, nu: f64) -> Result<f64, UncError> {
    if !(p > 0.0 && p < 1.0) {
        return Err(UncError::InvalidOption(format!("the probability of a quantile must lie in (0, 1), got {p}")));
    }
    if !(nu > 0.0) {
        return Err(UncError::Unsupported(format!(
            "Student's t-distribution has no quantile for {nu} degrees of freedom (ν > 0 is needed)"
        )));
    }
    Ok(student_t_quantile(p, nu))
}

/// Coverage factor k_p for a coverage probability p (two-sided) and ν degrees
/// of freedom: k_p = t_{(1+p)/2}(ν) [GUM G.3]; ν = ∞ gives the normal value.
pub fn coverage_factor(p: f64, nu: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "coverage probability must lie in (0, 1)");
    student_t_quantile(0.5 * (1.0 + p), nu)
}

/// Quantile of the chi-squared distribution with ν degrees of freedom: the
/// value x with P(ν/2, x/2) = p (e.g. the critical value χ²₀.₉₅,ν).
pub fn chi_squared_quantile(p: f64, nu: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "chi_squared_quantile requires 0 < p < 1");
    assert!(nu > 0.0, "degrees of freedom must be positive");
    let a = 0.5 * nu;
    let cdf = |x: f64| gamma_p(a, 0.5 * x);
    let pdf = |x: f64| ((a - 1.0) * (0.5 * x).ln() - 0.5 * x - ln_gamma(a)).exp() * 0.5;
    let mut lo = 0.0_f64;
    let mut hi = nu.max(1.0);
    while cdf(hi) < p {
        lo = hi;
        hi *= 2.0;
    }
    let mut x = 0.5 * (lo + hi);
    for _ in 0..200 {
        let f = cdf(x) - p;
        if f < 0.0 {
            lo = x;
        } else {
            hi = x;
        }
        let d = pdf(x);
        let mut next = if d > 0.0 { x - f / d } else { f64::NAN };
        if !(next > lo && next < hi) {
            next = 0.5 * (lo + hi);
        }
        if (next - x).abs() <= 1e-15 * x.abs().max(1e-300) {
            return next;
        }
        x = next;
    }
    x
}

/// Distribution function of the F distribution with (ν₁, ν₂) degrees of
/// freedom: P(F ≤ x) = I_{ν₁x/(ν₁x + ν₂)}(ν₁/2, ν₂/2).
pub fn f_cdf(x: f64, nu1: f64, nu2: f64) -> f64 {
    if !(x > 0.0) {
        return 0.0;
    }
    beta_inc(0.5 * nu1, 0.5 * nu2, nu1 * x / (nu1 * x + nu2))
}

/// Quantile of the F distribution with (ν₁, ν₂) degrees of freedom, by
/// bisection on [`f_cdf`] (e.g. F₀.₉₅(ν₁, ν₂), the value exceeded with
/// probability 0.05).
pub fn f_quantile(p: f64, nu1: f64, nu2: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "f_quantile requires 0 < p < 1");
    assert!(nu1 > 0.0 && nu2 > 0.0, "degrees of freedom must be positive");
    let mut lo = 0.0_f64;
    let mut hi = 1.0_f64;
    while f_cdf(hi, nu1, nu2) < p {
        lo = hi;
        hi *= 2.0;
    }
    for _ in 0..200 {
        let mid = 0.5 * (lo + hi);
        if f_cdf(mid, nu1, nu2) < p {
            lo = mid;
        } else {
            hi = mid;
        }
        if hi - lo <= 1e-14 * hi {
            break;
        }
    }
    0.5 * (lo + hi)
}

/// Coverage factor for an output whose distribution is a symmetric
/// trapezoid with edge parameter β = b/a (half-width of the top over
/// half-width of the base), as when one or two rectangular contributions
/// dominate [EA-4/02 M:2022 S9.14, Eq. (S10.9)]. β = 1 is the rectangular
/// case k = p√3 (k = 1.65 for p = 0.95); β = 0 the triangular case.
pub fn trapezoidal_coverage_factor(p: f64, beta: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "coverage probability must lie in (0, 1)");
    assert!((0.0..=1.0).contains(&beta), "edge parameter must lie in [0, 1]");
    let u_over_a = ((1.0 + beta * beta) / 6.0).sqrt();
    if beta >= p / (2.0 - p) {
        // Interval end inside the plateau.
        p * (1.0 + beta) / (2.0 * u_over_a)
    } else {
        (1.0 - ((1.0 - p) * (1.0 - beta * beta)).sqrt()) / u_over_a
    }
}

/// Coverage factor for the convolution of a rectangular distribution with
/// standard deviation u_R and a normal distribution with standard deviation
/// u_N, relative to u_c = √(u_R² + u_N²), for coverage probability p: the k
/// with P(|R + N| ≤ k u_c) = p [UKAS M3003 ed. 6, Appendix C.7, table for
/// p = 95.45 %]. `ratio` = u_N/u_R; ratio = 0 gives the rectangular case
/// k = p√3, a large ratio the normal one.
pub fn rectangular_normal_coverage_factor(p: f64, ratio: f64) -> f64 {
    assert!(p > 0.0 && p < 1.0, "coverage probability must lie in (0, 1)");
    assert!(ratio >= 0.0, "ratio must be non-negative");
    let a = 3.0_f64.sqrt(); // half-width for u_R = 1
    let uc = (1.0 + ratio * ratio).sqrt();
    if ratio == 0.0 {
        return p * a / uc;
    }
    if ratio > 1e3 {
        return normal_quantile(0.5 + p / 2.0);
    }
    // P(|X| ≤ x) for X = R + N: (r/2a)[ψ((x + a)/r) − ψ((x − a)/r)] − (same at −x),
    // with ψ(z) = zΦ(z) + φ(z).
    let psi = |z: f64| z * normal_cdf(z) + normal_pdf(z);
    let cdf = |x: f64| ratio / (2.0 * a) * (psi((x + a) / ratio) - psi((x - a) / ratio));
    let coverage = |k: f64| cdf(k * uc) - cdf(-k * uc);
    let (mut lo, mut hi) = (0.0_f64, 10.0_f64);
    for _ in 0..200 {
        let mid = 0.5 * (lo + hi);
        if coverage(mid) < p {
            lo = mid;
        } else {
            hi = mid;
        }
        if hi - lo < 1e-13 {
            break;
        }
    }
    0.5 * (lo + hi)
}

/// Compensated (Neumaier) summation of a slice.
pub fn accurate_sum(values: &[f64]) -> f64 {
    let mut sum = 0.0_f64;
    let mut comp = 0.0_f64;
    for &v in values {
        let t = sum + v;
        if sum.abs() >= v.abs() {
            comp += (sum - t) + v;
        } else {
            comp += (v - t) + sum;
        }
        sum = t;
    }
    sum + comp
}

#[cfg(test)]
mod tests {
    use super::*;

    fn rel(a: f64, b: f64) -> f64 {
        ((a - b) / b).abs()
    }

    /// UKAS M3003 ed. 6 Appendix B: t_p(ν) for p = 68.27 %, 95 %, 95.45 %
    /// and 99.73 % (to the printed decimals), and the example of B.10:
    /// ν_eff = 3·(5.7/3.5)⁴ = 21.1 and k = 2.13 for the next lower ν = 20.
    #[test]
    fn coverage_factors_m3003_appendix_b() {
        let rows: [(f64, [f64; 4]); 9] = [
            (1.0, [1.84, 12.71, 13.97, 235.78]),
            (2.0, [1.32, 4.30, 4.53, 19.21]),
            (3.0, [1.20, 3.18, 3.31, 9.22]),
            (5.0, [1.11, 2.57, 2.65, 5.51]),
            (10.0, [1.05, 2.23, 2.28, 3.96]),
            (20.0, [1.03, 2.09, 2.13, 3.42]),
            (50.0, [1.01, 2.01, 2.05, 3.16]),
            (100.0, [1.005, 1.984, 2.025, 3.077]),
            (f64::INFINITY, [1.000, 1.960, 2.000, 3.000]),
        ];
        for (nu, ts) in rows {
            for (p, t) in [0.6827, 0.95, 0.9545, 0.9973].into_iter().zip(ts) {
                let c = coverage_factor(p, nu);
                let tol: f64 = if t < 10.0 { 0.0051 } else { 0.011 } * if nu == 100.0 { 0.1 } else { 1.0 };
                assert!((c - t).abs() <= tol.max(0.0006), "ν = {nu}, p = {p}: {c} vs {t}");
            }
        }
        let nu_eff = 5.7f64.powi(4) / (3.5f64.powi(4) / 3.0);
        assert!((nu_eff - 21.1).abs() < 0.05);
        assert!((coverage_factor(0.9545, 20.0) - 2.13).abs() < 0.005);
    }

    /// UKAS M3003 ed. 6 Appendix C.7: k(95.45 %) for a rectangular
    /// distribution convolved with a normal one, by u_N/u_R (to the printed
    /// two decimals), and the example of C.5–C.8 (k = 1.77).
    #[test]
    fn rectangular_normal_coverage_m3003_c7() {
        let table = [
            (0.0, 1.65),
            (0.1, 1.66),
            (0.15, 1.68),
            (0.2, 1.70),
            (0.25, 1.72),
            (0.3, 1.75),
            (0.35, 1.77),
            (0.4, 1.79),
            (0.45, 1.82),
            (0.5, 1.84),
            (0.55, 1.85),
            (0.6, 1.87),
            (0.65, 1.89),
            (0.7, 1.90),
            (0.75, 1.91),
            (0.8, 1.92),
            (0.85, 1.93),
            (0.9, 1.94),
            (0.95, 1.95),
            (1.0, 1.95),
            (1.1, 1.96),
            (1.2, 1.97),
            (1.4, 1.98),
            (1.8, 1.99),
            (2.0, 1.99),
            (2.5, 2.00),
        ];
        for (r, k) in table {
            let c = rectangular_normal_coverage_factor(0.9545, r);
            assert!((c - k).abs() <= 0.005, "u_N/u_R = {r}: {c} vs {k}");
        }
        assert!((rectangular_normal_coverage_factor(0.9545, 0.344) - 1.77).abs() < 0.005);
        // Limits: rectangular p√3 and normal z.
        assert!((rectangular_normal_coverage_factor(0.95, 0.0) - 0.95 * 3f64.sqrt()).abs() < 1e-12);
        assert!((rectangular_normal_coverage_factor(0.95, 50.0) - 1.95996).abs() < 1e-3);
    }

    #[test]
    fn ln_gamma_known_values() {
        assert!((ln_gamma(1.0)).abs() < 1e-14);
        assert!((ln_gamma(2.0)).abs() < 1e-14);
        assert!(rel(ln_gamma(0.5), 0.5 * PI.ln()) < 1e-14);
        // ln(10!) = ln(3628800)
        assert!(rel(ln_gamma(11.0), 3_628_800f64.ln()) < 1e-14);
    }

    #[test]
    fn erf_reference_values() {
        // SciPy: erf(0.5), erf(1), erf(2), erfc(3), erfc(5)
        assert!(rel(erf(0.5), 0.520_499_877_813_046_5) < 1e-14);
        assert!(rel(erf(1.0), 0.842_700_792_949_714_9) < 1e-14);
        assert!(rel(erf(2.0), 0.995_322_265_018_952_7) < 1e-14);
        assert!(rel(erfc(3.0), 2.209_049_699_858_544e-5) < 1e-12);
        assert!(rel(erfc(5.0), 1.537_459_794_428_034_8e-12) < 1e-11);
    }

    #[test]
    fn normal_quantile_reference_values() {
        assert!(rel(normal_quantile(0.975), 1.959_963_984_540_054) < 1e-14);
        assert!(rel(normal_quantile(0.995), 2.575_829_303_548_900_4) < 1e-14);
        assert!(rel(normal_quantile(0.5 * (1.0 + 0.9545)), 2.000_002_443_899_602_7) < 1e-13);
        assert!(rel(normal_quantile(1e-10), -6.361_340_902_404_056) < 1e-12);
    }

    #[test]
    fn student_t_quantile_reference_values() {
        // (ν, t_0.975, t_0.995) from scipy.stats.t.ppf
        let table = [
            (1.0, 12.706_204_736_174_694, 63.656_741_162_871_526),
            (2.0, 4.302_652_729_749_462, 9.924_843_200_918_287),
            (3.0, 3.182_446_305_283_707_8, 5.840_909_309_733_355),
            (5.0, 2.570_581_835_636_314_6, 4.032_142_983_555_228),
            (10.0, 2.228_138_851_986_274, 3.169_272_672_616_95),
            (16.0, 2.119_905_299_221_254_6, 2.920_781_622_425_1),
            (18.0, 2.100_922_040_241_038_2, 2.878_440_472_738_607_7),
            (24.0, 2.063_898_561_628_024_5, 2.796_939_504_774_456),
            (50.0, 2.008_559_112_100_761, 2.677_793_270_940_844),
            (100.0, 1.983_971_518_523_551_8, 2.625_890_521_438_017_3),
        ];
        for (nu, t975, t995) in table {
            assert!(rel(student_t_quantile(0.975, nu), t975) < 1e-11, "nu={nu}");
            assert!(rel(student_t_quantile(0.995, nu), t995) < 1e-11, "nu={nu}");
        }
        // Non-integer degrees of freedom.
        assert!(rel(student_t_quantile(0.975, 2.5), 3.574_654_842_003_681_7) < 1e-11);
        assert!(rel(student_t_quantile(0.975, 16.7), 2.112_706_420_659_590_5) < 1e-11);
        assert_eq!(student_t_quantile(0.975, f64::INFINITY), normal_quantile(0.975));
    }

    #[test]
    fn student_t_with_many_degrees_of_freedom() {
        // Reference values computed with mpmath (90 digits) from the regularized incomplete beta function:
        // quantiles, upper tail probabilities and densities for ν from 3000 to 10²⁵. An effective number of
        // degrees of freedom of 10¹³ comes from an ordinary budget (a Type A component a thousandth of u_c with
        // ν = 10); up to release 0.1.6 the quantile was 1.9623 there instead of 1.95996, 1.77 at ν = 10¹⁵ and
        // 2.83 at ν = 10¹⁷.
        #[allow(clippy::excessive_precision)]
        let quantiles: [(f64, f64, f64); 52] = [
            (0.84, 3000.0, 0.994622737464717567),
            (0.84, 9999.0, 0.99450733869974017),
            (0.84, 1e4, 0.994507333753945491),
            (0.84, 3e4, 0.994474366178591113),
            (0.84, 1e5, 0.994462828043087071),
            (0.84, 1e6, 0.994458377690875759),
            (0.84, 1e8, 0.994457888154561962),
            (0.84, 1e11, 0.994457883214697977),
            (0.84, 1e13, 0.994457883209802616),
            (0.84, 1e15, 0.994457883209753662),
            (0.84, 1e17, 0.994457883209753173),
            (0.84, 1e20, 0.994457883209753168),
            (0.84, 1e25, 0.994457883209753168),
            (0.975, 3000.0, 1.96075505532245845),
            (0.975, 9999.0, 1.96020126362135768),
            (0.975, 1e4, 1.96020123989062626),
            (0.975, 3e4, 1.96004306338393509),
            (0.975, 1e5, 1.95998770753460964),
            (0.975, 1e6, 1.95996635681410704),
            (0.975, 1e8, 1.95996400826276682),
            (0.975, 1e11, 1.95996398456377695),
            (0.975, 1e13, 1.95996398454029146),
            (0.975, 1e15, 1.95996398454005661),
            (0.975, 1e17, 1.95996398454005426),
            (0.975, 1e20, 1.95996398454005424),
            (0.975, 1e25, 1.95996398454005424),
            (0.995, 3000.0, 2.57746913483860829),
            (0.995, 9999.0, 2.57632109585659774),
            (0.995, 1e4, 2.57632104666852889),
            (0.995, 3e4, 2.57599319828570684),
            (0.995, 1e5, 2.5758784699083753),
            (0.995, 1e6, 2.57583422010533415),
            (0.995, 1e8, 2.57582935271437763),
            (0.995, 1e11, 2.57582930359806624),
            (0.995, 1e13, 2.57582930354939242),
            (0.995, 1e15, 2.57582930354890568),
            (0.995, 1e17, 2.57582930354890081),
            (0.995, 1e20, 2.57582930354890076),
            (0.995, 1e25, 2.57582930354890076),
            (0.999999, 3000.0, 4.76278681618184343),
            (0.999999, 9999.0, 4.75622996576704324),
            (0.999999, 1e4, 4.75622968505677901),
            (0.999999, 3e4, 4.7543591130820514),
            (0.999999, 1e5, 4.75370471639128825),
            (0.999999, 1e6, 4.7534523482796808),
            (0.999999, 1e8, 4.75342458921603676),
            (0.999999, 1e11, 4.75342430910329207),
            (0.999999, 1e13, 4.75342430882570288),
            (0.999999, 1e15, 4.75342430882292699),
            (0.999999, 1e17, 4.75342430882289923),
            (0.999999, 1e20, 4.75342430882289895),
            (0.999999, 1e25, 4.75342430882289895),
        ];
        for (p, nu, want) in quantiles {
            assert!(
                rel(student_t_quantile(p, nu), want) < 5e-11,
                "quantile p={p} nu={nu}: {}",
                student_t_quantile(p, nu)
            );
        }
        #[allow(clippy::excessive_precision)]
        let tails: [(f64, f64, f64); 52] = [
            (0.1, 3000.0, 0.460175503600028132),
            (0.1, 9999.0, 0.460173165115775468),
            (0.1, 1e4, 0.460173165015537449),
            (0.1, 3e4, 0.460172496823296821),
            (0.1, 1e5, 0.460172262953363111),
            (0.1, 1e6, 0.460172172746021581),
            (0.1, 1e8, 0.460172162823201537),
            (0.1, 1e11, 0.460172162723071249),
            (0.1, 1e13, 0.460172162722972021),
            (0.1, 1e15, 0.460172162722971029),
            (0.1, 1e17, 0.460172162722971019),
            (0.1, 1e20, 0.460172162722971019),
            (0.1, 1e25, 0.460172162722971019),
            (2.0, 3000.0, 0.02279513153547398),
            (2.0, 9999.0, 0.0227636316807550531),
            (2.0, 1e4, 0.0227636303307177214),
            (2.0, 3e4, 0.0227546312666181078),
            (2.0, 1e5, 0.0227514817287532316),
            (2.0, 1e6, 0.0227502669256596042),
            (2.0, 1e8, 0.0227501332979533764),
            (2.0, 1e11, 0.0227501319495289814),
            (2.0, 1e13, 0.0227501319481927049),
            (2.0, 1e15, 0.0227501319481793422),
            (2.0, 1e17, 0.0227501319481792086),
            (2.0, 1e20, 0.0227501319481792072),
            (2.0, 1e25, 0.0227501319481792072),
            (5.0, 3000.0, 3.03126357190883034e-7),
            (5.0, 9999.0, 2.91516820511415962e-7),
            (5.0, 1e4, 2.91516330683132365e-7),
            (5.0, 3e4, 2.88265834329465108e-7),
            (5.0, 1e5, 2.87135083932083643e-7),
            (5.0, 1e6, 2.86699893544537078e-7),
            (5.0, 1e8, 2.86652055063364301e-7),
            (5.0, 1e11, 2.86651572362377754e-7),
            (5.0, 1e13, 2.8665157188402575e-7),
            (5.0, 1e15, 2.8665157187924223e-7),
            (5.0, 1e17, 2.86651571879194395e-7),
            (5.0, 1e20, 2.86651571879193912e-7),
            (5.0, 1e25, 2.86651571879193912e-7),
            (8.0, 3000.0, 8.80183251805515059e-16),
            (8.0, 9999.0, 6.91067671914382239e-16),
            (8.0, 1e4, 6.91060436453269103e-16),
            (8.0, 3e4, 6.44347067271270167e-16),
            (8.0, 1e5, 6.28695993812818679e-16),
            (8.0, 1e6, 6.2275317166012598e-16),
            (8.0, 1e8, 6.22102625411476913e-16),
            (8.0, 1e11, 6.22096063995130853e-16),
            (8.0, 1e13, 6.22096057492857936e-16),
            (8.0, 1e15, 6.22096057427835208e-16),
            (8.0, 1e17, 6.2209605742718498e-16),
            (8.0, 1e20, 6.22096057427178419e-16),
            (8.0, 1e25, 6.22096057427178412e-16),
        ];
        for (t, nu, want) in tails {
            assert!(rel(student_t_sf(t, nu), want) < 1e-9, "sf t={t} nu={nu}: {}", student_t_sf(t, nu));
            if nu >= 1e5 {
                assert!(rel(student_t_sf(t, nu), want) < 1e-13, "sf t={t} nu={nu}: {}", student_t_sf(t, nu));
            }
        }
        #[allow(clippy::excessive_precision)]
        let densities: [(f64, f64, f64); 39] = [
            (0.0, 3000.0, 0.398909036597192599),
            (0.0, 9999.0, 0.398932305971677184),
            (0.0, 1e4, 0.398932306969107688),
            (0.0, 3e4, 0.398938955896282072),
            (0.0, 1e5, 0.398941283046978385),
            (0.0, 1e6, 0.398942180665875045),
            (0.0, 1e8, 0.398942279404076978),
            (0.0, 1e11, 0.398942280400435322),
            (0.0, 1e13, 0.398942280401422704),
            (0.0, 1e15, 0.398942280401432578),
            (0.0, 1e17, 0.398942280401432677),
            (0.0, 1e20, 0.398942280401432678),
            (0.0, 1e25, 0.398942280401432678),
            (2.0, 3000.0, 0.0540224304574944655),
            (2.0, 9999.0, 0.0540004131046210084),
            (2.0, 1e4, 0.0540004121602390445),
            (2.0, 3e4, 0.053994115678182398),
            (2.0, 1e5, 0.0539919113273759942),
            (2.0, 1e6, 0.0539910609971021845),
            (2.0, 1e8, 0.0539909674580299382),
            (2.0, 1e11, 0.0539909665141328939),
            (2.0, 1e13, 0.0539909665131975004),
            (2.0, 1e15, 0.0539909665131881464),
            (2.0, 1e17, 0.0539909665131880529),
            (2.0, 1e20, 0.053990966513188052),
            (2.0, 1e25, 0.053990966513188052),
            (5.0, 3000.0, 1.55914106143087888e-6),
            (5.0, 9999.0, 1.50817305654738662e-6),
            (5.0, 1e4, 1.50817089946815774e-6),
            (5.0, 3e4, 1.49384396460836285e-6),
            (5.0, 1e5, 1.48885412432508678e-6),
            (5.0, 1e6, 1.48693287065302525e-6),
            (5.0, 1e8, 1.48672164817796816e-6),
            (5.0, 1e11, 1.48671951686774021e-6),
            (5.0, 1e13, 1.48671951475563213e-6),
            (5.0, 1e15, 1.48671951473451105e-6),
            (5.0, 1e17, 1.48671951473429984e-6),
            (5.0, 1e20, 1.48671951473429771e-6),
            (5.0, 1e25, 1.48671951473429771e-6),
        ];
        for (t, nu, want) in densities {
            assert!(rel(student_t_pdf(t, nu), want) < 1e-9, "pdf t={t} nu={nu}: {}", student_t_pdf(t, nu));
            if nu >= 1e5 {
                assert!(rel(student_t_pdf(t, nu), want) < 1e-14, "pdf t={t} nu={nu}: {}", student_t_pdf(t, nu));
            }
        }
        // Beyond every tabulated value the distribution is the normal one to the last digit.
        for nu in [1e30, 1e100, 1e300, f64::MAX] {
            assert!(rel(student_t_quantile(0.975, nu), normal_quantile(0.975)) < 1e-15, "nu={nu}");
            assert!(rel(student_t_sf(2.0, nu), normal_cdf(-2.0)) < 1e-15, "nu={nu}");
            assert!(rel(student_t_pdf(2.0, nu), normal_pdf(2.0)) < 1e-15, "nu={nu}");
        }
        // A small fraction of a degree of freedom (mpmath): the quantile is given as long as it is representable.
        for (p, nu, want) in [
            (0.975, 0.5, 164.557_673_480_488_53),
            (0.975, 0.1, 1.682_362_288_75e12),
            (0.975, 0.02, 8.026_113_906_4e63),
            (0.975, 0.01, 6.364_181_928_4e128),
            (0.975, 0.006, 2.675_747_587_64e215),
            (0.6, 0.02, 4_994.662_945_13),
            (0.6, 0.004, 5.348_297_490_21e22),
            (0.6, 1e-3, 1.285_764_641_29e95),
        ] {
            assert!(rel(student_t_quantile(p, nu), want) < 1e-9, "p={p} nu={nu}: {}", student_t_quantile(p, nu));
        }
        for (p, nu) in [(0.975, 0.004), (0.975, 1e-3), (0.975, 1e-300), (0.6, 1e-6), (0.6, 1e-300)] {
            assert_eq!(student_t_quantile(p, nu), f64::INFINITY, "p={p} nu={nu}");
        }
        for (t, nu, want) in [
            (2.0, 1e-3, 0.497_585_934_740_858),
            (2.0, 1e-6, 0.499_995_852_992_552),
            (1e10, 1e-3, 0.486_596_692_715_617),
        ] {
            assert!(rel(student_t_sf(t, nu), want) < 1e-12, "sf t={t} nu={nu}: {}", student_t_sf(t, nu));
        }
        // The limit ν → 0 is one half; the logarithms of the gamma functions leave about thirteen digits there.
        assert!(rel(student_t_sf(2.0, 1e-300), 0.5) < 1e-12);
        assert!(rel(student_t_sf(1e200, 1e-300), 0.5) < 1e-12);
    }

    #[test]
    fn coverage_factor_gum_table_g2() {
        // GUM Table G.2 (rounded to two decimals): t_99(16) = 2.92, t_95(∞) = 1.96,
        // t_95.45(∞) = 2.00.
        assert!((coverage_factor(0.99, 16.0) - 2.92).abs() < 0.005);
        assert!((coverage_factor(0.95, f64::INFINITY) - 1.96).abs() < 0.005);
        assert!((coverage_factor(0.9545, f64::INFINITY) - 2.00).abs() < 0.005);
    }

    #[test]
    fn f_quantile_reference_values() {
        // F₀.₉₅ critical values (e.g. NIST/SEMATECH e-Handbook 1.3.6.7.3).
        for &(n1, n2, f) in
            &[(1.0, 10.0, 4.965), (5.0, 10.0, 3.326), (9.0, 10.0, 3.020), (10.0, 20.0, 2.348), (3.0, 3.0, 9.277)]
        {
            assert!((f_quantile(0.95, n1, n2) - f).abs() < 0.0015, "F({n1}, {n2})");
        }
        assert!((f_cdf(f_quantile(0.3, 4.0, 7.0), 4.0, 7.0) - 0.3).abs() < 1e-12);
    }

    #[test]
    fn chi_squared_quantile_reference_values() {
        // scipy.stats.chi2.ppf(p, ν)
        let table = [
            (1.0, 3.841_458_820_694_124, 0.003_932_140_000_019_522),
            (2.0, 5.991_464_547_107_979, 0.102_586_588_775_101_06),
            (5.0, 11.070_497_693_516_351, 1.145_476_226_061_769_2),
            (10.0, 18.307_038_053_275_146, 3.940_299_136_119_060_5),
            (30.0, 43.772_971_825_742_19, 18.492_660_981_953_47),
        ];
        for (nu, q95, q05) in table {
            assert!(rel(chi_squared_quantile(0.95, nu), q95) < 1e-11, "nu={nu}");
            assert!(rel(chi_squared_quantile(0.05, nu), q05) < 1e-9, "nu={nu}");
        }
    }

    #[test]
    fn ea_4_02_table_e1_and_trapezoidal_factors() {
        // EA-4/02 Table E.1: k = t_95.45(ν) to two decimals.
        let table = [
            (1.0, 13.97),
            (2.0, 4.53),
            (3.0, 3.31),
            (4.0, 2.87),
            (5.0, 2.65),
            (6.0, 2.52),
            (7.0, 2.43),
            (8.0, 2.37),
            (9.0, 2.32),
            (10.0, 2.28),
            (11.0, 2.25),
            (12.0, 2.23),
            (13.0, 2.21),
            (14.0, 2.20),
            (15.0, 2.18),
            (16.0, 2.17),
            (17.0, 2.16),
            (18.0, 2.15),
            (19.0, 2.14),
            (20.0, 2.13),
            (25.0, 2.11),
            (30.0, 2.09),
            (35.0, 2.07),
            (40.0, 2.06),
            (45.0, 2.06),
            (50.0, 2.05),
        ];
        for (nu, k) in table {
            assert!((coverage_factor(0.9545, nu) - k).abs() < 0.005, "nu={nu}");
        }
        // S9.14: rectangular, k = 0.95·√3 = 1.65; S10.10: β = 0.33 → 1.83.
        assert!((trapezoidal_coverage_factor(0.95, 1.0) - 0.95 * 3f64.sqrt()).abs() < 1e-14);
        assert!((trapezoidal_coverage_factor(0.95, 1.0 / 3.0) - 1.83).abs() < 0.005);
        // Triangular limit β = 0: U = a(1 − √(1 − p)), u = a/√6.
        let tri = (1.0 - 0.05f64.sqrt()) * 6f64.sqrt();
        assert!((trapezoidal_coverage_factor(0.95, 0.0) - tri).abs() < 1e-14);
        // Continuity at the branch point β = p/(2 − p).
        let b = 0.95 / 1.05;
        let k1 = trapezoidal_coverage_factor(0.95, b);
        let k2 = trapezoidal_coverage_factor(0.95, b - 1e-12);
        assert!((k1 - k2).abs() < 1e-9);
    }

    #[test]
    fn t_cdf_inverts_quantile() {
        for &nu in &[1.0, 2.0, 4.5, 30.0] {
            for &p in &[0.6, 0.9, 0.975, 0.999] {
                let t = student_t_quantile(p, nu);
                assert!((student_t_cdf(t, nu) - p).abs() < 1e-13);
            }
        }
    }

    #[test]
    fn t_quantile_without_a_panic() {
        for nu in [0.5, 1.0, 7.3, f64::INFINITY] {
            for p in [0.025, 0.5, 0.975] {
                assert_eq!(try_student_t_quantile(p, nu), Ok(student_t_quantile(p, nu)));
            }
        }
        for nu in [0.0, -0.0, -3.0, f64::NAN, f64::NEG_INFINITY] {
            match try_student_t_quantile(0.975, nu) {
                Err(UncError::Unsupported(m)) => assert!(m.contains("degrees of freedom"), "{m}"),
                other => panic!("ν = {nu}: {other:?}"),
            }
        }
        for p in [0.0, 1.0, -0.1, 1.5, f64::NAN] {
            assert!(matches!(try_student_t_quantile(p, 5.0), Err(UncError::InvalidOption(_))), "p = {p}");
        }
    }
}
