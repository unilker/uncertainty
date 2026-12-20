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

/// A project with one output quantity, GUM and Monte Carlo (200 000 trials).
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
        "analysis": {"gum": {}, "mcm": {"trials": 200000, "seed": 1}},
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
        assert!(c.contains(&"infinite_variance_input".to_string()), "ν = {dof}: {c:?}");
        assert!(c.contains(&"imprecise_standard_uncertainty".to_string()), "ν = {dof}: {c:?}");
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
    assert_eq!(report::mcm_warning_texts(&e, Lang::Tr).len(), 2);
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
    let unseen = "unseen_dependence".to_string();
    // A kink at the estimate: |X| at 0. The true standard deviation is
    // √(1 − 2/π); the law of propagation gives zero.
    let r = evaluate(&project("abs(X1)", &[("X1", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert_eq!(codes(&r, "gum"), std::slice::from_ref(&unseen));
    let exact = (1.0 - 2.0 / std::f64::consts::PI).sqrt();
    assert!((f(&r["mcm"]["standard_uncertainty"]) / exact - 1.0).abs() < 0.01);
    // A stationary point of higher order: X³ at 0 (true standard deviation
    // √15); first and second derivative vanish.
    let r = evaluate(&project("X1^3", &[("X1", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 0.0);
    assert_eq!(codes(&r, "gum"), std::slice::from_ref(&unseen));
    assert!((f(&r["mcm"]["standard_uncertainty"]) / 15.0_f64.sqrt() - 1.0).abs() < 0.05);
    // A step within one standard uncertainty of the estimate: sign(X) at 0.1.
    let r = evaluate(&project("X1 / abs(X1)", &[("X1", normal(0.1, 1.0))], &[])).unwrap();
    assert!(f(&r["gum"]["standard_uncertainty"]) < 1e-12);
    assert!(codes(&r, "gum").contains(&unseen));
    assert!(f(&r["mcm"]["standard_uncertainty"]) > 0.99);
    // The same kink far from the estimate is an ordinary linear model, and
    // an input that the model does not use is not flagged.
    let r = evaluate(&project("abs(X1)", &[("X1", normal(10.0, 1.0)), ("X2", normal(0.0, 1.0))], &[])).unwrap();
    assert!(codes(&r, "gum").is_empty());
    assert_eq!(f(&r["gum"]["standard_uncertainty"]), 1.0);
    // A product of two corrections with zero estimates is seen by the
    // second-order terms, not by this check.
    let r = evaluate(&project("X1 * X2", &[("X1", normal(0.0, 1.0)), ("X2", normal(0.0, 1.0))], &[])).unwrap();
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity".to_string()]);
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
    assert_eq!(codes(&r, "gum"), ["zero_sensitivity".to_string()]);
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

/// X1 − X2 with r = 1 and five degrees of freedom each: the contributions cancel, u_c = 0 and the
/// Welch–Satterthwaite formula gives ν_eff = 0, for which the t-distribution has no coverage factor.
fn cancelling_t_inputs() -> Value {
    without_mcm(project("X1 - X2", &[("X1", t(5.0)), ("X2", t(5.0))], &[("X1", "X2", 1.0)]))
}

#[test]
fn zero_degrees_of_freedom_are_an_error_not_a_crash() {
    let mut p = cancelling_t_inputs();
    p["analysis"]["gum"]["dof_rounding"] = json!("exact");
    let e = error(&p);
    assert!(e.contains("unsupported") && e.contains("degrees of freedom"), "{e}");
}

/// The same value reaching the coverage factor of a test uncertainty ratio.
#[test]
fn zero_degrees_of_freedom_in_a_test_uncertainty_ratio_are_an_error_not_a_crash() {
    let mut p = cancelling_t_inputs();
    p["conformity"] = json!({"lower": -1.0, "upper": 1.0, "tur_method": "rss"});
    let e = error(&p);
    assert!(e.contains("degrees of freedom"), "{e}");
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
