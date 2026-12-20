//! Posterior conformance probability (JCGM 106:2012, 6.2 and Annex A; JCGM GUM-5:2026, 10.6.4) against values
//! computed outside this program.
//!
//! p_c = ∫_T g₀(η) h(η_m | η) dη / ∫ g₀(η) h(η_m | η) dη, with the process PDF g₀ as prior and a normal likelihood h
//! of standard deviation u. When the measured value η_m lies far from the process PDF, the normalising integral is
//! a very small number (10⁻¹¹ at seven standard deviations of the predictive distribution, 10⁻³² at twelve), and a
//! quadrature with an absolute tolerance loses the digits of the ratio; the posterior PDF then also lies where
//! the prior has almost no probability, and a range of integration cut at the bulk of the prior leaves a part of
//! it out.
//!
//! The reference values are printed by `tools/research/conformity/posterior_reference.py`, which does not use this
//! program: two quadratures with 40-digit arithmetic (mpmath; Gauss–Legendre on the axis of η, tanh-sinh on another
//! axis and with other break points) and, for a normal prior, the closed form of the normal posterior. The three
//! agree to 30 digits or better. Every probability is required within 10⁻⁹ relative.

use uncertainty_core::conformity::{posterior_conformance_probability, Process, Tolerance};

type Case = (&'static str, Process, f64, f64, Option<f64>, Option<f64>, f64);

fn check(cases: &[Case]) {
    for &(name, process, y, u, lower, upper, expected) in cases {
        let t = Tolerance::new(lower, upper).unwrap();
        let p = posterior_conformance_probability(&process, y, u, &t).unwrap_or_else(|e| panic!("{name}: {e}"));
        assert!(
            (p - expected).abs() <= 1e-9 * expected,
            "{name}: got {p:e}, expected {expected:e} (relative difference {:.1e})",
            (p - expected).abs() / expected
        );
    }
}

/// The measured value lies within six standard deviations of the predictive distribution of the process mean.
#[test]
fn measured_value_near_the_process_pdf_normal_prior() {
    check(&[
        ("normal_wide_2", Process::Normal { mean: 1.0, sd: 0.1 }, 1.28, 0.1, None, Some(1.3), 0.988174191672322),
        ("normal_wide_5", Process::Normal { mean: 1.0, sd: 0.1 }, 1.71, 0.1, None, Some(1.3), 0.2183383168374455),
        ("normal_narrow_2", Process::Normal { mean: 1.0, sd: 0.02 }, 1.2, 0.1, None, Some(1.02), 0.7348577015831952),
        ("normal_narrow_6", Process::Normal { mean: 1.0, sd: 0.02 }, 1.61, 0.1, None, Some(1.02), 0.4299487983537326),
        (
            "normal_spike_near",
            Process::Normal { mean: 1.0, sd: 0.0001 },
            1.05,
            0.1,
            None,
            Some(1.0001),
            0.8412238515662613,
        ),
        (
            "normal_two_sided_near",
            Process::Normal { mean: 10.0, sd: 0.05 },
            10.1,
            0.2,
            Some(9.95),
            Some(10.05),
            0.6938076866664464,
        ),
    ]);
}

/// Prior N(1, 0.1), u = 0.1, upper limit 1.3: measured values 7 to 12 standard deviations of the predictive
/// distribution from the process mean. The normalising integral falls from 10⁻¹¹ to 10⁻³², the probability from
/// 3 × 10⁻³ to 4 × 10⁻¹⁵. In the last case the posterior PDF reaches beyond 12 standard deviations of the prior.
#[test]
fn normal_prior_measured_value_far_from_the_process_mean() {
    check(&[
        ("normal_wide_7", Process::Normal { mean: 1.0, sd: 0.1 }, 1.99, 0.1, None, Some(1.3), 0.0029103332039054405),
        ("normal_wide_8_5", Process::Normal { mean: 1.0, sd: 0.1 }, 2.2, 0.1, None, Some(1.3), 1.104524849929272e-05),
        ("normal_wide_10", Process::Normal { mean: 1.0, sd: 0.1 }, 2.41, 0.1, None, Some(1.3), 5.0941224667705155e-09),
        ("normal_wide_12", Process::Normal { mean: 1.0, sd: 0.1 }, 2.7, 0.1, None, Some(1.3), 3.678923958987199e-15),
    ]);
}

/// Priors much narrower than u (N(1, 0.02) and N(1, 0.0001) with u = 0.1), limit one standard deviation of the
/// prior above its mean: the probability stays of ordinary size however far the measured value lies.
#[test]
fn narrow_normal_prior_measured_value_far_from_the_process_mean() {
    check(&[
        ("normal_narrow_8", Process::Normal { mean: 1.0, sd: 0.02 }, 1.82, 0.1, None, Some(1.02), 0.2781492306373674),
        ("normal_narrow_10", Process::Normal { mean: 1.0, sd: 0.02 }, 2.02, 0.1, None, Some(1.02), 0.163399783834483),
        ("normal_narrow_12", Process::Normal { mean: 1.0, sd: 0.02 }, 2.22, 0.1, None, Some(1.02), 0.08490525254276073),
        (
            "normal_narrow_30",
            Process::Normal { mean: 1.0, sd: 0.02 },
            4.06,
            0.1,
            None,
            Some(1.02),
            3.1571136502741394e-07,
        ),
        (
            "normal_spike_far",
            Process::Normal { mean: 1.0, sd: 0.0001 },
            1.71234,
            0.1,
            None,
            Some(1.0001),
            0.8396150754372013,
        ),
    ]);
}

/// Prior N(10, 0.05), u = 0.2, tolerance interval [9.95, 10.05], measured value 11.8.
#[test]
fn two_sided_tolerance_measured_value_far_from_the_process_mean() {
    check(&[(
        "normal_two_sided_far",
        Process::Normal { mean: 10.0, sd: 0.05 },
        11.8,
        0.2,
        Some(9.95),
        Some(10.05),
        0.12399603406096675,
    )]);
}

/// Prior N(1, 1), u = 0.1, upper limit 2.3, measured value 3: the probability is 4 × 10⁻¹², the integral over the
/// tolerance interval is that fraction of the normalising integral.
#[test]
fn small_conformance_probability_keeps_its_digits() {
    check(&[(
        "normal_small_probability",
        Process::Normal { mean: 1.0, sd: 1.0 },
        3.0,
        0.1,
        None,
        Some(2.3),
        4.074432575453541e-12,
    )]);
}

/// The prior and the two measured values of JCGM GUM-5:2026, Example 10 (u = 7 % of the value).
#[test]
fn lognormal_prior_of_gum5_example_10() {
    check(&[
        (
            "lognormal_gum5_e10_0_190",
            Process::Lognormal { meanlog: -2.325, sdlog: 0.434 },
            0.19,
            0.0133,
            None,
            Some(0.2),
            0.8573842003394418,
        ),
        (
            "lognormal_gum5_e10_0_225",
            Process::Lognormal { meanlog: -2.325, sdlog: 0.434 },
            0.225,
            0.01575,
            None,
            Some(0.2),
            0.11334035551678591,
        ),
    ]);
}

/// The same prior with measured values of 1.5, 4 and 16.5 (6.3, 8.5 and 11.8 standard deviations of ln η above
/// meanlog).
#[test]
fn lognormal_prior_measured_value_far_from_the_process_pdf() {
    check(&[
        (
            "lognormal_far",
            Process::Lognormal { meanlog: -2.325, sdlog: 0.434 },
            1.5,
            0.105,
            None,
            Some(1.4),
            0.5753178586245595,
        ),
        (
            "lognormal_very_far",
            Process::Lognormal { meanlog: -2.325, sdlog: 0.434 },
            4.0,
            0.28,
            None,
            Some(3.5),
            0.4243534702944893,
        ),
        (
            "lognormal_near_12_sdlog",
            Process::Lognormal { meanlog: -2.325, sdlog: 0.434 },
            16.5,
            1.155,
            None,
            Some(14.0),
            0.5437081344749267,
        ),
    ]);
}

/// Gamma prior with mean 1 and standard deviation 0.5, upper limit 2, measured value 1.9.
#[test]
fn gamma_prior_near() {
    check(&[("gamma_near", Process::Gamma { mean: 1.0, sd: 0.5 }, 1.9, 0.05, None, Some(2.0), 0.9831190058656593)]);
}

/// The same prior, measured values 6 and 21.5 (10 and 41 standard deviations of the prior above its mean), limits
/// just below the measured values.
#[test]
fn gamma_prior_far() {
    check(&[
        ("gamma_far", Process::Gamma { mean: 1.0, sd: 0.5 }, 6.0, 0.05, None, Some(5.98), 0.4109658296452722),
        (
            "gamma_beyond_40_sd",
            Process::Gamma { mean: 1.0, sd: 0.5 },
            21.5,
            0.05,
            None,
            Some(21.48),
            0.4180121205682518,
        ),
    ]);
}

/// A measured value so far from the process PDF that the normalising integral is not a positive number is an error
/// and not a probability (prior N(1, 0.1), u = 0.1, measured value 40 standard deviations of the predictive
/// distribution away).
#[test]
fn prior_and_likelihood_that_do_not_overlap_are_an_error() {
    let t = Tolerance::new(None, Some(1.3)).unwrap();
    assert!(posterior_conformance_probability(&Process::Normal { mean: 1.0, sd: 0.1 }, 6.7, 0.1, &t).is_err());
}
