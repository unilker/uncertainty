//! Global consumer's and producer's risks (JCGM 106:2012, 9.5) against independent quadrature.
//!
//! The risks are integrals of the process PDF g₀(η) times the probability that a measured value is accepted,
//! P_a(η) = Φ((A_U − η)/u_m) − Φ((A_L − η)/u_m):
//!
//! * R_C = ∫ g₀ P_a over the values outside the tolerance interval,
//! * R_P = ∫ g₀ (1 − P_a) over the values inside it,
//! * P(accepted) = ∫ g₀ P_a over all values = P(conforming) − R_P + R_C.
//!
//! The reference values were computed outside this program by two routes that agree to within 1.1 parts in 10¹³
//! for every value used below:
//! Gauss–Legendre quadrature with 40-digit arithmetic (mpmath) on pieces split at the limits and at ± k·u_m around
//! them, and QUADPACK (SciPy) on a transformed axis (ln η for a lognormal prior). The guard bands are the roots of
//! R_C(A) = target found by Brent's method on the second route and checked on the first.
//! The scripts are `tools/research/conformity/global_risks_reference.py`, `global_risks_reference_more.py` and
//! `global_risks_reference_narrow.py`; they print every reference value below and do not use this program. The
//! last one prints a gamma prior with mean 100 and standard deviation 0.01 (shape 10⁸); it is not a reference value
//! of this file, since the two routes agree to 1.6 parts in 10⁷ only for it.
//!
//! The cases are those in which the integrand is hard to resolve: a measurement uncertainty that is small against
//! the width of the process PDF (the consumer's risk comes from a strip of a few u_m outside the tolerance limit),
//! and a lognormal prior whose support spans many decades.

use uncertainty_core::conformity::{
    acceptance_from_guard_band, global_risks, guard_band_for_consumer_risk, Acceptance, GlobalRisks, Process, Tolerance,
};

fn close(actual: f64, expected: f64, rel: f64, what: &str) {
    assert!((actual - expected).abs() <= rel * expected.abs(), "{what}: got {actual:e}, expected {expected:e}");
}

/// The four probabilities lie in [0, 1] and satisfy P(accepted) = P(conforming) − R_P + R_C.
fn consistent(g: &GlobalRisks, what: &str) {
    for (name, v) in
        [("conforming", g.conforming), ("accepted", g.accepted), ("consumer", g.consumer), ("producer", g.producer)]
    {
        assert!((0.0..=1.0).contains(&v), "{what}: {name} = {v:e} is not a probability");
    }
    assert!(
        (g.accepted - (g.conforming - g.producer + g.consumer)).abs() <= 1e-9,
        "{what}: accepted {:e} ≠ conforming − R_P + R_C = {:e}",
        g.accepted,
        g.conforming - g.producer + g.consumer
    );
    assert!(g.consumer <= (1.0 - g.conforming) + 1e-9, "{what}: R_C {:e} exceeds P(not conforming)", g.consumer);
    assert!(g.producer <= g.conforming + 1e-9, "{what}: R_P {:e} exceeds P(conforming)", g.producer);
}

/// Ball bearings of JCGM 106 9.5.4: gamma prior with mean 1 and standard deviation 0.5 (shape 4, scale 0.25),
/// upper tolerance limit 2.
fn bearings() -> (Process, Tolerance) {
    (Process::Gamma { mean: 1.0, sd: 0.5 }, Tolerance::new(None, Some(2.0)).unwrap())
}

fn upper(a: f64) -> Acceptance {
    Acceptance { lower: None, upper: Some(a) }
}

/// u_m = 0.01, acceptance limit at the tolerance limit.
#[test]
fn consumer_risk_with_a_small_measurement_uncertainty() {
    let (p, t) = bearings();
    let g = global_risks(&p, 0.01, &t, &upper(2.0)).unwrap();
    close(g.consumer, 4.497337218341521e-4, 1e-8, "R_C, u = 0.01");
    close(g.producer, 4.6404811778354296e-4, 1e-8, "R_P, u = 0.01");
    close(g.accepted, 0.9576055736123666, 1e-9, "accepted, u = 0.01");
    close(g.conforming, 0.957619888008316, 1e-12, "conforming");
    consistent(&g, "u = 0.01");
}

/// u_m = 0.001, acceptance limit at the tolerance limit.
#[test]
fn consumer_risk_with_a_measurement_uncertainty_ten_times_smaller() {
    let (p, t) = bearings();
    let g = global_risks(&p, 0.001, &t, &upper(2.0)).unwrap();
    close(g.consumer, 4.5609235382257234e-5, 1e-8, "R_C, u = 0.001");
    close(g.producer, 4.5752366235891425e-5, 1e-8, "R_P, u = 0.001");
    close(g.accepted, 0.9576197448774624, 1e-9, "accepted, u = 0.001");
    consistent(&g, "u = 0.001");
}

/// u_m = 0.012 with a guard band of 0.0094.
#[test]
fn consumer_risk_with_a_small_measurement_uncertainty_and_a_guard_band() {
    let (p, t) = bearings();
    let g = global_risks(&p, 0.012, &t, &upper(1.9905916765922227)).unwrap();
    close(g.consumer, 1.6743500073072466e-4, 1e-8, "R_C, u = 0.012");
    consistent(&g, "u = 0.012");
}

/// Lower limit only: N(10, 1²), T_L = A_L = 8, u_m = 0.01.
#[test]
fn consumer_risk_at_a_lower_limit() {
    let t = Tolerance::new(Some(8.0), None).unwrap();
    let p = Process::Normal { mean: 10.0, sd: 1.0 };
    let g = global_risks(&p, 0.01, &t, &Acceptance { lower: Some(8.0), upper: None }).unwrap();
    close(g.consumer, 2.1271471577554476e-4, 1e-8, "R_C, lower limit");
    close(g.producer, 2.1811394738403445e-4, 1e-8, "R_P, lower limit");
    close(g.accepted, 0.9772444688202123, 1e-9, "accepted, lower limit");
    consistent(&g, "lower limit");
}

/// Two limits: N(0, 1²), T = A = ± 2.5, u_m = 0.005.
#[test]
fn consumer_risk_at_two_limits() {
    let t = Tolerance::new(Some(-2.5), Some(2.5)).unwrap();
    let p = Process::Normal { mean: 0.0, sd: 1.0 };
    let g = global_risks(&p, 0.005, &t, &acceptance_from_guard_band(&t, 0.0)).unwrap();
    close(g.consumer, 6.938309054260898e-5, 1e-8, "R_C, two limits");
    close(g.producer, 7.047863157594154e-5, 1e-8, "R_P, two limits");
    close(g.accepted, 0.9875795738074143, 1e-9, "accepted, two limits");
    consistent(&g, "two limits");
}

/// The guard band w = r·2u_m for a target consumer's risk: the multiplier, the acceptance limit, and the risk
/// recomputed at the limit that is returned.
fn guard_band(p: &Process, t: &Tolerance, um: f64, target: f64, r_ref: f64, limit_ref: f64) {
    let what = format!("u = {um}, target {target:e}");
    let r = guard_band_for_consumer_risk(p, um, t, target).unwrap();
    close(r, r_ref, 1e-8, &format!("r, {what}"));
    let a = acceptance_from_guard_band(t, 2.0 * r * um);
    let limit = a.upper.or(a.lower).unwrap();
    assert!((limit - limit_ref).abs() <= 1e-9 * um, "limit, {what}: got {limit}, expected {limit_ref}");
    let g = global_risks(p, um, t, &a).unwrap();
    close(g.consumer, target, 1e-8, &format!("R_C at the returned limit, {what}"));
    consistent(&g, &what);
}

#[test]
fn guard_band_for_a_consumer_risk_of_1e_4_with_u_0_01() {
    let (p, t) = bearings();
    guard_band(&p, &t, 0.01, 1e-4, 0.48455857810080755, 1.990308828437984);
}

#[test]
fn guard_band_for_a_consumer_risk_of_1e_5_with_u_0_01() {
    let (p, t) = bearings();
    guard_band(&p, &t, 0.01, 1e-5, 0.9931428029917146, 1.9801371439401656);
}

#[test]
fn guard_band_for_a_consumer_risk_of_1e_4_with_u_0_012() {
    let (p, t) = bearings();
    guard_band(&p, &t, 0.012, 1e-4, 0.5316462860843054, 1.9872404891339768);
}

#[test]
fn guard_band_for_a_consumer_risk_of_1e_5_with_u_0_001() {
    let (p, t) = bearings();
    guard_band(&p, &t, 0.001, 1e-5, 0.48727501147344165, 1.9990254499770532);
}

#[test]
fn guard_band_at_a_lower_limit() {
    let t = Tolerance::new(Some(8.0), None).unwrap();
    guard_band(&Process::Normal { mean: 10.0, sd: 1.0 }, &t, 0.01, 1e-4, 0.2675815357593424, 8.005351630715186);
}

#[test]
fn guard_band_at_two_limits() {
    let t = Tolerance::new(Some(-2.5), Some(2.5)).unwrap();
    guard_band(&Process::Normal { mean: 0.0, sd: 1.0 }, &t, 0.005, 1e-5, 0.5946048822677025, 2.4940539511773228);
}

/// A target that no guard band with |r| ≤ 10 reaches is an error that says so.
#[test]
fn target_consumer_risk_that_cannot_be_reached_is_an_error() {
    let (p, t) = bearings();
    // More than the share of non-conforming items (4.2 %): no acceptance limit gives it.
    let e = guard_band_for_consumer_risk(&p, 0.01, &t, 0.5).unwrap_err().to_string();
    assert!(e.contains("conformity") && e.contains("cannot be reached"), "{e}");
    // Far below what a guard band of ten expanded uncertainties leaves.
    let e = guard_band_for_consumer_risk(&p, 0.25, &t, 1e-300).unwrap_err().to_string();
    assert!(e.contains("conformity") && e.contains("cannot be reached"), "{e}");
}

/// Lognormal prior with median 1, T_U = A_U = 1 and u_m = 0.1: (σ of ln η, accepted, R_C, R_P).
const LOGNORMAL: [(f64, f64, f64, f64); 4] = [
    (0.434, 0.4956963599631449, 0.03409811899840532, 0.03840175903526044),
    (1.5, 0.4986589484243102, 0.009995469700868368, 0.011336521276558193),
    (3.0, 0.49932595251552053, 0.005002285804165599, 0.0056763332886450605),
    (3.5, 0.4994219767151313, 0.004288019091162906, 0.00486604237603165),
];

fn lognormal_prior(case: usize) {
    let (sdlog, accepted, consumer, producer) = LOGNORMAL[case];
    let t = Tolerance::new(None, Some(1.0)).unwrap();
    let g = global_risks(&Process::Lognormal { meanlog: 0.0, sdlog }, 0.1, &t, &upper(1.0)).unwrap();
    let what = format!("σ = {sdlog}");
    close(g.accepted, accepted, 1e-6, &format!("accepted, {what}"));
    close(g.consumer, consumer, 1e-6, &format!("R_C, {what}"));
    close(g.producer, producer, 1e-6, &format!("R_P, {what}"));
    close(g.conforming, 0.5, 1e-12, &format!("conforming, {what}"));
    consistent(&g, &what);
}

#[test]
fn lognormal_prior_of_ordinary_width() {
    lognormal_prior(0);
}

#[test]
fn lognormal_prior_sdlog_1_5() {
    lognormal_prior(1);
}

#[test]
fn lognormal_prior_sdlog_3_0() {
    lognormal_prior(2);
}

#[test]
fn lognormal_prior_sdlog_3_5() {
    lognormal_prior(3);
}

/// Whatever the widths of the prior and of the measuring system, the result is a set of probabilities that add
/// up, or an error that names the cause; never a number outside [0, 1].
#[test]
fn risks_are_probabilities_for_every_width_of_prior_and_measurement() {
    let mut priors = Vec::new();
    for sd in [0.01, 0.3, 3.0] {
        priors.push((Process::Normal { mean: 1.0, sd }, true));
    }
    for sd in [0.05, 0.5, 1.0] {
        priors.push((Process::Gamma { mean: 1.0, sd }, true));
    }
    for sdlog in [0.05, 0.434, 1.5, 3.0, 3.5] {
        priors.push((Process::Lognormal { meanlog: 0.0, sdlog }, true));
    }
    // Priors for which an accurate value is not required, only that a wrong one is not returned: a gamma PDF
    // that is unbounded at zero, and lognormal PDFs over tens of decades.
    priors.push((Process::Gamma { mean: 1.0, sd: 2.0 }, false));
    for sdlog in [6.0, 10.0] {
        priors.push((Process::Lognormal { meanlog: 0.0, sdlog }, false));
    }
    let t = Tolerance::new(None, Some(1.2)).unwrap();
    let both = Tolerance::new(Some(0.8), Some(1.2)).unwrap();
    for (p, required) in &priors {
        for um in [1.2e-4, 1.2e-2, 0.12, 1.2] {
            for w in [-2.0 * um, 0.0, 2.0 * um] {
                for tol in [&t, &both] {
                    let a = acceptance_from_guard_band(tol, w);
                    if a.lower.zip(a.upper).is_some_and(|(l, u)| l >= u) {
                        continue;
                    }
                    let what = format!("{p:?}, u = {um}, w = {w}, {tol:?}");
                    match global_risks(p, um, tol, &a) {
                        Ok(g) => consistent(&g, &what),
                        Err(e) => {
                            assert!(!required, "{what}: {e}");
                            assert!(e.to_string().contains("conformity"), "{what}: {e}");
                        }
                    }
                }
            }
        }
    }
}

/// A gamma prior with shape ¼ (mean 1, standard deviation 2) is unbounded at zero. The risks are either the
/// correct ones or an error; the sum of the parts is not silently different from the whole.
#[test]
fn prior_unbounded_at_zero_is_evaluated_or_refused() {
    let t = Tolerance::new(None, Some(2.0)).unwrap();
    match global_risks(&Process::Gamma { mean: 1.0, sd: 2.0 }, 0.1, &t, &upper(2.0)) {
        Ok(g) => {
            close(g.accepted, 0.8462659072326052, 1e-8, "accepted");
            close(g.consumer, 2.701228910430399e-3, 1e-8, "R_C");
            close(g.producer, 2.921725869496229e-3, 1e-8, "R_P");
            consistent(&g, "shape 1/4");
        }
        Err(e) => assert!(e.to_string().contains("conformity"), "{e}"),
    }
}

/// An exponential prior (gamma with shape 1) has its largest density at zero, the end of the support.
#[test]
fn exponential_prior() {
    let t = Tolerance::new(None, Some(2.0)).unwrap();
    let g = global_risks(&Process::Gamma { mean: 1.0, sd: 1.0 }, 0.1, &t, &upper(2.0)).unwrap();
    close(g.accepted, 0.8639863458331508, 1e-9, "accepted");
    close(g.consumer, 5.077944220493127e-3, 1e-8, "R_C");
    close(g.producer, 5.7563151507295995e-3, 1e-8, "R_P");
    consistent(&g, "shape 1");
}
