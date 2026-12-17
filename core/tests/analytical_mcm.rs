//! The Monte Carlo method against output distributions that are known in closed form.
//!
//! The library tests the program against values printed in documents; such a comparison cannot detect an error
//! smaller than the last printed digit. Here the distribution of the output quantity is known exactly, so the mean,
//! the standard deviation, the endpoints of the coverage intervals and the coverage factors of the multivariate
//! regions have exact values, and a bias of the implementation (sampling of an input distribution, correlated
//! sampling, the estimators of JCGM 101 7.6–7.7 and JCGM 102 7.7) can be looked for at any resolution.
//!
//! Each case is run with K seeds of its own, so that the cases are independent of each other. For every statistic
//! the mean over the seeds is compared with the exact value; the
//! standard error of that mean is estimated from the spread over the seeds, so no assumption about the sampling
//! distribution of the statistic is needed. A statistic passes if the deviation is within `T_LIMIT` standard
//! errors. In addition, the share of statistics beyond the two-sided 95 % point of Student's t must stay near 5 %.
//!
//! The exact values are literals computed without the program (closed forms, or numerical integration with SciPy):
//! `tools/research/analytical_reference.py`. The default test uses K = 16 seeds of 2.5 × 10⁵ trials; the ignored
//! test `analytical_suite_full` uses 20 seeds of 10⁶ trials and prints the table of
//! `docs/research/analytical-mc.md`:
//!
//!     cargo test --release -p uncertainty-core --test analytical_mcm -- --ignored --nocapture

use uncertainty_core::mcm::{self, McmOptions, Trials};
use uncertainty_core::multivariate::{self, MultiMcmOptions, MultiTrials, MultivariateModel};
use uncertainty_core::{Distribution, Model};

/// A deviation of more than this many standard errors fails the test. With 15 degrees of freedom the two-sided
/// probability of |t| > 4.5 is 4 × 10⁻⁴ per statistic.
const T_LIMIT: f64 = 4.5;
/// Deviations below this fraction of the standard deviation of the output pass regardless of t: an endpoint that
/// lies on the boundary of the support (the shortest interval of an exponential distribution starts at 0) is
/// estimated by the smallest draw, which differs from the boundary by about 1/M.
const FLOOR: f64 = 1e-4;

const SQRT3: f64 = 1.732_050_807_568_877_2;
const Z975: f64 = 1.959_963_984_540_054; // Φ⁻¹(0.975)

struct Case {
    name: &'static str,
    model: Model,
    mean: f64,
    sd: f64,
    /// 2.5 % and 97.5 % quantiles.
    quantiles: Option<(f64, f64)>,
    /// Shortest 95 % interval, where it is unique.
    shortest: Option<(f64, f64)>,
}

fn normal(mean: f64, sd: f64) -> Distribution {
    Distribution::Normal { mean, sd }
}

fn one(d: Distribution, expr: &str) -> Model {
    Model::builder().quantity("X", d).output("Y", expr).build().unwrap()
}

fn cases() -> Vec<Case> {
    let rect = || Distribution::Rectangular { lower: -SQRT3, upper: SQRT3 };
    let two = |expr: &str, r: Option<f64>| {
        let mut b = Model::builder().quantity("X1", normal(0.0, 1.0)).quantity("X2", normal(0.0, 1.0));
        if let Some(r) = r {
            b = b.correlation("X1", "X2", r);
        }
        b.output("Y", expr).build().unwrap()
    };
    let sym = |h: f64| Some((-h, h));
    vec![
        Case {
            name: "A  sum of four N(0, 1)",
            model: Model::builder()
                .quantity("X1", normal(0.0, 1.0))
                .quantity("X2", normal(0.0, 1.0))
                .quantity("X3", normal(0.0, 1.0))
                .quantity("X4", normal(0.0, 1.0))
                .output("Y", "X1 + X2 + X3 + X4")
                .build()
                .unwrap(),
            mean: 0.0,
            sd: 2.0,
            quantiles: sym(2.0 * Z975),
            shortest: sym(2.0 * Z975),
        },
        Case {
            name: "B  sum of four rectangular (Irwin–Hall)",
            model: Model::builder()
                .quantity("X1", rect())
                .quantity("X2", rect())
                .quantity("X3", rect())
                .quantity("X4", rect())
                .output("Y", "X1 + X2 + X3 + X4")
                .build()
                .unwrap(),
            mean: 0.0,
            sd: 2.0,
            quantiles: sym(3.879_406_741_35),
            shortest: sym(3.879_406_741_35),
        },
        Case {
            name: "C  exp(X), X ~ N(0, 0.5²) (lognormal)",
            model: one(normal(0.0, 0.5), "exp(X)"),
            mean: 1.133_148_453_07,
            sd: 0.603_900_533_211,
            quantiles: Some((0.375_317_857_413, 2.664_408_261_55)),
            shortest: Some((0.261_652_310_057, 2.318_078_759_26)),
        },
        Case {
            name: "D  X1² + X2², independent N(0, 1) (χ², ν = 2)",
            model: two("X1^2 + X2^2", None),
            mean: 2.0,
            sd: 2.0,
            quantiles: Some((0.050_635_615_968_6, 7.377_758_908_23)),
            shortest: Some((0.0, 5.991_464_547_11)),
        },
        Case {
            name: "E  X1 − X2, r = 0.9",
            model: two("X1 - X2", Some(0.9)),
            mean: 0.0,
            sd: 0.447_213_595_5,
            quantiles: sym(0.876_522_540_577),
            shortest: sym(0.876_522_540_577),
        },
        Case {
            name: "F  t, ν = 5",
            model: one(Distribution::StudentT { mean: 0.0, scale: 1.0, dof: 5.0 }, "X"),
            mean: 0.0,
            sd: 1.290_994_448_74,
            quantiles: sym(2.570_581_835_64),
            shortest: sym(2.570_581_835_64),
        },
        Case {
            // The density is U-shaped: two intervals of equal length are the shortest, so none is tested.
            name: "G  arc sine on [−1, 1]",
            model: one(Distribution::Arcsine { lower: -1.0, upper: 1.0 }, "X"),
            mean: 0.0,
            sd: std::f64::consts::FRAC_1_SQRT_2,
            quantiles: sym(0.996_917_333_733),
            shortest: None,
        },
        Case {
            name: "H  triangular on [−1, 1]",
            model: one(Distribution::Triangular { lower: -1.0, upper: 1.0 }, "X"),
            mean: 0.0,
            sd: 0.408_248_290_464,
            quantiles: sym(0.776_393_202_25),
            shortest: sym(0.776_393_202_25),
        },
        Case {
            name: "I  X1·X2, N(1, 0.1²) and N(2, 0.3²)",
            model: Model::builder()
                .quantity("X1", normal(1.0, 0.1))
                .quantity("X2", normal(2.0, 0.3))
                .output("Y", "X1 * X2")
                .build()
                .unwrap(),
            mean: 2.0,
            sd: 0.361_801_050_303,
            quantiles: None,
            shortest: None,
        },
        Case {
            name: "J  X1² + X2², r = 0.9",
            model: two("X1^2 + X2^2", Some(0.9)),
            mean: 2.0,
            sd: 2.690_724_809_41,
            quantiles: Some((0.022_439_108_734_4, 9.648_687_480_66)),
            shortest: None,
        },
        Case {
            name: "K  exponential, mean 2",
            model: one(Distribution::Exponential { mean: 2.0 }, "X"),
            mean: 2.0,
            sd: 2.0,
            quantiles: Some((0.050_635_615_968_6, 7.377_758_908_23)),
            shortest: Some((0.0, 5.991_464_547_11)),
        },
        Case {
            name: "L  gamma, shape 3, scale 2",
            model: one(Distribution::Gamma { shape: 3.0, scale: 2.0 }, "X"),
            mean: 6.0,
            sd: 3.464_101_615_14,
            quantiles: Some((1.237_344_245_79, 14.449_375_335_4)),
            shortest: Some((0.607_001_105_081, 12.802_444_083_9)),
        },
        Case {
            name: "M  beta(2, 5) on [0, 1]",
            model: one(Distribution::Beta { alpha: 2.0, beta: 5.0, lower: 0.0, upper: 1.0 }, "X"),
            mean: 0.285_714_285_714,
            sd: 0.159_719_141_25,
            quantiles: Some((0.043_271_868_292_7, 0.641_234_578_998)),
            shortest: Some((0.017_826_729_570_4, 0.590_617_292_496)),
        },
        Case {
            name: "N  trapezoid on [−1, 1], β = 0.5",
            model: one(Distribution::Trapezoidal { lower: -1.0, upper: 1.0, beta: 0.5 }, "X"),
            mean: 0.0,
            sd: 0.456_435_464_588,
            quantiles: sym(0.806_350_832_69),
            // The density is flat between ±0.5: the shortest interval is unique only because 95 % exceeds the top.
            shortest: sym(0.806_350_832_69),
        },
        Case {
            name: "O  curvilinear trapezoid on [−1, 1], d = 0.3",
            model: one(Distribution::CurvilinearTrapezoid { lower: -1.0, upper: 1.0, d: 0.3 }, "X"),
            mean: 0.0,
            sd: 0.585_946_527_708,
            quantiles: None,
            shortest: None,
        },
        Case {
            name: "P  X1 + 2 X2 − X3, three correlated N(0, 1)",
            model: Model::builder()
                .quantity("X1", normal(0.0, 1.0))
                .quantity("X2", normal(0.0, 1.0))
                .quantity("X3", normal(0.0, 1.0))
                .correlation("X1", "X2", 0.5)
                .correlation("X1", "X3", 0.3)
                .correlation("X2", "X3", -0.2)
                .output("Y", "X1 + 2*X2 - X3")
                .build()
                .unwrap(),
            mean: 0.0,
            sd: 2.863_564_212_66,
            quantiles: sym(5.612_482_724_22),
            shortest: sym(5.612_482_724_22),
        },
        Case {
            name: "Q  X², X ~ N(3, 0.5²) (non-central χ²)",
            model: one(normal(3.0, 0.5), "X^2"),
            mean: 9.25,
            sd: 3.020_761_493_4,
            quantiles: Some((4.080_472_751_55, 15.840_256_658_8)),
            shortest: None,
        },
    ]
}

struct MultiCase {
    name: &'static str,
    model: MultivariateModel,
    k_ellipsoid: f64,
    k_rectangle: f64,
    /// Exact u(y₁) and r(y₁, y₂).
    u1: f64,
    r12: f64,
}

fn multi_cases() -> Vec<MultiCase> {
    let rect = || Distribution::Rectangular { lower: -SQRT3, upper: SQRT3 };
    let build = |b: multivariate::MultivariateBuilder| b.build().unwrap();
    vec![
        MultiCase {
            name: "R  two outputs, normal, r = 0",
            model: build(
                MultivariateModel::builder()
                    .quantity("X1", normal(0.0, 1.0))
                    .quantity("X2", normal(0.0, 1.0))
                    .output("Y1", None, "X1 + X2", None)
                    .output("Y2", None, "X1 - X2", None),
            ),
            k_ellipsoid: 2.447_746_830_68,
            k_rectangle: 2.236_476_644_56,
            u1: std::f64::consts::SQRT_2,
            r12: 0.0,
        },
        MultiCase {
            name: "S  two outputs, normal, r = −0.6",
            model: build(
                MultivariateModel::builder()
                    .quantity("X1", normal(0.0, 1.0))
                    .quantity("X2", normal(0.0, 1.0))
                    .output("Y1", None, "X1", None)
                    .output("Y2", None, "0.8*X2 - 0.6*X1", None),
            ),
            k_ellipsoid: 2.447_746_830_68,
            k_rectangle: 2.198_718_032_81,
            u1: 1.0,
            r12: -0.6,
        },
        MultiCase {
            name: "T  three outputs, normal, independent",
            model: build(
                MultivariateModel::builder()
                    .quantity("X1", normal(0.0, 1.0))
                    .quantity("X2", normal(0.0, 2.0))
                    .quantity("X3", normal(0.0, 3.0))
                    .output("Y1", None, "X1", None)
                    .output("Y2", None, "X2", None)
                    .output("Y3", None, "X3", None),
            ),
            k_ellipsoid: 2.795_483_482_92,
            k_rectangle: 2.387_737_887_07,
            u1: 1.0,
            r12: 0.0,
        },
        MultiCase {
            name: "U  two outputs, rectangular, independent",
            model: build(
                MultivariateModel::builder()
                    .quantity("X1", rect())
                    .quantity("X2", rect())
                    .output("Y1", None, "X1", None)
                    .output("Y2", None, "X2", None),
            ),
            k_ellipsoid: 2.075_185_403_94,
            k_rectangle: 1.688_194_301_61,
            u1: 1.0,
            r12: 0.0,
        },
    ]
}

struct Row {
    case: &'static str,
    statistic: &'static str,
    exact: f64,
    mean: f64,
    /// Standard error of the mean over the seeds.
    se: f64,
    /// Standard deviation of the output quantity (the scale for the bias).
    scale: f64,
}

impl Row {
    fn t(&self) -> f64 {
        if self.se > 0.0 {
            (self.mean - self.exact) / self.se
        } else {
            0.0
        }
    }
    fn bias(&self) -> f64 {
        (self.mean - self.exact) / self.scale
    }
    fn passes(&self) -> bool {
        self.t().abs() <= T_LIMIT || self.bias().abs() <= FLOOR
    }
}

fn summarize(
    case: &'static str,
    scale: f64,
    labels: &[(&'static str, Option<f64>)],
    draws: &[Vec<f64>],
    rows: &mut Vec<Row>,
) {
    let k = draws.len() as f64;
    for (j, (statistic, exact)) in labels.iter().enumerate() {
        let Some(exact) = *exact else { continue };
        let mean = draws.iter().map(|d| d[j]).sum::<f64>() / k;
        let var = draws.iter().map(|d| (d[j] - mean).powi(2)).sum::<f64>() / (k - 1.0);
        rows.push(Row { case, statistic, exact, mean, se: (var / k).sqrt(), scale });
    }
}

fn run_suite(seeds: usize, trials: usize) -> Vec<Row> {
    let first_seed = 601u64;
    let univariate = cases();
    let multi = multi_cases();
    let mut rows = Vec::new();
    std::thread::scope(|scope| {
        let uni: Vec<_> = univariate
            .iter()
            .enumerate()
            .map(|(i, c)| {
                let first_seed = first_seed + 1000 * i as u64;
                scope.spawn(move || {
                    (0..seeds)
                        .map(|s| {
                            let opts = McmOptions {
                                trials: Trials::Fixed(trials),
                                coverage_probability: 0.95,
                                seed: first_seed + s as u64,
                                ..Default::default()
                            };
                            let r = mcm::evaluate(&c.model, &opts).unwrap();
                            vec![
                                r.estimate,
                                r.standard_uncertainty,
                                r.symmetric_interval.0,
                                r.symmetric_interval.1,
                                r.shortest_interval.0,
                                r.shortest_interval.1,
                            ]
                        })
                        .collect::<Vec<_>>()
                })
            })
            .collect();
        let mul: Vec<_> = multi
            .iter()
            .enumerate()
            .map(|(i, c)| {
                let first_seed = first_seed + 1000 * (univariate.len() + i) as u64;
                scope.spawn(move || {
                    (0..seeds)
                        .map(|s| {
                            let opts = MultiMcmOptions {
                                trials: MultiTrials::Fixed(trials),
                                coverage_probability: 0.95,
                                seed: first_seed + s as u64,
                                mesh: 0,
                                keep_values: false,
                            };
                            let r = multivariate::mcm(&c.model, &opts, None).unwrap();
                            vec![r.k_ellipsoid, r.k_rectangle, r.standard_uncertainties[0], r.correlation[0][1]]
                        })
                        .collect::<Vec<_>>()
                })
            })
            .collect();
        for (c, handle) in univariate.iter().zip(uni) {
            let draws = handle.join().unwrap();
            let q = c.quantiles;
            let s = c.shortest;
            let labels = [
                ("mean", Some(c.mean)),
                ("standard deviation", Some(c.sd)),
                ("2.5 % quantile", q.map(|v| v.0)),
                ("97.5 % quantile", q.map(|v| v.1)),
                ("shortest interval, low", s.map(|v| v.0)),
                ("shortest interval, high", s.map(|v| v.1)),
            ];
            summarize(c.name, c.sd, &labels, &draws, &mut rows);
        }
        for (c, handle) in multi.iter().zip(mul) {
            let draws = handle.join().unwrap();
            let labels = [
                ("k of the ellipsoid", Some(c.k_ellipsoid)),
                ("k of the rectangle", Some(c.k_rectangle)),
                ("u(y1)", Some(c.u1)),
                ("r(y1, y2)", Some(c.r12)),
            ];
            summarize(c.name, 1.0, &labels, &draws, &mut rows);
        }
    });
    rows
}

/// Two-sided 95 % point of Student's t for ν = seeds − 1 (15 and 19 degrees of freedom are used).
fn t95(seeds: usize) -> f64 {
    match seeds {
        16 => 2.131,
        20 => 2.093,
        _ => panic!("add the 95 % point of t for {} degrees of freedom", seeds - 1),
    }
}

fn check(rows: &[Row], seeds: usize) {
    let failed: Vec<String> = rows
        .iter()
        .filter(|r| !r.passes())
        .map(|r| {
            format!(
                "{} — {}: exact {}, mean {}, t = {:.2}, bias {:.1e} u",
                r.case,
                r.statistic,
                r.exact,
                r.mean,
                r.t(),
                r.bias()
            )
        })
        .collect();
    assert!(failed.is_empty(), "biased statistics:\n{}", failed.join("\n"));
    // Without bias about 5 % of the statistics lie beyond the 95 % point; a share above 15 % of some 90
    // statistics has a probability below 10⁻⁴.
    let beyond = rows.iter().filter(|r| r.t().abs() > t95(seeds) && r.bias().abs() > FLOOR).count();
    assert!(
        (beyond as f64) <= 0.15 * rows.len() as f64,
        "{beyond} of {} statistics beyond the 95 % point of t",
        rows.len()
    );
}

#[test]
fn analytical_suite() {
    let rows = run_suite(16, 250_000);
    assert_eq!(rows.len(), 17 * 2 + 15 * 2 + 12 * 2 + 4 * 4);
    check(&rows, 16);
}

/// The suite at 20 seeds of 10⁶ trials, with the table of docs/research/analytical-mc.md on standard output.
#[test]
#[ignore = "about a minute; run with --ignored --nocapture to print the table"]
fn analytical_suite_full() {
    let (seeds, trials) = (20, 1_000_000);
    let rows = run_suite(seeds, trials);
    println!("| Case | Statistic | Exact | Mean of {seeds} runs | Standard error | t | Bias / u |");
    println!("|---|---|---|---|---|---|---|");
    for r in &rows {
        println!(
            "| {} | {} | {:.6} | {:.6} | {:.1e} | {:+.2} | {:+.1e} |",
            r.case,
            r.statistic,
            r.exact,
            r.mean,
            r.se,
            r.t(),
            r.bias()
        );
    }
    let ts: Vec<f64> = rows.iter().map(|r| r.t().abs()).collect();
    let beyond = rows.iter().filter(|r| r.t().abs() > t95(seeds)).count();
    let worst = rows.iter().map(|r| r.bias().abs()).fold(0.0, f64::max);
    let resolution = rows.iter().map(|r| r.se / r.scale).fold(0.0, f64::max);
    println!(
        "\n{} statistics; largest |t| {:.2}; beyond the 95 % point of t ({}): {} (expected {:.1}); largest |bias| \
         {:.1e} u; largest standard error {:.1e} u",
        rows.len(),
        ts.iter().cloned().fold(0.0, f64::max),
        t95(seeds),
        beyond,
        0.05 * rows.len() as f64,
        worst,
        resolution
    );
    check(&rows, seeds);
}
