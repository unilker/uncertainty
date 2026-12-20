//! The law of propagation of uncertainty with second-order terms against closed forms.
//!
//! For normally distributed inputs the variance of a polynomial model is known exactly. The second-order terms of
//! the GUM 5.1.2 note (and their extension to correlated inputs by Mana and Pennecchi, Metrologia 44 (2007) 246)
//! must reproduce every term of that variance up to the fourth order in the standard uncertainties, and the
//! second-order term of the estimate (JCGM 100:2008/Amd.1:2026, note 1 to 4.1.4) must reproduce the exact mean of a
//! quadratic model. The tests state the exact value, the order of the first term that the formula leaves out, and
//! the case in which the formula does not apply (inputs that are not normally distributed).

use uncertainty_core::gum::{self, GumOptions, GumWarning};
use uncertainty_core::{Distribution, Model};

fn normal(mean: f64, sd: f64) -> Distribution {
    Distribution::Normal { mean, sd }
}

fn second_order(model: &Model) -> gum::GumResult {
    gum::evaluate(model, &GumOptions { higher_order: true, ..Default::default() }).unwrap()
}

fn first_order(model: &Model) -> gum::GumResult {
    gum::evaluate(model, &GumOptions::default()).unwrap()
}

fn close(actual: f64, expected: f64, rel: f64, what: &str) {
    assert!((actual - expected).abs() <= rel * expected.abs().max(1e-300), "{what}: got {actual}, expected {expected}");
}

/// Y = X₁X₂, independent: Var = μ₁²σ₂² + μ₂²σ₁² + σ₁²σ₂², E = μ₁μ₂. Exact with the second-order terms.
#[test]
fn product_of_independent_normals() {
    let (m1, s1, m2, s2) = (1.0, 0.1, 2.0, 0.3);
    let model =
        Model::builder().quantity("X1", normal(m1, s1)).quantity("X2", normal(m2, s2)).output("Y", "X1 * X2").build();
    let model = model.unwrap();
    let exact = (m1 * m1 * s2 * s2 + m2 * m2 * s1 * s1 + s1 * s1 * s2 * s2).sqrt();
    let g = second_order(&model);
    close(g.combined_standard_uncertainty, exact, 1e-14, "u, second order");
    close(g.estimate, m1 * m2, 1e-14, "y");
    let f = first_order(&model);
    close(f.combined_standard_uncertainty, (m1 * m1 * s2 * s2 + m2 * m2 * s1 * s1).sqrt(), 1e-14, "u, first order");
    assert!(g.warnings.is_empty(), "{:?}", g.warnings);
}

/// Y = X₁X₂ with correlation ρ: Var = μ₁²σ₂² + μ₂²σ₁² + 2μ₁μ₂ρσ₁σ₂ + (1 + ρ²)σ₁²σ₂², E = μ₁μ₂ + ρσ₁σ₂.
#[test]
fn product_of_correlated_normals() {
    let (m1, s1, m2, s2, rho) = (1.0, 0.1, 2.0, 0.3, -0.7);
    let model = Model::builder()
        .quantity("X1", normal(m1, s1))
        .quantity("X2", normal(m2, s2))
        .correlation("X1", "X2", rho)
        .output("Y", "X1 * X2")
        .build()
        .unwrap();
    let var =
        m1 * m1 * s2 * s2 + m2 * m2 * s1 * s1 + 2.0 * m1 * m2 * rho * s1 * s2 + (1.0 + rho * rho) * s1 * s1 * s2 * s2;
    let g = second_order(&model);
    close(g.combined_standard_uncertainty, var.sqrt(), 1e-13, "u");
    close(g.estimate, m1 * m2 + rho * s1 * s2, 1e-14, "y");
    close(g.second_order_estimate_term, rho * s1 * s2, 1e-13, "second-order term of y");
}

/// Y = X²: Var = 4μ²σ² + 2σ⁴, E = μ² + σ². Exact with the second-order terms.
#[test]
fn square_of_a_normal() {
    let (m, s) = (3.0, 0.5);
    let model = Model::builder().quantity("X", normal(m, s)).output("Y", "X^2").build().unwrap();
    let g = second_order(&model);
    close(g.combined_standard_uncertainty, (4.0 * m * m * s * s + 2.0 * s.powi(4)).sqrt(), 1e-14, "u");
    close(g.estimate, m * m + s * s, 1e-14, "y");
}

/// Y = X₁² + X₂² at zero estimates: every sensitivity coefficient is zero. The first-order evaluation gives u = 0
/// and must say so; with the second-order terms, u = √(2 tr Σ²) and y = tr Σ, also for correlated inputs.
#[test]
fn sum_of_squares_at_zero() {
    for rho in [0.0, 0.9] {
        let mut b = Model::builder().quantity("X1", normal(0.0, 1.0)).quantity("X2", normal(0.0, 1.0));
        if rho != 0.0 {
            b = b.correlation("X1", "X2", rho);
        }
        let model = b.output("Y", "X1^2 + X2^2").build().unwrap();
        let f = first_order(&model);
        assert_eq!(f.combined_standard_uncertainty, 0.0);
        assert!(
            f.warnings
                .iter()
                .any(|w| matches!(w, GumWarning::ZeroSensitivity { missing_share, .. } if *missing_share > 0.99)),
            "{:?}",
            f.warnings
        );
        let g = second_order(&model);
        close(g.combined_standard_uncertainty, (2.0 * (2.0 + 2.0 * rho * rho)).sqrt(), 1e-14, "u");
        close(g.estimate, 2.0, 1e-14, "y");
    }
}

/// The same model: no input has a first-order contribution, so the Welch–Satterthwaite formula has no component.
/// The effective degrees of freedom is then infinite (not zero), the coverage factor is that of the normal
/// distribution for either rounding of ν_eff, and the evaluation with the second-order terms says that u_c(y)
/// comes from these terms alone.
#[test]
fn sum_of_squares_at_zero_has_infinite_degrees_of_freedom() {
    use uncertainty_core::gum::DofRounding;
    for rho in [0.0, 0.9] {
        let mut b = Model::builder().quantity("X1", normal(0.0, 1.0)).quantity("X2", normal(0.0, 1.0));
        if rho != 0.0 {
            b = b.correlation("X1", "X2", rho);
        }
        let model = b.output("Y", "X1^2 + X2^2").build().unwrap();
        for higher_order in [false, true] {
            for dof_rounding in [DofRounding::Truncate, DofRounding::Exact] {
                let g =
                    gum::evaluate(&model, &GumOptions { higher_order, dof_rounding, ..Default::default() }).unwrap();
                let what = format!("ρ = {rho}, higher order {higher_order}, {dof_rounding:?}");
                assert!(g.effective_dof == f64::INFINITY, "{what}: ν_eff = {}", g.effective_dof);
                close(g.coverage_factor, 1.959963984540054, 1e-12, &what);
                close(g.expanded_uncertainty, 1.959963984540054 * g.combined_standard_uncertainty, 1e-12, &what);
                assert_eq!(g.warnings.len(), 1, "{what}: {:?}", g.warnings);
                let text = g.warnings[0].to_string();
                assert!(text.contains("X1, X2"), "{what}: {text}");
                assert_eq!(text.contains("higher-order terms alone"), higher_order, "{what}: {text}");
            }
        }
    }
}

/// Y = X³: Var = 9μ⁴σ² + 36μ²σ⁴ + 15σ⁶, E = μ³ + 3μσ². The second-order terms give the first two terms of the
/// variance exactly; the term of sixth order is left out.
#[test]
fn cube_of_a_normal() {
    let (m, s) = (2.0_f64, 0.2_f64);
    let model = Model::builder().quantity("X", normal(m, s)).output("Y", "X^3").build().unwrap();
    let g = second_order(&model);
    let through_fourth_order = 9.0 * m.powi(4) * s * s + 36.0 * m * m * s.powi(4);
    close(g.combined_standard_uncertainty, through_fourth_order.sqrt(), 1e-14, "u");
    close(g.estimate, m.powi(3) + 3.0 * m * s * s, 1e-14, "y");
    let exact = through_fourth_order + 15.0 * s.powi(6);
    let missing = 1.0 - g.combined_standard_uncertainty.powi(2) / exact;
    assert!(missing > 0.0 && missing < 2e-4, "share of the variance left out: {missing}");
}

/// Y = exp(X): Var = e^{2μ}(e^{2σ²} − e^{σ²}) = e^{2μ}(σ² + 3σ⁴/2 + 7σ⁶/6 + …). The second-order terms give
/// e^{2μ}(σ² + 3σ⁴/2); the estimate e^{μ}(1 + σ²/2) is the expansion of the mean e^{μ + σ²/2} to the same order.
#[test]
fn exponential_of_a_normal() {
    let (m, s) = (0.0_f64, 0.5_f64);
    let model = Model::builder().quantity("X", normal(m, s)).output("Y", "exp(X)").build().unwrap();
    let g = second_order(&model);
    let s2 = s * s;
    close(g.combined_standard_uncertainty, ((2.0 * m).exp() * (s2 + 1.5 * s2 * s2)).sqrt(), 1e-14, "u");
    close(g.estimate, m.exp() * (1.0 + 0.5 * s2), 1e-14, "y");
    let exact_sd = ((2.0 * m).exp() * ((2.0 * s2).exp() - s2.exp())).sqrt();
    let f = first_order(&model);
    // σ = 0.5: the first-order value is 17 % low, the second-order value 2.9 % low.
    close(f.combined_standard_uncertainty / exact_sd, 0.828, 1e-3, "first order / exact");
    close(g.combined_standard_uncertainty / exact_sd, 0.971, 1e-3, "second order / exact");
}

/// The second-order terms are derived for normal inputs. For Y = X² with a rectangular X of the same mean and
/// standard deviation, the exact variance is 4μ²σ² + 0.8σ⁴ (the fourth central moment is 1.8σ⁴, not 3σ⁴), whereas
/// the formula gives 4μ²σ² + 2σ⁴. The program must warn; the Monte Carlo method gives the exact value
/// (tests/analytical_mcm.rs).
#[test]
fn second_order_terms_with_a_rectangular_input_warn() {
    let (m, s) = (0.0, 1.0);
    let a = 3f64.sqrt() * s;
    let model = Model::builder()
        .quantity("X", Distribution::Rectangular { lower: m - a, upper: m + a })
        .output("Y", "X^2")
        .build()
        .unwrap();
    let g = second_order(&model);
    assert!(g.warnings.contains(&GumWarning::HigherOrderNonGaussian), "{:?}", g.warnings);
    close(g.combined_standard_uncertainty, 2f64.sqrt(), 1e-14, "u by the formula for normal inputs");
    let exact = 0.8f64.sqrt();
    assert!(g.combined_standard_uncertainty > 1.5 * exact);
}
