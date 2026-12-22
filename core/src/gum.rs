//! GUM uncertainty framework (JCGM 100:2008, clauses 5 and 6, Annex G).
//!
//! * Law of propagation of uncertainty, first order, with correlations
//!   [GUM 5.1.2, 5.2.2, equations (10) and (13)].
//! * Optional higher-order terms of the GUM 5.1.2 note for normally
//!   distributed inputs, extended to correlated inputs [Mana & Pennecchi,
//!   Metrologia 44 (2007) 246], and the second-order term of the estimate,
//!   ½ΣΣ ∂²f/∂xᵢ∂xⱼ u(xᵢ, xⱼ) [GUM H.10; JCGM 100:2008/Amd.1:2026, note 1 to
//!   4.1.4].
//! * Effective degrees of freedom by the Welch–Satterthwaite formula
//!   [GUM G.4.1, equation (G.2b)] and coverage factor from the
//!   t-distribution [GUM G.3, G.6.4].

use crate::error::UncError;
use crate::expr::{Expr, Program};
use crate::model::Model;
use crate::report::format_significant;
use crate::special::try_student_t_quantile;

/// How a non-integer effective degrees of freedom is turned into a
/// coverage factor.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum DofRounding {
    /// Truncate ν_eff to the next lower integer [GUM G.4.1 note 1, G.6.4].
    Truncate,
    /// Use the t-distribution with non-integer ν_eff (equivalent to exact
    /// interpolation, also allowed by GUM G.4.1 note 1).
    Exact,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum CoverageSpec {
    /// Coverage factor from the t-distribution with ν_eff for the stated
    /// coverage probability [GUM G.6.4].
    Probability(f64),
    /// Fixed coverage factor (e.g. k = 2) [GUM 6.3.3]; the reported coverage
    /// probability is then the one implied for a normal distribution.
    Factor(f64),
    /// Coverage factor for the stated coverage probability from the
    /// convolution of the largest rectangular contribution with a normal
    /// distribution for the others [UKAS M3003 ed. 6, Appendix C]; without a
    /// rectangular input, as `Probability`.
    DominantRectangular(f64),
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct GumOptions {
    pub coverage: CoverageSpec,
    /// Include the second-order terms of the GUM 5.1.2 note in u_c(y) and the
    /// second-order term of note 1 to 4.1.4 (Amd.1:2026) in y.
    pub higher_order: bool,
    pub dof_rounding: DofRounding,
}

impl Default for GumOptions {
    fn default() -> Self {
        Self { coverage: CoverageSpec::Probability(0.95), higher_order: false, dof_rounding: DofRounding::Truncate }
    }
}

/// One row of the uncertainty budget.
#[derive(Clone, Debug, PartialEq)]
pub struct BudgetRow {
    pub name: String,
    pub estimate: f64,
    pub standard_uncertainty: f64,
    pub distribution: &'static str,
    pub dof: f64,
    /// Sensitivity coefficient c_i = ∂f/∂x_i at the estimates [GUM 5.1.3].
    pub sensitivity: f64,
    /// Uncertainty contribution u_i(y) = c_i u(x_i) (signed).
    pub contribution: f64,
    /// Share of the combined variance, (c_i u(x_i))² / u_c²(y). Shares do not
    /// sum to one when correlations or higher-order terms are present.
    pub variance_share: f64,
}

#[derive(Clone, Debug, PartialEq)]
pub struct GumResult {
    /// Output estimate y = f(x₁, …, x_N) [GUM 4.1.4], plus the second-order
    /// term when higher-order terms are requested.
    pub estimate: f64,
    /// Second-order term of the estimate, δ = ½ΣΣ ∂²f/∂xᵢ∂xⱼ u(xᵢ, xⱼ)
    /// [GUM H.10; Amd.1:2026, note 1 to 4.1.4]; always evaluated, added to
    /// `estimate` only with higher-order terms.
    pub second_order_estimate_term: f64,
    pub combined_standard_uncertainty: f64,
    /// u_c(y) from first-order terms only.
    pub first_order_uncertainty: f64,
    /// Variance from correlation terms 2 Σ_{i<j} c_i c_j u(x_i, x_j).
    pub correlation_variance: f64,
    /// Variance from the higher-order terms (0 if not requested).
    pub higher_order_variance: f64,
    pub effective_dof: f64,
    pub coverage_factor: f64,
    pub coverage_probability: f64,
    pub expanded_uncertainty: f64,
    pub interval: (f64, f64),
    pub budget: Vec<BudgetRow>,
    pub warnings: Vec<GumWarning>,
    /// With [`CoverageSpec::DominantRectangular`]: the rectangular input whose
    /// contribution was convolved, and u_N/u_R.
    pub dominant_rectangular: Option<(String, f64)>,
}

/// A condition the user should know about when reading a GUM result.
#[derive(Clone, Debug, PartialEq)]
pub enum GumWarning {
    /// Higher-order terms were requested but some inputs are not Gaussian.
    HigherOrderNonGaussian,
    /// The Welch–Satterthwaite formula was applied with correlated inputs.
    WelchSatterthwaiteCorrelated,
    /// Inputs with non-zero uncertainty have a zero sensitivity coefficient
    /// at the estimates but contribute through second-order terms, which a
    /// first-order evaluation misses; `missing_share` is the estimated share
    /// of the variance missed (GUM 5.1.2 note).
    ZeroSensitivity { inputs: Vec<String>, missing_share: f64 },
    /// The second-order term of the estimate (Amd.1:2026, note 1 to 4.1.4)
    /// exceeds a tenth of u_c(y) and higher-order terms were not requested.
    NonlinearEstimate { term: f64, ratio: f64 },
    /// The model value changes by `change` (more than a tenth of u_c(y))
    /// when one of `inputs` varies by one standard uncertainty, but its
    /// sensitivity coefficient and its second-order term vanish at the
    /// estimates: a kink (|x| at 0), a step, or a stationary point of higher
    /// order (x³ at 0). Neither the first- nor the second-order evaluation
    /// sees this contribution.
    UnseenDependence { inputs: Vec<String>, change: f64 },
    /// Higher-order terms were requested and no input has a first-order
    /// contribution, although `inputs` are uncertain and the model is curved
    /// in them at the estimates: u_c(y) comes from the higher-order terms
    /// alone. The Welch–Satterthwaite formula then has no component, and the
    /// coverage factor is that of the normal distribution.
    HigherOrderTermsAlone { inputs: Vec<String> },
    /// The model value changes by `term` (`ratio` times u_c(y)) through terms
    /// of the third or a higher order of its Taylor series when `inputs`
    /// (empty: all uncertain inputs) vary together by one standard
    /// uncertainty. The law of propagation of uncertainty does not contain
    /// such terms. The higher-order terms of the GUM 5.1.2 note contain a
    /// part of them: the third derivatives where they multiply a first
    /// derivative, which is the variance to the fourth order of the
    /// uncertainties; X1²·X2 at x1 = x2 = 0 has a variance of the sixth order
    /// and gives u_c(y) = 0 with both. Found by evaluating the model away
    /// from the estimates, see [`beyond_second_order`].
    BeyondSecondOrder { inputs: Vec<String>, term: f64, ratio: f64 },
    /// The combined variance is the small difference of contributions that
    /// cancel through their correlation: it is `ratio` of the sum of the
    /// magnitudes of its terms. The sum itself is formed without rounding
    /// error; what limits it is the rounding of the contributions c_i u(x_i)
    /// and of the correlation coefficients, which leaves about `digits`
    /// significant digits of u_c(y) (0: none can be relied on). Given when
    /// fewer than six remain.
    Cancellation { ratio: f64, digits: u32 },
    /// For an output quantity of an implicit model with several outputs,
    /// which has no expression to differentiate twice: when `inputs` (empty:
    /// all uncertain inputs) vary together by one standard uncertainty, the
    /// output differs by `deviation` (`ratio` times its standard uncertainty)
    /// from what its sensitivity coefficients give. The model is not linear
    /// over the uncertainties of the inputs, which the law of propagation
    /// assumes. Found by solving the model away from the estimates
    /// ([`crate::multivariate::MultivariateGum::warnings`]).
    NotLinear { inputs: Vec<String>, deviation: f64, ratio: f64 },
    /// The model is evaluated with a rounding error of up to about `error`
    /// (`ratio` times u_c(y), more than a tenth): floating-point numbers carry
    /// about 16 significant digits, and where large terms cancel in the model,
    /// or an estimate is large against its uncertainty, what is left of them
    /// is of the size of the uncertainty. With `at_estimates` the arithmetic
    /// of the model loses the digits at the estimates, and with them the
    /// estimate y. Without, the model is evaluated accurately, but its
    /// arguments are not what was meant: an estimate is rounded to a
    /// floating-point number when it is read, and so is every value x_i + δ
    /// of the Monte Carlo method, by an amount that is not small against
    /// u(x_i). The bound is a running error bound of the first order
    /// ([`crate::expr::Expr::eval_with_rounding`]).
    ModelRounding { error: f64, ratio: f64, at_estimates: bool },
    /// The model has no finite value when `inputs` (empty: the uncertain
    /// inputs together) lie one standard uncertainty, or half of one, from
    /// their estimates, at values inside the ranges of their distributions.
    /// The law of propagation of uncertainty uses the model at the estimates
    /// only and does not show this.
    UndefinedNearEstimates { inputs: Vec<String> },
}

impl std::fmt::Display for GumWarning {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            GumWarning::HigherOrderNonGaussian => write!(
                f,
                "higher-order terms (GUM 5.1.2 note) are derived for normally distributed inputs; \
                 non-Gaussian inputs are present — validate with the Monte Carlo method (JCGM 101 8)"
            ),
            GumWarning::WelchSatterthwaiteCorrelated => write!(
                f,
                "the Welch–Satterthwaite formula is not valid for correlated inputs (GUM G.4.1); \
                 the effective degrees of freedom is approximate"
            ),
            GumWarning::ZeroSensitivity { inputs, missing_share } => write!(
                f,
                "the sensitivity coefficient of {} is zero at the estimates although the uncertainty is not: \
                 the first-order evaluation misses about {:.0} % of the variance (second-order terms, GUM 5.1.2 \
                 note) — enable the higher-order terms or use the Monte Carlo method",
                inputs.join(", "),
                100.0 * missing_share
            ),
            GumWarning::NonlinearEstimate { term, ratio } => write!(
                f,
                "the model is nonlinear: the second-order term of the estimate, ½ΣΣ ∂²f/∂xᵢ∂xⱼ u(xᵢ, xⱼ) = {}, is \
                 {:.2} u_c(y) (JCGM 100:2008/Amd.1:2026, note 1 to 4.1.4) — enable the higher-order terms or use the \
                 Monte Carlo method",
                format_significant(*term, 4),
                ratio
            ),
            GumWarning::UnseenDependence { inputs, change } => write!(
                f,
                "the model value changes by up to {} when {} varies by one standard uncertainty, but the \
                 sensitivity coefficient and the second-order term are zero at the estimates (a kink, a step or a \
                 stationary point of higher order): the law of propagation of uncertainty does not see this \
                 contribution — use the Monte Carlo method",
                format_significant(*change, 4),
                inputs.join(", ")
            ),
            GumWarning::HigherOrderTermsAlone { inputs } => write!(
                f,
                "the sensitivity coefficient of {} is zero at the estimates although the uncertainty is not: u_c(y) \
                 comes from the higher-order terms alone (GUM 5.1.2 note). These terms have no degrees of freedom in \
                 the Welch–Satterthwaite formula; the coverage factor is that of the normal distribution, which the \
                 output quantity need not follow — validate the coverage interval with the Monte Carlo method",
                inputs.join(", ")
            ),
            GumWarning::BeyondSecondOrder { inputs, term, ratio } => {
                let who = match inputs.len() {
                    0 => "the inputs vary together".to_string(),
                    1 => format!("{} varies", inputs[0]),
                    _ => format!("{} vary together", inputs.join(" and ")),
                };
                let size =
                    if ratio.is_finite() { format!("{ratio:.2} u_c(y)") } else { "while u_c(y) is zero".to_string() };
                write!(
                    f,
                    "the model value changes by {} ({size}) through terms of the third or a higher order of \
                     its Taylor series when {who} by one standard uncertainty: the law of propagation of uncertainty \
                     does not contain these terms, and the higher-order terms of the GUM 5.1.2 note contain only a \
                     part of them — u_c(y) can be too small; use the Monte Carlo method",
                    format_significant(*term, 4)
                )
            }
            GumWarning::Cancellation { ratio, digits } => {
                let left = match digits {
                    0 => "no significant digit of u_c(y) can be relied on".to_string(),
                    1 => "about 1 significant digit of u_c(y) remains".to_string(),
                    d => format!("about {d} significant digits of u_c(y) remain"),
                };
                write!(
                    f,
                    "the combined variance is the small difference of contributions that cancel through their \
                     correlation ({ratio:.1e} of the sum of their magnitudes): {left} — check the correlation \
                     coefficients, or state the model in the quantity that does not cancel"
                )
            }
            GumWarning::NotLinear { inputs, deviation, ratio } => {
                let who = match inputs.len() {
                    0 => "the inputs vary together".to_string(),
                    1 => format!("{} varies", inputs[0]),
                    _ => format!("{} vary together", inputs.join(" and ")),
                };
                let size = if ratio.is_finite() {
                    format!("{ratio:.2} times its standard uncertainty")
                } else {
                    "while its standard uncertainty is zero".to_string()
                };
                write!(
                    f,
                    "the output quantity differs by {} ({size}) from what its sensitivity coefficients \
                     give when {who} by one standard uncertainty: the model is not linear over the uncertainties of \
                     the inputs, which the law of propagation of uncertainty assumes — use the Monte Carlo method",
                    format_significant(*deviation, 4)
                )
            }
            GumWarning::ModelRounding { error, ratio, at_estimates } => {
                let size = format!("{ratio:.2} u_c(y)");
                if *at_estimates {
                    write!(
                        f,
                        "the value of the model is computed with a rounding error of up to about {} ({size}): \
                         large terms cancel in the model, and floating-point numbers carry about 16 significant \
                         digits. The estimate and the model values of the Monte Carlo method are uncertain by \
                         this amount — write the model so that the large terms cancel first, for example in \
                         differences from a reference value",
                        format_significant(*error, 2)
                    )
                } else {
                    write!(
                        f,
                        "the estimates of the inputs are so large against their uncertainties that \
                         floating-point numbers do not resolve the uncertainties: the estimates as they are read, \
                         and the values near them, are rounded, which changes the model value by up to about {} \
                         ({size}). The estimate and the model values of the Monte Carlo method are uncertain by \
                         this amount; u_c(y) is not affected — express the inputs as differences from a reference \
                         value",
                        format_significant(*error, 2)
                    )
                }
            }
            GumWarning::UndefinedNearEstimates { inputs } => {
                let who = match inputs.len() {
                    0 => "the inputs lie".to_string(),
                    1 => format!("{} lies", inputs[0]),
                    _ => format!("{} lie", inputs.join(" and ")),
                };
                write!(
                    f,
                    "the model has no finite value when {who} one standard uncertainty or less from the \
                     estimates, at values that the input quantities can take: the law of propagation of \
                     uncertainty uses the model at the estimates only and does not show this — the model or the \
                     distributions of the inputs need to be revised (the Monte Carlo method stops at a trial \
                     without a finite model value)"
                )
            }
        }
    }
}

/// a·b as the sum of two numbers, without rounding error (the second is the
/// rounding error of the first) unless the product overflows or underflows.
pub(crate) fn two_product(a: f64, b: f64) -> (f64, f64) {
    let hi = a * b;
    if hi.is_finite() {
        (hi, a.mul_add(b, -hi))
    } else {
        (hi, 0.0)
    }
}

/// Sum of the terms, rounded once: the partial sums are carried without
/// rounding error (Shewchuk, Discrete Comput. Geom. 18 (1997) 305; the
/// algorithm of `math.fsum`). Terms that cancel (X1 − X2 with r = 1) then
/// leave a small third term intact instead of rounding it away. A sum with a
/// partial sum beyond the largest floating-point number is returned as the
/// infinity that this partial sum overflows to, whatever the later terms
/// are: the caller reports a result that is not representable.
pub(crate) fn exact_sum(terms: &[f64]) -> f64 {
    if terms.iter().any(|t| !t.is_finite()) {
        return terms.iter().sum();
    }
    let mut partials: Vec<f64> = Vec::new();
    for &term in terms {
        let mut x = term;
        let mut kept = 0;
        for j in 0..partials.len() {
            let mut y = partials[j];
            if x.abs() < y.abs() {
                std::mem::swap(&mut x, &mut y);
            }
            let hi = x + y;
            if !hi.is_finite() {
                return hi;
            }
            let lo = y - (hi - x);
            if lo != 0.0 {
                partials[kept] = lo;
                kept += 1;
            }
            x = hi;
        }
        partials.truncate(kept);
        partials.push(x);
    }
    // The partials do not overlap and increase in magnitude.
    partials.iter().sum()
}

/// ν_eff truncated to the next lower integer [GUM G.4.1 note 1]. The
/// Welch–Satterthwaite formula is evaluated in floating point: a value within
/// its rounding error of an integer is that integer (1.9999999999999993 is 2,
/// not 1), while a value that is really below it (1.98) is truncated. Below 1
/// there is no lower integer: the value itself is used, which gives the
/// larger coverage factor (the formula gives such a value only for an input
/// with less than one degree of freedom, see the lower bound where it is
/// evaluated). A value that is zero or not a number is taken as 1.
fn truncated_dof(nu: f64) -> f64 {
    if !(nu > 0.0) {
        return 1.0;
    }
    if nu < 1.0 {
        return nu;
    }
    let nearest = nu.round();
    if (nu - nearest).abs() <= 1e-12 * nearest {
        nearest
    } else {
        nu.floor()
    }
}

/// Largest change of the model value through terms of the third or a higher
/// order when uncertain inputs vary together by one standard uncertainty.
///
/// Along a direction δ the model is f(x + tδ) = y + a₁t + a₂t² + a₃t³ + a₄t⁴ + …
/// The odd part O(t) = [f(x + tδ) − f(x − tδ)]/2 and the even part
/// E(t) = [f(x + tδ) + f(x − tδ)]/2 − y give, without derivatives,
/// a₃ + … = 4/3·[O(1) − 2·O(½)] and a₄ + … = 4/3·[E(1) − 4·E(½)]:
/// the first- and second-order terms drop out. The directions are those of
/// [`probe_directions`], which follow the correlations of the inputs. A
/// direction in which the model is not defined is skipped. This is a probe,
/// not a bound: a term that vanishes in all these directions is not found.
///
/// What is found is compared with the rounding of the model values that
/// enter it, of two kinds: that of the model value itself, and that of the
/// arguments. x_i + tδ_i is rounded to a floating-point number, by up to half
/// a unit in its last place, and the model passes this on with its slope in
/// x_i (measured here as the change of the model when x_i alone moves by its
/// standard uncertainty). For estimates that are large against their
/// uncertainties the second kind is the larger one: X1 − X2 with estimates of
/// 4 × 10¹⁴ and u = 0.07 has model values that are multiples of 1/16, and
/// their differences are not terms of the model.
///
/// A third kind is the rounding inside the model: where large terms cancel in
/// it, (X + 10⁹) − 10⁹, the value carries the rounding of the large terms,
/// whatever the size of the result. `rounding` gives a bound on it at a point
/// ([`crate::expr::Expr::eval_with_rounding`]); a bound that is not finite is
/// not used.
///
/// Returns the inputs of the direction (empty for a pattern of all inputs)
/// and the size of the term.
pub(crate) fn beyond_second_order(
    f: &dyn Fn(&[f64]) -> f64,
    rounding: &dyn Fn(&[f64]) -> f64,
    x: &[f64],
    u: &[f64],
    correlation: &[Vec<f64>],
    y: f64,
) -> Option<(Vec<usize>, f64)> {
    let active: Vec<usize> = (0..x.len()).filter(|&i| u[i] > 0.0 && u[i].is_finite()).collect();
    if active.is_empty() || !y.is_finite() {
        return None;
    }
    let known = |e: f64| if e.is_finite() { e } else { 0.0 };
    let e_y = known(rounding(x));
    let mut shifted = x.to_vec();
    let slope = partial_slopes(f, x, u, y);
    let mut best: Option<(Vec<usize>, f64)> = None;
    for (members, label) in probe_directions(&active, correlation) {
        let mut at = |t: f64| {
            shifted.copy_from_slice(x);
            for &(i, step) in &members {
                shifted[i] += t * step * u[i];
            }
            (f(&shifted), known(rounding(&shifted)))
        };
        let ((p1, e_p1), (m1, e_m1), (p2, e_p2), (m2, e_m2)) = (at(1.0), at(-1.0), at(0.5), at(-0.5));
        if !(p1.is_finite() && m1.is_finite() && p2.is_finite() && m2.is_finite()) {
            continue;
        }
        let odd = 4.0 / 3.0 * (0.5 * (p1 - m1) - (p2 - m2));
        let even = 4.0 / 3.0 * ((0.5 * (p1 + m1) - y) - 4.0 * (0.5 * (p2 + m2) - y));
        // Differences of model values: what is below their rounding error is not a term of the model. The even
        // combination weighs the values with 2/3, 2/3, 8/3, 8/3 and 4 (the odd one with less).
        let noise = 1e3 * f64::EPSILON * [p1, m1, p2, m2, y].iter().fold(0.0_f64, |a, v| a.max(v.abs()))
            + argument_rounding(&members, x, u, |i| slope[i])
            + 2.0 / 3.0 * (e_p1 + e_m1)
            + 8.0 / 3.0 * (e_p2 + e_m2)
            + 4.0 * e_y;
        let term = odd.abs().max(even.abs());
        if term > noise && best.as_ref().map_or(true, |b| term > b.1) {
            best = Some((label, term));
        }
    }
    best
}

/// A direction of [`probe_directions`] in which the model has no finite value
/// at one standard uncertainty from the estimates, or at half of one, although
/// every input is then at a value that it can take (`inside`: strictly within
/// the range of its distribution). Directions of one input come first.
/// Returns the inputs of the direction (empty for a pattern of all inputs).
pub(crate) fn undefined_near(
    f: &dyn Fn(&[f64]) -> f64,
    inside: &dyn Fn(usize, f64) -> bool,
    x: &[f64],
    u: &[f64],
    correlation: &[Vec<f64>],
) -> Option<Vec<usize>> {
    let active: Vec<usize> = (0..x.len()).filter(|&i| u[i] > 0.0 && u[i].is_finite()).collect();
    let mut shifted = x.to_vec();
    for (members, label) in probe_directions(&active, correlation) {
        for t in [1.0, -1.0, 0.5, -0.5] {
            shifted.copy_from_slice(x);
            for &(i, step) in &members {
                shifted[i] += t * step * u[i];
            }
            if members.iter().all(|&(i, _)| inside(i, shifted[i])) && !f(&shifted).is_finite() {
                return Some(label);
            }
        }
    }
    None
}

/// What the rounding of the arguments of the model contributes to a model value near the estimates: an input
/// value x_i + δ is a floating-point number, off by up to ε|x_i|/2 from the value meant, and the model passes
/// this on with its slope (see [`partial_slopes`]).
fn input_rounding(x: &[f64], u: &[f64], slope: &[f64]) -> f64 {
    0.5 * f64::EPSILON * (0..x.len()).filter(|&i| u[i] > 0.0).map(|i| slope[i] * x[i].abs()).sum::<f64>()
}

/// |f(x ± u_i e_i) − y|/u_i, the larger of the two: the slope of the model in each input over one standard
/// uncertainty, without derivatives (zero for an input without uncertainty, or where the model is not defined).
fn partial_slopes(f: &dyn Fn(&[f64]) -> f64, x: &[f64], u: &[f64], y: f64) -> Vec<f64> {
    let mut shifted = x.to_vec();
    (0..x.len())
        .map(|i| {
            if !(u[i] > 0.0 && u[i].is_finite()) {
                return 0.0;
            }
            let mut slope = 0.0_f64;
            for sign in [1.0, -1.0] {
                shifted[i] = x[i] + sign * u[i];
                let v = f(&shifted);
                if v.is_finite() {
                    slope = slope.max((v - y).abs() / u[i]);
                }
            }
            shifted[i] = x[i];
            slope
        })
        .collect()
}

/// What the rounding of the arguments x_i + tδ_i of a direction contributes to a combination of four or five
/// model values such as those of [`beyond_second_order`]: each argument is off by up to ε(|x_i| + |δ_i|)/2, the
/// combinations weigh the model values with a total of at most 20/3, and the slope away from the estimates can
/// exceed the one measured over ±u(x_i), for which a factor of about two is left: 8 ε Σ slope_i (|x_i| + |δ_i|).
pub(crate) fn argument_rounding(members: &[(usize, f64)], x: &[f64], u: &[f64], slope: impl Fn(usize) -> f64) -> f64 {
    8.0 * f64::EPSILON * members.iter().map(|&(i, step)| slope(i) * (x[i].abs() + (step * u[i]).abs())).sum::<f64>()
}

/// The terms of the quadratic form Σ u_i(y)² + 2 Σ r_ij u_i(y) u_j(y) of the
/// contributions u_i(y) = c_i u(x_i), each product without rounding error
/// (as the sum of two or three numbers), for [`exact_sum`].
pub(crate) struct QuadraticForm {
    pub terms: Vec<f64>,
    /// Sum of the magnitudes of the terms.
    pub magnitude: f64,
    /// Magnitude of the correlation terms with a coefficient other than ±1, which is a rounded number in general.
    rounded_r: f64,
    /// Σ |u_i(y)| |Σ_j r_ij u_j(y)|: half the change of the form with the relative error of the contributions.
    gradient: f64,
}

impl QuadraticForm {
    /// What the exact sum does not know: the contributions are themselves
    /// rounded (a few units in the last place, taken as 4ε), and so are the
    /// correlation coefficients other than ±1 (ε). To the first order the
    /// variance changes by 2 Σ |u_i(y)| |Σ_j r_ij u_j(y)| times the relative
    /// error of the contributions, which is small when they cancel; the
    /// second-order term is of the size of the squared error. `magnitude` is
    /// that of all the terms that are summed.
    pub fn rounding(&self, magnitude: f64) -> f64 {
        let eps = f64::EPSILON;
        8.0 * eps * self.gradient + 16.0 * eps * eps * magnitude + eps * self.rounded_r
    }
}

pub(crate) fn quadratic_form(ui_y: &[f64], correlation: &[Vec<f64>]) -> QuadraticForm {
    let n = ui_y.len();
    let mut terms: Vec<f64> = Vec::with_capacity(2 * n + 1);
    let mut magnitude = 0.0;
    let mut rounded_r = 0.0;
    for i in 0..n {
        let (hi, lo) = two_product(ui_y[i], ui_y[i]);
        terms.extend([hi, lo]);
        magnitude += hi;
        for j in (i + 1)..n {
            let r = correlation[i][j];
            if r != 0.0 {
                let (p, p_lo) = two_product(ui_y[i], ui_y[j]);
                let (hi, lo) = two_product(p, r);
                terms.extend([2.0 * hi, 2.0 * lo, 2.0 * p_lo * r]);
                magnitude += 2.0 * hi.abs();
                if r.abs() != 1.0 {
                    rounded_r += 2.0 * hi.abs();
                }
            }
        }
    }
    let gradient: f64 = (0..n)
        .map(|i| {
            let row: Vec<f64> = (0..n).map(|j| if i == j { ui_y[j] } else { correlation[i][j] * ui_y[j] }).collect();
            ui_y[i].abs() * exact_sum(&row).abs()
        })
        .sum();
    QuadraticForm { terms, magnitude, rounded_r, gradient }
}

/// The variance that the exact sum of a quadratic form gives, and the
/// warning that goes with it. A variance that is negative within the
/// rounding of its terms, or within the tolerance with which a correlation
/// matrix is accepted (rounded coefficients that miss positive
/// semi-definiteness), is zero within what the coefficients say. A positive
/// one is flagged when fewer than six significant digits of its square root
/// remain. One that is more negative is returned as it is, for the caller to
/// refuse.
pub(crate) fn cancellation(variance: f64, magnitude: f64, rounding: f64) -> (f64, Option<GumWarning>) {
    if !(variance.is_finite() && magnitude.is_finite() && rounding.is_finite()) {
        // Terms that overflow say nothing about cancellation; the caller refuses a variance that is not finite.
        return (if variance.is_finite() { f64::NAN } else { variance }, None);
    }
    if variance < 0.0 && (-variance <= rounding || -variance <= 1e-12 * magnitude) {
        (0.0, Some(GumWarning::Cancellation { ratio: 0.0, digits: 0 }))
    } else if variance > 0.0 && 0.5 * rounding > 1e-6 * variance {
        // Relative error of u_c(y), half of that of the variance. Six digits and more are not worth a warning.
        let relative_error = 0.5 * rounding / variance;
        let digits = if relative_error >= 0.1 { 0 } else { (-relative_error.log10()).floor().max(0.0) as u32 };
        (variance, Some(GumWarning::Cancellation { ratio: variance / magnitude, digits }))
    } else {
        (variance, None)
    }
}

/// The directions in which a model is evaluated away from the estimates. For
/// independent inputs: every single uncertain input, every pair with equal
/// and with opposite signs (up to 48 inputs), all inputs together, and a
/// fixed set of sign patterns of all inputs, each input moving by its
/// standard uncertainty.
///
/// Correlated inputs do not vary independently. With r(X1, X2) = 1 the two
/// move together: a direction in which one of them moves alone, or in which
/// they move against each other, is one that the inputs never take, and a
/// model such as X1/X2 that is constant where the inputs can be is not
/// nonlinear there. A sign pattern s is therefore mapped to the direction
/// U R s (U the standard uncertainties, R the correlation matrix), the
/// position that the inputs take on average when those of the pattern are
/// displaced, scaled by √(k/sᵀRs) for a pattern of k inputs: its Mahalanobis
/// length is then √k, that of the pattern for independent inputs. A pattern
/// with sᵀRs = 0 (inputs with r = ±1 moved against their correlation) is no
/// direction at all and is left out. For R = I these are the directions of
/// the first paragraph, to the last bit.
///
/// Each direction is the inputs that move, with their steps in units of
/// u(x_i), and the inputs it is named after (none for a pattern of all
/// inputs).
pub(crate) type ProbeDirection = (Vec<(usize, f64)>, Vec<usize>);

/// The direction U R s of a sign pattern s (see [`probe_directions`]) over the inputs `active`, in units of
/// u(x_i) and scaled to the Mahalanobis length of the pattern for independent inputs; none if sᵀRs = 0.
pub(crate) fn conditional_direction(
    pattern: &[(usize, f64)],
    active: &[usize],
    correlation: &[Vec<f64>],
) -> Option<Vec<(usize, f64)>> {
    let steps: Vec<(usize, f64)> = active
        .iter()
        .map(|&k| (k, pattern.iter().map(|&(j, sign)| if j == k { sign } else { correlation[k][j] * sign }).sum()))
        .collect();
    let step_of = |j: usize| steps.iter().find(|m| m.0 == j).map_or(0.0, |m| m.1);
    let length2: f64 = pattern.iter().map(|&(j, sign)| sign * step_of(j)).sum();
    let k = pattern.len() as f64;
    if !(length2 > 1e-12 * k) {
        return None;
    }
    let scale = if length2 == k { 1.0 } else { (k / length2).sqrt() };
    Some(steps.into_iter().filter(|m| m.1 != 0.0).map(|(i, step)| (i, scale * step)).collect())
}

/// Variance of the second- and third-order Taylor terms for normally distributed inputs with the covariance
/// matrix Σ over the inputs `which` [Mana & Pennecchi, Metrologia 44 (2007) 246]:
/// ½ Σ_ijkl f_ij f_kl Σ_jk Σ_li + Σ_ijkl c_l f_ijk Σ_li Σ_jk.
fn higher_order_variance(
    first: &[Expr],
    c: &[f64],
    x: &[f64],
    u: &[f64],
    correlation: &[Vec<f64>],
    which: &[usize],
) -> f64 {
    let m = which.len();
    let cov = |a: usize, b: usize| {
        let (i, j) = (which[a], which[b]);
        if i == j {
            u[i] * u[i]
        } else {
            correlation[i][j] * u[i] * u[j]
        }
    };
    let second: Vec<Vec<Expr>> = which.iter().map(|&i| which.iter().map(|&j| first[i].diff(j)).collect()).collect();
    let h: Vec<Vec<f64>> = second.iter().map(|row| row.iter().map(|e| e.eval(x)).collect()).collect();
    let hs: Vec<Vec<f64>> =
        (0..m).map(|a| (0..m).map(|b| (0..m).map(|k| h[a][k] * cov(k, b)).sum()).collect()).collect();
    let mut v = 0.0;
    for a in 0..m {
        for b in 0..m {
            v += 0.5 * hs[a][b] * hs[b][a];
        }
    }
    for i in 0..m {
        let csig: f64 = (0..m).map(|l| c[which[l]] * cov(l, i)).sum();
        if csig == 0.0 {
            continue;
        }
        for j in 0..m {
            for k in 0..m {
                if cov(j, k) != 0.0 {
                    v += csig * second[i][j].diff(which[k]).eval(x) * cov(j, k);
                }
            }
        }
    }
    v
}

pub(crate) fn probe_directions(active: &[usize], correlation: &[Vec<f64>]) -> Vec<ProbeDirection> {
    const PAIR_LIMIT: usize = 48;
    const PATTERNS: usize = 16;
    let direction = |pattern: &[(usize, f64)]| conditional_direction(pattern, active, correlation);
    let named = |members: &[(usize, f64)]| members.iter().map(|m| m.0).collect::<Vec<usize>>();
    let mut out: Vec<ProbeDirection> = Vec::new();
    for &i in active {
        if let Some(members) = direction(&[(i, 1.0)]) {
            let label = named(&members);
            out.push((members, label));
        }
    }
    if active.len() >= 2 && active.len() <= PAIR_LIMIT {
        for (a, &i) in active.iter().enumerate() {
            for &j in &active[a + 1..] {
                for sign in [1.0, -1.0] {
                    if let Some(members) = direction(&[(i, 1.0), (j, sign)]) {
                        let label = named(&members);
                        out.push((members, label));
                    }
                }
            }
        }
    }
    if active.len() >= 3 {
        // All inputs together, then fixed sign patterns (a linear congruential sequence, the same for every run).
        let mut state: u64 = 0x9E37_79B9_7F4A_7C15;
        for pattern in 0..PATTERNS {
            let signs: Vec<(usize, f64)> = active
                .iter()
                .map(|&i| {
                    if pattern == 0 {
                        return (i, 1.0);
                    }
                    state = state.wrapping_mul(6_364_136_223_846_793_005).wrapping_add(1_442_695_040_888_963_407);
                    (i, if (state >> 63) == 0 { 1.0 } else { -1.0 })
                })
                .collect();
            if let Some(members) = direction(&signs) {
                out.push((members, Vec::new()));
            }
        }
    }
    out
}

/// Kragten's spreadsheet approximation of the law of propagation of
/// uncertainty: the contribution of each input is the change of the output
/// when the input is moved by its standard uncertainty,
/// Δᵢ = f(…, xᵢ + u(xᵢ), …) − f(x), and u_c² = ΣΔᵢ² + 2ΣΣ ΔᵢΔⱼ r(xᵢ, xⱼ)
/// [Kragten, Analyst 119 (1994) 2161; EURACHEM/CITAC QUAM:2012 Appendix E.2].
/// It differs from the exact first-order result when the model is not linear
/// over ±u(xᵢ); it is provided for comparison with spreadsheet evaluations.
#[derive(Clone, Debug, PartialEq)]
pub struct Kragten {
    pub contributions: Vec<f64>,
    pub combined_standard_uncertainty: f64,
}

/// Evaluates the Kragten approximation for a model.
pub fn kragten(model: &Model) -> Result<Kragten, UncError> {
    let x = model.estimates();
    let y = model.evaluate(&x);
    let n = model.n_inputs();
    let mut contributions = Vec::with_capacity(n);
    for i in 0..n {
        let mut xi = x.clone();
        xi[i] += model.inputs[i].gum_standard_uncertainty();
        let d = model.evaluate(&xi) - y;
        if !d.is_finite() {
            return Err(UncError::ModelNotDefined(format!(
                "the model is not defined at {} + u({})",
                model.inputs[i].name, model.inputs[i].name
            )));
        }
        contributions.push(d);
    }
    let mut var: f64 = contributions.iter().map(|d| d * d).sum();
    for i in 0..n {
        for j in (i + 1)..n {
            var += 2.0 * contributions[i] * contributions[j] * model.correlation[i][j];
        }
    }
    Ok(Kragten { contributions, combined_standard_uncertainty: var.max(0.0).sqrt() })
}

/// Share of u_c(y) above which a term of the third or a higher order is
/// reported ([`GumWarning::BeyondSecondOrder`]), as for the other warnings
/// about nonlinearity.
pub const BEYOND_SECOND_ORDER_SHARE: f64 = 0.1;

/// Share of u_c(y) above which the rounding error of the model values is
/// reported ([`GumWarning::ModelRounding`]).
pub const MODEL_ROUNDING_SHARE: f64 = 0.1;

/// Applies the GUM uncertainty framework to a model.
pub fn evaluate(model: &Model, options: &GumOptions) -> Result<GumResult, UncError> {
    let n = model.n_inputs();
    let x = model.estimates();
    let u: Vec<f64> = model.inputs.iter().map(|q| q.gum_standard_uncertainty()).collect();
    let nu: Vec<f64> = model.inputs.iter().map(|q| q.gum_dof()).collect();
    let mut warnings = Vec::new();

    let y = model.evaluate(&x);
    let first: Vec<Expr> = (0..n).map(|i| model.expr.diff(i)).collect();
    let c: Vec<f64> = first.iter().map(|d| d.eval(&x)).collect();
    if let Some(i) = c.iter().position(|v| !v.is_finite()) {
        return Err(UncError::ModelNotDefined(format!(
            "sensitivity coefficient for {} is not finite at the estimates",
            model.inputs[i].name
        )));
    }

    let ui_y: Vec<f64> = (0..n).map(|i| c[i] * u[i]).collect();
    let first_order_var: f64 = ui_y.iter().map(|v| v * v).sum();

    let mut correlation_var = 0.0;
    for i in 0..n {
        for j in (i + 1)..n {
            let r = model.correlation[i][j];
            if r != 0.0 {
                correlation_var += 2.0 * ui_y[i] * ui_y[j] * r;
            }
        }
    }

    // Second-order term of the estimate [GUM H.10; Amd.1:2026, note 1 to
    // 4.1.4]: ½ Σ_i Σ_j ∂²f/∂x_i∂x_j u(x_i, x_j).
    let mut second_order_term = 0.0;
    for i in 0..n {
        if u[i] == 0.0 {
            continue;
        }
        for j in 0..n {
            let r = if i == j { 1.0 } else { model.correlation[i][j] };
            if u[j] == 0.0 || r == 0.0 {
                continue;
            }
            let fij = first[i].diff(j).eval(&x);
            if fij.is_finite() {
                second_order_term += 0.5 * fij * r * u[i] * u[j];
            }
        }
    }

    let mut higher_order_var = 0.0;
    // Largest |∂²f/∂x_i∂x_j| u(x_i) u(x_j): the size of the second-order terms as a contribution to u_c(y).
    let mut second_order_amplitude = 0.0_f64;
    if options.higher_order {
        if model.inputs.iter().any(|q| !q.distribution.is_gaussian() && u_nonzero(q)) {
            warnings.push(GumWarning::HigherOrderNonGaussian);
        }
        // Second- and third-order Taylor terms for (multivariate) normal inputs
        // with covariance matrix Σ [Mana & Pennecchi, Metrologia 44 (2007) 246]:
        //   ½ Σ_ijkl f_ij f_kl Σ_jk Σ_li  +  Σ_ijkl c_l f_ijk Σ_li Σ_jk,
        // which for independent inputs is the expression of the GUM 5.1.2 note,
        // Σ_i Σ_j [½ f_ij² + c_i f_ijj] u²(x_i) u²(x_j).
        let active: Vec<usize> = (0..n).filter(|&i| u[i] > 0.0).collect();
        let cov = |i: usize, j: usize| -> f64 {
            if i == j {
                u[i] * u[i]
            } else {
                model.correlation[i][j] * u[i] * u[j]
            }
        };
        let m = active.len();
        let sigma: Vec<Vec<f64>> = active.iter().map(|&i| active.iter().map(|&j| cov(i, j)).collect()).collect();
        let second_exprs: Vec<Vec<Expr>> =
            active.iter().map(|&i| active.iter().map(|&j| first[i].diff(j)).collect()).collect();
        let h: Vec<Vec<f64>> = second_exprs.iter().map(|row| row.iter().map(|e| e.eval(&x)).collect()).collect();
        // The terms are formed from variances and covariances. Where one of these underflows or overflows
        // although the standard uncertainties do not, the terms cannot be formed; that matters unless every
        // second and third derivative with respect to the input is zero at the estimates.
        let out_of_range = |a: usize| {
            (0..m).any(|b| (a == b || model.correlation[active[a]][active[b]] != 0.0) && !sigma[a][b].is_normal())
        };
        let nonlinear = |a: usize| {
            (0..m).any(|b| h[a][b] != 0.0 || (0..m).any(|k| second_exprs[a][b].diff(active[k]).eval(&x) != 0.0))
        };
        let lost: Vec<&str> = (0..m)
            .filter(|&a| out_of_range(a) && nonlinear(a))
            .map(|a| model.inputs[active[a]].name.as_str())
            .collect();
        if !lost.is_empty() {
            return Err(UncError::NotRepresentable(format!(
                "the higher-order terms need the variances and covariances of {}, which underflow or overflow; \
                 express the quantities in other units",
                lost.join(", ")
            )));
        }
        for a in 0..m {
            for b in 0..m {
                let (ua, ub) = (u[active[a]], u[active[b]]);
                second_order_amplitude = second_order_amplitude.max(h[a][b].abs() * ua.max(ub) * ua.min(ub));
            }
        }
        // ½ tr((HΣ)²)
        let hs: Vec<Vec<f64>> =
            (0..m).map(|a| (0..m).map(|b| (0..m).map(|k| h[a][k] * sigma[k][b]).sum()).collect()).collect();
        let mut v2 = 0.0;
        for a in 0..m {
            for b in 0..m {
                v2 += 0.5 * hs[a][b] * hs[b][a];
            }
        }
        // Σ_l Σ_ijk c_l f_ijk Σ_li Σ_jk
        let mut v3 = 0.0;
        for i in 0..m {
            let csig: f64 = (0..m).map(|l| c[active[l]] * sigma[l][i]).sum();
            if csig == 0.0 {
                continue;
            }
            for j in 0..m {
                for k in 0..m {
                    if sigma[j][k] == 0.0 {
                        continue;
                    }
                    let fijk = second_exprs[i][j].diff(active[k]).eval(&x);
                    v3 += csig * fijk * sigma[j][k];
                }
            }
        }
        higher_order_var = v2 + v3;
        if !higher_order_var.is_finite() {
            return Err(UncError::ModelNotDefined("higher-order terms are not finite at the estimates".into()));
        }
    }

    // Inputs whose first-order contribution vanishes although they are
    // uncertain: estimate the second-order variance a first-order evaluation
    // misses (terms of the GUM 5.1.2 note involving these inputs).
    if !options.higher_order {
        let scale = first_order_var.sqrt();
        let zero: Vec<usize> =
            (0..n).filter(|&i| u[i] > 0.0 && (ui_y[i].abs() <= 1e-12 * scale || c[i] == 0.0)).collect();
        if !zero.is_empty() {
            let uncertain: Vec<usize> = (0..n).filter(|&i| u[i] > 0.0).collect();
            let correlated =
                uncertain.iter().any(|&i| uncertain.iter().any(|&j| i != j && model.correlation[i][j] != 0.0));
            let mut missed = 0.0;
            if correlated {
                // The expression of the GUM 5.1.2 note is that of independent inputs. With correlations the
                // terms are those of the covariance matrix (see the higher-order terms above): what the inputs
                // with a sensitivity coefficient of zero add to them. (X1 − X2)² with r = 1 and equal
                // uncertainties is constant and misses nothing.
                let others: Vec<usize> = uncertain.iter().copied().filter(|i| !zero.contains(i)).collect();
                let all = higher_order_variance(&first, &c, &x, &u, &model.correlation, &uncertain);
                let rest = higher_order_variance(&first, &c, &x, &u, &model.correlation, &others);
                if all.is_finite() && rest.is_finite() {
                    missed = all - rest;
                }
            } else {
                for i in 0..n {
                    for j in 0..n {
                        if u[i] == 0.0 || u[j] == 0.0 || !(zero.contains(&i) || zero.contains(&j)) {
                            continue;
                        }
                        let dij = first[i].diff(j);
                        let second = dij.eval(&x);
                        let third = dij.diff(j).eval(&x);
                        if second.is_finite() && third.is_finite() {
                            missed += (0.5 * second * second + c[i] * third) * u[i].powi(2) * u[j].powi(2);
                        }
                    }
                }
            }
            let total = first_order_var + missed;
            if missed > 0.0 && total > 0.0 && missed / total > 0.01 {
                let mut inputs: Vec<String> = zero
                    .iter()
                    .filter(|&&i| (0..n).any(|j| u[j] > 0.0 && first[i].diff(j).eval(&x) != 0.0))
                    .map(|&i| model.inputs[i].name.clone())
                    .collect();
                if inputs.is_empty() {
                    inputs = zero.iter().map(|&i| model.inputs[i].name.clone()).collect();
                }
                warnings.push(GumWarning::ZeroSensitivity { inputs, missing_share: missed / total });
            }
        }
    }

    // No input has a first-order contribution, although the model is curved at
    // the estimates in inputs that are uncertain. A first-order evaluation
    // then gives u_c(y) = 0 (flagged above unless the missed variance is out
    // of range); with the higher-order terms u_c(y) comes from them alone.
    if ui_y.iter().all(|v| *v == 0.0) {
        // Curved where the inputs can be: Σ_k ∂²f/∂x_i∂x_k u(x_k, x_j) ≠ 0 for some j, which for independent
        // inputs is a second derivative that is not zero. Fully correlated inputs can leave a model that is
        // curved in each of them constant, as (X1 − X2)² with r = 1 and equal uncertainties.
        let curved_with = |i: usize, j: usize| {
            let terms: Vec<f64> = (0..n)
                .filter(|&k| u[k] > 0.0 && (k == j || model.correlation[k][j] != 0.0))
                .map(|k| {
                    let r = if k == j { 1.0 } else { model.correlation[k][j] };
                    first[i].diff(k).eval(&x) * r * u[k]
                })
                .collect();
            exact_sum(&terms).abs() > 1e-12 * terms.iter().map(|t| t.abs()).sum::<f64>()
        };
        let curved: Vec<String> = (0..n)
            .filter(|&i| u[i] > 0.0 && (0..n).any(|j| u[j] > 0.0 && curved_with(i, j)))
            .map(|i| model.inputs[i].name.clone())
            .collect();
        // Curvature in single inputs can still cancel over their joint distribution: X1² − X2² with r = 1 and
        // equal uncertainties is constant although it is curved in each input and in each pair of the sums
        // above. What decides is the variance of the second-order terms, ½ tr((HΣ)²), which is zero exactly
        // when the quadratic form of the second derivatives vanishes wherever the inputs can be. With
        // A_ij = ∂²f/∂x_i∂x_j u(x_i) u(x_j) and the correlation matrix R it is ½ tr((AR)²); A is divided by
        // its largest element, so that the test does not depend on the size of the uncertainties (the
        // variance itself underflows for u = 10⁻¹⁰⁰).
        let uncertain: Vec<usize> = (0..n).filter(|&i| u[i] > 0.0).collect();
        let m = uncertain.len();
        let a: Vec<Vec<f64>> = uncertain
            .iter()
            .map(|&i| uncertain.iter().map(|&j| first[i].diff(j).eval(&x) * u[i] * u[j]).collect())
            .collect();
        let size = a.iter().flatten().map(|v| v.abs()).fold(0.0_f64, f64::max);
        let cancels = size > 0.0 && size.is_finite() && {
            let r = |p: usize, q: usize| if p == q { 1.0 } else { model.correlation[uncertain[p]][uncertain[q]] };
            // (AR)_pq / size
            let ar: Vec<Vec<f64>> = (0..m)
                .map(|p| {
                    (0..m).map(|q| exact_sum(&(0..m).map(|k| a[p][k] / size * r(k, q)).collect::<Vec<_>>())).collect()
                })
                .collect();
            let terms: Vec<f64> =
                (0..m).flat_map(|p| (0..m).map(move |q| (p, q))).map(|(p, q)| ar[p][q] * ar[q][p]).collect();
            exact_sum(&terms).abs() <= 1e-12
        };
        if !curved.is_empty() && !cancels {
            if options.higher_order {
                warnings.push(GumWarning::HigherOrderTermsAlone { inputs: curved });
            } else if !warnings.iter().any(|w| matches!(w, GumWarning::ZeroSensitivity { .. })) {
                warnings.push(GumWarning::ZeroSensitivity { inputs: curved, missing_share: 1.0 });
            }
        }
    }

    // The combined variance is the quadratic form Σ u_i(y)² + 2 Σ r_ij u_i(y) u_j(y) of the contributions. Its
    // products are formed without rounding error (each as a sum of two numbers) and summed without rounding
    // between them: contributions that cancel through a correlation coefficient of ±1 then neither take a small
    // third contribution with them nor leave a variance that is negative by the rounding of its terms.
    let form = quadratic_form(&ui_y, &model.correlation);
    let first_order_combined = exact_sum(&form.terms);
    let mut terms = form.terms.clone();
    terms.push(higher_order_var);
    let magnitude = form.magnitude + higher_order_var.abs();
    let (combined_var, cancelled) = cancellation(exact_sum(&terms), magnitude, form.rounding(magnitude));
    warnings.extend(cancelled);
    if !combined_var.is_finite() {
        // The squares of the contributions, or their sum, are beyond the largest floating-point number
        // (contributions above about 10¹⁵⁴), although the contributions themselves are not.
        return Err(UncError::NotRepresentable(
            "the combined variance overflows; express the quantities in other units".into(),
        ));
    }
    if !(combined_var >= 0.0) {
        if higher_order_var < 0.0 && first_order_combined >= 0.0 {
            // The first-order variance is not negative: the terms of higher order (GUM 5.1.2, note) took more
            // than all of it. The series is then no description of the model over these uncertainties, and
            // the cause is not a correlation coefficient.
            return Err(UncError::Unsupported(format!(
                "the terms of higher order make the combined variance negative (first-order variance \
                 {first_order_combined:e}, higher-order terms {higher_order_var:e}): the Taylor series does not \
                 describe the model over these uncertainties; evaluate without `higher_order` and use the \
                 Monte Carlo method"
            )));
        }
        return Err(UncError::ModelNotDefined(
            "the combined variance is negative; check the correlation coefficients".into(),
        ));
    }
    let uc = combined_var.sqrt();
    let estimate = if options.higher_order { y + second_order_term } else { y };
    if !uc.is_finite() || !estimate.is_finite() {
        return Err(UncError::NotRepresentable(
            "the combined standard uncertainty overflows; express the quantities in other units".into(),
        ));
    }
    // Underflow: even the largest contribution has a square below the
    // smallest normal number, or is itself lost as the product of a
    // sensitivity coefficient and a standard uncertainty that are not zero.
    // (A variance of exactly zero from contributions of ordinary size, e.g.
    // X1 − X2 with r = 1, is a legitimate result; a contribution that is lost
    // beside one of ordinary size is negligible.)
    let lost = (0..n).any(|i| c[i] != 0.0 && u[i] != 0.0 && ui_y[i] == 0.0);
    let largest = ui_y.iter().fold(second_order_amplitude, |a, v| a.max(v.abs()));
    if (largest > 0.0 || lost) && largest * largest < f64::MIN_POSITIVE {
        return Err(UncError::NotRepresentable(
            "the combined variance underflows; express the quantities in other units".into(),
        ));
    }
    if !options.higher_order && uc > 0.0 && second_order_term.abs() > 0.1 * uc {
        warnings.push(GumWarning::NonlinearEstimate { term: second_order_term, ratio: second_order_term.abs() / uc });
    }

    // Inputs on which the model depends although neither the sensitivity
    // coefficient nor the second-order term sees it at the estimates.
    let mut unseen = Vec::new();
    let mut change = 0.0_f64;
    let uncertain: Vec<usize> = (0..n).filter(|&i| u[i] > 0.0 && u[i].is_finite()).collect();
    let slope = partial_slopes(&|v| model.evaluate(v), &x, &u, y);
    let e_y = Some(model.rounding_error(&x)).filter(|e| e.is_finite()).unwrap_or(0.0);
    for i in 0..n {
        if u[i] == 0.0 {
            continue;
        }
        // X_i moves by its standard uncertainty and the inputs correlated with it follow (see
        // `probe_directions`): for independent inputs, X_i alone.
        let members = if uncertain.contains(&i) {
            conditional_direction(&[(i, 1.0)], &uncertain, &model.correlation).unwrap_or_else(|| vec![(i, 1.0)])
        } else {
            vec![(i, 1.0)]
        };
        let mut d = 0.0_f64;
        let mut size = y.abs();
        // Rounding inside the model at the displaced points (see `beyond_second_order`).
        let mut inside = 0.0_f64;
        for sign in [-1.0, 1.0] {
            let mut shifted = x.clone();
            for &(k, step) in &members {
                shifted[k] += sign * step * u[k];
            }
            let v = model.evaluate(&shifted);
            if v.is_finite() {
                d = d.max((v - y).abs());
                size = size.max(v.abs());
                let e = model.rounding_error(&shifted);
                inside = inside.max(if e.is_finite() { e } else { 0.0 });
            }
        }
        // A change within the rounding of the model values and of their arguments is not a dependence (it
        // matters where u_c(y) is zero and any change exceeds a tenth of it).
        let noise = 1e3 * f64::EPSILON * size + argument_rounding(&members, &x, &u, |k| slope[k]) + inside + e_y;
        // What the sensitivity coefficients and the second derivatives give for this displacement.
        let linear: f64 = members.iter().map(|&(k, step)| c[k] * (step * u[k])).sum();
        let mut quadratic = 0.0;
        for &(k, step_k) in &members {
            for &(l, step_l) in &members {
                let second = first[k].diff(l).eval(&x);
                if second.is_finite() {
                    quadratic += second * (step_k * u[k]) * (step_l * u[l]);
                }
            }
        }
        let seen = linear.abs() + 0.5 * quadratic.abs();
        if d > noise && d > 0.1 * uc && seen < 0.01 * d {
            unseen.push(model.inputs[i].name.clone());
            change = change.max(d);
        }
    }
    let unseen_names = unseen.clone();
    if !unseen.is_empty() {
        warnings.push(GumWarning::UnseenDependence { inputs: unseen, change });
    }

    // Terms of the third or a higher order, which neither the first-order evaluation nor the higher-order
    // terms of the GUM 5.1.2 note contain.
    let found =
        beyond_second_order(&|v| model.evaluate(v), &|v| model.rounding_error(v), &x, &u, &model.correlation, y);
    if let Some((members, term)) = found {
        let names: Vec<String> = members.iter().map(|&i| model.inputs[i].name.clone()).collect();
        let reported = names.len() == 1 && unseen_names.contains(&names[0]);
        if term > BEYOND_SECOND_ORDER_SHARE * uc && !reported {
            warnings.push(GumWarning::BeyondSecondOrder {
                inputs: names,
                term,
                ratio: if uc > 0.0 { term / uc } else { f64::INFINITY },
            });
        }
    }

    // The model has no value at inputs that lie a standard uncertainty from the estimates.
    let inside = |i: usize, v: f64| {
        let (low, high) = model.inputs[i].distribution.support();
        v > low && v < high
    };
    if let Some(members) = undefined_near(&|v| model.evaluate(v), &inside, &x, &u, &model.correlation) {
        warnings.push(GumWarning::UndefinedNearEstimates {
            inputs: members.iter().map(|&i| model.inputs[i].name.clone()).collect(),
        });
    }

    // Rounding inside the model that is not small against u_c(y): of the value at the estimates, or of values
    // at inputs near the estimates only.
    if uc > 0.0 {
        let near = e_y + input_rounding(&x, &u, &slope);
        if e_y > MODEL_ROUNDING_SHARE * uc {
            warnings.push(GumWarning::ModelRounding { error: e_y, ratio: e_y / uc, at_estimates: true });
        } else if near > MODEL_ROUNDING_SHARE * uc {
            warnings.push(GumWarning::ModelRounding { error: near, ratio: near / uc, at_estimates: false });
        }
    }

    // Welch–Satterthwaite [GUM G.2b]. Higher-order variance is treated as
    // having infinite degrees of freedom (documented assumption). Inputs of
    // an ensemble (same data, same ν) form one component whose variance
    // includes their covariances [Willink 2007, §4.1.1; GTC]. A correlation
    // between inputs with finite ν outside a common ensemble invalidates the
    // formula [GUM G.4.1]; it is applied anyway, with a warning.
    let ensemble_of = |i: usize| model.ensembles.iter().position(|e| e.contains(&i));
    let unsupported_correlation = (0..n).any(|i| {
        (i + 1..n).any(|j| {
            model.correlation[i][j] != 0.0
                && (nu[i].is_finite() || nu[j].is_finite())
                && !(ensemble_of(i).is_some() && ensemble_of(i) == ensemble_of(j))
        })
    });
    if unsupported_correlation {
        warnings.push(GumWarning::WelchSatterthwaiteCorrelated);
    }
    let mut components: Vec<(f64, f64)> =
        (0..n).filter(|&i| ensemble_of(i).is_none() && ui_y[i] != 0.0).map(|i| (ui_y[i] * ui_y[i], nu[i])).collect();
    for e in &model.ensembles {
        let v: f64 =
            e.iter().map(|&i| e.iter().map(|&j| ui_y[i] * ui_y[j] * model.correlation[i][j]).sum::<f64>()).sum();
        if v != 0.0 {
            components.push((v, nu[e[0]]));
        }
    }
    let has_finite = components.iter().any(|c| c.1.is_finite());
    let denom: f64 = components.iter().filter(|c| c.1.is_finite()).map(|&(v, nu_i)| v * v / nu_i).sum();
    let uc4 = uc.powi(4);
    let nu_eff = if !has_finite {
        f64::INFINITY
    } else if uc4.is_normal() && denom.is_normal() {
        (uc4 / denom).min(f64::MAX)
    } else {
        // The fourth powers are outside the range of floating-point numbers although u_c(y) is not (u_c(y)
        // beyond about 1e±77): the same formula on the ratios u_i²(y)/u_c²(y), which are of ordinary size.
        let d: f64 = components.iter().filter(|c| c.1.is_finite()).map(|&(v, nu_i)| (v / uc / uc).powi(2) / nu_i).sum();
        if d > 0.0 {
            (1.0 / d).min(f64::MAX)
        } else {
            f64::INFINITY
        }
    };
    // G.2c: ν_eff ≤ Σ ν_i (an ensemble counts once). Without any first-order
    // contribution the formula has no component and the sum no term: ν_eff
    // is then infinite, not the value of an empty sum.
    // The bound holds for the components of the formula; variance from the
    // higher-order terms is a further component with infinite degrees of
    // freedom, with which the sum is infinite.
    let nu_sum: f64 = if higher_order_var > 0.0 { f64::INFINITY } else { components.iter().map(|c| c.1).sum() };
    // A lower bound of the same kind. For independent components the formula gives at least the smallest of
    // their degrees of freedom, since Σ u_i⁴/ν_i ≤ (Σ u_i²)²/ν_min. A smaller value arises only where
    // correlated inputs with finite degrees of freedom cancel in u_c(y), which the formula does not cover
    // [GUM G.4.1] and for which the warning above is given: u_c⁴(y) then tends to zero while the denominator
    // does not, and the coverage factor of the t-distribution grows without limit (ν = 0.1 gives 1.7 × 10¹²
    // at 95 %). No combination of quantities that each have at least one degree of freedom has fewer than
    // one, so the value is not taken below 1, or below the smallest ν_i where an input has less than one.
    let nu_min = components.iter().map(|c| c.1).fold(f64::INFINITY, f64::min).min(1.0);
    let nu_eff = if components.is_empty() { f64::INFINITY } else { nu_eff.min(nu_sum).max(nu_min) };

    let (k, p) = match options.coverage {
        CoverageSpec::Factor(k) => {
            if !(k > 0.0) {
                return Err(UncError::InvalidOption("coverage factor must be positive".into()));
            }
            (k, 2.0 * crate::special::normal_cdf(k) - 1.0)
        }
        CoverageSpec::Probability(p) | CoverageSpec::DominantRectangular(p) => {
            if !(p > 0.0 && p < 1.0) {
                return Err(UncError::InvalidOption("coverage probability must lie in (0, 1)".into()));
            }
            let nu_k = match options.dof_rounding {
                _ if nu_eff.is_infinite() => f64::INFINITY,
                DofRounding::Truncate => truncated_dof(nu_eff),
                DofRounding::Exact => nu_eff,
            };
            // k_p = t_{(1+p)/2}(ν) [GUM G.3]. ν_eff = 0 (contributions with
            // finite degrees of freedom that cancel in u_c(y)) has no such
            // factor unless it is truncated, see `truncated_dof`.
            let k = try_student_t_quantile(0.5 * (1.0 + p), nu_k).map_err(|_| {
                UncError::Unsupported(format!(
                    "the effective degrees of freedom is {nu_k}: the t-distribution has no coverage factor for it \
                     (ν_eff > 0 is needed)"
                ))
            })?;
            (k, p)
        }
    };
    let mut dominant_rectangular = None;
    let mut k = k;
    if let CoverageSpec::DominantRectangular(p) = options.coverage {
        let largest = (0..n)
            .filter(|&i| model.inputs[i].distribution.kind() == "rectangular" && ui_y[i] != 0.0)
            .max_by(|&a, &b| ui_y[a].abs().total_cmp(&ui_y[b].abs()));
        if let Some(i) = largest {
            let ur = ui_y[i].abs();
            let ratio = (combined_var - ur * ur).max(0.0).sqrt() / ur;
            k = crate::special::rectangular_normal_coverage_factor(p, ratio);
            dominant_rectangular = Some((model.inputs[i].name.clone(), ratio));
        }
    }
    let expanded = k * uc;

    let budget = (0..n)
        .map(|i| BudgetRow {
            name: model.inputs[i].name.clone(),
            estimate: x[i],
            standard_uncertainty: u[i],
            distribution: model.inputs[i].distribution.kind(),
            dof: nu[i],
            sensitivity: c[i],
            contribution: ui_y[i],
            variance_share: if combined_var > 0.0 { ui_y[i].powi(2) / combined_var } else { 0.0 },
        })
        .collect();

    Ok(GumResult {
        estimate,
        second_order_estimate_term: second_order_term,
        combined_standard_uncertainty: uc,
        first_order_uncertainty: first_order_combined.max(0.0).sqrt(),
        correlation_variance: correlation_var,
        higher_order_variance: higher_order_var,
        effective_dof: nu_eff,
        coverage_factor: k,
        coverage_probability: p,
        expanded_uncertainty: expanded,
        interval: (estimate - expanded, estimate + expanded),
        budget,
        warnings,
        dominant_rectangular,
    })
}

fn u_nonzero(q: &crate::model::InputQuantity) -> bool {
    q.gum_standard_uncertainty() > 0.0
}

/// Sensitivity-coefficient programs, exposed for reports that show the
/// partial derivatives symbolically.
pub fn sensitivity_expressions(model: &Model) -> Vec<String> {
    let names = model.input_names();
    (0..model.n_inputs()).map(|i| model.expr.diff(i).to_string_with(&names)).collect()
}

/// Compiled sensitivity coefficients (useful for repeated evaluation).
pub fn sensitivity_programs(model: &Model) -> Vec<Program> {
    (0..model.n_inputs()).map(|i| model.expr.diff(i).compile()).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn exact_sum_keeps_what_cancellation_leaves() {
        // The variance of X1 − X2 + X3 with r(X1, X2) = 1 and u(X3) = 10⁻⁹.
        assert_eq!(exact_sum(&[1.0, 1.0, 1e-18, -2.0]), 1e-18);
        assert_eq!([1.0, 1.0, 1e-18, -2.0].iter().sum::<f64>(), 0.0);
        assert_eq!(exact_sum(&[1e16, 1.0, -1e16]), 1.0);
        assert_eq!(exact_sum(&[1e308, 1.0, -1e308, 1e-300]), 1.0);
        // A partial sum that overflows: the infinity it overflows to, not the NaN of ∞ − ∞.
        assert_eq!(exact_sum(&[1e308, 1e308]), f64::INFINITY);
        assert_eq!(exact_sum(&[-1e308, -1e308, 1e308]), f64::NEG_INFINITY);
        assert_eq!(exact_sum(&[1e308, 1e308, -1e308]), f64::INFINITY);
        // Rounded once: ten times 0.1 is 1, not 0.9999999999999999.
        assert_eq!(exact_sum(&[0.1; 10]), 1.0);
        assert_eq!(exact_sum(&[]), 0.0);
        assert_eq!(exact_sum(&[2.5]), 2.5);
        // Values that are not finite are summed in order, as before.
        assert_eq!(exact_sum(&[1.0, f64::INFINITY]), f64::INFINITY);
        assert!(exact_sum(&[f64::INFINITY, f64::NEG_INFINITY]).is_nan());
        assert!(exact_sum(&[1.0, f64::NAN]).is_nan());
    }

    #[test]
    fn effective_degrees_of_freedom_are_truncated_not_rounded_away() {
        // Within the rounding error of the formula of an integer: that integer.
        assert_eq!(truncated_dof(1.9999999999999993), 2.0);
        assert_eq!(truncated_dof(6.999999999999999), 7.0);
        assert_eq!(truncated_dof(35.99999999999999), 36.0);
        assert_eq!(truncated_dof(2.0000000000000004), 2.0);
        // Really below an integer: truncated [GUM G.4.1 note 1].
        assert_eq!(truncated_dof(1.98), 1.0);
        assert_eq!(truncated_dof(1.999999), 1.0);
        assert_eq!(truncated_dof(2.5), 2.0);
        assert_eq!(truncated_dof(99.99), 99.0);
        // Below 1 there is no lower integer; zero and NaN belong to u_c = 0.
        assert_eq!(truncated_dof(0.5), 0.5);
        assert_eq!(truncated_dof(0.999), 0.999);
        assert_eq!(truncated_dof(0.0), 1.0);
        assert_eq!(truncated_dof(f64::NAN), 1.0);
        assert_eq!(truncated_dof(f64::INFINITY), f64::INFINITY);
    }

    #[test]
    fn probe_directions_follow_the_correlations() {
        let matrix = |r: f64| vec![vec![1.0, r], vec![r, 1.0]];
        // Independent inputs: each alone, then the pair with equal and with opposite signs.
        assert_eq!(
            probe_directions(&[0, 1], &matrix(0.0)),
            vec![
                (vec![(0, 1.0)], vec![0]),
                (vec![(1, 1.0)], vec![1]),
                (vec![(0, 1.0), (1, 1.0)], vec![0, 1]),
                (vec![(0, 1.0), (1, -1.0)], vec![0, 1]),
            ]
        );
        // r = 1: the two move together, and the direction against the correlation does not exist.
        let root2 = 2.0_f64.sqrt();
        assert_eq!(
            probe_directions(&[0, 1], &matrix(1.0)),
            vec![
                (vec![(0, 1.0), (1, 1.0)], vec![0, 1]),
                (vec![(0, 1.0), (1, 1.0)], vec![0, 1]),
                (vec![(0, root2), (1, root2)], vec![0, 1]),
            ]
        );
        // r = −1: they move against each other.
        let d = probe_directions(&[0, 1], &matrix(-1.0));
        assert_eq!(d.len(), 3);
        assert_eq!(d[0].0, vec![(0, 1.0), (1, -1.0)]);
        assert_eq!(d[2].0, vec![(0, root2), (1, -root2)]);
        // r = 0.6: the other input follows with r, and every direction keeps its Mahalanobis length
        // (1 for one input, √2 for a pair): δᵀ R⁻¹ δ with R⁻¹ = [[1, −r], [−r, 1]]/(1 − r²).
        let r = 0.6;
        let d = probe_directions(&[0, 1], &matrix(r));
        assert_eq!(d[0].0, vec![(0, 1.0), (1, 0.6)]);
        assert_eq!(d[1].0, vec![(0, 0.6), (1, 1.0)]);
        for (members, want) in d.iter().map(|m| &m.0).zip([1.0, 1.0, 2.0, 2.0]) {
            let (a, b) = (members[0].1, members[1].1);
            let length2 = (a * a - 2.0 * r * a * b + b * b) / (1.0 - r * r);
            assert!((length2 - want).abs() < 1e-12, "{members:?}: {length2}");
        }
        // Three independent inputs: the singles, the pairs, all together and fifteen further sign patterns.
        let identity: Vec<Vec<f64>> = (0..3).map(|i| (0..3).map(|j| f64::from(u8::from(i == j))).collect()).collect();
        let d = probe_directions(&[0, 1, 2], &identity);
        assert_eq!(d.len(), 3 + 6 + 16);
        assert_eq!(d[9], (vec![(0, 1.0), (1, 1.0), (2, 1.0)], vec![]));
        assert!(d.iter().all(|(members, _)| members.iter().all(|m| m.1.abs() == 1.0)));
    }

    #[test]
    fn third_and_fourth_order_terms_are_measured_without_derivatives() {
        let independent =
            |n: usize| (0..n).map(|i| (0..n).map(|j| f64::from(u8::from(i == j))).collect()).collect::<Vec<Vec<f64>>>();
        let term = |f: &dyn Fn(&[f64]) -> f64, x: &[f64], u: &[f64]| {
            beyond_second_order(f, &|_| 0.0, x, u, &independent(x.len()), f(x))
        };
        // x1²·x2 at the origin: along (1, 1) the model is t³.
        let (inputs, size) = term(&|x| x[0] * x[0] * x[1], &[0.0, 0.0], &[1.0, 1.0]).unwrap();
        assert_eq!(inputs, [0, 1]);
        assert!((size - 1.0).abs() < 1e-12, "{size}");
        // x1²·x2²: along (1, 1) the model is t⁴.
        let (inputs, size) = term(&|x| x[0] * x[0] * x[1] * x[1], &[0.0, 0.0], &[2.0, 0.5]).unwrap();
        assert_eq!(inputs, [0, 1]);
        assert!((size - 1.0).abs() < 1e-12, "{size}");
        // One input: x³ and x⁴ with u = 0.1.
        let (inputs, size) = term(&|x| x[0].powi(3), &[0.0], &[0.1]).unwrap();
        assert_eq!(inputs, [0]);
        assert!((size - 1e-3).abs() < 1e-15, "{size}");
        let (_, size) = term(&|x| x[0].powi(4), &[0.0], &[0.1]).unwrap();
        assert!((size - 1e-4).abs() < 1e-16, "{size}");
        // Three inputs that only act together: x1·x2·x3 is found by the pattern of all inputs.
        let (inputs, size) = term(&|x| x[0] * x[1] * x[2], &[0.0; 3], &[1.0; 3]).unwrap();
        assert!(inputs.is_empty(), "{inputs:?}");
        assert!((size - 1.0).abs() < 1e-12, "{size}");
        // Models of the first and second order have no such term, whatever their size.
        for f in [
            &(|x: &[f64]| 3.0 * x[0] - 2.0 * x[1] + 7.0) as &dyn Fn(&[f64]) -> f64,
            &|x: &[f64]| x[0] * x[1],
            &|x: &[f64]| x[0] * x[0] + x[1] * x[1] - x[0] * x[1],
            &|x: &[f64]| 1e30 * x[0] - 1e30 * x[1],
            &|x: &[f64]| 1e-30 * x[0] * x[1] + 1e-30,
        ] {
            for x in [[0.0, 0.0], [3.0, -5.0], [1e8, 1e-8]] {
                let found = term(f, &x, &[1.0, 0.3]);
                let scale = [f(&x), f(&[x[0] + 1.0, x[1] + 0.3]), f(&[x[0] - 1.0, x[1] - 0.3])]
                    .iter()
                    .fold(0.0_f64, |a, v| a.max(v.abs()));
                assert!(found.as_ref().map_or(true, |t| t.1 <= 1e-10 * scale), "{found:?} at {x:?}");
            }
        }
        // An input without uncertainty is not varied, and a model that is not defined along a direction is skipped.
        assert!(term(&|x| x[0].powi(3), &[0.0], &[0.0]).is_none());
        assert!(term(&|x| (x[0] - 0.5).ln(), &[1.0], &[1.0]).is_none());
    }
}
