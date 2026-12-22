//! Behaviour outside the worked examples: inputs that are invalid, models
//! that are not defined where they are evaluated, degenerate data and results
//! that cannot be represented. Each case must end in one of three ways: an
//! error that names the cause, a result with a warning, or the correct
//! result. A silent wrong number is the failure these tests guard against.

use serde_json::{json, Value};
use std::path::Path;
use uncertainty_project::{parse, report, results_json, run, Lang, Overrides};

fn normal(mean: f64, sd: f64) -> Value {
    json!({"type": "normal", "mean": mean, "sd": sd})
}

fn t(dof: f64) -> Value {
    json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": dof})
}

/// A project with one output quantity, GUM and Monte Carlo: 200 000 trials, with which the endpoints of the
/// probabilistically symmetric interval are determined well enough to compare the two methods to one
/// significant digit of the standard uncertainty (JCGM 101:2008, 8.1.3 and 8.2).
fn project(expression: &str, inputs: &[(&str, Value)], correlations: &[(&str, &str, f64)]) -> Value {
    json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "model": {
            "output": {"name": "Y", "expression": expression},
            "inputs": inputs.iter().map(|(n, d)| json!({"name": n, "distribution": d})).collect::<Vec<_>>(),
            "correlations": correlations.iter().map(|(a, b, r)| json!({"a": a, "b": b, "r": r})).collect::<Vec<_>>(),
        },
        "analysis": {"gum": {}, "mcm": {"trials": 200000, "seed": 1, "interval": "symmetric", "validation_ndig": 1}},
    })
}

/// Results in the machine-readable form, or the text of the error.
fn evaluate(p: &Value) -> Result<Value, String> {
    let p = parse(&p.to_string()).map_err(|e| e.to_string())?;
    let e = run(&p, &Overrides::default()).map_err(|e| e.to_string())?;
    Ok(results_json(&p, &e))
}

fn error(p: &Value) -> String {
    match evaluate(p) {
        Err(e) => e,
        Ok(r) => panic!(
            "an error was expected, got u = {} (GUM), {} (MC)",
            r["gum"]["standard_uncertainty"], r["mcm"]["standard_uncertainty"]
        ),
    }
}

fn codes(r: &Value, method: &str) -> Vec<String> {
    r[method]["warnings"].as_array().unwrap().iter().map(|w| w["code"].as_str().unwrap().to_string()).collect()
}

fn f(v: &Value) -> f64 {
    v.as_f64().unwrap_or_else(|| panic!("not a number: {v}"))
}

fn without_mcm(mut p: Value) -> Value {
    p["analysis"]["mcm"] = Value::Null;
    p
}

// ---------------------------------------------------------------------------
// Models that are not defined where they are evaluated
// ---------------------------------------------------------------------------

#[test]
fn model_not_defined_at_the_estimates_is_an_error() {
    let e = error(&project("X1/X2", &[("X1", normal(1.0, 0.1)), ("X2", normal(0.0, 0.1))], &[]));
    assert!(e.contains("model not defined"), "{e}");
    let e = error(&project("ln(X1)", &[("X1", normal(-1.0, 0.1))], &[]));
    assert!(e.contains("model not defined"), "{e}");
}

#[test]
fn model_not_defined_over_the_support_is_an_error_in_monte_carlo_only() {
    let p = project("sqrt(X1)", &[("X1", normal(0.1, 0.1))], &[]);
    // About 16 % of the draws are negative: the Monte Carlo evaluation
    // refuses and reports how many trials failed.
    let e = error(&p);
    assert!(e.contains("Monte Carlo trials gave a non-finite model value"), "{e}");
    assert!(e.contains("of 200000"), "{e}");
    // The law of propagation only needs the model at the estimates.
    let r = evaluate(&without_mcm(p)).unwrap();
    assert!((f(&r["gum"]["estimate"]) - 0.1_f64.sqrt()).abs() < 1e-12);
}

#[test]
fn output_without_finite_variance_is_flagged() {
    // 1/X with a denominator whose distribution includes zero: the output
    // quantity has neither a mean nor a variance. Every draw is finite, so
    // the evaluation runs; both methods must say that their number is not to
    // be trusted.
    let r = evaluate(&project("1/X1", &[("X1", normal(0.3, 0.1))], &[])).unwrap();
    assert_eq!(codes(&r, "mcm"), ["imprecise_standard_uncertainty"]);
    assert!(f(&r["mcm"]["excess_kurtosis"]) > 1e3);
    assert!(codes(&r, "gum").contains(&"nonlinear_estimate".to_string()));
    // The coverage interval is still determined by the quantiles: it
    // contains 1/0.3 and is finite.
    let (lo, hi) = (f(&r["mcm"]["symmetric_interval"][0]), f(&r["mcm"]["symmetric_interval"][1]));
    assert!(lo < 1.0 / 0.3 && 1.0 / 0.3 < hi && hi.is_finite());
}

// ---------------------------------------------------------------------------
// Heavy-tailed inputs
// ---------------------------------------------------------------------------

#[test]
fn t_inputs_without_finite_variance_are_flagged() {
    for dof in [1.0, 2.0] {
        let r = evaluate(&project("X1", &[("X1", t(dof))], &[])).unwrap();
        let c = codes(&r, "mcm");
        // That the variance does not exist is the warning; one that asks for more trials to determine the
        // standard uncertainty would contradict it.
        assert_eq!(c, ["infinite_variance_input"], "ν = {dof}");
        // The GUM convention takes the scale as standard uncertainty.
        assert_eq!(f(&r["gum"]["standard_uncertainty"]), 1.0);
        // The 95 % interval is that of the t-distribution whatever ν.
        let exact = if dof == 1.0 { 12.7062047362 } else { 4.30265272975 };
        let hi = f(&r["mcm"]["symmetric_interval"][1]);
        assert!((hi / exact - 1.0).abs() < 0.03, "ν = {dof}: {hi} against {exact}");
    }
}

#[test]
fn t_inputs_without_finite_fourth_moment_are_flagged() {
    for dof in [2.5, 3.0, 3.9] {
        let r = evaluate(&project("X1", &[("X1", t(dof))], &[])).unwrap();
        assert!(codes(&r, "mcm").contains(&"slow_convergence_input".to_string()), "ν = {dof}");
    }
    // ν = 4 is the boundary (logarithmic factor only); larger ν converge at
    // the usual rate: no warning from the input.
    for dof in [4.0, 5.0, 30.0] {
        let r = evaluate(&project("X1", &[("X1", t(dof))], &[])).unwrap();
        assert!(!codes(&r, "mcm").contains(&"slow_convergence_input".to_string()), "ν = {dof}");
        let exact = (dof / (dof - 2.0)).sqrt();
        assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.03, "ν = {dof}");
    }
}

#[test]
fn type_a_with_three_observations_is_flagged_in_monte_carlo() {
    // n = 3 gives ν = 2: the case of two worked examples of EA-4/02.
    let p = project("X1", &[("X1", json!({"type": "type_a", "observations": [1.0, 1.2, 0.9]}))], &[]);
    let r = evaluate(&p).unwrap();
    assert!(codes(&r, "mcm").contains(&"infinite_variance_input".to_string()));
    // n = 5 gives ν = 4: no warning.
    let p = project("X1", &[("X1", json!({"type": "type_a", "observations": [1.0, 1.2, 0.9, 1.1, 1.0]}))], &[]);
    assert!(codes(&evaluate(&p).unwrap(), "mcm").is_empty());
}

#[test]
fn ordinary_evaluations_raise_no_monte_carlo_warning() {
    let rect = json!({"type": "rectangular", "lower": -1.0, "upper": 1.0});
    let expo = json!({"type": "exponential", "mean": 1.0});
    for p in [
        project("X1 + X2", &[("X1", normal(0.0, 1.0)), ("X2", rect)], &[]),
        project("X1 * X2", &[("X1", normal(1.0, 0.3)), ("X2", normal(1.0, 0.3))], &[]),
        project("exp(X1)", &[("X1", normal(0.0, 0.5))], &[]),
        project("X1", &[("X1", expo)], &[]),
    ] {
        let r = evaluate(&p).unwrap();
        assert!(codes(&r, "mcm").is_empty());
        assert!(!codes(&r, "gum").contains(&"unseen_dependence".to_string()));
    }
}

#[test]
fn monte_carlo_warnings_appear_in_both_report_languages() {
    let p = parse(&project("X1", &[("X1", t(2.0))], &[]).to_string()).unwrap();
    let e = run(&p, &Overrides::default()).unwrap();
    let en = report::markdown(&p, &e, Lang::En, None);
    let tr = report::markdown(&p, &e, Lang::Tr, None);
    assert!(en.contains("## Warnings") && en.contains("no finite variance"), "{en}");
    assert!(tr.contains("## Uyarılar") && tr.contains("sonlu varyansı yoktur"), "{tr}");
    assert_eq!(report::mcm_warning_texts(&e, Lang::Tr).len(), 1);
}

#[test]
fn joint_t_distribution_of_few_indications_is_flagged() {
    // n simultaneous indications of N = 2 quantities: joint t-distribution
    // with ν = n − N degrees of freedom (JCGM 102 5.3.2).
    let rows = [[1.0, 2.0], [1.1, 2.3], [0.9, 2.1], [1.2, 1.9], [1.0, 2.2], [1.1, 2.0]];
    let p = |n: usize, covariance: &str| {
        json!({
            "format": "uncertainty-calculations/project",
            "version": 1,
            "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
            "multivariate": {
                "outputs": [{"name": "S", "expression": "A + B"}, {"name": "D", "expression": "A - B"}],
                "indications": [{"inputs": ["A", "B"], "values": rows[..n], "covariance": covariance}],
            },
            "analysis": {"gum": {}, "mcm": {"trials": 200000, "seed": 1}},
        })
    };
    let warnings = |p: &Value| evaluate(p).unwrap()["multivariate"]["mcm"]["warnings"].as_array().unwrap().clone();
    // ν = 2: the covariance matrix of the t-distribution does not exist. It
    // is refused as the input covariance, and flagged when the covariance of
    // the mean is used for the law of propagation.
    let e = error(&p(4, "t"));
    assert!(e.contains("covariance matrix only for ν = n − N > 2"), "{e}");
    let w = warnings(&p(4, "mean"));
    assert_eq!(w.len(), 1, "{w:?}");
    assert_eq!(w[0]["code"], "infinite_variance_input");
    assert!(w[0]["message"].as_str().unwrap().starts_with("A, B: t-distribution with 2 degrees of freedom"));
    // ν = 3 (the case of JCGM 102 9.4): slow convergence.
    let w = warnings(&p(5, "t"));
    assert_eq!(w.len(), 1, "{w:?}");
    assert_eq!(w[0]["code"], "slow_convergence_input");
    // ν = 4: no warning.
    assert!(warnings(&p(6, "t")).is_empty());
}

// ---------------------------------------------------------------------------
// Correlations
// ---------------------------------------------------------------------------

#[test]
fn invalid_correlations_are_errors() {
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let e = error(&project("X1 + X2 + X3", &three, &[("X1", "X2", 0.9), ("X1", "X3", 0.9), ("X2", "X3", -0.9)]));
    assert!(e.contains("not positive definite"), "{e}");
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let e = error(&project("X1 + X2", &two, &[("X1", "X2", 1.2)]));
    assert!(e.contains("must lie in [−1, 1]"), "{e}");
    let e = error(&project("X1 + X2", &two, &[("X1", "Z", 0.5)]));
    assert!(e.contains("Z"), "{e}");
}

/// The law of propagation uses the correlation matrix as it is given; a matrix that no joint distribution can
/// have is refused there as it is in the Monte Carlo method.
#[test]
fn invalid_correlation_matrix_is_an_error_without_monte_carlo() {
    let r = [("X1", "X2", 0.9), ("X1", "X3", 0.9), ("X2", "X3", -0.9)];
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let with_mcm = error(&project("X1 + X2 + X3", &three, &r));
    let e = error(&without_mcm(project("X1 + X2 + X3", &three, &r)));
    assert!(e.contains("invalid correlation") && e.contains("not positive definite"), "{e}");
    assert_eq!(e, with_mcm);
    // Inputs that are not normal have no joint distribution to sample from, but the matrix is checked all the same.
    let rect = json!({"type": "rectangular", "lower": -1.0, "upper": 1.0});
    let mixed = [("X1", rect), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let e = error(&without_mcm(project("X1 + X2 + X3", &mixed, &r)));
    assert!(e.contains("invalid correlation") && e.contains("not positive definite"), "{e}");
}

/// The same for a model with several output quantities (JCGM 102).
#[test]
fn invalid_correlation_matrix_is_an_error_for_several_outputs_without_monte_carlo() {
    let r = [("X1", "X2", 0.9), ("X1", "X3", 0.9), ("X2", "X3", -0.9)];
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let mut p = without_mcm(project("X1 + X2 + X3", &three, &r));
    let mut model = p.as_object_mut().unwrap().remove("model").unwrap();
    model.as_object_mut().unwrap().remove("output");
    model["outputs"] = json!([{"name": "Y1", "expression": "X1 + X3"}, {"name": "Y2", "expression": "X2 + X3"}]);
    p["multivariate"] = model;
    let outcome = parse(&p.to_string())
        .map_err(|e| e.to_string())
        .and_then(|p| run(&p, &Overrides::default()).map(|_| ()).map_err(|e| e.to_string()));
    let e = outcome.expect_err("an error was expected");
    assert!(e.contains("invalid correlation") && e.contains("not positive definite"), "{e}");
}

/// A singular correlation matrix (an input fully determined by the others) is valid in every mode.
#[test]
fn singular_correlation_matrix_is_valid_without_monte_carlo() {
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let r = evaluate(&without_mcm(project("X1 - X2", &two, &[("X1", "X2", 1.0)]))).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    let r = evaluate(&without_mcm(project("X1 + X2", &two, &[("X1", "X2", -1.0)]))).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    // X2 = X1, and X3 correlated with both by 0.5: positive semi-definite with one zero eigenvalue.
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let c = [("X1", "X2", 1.0), ("X1", "X3", 0.5), ("X2", "X3", 0.5)];
    let exact = (3.0_f64 + 2.0 * (1.0 + 0.5 + 0.5)).sqrt();
    let r = evaluate(&project("X1 + X2 + X3", &three, &c)).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - exact).abs() < 1e-12);
    assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.01);
    let r = evaluate(&without_mcm(project("X1 + X2 + X3", &three, &c))).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - exact).abs() < 1e-12);
}

/// A coefficient next to 1 among three quantities. With r(X1, X2) = 1 − 10⁻¹⁴ the coefficients of X3 with X1 and
/// with X2 may differ by up to 1.2 × 10⁻⁷; the matrix with a difference of 5 × 10⁻⁸ has the determinant
/// 1.25 × 10⁻¹⁴ and is one that a joint distribution has. Both methods use it as given: 10⁷ (X2 − X1) + X3 has
/// the variance 2 from the first coefficient, 1 from X3 and 1 from the difference of the other two.
#[test]
fn a_coefficient_next_to_one_among_three_quantities_is_used_as_given() {
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let (r12, r13, r23): (f64, f64, f64) = (1.0 - 1e-14, 0.5, 0.5 + 5e-8);
    let c = [("X1", "X2", r12), ("X1", "X3", r13), ("X2", "X3", r23)];
    // The differences 1 − r12 and r23 − r13 are exact in floating-point arithmetic.
    let exact = (1e14 * 2.0 * (1.0 - r12) + 1.0 + 2e7 * (r23 - r13)).sqrt();
    assert!((exact - 2.0).abs() < 1e-3, "{exact}");
    let mut p = project("1e7 * (X2 - X1) + X3", &three, &c);
    p["analysis"]["mcm"] = json!({"trials": 200_000, "seed": 1});
    let r = evaluate(&p).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) / exact - 1.0).abs() < 1e-9, "{}", r["gum"]["standard_uncertainty"]);
    assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.02, "{}", r["mcm"]["standard_uncertainty"]);
    // Without Monte Carlo the same matrix is accepted as well, and one that no joint distribution has is not.
    let r = evaluate(&without_mcm(project("1e7 * (X2 - X1) + X3", &three, &c))).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) / exact - 1.0).abs() < 1e-9);
    let c = [("X1", "X2", r12), ("X1", "X3", r13), ("X2", "X3", 0.5 + 2e-7)];
    let e = error(&without_mcm(project("1e7 * (X2 - X1) + X3", &three, &c)));
    assert!(e.contains("invalid correlation") && e.contains("X1, X2, X3"), "{e}");
}

#[test]
fn correlated_inputs_without_a_joint_distribution_are_refused_in_monte_carlo() {
    let rect = json!({"type": "rectangular", "lower": -1.0, "upper": 1.0});
    let p = project("X1 + X2", &[("X1", rect), ("X2", normal(0.0, 1.0))], &[("X1", "X2", 0.5)]);
    let e = error(&p);
    assert!(e.contains("unsupported") && e.contains("JCGM 101 6.4.8"), "{e}");
    // The law of propagation needs the covariance only.
    let r = evaluate(&without_mcm(p)).unwrap();
    let exact = (1.0_f64 / 3.0 + 1.0 + 2.0 * 0.5 * (1.0_f64 / 3.0).sqrt()).sqrt();
    assert!((f(&r["gum"]["standard_uncertainty"]) - exact).abs() < 1e-12);
}

#[test]
fn near_singular_and_singular_correlations_give_the_exact_result() {
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let r = evaluate(&project("X1 - X2", &two, &[("X1", "X2", 0.999999)])).unwrap();
    let exact = (2.0_f64 - 2.0 * 0.999999).sqrt();
    assert!((f(&r["gum"]["standard_uncertainty"]) / exact - 1.0).abs() < 1e-9);
    assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.01);
    // A coefficient that differs from 1 in its fourteenth or fifteenth digit is sampled as given: the difference
    // has the standard uncertainty √(2(1 − r)) in the Monte Carlo method too, and not zero. The law of
    // propagation says how few digits of its own sum remain.
    for d in [1e-13, 1e-14, 2e-15] {
        let mut p = project("X1 - X2", &two, &[("X1", "X2", 1.0 - d)]);
        p["analysis"]["mcm"] = json!({"trials": 200000, "seed": 1});
        let r = evaluate(&p).unwrap();
        let exact = (2.0 * (1.0_f64 - (1.0 - d))).sqrt();
        assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.02, "d = {d:e}: {}", r["mcm"]);
        assert!((f(&r["gum"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.05, "d = {d:e}: {}", r["gum"]);
        assert!(codes(&r, "gum").contains(&"cancellation".to_string()), "d = {d:e}");
        assert!(codes(&r, "mcm").is_empty());
    }
    // r = 1: the difference is exactly zero in both methods, and this zero
    // is not mistaken for an underflow.
    let r = evaluate(&project("X1 - X2", &two, &[("X1", "X2", 1.0)])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert_eq!(f(&r["mcm"]["standard_uncertainty"]), 0.0);
    let r = evaluate(&project("X1 + X2", &two, &[("X1", "X2", -1.0)])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert!(f(&r["mcm"]["standard_uncertainty"]) < 1e-15);
}

// ---------------------------------------------------------------------------
// Invalid input data
// ---------------------------------------------------------------------------

#[test]
fn invalid_distributions_are_errors() {
    let cases: [(Value, &str); 9] = [
        (normal(0.0, -1.0), "sd ≥ 0"),
        (json!({"type": "rectangular", "lower": 1.0, "upper": -1.0}), "lower ≤ upper"),
        (json!({"type": "triangular", "lower": 1.0, "upper": -1.0}), "lower ≤ upper"),
        (json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": 0.0}), "X1"),
        (json!({"type": "t", "mean": 0.0, "scale": -1.0, "dof": 5.0}), "X1"),
        (json!({"type": "type_a", "observations": [1.0]}), "at least two indications"),
        (json!({"type": "type_a", "observations": []}), "at least two indications"),
        (json!({"type": "exponential", "mean": -1.0}), "X1"),
        (json!({"type": "gamma", "shape": 0.0, "scale": 1.0}), "X1"),
    ];
    for (d, needle) in cases {
        let e = error(&project("X1", &[("X1", d.clone())], &[]));
        assert!(e.contains(needle), "{d}: {e}");
    }
}

/// A beta distribution given by its mean and standard deviation: a negative standard deviation is the same
/// error as for a normal distribution, not a distribution fitted to its square.
#[test]
fn beta_with_a_negative_standard_deviation_is_an_error() {
    let reference = error(&project("X1", &[("X1", normal(0.5, -0.1))], &[]));
    assert!(reference.starts_with("invalid distribution: X1: normal"), "{reference}");
    let e = error(&project("X1", &[("X1", json!({"type": "beta", "mean": 0.5, "sd": -0.1}))], &[]));
    assert!(e.starts_with("invalid distribution: X1: beta") && e.contains("sd > 0"), "{e}");
}

#[test]
fn beta_with_a_negative_standard_deviation_between_other_limits_is_an_error() {
    let d = json!({"type": "beta", "mean": 5.0, "sd": -1.0, "lower": 0.0, "upper": 10.0});
    let e = error(&project("X1", &[("X1", d)], &[]));
    assert!(e.starts_with("invalid distribution: X1: beta") && e.contains("sd > 0"), "{e}");
}

/// A standard deviation of zero is the same error; the positive value is accepted as before.
#[test]
fn beta_with_a_standard_deviation_of_zero_is_an_error() {
    let e = error(&project("X1", &[("X1", json!({"type": "beta", "mean": 0.5, "sd": 0.0}))], &[]));
    assert!(e.starts_with("invalid distribution: X1: beta") && e.contains("sd > 0"), "{e}");
    let r = evaluate(&project("X1", &[("X1", json!({"type": "beta", "mean": 0.5, "sd": 0.1}))], &[])).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 0.1).abs() < 1e-15);
}

#[test]
fn malformed_projects_are_errors() {
    let x = [("X1", normal(0.0, 1.0))];
    assert!(error(&project("X1 + Z", &x, &[])).contains("unknown quantity 'Z'"));
    assert!(error(&project("X1 + * 2", &x, &[])).contains("parse error"));
    assert!(error(&project("X1 +", &x, &[])).contains("parse error"));
    assert!(error(&project("", &x, &[])).contains("parse error"));
    let twice = [("X1", normal(0.0, 1.0)), ("X1", normal(0.0, 1.0))];
    assert!(error(&project("X1", &twice, &[])).contains("X1"));
    assert!(parse("{").is_err());
    assert!(parse(r#"{"format": "something else", "version": 1}"#).is_err());
    // Not-a-number cannot be written in JSON; a text in place of a number is
    // rejected when the file is read.
    let bad = project("X1", &[("X1", json!({"type": "normal", "mean": "NaN", "sd": 1.0}))], &[]);
    assert!(parse(&bad.to_string()).is_err());
}

#[test]
fn too_few_trials_for_the_coverage_probability_is_an_error() {
    let mut p = project("X1", &[("X1", normal(0.0, 1.0))], &[]);
    p["analysis"]["mcm"]["trials"] = json!(10);
    let e = error(&p);
    assert!(e.contains("too small"), "{e}");
}

// ---------------------------------------------------------------------------
// Degenerate but valid data
// ---------------------------------------------------------------------------

#[test]
fn zero_uncertainty_is_reported_as_zero() {
    let r = evaluate(&project("X1 * 2", &[("X1", json!({"type": "constant", "value": 3.0}))], &[])).unwrap();
    assert_eq!((f(&r["gum"]["estimate"]), f(&r["gum"]["standard_uncertainty"])), (6.0, 0.0));
    assert_eq!((f(&r["mcm"]["estimate"]), f(&r["mcm"]["standard_uncertainty"])), (6.0, 0.0));
    let same = json!({"type": "type_a", "observations": [1.0, 1.0, 1.0, 1.0, 1.0]});
    let r = evaluate(&project("X1", &[("X1", same)], &[])).unwrap();
    assert_eq!((f(&r["gum"]["estimate"]), f(&r["gum"]["standard_uncertainty"])), (1.0, 0.0));
    assert_eq!((f(&r["mcm"]["estimate"]), f(&r["mcm"]["standard_uncertainty"])), (1.0, 0.0));
}

#[test]
fn zero_sensitivity_is_flagged_by_the_law_of_propagation() {
    // Y = X² at x = 0: the first-order uncertainty is zero although Y varies.
    let r = evaluate(&project("X1^2", &[("X1", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert!(codes(&r, "gum").contains(&"zero_sensitivity".to_string()));
    assert!((f(&r["mcm"]["standard_uncertainty"]) / 2.0_f64.sqrt() - 1.0).abs() < 0.02);
}

#[test]
fn dependence_that_the_derivatives_do_not_see_is_flagged() {
    // The warning of the law of propagation, and that of the comparison with the Monte Carlo method, which
    // does not validate a standard uncertainty of zero.
    let flagged = ["unseen_dependence".to_string(), "not_validated".to_string()];
    // A kink at the estimate: |X| at 0. The true standard deviation is
    // √(1 − 2/π); the law of propagation gives zero.
    let r = evaluate(&project("abs(X1)", &[("X1", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert_eq!(codes(&r, "gum"), flagged);
    let exact = (1.0 - 2.0 / std::f64::consts::PI).sqrt();
    assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.01);
    // A stationary point of higher order: X³ at 0 (true standard deviation
    // √15); first and second derivative vanish.
    let r = evaluate(&project("X1^3", &[("X1", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert_eq!(codes(&r, "gum"), flagged);
    assert!((f(&r["mcm"]["standard_uncertainty"]) / 15.0_f64.sqrt() - 1.0).abs() < 0.05);
    // A step within one standard uncertainty of the estimate: sign(X) at 0.1.
    let r = evaluate(&project("X1 / abs(X1)", &[("X1", normal(0.1, 1.0))], &[])).unwrap();
    assert!(f(&r["gum"]["standard_uncertainty"]) < 1e-12);
    assert!(codes(&r, "gum").contains(&flagged[0]));
    assert!(f(&r["mcm"]["standard_uncertainty"]) > 0.99);
    // The same kink far from the estimate is an ordinary linear model, and
    // an input that the model does not use is not flagged.
    let r = evaluate(&project("abs(X1)", &[("X1", normal(10.0, 1.0)), ("X2", normal(0.0, 1.0))], &[])).unwrap();
    assert!(codes(&r, "gum").is_empty());
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 1.0);
    // A product of two corrections with zero estimates is seen by the
    // second-order terms, not by this check.
    let r = evaluate(&project("X1 * X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity".to_string(), "not_validated".to_string()]);
}

/// The library projects of JCGM 101 9.4 with the estimates X1 = X2 = 0 (δY = X1² + X2², in 10⁻⁶): with the
/// higher-order terms, without them and correlated, and correlated with them.
fn comparison_loss_at_zero(variant: &str) -> Value {
    let file = format!("../library/electrical/jcgm101-9.4-comparison-loss-x000{variant}.json");
    let text = std::fs::read_to_string(Path::new(env!("CARGO_MANIFEST_DIR")).join(file)).unwrap();
    without_mcm(serde_json::from_str(&text).unwrap())
}

/// ν_eff = ∞ and k = 1.959 964 of the normal distribution, with the stated u and U.
fn normal_coverage(r: &Value, u: f64, expanded: f64) {
    let g = &r["gum"];
    assert_eq!(g["effective_dof"], json!("inf"), "effective degrees of freedom");
    assert!((f(&g["coverage_factor"]) - 1.959964).abs() < 5e-7, "k = {}", g["coverage_factor"]);
    assert!((f(&g["standard_uncertainty"]) - u).abs() < 5e-4, "u = {}", g["standard_uncertainty"]);
    assert!((f(&g["expanded_uncertainty"]) - expanded).abs() < 5e-3, "U = {}", g["expanded_uncertainty"]);
}

/// No input has a first-order contribution, so the Welch–Satterthwaite formula has no component: the effective
/// degrees of freedom is infinite (not zero) and k is that of the normal distribution.
fn comparison_loss_at_zero_has_normal_coverage(variant: &str, u: f64, expanded: f64, rounding: &str) {
    let mut p = comparison_loss_at_zero(variant);
    p["analysis"]["gum"]["dof_rounding"] = json!(rounding);
    normal_coverage(&evaluate(&p).unwrap(), u, expanded);
}

#[test]
fn no_first_order_contribution_higher_order() {
    comparison_loss_at_zero_has_normal_coverage("", 50.0, 98.00, "truncate");
}

#[test]
fn no_first_order_contribution_correlated() {
    comparison_loss_at_zero_has_normal_coverage("-correlated", 0.0, 0.0, "truncate");
}

#[test]
fn no_first_order_contribution_correlated_higher_order() {
    comparison_loss_at_zero_has_normal_coverage("-correlated-higher-order", 67.268, 131.84, "truncate");
}

#[test]
fn no_first_order_contribution_higher_order_exact_degrees_of_freedom() {
    comparison_loss_at_zero_has_normal_coverage("", 50.0, 98.00, "exact");
}

#[test]
fn no_first_order_contribution_correlated_exact_degrees_of_freedom() {
    comparison_loss_at_zero_has_normal_coverage("-correlated", 0.0, 0.0, "exact");
}

#[test]
fn no_first_order_contribution_correlated_higher_order_exact_degrees_of_freedom() {
    comparison_loss_at_zero_has_normal_coverage("-correlated-higher-order", 67.268, 131.84, "exact");
}

fn comparison_loss_at_zero_is_flagged(variant: &str) {
    let r = evaluate(&comparison_loss_at_zero(variant)).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity".to_string()]);
}

#[test]
fn no_first_order_contribution_is_flagged_higher_order() {
    comparison_loss_at_zero_is_flagged("");
}

#[test]
fn no_first_order_contribution_is_flagged_correlated() {
    comparison_loss_at_zero_is_flagged("-correlated");
}

#[test]
fn no_first_order_contribution_is_flagged_correlated_higher_order() {
    comparison_loss_at_zero_is_flagged("-correlated-higher-order");
}

/// Y = X² at x = 0 with the higher-order terms: u = √2 comes from the second-order term alone.
#[test]
fn square_at_zero_with_higher_order_terms_has_normal_coverage_and_is_flagged() {
    let mut p = project("X1^2", &[("X1", normal(0.0, 1.0))], &[]);
    p["analysis"]["gum"]["higher_order"] = json!(true);
    let r = evaluate(&p).unwrap();
    normal_coverage(&r, 2.0_f64.sqrt(), 1.959964 * 2.0_f64.sqrt());
    // Y = X² is a χ²₁ quantity: its coverage interval is not the symmetric one of the framework, and the
    // comparison with the Monte Carlo method says so.
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity".to_string(), "not_validated".to_string()]);
    for lang in [Lang::En, Lang::Tr] {
        let parsed = parse(&p.to_string()).unwrap();
        let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang, None);
        let needle = if lang == Lang::En { "higher-order terms alone" } else { "yalnızca yüksek mertebe" };
        assert!(text.contains(needle), "{lang:?}: {text}");
    }
}

/// The first-order evaluation of Y = X² at x = 0 is flagged whatever the size of the uncertainty.
#[test]
fn square_at_zero_is_flagged_for_a_very_small_uncertainty() {
    let r = evaluate(&without_mcm(project("X1^2", &[("X1", normal(0.0, 1e-100))], &[]))).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity".to_string()]);
}

/// An input that the model does not use is not flagged, with or without the higher-order terms; the combined
/// standard uncertainty is zero with infinite degrees of freedom.
#[test]
fn unused_input_is_not_flagged() {
    let mut p = project("X1 * 0 + 3", &[("X1", normal(0.0, 1.0))], &[]);
    assert!(codes(&evaluate(&p).unwrap(), "gum").is_empty());
    p["analysis"]["gum"]["higher_order"] = json!(true);
    let r = evaluate(&p).unwrap();
    assert!(codes(&r, "gum").is_empty());
    normal_coverage(&r, 0.0, 0.0);
}

/// X1 − X2 with r = 1 and five degrees of freedom each: the contributions cancel and u_c = 0. The
/// Welch–Satterthwaite formula, which does not hold for correlated inputs, gives 0/Σ u_i⁴/ν_i = 0, for which the
/// t-distribution has no coverage factor.
fn cancelling_t_inputs() -> Value {
    without_mcm(project("X1 - X2", &[("X1", t(5.0)), ("X2", t(5.0))], &[("X1", "X2", 1.0)]))
}

/// The value is not taken below one degree of freedom (see the test of correlated inputs that nearly cancel):
/// the result is u_c = 0 and U = 0 with the warning about the formula, whichever way ν_eff is rounded.
#[test]
fn zero_degrees_of_freedom_from_cancellation_are_a_result_not_a_crash() {
    for rounding in ["truncate", "exact"] {
        let mut p = cancelling_t_inputs();
        p["analysis"]["gum"]["dof_rounding"] = json!(rounding);
        let r = evaluate(&p).unwrap();
        assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
        assert_eq!(f(&r["gum"]["expanded_uncertainty"]), 0.0);
        assert_eq!(f(&r["gum"]["effective_dof"]), 1.0, "{rounding}");
        assert!((f(&r["gum"]["coverage_factor"]) - 12.706204736174698).abs() < 1e-9, "{rounding}");
        assert!(codes(&r, "gum").contains(&"welch_satterthwaite_correlated".to_string()));
    }
}

/// A test uncertainty ratio has no value for an uncertainty of zero: the error names that, not the ratio.
#[test]
fn a_test_uncertainty_ratio_for_an_uncertainty_of_zero_is_an_error_that_says_so() {
    let mut p = cancelling_t_inputs();
    p["conformity"] = json!({"lower": -1.0, "upper": 1.0, "tur_method": "rss"});
    let e = error(&p);
    assert!(e.contains("test uncertainty ratio is not finite") && e.contains("is zero"), "{e}");
}

/// Degrees of freedom of zero that are given, not computed, remain an error.
#[test]
fn zero_degrees_of_freedom_in_a_test_uncertainty_ratio_are_an_error_not_a_crash() {
    let p = conformity(json!({"lower": -1.0, "upper": 1.0, "u": 0.1, "dof": 0.0, "tur_method": "rss"}));
    let e = error_of(&p);
    assert!(e.contains("conformity.dof") && e.contains("must be positive"), "{e}");
}

// ---------------------------------------------------------------------------
// Results outside the range of floating-point numbers
// ---------------------------------------------------------------------------

#[test]
fn overflow_and_underflow_are_errors_not_infinite_or_zero_uncertainties() {
    let huge = [("X1", normal(1e150, 1e148)), ("X2", normal(1e150, 1e148))];
    let e = error(&project("X1 * X2", &huge, &[]));
    assert!(e.contains("not representable") && e.contains("overflows"), "{e}");
    let tiny = [("X1", normal(1e-150, 1e-152)), ("X2", normal(1e-150, 1e-152))];
    let e = error(&project("X1 * X2", &tiny, &[]));
    assert!(e.contains("not representable") && e.contains("underflows"), "{e}");
    // Monte Carlo alone meets the same limits.
    for (inputs, word) in [(huge, "overflows"), (tiny, "underflows")] {
        let mut p = project("X1 * X2", &inputs, &[]);
        p["analysis"]["gum"] = Value::Null;
        let e = error(&p);
        assert!(e.contains("not representable") && e.contains(word), "{e}");
    }
}

/// Contributions whose squares, or the sum of them, are beyond the largest floating-point number: the error
/// says so. (The sum of two squares of 10³⁰⁸ was once taken for a negative variance, and X1 − X2 with r = 1 and
/// u = 1.2 × 10¹⁵⁴ and 10¹⁵⁴, for which u_c(y) = 2 × 10¹⁵³, was reported as u_c(y) = 0.)
#[test]
fn a_variance_that_overflows_is_an_error_that_says_so() {
    for (expression, sd1, sd2, r) in [
        ("X1 + X2", 1e154, 1e154, 0.0),
        ("X1 - X2", 1.2e154, 1e154, 1.0),
        ("X1 - X2", 1.2e154, 1e154, 0.5),
        ("X1 + X2", 1e154, 1e154, -1.0),
    ] {
        let inputs = [("X1", normal(0.0, sd1)), ("X2", normal(0.0, sd2))];
        let correlations: &[(&str, &str, f64)] = if r == 0.0 { &[] } else { &[("X1", "X2", r)] };
        let e = error(&without_mcm(project(expression, &inputs, correlations)));
        assert!(e.contains("not representable") && e.contains("overflows"), "{expression}, r = {r}: {e}");
        let outputs = [("Y1", expression), ("Y2", "X1")];
        let e = error_of(&several(&inputs, correlations, &outputs, Value::Null));
        assert!(e.contains("not representable") && e.contains("overflows"), "{expression}, r = {r}: {e}");
    }
    // Within the range the result is exact: u_c = √2 × 10¹⁵³.
    let inputs = [("X1", normal(0.0, 1e153)), ("X2", normal(0.0, 1e153))];
    let r = evaluate(&without_mcm(project("X1 + X2", &inputs, &[]))).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) / (2.0_f64.sqrt() * 1e153) - 1.0).abs() < 1e-15);
    assert!(codes(&r, "gum").is_empty());
}

#[test]
fn large_and_small_magnitudes_within_range_are_exact() {
    // Seventy orders of magnitude either way change nothing but the scale
    // (the variance of the product stays within 10^±308).
    let reference =
        evaluate(&project("X1 * X2", &[("X1", normal(1.0, 0.01)), ("X2", normal(1.0, 0.01))], &[])).unwrap();
    for s in [1e-70, 1e-20, 1e20, 1e70] {
        let inputs = [("X1", normal(s, 0.01 * s)), ("X2", normal(s, 0.01 * s))];
        let r = evaluate(&project("X1 * X2", &inputs, &[])).unwrap();
        for m in ["gum", "mcm"] {
            let ratio = f(&r[m]["standard_uncertainty"]) / (s * s) / f(&reference[m]["standard_uncertainty"]);
            assert!((ratio - 1.0).abs() < 1e-9, "{m} at scale {s}: {ratio}");
        }
    }
    // A contribution that is negligible to the point of underflowing does
    // not turn a representable result into an error.
    let r = evaluate(&project("X1 + X2", &[("X1", normal(1.0, 1.0)), ("X2", normal(0.0, 1e-170))], &[])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 1.0);
}

/// A standard uncertainty far below 10⁻¹⁵⁴ has a square that is not a floating-point number, but its product
/// with a sensitivity coefficient can be of ordinary size: Y = 10¹⁷⁰·X with u(X) = 10⁻¹⁷⁰ has u(Y) = 1.
#[test]
fn standard_uncertainties_whose_squares_are_out_of_range_are_propagated() {
    let r = evaluate(&project("1e170 * X1", &[("X1", normal(0.0, 1e-170))], &[])).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 1.0).abs() < 1e-12, "{}", r["gum"]["standard_uncertainty"]);
    assert_eq!(r["gum"]["effective_dof"], json!("inf"));
    assert!((f(&r["gum"]["coverage_factor"]) - 1.959964).abs() < 5e-7);
    assert!((f(&r["mcm"]["standard_uncertainty"]) - 1.0).abs() < 0.01);
    // A square that is a subnormal number keeps only a few digits.
    let r = evaluate(&project("1e160 * X1", &[("X1", normal(0.0, 1e-160))], &[])).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 1.0).abs() < 1e-12, "{}", r["gum"]["standard_uncertainty"]);
    // Beside a contribution of ordinary size.
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1e-170))];
    let r = evaluate(&project("X1 + 1e170 * X2", &two, &[])).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 2.0_f64.sqrt()).abs() < 1e-12);
    // Every distribution, at both ends of the range: (distribution with scale s, standard deviation / s).
    let kinds = |s: f64| -> Vec<(Value, f64)> {
        vec![
            (normal(0.0, s), 1.0),
            (json!({"type": "rectangular", "lower": -s, "upper": s}), (1.0_f64 / 3.0).sqrt()),
            (json!({"type": "triangular", "lower": -s, "upper": s}), (1.0_f64 / 6.0).sqrt()),
            (json!({"type": "arcsine", "lower": -s, "upper": s}), (1.0_f64 / 2.0).sqrt()),
            (json!({"type": "trapezoidal", "lower": -s, "upper": s, "beta": 0.5}), (5.0_f64 / 24.0).sqrt()),
            (json!({"type": "curvilinear_trapezoid", "lower": -s, "upper": s, "d": 0.5 * s}), 13.0_f64.sqrt() / 6.0),
            (json!({"type": "exponential", "mean": s}), 1.0),
            (json!({"type": "gamma", "shape": 4.0, "scale": s}), 2.0),
            (json!({"type": "beta", "alpha": 2.0, "beta": 2.0, "lower": 0.0, "upper": s}), (1.0_f64 / 20.0).sqrt()),
        ]
    };
    for (s, model) in [(1e-170, "1e170 * X1"), (1e170, "1e-170 * X1")] {
        for (d, sd) in kinds(s) {
            let r = evaluate(&without_mcm(project(model, &[("X1", d.clone())], &[]))).unwrap();
            let u = f(&r["gum"]["standard_uncertainty"]);
            assert!((u / sd - 1.0).abs() < 1e-9, "{d}: u = {u}, expected {sd}");
        }
    }
}

/// The Welch–Satterthwaite formula has fourth powers of the standard uncertainties, which leave the range of
/// floating-point numbers for u_c(y) outside about 10⁻⁷⁷ to 10⁷⁷ although u_c(y) itself is in range. The effective
/// degrees of freedom do not depend on the unit: for Y = X1 + X2 with u(X1) = 3s (ν = 2) and u(X2) = s (ν = 100)
/// they are 100/(81/2 + 1/100) = 10000/4051 for every s, and k = t₀.₉₇₅(2) = 4.3027 after truncation.
#[test]
fn effective_degrees_of_freedom_do_not_depend_on_the_scale() {
    let exact = 10000.0 / 4051.0;
    for s in [1e-150, 1e-100, 1e-80, 1e-77, 1.0, 1e77, 1e80, 1e100, 1e150] {
        let mut p = without_mcm(project("X1 + X2", &[("X1", normal(0.0, 3.0 * s)), ("X2", normal(0.0, s))], &[]));
        p["model"]["inputs"][0]["dof"] = json!(2);
        p["model"]["inputs"][1]["dof"] = json!(100);
        let r = evaluate(&p).unwrap();
        let nu = f(&r["gum"]["effective_dof"]);
        assert!((nu / exact - 1.0).abs() < 1e-12, "s = {s:e}: ν_eff = {nu}, expected {exact}");
        assert!((f(&r["gum"]["coverage_factor"]) - 4.302652729749462).abs() < 1e-9, "s = {s:e}");
        assert!((f(&r["gum"]["standard_uncertainty"]) / s - 10.0_f64.sqrt()).abs() < 1e-12, "s = {s:e}");
    }
}

/// A product c·u(x) that underflows is not a zero uncertainty.
#[test]
fn contributions_that_underflow_are_errors_not_zero_uncertainties() {
    let e = error(&without_mcm(project("1e-200 * X1", &[("X1", normal(0.0, 1e-200))], &[])));
    assert!(e.contains("not representable") && e.contains("underflows"), "{e}");
    // The second-order term of Y = X² with u(X) = 10⁻¹⁰⁰ is √2·10⁻²⁰⁰; its square underflows.
    let mut p = without_mcm(project("X1^2", &[("X1", normal(0.0, 1e-100))], &[]));
    p["analysis"]["gum"]["higher_order"] = json!(true);
    let e = error(&p);
    assert!(e.contains("not representable") && e.contains("underflows"), "{e}");
    // Beside a contribution of ordinary size the same terms are negligible, and the result is exact.
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1e-200))];
    let r = evaluate(&without_mcm(project("X1 + 1e-200 * X2", &two, &[]))).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 1.0);
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1e-100))];
    let mut p = without_mcm(project("X1 + X2^2", &two, &[]));
    p["analysis"]["gum"]["higher_order"] = json!(true);
    let r = evaluate(&p).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 1.0);
}

/// The higher-order terms are formed from the variances of the inputs. Where a variance underflows although the
/// standard uncertainty does not, a term that the model needs is the correct value or an error, not zero; a model
/// that is linear in that input needs no such term.
#[test]
fn higher_order_terms_with_a_variance_out_of_range_are_not_lost() {
    // Y = 10¹⁷⁰·X1·X2 at X1 = X2 = 0 with u(X1) = 10⁻¹⁷⁰ and u(X2) = 1: u(Y) = 1, from the second-order term alone.
    let two = [("X1", normal(0.0, 1e-170)), ("X2", normal(0.0, 1.0))];
    let mut p = without_mcm(project("1e170 * X1 * X2", &two, &[]));
    p["analysis"]["gum"]["higher_order"] = json!(true);
    match evaluate(&p) {
        Ok(r) => {
            let u = f(&r["gum"]["standard_uncertainty"]);
            assert!((u - 1.0).abs() < 1e-12, "u = {u}, expected 1");
        }
        Err(e) => assert!(e.contains("not representable"), "{e}"),
    }
    // The same input in a linear model, with the higher-order terms asked for.
    let mut p = without_mcm(project("1e170 * X1 + X2", &two, &[]));
    p["analysis"]["gum"]["higher_order"] = json!(true);
    let r = evaluate(&p).unwrap();
    assert!(
        (f(&r["gum"]["standard_uncertainty"]) - 2.0_f64.sqrt()).abs() < 1e-12,
        "{}",
        r["gum"]["standard_uncertainty"]
    );
}

// ---------------------------------------------------------------------------
// Conformity assessment: global risks (JCGM 106 9.5)
// ---------------------------------------------------------------------------

/// A conformity project without a model: tolerance, measuring system and process PDF.
fn conformity(spec: Value) -> Value {
    json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "conformity": spec,
    })
}

/// Gamma prior with mean 1 and standard deviation 0.5, Y ≤ 2, and a measurement uncertainty of 0.01: the
/// acceptance limit for a consumer's risk of 10⁻⁴ lies 0.0097 inside the tolerance limit (reference by independent
/// quadrature, see core/tests/global_risks.rs); the risk reported is the one recomputed at that limit.
#[test]
fn acceptance_limit_for_a_target_consumer_risk_with_a_small_measurement_uncertainty() {
    let p = conformity(json!({
        "quantity": "Y", "upper": 2.0, "u": 0.01, "rule": "guarded_acceptance", "target_consumer_risk": 1e-4,
        "process": {"distribution": "gamma", "mean": 1.0, "sd": 0.5},
    }));
    let r = evaluate(&p).unwrap();
    let c = &r["conformity"];
    assert!((f(&c["acceptance"]["upper"]) - 1.990308828437984).abs() < 1e-11, "{}", c["acceptance"]["upper"]);
    assert!((f(&c["r"]) / 0.48455857810080755 - 1.0).abs() < 1e-8, "{}", c["r"]);
    assert_eq!(c["rule"], json!("guarded_acceptance"));
    assert!((f(&c["global"]["consumer_risk"]) / 1e-4 - 1.0).abs() < 1e-8, "{}", c["global"]["consumer_risk"]);
    // A target above the share of non-conforming items names the option and the cause.
    let mut q = p.clone();
    q["conformity"]["target_consumer_risk"] = json!(0.5);
    let e = error(&q);
    assert!(e.contains("conformity.target_consumer_risk") && e.contains("cannot be reached"), "{e}");
}

/// Lognormal prior over many decades (σ of ln η = 3.5, median 1), Y ≤ 1 accepted up to 1, u = 0.1.
#[test]
fn global_risks_with_a_wide_lognormal_prior_are_probabilities() {
    let p = conformity(json!({
        "quantity": "Y", "upper": 1.0, "acceptance_upper": 1.0, "u": 0.1,
        "process": {"distribution": "lognormal", "meanlog": 0.0, "sdlog": 3.5},
    }));
    let r = evaluate(&p).unwrap();
    let g = &r["conformity"]["global"];
    assert!((f(&g["accepted"]) / 0.4994219767151313 - 1.0).abs() < 1e-6, "{}", g["accepted"]);
    assert!((f(&g["consumer_risk"]) / 0.004288019091162906 - 1.0).abs() < 1e-6, "{}", g["consumer_risk"]);
    assert!((f(&g["producer_risk"]) / 0.00486604237603165 - 1.0).abs() < 1e-6, "{}", g["producer_risk"]);
    for k in ["accepted", "conforming", "consumer_risk", "producer_risk"] {
        assert!((0.0..=1.0).contains(&f(&g[k])), "{k} = {}", g[k]);
    }
}

// ---------------------------------------------------------------------------
// Interlaboratory data (ISO 5725-2)
// ---------------------------------------------------------------------------

fn precision_experiment(results: Value) -> Value {
    let p = results.as_array().unwrap().len();
    json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "precision_experiment": {
            "quantity": "x",
            "laboratories": (1..=p).map(|i| i.to_string()).collect::<Vec<_>>(),
            "levels": [{"name": "1", "results": results}],
        },
        "analysis": {},
    })
}

fn level(r: &Value) -> &Value {
    &r["precision_experiment"]["levels"][0]
}

#[test]
fn interlaboratory_data_with_missing_and_single_results() {
    let full =
        json!([[0.71, 0.71, 0.70], [0.69, 0.67, 0.68], [0.66, 0.65, 0.69], [0.67, 0.65, 0.66], [0.73, 0.74, 0.73]]);
    let r = evaluate(&precision_experiment(full)).unwrap();
    assert_eq!(level(&r)["p"], 5);
    // An empty cell: the laboratory is left out at this level.
    let missing = json!([[0.71, 0.71, 0.70], [], [0.66, 0.65, 0.69], [0.67, 0.65, 0.66], [0.73, 0.74, 0.73]]);
    let r = evaluate(&precision_experiment(missing)).unwrap();
    assert_eq!(level(&r)["p"], 4);
    assert!(level(&r)["cells"][1].is_null());
    // A single result counts in the mean but not in the repeatability.
    let single = json!([[0.71, 0.71, 0.70], [0.69], [0.66, 0.65, 0.69], [0.67, 0.65, 0.66], [0.73, 0.74, 0.73]]);
    let r = evaluate(&precision_experiment(single)).unwrap();
    assert_eq!(level(&r)["p"], 5);
    assert!(level(&r)["cells"][1]["sd"].is_null());
    let s_r = f(&level(&r)["s_r"]);
    let pooled: f64 = [[0.71, 0.71, 0.70], [0.66, 0.65, 0.69], [0.67, 0.65, 0.66], [0.73, 0.74, 0.73]]
        .iter()
        .map(|c| {
            let m = c.iter().sum::<f64>() / 3.0;
            c.iter().map(|y| (y - m).powi(2)).sum::<f64>()
        })
        .sum::<f64>()
        / 8.0;
    assert!((s_r - pooled.sqrt()).abs() < 1e-15);
}

#[test]
fn interlaboratory_data_that_cannot_be_evaluated_are_errors() {
    let e = error(&precision_experiment(json!([[0.71, 0.70, 0.72]])));
    assert!(e.contains("at least two laboratories"), "{e}");
    let e = error(&precision_experiment(json!([[0.71], [0.69], [0.66], [0.67]])));
    assert!(e.contains("repeatability cannot be estimated"), "{e}");
    let mut p = precision_experiment(json!([[0.71, 0.70], [0.69, 0.68], [0.66, 0.67]]));
    p["precision_experiment"]["laboratories"] = json!(["1", "2", "3", "4"]);
    let e = error(&p);
    assert!(e.contains("3 lists of results given for 4 laboratories"), "{e}");
}

#[test]
fn interlaboratory_data_without_any_spread_give_zero_not_rounding_noise() {
    // 0.7 + 0.7 + 0.7 is not three times 0.7 in binary floating point: the
    // cell means differ from the general mean in the last place only.
    let r =
        evaluate(&precision_experiment(json!([[0.7, 0.7, 0.7], [0.7, 0.7, 0.7], [0.7, 0.7, 0.7], [0.7, 0.7, 0.7]])))
            .unwrap();
    let l = level(&r);
    assert_eq!((f(&l["s_r"]), f(&l["s_L"]), f(&l["s_R"])), (0.0, 0.0, 0.0));
    for h in l["scrutiny"]["h"].as_array().unwrap() {
        assert_eq!(f(h), 0.0);
    }
    // One laboratory without spread among others with spread is ordinary.
    let r = evaluate(&precision_experiment(json!([
        [0.71, 0.71, 0.70],
        [0.69, 0.69, 0.69],
        [0.66, 0.65, 0.69],
        [0.67, 0.65, 0.66]
    ])))
    .unwrap();
    assert!(f(&level(&r)["s_r"]) > 0.0);
    assert_eq!(f(&level(&r)["scrutiny"]["k"][1]), 0.0);
}

#[test]
fn a_gross_error_is_found_by_the_outlier_tests_and_not_removed_silently() {
    // 68.0 typed for 0.68 in laboratory 2.
    let data = json!([
        [0.71, 0.71, 0.70],
        [0.69, 0.67, 68.0],
        [0.66, 0.65, 0.69],
        [0.67, 0.65, 0.66],
        [0.70, 0.69, 0.66],
        [0.73, 0.74, 0.73],
        [0.71, 0.71, 0.69],
        [0.70, 0.65, 0.68]
    ]);
    let r = evaluate(&precision_experiment(data)).unwrap();
    let l = level(&r);
    let cochran = &l["scrutiny"]["cochran"][0];
    assert_eq!((cochran["laboratory"].as_str(), cochran["outcome"].as_str()), (Some("2"), Some("outlier")));
    let grubbs = &l["scrutiny"]["grubbs"]["high"];
    assert_eq!((grubbs["laboratory"].as_str(), grubbs["outcome"].as_str()), (Some("2"), Some("outlier")));
    // The decision to exclude is the user's (ISO 5725-2, 8.3.6): nothing is
    // excluded, and the estimates show the effect.
    assert!(l["excluded"].as_array().unwrap().is_empty());
    assert!(f(&l["s_R"]) > 10.0);
}

/// A top-down project (precision and recovery, MUPR) with the fields of `topdown` and of `recovery` given.
fn top_down(topdown: Value, recovery: Value) -> Value {
    let mut r = json!({
        "name": "u(R)",
        "tests": [
            {"type": "given", "recovery_percent": 98.0, "u_percent": 1.5},
            {"type": "given", "recovery_percent": 101.0, "u_percent": 1.5},
        ],
    });
    for (k, v) in recovery.as_object().unwrap() {
        r[k] = v.clone();
    }
    let mut td = json!({
        "quantity": "c",
        "precision": [{"name": "s", "data": {"type": "given", "sd_percent": 5.0}}],
        "recovery": r,
    });
    for (k, v) in topdown.as_object().unwrap() {
        td[k] = v.clone();
    }
    json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "topdown": td,
    })
}

/// The text of the error of a project that must not be evaluated.
fn refused(p: &Value) -> String {
    match evaluate(p) {
        Err(e) => e,
        Ok(_) => panic!("an error was expected, the project was evaluated"),
    }
}

/// Degrees of freedom that are zero or negative and probabilities outside (0, 1) reach the quantile of the
/// t-distribution in a top-down project. Each must be an error that names the field, not a stop of the program.
#[test]
fn degrees_of_freedom_and_probabilities_out_of_range_are_errors_in_a_top_down_project() {
    // controls: the same project with values in range is evaluated
    let k = |p: &Value| f(&evaluate(p).unwrap()["topdown"]["coverage_factor"]);
    assert!((k(&top_down(json!({"coverage_probability": 0.95, "coverage_dof": 19}), json!({}))) - 2.093).abs() < 5e-4);
    assert!(
        (k(&top_down(json!({"coverage_probability": 0.95}), json!({"dof": 5, "confidence": 0.99}))) - 1.960).abs()
            < 5e-4
    );

    for nu in [0.0, -1.0] {
        let e = refused(&top_down(json!({"coverage_probability": 0.95, "coverage_dof": nu}), json!({})));
        assert!(e.contains("coverage_dof"), "coverage_dof = {nu}: {e}");
        let e = refused(&top_down(json!({}), json!({"dof": nu})));
        assert!(e.contains("dof > 0"), "recovery dof = {nu}: {e}");
    }
    for p in [0.0, 1.0, -1.0, 2.0] {
        let e = refused(&top_down(json!({}), json!({"confidence": p})));
        assert!(e.contains("confidence"), "recovery confidence = {p}: {e}");
    }
}

/// One recovery test without repeated results leaves the significance test of the recovery without degrees of
/// freedom (Σ(nᵢ − 1) = 0 and N − 1 = 0). The program must say so and ask for `dof`; with `dof` given it runs.
#[test]
fn a_single_recovery_test_without_degrees_of_freedom_is_an_error_that_asks_for_them() {
    let one = json!([{"type": "given", "recovery_percent": 98.0, "u_percent": 1.5}]);
    let e = refused(&top_down(json!({}), json!({"tests": one})));
    assert!(e.contains("degrees of freedom") && e.contains("dof"), "{e}");
    let r = evaluate(&top_down(json!({}), json!({"tests": one, "dof": 9}))).unwrap();
    assert_eq!(f(&r["topdown"]["recovery"]["dof"]), 9.0);
    // one test with repeated results has its own degrees of freedom
    let repeated =
        json!([{"type": "reference", "mean": 98.0, "sd": 2.0, "n": 6, "reference": 100.0, "u_reference": 0.5}]);
    let r = evaluate(&top_down(json!({}), json!({"tests": repeated}))).unwrap();
    assert_eq!(f(&r["topdown"]["recovery"]["dof"]), 5.0);
}

/// `validation_ndig` is the number of significant digits of u(y) in the validation of the GUM result
/// (JCGM 101 7.9.2, 8.1); zero digits define no numerical tolerance. An error, in projects with one and with
/// several output quantities; one digit is valid.
#[test]
fn validation_with_zero_significant_digits_is_an_error() {
    let mut p = project("X1 + X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[]);
    p["analysis"]["mcm"]["validation_ndig"] = json!(1);
    assert!(evaluate(&p).unwrap()["validation"]["validated"].is_boolean());
    p["analysis"]["mcm"]["validation_ndig"] = json!(0);
    assert!(error(&p).contains("validation_ndig"), "{}", error(&p));

    let mut m = json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "multivariate": {
            "inputs": [{"name": "X1", "distribution": normal(1.0, 0.1)}, {"name": "X2", "distribution": normal(2.0, 0.1)}],
            "outputs": [{"name": "Y1", "expression": "X1 + X2"}, {"name": "Y2", "expression": "X1 - X2"}],
        },
        "analysis": {"gum": {}, "mcm": {"trials": 200000, "seed": 1, "validation_ndig": 0}},
    });
    assert!(refused(&m).contains("validation_ndig"), "{}", refused(&m));
    m["analysis"]["mcm"]["validation_ndig"] = json!(2);
    assert!(evaluate(&m).is_ok());
}

// ---------------------------------------------------------------------------
// Terms beyond the second order, cancellation, degrees of freedom
// ---------------------------------------------------------------------------

fn higher_order(mut p: Value) -> Value {
    p["analysis"]["gum"]["higher_order"] = json!(true);
    p
}

/// A model whose first and second derivatives all vanish at the estimates has a standard uncertainty that the
/// law of propagation does not see, with and without the higher-order terms of the GUM 5.1.2 note. Y = X1²·X2
/// at x1 = x2 = 0 has the standard deviation √3 (E X1⁴ · E X2² = 3); the law of propagation gives zero. The
/// model is evaluated away from the estimates, and the change that the series up to the second order does not
/// explain is reported.
#[test]
fn terms_of_the_third_order_are_flagged() {
    let beyond = "beyond_second_order".to_string();
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    for (expression, exact) in [("X1^2 * X2", 3.0_f64.sqrt()), ("X1^2 * X2^2", 8.0_f64.sqrt())] {
        for p in [project(expression, &two, &[]), higher_order(project(expression, &two, &[]))] {
            let r = evaluate(&p).unwrap();
            assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0, "{expression}");
            assert!(codes(&r, "gum").contains(&beyond), "{expression}: {:?}", codes(&r, "gum"));
            assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.03, "{expression}");
            assert!(!r["validation"]["validated"].as_bool().unwrap(), "{expression}");
        }
    }
    // Beside a first-order contribution that hides it (u = 0.1 instead of 1.735), and near the point (x1 = 0.05).
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let r = evaluate(&without_mcm(project("X1^2 * X2 + 0.1 * X3", &three, &[]))).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 0.1).abs() < 1e-12);
    assert!(codes(&r, "gum").contains(&beyond), "{:?}", codes(&r, "gum"));
    let near = [("X1", normal(0.05, 1.0)), ("X2", normal(0.0, 1.0))];
    let r = evaluate(&without_mcm(higher_order(project("X1^2 * X2", &near, &[])))).unwrap();
    assert!(codes(&r, "gum").contains(&beyond), "{:?}", codes(&r, "gum"));
    // The message names the inputs and the size, in both languages.
    for (lang, needle) in [(Lang::En, "third or a higher order"), (Lang::Tr, "üçüncü veya daha yüksek")] {
        let parsed = parse(&without_mcm(project("X1^2 * X2", &two, &[])).to_string()).unwrap();
        let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang, None);
        assert!(text.contains(needle) && text.contains("X1") && text.contains("X2"), "{lang:?}: {text}");
    }
}

/// Models that the series up to the second order describes exactly, or closely, are not flagged.
#[test]
fn models_of_the_first_and_second_order_are_not_flagged_for_higher_terms() {
    let beyond = "beyond_second_order".to_string();
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let off = [("X1", normal(3.0, 0.2)), ("X2", normal(5.0, 0.1))];
    let cases = [
        project("X1 + X2", &two, &[]),
        higher_order(project("X1 * X2", &two, &[])),
        higher_order(project("X1^2 + X2^2", &two, &[])),
        project("X1 * X2", &off, &[]),
        project("X1 / X2", &off, &[]),
        project("X1^2 * X2", &off, &[]),
        project("exp(0.1 * X1) + sqrt(X2)", &off, &[]),
        project("1e30 * X1 - 1e30 * X2", &off, &[]),
    ];
    for p in cases {
        let r = evaluate(&without_mcm(p.clone())).unwrap();
        assert!(!codes(&r, "gum").contains(&beyond), "{}: {:?}", p["model"]["output"]["expression"], codes(&r, "gum"));
    }
}

/// The Welch–Satterthwaite formula is evaluated in floating point: two components of 0.45 with one degree of
/// freedom each give ν_eff = 1.9999999999999993, and a single t-distributed input with ν = 7 gives
/// 6.999999999999999. These are 2 and 7; a value that is really below an integer (1.98) is truncated.
#[test]
fn effective_degrees_of_freedom_within_rounding_of_an_integer_are_that_integer() {
    let mut p = without_mcm(project("X1 + X2", &[("X1", normal(0.0, 0.45)), ("X2", normal(0.0, 0.45))], &[]));
    p["model"]["inputs"][0]["dof"] = json!(1);
    p["model"]["inputs"][1]["dof"] = json!(1);
    let r = evaluate(&p).unwrap();
    assert!(f(&r["gum"]["effective_dof"]) < 2.0, "the formula rounds below 2: {}", r["gum"]["effective_dof"]);
    assert!((f(&r["gum"]["coverage_factor"]) - 4.302652729749464).abs() < 1e-9, "{}", r["gum"]["coverage_factor"]);
    let seven = json!({"type": "t", "mean": 0.0, "scale": 0.45, "dof": 7.0});
    let r = evaluate(&without_mcm(project("X1", &[("X1", seven)], &[]))).unwrap();
    assert!((f(&r["gum"]["coverage_factor"]) - 2.364624251592785).abs() < 1e-9, "{}", r["gum"]["coverage_factor"]);
    // ν_eff = (1 + a²)²/(1 + a⁴) = 1.98 for a = 0.904: truncated to 1, k = 12.706.
    let mut p = without_mcm(project("X1 + X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 0.904))], &[]));
    p["model"]["inputs"][0]["dof"] = json!(1);
    p["model"]["inputs"][1]["dof"] = json!(1);
    let r = evaluate(&p).unwrap();
    let nu = f(&r["gum"]["effective_dof"]);
    assert!((nu - 1.98).abs() < 1e-4, "ν_eff = {nu}");
    assert!((f(&r["gum"]["coverage_factor"]) - 12.706204736174698).abs() < 1e-8, "{}", r["gum"]["coverage_factor"]);
}

/// The coverage factor for a very large finite number of effective degrees of freedom. A dominant input without
/// degrees of freedom beside a t-distributed input with ν = 9 whose standard uncertainty is a times as large gives
/// ν_eff = 9 (1 + a²)²/a⁴, from 10⁷ to 10²¹ here. There the quantile of the t-distribution is
/// z + (z³ + z)/(4ν) to 3 × 10⁻¹⁴ (the next term is (5z⁵ + 16z³ + 3z)/(96ν²)): the coverage factor falls
/// monotonically to that of the normal distribution. It used to lose digits from ν = 10¹¹ and to be another
/// number from 10¹⁵ (1.75, 2.83).
#[test]
fn coverage_factor_for_very_large_effective_degrees_of_freedom_is_that_of_the_t_distribution() {
    let z: f64 = 1.959963984540054;
    let mut last = f64::INFINITY;
    for a in [0.03_f64, 0.01, 0.003, 0.001, 0.0003, 0.0001, 0.00001] {
        let small = json!({"type": "t", "mean": 0.0, "scale": a, "dof": 9.0});
        let r = evaluate(&without_mcm(project("X1 + X2", &[("X1", normal(0.0, 1.0)), ("X2", small)], &[]))).unwrap();
        let (nu, k) = (f(&r["gum"]["effective_dof"]), f(&r["gum"]["coverage_factor"]));
        let expected_nu = 9.0 * (1.0 + a * a).powi(2) / a.powi(4);
        assert!((nu / expected_nu - 1.0).abs() < 1e-12, "a = {a}: ν_eff = {nu}, expected {expected_nu}");
        let expected = z + (z.powi(3) + z) / (4.0 * nu);
        assert!((k - expected).abs() < 1e-12, "a = {a}, ν_eff = {nu}: k = {k}, expected {expected}");
        assert!(k >= z && k <= last, "a = {a}: k = {k} after {last}");
        last = k;
        let u = f(&r["gum"]["standard_uncertainty"]);
        assert!((f(&r["gum"]["expanded_uncertainty"]) - k * u).abs() < 1e-15, "a = {a}");
        assert!(codes(&r, "gum").is_empty(), "a = {a}: {:?}", codes(&r, "gum"));
    }
}

/// A model that is exactly linear has no terms of a higher order, whatever the rounding of its values. Two ways
/// in which rounding looked like such a term: estimates that are large against their uncertainties, where
/// x_i ± u(x_i) is itself a rounded number (X1 − X2 at 4.29 × 10¹⁴ with u = 0.07 has model values that are
/// multiples of 1/16), and correlated inputs that cancel, where u_c(y) = 0 leaves nothing to compare a rounding
/// error with. The first is not passed over in silence: the input values do not carry their uncertainties, and
/// the result says so by the warning that belongs to it.
#[test]
fn rounding_of_a_linear_model_is_not_a_term_of_higher_order() {
    let large = project("X1 - X2", &[("X1", normal(4.29e14, 0.07)), ("X2", normal(4.29e14 + 0.3, 0.07))], &[]);
    let r = evaluate(&without_mcm(large)).unwrap();
    assert_eq!(codes(&r, "gum"), ["model_rounding"]);
    let cases = [
        project("X1 - X2", &[("X1", normal(100.02, 0.01)), ("X2", normal(100.01, 0.01))], &[("X1", "X2", 1.0)]),
        project(
            "X1 + X2 - X3",
            &[("X1", normal(0.1, 0.01)), ("X2", normal(0.2, 0.01)), ("X3", normal(0.3, 0.02))],
            &[("X1", "X2", 1.0), ("X1", "X3", 1.0), ("X2", "X3", 1.0)],
        ),
        project("1e8 * X1 - 1e8 * X2", &[("X1", normal(1.1, 1e-9)), ("X2", normal(1.3, 1e-9))], &[("X1", "X2", 1.0)]),
    ];
    for p in cases {
        let r = evaluate(&without_mcm(p.clone())).unwrap();
        assert!(codes(&r, "gum").is_empty(), "{}: {:?}", p["model"]["output"]["expression"], codes(&r, "gum"));
    }
    // The same for an implicit model: Y1 = X1 − X2 and Y2 = X1 + X2 as equations.
    let inputs = [("X1", normal(100.02, 0.01)), ("X2", normal(100.01, 0.01))];
    let mut p = several(&inputs, &[("X1", "X2", 1.0)], &[("Y1", "Y1 - X1 + X2"), ("Y2", "Y2 - X1 - X2")], Value::Null);
    p["multivariate"]["implicit"] = json!(true);
    p["multivariate"]["outputs"][0]["start"] = json!(0.0);
    p["multivariate"]["outputs"][1]["start"] = json!(200.0);
    let r = evaluate(&p).unwrap();
    assert_eq!(r["multivariate"]["gum"]["warnings"].as_array().unwrap().len(), 0, "{}", r["multivariate"]["gum"]);
}

/// Correlated inputs do not vary independently, and a model is examined where they can be. With r = 1 and
/// uncertainties in the ratio of the estimates, X1/X2 is constant: the direction in which X1 rises and X2
/// falls is one that the inputs never take. X1 + (X1 − X2)³ is then linear, and (X1 − X2)² constant, although
/// each is curved in every input. A term that the inputs do reach is still found.
#[test]
fn nonlinearity_is_looked_for_where_correlated_inputs_can_be() {
    let unit = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let full = [("X1", "X2", 1.0)];
    let ratio = [("X1", normal(10.0, 0.5)), ("X2", normal(5.0, 0.25))];
    for p in [
        project("X1 / X2", &ratio, &full),
        higher_order(project("X1 / X2", &ratio, &full)),
        project("X1 + (X1 - X2)^3", &unit, &full),
        project("(X1 - X2)^2", &unit, &full),
        higher_order(project("(X1 - X2)^2", &unit, &full)),
        project("X1 + (X1 + X2)^3", &unit, &[("X1", "X2", -1.0)]),
    ] {
        let r = evaluate(&without_mcm(p.clone())).unwrap();
        assert!(codes(&r, "gum").is_empty(), "{}: {:?}", p["model"]["output"]["expression"], codes(&r, "gum"));
    }
    // Y = X1 + ½(X1 + X2)³ with r = 1 is X1 + 4·X1³: a term of the third order that the inputs reach. Its
    // variance is 1 + 24 + 240; the terms of the GUM 5.1.2 note give 1 + 24, of which the first order has 1.
    let r = evaluate(&without_mcm(project("X1 + 0.5 * (X1 + X2)^3", &unit, &full))).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity", "beyond_second_order"]);
    let r = evaluate(&without_mcm(higher_order(project("X1 + 0.5 * (X1 + X2)^3", &unit, &full)))).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 5.0).abs() < 1e-12, "{}", r["gum"]["standard_uncertainty"]);
    assert_eq!(codes(&r, "gum"), ["beyond_second_order"]);
    // (X1 + X2)² with r = 1 is 4·X1²: no first-order contribution, and curved where the inputs are.
    let r = evaluate(&without_mcm(project("(X1 + X2)^2", &unit, &full))).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity"]);
    let r = evaluate(&without_mcm(higher_order(project("(X1 + X2)^2", &unit, &full)))).unwrap();
    // Y = 4·X1² has the variance 2·(4u²)² = 32.
    assert!((f(&r["gum"]["standard_uncertainty"]) - 32.0_f64.sqrt()).abs() < 1e-12);
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity"]);
    assert!(r["gum"]["warnings"][0]["message"].as_str().unwrap().contains("higher-order terms alone"));
    // A kink that fully correlated inputs reach together, |X2| + X1 at x2 = 0, is found as a term of a higher
    // order of the two; with the inputs independent it is the dependence on X2 that the derivatives do not see.
    let r = evaluate(&without_mcm(project("abs(X2) + X1", &unit, &full))).unwrap();
    assert_eq!(codes(&r, "gum"), ["beyond_second_order"]);
    let r = evaluate(&without_mcm(project("abs(X2) + X1", &unit, &[]))).unwrap();
    assert_eq!(codes(&r, "gum"), ["unseen_dependence"]);
    // Several outputs, explicit and implicit: X1/X2 with r = 1 is constant.
    let p = several(&ratio, &full, &[("Y1", "X1 / X2"), ("Y2", "X1 + X2")], Value::Null);
    let r = evaluate(&p).unwrap();
    assert_eq!(r["multivariate"]["gum"]["warnings"].as_array().unwrap().len(), 0, "{}", r["multivariate"]["gum"]);
    let mut p = several(&ratio, &full, &[("Y1", "Y1 * X2 - X1"), ("Y2", "Y2 - X1 - X2")], Value::Null);
    p["multivariate"]["implicit"] = json!(true);
    p["multivariate"]["outputs"][0]["start"] = json!(2.0);
    p["multivariate"]["outputs"][1]["start"] = json!(15.0);
    let r = evaluate(&p).unwrap();
    assert_eq!(r["multivariate"]["gum"]["warnings"].as_array().unwrap().len(), 0, "{}", r["multivariate"]["gum"]);
}

/// ν_eff ≤ Σν holds for the components of the Welch–Satterthwaite formula. Variance from the higher-order
/// terms is a further component with infinite degrees of freedom: Y = X1² + X2 at x1 = 0 with ν(X2) = 4 has
/// u² = 2 + 1 and ν_eff = 3²/(1/4) = 36, not 4.
#[test]
fn higher_order_variance_does_not_cap_the_degrees_of_freedom() {
    let mut p =
        without_mcm(higher_order(project("X1^2 + X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[])));
    p["model"]["inputs"][1]["dof"] = json!(4);
    let r = evaluate(&p).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 3.0_f64.sqrt()).abs() < 1e-12);
    assert!((f(&r["gum"]["effective_dof"]) - 36.0).abs() < 1e-9, "{}", r["gum"]["effective_dof"]);
    assert!((f(&r["gum"]["coverage_factor"]) - 2.028094000980452).abs() < 1e-9, "{}", r["gum"]["coverage_factor"]);
}

/// A t-distribution with ν < 1 is sampled from its definition and has its own coverage factor: the 97.5 %
/// quantile for ν = 0.5 is 164.558 (ν = 1: 12.706).
#[test]
fn t_input_with_less_than_one_degree_of_freedom() {
    let mut p = project("X1", &[("X1", t(0.5))], &[]);
    p["analysis"]["mcm"]["interval"] = json!("symmetric");
    let r = evaluate(&p).unwrap();
    assert!((f(&r["gum"]["coverage_factor"]) / 164.55767348 - 1.0).abs() < 1e-8, "{}", r["gum"]["coverage_factor"]);
    let (lo, hi) = (f(&r["mcm"]["symmetric_interval"][0]), f(&r["mcm"]["symmetric_interval"][1]));
    // 200 000 trials: the quantile has a relative standard error of 2.6 %.
    assert!((hi / 164.55767348 - 1.0).abs() < 0.12 && (lo / -164.55767348 - 1.0).abs() < 0.12, "[{lo}, {hi}]");
    assert!(codes(&r, "mcm").contains(&"infinite_variance_input".to_string()));
}

/// Correlated inputs with finite degrees of freedom that nearly cancel: the Welch–Satterthwaite formula, which
/// does not hold for them (GUM G.4.1), gives u_c⁴(y)/Σ u_i⁴(y)/ν_i → 0. X1 − X2 with u = 0.1 (the standard
/// uncertainty of a Type A evaluation, GUM 4.2.3), ν = 5 and
/// r = 0.9 has u_c² = 0.002 and the formula value 0.1, for which the t-distribution has the coverage factor
/// 1.7 × 10¹². The value is not taken below one degree of freedom, with the warning, in both ways of rounding.
#[test]
fn correlated_inputs_that_cancel_do_not_give_less_than_one_degree_of_freedom() {
    let five = |m: f64| json!({"type": "t", "mean": m, "scale": 0.1, "dof": 5.0});
    for rounding in ["truncate", "exact"] {
        for (expression, r, uc) in [
            ("X1 - X2", 0.8, 0.004_f64.sqrt()),
            ("X1 - X2", 0.9, 0.002_f64.sqrt()),
            ("X1 - X2", 0.999999, 2e-8_f64.sqrt()),
            ("7*X1 - X2", 1.0, 0.6),
        ] {
            let mut p = without_mcm(project(expression, &[("X1", five(10.0)), ("X2", five(10.0))], &[("X1", "X2", r)]));
            p["analysis"]["gum"]["dof_rounding"] = json!(rounding);
            let res = evaluate(&p).unwrap();
            let (nu, k) = (f(&res["gum"]["effective_dof"]), f(&res["gum"]["coverage_factor"]));
            assert!((f(&res["gum"]["standard_uncertainty"]) / uc - 1.0).abs() < 1e-9, "{expression} r = {r}");
            assert!(nu >= 1.0, "{expression}, r = {r}, {rounding}: ν_eff = {nu}");
            assert!(k <= 12.706204736174698 + 1e-9, "{expression}, r = {r}, {rounding}: k = {k}");
            assert!(codes(&res, "gum").contains(&"welch_satterthwaite_correlated".to_string()));
        }
    }
    // Independent inputs are not affected: the formula gives 2ν = 10 for two equal contributions.
    let p = without_mcm(project("X1 - X2", &[("X1", five(10.0)), ("X2", five(10.0))], &[]));
    let res = evaluate(&p).unwrap();
    assert!((f(&res["gum"]["effective_dof"]) - 10.0).abs() < 1e-9, "{}", res["gum"]["effective_dof"]);
    // The bound follows an input that itself has less than one degree of freedom.
    let half = json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": 0.5});
    let mut p = without_mcm(project("X1", &[("X1", half)], &[]));
    p["analysis"]["gum"]["dof_rounding"] = json!("exact");
    let res = evaluate(&p).unwrap();
    assert!((f(&res["gum"]["effective_dof"]) - 0.5).abs() < 1e-12, "{}", res["gum"]["effective_dof"]);
}

/// The warning that the Monte Carlo standard uncertainty does not converge belongs to an output that inherits
/// the tails of the input. arctan of a Cauchy quantity is rectangular on (−π/2, π/2): its standard deviation,
/// π/√12, is finite, and the warning is not given. A product with a quantity whose estimate is zero does
/// inherit them, although it does not grow with the input at the estimates.
#[test]
fn a_model_that_bounds_a_heavy_tailed_input_is_not_flagged() {
    let flag = "infinite_variance_input".to_string();
    for model in ["atan(X1)", "X1 / (1 + X1^2)", "1 / (1 + exp(-X1))", "ln(1 + X1^2)"] {
        let r = evaluate(&project(model, &[("X1", t(1.0))], &[])).unwrap();
        assert!(!codes(&r, "mcm").contains(&flag), "{model}: {:?}", codes(&r, "mcm"));
    }
    let r = evaluate(&project("atan(X1)", &[("X1", t(1.0))], &[])).unwrap();
    let exact = std::f64::consts::PI / 12.0_f64.sqrt();
    assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.01);
    for (model, dof) in
        [("X1", 2.0), ("X1 * X2", 1.0), ("sqrt(1 + abs(X1))", 1.0), ("X1^2 + X2", 2.0), ("exp(X1 / 1e3)", 1.0)]
    {
        let inputs = [("X1", t(dof)), ("X2", normal(0.0, 1.0))];
        let mut p = project(model, &inputs, &[]);
        // The warning follows from the model, not from the sample: no trial is needed to show it.
        p["analysis"]["mcm"]["trials"] = json!(2000);
        match evaluate(&p) {
            Ok(r) => assert!(codes(&r, "mcm").contains(&flag), "{model}: {:?}", codes(&r, "mcm")),
            Err(e) => {
                assert!(e.contains("not finite") || e.contains("non-finite") || e.contains("overflow"), "{model}: {e}")
            }
        }
    }
    // √(1 + |X|) grows as |x|^(1/2): its variance is infinite for ν = 1 and finite for ν = 2.
    let r = evaluate(&project("sqrt(1 + abs(X1))", &[("X1", t(2.0))], &[])).unwrap();
    assert!(!codes(&r, "mcm").contains(&flag), "{:?}", codes(&r, "mcm"));
}

// ---------------------------------------------------------------------------
// Correlations: pairs given twice, cancellation, very large standard deviations
// ---------------------------------------------------------------------------

#[test]
fn a_correlation_pair_given_twice_with_different_values_is_an_error() {
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    for second in [("X1", "X2", -0.9), ("X2", "X1", -0.9)] {
        let e = error(&project("X1 + X2", &two, &[("X1", "X2", 0.9), second]));
        assert!(e.contains("invalid correlation") && e.contains("given twice"), "{e}");
        assert!(e.contains("0.9") && e.contains("-0.9"), "{e}");
    }
    // The same statement twice is one statement.
    let r = evaluate(&without_mcm(project("X1 + X2", &two, &[("X1", "X2", 0.9), ("X2", "X1", 0.9)]))).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) - 3.8_f64.sqrt()).abs() < 1e-12);
    // Several output quantities.
    let m = |second: f64| {
        json!({
            "format": "uncertainty-calculations/project",
            "version": 1,
            "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
            "multivariate": {
                "inputs": [{"name": "X1", "distribution": normal(1.0, 0.1)}, {"name": "X2", "distribution": normal(2.0, 0.1)}],
                "correlations": [{"a": "X1", "b": "X2", "r": 0.5}, {"a": "X2", "b": "X1", "r": second}],
                "outputs": [{"name": "Y1", "expression": "X1 + X2"}, {"name": "Y2", "expression": "X1 - X2"}],
            },
            "analysis": {"gum": {}, "mcm": null},
        })
    };
    assert!(refused(&m(0.2)).contains("given twice"), "{}", refused(&m(0.2)));
    assert!(evaluate(&m(0.5)).is_ok());
}

/// Y = X1 − X2 + X3 with r(X1, X2) = 1 and u(X3) = 10⁻⁹: the first two contributions cancel exactly, and the
/// third is the whole standard uncertainty. Summed in order, 1 + 1 + 10⁻¹⁸ − 2 loses it. The products of the
/// combined variance are formed and summed without rounding error, so that the result has its full digits and
/// needs no warning — also when the contributions that cancel are not the same floating-point number
/// (7 × 0.1 and 0.7).
#[test]
fn contributions_that_cancel_do_not_take_a_small_one_with_them() {
    let cancellation = "cancellation".to_string();
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1e-9))];
    let r = evaluate(&project("X1 - X2 + X3", &three, &[("X1", "X2", 1.0)])).unwrap();
    assert!((f(&r["gum"]["standard_uncertainty"]) / 1e-9 - 1.0).abs() < 1e-12, "{}", r["gum"]["standard_uncertainty"]);
    assert!((f(&r["gum"]["first_order_uncertainty"]) / 1e-9 - 1.0).abs() < 1e-12);
    assert!((f(&r["mcm"]["standard_uncertainty"]) / 1e-9 - 1.0).abs() < 0.01, "{}", r["mcm"]["standard_uncertainty"]);
    assert!(codes(&r, "gum").is_empty(), "{:?}", codes(&r, "gum"));
    for (model, s1, s2) in
        [("7 * X1 - X2 + X3", 0.1, 0.7), ("3 * X1 - X2 + X3", 0.1, 0.3), ("X1 - 49 * X2 + X3", 1.0, 1.0 / 49.0)]
    {
        let inputs = [("X1", normal(0.0, s1)), ("X2", normal(0.0, s2)), ("X3", normal(0.0, 1e-9))];
        let r = evaluate(&without_mcm(project(model, &inputs, &[("X1", "X2", 1.0)]))).unwrap();
        assert!(
            (f(&r["gum"]["standard_uncertainty"]) / 1e-9 - 1.0).abs() < 1e-9,
            "{model}: {}",
            r["gum"]["standard_uncertainty"]
        );
        assert!(codes(&r, "gum").is_empty(), "{model}: {:?}", codes(&r, "gum"));
    }
    // Without cancellation there is no such warning.
    let r = evaluate(&without_mcm(project("X1 + X2 + X3", &three, &[("X1", "X2", 0.5)]))).unwrap();
    assert!(!codes(&r, "gum").contains(&cancellation));
}

/// A correlation coefficient of ±1 with contributions that cancel is a valid input whatever the numbers: the
/// variance is the square of the difference of the contributions and cannot be negative. (Formed from rounded
/// products, it came out negative for about one such model in twenty, and the evaluation stopped with an
/// error.) What is left is zero, or the rounding of the contributions themselves, which the warning names.
#[test]
fn full_correlation_never_gives_a_negative_variance() {
    let cancellation = "cancellation".to_string();
    // (sensitivity, standard deviation) pairs with c1·s1 = c2·s2 in exact arithmetic.
    let cases = [
        (7.905655167855504, 1.8209619975119054, 2.7264328288034214, 5.2801218772063265),
        (3.0, 0.1, 1.0, 0.3),
        (7.0, 0.1, 1.0, 0.7),
        (1.1, 1.1, 1.21, 1.0),
        (1.0 / 3.0, 3.0, 1.0, 1.0),
        (0.37, 2.9, 2.9, 0.37),
        (1e-7, 3e9, 0.03, 1e4),
    ];
    for (c1, s1, c2, s2) in cases {
        let inputs = [("X1", normal(0.0, s1)), ("X2", normal(0.0, s2))];
        for (model, r12) in [(format!("{c1:e} * X1 - {c2:e} * X2"), 1.0), (format!("{c1:e} * X1 + {c2:e} * X2"), -1.0)]
        {
            let r = evaluate(&without_mcm(project(&model, &inputs, &[("X1", "X2", r12)]))).unwrap();
            let u = f(&r["gum"]["standard_uncertainty"]);
            assert!(u >= 0.0 && u <= 4.0 * f64::EPSILON * c1 * s1, "{model}: u = {u:e}");
            assert_eq!(codes(&r, "gum").contains(&cancellation), u > 0.0, "{model}: u = {u:e}");
            assert!((f(&r["gum"]["expanded_uncertainty"]) - 1.959963984540054 * u).abs() <= 1e-12 * u, "{model}");
        }
    }
    // Rounded coefficients that miss positive semi-definiteness in their last digit (accepted with the
    // tolerance of the matrix check): the variance is zero within what they say, with the warning.
    let three = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    let h = 0.5_f64.sqrt();
    let r = evaluate(&without_mcm(project(
        "X1 + X2 - 1.4142135623730951 * X3",
        &three,
        &[("X1", "X3", h), ("X2", "X3", h)],
    )));
    match r {
        Ok(r) => {
            let u = f(&r["gum"]["standard_uncertainty"]);
            assert!(u < 1e-7, "u = {u:e}");
            assert!(u == 0.0 || codes(&r, "gum").contains(&cancellation), "u = {u:e}: {:?}", codes(&r, "gum"));
        }
        Err(e) => panic!("a valid correlation matrix was refused: {e}"),
    }
}

/// r = 1 − 10⁻¹³ is not r = 1: X1 − X2 has the standard deviation √(2·10⁻¹³) = 4.47 × 10⁻⁷ in both methods.
/// The Monte Carlo method used to take the pivot 1 − r² = 2 × 10⁻¹³ of the Cholesky factor as zero.
#[test]
fn a_correlation_coefficient_close_to_one_is_not_taken_as_one() {
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    for (r_given, digits) in [(1.0 - 1e-12, 1e-3), (1.0 - 1e-13, 1e-2)] {
        let exact = (2.0_f64 * (1.0 - r_given)).sqrt();
        let r = evaluate(&project("X1 - X2", &two, &[("X1", "X2", r_given)])).unwrap();
        assert!((f(&r["gum"]["standard_uncertainty"]) / exact - 1.0).abs() < digits, "r = {r_given}");
        assert!(
            (f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.02,
            "r = {r_given}: {}",
            r["mcm"]["standard_uncertainty"]
        );
        assert!(codes(&r, "gum").contains(&"cancellation".to_string()), "r = {r_given}");
    }
}

/// Correlated inputs with standard deviations of 10⁷⁸: the variances (10¹⁵⁶) are in range, their product is not.
/// Y = 10⁻⁷⁸·(X1 + X2) with r = 0.5 has u = √3.
#[test]
fn correlated_inputs_with_very_large_and_very_small_standard_deviations_are_sampled() {
    // Beyond 10^±154 the product of two standard deviations is out of range, the standard deviations are not.
    for s in [1e77, 1e78, 1e120, 1e150, 1e160, 1e300, 1e-150, 1e-161, 1e-170, 1e-300] {
        let two = [("X1", normal(0.0, s)), ("X2", normal(0.0, s))];
        let r = evaluate(&project(&format!("{:e} * (X1 + X2)", 1.0 / s), &two, &[("X1", "X2", 0.5)])).unwrap();
        assert!((f(&r["gum"]["standard_uncertainty"]) / 3.0_f64.sqrt() - 1.0).abs() < 1e-12, "s = {s:e}");
        assert!((f(&r["mcm"]["standard_uncertainty"]) / 3.0_f64.sqrt() - 1.0).abs() < 0.01, "s = {s:e}");
    }
}

// ---------------------------------------------------------------------------
// The adaptive procedure and the number of trials
// ---------------------------------------------------------------------------

/// The adaptive procedure of JCGM 101 7.9.4 compares batches of 10 000 trials and needs two of them. A limit
/// below that is an error; a limit that it reaches without converging is never exceeded and is reported among
/// the warnings, where a program that reads the results looks.
#[test]
fn adaptive_procedure_respects_and_reports_its_limit() {
    let mut p = project("X1", &[("X1", normal(0.0, 1.0))], &[]);
    p["analysis"]["mcm"] = json!({"adaptive": {"ndig": 2, "max_trials": 1000}, "seed": 1});
    let e = error(&p);
    assert!(e.contains("max_trials") && e.contains("20000"), "{e}");
    for max in [20_000, 25_000, 50_000] {
        p["analysis"]["mcm"]["adaptive"]["max_trials"] = json!(max);
        let r = evaluate(&p).unwrap();
        assert!(f(&r["mcm"]["trials"]) <= max as f64, "max_trials = {max}: {}", r["mcm"]["trials"]);
        assert_eq!(r["mcm"]["converged"], json!(false), "max_trials = {max}");
        assert!(codes(&r, "mcm").contains(&"not_converged".to_string()), "{:?}", codes(&r, "mcm"));
    }
    // With enough trials it converges and says nothing.
    p["analysis"]["mcm"]["adaptive"] = json!({"ndig": 1, "max_trials": 10_000_000});
    let r = evaluate(&p).unwrap();
    assert_eq!(r["mcm"]["converged"], json!(true));
    assert!(!codes(&r, "mcm").contains(&"not_converged".to_string()));
    // The report says it once, in both languages.
    p["analysis"]["mcm"]["adaptive"] = json!({"ndig": 2, "max_trials": 20_000});
    for (lang, needle) in
        [(Lang::En, "did not reach the requested tolerance"), (Lang::Tr, "istenen toleransa ulaşmadı")]
    {
        let parsed = parse(&p.to_string()).unwrap();
        let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang, None);
        assert_eq!(text.matches(needle).count(), 1, "{lang:?}: {text}");
    }
}

/// The number of trials given on the command line replaces that of the project in every Monte Carlo
/// evaluation, the total global risks of a multicomponent conformity project included.
#[test]
fn trials_override_applies_to_the_multicomponent_risks() {
    let p = json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "multicomponent_conformity": {
            "unit": "%",
            "components": [
                {"name": "A", "prior_mean": 100, "prior_sd": 1, "lower": 95, "upper": 105},
                {"name": "B", "prior_mean": 100, "prior_sd": 1, "lower": 95, "upper": 105},
            ],
            "correlation": [[1, 0.5], [0.5, 1]],
            "u_relative": 0.02,
            "global_trials": 20000,
            "seed": 1,
        },
    });
    let parsed = parse(&p.to_string()).unwrap();
    let trials = |ov: &Overrides| {
        let r = results_json(&parsed, &run(&parsed, ov).unwrap());
        f(&r["multicomponent_conformity"]["global"]["trials"])
    };
    assert_eq!(trials(&Overrides::default()), 20000.0);
    assert_eq!(trials(&Overrides { trials: Some(1000), ..Overrides::default() }), 1000.0);
}

// ---------------------------------------------------------------------------
// The reported result
// ---------------------------------------------------------------------------

fn statement(p: &Value, lang: Lang) -> String {
    let parsed = parse(&p.to_string()).unwrap();
    report::reported_statements(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang).join(" ")
}

/// A reported expanded uncertainty is not below the laboratory's CMC (ILAC P14:09/2020, 5.5), also after
/// rounding: a CMC of 1.04 is reported as 1.1 with two significant digits, not as 1.0.
#[test]
fn the_cmc_is_not_undercut_by_rounding() {
    let mut p = without_mcm(project("X1", &[("X1", normal(1.0, 0.01))], &[]));
    for (cmc, reported) in [(1.04, "(1.0 ± 1.1)"), (1.06, "(1.0 ± 1.1)"), (1.0, "(1.0 ± 1.0)"), (0.25, "(1.00 ± 0.25)")]
    {
        p["reporting"] = json!({"cmc": {"expanded": cmc}});
        let s = statement(&p, Lang::En);
        assert!(s.contains(reported), "CMC {cmc}: {s}");
        assert_eq!(s.contains("rounded upwards"), cmc == 1.04, "CMC {cmc}: {s}");
    }
    // An evaluated U just above the CMC that the stated rule would round below it: U = 1.96 × 0.533 = 1.0447,
    // CMC 1.04; ordinary rounding gives 1.0.
    let mut p = without_mcm(project("X1", &[("X1", normal(1.0, 0.533))], &[]));
    p["reporting"] = json!({"cmc": {"expanded": 1.04}});
    let s = statement(&p, Lang::En);
    assert!(s.contains("± 1.1)") && s.contains("rounded upwards"), "{s}");
    // The CMC was not mentioned before in this statement (U is above it): the sentence names it and its value.
    assert!(s.contains("calibration and measurement capability (CMC), 1.04, so U is rounded upwards"), "{s}");
    let tr = statement(&p, Lang::Tr);
    assert!(tr.contains("(CMC), 1,04, altında") && tr.contains("yukarı yuvarlanmıştır"), "{tr}");
    // Without a CMC the stated rule alone decides.
    p["reporting"] = json!({});
    assert!(statement(&p, Lang::En).contains("± 1.0)"), "{}", statement(&p, Lang::En));
}

/// Where the CMC is reported, the reported U is not the combined standard uncertainty multiplied by k: the
/// statement says what it is and gives the evaluated expanded uncertainty, to which the coverage factor belongs.
/// The comparison with the Monte Carlo method is that of the evaluated interval, and its sentence names it.
#[test]
fn a_statement_with_the_cmc_says_what_the_reported_uncertainty_is() {
    // Five readings (ν = 4) and two corrections: u_c(y) = 0.560, U = 1.1; the Monte Carlo method gives u = 0.67.
    let mut p = project(
        "L_read + d_cal + d_res",
        &[
            ("L_read", json!({"type": "type_a", "observations": [1502, 1503, 1501, 1502, 1503]})),
            ("d_cal", normal(0.0, 0.3)),
            ("d_res", json!({"type": "rectangular", "value": 0.0, "half_width": 0.5})),
        ],
        &[],
    );
    p["model"]["output"]["unit"] = json!("mm");
    p["analysis"] = json!({"gum": {"coverage_factor": 2}, "mcm": {"trials": 200000, "seed": 1}});
    let plain = statement(&p, Lang::En);
    assert!(plain.contains("(1502.2 ± 1.1) mm, where the expanded uncertainty is the combined standard"), "{plain}");
    assert!(plain.contains("does not validate the interval y ± U: at least"), "{plain}");
    assert!(!plain.contains("CMC"), "{plain}");

    p["reporting"] = json!({"cmc": {"expanded": 2.0}});
    let s = statement(&p, Lang::En);
    assert!(s.contains("(1502.2 ± 2.0) mm, where the expanded uncertainty reported is the laboratory's"), "{s}");
    assert!(s.contains("(CMC): the evaluated expanded uncertainty, 1.1 mm — the combined standard uncertainty"), "{s}");
    assert!(s.contains("k = 2.00, corresponding to a coverage probability of approximately 95 % — is smaller"), "{s}");
    assert!(!s.contains("where the expanded uncertainty is the combined"), "{s}");
    assert!(s.contains("does not validate the interval y ± 1.1 mm of the evaluated expanded uncertainty: at"), "{s}");
    assert!(!s.contains("the interval y ± U:"), "{s}");
    let tr = statement(&p, Lang::Tr);
    assert!(tr.contains("(1502,2 ± 2,0) mm; raporlanan genişletilmiş belirsizlik laboratuvarın"), "{tr}");
    assert!(tr.contains("değerlendirilen genişletilmiş belirsizlik, 1,1 mm — birleşik standart"), "{tr}");
    assert!(tr.contains("değerlendirilen genişletilmiş belirsizliğin y ± 1,1 mm aralığını doğrulamamaktadır"), "{tr}");

    // A CMC below the evaluated U changes nothing.
    p["reporting"] = json!({"cmc": {"expanded": 0.5}});
    assert_eq!(statement(&p, Lang::En), plain);
}

/// An estimate beyond a bound of the measurand by more than U leaves no part of y ± U within the bounds: there
/// is no interval to give, and none with its lower end above its upper end is given.
#[test]
fn an_estimate_outside_a_bound_gives_no_inverted_interval() {
    let mut p = without_mcm(project("X1", &[("X1", normal(1.2, 0.01))], &[]));
    p["model"]["output"]["upper_bound"] = json!(1.0);
    let r = evaluate(&p).unwrap();
    let b = &r["bounded"];
    assert!(b["gum_interval"].is_null(), "{b}");
    assert_eq!((b["gum_outside"].clone(), b["estimate_outside"].clone()), (json!(true), json!(true)));
    let s = statement(&p, Lang::En);
    assert!(s.contains("(1.200 ± 0.020)") && s.contains("no part of the interval"), "{s}");
    assert!(!s.contains("+0.000"), "{s}");
    assert!(statement(&p, Lang::Tr).contains("hiçbir bölümü"));
    // An estimate just beyond the bound: part of y ± U is inside, and the interval is given as an interval.
    p["model"]["inputs"][0]["distribution"] = normal(1.01, 0.01);
    let r = evaluate(&p).unwrap();
    let (lo, hi) = (f(&r["bounded"]["gum_interval"][0]), f(&r["bounded"]["gum_interval"][1]));
    assert!(lo < hi && hi == 1.0 && (lo - (1.01 - 1.959963984540054 * 0.01)).abs() < 1e-12, "[{lo}, {hi}]");
    assert_eq!(r["bounded"]["gum_outside"], json!(false));
    let s = statement(&p, Lang::En);
    assert!(s.contains("(1.010 ± 0.020)") && s.contains("truncated at the bound") && !s.contains("+0.000"), "{s}");
    // An estimate inside the bounds keeps the notation y +U_U/−U_L.
    p["model"]["inputs"][0]["distribution"] = normal(0.99, 0.01);
    let s = statement(&p, Lang::En);
    assert!(s.contains("(0.990 +0.010/−0.020)"), "{s}");
}

/// A result of the GUM uncertainty framework that the Monte Carlo method does not validate says so where the
/// result is read: in the statement of the reported result, with the Monte Carlo result that the guide advises to
/// consider instead (JCGM 101:2008, 8.1.1 and 8.1.3), and among the warnings of the machine-readable results.
#[test]
fn a_result_that_is_not_validated_says_so() {
    let ratio = [
        ("a", normal(32.0, 0.5)),
        ("b", normal(0.9, 0.025)),
        ("c", json!({"type": "triangular", "lower": 0.265, "upper": 1.735})),
    ];
    let p = project("a * b / c", &ratio, &[]);
    let r = evaluate(&p).unwrap();
    assert_eq!(r["validation"]["validated"], json!(false));
    assert!(codes(&r, "gum").contains(&"not_validated".to_string()), "{:?}", codes(&r, "gum"));
    let s = statement(&p, Lang::En);
    assert!(s.contains("does not validate") && s.contains("JCGM 101:2008, 8.1.3"), "{s}");
    // What follows is the advice of the guide, in its words; the program does not turn it into a rule.
    assert!(
        s.contains("Consideration should then be given to using the Monte Carlo method instead (JCGM 101:2008, 8.1.1)")
    );
    let warning = r["gum"]["warnings"].as_array().unwrap().iter().find(|w| w["code"] == "not_validated").unwrap();
    assert!(warning["message"].as_str().unwrap().ends_with("consider using the Monte Carlo result instead (8.1.1)"));
    // The Monte Carlo result is given to the two significant digits of its standard uncertainty.
    let u = format!("standard uncertainty {:.0},", f(&r["mcm"]["standard_uncertainty"]));
    assert!(s.contains("estimate 32,") && s.contains(&u) && s.contains("95 % coverage interval ["), "{s}");
    assert!(statement(&p, Lang::Tr).contains("doğrulamamaktadır"));
    // A validated result has neither.
    let p = project("X1 + X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[]);
    let r = evaluate(&p).unwrap();
    assert_eq!(r["validation"]["validated"], json!(true));
    assert!(codes(&r, "gum").is_empty(), "{:?}", codes(&r, "gum"));
    assert!(!statement(&p, Lang::En).contains("validate"));
}

/// The comparison of the two methods is decided only where the Monte Carlo run determines the endpoints of its
/// interval well enough (JCGM 101:2008, 8.2). For a linear model with normal inputs the result of the GUM
/// uncertainty framework is exact: with a standard uncertainty of 9.7 the numerical tolerance for two digits is
/// 0.05, and 10⁶ trials leave a standard error of about 0.1 in the endpoints of the shortest interval. The
/// comparison used to turn out "not validated" for most seeds; it shows nothing, and says so.
#[test]
fn a_comparison_that_the_trials_do_not_decide_is_inconclusive() {
    let mut p = project("X1 + X2", &[("X1", normal(10.0, 7.0)), ("X2", normal(5.0, 6.7))], &[]);
    for seed in [1, 2, 3] {
        p["analysis"]["mcm"] = json!({"seed": seed});
        let r = evaluate(&p).unwrap();
        let v = &r["validation"];
        assert_eq!(v["verdict"], json!("inconclusive"), "seed {seed}: {v}");
        assert_eq!(v["validated"], json!(false));
        assert!((f(&v["tolerance"]) - 0.05).abs() < 1e-12 && v["tolerance_from"] == json!("mcm"), "{v}");
        // The standard errors of the endpoints: about 0.012 u(y) at 10⁶ trials for a normal output quantity.
        let (s_low, s_high) = (f(&v["s_low"]), f(&v["s_high"]));
        assert!(s_low > 0.05 && s_low < 0.3 && s_high > 0.05 && s_high < 0.3, "{v}");
        assert_eq!(f(&r["mcm"]["shortest_interval_se"][0]), s_low);
        assert_eq!(codes(&r, "gum"), ["validation_inconclusive"]);
    }
    // The statement of the result stays that of the GUM uncertainty framework; the report lists the open
    // comparison among its warnings, in both languages.
    assert!(!statement(&p, Lang::En).contains("validate"), "{}", statement(&p, Lang::En));
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    for (lang, verdict, warning) in [
        (Lang::En, ":** inconclusive (n_dig = 2", "does not show whether the coverage interval"),
        (Lang::Tr, ":** karar verilemedi (n_dig = 2", "geçerli olup olmadığını göstermemektedir"),
    ] {
        let text = report::markdown(&parsed, &e, lang, None);
        assert!(text.contains(verdict) && text.contains(warning), "{lang:?}: {text}");
    }
    // The endpoints of the probabilistically symmetric interval are better determined: the same trials decide
    // the comparison to one significant digit, and the adaptive procedure with the tolerance δ/5 of JCGM
    // 101:2008, 8.2, decides it to two.
    p["analysis"]["mcm"] = json!({"seed": 1, "interval": "symmetric", "validation_ndig": 1});
    let r = evaluate(&p).unwrap();
    assert_eq!(r["validation"]["verdict"], json!("validated"), "{}", r["validation"]);
    assert!(codes(&r, "gum").is_empty());
    assert_eq!(f(&r["mcm"]["symmetric_interval_se"][0]), f(&r["validation"]["s_low"]));
    let mut p = project("X1 + X2", &[("X1", normal(0.0, 0.6)), ("X2", normal(0.0, 0.8))], &[]);
    p["analysis"]["mcm"] = json!({"seed": 1, "interval": "symmetric", "adaptive": {"ndig": 2, "tolerance_divisor": 5}});
    let r = evaluate(&p).unwrap();
    let v = &r["validation"];
    assert_eq!((v["verdict"].clone(), v["validated"].clone()), (json!("validated"), json!(true)), "{v}");
    assert!(2.0 * f(&v["s_low"]).max(f(&v["s_high"])) <= f(&v["tolerance"]) / 5.0, "{v}");
    // Too few trials to estimate the standard errors of the endpoints of the shortest interval: nothing is shown.
    p["analysis"]["mcm"] = json!({"seed": 1, "trials": 15000});
    let r = evaluate(&p).unwrap();
    let v = &r["validation"];
    assert!(v["s_low"].is_null() && r["mcm"]["shortest_interval_se"].is_null(), "{v}");
    assert_eq!(v["verdict"], json!("inconclusive"));
    assert!(statement(&p, Lang::En).len() > 10);
    let parsed = parse(&p.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::En, None);
    assert!(text.contains("15000 trials are too few to estimate the standard errors"), "{text}");
}

/// A difference that is far beyond the tolerance is "not validated" whatever the seed, and the warning names the
/// endpoint that differs.
#[test]
fn a_failed_validation_names_the_endpoint_that_differs() {
    // Y = X² at x = 0.1 with u(x) = 1: the Monte Carlo interval starts at 0, about where y − U lies, and ends at 5.
    let mut p = project("X1^2", &[("X1", normal(0.1, 1.0))], &[]);
    for seed in [1, 2, 3] {
        p["analysis"]["mcm"]["seed"] = json!(seed);
        let r = evaluate(&p).unwrap();
        let v = &r["validation"];
        assert_eq!(v["verdict"], json!("not_validated"), "seed {seed}: {v}");
        assert!(f(&v["d_low"]) < f(&v["tolerance"]) && f(&v["d_high"]) > f(&v["tolerance"]), "{v}");
        let warning = r["gum"]["warnings"].as_array().unwrap().iter().find(|w| w["code"] == "not_validated").unwrap();
        let text = warning["message"].as_str().unwrap();
        assert!(text.contains("the latter is more than the numerical tolerance"), "{text}");
    }
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    // The report lists it among the warnings (it used to stand in the Monte Carlo section only).
    let text = report::markdown(&parsed, &e, Lang::Tr, None);
    let warnings = text.split("## Uyarılar").nth(1).unwrap_or_else(|| panic!("{text}"));
    assert!(warnings.contains("doğrulamamaktadır") && warnings.contains("bunlardan ikincisi"), "{warnings}");
    // The statement speaks of the interval y ± U, and of "at least one" endpoint.
    let s = statement(&p, Lang::En);
    assert!(s.contains("does not validate the interval y ± U: at least one of its endpoints differs"), "{s}");
}

/// The Monte Carlo result in a statement is given to the decimal place of two significant digits of its
/// standard uncertainty, the endpoints of the interval rounded in the ordinary way. A rectangular distribution
/// over [14.05, 114.05]: estimate 64.05, standard deviation 28.87, interval [16.55, 111.55]. The rule for the
/// estimate looks at the first discarded digit only and would give 16 for the lower endpoint.
#[test]
fn the_monte_carlo_result_in_a_statement_is_rounded_as_a_whole() {
    let mut p = project("X1", &[("X1", json!({"type": "rectangular", "lower": 14.05, "upper": 114.05}))], &[]);
    p["analysis"]["mcm"]["trials"] = json!(2_000_000);
    let s = statement(&p, Lang::En);
    assert!(
        s.contains("its result is: estimate 64, standard uncertainty 29, 95 % coverage interval [17, 112]."),
        "{s}"
    );
    let s = statement(&p, Lang::Tr);
    assert!(s.contains("tahmin 64, standart belirsizlik 29, %95 kapsam aralığı [17; 112]."), "{s}");
    // Negative numbers carry the minus sign, and a value that rounds to zero carries none.
    let p = project("X1 * X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[]);
    let s = statement(&p, Lang::En);
    assert!(s.contains("estimate 0.0, standard uncertainty 1.0, 95 % coverage interval [−2.2, 2.2]"), "{s}");
    assert!(!s.contains("-0.0") && !s.contains("−0.0") && !s.contains("[-"), "{s}");
}

/// The Monte Carlo interval in a statement carries the probability it was computed for. With the conventional
/// coverage probability of 95.45 % the sentence on y ± U says "approximately 95 %", and the Monte Carlo interval
/// is a 95.45 % interval, as the Monte Carlo section of the report says.
#[test]
fn the_monte_carlo_interval_in_a_statement_carries_its_own_probability() {
    let mut p = project("X1", &[("X1", json!({"type": "rectangular", "lower": 14.05, "upper": 114.05}))], &[]);
    p["analysis"]["gum"]["coverage_probability"] = json!(0.9545);
    p["analysis"]["mcm"]["trials"] = json!(2_000_000);
    let s = statement(&p, Lang::En);
    assert!(s.contains("a coverage probability of approximately 95 %."), "{s}");
    assert!(s.contains("standard uncertainty 29, 95.45 % coverage interval [16, 112]."), "{s}");
    let s = statement(&p, Lang::Tr);
    assert!(s.contains("yaklaşık %95 kapsam olasılığına") && s.contains("%95,45 kapsam aralığı [16; 112]."), "{s}");
}

/// An output quantity without a finite variance has no standard uncertainty to state or to form a tolerance from,
/// and one without an expectation has no estimate either (JCGM 101:2008, 6.4.9.4).
#[test]
fn a_statement_gives_no_moment_that_does_not_exist() {
    // ν = 1.5: an expectation but no variance. The tolerance comes from u_c(y), the scale of the t-distribution.
    let p = project("X1", &[("X1", json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": 1.5}))], &[]);
    let r = evaluate(&p).unwrap();
    let v = &r["validation"];
    assert_eq!((v["tolerance_from"].clone(), f(&v["tolerance"])), (json!("gum"), 0.5), "{v}");
    assert_eq!(v["verdict"], json!("not_validated"));
    let s = statement(&p, Lang::En);
    assert!(s.contains("its result is: estimate 0.0, 95 % coverage interval [−6.1, 6.1] (no standard uncertainty is"));
    assert!(s.contains("the output quantity has no finite variance") && !s.contains("standard uncertainty 1"), "{s}");
    // The warning that the variance does not exist is not accompanied by one that asks for more trials.
    assert_eq!(codes(&r, "mcm"), ["infinite_variance_input"]);
    // ν = 0.5: neither. The warning says so, and the report marks both numbers of the Monte Carlo section.
    let p = project("X1", &[("X1", json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": 0.5}))], &[]);
    let r = evaluate(&p).unwrap();
    assert_eq!(codes(&r, "mcm"), ["infinite_variance_input"]);
    let message = r["mcm"]["warnings"][0]["message"].as_str().unwrap();
    assert!(
        message.contains("neither an expectation nor a finite variance") && message.contains("median"),
        "{message}"
    );
    let parsed = parse(&p.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::En, None);
    // The mean, the standard deviation and the half-width about the mean are marked; the median is given.
    assert_eq!(text.matches("does not converge and is not to be reported").count(), 3, "{text}");
    assert!(text.contains("\n- Median: ") && !text.contains("U/u"), "{text}");
    // With an expectation but no variance the half-width about the estimate stands, without the ratio U/u.
    let p = project("X1", &[("X1", json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": 1.5}))], &[]);
    let parsed = parse(&p.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::En, None);
    assert_eq!(text.matches("does not converge and is not to be reported").count(), 1, "{text}");
    assert!(!text.contains("U/u") && !text.contains("\n- Median: "), "{text}");
    // A model that bounds the input restores both.
    let p = project("atan(X1)", &[("X1", json!({"type": "t", "mean": 0.0, "scale": 1.0, "dof": 0.5}))], &[]);
    let r = evaluate(&p).unwrap();
    assert!(codes(&r, "mcm").is_empty(), "{:?}", codes(&r, "mcm"));
    assert_eq!(r["validation"]["tolerance_from"], json!("mcm"));
}

/// An estimate outside the physical bounds of the measurand: y ± U is no result for it. The statement gives the
/// Monte Carlo result restricted to the bounds where there is one and says that there is none otherwise; the
/// machine-readable results carry a warning.
#[test]
fn an_estimate_outside_the_bounds_is_a_warning_with_the_restricted_result() {
    let mut p = project("X1", &[("X1", normal(1.01, 0.01))], &[]);
    p["model"]["output"]["upper_bound"] = json!(1.0);
    let r = evaluate(&p).unwrap();
    assert!(codes(&r, "gum").contains(&"estimate_outside_bounds".to_string()), "{:?}", codes(&r, "gum"));
    let s = statement(&p, Lang::En);
    assert!(
        s.contains("truncated at the bound it crosses: [0.990, 1.000]")
            && s.contains("consideration should be given to reporting the Monte Carlo result restricted to the bounds")
            && s.contains("estimate 0.9948, standard uncertainty 0.0045, 95 % coverage interval [0.98"),
        "{s}"
    );
    let s = statement(&p, Lang::Tr);
    assert!(s.contains("raporlanması değerlendirilmelidir") && s.contains("[0,990; 1,000]"), "{s}");
    // Without a Monte Carlo evaluation the statement does not point to a result that is not there.
    let q = without_mcm(p.clone());
    let s = statement(&q, Lang::En);
    assert!(s.contains("a Monte Carlo result restricted to the bounds, which this evaluation does not have"), "{s}");
    let r = evaluate(&q).unwrap();
    let w = r["gum"]["warnings"].as_array().unwrap().iter().find(|w| w["code"] == "estimate_outside_bounds").unwrap();
    assert!(w["message"].as_str().unwrap().contains("run the Monte Carlo method"), "{w}");
    // A result that is also not validated gives the restricted Monte Carlo result once, in that sentence.
    let mut p = project("X1^2", &[("X1", normal(0.1, 1.0))], &[]);
    p["model"]["output"]["lower_bound"] = json!(0.0);
    let s = statement(&p, Lang::En);
    assert!(s.contains("its result, restricted to the physical bounds, is: estimate 1.0, standard uncertainty 1.4,"));
    assert_eq!(s.matches("standard uncertainty 1.4").count(), 1, "{s}");
    // Bounds that the Monte Carlo values do not reach are an error that names the bound given.
    let mut p = project("X1", &[("X1", normal(1.2, 0.01))], &[]);
    p["model"]["output"]["upper_bound"] = json!(1.0);
    let e = error(&p);
    assert!(e.contains("model.output.upper_bound") && e.contains("none of the 200000 Monte Carlo values"), "{e}");
    assert!(!e.contains("lower_bound"), "{e}");
    p["model"]["output"]["lower_bound"] = json!(0.0);
    let e = error(&p);
    assert!(e.contains("model.output.lower_bound, model.output.upper_bound") && e.contains("the bounds"), "{e}");
}

// ---------------------------------------------------------------------------
// Conformity assessment: limits far from zero
// ---------------------------------------------------------------------------

/// The global risks depend on the differences between the limits, the process PDF and the measured values, not
/// on where they lie. With the upper limit at the mean b of a normal process PDF (s.d. 1) and u = 0.1,
/// R_C = R_P = arctan(u/s)/(2π) for every b, and a 1 kg weight with limits of ±0.5 mg has the same risks stated
/// in kilograms as stated as deviations from the nominal value.
#[test]
fn global_risks_do_not_depend_on_the_distance_of_the_limits_from_zero() {
    let exact = (0.1_f64).atan() / (2.0 * std::f64::consts::PI);
    for b in [0.0, 1.0, -1e6, 1e9, 6e9, -6e9] {
        let p = conformity(json!({
            "quantity": "Y", "upper": b, "u": 0.1,
            "process": {"distribution": "normal", "mean": b, "sd": 1.0},
        }));
        let r = evaluate(&p).unwrap();
        let g = &r["conformity"]["global"];
        for k in ["consumer_risk", "producer_risk"] {
            assert!((f(&g[k]) / exact - 1.0).abs() < 1e-9, "b = {b:e}: {k} = {}", g[k]);
        }
    }
    let weight = |lower: f64, upper: f64, mean: f64| {
        let p = conformity(json!({
            "quantity": "m", "lower": lower, "upper": upper, "u": 1e-7,
            "process": {"distribution": "normal", "mean": mean, "sd": 2e-7},
        }));
        let r = evaluate(&p).unwrap();
        (f(&r["conformity"]["global"]["consumer_risk"]), f(&r["conformity"]["global"]["producer_risk"]))
    };
    let (kilograms, deviations) = (weight(0.9999995, 1.0000005, 1.0), weight(-5e-7, 5e-7, 0.0));
    assert!((kilograms.0 / deviations.0 - 1.0).abs() < 1e-8 && (kilograms.1 / deviations.1 - 1.0).abs() < 1e-8);
    assert!((deviations.0 - 0.003_653_028_84).abs() < 1e-11, "{deviations:?}");
}

/// A number of the project file is read with about sixteen significant digits. Further than 2⁻¹⁶/ε = 6.9 × 10¹⁰
/// measurement uncertainties from zero it no longer carries the uncertainty: the limit, the mean of the process
/// PDF or a measured value would be rounded on reading by an amount that counts, without any sign. Such numbers
/// are refused by name, with the remedy where there is one; so is a limit that far from the mean of the process
/// PDF, for which the quadrature has no digits left.
#[test]
fn conformity_numbers_that_do_not_carry_the_measurement_uncertainty_are_refused() {
    let global =
        |upper: f64, process: Value| conformity(json!({"quantity": "Y", "upper": upper, "u": 0.1, "process": process}));
    let normal = |mean: f64, sd: f64| json!({"distribution": "normal", "mean": mean, "sd": sd});
    let restate = "relative to a value near them (for example as deviations from the nominal value)";
    // The limit as given: 10¹¹, 10¹² and 10¹⁶ u from zero, with the process PDF beside it.
    for b in [1e10, 1e11, 1e15] {
        let e = error_of(&global(b, normal(b, 1.0)));
        assert!(e.starts_with("input 'conformity': unsupported: conformity: the upper tolerance limit "), "{e}");
        assert!(e.contains("from zero, where floating-point numbers no longer carry the uncertainty"), "{e}");
        assert!(e.contains(restate), "{e}");
    }
    let e = error_of(&global(1e16 + 2.0, normal(1e16, 1.0)));
    assert!(e.contains("the upper tolerance limit 10000000000000002 lies 1.0 × 10¹⁷ measurement uncertainties"), "{e}");
    // The threshold: 6.8 × 10¹⁰ u is evaluated, 6.9 × 10¹⁰ u is not.
    assert!(evaluate(&global(6.8e9, normal(6.8e9, 1.0))).is_ok());
    assert!(error_of(&global(6.9e9, normal(6.9e9, 1.0))).contains("6.9 × 10¹⁰ measurement uncertainties"));
    // The mean of the process PDF, when it is the larger number.
    let e = error_of(&global(5.0, normal(-1e12, 1e12)));
    assert!(e.contains("the mean of the process PDF -1000000000000 lies 1.0 × 10¹³ measurement uncertainties"), "{e}");
    // A limit that far from the mean, both near zero in the sense above: not possible; the two conditions meet
    // where the limit and the mean have opposite signs.
    let e = error_of(&global(5e9, normal(-5e9, 1e10)));
    assert!(e.contains("the upper tolerance limit 5000000000 lies 1.0 × 10¹¹ measurement uncertainties"), "{e}");
    assert!(e.contains("from the mean of the process PDF, too far for floating-point numbers to resolve"), "{e}");
    // A lognormal process PDF is tied to zero: there is nothing to restate.
    let lognormal = |meanlog: f64| json!({"distribution": "lognormal", "meanlog": meanlog, "sdlog": 0.1});
    let e = error_of(&global(1e10, lognormal(23.0)));
    assert!(e.contains("this process PDF is tied to zero") && !e.contains(restate), "{e}");
    assert!(evaluate(&global(1e7, lognormal(16.1))).is_ok());
    // It is integrated on a logarithmic axis, which has fewer digits for a large number: 6 × 10⁹ u from zero.
    let e = error_of(&global(6e8, lognormal(20.2)));
    assert!(e.contains("on the logarithmic axis on which a lognormal process PDF is integrated"), "{e}");
    // A measured value of a specific risk with a prior, and the acceptance limits, are numbers of the same kind.
    let p = conformity(json!({
        "quantity": "Y", "upper": 1e11 + 1.0, "posterior": true,
        "results": [{"name": "a", "value": 1e11, "u": 0.1}],
        "process": {"distribution": "normal", "mean": 1e11, "sd": 1.0},
    }));
    let e = error_of(&p);
    assert!(e.contains("lies 1.0 × 10¹² measurement uncertainties (u = 0.1) from zero"), "{e}");
}

fn error_of(p: &Value) -> String {
    match evaluate(p) {
        Err(e) => e,
        Ok(r) => panic!("an error was expected, got {r}"),
    }
}

// ---------------------------------------------------------------------------
// Several output quantities (JCGM 102)
// ---------------------------------------------------------------------------

fn several(
    inputs: &[(&str, Value)],
    correlations: &[(&str, &str, f64)],
    outputs: &[(&str, &str)],
    mcm: Value,
) -> Value {
    json!({
        "format": "uncertainty-calculations/project",
        "version": 1,
        "metadata": {"id": "robustness", "title": {"en": "robustness", "tr": "dayanıklılık"}},
        "multivariate": {
            "inputs": inputs.iter().map(|(n, d)| json!({"name": n, "distribution": d})).collect::<Vec<_>>(),
            "correlations": correlations.iter().map(|(a, b, r)| json!({"a": a, "b": b, "r": r})).collect::<Vec<_>>(),
            "outputs": outputs.iter().map(|(n, e)| json!({"name": n, "expression": e})).collect::<Vec<_>>(),
        },
        "analysis": {"gum": {}, "mcm": mcm},
    })
}

/// Output quantities that depend on each other have a covariance matrix without an inverse, which defines no
/// hyper-ellipsoid (JCGM 102:2011, 9.4.2.3 note 2). The results say so in one way everywhere: no coverage factor
/// k_p, no comparison of it, no area of a smallest region; the hyper-rectangle decides the validation.
#[test]
fn dependent_output_quantities_have_no_ellipsoid_anywhere() {
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let mcm = json!({"trials": 200000, "seed": 1, "validation_ndig": 1});
    let p = several(&two, &[], &[("Y1", "X1 + X2"), ("Y2", "2 * X1 + 2 * X2")], mcm.clone());
    let r = evaluate(&p).unwrap();
    let m = &r["multivariate"];
    assert!(m["gum"]["k_ellipsoid"].is_null() && m["mcm"]["k_ellipsoid"].is_null(), "{}", m["gum"]);
    assert!(m["mcm"]["smallest_region_area"].is_null(), "{}", m["mcm"]["smallest_region_area"]);
    let v = &m["validation"];
    assert!(v["ellipsoid"].is_null() && v["kappa_p"].is_null() && v["d_kp"].is_null(), "{v}");
    assert_eq!((v["rectangle"].clone(), v["verdict"].clone()), (json!("validated"), json!("validated")), "{v}");
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    let text = report::markdown(&parsed, &e, Lang::En, None);
    assert_eq!(text.matches("not defined: the covariance matrix of the output quantities is singular").count(), 3);
    assert!(!text.contains("| k_p |") && text.contains("| k_q |") && !text.contains("smallest coverage region"));
    let none = "(the covariance matrix of the output quantities is singular: no hyper-ellipsoid)";
    assert!(text.contains(&format!("k_q = 2.24 {none}")) && text.contains("(GUM)"), "{text}");
    // A covariance matrix that is singular for one method only: Y1 = X1² at zero has no standard uncertainty by
    // the law of propagation, so the GUM uncertainty framework defines no hyper-ellipsoid; the Monte Carlo
    // method, whose results are the ones stated, does.
    let p = several(&two, &[], &[("Y1", "X1^2"), ("Y2", "X1 + X2")], mcm.clone());
    let r = evaluate(&p).unwrap();
    let m = &r["multivariate"];
    assert!(m["gum"]["k_ellipsoid"].is_null() && f(&m["mcm"]["k_ellipsoid"]) > 2.5, "{}", m["mcm"]);
    assert!(m["validation"]["ellipsoid"].is_null() && m["validation"]["verdict"] == json!("not_validated"));
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    let text = report::markdown(&parsed, &e, Lang::En, None);
    assert_eq!(text.matches("not defined: the covariance matrix of the output quantities is singular").count(), 2);
    let refuted = "(GUM; not validated by the Monte Carlo method, whose results follow)";
    assert!(text.contains(&format!("**Reported result:** Y1 = 0, u(Y1) = 0 {refuted}")), "{text}");
    assert!(text.contains(&format!("95 % coverage region {refuted}: hyper-rectangle")) && text.contains(none));
    assert!(text.contains("**Reported result:** Y1 = 1.00, u(Y1) = 1.4 (MCM)"), "{text}");
    assert!(text.contains("**Reported result:** 95 % coverage region (MCM): hyper-ellipsoid"), "{text}");
    // Independent outputs have all of it.
    let p = several(&two, &[], &[("Y1", "X1 + X2"), ("Y2", "X1 - X2")], mcm);
    let r = evaluate(&p).unwrap();
    let m = &r["multivariate"];
    assert!((f(&m["gum"]["k_ellipsoid"]) - 2.447_746_830_680_816).abs() < 1e-12);
    assert_eq!(m["validation"]["ellipsoid"], json!("validated"));
    assert!(f(&m["mcm"]["smallest_region_area"]) > 30.0);
}

/// The comparison of the two methods for several output quantities allows for the standard errors of the Monte
/// Carlo results too (JCGM 102:2011, 8.3 note 3). With standard uncertainties of 9.7 the tolerance for two
/// digits is 0.05, and 200 000 trials leave a standard error of 0.02 in the estimates: nothing is shown, the
/// table marks the open comparisons, and the results of the GUM uncertainty framework stand, with a warning —
/// as for one output quantity.
#[test]
fn a_comparison_of_several_outputs_that_the_trials_do_not_decide_is_inconclusive() {
    let inputs = [("X1", normal(0.0, 7.0)), ("X2", normal(0.0, 7.0)), ("X3", normal(0.0, 6.7))];
    let outputs = [("Y1", "X1 + X3"), ("Y2", "X2 + X3")];
    let p = several(&inputs, &[], &outputs, json!({"trials": 200000, "seed": 1}));
    let r = evaluate(&p).unwrap();
    let v = &r["multivariate"]["validation"];
    assert_eq!(v["verdict"], json!("inconclusive"), "{v}");
    assert_eq!((v["ellipsoid_validated"].clone(), v["rectangle_validated"].clone()), (json!(false), json!(false)));
    let se = f(&v["standard_errors"]["estimate"][0]);
    assert!((se / (9.69 / 200000.0_f64.sqrt()) - 1.0).abs() < 0.3, "{se}");
    let warnings = r["multivariate"]["gum"]["warnings"].as_array().unwrap();
    assert_eq!(warnings.len(), 1, "{warnings:?}");
    assert!(warnings[0]["output"].is_null() && warnings[0]["code"] == json!("validation_inconclusive"));
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    for (lang, word, warning) in [
        (Lang::En, "inconclusive", "does not show whether the results of the GUM uncertainty framework are valid"),
        (Lang::Tr, "karar verilemedi", "geçerli olup olmadığını göstermemektedir"),
    ] {
        let text = report::markdown(&parsed, &e, lang, None);
        assert!(text.contains(&format!("≤ k_p²: {word}")) && text.contains(warning), "{lang:?}: {text}");
        assert!(text.contains(" | ? |") && text.contains("(GUM)") && !text.contains("(MCM)"), "{lang:?}: {text}");
    }
    // Ten times the trials decide it, and the results of the GUM uncertainty framework are stated.
    let p = several(&inputs, &[], &outputs, json!({"trials": 2000000, "seed": 1, "validation_ndig": 1}));
    let r = evaluate(&p).unwrap();
    assert_eq!(r["multivariate"]["validation"]["verdict"], json!("validated"));
    assert!(r["multivariate"]["gum"]["warnings"].as_array().unwrap().is_empty());
    let parsed = parse(&p.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::En, None);
    assert!(text.contains("(GUM)") && !text.contains(" | ? |") && !text.contains("## Warnings"), "{text}");
    // A difference beyond its tolerance is named, and the Monte Carlo results are stated beside the others.
    let a = 3.0 * 3.0_f64.sqrt();
    let wide = [
        ("X1", normal(0.0, 1.0)),
        ("X2", normal(0.0, 1.0)),
        ("X3", json!({"type": "rectangular", "lower": -a, "upper": a})),
    ];
    let p = several(&wide, &[], &outputs, json!({"trials": 200000, "seed": 1}));
    let r = evaluate(&p).unwrap();
    let w = &r["multivariate"]["gum"]["warnings"][0];
    assert_eq!(w["code"], json!("not_validated"));
    let message = w["message"].as_str().unwrap();
    assert!(
        message.contains("exceed the numerical tolerances for n_dig = 2 in k_p, k_q (JCGM 102:2011, 8.3)"),
        "{message}"
    );
    let parsed = parse(&p.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::Tr, None);
    let refuted = "(GUM; Monte Carlo yöntemiyle doğrulanmamıştır, o yöntemin sonuçları aşağıdadır)";
    assert_eq!((text.matches(refuted).count(), text.matches("(MCM)").count()), (3, 3), "{text}");
}

/// The covariance matrix of several output quantities is formed as the standard uncertainty of one: products
/// and sums without rounding error. Y1 = X1 − X2 + X3 with r(X1, X2) = 1 keeps u(X3) = 10⁻⁹, the matrix is
/// symmetric, and full correlation never leaves a negative variance.
#[test]
fn covariance_of_several_outputs_survives_cancellation() {
    let inputs = [("X1", normal(0.0, 0.1)), ("X2", normal(0.0, 0.7)), ("X3", normal(0.0, 1e-9))];
    let p = several(&inputs, &[("X1", "X2", 1.0)], &[("Y1", "7 * X1 - X2 + X3"), ("Y2", "X1 + X2")], Value::Null);
    let r = evaluate(&p).unwrap();
    let g = &r["multivariate"]["gum"];
    assert!((f(&g["standard_uncertainties"][0]) / 1e-9 - 1.0).abs() < 1e-9, "{}", g["standard_uncertainties"]);
    assert!((f(&g["standard_uncertainties"][1]) / 0.8 - 1.0).abs() < 1e-15);
    assert_eq!(g["covariance"][0][1], g["covariance"][1][0]);
    let p = several(&inputs[..2], &[("X1", "X2", 1.0)], &[("Y1", "7 * X1 - X2"), ("Y2", "X1 + X2")], Value::Null);
    let r = evaluate(&p).unwrap();
    let g = &r["multivariate"]["gum"];
    let u = f(&g["standard_uncertainties"][0]);
    assert!(f(&g["covariance"][0][0]) >= 0.0 && u < 1e-15, "u = {u:e}");
    assert_eq!(g["covariance"][0][1], g["covariance"][1][0]);
}

/// The law of propagation for several output quantities (JCGM 102:2011, 6.2) is of the first order. What it
/// cannot see is found for each output of an explicit model as for a model with one output quantity, and named
/// with the output. An implicit model has no expression for its outputs: it is solved one standard uncertainty
/// away from the estimates and compared with its sensitivity coefficients.
#[test]
fn several_outputs_carry_the_warnings_of_the_law_of_propagation() {
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let warned = |p: &Value| -> Vec<(String, String)> {
        let r = evaluate(p).unwrap();
        r["multivariate"]["gum"]["warnings"]
            .as_array()
            .unwrap()
            .iter()
            .map(|w| (w["output"].as_str().unwrap().to_string(), w["code"].as_str().unwrap().to_string()))
            .collect()
    };
    let pair = |output: &str, code: &str| (output.to_string(), code.to_string());
    // Y1 = X1² at x1 = 0: u(Y1) = 0 by the first-order law, with the warning; Y2 is linear.
    let p = several(&two, &[], &[("Y1", "X1^2"), ("Y2", "X1 + X2")], Value::Null);
    assert_eq!(warned(&p), [pair("Y1", "zero_sensitivity")]);
    let r = evaluate(&p).unwrap();
    assert_eq!(f(&r["multivariate"]["gum"]["standard_uncertainties"][0]), 0.0);
    let message = r["multivariate"]["gum"]["warnings"][0]["message"].as_str().unwrap();
    assert!(message.starts_with("Y1: ") && message.ends_with("use the Monte Carlo method"), "{message}");
    assert!(!message.contains("enable the higher-order terms"), "{message}");
    for (lang, needle, unwanted) in [
        (Lang::En, "Y1: the sensitivity coefficient of X1 is zero", "enable the"),
        (Lang::Tr, "Y1: X1 için duyarlılık katsayısı", "etkinleştiriniz"),
    ] {
        let parsed = parse(&p.to_string()).unwrap();
        let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang, None);
        assert!(text.contains(needle) && !text.contains(unwanted), "{lang:?}: {text}");
    }
    // Terms of the third order, a kink at the estimate, and linear outputs.
    assert_eq!(
        warned(&several(&two, &[], &[("Y1", "X1 + X2"), ("Y2", "X1^2 * X2")], Value::Null)),
        [pair("Y2", "beyond_second_order")]
    );
    assert_eq!(
        warned(&several(&two, &[], &[("Y1", "abs(X1)"), ("Y2", "X1 - X2")], Value::Null)),
        [pair("Y1", "unseen_dependence")]
    );
    assert!(warned(&several(&two, &[], &[("Y1", "X1 + X2"), ("Y2", "X1 - 3 * X2")], Value::Null)).is_empty());
    let off = [("X1", normal(3.0, 0.2)), ("X2", normal(5.0, 0.1))];
    assert!(
        warned(&several(&off, &[("X1", "X2", 0.5)], &[("Y1", "X1 * X2"), ("Y2", "X1 / X2")], Value::Null)).is_empty()
    );
    // The same outputs as an implicit model, h1 = Y1 − X1², h2 = Y2 − X1 − X2: no expression to differentiate
    // twice, so the outputs are solved one standard uncertainty away. Y1 = 1 there, its coefficients give 0.
    let as_implicit =
        |inputs: &[(&str, Value)], correlations: &[(&str, &str, f64)], equations: &[(&str, &str, f64)]| {
            let outputs: Vec<(&str, &str)> = equations.iter().map(|(n, e, _)| (*n, *e)).collect();
            let mut p = several(inputs, correlations, &outputs, Value::Null);
            p["multivariate"]["implicit"] = json!(true);
            for (k, (_, _, start)) in equations.iter().enumerate() {
                p["multivariate"]["outputs"][k]["start"] = json!(start);
            }
            p
        };
    let implicit = as_implicit(&two, &[], &[("Y1", "Y1 - X1^2", 0.0), ("Y2", "Y2 - X1 - X2", 0.0)]);
    assert_eq!(warned(&implicit), [pair("Y1", "not_linear")]);
    let r = evaluate(&implicit).unwrap();
    assert_eq!(f(&r["multivariate"]["gum"]["standard_uncertainties"][0]), 0.0);
    let message = r["multivariate"]["gum"]["warnings"][0]["message"].as_str().unwrap();
    assert!(
        message.starts_with("Y1: the output quantity differs by 1.000 (while its standard uncertainty is zero)")
            && message.contains("when X1 varies by one standard uncertainty")
            && message.ends_with("use the Monte Carlo method"),
        "{message}"
    );
    let parsed = parse(&implicit.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::Tr, None);
    assert!(text.contains("Y1: X1 bir standart belirsizlik kadar değiştiğinde çıktı büyüklüğü"), "{text}");
    assert!(text.contains("standart belirsizliği ise sıfır"), "{text}");
    // Third-order terms in two inputs together (Y2 = X1²·X2), which no single input shows.
    assert_eq!(
        warned(&as_implicit(&two, &[], &[("Y1", "Y1 - X1 - X2", 0.0), ("Y2", "Y2 - X1^2 * X2", 0.0)])),
        [pair("Y2", "not_linear")]
    );
    // Implicit models that are linear, or close to linear over the uncertainties, are not flagged: the two
    // equations 2·Y1 + Y2 = X1 and Y1 − Y2 = X2, and Y1² = X1, Y1·Y2 = X2 at x = (9, 6) with small uncertainties.
    assert!(warned(&as_implicit(&two, &[], &[("Y1", "2 * Y1 + Y2 - X1", 0.0), ("Y2", "Y1 - Y2 - X2", 0.0)])).is_empty());
    let near = [("X1", normal(9.0, 0.03)), ("X2", normal(6.0, 0.02))];
    assert!(warned(&as_implicit(
        &near,
        &[("X1", "X2", 0.3)],
        &[("Y1", "Y1^2 - X1", 2.5), ("Y2", "Y1 * Y2 - X2", 1.5)]
    ))
    .is_empty());
    // The same equations with a standard uncertainty of X1 that is a third of its estimate: Y1 = √X1 is curved.
    let wide = [("X1", normal(9.0, 3.0)), ("X2", normal(6.0, 0.02))];
    let found = warned(&as_implicit(&wide, &[], &[("Y1", "Y1^2 - X1", 2.5), ("Y2", "Y1 * Y2 - X2", 1.5)]));
    assert_eq!(found, [pair("Y1", "not_linear"), pair("Y2", "not_linear")]);
    // Contributions that cancel, in an implicit model: Y1 = 7·X1 − X2 with r = 1, u(X1) = 0.1 and u(X2) = 0.7.
    // 7 × 0.1 is not 0.7 in binary, and what is left is the rounding of the contributions.
    let cancel = [("X1", normal(0.0, 0.1)), ("X2", normal(0.0, 0.7))];
    let found = warned(&as_implicit(&cancel, &[("X1", "X2", 1.0)], &[("Y1", "Y1 - 7 * X1 + X2", 0.0)]));
    assert_eq!(found, [pair("Y1", "cancellation")]);
}

/// What `kapsam run --strict` takes as a signal, for one and for several output quantities.
#[test]
fn signals_name_warnings_and_a_failed_validation() {
    let signals = |p: &Value| -> Vec<&'static str> {
        let parsed = parse(&p.to_string()).unwrap();
        let e = run(&parsed, &Overrides::default()).unwrap();
        uncertainty_project::signals(&e).into_iter().map(|(code, _)| code).collect()
    };
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    assert!(signals(&project("X1 + X2", &two, &[])).is_empty());
    assert_eq!(signals(&project("X1 * X2", &two, &[])), ["zero_sensitivity", "not_validated"]);
    assert_eq!(signals(&without_mcm(project("X1 * X2", &two, &[]))), ["zero_sensitivity"]);
    assert!(signals(&project("X1", &[("X1", t(2.0))], &[])).contains(&"infinite_variance_input"));
    // JCGM 102:2011, 9.2: Y1 = X1 + X3, Y2 = X2 + X3. With normal inputs the coverage regions of the GUM
    // uncertainty framework are validated; with a rectangular X3 of standard deviation 3 they are not.
    let mcm = json!({"trials": 200000, "seed": 1});
    let outputs = [("Y1", "X1 + X3"), ("Y2", "X2 + X3")];
    let normal3 = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0)), ("X3", normal(0.0, 1.0))];
    assert!(signals(&several(&normal3, &[], &outputs, mcm.clone())).is_empty());
    let a = 3.0 * 3.0_f64.sqrt();
    let wide = [
        ("X1", normal(0.0, 1.0)),
        ("X2", normal(0.0, 1.0)),
        ("X3", json!({"type": "rectangular", "lower": -a, "upper": a})),
    ];
    assert_eq!(signals(&several(&wide, &[], &outputs, mcm)), ["not_validated"]);
    // A comparison that the trials do not decide, and an estimate outside the bounds of the measurand.
    let mut open = project("X1 + X2", &[("X1", normal(10.0, 7.0)), ("X2", normal(5.0, 6.7))], &[]);
    open["analysis"]["mcm"] = json!({"trials": 200000, "seed": 1});
    assert_eq!(signals(&open), ["validation_inconclusive"]);
    let mut outside = without_mcm(project("X1", &[("X1", normal(1.01, 0.01))], &[]));
    outside["model"]["output"]["upper_bound"] = json!(1.0);
    assert_eq!(signals(&outside), ["estimate_outside_bounds"]);
    assert!(signals(&several(&wide, &[], &outputs, Value::Null)).is_empty());
    // A warning of the law of propagation for one of several outputs.
    let two = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    assert_eq!(signals(&several(&two, &[], &[("Y1", "X1^2"), ("Y2", "X1 + X2")], Value::Null)), ["zero_sensitivity"]);
}

// ---------------------------------------------------------------------------
// The comparison of the two methods where one of them does not determine its numbers
// ---------------------------------------------------------------------------

/// A numerical tolerance is not formed from a Monte Carlo standard deviation that the trials do not determine.
/// 1/X with a denominator whose distribution reaches zero has model values far in the tails that carry the
/// standard deviation: 150 where the law of propagation gives 1.1. A tolerance of 5 formed from it would pass
/// any interval; formed from u_c(y) it is 0.05, and the comparison says that the methods differ.
#[test]
fn a_tolerance_is_not_formed_from_a_standard_deviation_the_trials_do_not_determine() {
    for interval in ["symmetric", "shortest"] {
        let mut p = project("1/X1", &[("X1", normal(0.3, 0.1))], &[]);
        p["analysis"]["mcm"] = json!({"trials": 1000000, "seed": 1, "interval": interval});
        let r = evaluate(&p).unwrap();
        assert_eq!(codes(&r, "mcm"), ["imprecise_standard_uncertainty"]);
        assert!(f(&r["mcm"]["standard_uncertainty"]) > 50.0 * f(&r["gum"]["standard_uncertainty"]));
        let v = &r["validation"];
        assert_eq!((v["tolerance_from"].clone(), f(&v["tolerance"])), (json!("gum"), 0.05), "{interval}: {v}");
        assert_eq!(v["verdict"], json!("not_validated"), "{interval}");
        let parsed = parse(&p.to_string()).unwrap();
        let e = run(&parsed, &Overrides::default()).unwrap();
        let text = report::markdown(&parsed, &e, Lang::En, None);
        assert!(text.contains("since the trials do not determine the Monte Carlo standard uncertainty"), "{text}");
        // The Monte Carlo section marks the number and gives no ratio U/u formed with it.
        assert!(text.contains("- Standard uncertainty (standard deviation): 151 ⚠ (not determined by the trials"));
        assert!(!text.contains("U/u") && !text.contains("does not converge and is not to be reported"), "{text}");
        let text = report::markdown(&parsed, &e, Lang::Tr, None);
        assert!(text.contains("denemeler Monte Carlo standart belirsizliğini belirlemediğinden"), "{text}");
        assert!(text.contains(": 151 ⚠ (denemelerle belirlenmemiştir — uyarılara bakınız)"), "{text}");
    }
    // The same for a pole that the tails of a t-distribution reach, where the law of propagation raises no
    // warning of its own: 1/(1 + X) with a t₂ quantity of scale 0.1.
    let mut p = project("1/(1 + X1)", &[("X1", json!({"type": "t", "mean": 0.0, "scale": 0.1, "dof": 2.0}))], &[]);
    p["analysis"]["mcm"] = json!({"trials": 1000000, "seed": 1, "interval": "symmetric"});
    let r = evaluate(&p).unwrap();
    assert_eq!(r["validation"]["tolerance_from"], json!("gum"));
    assert_ne!(r["validation"]["verdict"], json!("validated"));
    // A standard deviation that is determined still gives the tolerance, and its line stands unmarked with U/u.
    let p = project("X1 + X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[]);
    let r = evaluate(&p).unwrap();
    assert_eq!(r["validation"]["tolerance_from"], json!("mcm"));
    let parsed = parse(&p.to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::En, None);
    assert!(text.contains("U/u = ") && !text.contains("not determined by the trials"), "{text}");
}

/// Two results that are zero within the rounding of their arithmetic agree. X1 + X2 + X3 with correlation
/// coefficients of −1/2 is constant: the law of propagation gives u_c(y) = 0 and the Monte Carlo values scatter
/// by 10⁻¹⁶, which no tolerance formed from them can pass.
#[test]
fn two_results_of_zero_within_rounding_agree() {
    let three = [("X1", normal(0.1, 1.0)), ("X2", normal(0.2, 1.0)), ("X3", normal(0.3, 1.0))];
    let r = evaluate(&project("X1 + X2 + X3", &three, &[("X1", "X2", -0.5), ("X1", "X3", -0.5), ("X2", "X3", -0.5)]))
        .unwrap();
    assert!(f(&r["gum"]["standard_uncertainty"]) < 1e-15 && f(&r["mcm"]["standard_uncertainty"]) < 1e-14);
    assert_eq!(r["validation"]["verdict"], json!("validated"), "{}", r["validation"]);
    assert!(codes(&r, "gum").is_empty(), "{:?}", codes(&r, "gum"));
    // A difference that is not rounding is still found: independent inputs, GUM against a rectangular input.
    let a = 3.0_f64.sqrt();
    let mut wide = project("X1", &[("X1", json!({"type": "rectangular", "lower": -a, "upper": a}))], &[]);
    wide["analysis"]["mcm"]["validation_ndig"] = json!(2);
    assert_eq!(evaluate(&wide).unwrap()["validation"]["verdict"], json!("not_validated"));
}

/// The advice for a comparison that the trials do not decide gives the number of trials at which a verdict is
/// expected, from the rate at which the standard errors fall: M^(−1/3) for the endpoints of the shortest
/// interval, M^(−1/2) otherwise. It offers the symmetric interval only where the shortest one was asked for and
/// fewer digits only where more than one was asked for.
#[test]
fn the_advice_for_an_inconclusive_comparison_estimates_the_trials_needed() {
    let warning = |interval: &str, ndig: u32, lang: Lang| -> String {
        let mut p = project("X1 + X2", &[("X1", normal(10.0, 7.0)), ("X2", normal(5.0, 6.7))], &[]);
        p["analysis"]["mcm"] = json!({"trials": 200000, "seed": 1, "interval": interval, "validation_ndig": ndig});
        let parsed = parse(&p.to_string()).unwrap();
        let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang, None);
        let start =
            if lang == Lang::En { "- the comparison with the Monte Carlo" } else { "- Monte Carlo yöntemiyle" };
        text.lines().find(|l| l.starts_with(start)).unwrap_or_else(|| panic!("{text}")).to_string()
    };
    let s = warning("shortest", 2, Lang::En);
    assert!(s.contains("a verdict is expected at about") || s.contains("a verdict would need about"), "{s}");
    assert!(s.contains("as these standard errors fall as M^(−1/3)"), "{s}");
    assert!(s.contains("use the probabilistically symmetric interval (its endpoints converge as M^(−1/2))"), "{s}");
    assert!(s.ends_with("or ask for fewer significant digits"), "{s}");
    assert!(!s.contains("tolerance divisor"), "{s}");
    let s = warning("symmetric", 2, Lang::En);
    assert!(s.contains("as these standard errors fall as M^(−1/2)"), "{s}");
    assert!(!s.contains("use the probabilistically symmetric interval"), "{s}");
    let s = warning("shortest", 2, Lang::Tr);
    assert!(s.contains("M^(−1/3) ile azaldığından karar için yaklaşık"), "{s}");
    assert!(s.ends_with("veya anlamlı basamak sayısını azaltınız"), "{s}");
}

/// The estimate of the trials needed follows the rule of the comparison: a difference is decided when twice the
/// standard error is below a fifth of the tolerance or below the distance of the difference from the tolerance.
#[test]
fn the_trials_needed_for_a_verdict_follow_the_rule_of_the_comparison() {
    use uncertainty_core::mcm::trials_factor;
    // d = 0.04, δ = 0.05, s = 0.02: undecided; decided at s = max(δ/10, |d − δ|/2) = 0.005, a quarter of s.
    assert!((trials_factor(0.04, 0.05, Some(0.02), 2.0).unwrap() - 16.0).abs() < 1e-9);
    assert!((trials_factor(0.04, 0.05, Some(0.02), 3.0).unwrap() - 64.0).abs() < 1e-9);
    // Far from the tolerance the distance decides: d = 0.2, s = 0.1 → s must fall to 0.075.
    assert!((trials_factor(0.2, 0.05, Some(0.1), 2.0).unwrap() - (0.1_f64 / 0.075).powi(2)).abs() < 1e-9);
    // Decided comparisons, and those without a standard error, give nothing.
    assert_eq!(trials_factor(0.01, 0.05, Some(0.001), 2.0), None);
    assert_eq!(trials_factor(0.2, 0.05, Some(0.01), 2.0), None);
    assert_eq!(trials_factor(0.04, 0.05, None, 2.0), None);
}

/// A recorded outcome of the comparison with the Monte Carlo method that the trials do not decide is reported as
/// inconclusive, in words: it matches neither recorded outcome, and it is not a number.
#[test]
fn an_inconclusive_comparison_is_named_in_a_check() {
    let mut p = project("X1 + X2", &[("X1", normal(10.0, 7.0)), ("X2", normal(5.0, 6.7))], &[]);
    p["analysis"]["mcm"] = json!({"trials": 200000, "seed": 1});
    for recorded in [true, false] {
        p["expected"] = json!({"reference": {"en": "test", "tr": "sınama"}, "mcm": {"gum_validated": recorded}});
        let parsed = parse(&p.to_string()).unwrap();
        let e = run(&parsed, &Overrides::default()).unwrap();
        let checks = uncertainty_project::check(&parsed, &e);
        let c = checks.iter().find(|c| c.what == "mcm.gum_validated").unwrap();
        assert!(!c.passed);
        let (computed, expected) = c.verdicts().unwrap();
        assert_eq!(computed, uncertainty_core::mcm::Verdict::Inconclusive);
        assert_eq!(expected == uncertainty_core::mcm::Verdict::Validated, recorded);
        let row = results_json(&parsed, &e)["checks"]
            .as_array()
            .unwrap()
            .iter()
            .find(|c| c["what"] == json!("mcm.gum_validated"))
            .unwrap()
            .clone();
        assert_eq!(row["computed_verdict"], json!("inconclusive"), "{row}");
        assert_eq!(row["expected_verdict"], json!(if recorded { "validated" } else { "not_validated" }));
        let text = report::markdown(&parsed, &e, Lang::En, None);
        let want = if recorded { "validated" } else { "not validated" };
        assert!(text.contains(&format!("| mcm.gum_validated | inconclusive | {want} | — | ")), "{text}");
        let text = report::markdown(&parsed, &e, Lang::Tr, None);
        assert!(text.contains("| mcm.gum_validated | karar verilemedi | "), "{text}");
    }
    // A reference value that is a number has no outcome in words.
    p["expected"] =
        json!({"reference": {"en": "test", "tr": "sınama"}, "gum": {"estimate": {"value": 15.0, "tolerance": 1e-9}}});
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    assert!(uncertainty_project::check(&parsed, &e).iter().all(|c| c.verdicts().is_none()));
}

// ---------------------------------------------------------------------------
// Model values that floating-point arithmetic or the model itself does not give
// ---------------------------------------------------------------------------

/// A model value that is rounded by an amount comparable to the standard uncertainty is named as such. A model
/// that is exactly linear in its inputs is not said to have terms of a higher order because its values are
/// rounded: X3 + K1 − K2 with constants of 4 × 10¹⁴ has values in steps of 1/16 at u_c(y) = 0.07.
#[test]
fn a_model_value_rounded_by_an_amount_comparable_to_its_uncertainty_is_named() {
    let big = project(
        "X3 + K1 - K2",
        &[("X3", normal(0.3, 0.07)), ("K1", normal(4e14, 0.0)), ("K2", normal(4e14, 0.0))],
        &[],
    );
    let r = evaluate(&without_mcm(big)).unwrap();
    assert_eq!(codes(&r, "gum"), ["model_rounding"]);
    // (X + 10⁹) − 10⁹ with u = 10⁻⁷: the estimate itself is off by half a standard uncertainty.
    let offset = project("(X1 + 1e9) - 1e9", &[("X1", normal(0.001, 1e-7))], &[]);
    let r = evaluate(&without_mcm(offset.clone())).unwrap();
    assert_eq!(codes(&r, "gum"), ["model_rounding"]);
    assert!((f(&r["gum"]["estimate"]) - 0.001).abs() > 1e-8);
    let message = r["gum"]["warnings"][0]["message"].as_str().unwrap();
    assert!(message.contains("rounding") && message.contains("u_c(y)"), "{message}");
    let parsed = parse(&without_mcm(offset).to_string()).unwrap();
    let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), Lang::Tr, None);
    assert!(text.contains("yuvarlama"), "{text}");
    // The same model with an uncertainty that the arithmetic resolves raises nothing.
    let fine = project("(X1 + 1e9) - 1e9", &[("X1", normal(0.001, 1e-3))], &[]);
    assert!(codes(&evaluate(&without_mcm(fine)).unwrap(), "gum").is_empty());
    // Nor do ordinary models: a product, a quotient, a polynomial, functions.
    for expression in ["X1 * X2", "X1 / X2", "X1^3 - 2 * X1 * X2 + X2^2", "exp(X1) * sin(X2) + ln(X1 + X2)"] {
        let p = project(expression, &[("X1", normal(1.3, 0.01)), ("X2", normal(2.1, 0.02))], &[]);
        let codes = codes(&evaluate(&without_mcm(p)).unwrap(), "gum");
        assert!(!codes.contains(&"model_rounding".to_string()), "{expression}: {codes:?}");
    }
}

/// A model that is not defined within one standard uncertainty of the estimates is named by the law of
/// propagation alone, without a Monte Carlo run: ln X at 1 ± 1, √X at 1 ± 1.01, 1/X at 1 ± 1.
#[test]
fn a_model_undefined_within_one_standard_uncertainty_is_named() {
    for (expression, sd) in [("ln(X1)", 1.0), ("sqrt(X1)", 1.01), ("1/X1", 1.0), ("ln(X1)", 1.5)] {
        let p = without_mcm(project(expression, &[("X1", normal(1.0, sd))], &[]));
        let r = evaluate(&p).unwrap();
        assert!(
            codes(&r, "gum").contains(&"undefined_near_estimates".to_string()),
            "{expression}: {:?}",
            codes(&r, "gum")
        );
        let parsed = parse(&p.to_string()).unwrap();
        let e = run(&parsed, &Overrides::default()).unwrap();
        assert!(
            report::markdown(&parsed, &e, Lang::En, None).contains("the model has no finite value"),
            "{expression}"
        );
        assert!(
            report::markdown(&parsed, &e, Lang::Tr, None).contains("modelin sonlu bir değeri yoktur"),
            "{expression}"
        );
    }
    // Defined within one standard uncertainty: not this warning.
    for (expression, sd) in [("ln(X1)", 0.5), ("sqrt(X1)", 0.99), ("1/X1", 0.5)] {
        let p = without_mcm(project(expression, &[("X1", normal(1.0, sd))], &[]));
        let codes = codes(&evaluate(&p).unwrap(), "gum");
        assert!(!codes.contains(&"undefined_near_estimates".to_string()), "{expression}, {sd}: {codes:?}");
    }
    // An input that cannot take the values at which the model is undefined: the support of the distribution
    // ends where the model does (ln of an exponential quantity, √ of a rectangular one from zero).
    let bounded = [
        ("ln(X1)", json!({"type": "exponential", "mean": 1.0})),
        ("sqrt(X1)", json!({"type": "rectangular", "lower": 0.0, "upper": 2.0})),
    ];
    for (expression, distribution) in bounded {
        let p = without_mcm(project(expression, &[("X1", distribution)], &[]));
        let codes = codes(&evaluate(&p).unwrap(), "gum");
        assert!(!codes.contains(&"undefined_near_estimates".to_string()), "{expression}: {codes:?}");
    }
}

/// A model that passes on the tails of an input without a finite variance is found also where it does not grow
/// steadily: ξ·sin ξ has zeros at every distance and an envelope that grows as ξ.
#[test]
fn an_oscillating_model_passes_on_tails_without_a_finite_variance() {
    let r = evaluate(&project("X1 * sin(X1)", &[("X1", t(2.0))], &[])).unwrap();
    assert!(codes(&r, "mcm").contains(&"infinite_variance_input".to_string()), "{:?}", codes(&r, "mcm"));
    assert_eq!(r["validation"]["tolerance_from"], json!("gum"));
    // A bounded oscillation does not.
    let r = evaluate(&project("sin(X1)", &[("X1", t(2.0))], &[])).unwrap();
    assert!(!codes(&r, "mcm").contains(&"infinite_variance_input".to_string()), "{:?}", codes(&r, "mcm"));
}

/// Curvature in each input that cancels over their joint distribution is no curvature: X1² − X2² with a
/// correlation coefficient of 1 and equal uncertainties is constant, and the result u_c(y) = 0 is right.
#[test]
fn curvature_that_cancels_over_the_joint_distribution_is_not_flagged() {
    let same = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))];
    let r = evaluate(&project("X1^2 - X2^2", &same, &[("X1", "X2", 1.0)])).unwrap();
    assert!(codes(&r, "gum").is_empty(), "{:?}", codes(&r, "gum"));
    assert_eq!((f(&r["gum"]["standard_uncertainty"]), f(&r["mcm"]["standard_uncertainty"])), (0.0, 0.0));
    // With unequal uncertainties, or without the correlation, the output quantity varies and the warning stays.
    let unequal = [("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 2.0))];
    let r = evaluate(&without_mcm(project("X1^2 - X2^2", &unequal, &[("X1", "X2", 1.0)]))).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity"]);
    let r = evaluate(&without_mcm(project("X1^2 - X2^2", &same, &[]))).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity"]);
    let r = evaluate(&without_mcm(project("X1^2 - X2^2", &same, &[("X1", "X2", -1.0)]))).unwrap();
    assert!(codes(&r, "gum").is_empty(), "{:?}", codes(&r, "gum"));
}

/// An estimate beyond a bound of the measurand by more than U: a Monte Carlo run finds no values within the
/// bounds, and the advice does not send the user to one.
#[test]
fn an_estimate_far_outside_the_bounds_is_not_sent_to_monte_carlo() {
    let advice = |mean: f64, lang: Lang| -> String {
        let mut p = without_mcm(project("X1", &[("X1", normal(mean, 0.1))], &[]));
        p["model"]["output"]["lower_bound"] = json!(0.0);
        p["model"]["output"]["upper_bound"] = json!(1.0);
        let parsed = parse(&p.to_string()).unwrap();
        let text = report::markdown(&parsed, &run(&parsed, &Overrides::default()).unwrap(), lang, None);
        let start =
            if lang == Lang::En { "- the estimate lies outside" } else { "- tahmin, ölçülen büyüklüğün" };
        text.lines().find(|l| l.starts_with(start)).unwrap_or_else(|| panic!("{text}")).to_string()
    };
    let far = advice(-5.0, Lang::En);
    assert!(far.contains("by more than U") && far.contains("contradict each other"), "{far}");
    assert!(!far.contains("run the Monte Carlo method"), "{far}");
    assert!(advice(-5.0, Lang::Tr).contains("birbiriyle çelişmektedir"));
    let near = advice(-0.1, Lang::En);
    assert!(near.contains("run the Monte Carlo method"), "{near}");
    // With Monte Carlo the far case is the error it always was.
    let mut p = project("X1", &[("X1", normal(-5.0, 0.1))], &[]);
    p["model"]["output"]["lower_bound"] = json!(0.0);
    p["model"]["output"]["upper_bound"] = json!(1.0);
    assert!(error(&p).contains("contradict each other"));
}

/// The note on inputs with a t-distribution is one sentence after another, without runs of spaces.
#[test]
fn the_note_on_t_distributions_has_no_runs_of_spaces() {
    let p = project("X1", &[("X1", t(5.0))], &[]);
    let parsed = parse(&p.to_string()).unwrap();
    let e = run(&parsed, &Overrides::default()).unwrap();
    for (lang, start) in [(Lang::En, "Inputs from repeated observations"), (Lang::Tr, "Tekrarlı gözlemlerden")] {
        let text = report::markdown(&parsed, &e, lang, None);
        let line = text.lines().find(|l| l.starts_with(start)).unwrap_or_else(|| panic!("{lang:?}: {text}"));
        assert!(!line.contains("  "), "{line}");
    }
}

/// Terms of higher order that take more than the whole first-order variance are named as the cause. Y = X1 −
/// X1³/6 at x1 = 0 has the first-order variance u² and the higher-order terms c₁ c₁₁₁ u⁴ = −u⁴ (GUM 5.1.2,
/// note), in sum negative for u > 1. The model has no correlation and the message does not point to one;
/// without the higher-order terms the model is evaluated and the terms beyond the second order are reported.
#[test]
fn a_variance_made_negative_by_the_higher_order_terms_names_them() {
    let p = project("X1 - X1^3/6", &[("X1", normal(0.0, 2.0))], &[]);
    let e = error_of(&higher_order(p.clone()));
    assert!(e.starts_with("unsupported: the terms of higher order make the combined variance negative"), "{e}");
    assert!(e.contains("evaluate without `higher_order` and use the Monte Carlo method"), "{e}");
    assert!(!e.contains("correlation"), "{e}");
    let r = evaluate(&without_mcm(p)).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 2.0);
    assert!(codes(&r, "gum").contains(&"beyond_second_order".to_string()), "{:?}", codes(&r, "gum"));
}
