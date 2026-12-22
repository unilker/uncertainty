//! Monte Carlo method for the propagation of distributions
//! (JCGM 101:2008, clause 7) and validation of the GUM uncertainty framework
//! (clause 8).

use crate::distribution::Distribution;
use crate::error::UncError;
use crate::gum::GumResult;
use crate::model::Model;
use crate::rng::Rng;
use crate::special::accurate_sum;

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Trials {
    /// A pre-assigned number of trials M [JCGM 101 7.2].
    Fixed(usize),
    /// Adaptive procedure of JCGM 101 7.9.4.
    Adaptive {
        /// Number of significant decimal digits regarded as meaningful in u(y)
        /// (normally 1 or 2).
        ndig: u32,
        /// The tolerance δ of 7.9.2 is divided by this factor; use 5 to obtain
        /// results for validating the GUM framework [JCGM 101 8.2].
        tolerance_divisor: f64,
        /// Safety limit on the total number of trials.
        max_trials: usize,
    },
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum IntervalKind {
    /// Probabilistically symmetric coverage interval [JCGM 101 7.7.2].
    Symmetric,
    /// Shortest coverage interval [JCGM 101 7.7.2].
    Shortest,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct McmOptions {
    pub trials: Trials,
    pub coverage_probability: f64,
    pub seed: u64,
    /// Interval whose endpoints must stabilize in the adaptive procedure.
    pub interval: IntervalKind,
    pub histogram_bins: usize,
    /// Keep all model values in the result (needed for plots or further use
    /// as an input distribution, JCGM 101 6.5).
    pub keep_values: bool,
}

impl Default for McmOptions {
    fn default() -> Self {
        Self {
            trials: Trials::Fixed(1_000_000),
            coverage_probability: 0.95,
            seed: 1,
            interval: IntervalKind::Shortest,
            histogram_bins: 100,
            keep_values: false,
        }
    }
}

#[derive(Clone, Debug, PartialEq)]
pub struct Histogram {
    pub lower: f64,
    pub bin_width: f64,
    pub counts: Vec<u64>,
    /// Model values below `lower` / above the last bin.
    pub underflow: u64,
    pub overflow: u64,
}

/// A condition the user should know about when reading a Monte Carlo result.
#[derive(Clone, Debug, PartialEq)]
pub enum McmWarning {
    /// An input with a t-distribution of ν ≤ 2 degrees of freedom has no
    /// finite variance (and for ν ≤ 1 no expectation) [JCGM 101 6.4.9.4]:
    /// the standard deviation of the model values does not converge as the
    /// number of trials grows. The coverage intervals remain valid.
    ///
    /// This holds where the model passes the tails of the input on. With
    /// `examined` the model has been found to grow with the input fast enough
    /// for the output quantity to have no finite variance either (see
    /// [`inherits_infinite_variance`]); a model that bounds the input (arctan,
    /// a saturating response) gets no warning. Without it (inputs of a model
    /// with several output quantities) the model has not been examined and
    /// the message states the condition.
    ///
    /// With `no_expectation` the output quantity has no expectation either
    /// (ν ≤ 1 and a model that grows at least as |ξ|^ν in the tails of the
    /// input, or ν ≤ 1 in a model that has not been examined): the average of
    /// the model values does not converge and is no estimate.
    InfiniteVarianceInput { name: String, dof: f64, examined: bool, no_expectation: bool },
    /// An input with a t-distribution of 2 < ν < 4 degrees of freedom has no
    /// finite fourth moment: the standard deviation of the model values (and
    /// any correlation) converges as M^(−(1 − 2/ν)), i.e. M^(−1/3) for ν = 3,
    /// instead of M^(−1/2), and varies from run to run more than for other
    /// inputs. The estimate and the coverage intervals converge at the usual
    /// rate. ν = 4 is the boundary (M^(−1/2) up to a logarithmic factor) and
    /// is left to the sample-based check
    /// ([`McmWarning::ImpreciseStandardUncertainty`]).
    SlowConvergenceInput { name: String, dof: f64 },
    /// The standard uncertainty is not determined to 1 %: its standard error,
    /// estimated from the excess kurtosis κ of the model values as
    /// u·√((κ + 2)/(4M)), exceeds 1 % of u. For a normal output this needs
    /// fewer than 5000 trials; with the default 10⁶ trials it needs κ > 398,
    /// and a very large κ that grows with M indicates an output quantity
    /// without a finite variance (e.g. a denominator whose distribution
    /// includes zero).
    ImpreciseStandardUncertainty { excess_kurtosis: f64, relative_standard_error: f64, trials: usize },
    /// The adaptive procedure stopped at the largest number of trials allowed
    /// before the results had stabilized to the numerical tolerance
    /// [JCGM 101 7.9.4, JCGM 102 7.8.3].
    NotConverged { trials: usize },
}

impl std::fmt::Display for McmWarning {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            McmWarning::InfiniteVarianceInput { name, dof, examined: true, no_expectation: false } => write!(
                f,
                "{name}: t-distribution with {dof} degrees of freedom, which has no finite variance (JCGM 101 \
                 6.4.9.4): the Monte Carlo standard uncertainty does not converge and must not be reported; the \
                 coverage interval remains valid"
            ),
            McmWarning::InfiniteVarianceInput { name, dof, examined: true, no_expectation: true } => write!(
                f,
                "{name}: t-distribution with {dof} degrees of freedom, which has neither an expectation nor a finite \
                 variance (JCGM 101 6.4.9.4): the Monte Carlo estimate and standard uncertainty do not converge and \
                 must not be reported; the coverage interval remains valid and the median locates the quantity"
            ),
            McmWarning::InfiniteVarianceInput { name, dof, examined: false, no_expectation: false } => write!(
                f,
                "{name}: t-distribution with {dof} degrees of freedom, which has no finite variance (JCGM 101 \
                 6.4.9.4): unless the model bounds what this input contributes, the Monte Carlo standard \
                 uncertainties do not converge and must not be reported; the coverage region remains valid"
            ),
            McmWarning::InfiniteVarianceInput { name, dof, examined: false, no_expectation: true } => write!(
                f,
                "{name}: t-distribution with {dof} degrees of freedom, which has neither an expectation nor a finite \
                 variance (JCGM 101 6.4.9.4): unless the model bounds what this input contributes, the Monte Carlo \
                 estimates and standard uncertainties do not converge and must not be reported; the coverage region \
                 remains valid"
            ),
            McmWarning::NotConverged { trials } => write!(
                f,
                "the adaptive procedure stopped at {trials} trials, because a further batch would exceed the largest \
                 number allowed, before the results had stabilized to the numerical tolerance: they are not \
                 established to the number of significant digits asked for — allow more trials"
            ),
            McmWarning::SlowConvergenceInput { name, dof } => write!(
                f,
                "{name}: t-distribution with {dof} degrees of freedom, which has no finite fourth moment: to the \
                 extent that this input contributes, the Monte Carlo standard uncertainty converges as \
                 M^(−(1 − 2/ν)) instead of M^(−1/2) and varies between runs more than the estimate and the coverage \
                 interval do — repeat with other seeds before reporting its second digit"
            ),
            McmWarning::ImpreciseStandardUncertainty { excess_kurtosis, relative_standard_error, trials } => write!(
                f,
                "the Monte Carlo standard uncertainty is determined to about {} % only (standard error, from {trials} \
                 trials and the excess kurtosis {} of the model values): use more trials; if the excess kurtosis stays \
                 large or grows with the number of trials, the output quantity may have no finite variance (e.g. a \
                 denominator whose distribution includes zero) — report the coverage interval in that case",
                percent(*relative_standard_error),
                kurtosis(*excess_kurtosis)
            ),
        }
    }
}

/// A relative standard error as a percentage with two significant digits at
/// most.
pub fn percent(x: f64) -> String {
    let v = 100.0 * x;
    if v >= 10.0 {
        format!("{v:.0}")
    } else {
        format!("{v:.1}")
    }
}

/// An excess kurtosis for a message.
pub fn kurtosis(k: f64) -> String {
    if k.abs() >= 100.0 {
        format!("{k:.0}")
    } else {
        format!("{k:.1}")
    }
}

/// Warnings that follow from the input distributions alone (a model that is
/// not examined, see [`McmWarning::InfiniteVarianceInput`]).
pub fn input_warnings(inputs: &[crate::model::InputQuantity]) -> Vec<McmWarning> {
    let mut out = Vec::new();
    for q in inputs {
        if let Distribution::StudentT { scale, dof, .. } = q.distribution {
            if scale > 0.0 {
                student_warning(&q.name, dof, false, false, &mut out);
            }
        }
    }
    out
}

/// Warnings that follow from the input distributions and from the way the
/// model depends on the inputs concerned.
pub fn model_input_warnings(model: &Model) -> Vec<McmWarning> {
    let x = model.estimates();
    let u: Vec<f64> = model.inputs.iter().map(|q| q.gum_standard_uncertainty()).collect();
    let mut out = Vec::new();
    for (i, q) in model.inputs.iter().enumerate() {
        if let Distribution::StudentT { scale, dof, .. } = q.distribution {
            let f = |v: &[f64]| model.evaluate(v);
            if scale > 0.0 && (dof > 2.0 || inherits_infinite_variance(&f, &x, &u, i, scale, dof)) {
                // E|f(ξ)| diverges when |f| grows at least as |ξ|^ν: the same probe with twice the exponent.
                let no_expectation = dof <= 1.0 && inherits_infinite_variance(&f, &x, &u, i, scale, 2.0 * dof);
                student_warning(&q.name, dof, true, no_expectation, &mut out);
            }
        }
    }
    out
}

/// The warning for a (multivariate) t-distribution with ν degrees of freedom.
///
/// `no_expectation` says, for ν ≤ 1 in a model that has been examined, whether
/// the model passes on enough of the tails for the output quantity to have no
/// expectation; a model that has not been examined is taken to.
pub(crate) fn student_warning(name: &str, dof: f64, examined: bool, no_expectation: bool, out: &mut Vec<McmWarning>) {
    if dof <= 2.0 {
        let no_expectation = dof <= 1.0 && (no_expectation || !examined);
        out.push(McmWarning::InfiniteVarianceInput { name: name.to_string(), dof, examined, no_expectation });
    } else if dof < 4.0 {
        out.push(McmWarning::SlowConvergenceInput { name: name.to_string(), dof });
    }
}

/// Whether the output quantity has no finite variance because of input `i`,
/// a t-distribution with ν ≤ 2 degrees of freedom and the given scale.
///
/// The density of the input falls as |ξ|^−(ν+1): E[f(ξ)²] diverges when |f|
/// grows at least as |ξ|^(ν/2), and is finite when the model bounds the input
/// (arctan, a saturating response) or grows more slowly (a logarithm). The
/// growth is read from model values far in both tails: 10⁶, 10⁸, 10¹⁰, 10¹¹
/// and 10¹² scale parameters from the estimate; the change of the model value
/// must not decrease along them, and its exponent over the last decade is
/// compared with ν/2. The other inputs are at their estimates and at their
/// estimates plus and minus one standard uncertainty, since a product X·Z
/// with z = 0 does not grow at the estimates. A model value that is not
/// finite there counts as growth. This is a probe: a model that starts to
/// grow beyond 10¹² scale parameters is not found, and the check of the model
/// values themselves ([`McmWarning::ImpreciseStandardUncertainty`]) remains.
pub(crate) fn inherits_infinite_variance(
    f: &dyn Fn(&[f64]) -> f64,
    x: &[f64],
    u: &[f64],
    i: usize,
    scale: f64,
    nu: f64,
) -> bool {
    const DISTANCES: [f64; 5] = [1e6, 1e8, 1e10, 1e11, 1e12];
    // A bounded model changes by a vanishing fraction over the last decade: its exponent is zero.
    let exponent = (0.5 * nu - 0.01).max(0.005);
    let mut at = x.to_vec();
    for shift in [0.0, 1.0, -1.0] {
        for (j, v) in at.iter_mut().enumerate() {
            *v = if j == i { x[j] } else { x[j] + shift * u[j] };
        }
        let base = f(&at);
        if !base.is_finite() {
            // The model is not defined with the other inputs displaced: nothing is learnt from this setting.
            continue;
        }
        for sign in [1.0, -1.0] {
            let mut change = [0.0; 5];
            for (c, t) in change.iter_mut().zip(DISTANCES) {
                at[i] = x[i] + sign * t * scale;
                *c = (f(&at) - base).abs();
            }
            at[i] = x[i];
            if change.iter().any(|c| !c.is_finite()) {
                return true;
            }
            let grows = change.windows(2).all(|w| w[1] >= w[0]) && change[4] > change[3];
            if grows && (change[3] == 0.0 || (change[4] / change[3]).log10() >= exponent) {
                return true;
            }
        }
    }
    false
}

#[derive(Clone, Debug, PartialEq)]
pub struct McmResult {
    /// Average of the model values ỹ [JCGM 101 eq. (16)].
    pub estimate: f64,
    /// Standard deviation u(ỹ) [JCGM 101 eq. (17)].
    pub standard_uncertainty: f64,
    pub coverage_probability: f64,
    pub symmetric_interval: (f64, f64),
    pub shortest_interval: (f64, f64),
    /// Standard errors of the two endpoints of the probabilistically symmetric
    /// interval, which the Monte Carlo sampling leaves in them (see
    /// [`symmetric_endpoint_errors`]).
    pub symmetric_interval_se: (f64, f64),
    /// Standard errors of the two endpoints of the shortest interval (see
    /// [`shortest_endpoint_errors`]); `None` when the trials are too few to
    /// estimate them.
    pub shortest_interval_se: Option<(f64, f64)>,
    /// Half-width U of the coverage interval symmetric about the estimate,
    /// Pr(|Y − ỹ| ≤ U) = p: the expanded uncertainty in the definition
    /// proposed by JCGM-WG1/WG2 (JCGM-WG1 News, December 2025).
    pub expanded_about_estimate: f64,
    pub median: f64,
    pub skewness: f64,
    pub excess_kurtosis: f64,
    pub trials: usize,
    /// Number of sequential runs (adaptive procedure); 1 for fixed M.
    pub runs: usize,
    /// False if the adaptive procedure hit `max_trials` before stabilizing.
    pub converged: bool,
    /// Numerical tolerance reached by the adaptive procedure (None for fixed M).
    pub tolerance: Option<f64>,
    pub seed: u64,
    pub histogram: Histogram,
    pub values: Option<Vec<f64>>,
    pub warnings: Vec<McmWarning>,
}

impl McmResult {
    pub fn interval(&self, kind: IntervalKind) -> (f64, f64) {
        match kind {
            IntervalKind::Symmetric => self.symmetric_interval,
            IntervalKind::Shortest => self.shortest_interval,
        }
    }

    /// False when an input passes on tails without a finite variance: the
    /// standard deviation of the model values then estimates nothing.
    pub fn standard_uncertainty_exists(&self) -> bool {
        !self.warnings.iter().any(|w| matches!(w, McmWarning::InfiniteVarianceInput { examined: true, .. }))
    }

    /// False when an input passes on tails without an expectation: the
    /// average of the model values then estimates nothing.
    pub fn estimate_exists(&self) -> bool {
        !self
            .warnings
            .iter()
            .any(|w| matches!(w, McmWarning::InfiniteVarianceInput { examined: true, no_expectation: true, .. }))
    }

    /// Standard errors of the endpoints of the interval of the given kind.
    pub fn interval_se(&self, kind: IntervalKind) -> Option<(f64, f64)> {
        match kind {
            IntervalKind::Symmetric => Some(self.symmetric_interval_se),
            IntervalKind::Shortest => self.shortest_interval_se,
        }
    }
}

/// Correlated Gaussian group: input indices, means, lower Cholesky factor.
type GaussianGroup = (Vec<usize>, Vec<f64>, Vec<Vec<f64>>);

/// Multivariate t-distribution t_ν(x̄, S/n) for a group of inputs
/// [JCGM 102 5.3.2]: input indices, x̄, lower Cholesky factor of S/n, ν.
pub(crate) type StudentGroup = (Vec<usize>, Vec<f64>, Vec<Vec<f64>>, f64);

/// Draws input vectors from the assigned (joint) distribution.
pub(crate) struct Sampler {
    independent: Vec<(usize, Distribution)>,
    groups: Vec<GaussianGroup>,
    students: Vec<StudentGroup>,
    z: Vec<f64>,
}

impl Sampler {
    pub(crate) fn new(model: &Model) -> Result<Self, UncError> {
        Self::with_students(model, Vec::new())
    }

    /// As [`Sampler::new`], with groups of inputs drawn jointly from
    /// multivariate t-distributions; their correlations in `model` are used
    /// by the GUM framework only.
    pub(crate) fn with_students(model: &Model, students: Vec<StudentGroup>) -> Result<Self, UncError> {
        let n = model.n_inputs();
        let in_student = |i: usize| students.iter().any(|g| g.0.contains(&i));
        // Connected components of the correlation graph.
        let mut group_of = vec![usize::MAX; n];
        for i in 0..n {
            if in_student(i) {
                group_of[i] = usize::MAX - 1;
            }
        }
        let mut groups_idx: Vec<Vec<usize>> = Vec::new();
        for start in 0..n {
            if group_of[start] != usize::MAX {
                continue;
            }
            let g = groups_idx.len();
            let mut stack = vec![start];
            let mut members = Vec::new();
            group_of[start] = g;
            while let Some(i) = stack.pop() {
                members.push(i);
                for j in 0..n {
                    if i != j && model.correlation[i][j] != 0.0 && group_of[j] == usize::MAX {
                        group_of[j] = g;
                        stack.push(j);
                    }
                }
            }
            members.sort_unstable();
            groups_idx.push(members);
        }

        let mut independent = Vec::new();
        let mut groups = Vec::new();
        let mut max_group = students.iter().map(|g| g.0.len()).max().unwrap_or(0);
        for members in groups_idx {
            if members.len() == 1 {
                let i = members[0];
                independent.push((i, model.inputs[i].distribution.clone()));
                continue;
            }
            let mut means = Vec::with_capacity(members.len());
            let mut sds = Vec::with_capacity(members.len());
            for &i in &members {
                match model.inputs[i].distribution {
                    Distribution::Normal { mean, sd } => {
                        means.push(mean);
                        sds.push(sd);
                    }
                    ref other => {
                        return Err(UncError::Unsupported(format!(
                            "Monte Carlo sampling of correlated inputs requires a joint (multivariate \
                             Gaussian) distribution [JCGM 101 6.4.8]; '{}' is {}",
                            model.inputs[i].name,
                            other.kind()
                        )))
                    }
                }
            }
            // The factor of the covariance matrix V = D R D (D the standard deviations) is D times the factor of
            // the correlation matrix R. The covariances themselves are not formed: the product of two standard
            // deviations overflows above about 10¹⁵⁴ and underflows below 10⁻¹⁵⁴, where the factor of V would
            // be refused or come out as zero, although the quantities are sampled without difficulty.
            let m = members.len();
            let mut r = vec![vec![0.0; m]; m];
            for a in 0..m {
                for b in 0..m {
                    r[a][b] = if a == b { 1.0 } else { model.correlation[members[a]][members[b]] };
                }
            }
            let names: Vec<&str> = members.iter().map(|&i| model.inputs[i].name.as_str()).collect();
            let mut l = cholesky(&r).ok_or_else(|| {
                UncError::InvalidCorrelation(format!(
                    "the covariance matrix of {} is not positive definite [JCGM 101 C.5.2 note 2]",
                    names.join(", ")
                ))
            })?;
            for (row, sd) in l.iter_mut().zip(&sds) {
                for element in row.iter_mut() {
                    *element *= sd;
                }
            }
            max_group = max_group.max(m);
            groups.push((members, means, l));
        }
        Ok(Self { independent, groups, students, z: vec![0.0; max_group] })
    }

    #[inline]
    pub(crate) fn draw(&mut self, rng: &mut Rng, x: &mut [f64]) {
        for (i, d) in &self.independent {
            x[*i] = d.sample(rng);
        }
        for (members, means, l) in &self.groups {
            let m = members.len();
            for k in 0..m {
                self.z[k] = rng.normal();
            }
            // X = µ + L z  [JCGM 101 Table C.4, with L = Rᵀ]
            for a in 0..m {
                let mut v = means[a];
                for b in 0..=a {
                    v += l[a][b] * self.z[b];
                }
                x[members[a]] = v;
            }
        }
        // ξ = x̄ + L z √(ν/w), w ~ χ²_ν  [JCGM 102 5.3.2.4]
        for (members, means, l, nu) in &self.students {
            let m = members.len();
            for k in 0..m {
                self.z[k] = rng.normal();
            }
            let f = (nu / (2.0 * rng.gamma(0.5 * nu))).sqrt();
            for a in 0..m {
                let mut v = 0.0;
                for b in 0..=a {
                    v += l[a][b] * self.z[b];
                }
                x[members[a]] = means[a] + f * v;
            }
        }
    }
}

/// Lower-triangular Cholesky factor L with V = L Lᵀ, or None if V is not
/// positive semi-definite (within rounding) or has an element that is not
/// finite. A zero pivot is accepted when the corresponding row is fully
/// determined by earlier rows (|r| = 1).
///
/// Two tolerances, both relative to √v_ii·√v_jj (the product of the standard
/// deviations, formed so that it does not overflow where the variances do
/// not). A matrix is rejected when a pivot is below −10⁻¹² or an element of a
/// row without pivot above 10⁻¹²: correlation coefficients are given to a
/// few digits and may miss positive semi-definiteness by their rounding. A
/// pivot is taken as zero only within the rounding error of its own
/// evaluation, v_ii − Σ l_ik², a few units in the last place per term
/// (64·n·ε, 3 × 10⁻¹⁴ for two quantities): r = 1 − 10⁻¹³ leaves the pivot
/// 1 − r² = 2 × 10⁻¹³, which is not zero.
pub fn cholesky(v: &[Vec<f64>]) -> Option<Vec<Vec<f64>>> {
    let n = v.len();
    if v.iter().flatten().any(|e| !e.is_finite()) {
        return None;
    }
    let zero = 64.0 * n as f64 * f64::EPSILON;
    // √ of a negative variance is NaN: `max` then leaves the smallest positive number, and the pivot is rejected.
    let sd: Vec<f64> = (0..n).map(|i| v[i][i].sqrt()).collect();
    let mut l = vec![vec![0.0; n]; n];
    for i in 0..n {
        for j in 0..=i {
            let mut s = v[i][j];
            for k in 0..j {
                s -= l[i][k] * l[j][k];
            }
            let scale = (sd[i] * sd[j]).max(f64::MIN_POSITIVE);
            if i == j {
                if s < -1e-12 * scale {
                    return None;
                }
                l[i][i] = if s > zero * scale { s.sqrt() } else { 0.0 };
            } else if l[j][j] > 0.0 {
                l[i][j] = s / l[j][j];
            } else if s.abs() > 1e-12 * scale {
                return None;
            }
        }
    }
    Some(l)
}

struct Runner {
    program: crate::expr::Program,
    sampler: Sampler,
    rng: Rng,
    x: Vec<f64>,
    stack: Vec<f64>,
}

impl Runner {
    fn run(&mut self, m: usize, out: &mut Vec<f64>) -> Result<(), UncError> {
        let mut bad = 0usize;
        out.reserve(m);
        for _ in 0..m {
            self.sampler.draw(&mut self.rng, &mut self.x);
            let y = self.program.eval_with(&self.x, &mut self.stack);
            if y.is_finite() {
                out.push(y);
            } else {
                bad += 1;
            }
        }
        if bad > 0 {
            return Err(UncError::NonFiniteModelValues { count: bad, trials: m });
        }
        Ok(())
    }
}

/// Number of model values q covering probability p among M sorted values
/// [JCGM 101 7.7.2].
pub(crate) fn coverage_count(m: usize, p: f64) -> usize {
    let pm = p * m as f64;
    if (pm - pm.round()).abs() < 1e-9 * pm.max(1.0) {
        pm.round() as usize
    } else {
        (pm + 0.5).floor() as usize
    }
}

/// Probabilistically symmetric and shortest coverage intervals from sorted
/// model values [JCGM 101 7.7.2]. Indices in the standard are 1-based.
pub fn coverage_intervals(sorted: &[f64], p: f64) -> ((f64, f64), (f64, f64)) {
    let m = sorted.len();
    let q = coverage_count(m, p).clamp(1, m - 1);
    let r_sym = (m - q).div_ceil(2);
    let r_sym = r_sym.max(1);
    let symmetric = (sorted[r_sym - 1], sorted[r_sym + q - 1]);
    let mut best_r = 1;
    let mut best_len = f64::INFINITY;
    for r in 1..=(m - q) {
        let len = sorted[r + q - 1] - sorted[r - 1];
        if len < best_len {
            best_len = len;
            best_r = r;
        }
    }
    let shortest = (sorted[best_r - 1], sorted[best_r + q - 1]);
    (symmetric, shortest)
}

/// Standard errors of the endpoints of the probabilistically symmetric
/// interval, from sorted model values.
///
/// The endpoints are order statistics. The rank of the 100a % quantile among
/// M values has the standard deviation d = √(M a (1 − a)), so that the
/// standard error of the quantile is d times the spacing of the values per
/// rank there. The spacing is taken over the ranks within 4d of the endpoint,
/// which needs no assumption about the distribution (over 8d ranks the
/// spacing is itself known to 1/√(8d): 5 % for 10⁵ values and p = 0.95, 3 %
/// for 10⁶).
pub fn symmetric_endpoint_errors(sorted: &[f64], p: f64) -> (f64, f64) {
    let m = sorted.len();
    let q = coverage_count(m, p).clamp(1, m - 1);
    let r = (m - q).div_ceil(2).max(1);
    let se = |i: usize| {
        let a = (i as f64 + 0.5) / m as f64;
        let d = (m as f64 * a * (1.0 - a)).sqrt();
        let lo = (i as f64 - 4.0 * d).floor().max(0.0) as usize;
        let hi = ((i as f64 + 4.0 * d).ceil() as usize).min(m - 1);
        if hi == lo {
            0.0
        } else {
            (sorted[hi] - sorted[lo]) * d / (hi - lo) as f64
        }
    };
    (se(r - 1), se(r + q - 1))
}

/// Standard errors of the endpoints of the shortest interval, from the model
/// values in the order in which they were drawn.
///
/// The position of the shortest interval is the minimum of a noisy function,
/// and its endpoints converge more slowly than quantiles do: as M^(−1/3) for
/// a distribution with a single shortest interval (Kim and Pollard, Cube root
/// asymptotics, Ann. Statist. 18 (1990) 191–219), and not at all where
/// intervals of the same length lie side by side (a rectangular
/// distribution). No formula covers these cases, so the errors are measured:
/// the values are cut into h blocks, the shortest interval of each block is
/// formed, and the standard deviation of the block endpoints is the error at
/// the size of a block. This is done for up to three block sizes (h = 256,
/// 64 and 16 where a block then holds at least J = 100/(1 − p) values, the
/// smallest number for which JCGM 101 7.9.4 forms an interval); the line
/// through the logarithms gives the rate, which is limited to the range from
/// 0 (no convergence) to −1/3, and the error at M. A rate faster than the
/// cube root, which small blocks show while the quantile noise still
/// dominates in them, is not extrapolated.
///
/// Returns `None` for fewer than 8 J values.
pub fn shortest_endpoint_errors(draws: &[f64], p: f64) -> Option<(f64, f64)> {
    let m = draws.len();
    let j_min = (100.0 / (1.0 - p)).ceil() as usize;
    let mut blocks = 256usize;
    while blocks >= 8 && m / blocks < j_min {
        blocks /= 2;
    }
    if blocks < 8 {
        return None;
    }
    // (ln b, sd of the lower endpoints, sd of the upper endpoints, degrees of freedom)
    let mut levels: Vec<(f64, [f64; 2], f64)> = Vec::new();
    let mut buffer: Vec<f64> = Vec::new();
    for _ in 0..3 {
        if blocks < 8 {
            break;
        }
        let size = m / blocks;
        let (mut low, mut high) = (Vec::with_capacity(blocks), Vec::with_capacity(blocks));
        for block in draws.chunks_exact(size).take(blocks) {
            buffer.clear();
            buffer.extend_from_slice(block);
            buffer.sort_unstable_by(f64::total_cmp);
            let (_, shortest) = coverage_intervals(&buffer, p);
            low.push(shortest.0);
            high.push(shortest.1);
        }
        let sd = |v: &[f64]| sd_of_average(v) * (v.len() as f64).sqrt();
        levels.push(((size as f64).ln(), [sd(&low), sd(&high)], (blocks - 1) as f64));
        blocks /= 4;
    }
    let ln_m = (m as f64).ln();
    let at_m = |end: usize| -> f64 {
        let sds: Vec<f64> = levels.iter().map(|l| l.1[end]).collect();
        if sds.iter().any(|s| !s.is_finite()) {
            return f64::INFINITY;
        }
        if sds.iter().all(|&s| s == 0.0) {
            return 0.0;
        }
        if sds.contains(&0.0) {
            // No line through logarithms: the largest of the levels, each at the cube-root rate.
            return levels.iter().map(|l| l.1[end] * ((l.0 - ln_m) / 3.0).exp()).fold(0.0, f64::max);
        }
        let weight: f64 = levels.iter().map(|l| l.2).sum();
        let x_mean = levels.iter().map(|l| l.2 * l.0).sum::<f64>() / weight;
        let y_mean = levels.iter().map(|l| l.2 * l.1[end].ln()).sum::<f64>() / weight;
        let sxx: f64 = levels.iter().map(|l| l.2 * (l.0 - x_mean).powi(2)).sum();
        let sxy: f64 = levels.iter().map(|l| l.2 * (l.0 - x_mean) * (l.1[end].ln() - y_mean)).sum();
        let rate = if sxx > 0.0 { (sxy / sxx).clamp(-1.0 / 3.0, 0.0) } else { -1.0 / 3.0 };
        (y_mean + rate * (ln_m - x_mean)).exp()
    };
    Some((at_m(0), at_m(1)))
}

/// Smallest half-width U with at least the fraction p of the values in
/// [c − U, c + U] (the q-th smallest |y_r − c|, q as for the coverage
/// intervals [JCGM 101 7.7.1]).
pub fn half_width_about(values: &[f64], c: f64, p: f64) -> f64 {
    let m = values.len();
    let q = coverage_count(m, p).clamp(1, m);
    let mut d: Vec<f64> = values.iter().map(|v| (v - c).abs()).collect();
    let (_, kth, _) = d.select_nth_unstable_by(q - 1, f64::total_cmp);
    *kth
}

/// Numerical tolerance δ associated with a value z expressed to `ndig`
/// significant decimal digits [JCGM 101 7.9.2].
pub fn numerical_tolerance(z: f64, ndig: u32) -> f64 {
    assert!(ndig >= 1);
    let z = z.abs();
    if z == 0.0 || !z.is_finite() {
        return 0.0;
    }
    let mut l = z.log10().floor() as i32 - ndig as i32 + 1;
    // Rounding to ndig digits may carry into an extra digit (e.g. 0.0996 → 0.1).
    let c = (z / 10f64.powi(l)).round();
    if c >= 10f64.powi(ndig as i32) {
        l += 1;
    }
    0.5 * 10f64.powi(l)
}

fn mean_and_sd(values: &[f64]) -> (f64, f64) {
    let n = values.len() as f64;
    let mean = accurate_sum(values) / n;
    // Two-pass formula (JCGM 101 7.6 note 1), compensated.
    let mut sum = 0.0;
    let mut comp = 0.0;
    for &v in values {
        let d = (v - mean) * (v - mean);
        let t = sum + d;
        comp += if sum >= d { (sum - t) + d } else { (d - t) + sum };
        sum = t;
    }
    let var = if values.len() > 1 { (sum + comp) / (n - 1.0) } else { 0.0 };
    (mean, var.sqrt())
}

struct RunSummary {
    mean: f64,
    sd: f64,
    low: f64,
    high: f64,
}

fn summarize(values: &mut [f64], p: f64, kind: IntervalKind) -> RunSummary {
    let (mean, sd) = mean_and_sd(values);
    values.sort_unstable_by(f64::total_cmp);
    let (sym, short) = coverage_intervals(values, p);
    let (low, high) = match kind {
        IntervalKind::Symmetric => sym,
        IntervalKind::Shortest => short,
    };
    RunSummary { mean, sd, low, high }
}

/// Standard deviation of the average of h values [JCGM 101 7.9.4 g)].
fn sd_of_average(v: &[f64]) -> f64 {
    let h = v.len() as f64;
    let mean = v.iter().sum::<f64>() / h;
    (v.iter().map(|x| (x - mean).powi(2)).sum::<f64>() / (h * (h - 1.0))).sqrt()
}

/// Applies the Monte Carlo method to a model.
pub fn evaluate(model: &Model, options: &McmOptions) -> Result<McmResult, UncError> {
    let p = options.coverage_probability;
    if !(p > 0.0 && p < 1.0) {
        return Err(UncError::InvalidOption("coverage probability must lie in (0, 1)".into()));
    }
    let program = model.expr.compile();
    let mut runner = Runner {
        stack: Vec::with_capacity(program.stack_size()),
        program,
        sampler: Sampler::new(model)?,
        rng: Rng::new(options.seed),
        x: vec![0.0; model.n_inputs()],
    };

    // Smallest M for which a 100p % interval is meaningful [JCGM 101 7.2.2].
    let j_min = (100.0 / (1.0 - p)).ceil() as usize;

    let mut values: Vec<f64> = Vec::new();
    let (runs, converged, tolerance) = match options.trials {
        Trials::Fixed(m) => {
            if m < 2 || coverage_count(m, p) >= m {
                return Err(UncError::InvalidOption(format!(
                    "M = {m} trials is too small for a {p} coverage interval (need M ≫ 1/(1 − p))"
                )));
            }
            runner.run(m, &mut values)?;
            (1, true, None)
        }
        Trials::Adaptive { ndig, tolerance_divisor, max_trials } => {
            if ndig == 0 || !(tolerance_divisor >= 1.0) {
                return Err(UncError::InvalidOption("adaptive MCM needs ndig ≥ 1 and divisor ≥ 1".into()));
            }
            let m = j_min.max(10_000);
            // The procedure compares the results of batches of M = max(J, 10⁴) trials and needs two of them
            // before it can decide anything [JCGM 101 7.9.4 b), g)].
            if max_trials < 2 * m {
                return Err(UncError::InvalidOption(format!(
                    "the adaptive procedure runs batches of {m} trials and needs at least two of them (JCGM 101 \
                     7.9.4): max_trials = {max_trials} is too small — allow at least {} trials or give a fixed number",
                    2 * m
                )));
            }
            let mut stats: Vec<RunSummary> = Vec::new();
            let mut chunk = Vec::with_capacity(m);
            let mut converged = false;
            let mut delta = 0.0;
            loop {
                chunk.clear();
                runner.run(m, &mut chunk)?;
                values.extend_from_slice(&chunk);
                stats.push(summarize(&mut chunk, p, options.interval));
                if stats.len() >= 2 {
                    let s_y = sd_of_average(&stats.iter().map(|s| s.mean).collect::<Vec<_>>());
                    let s_u = sd_of_average(&stats.iter().map(|s| s.sd).collect::<Vec<_>>());
                    let s_lo = sd_of_average(&stats.iter().map(|s| s.low).collect::<Vec<_>>());
                    let s_hi = sd_of_average(&stats.iter().map(|s| s.high).collect::<Vec<_>>());
                    let (_, u_all) = mean_and_sd(&values);
                    delta = numerical_tolerance(u_all, ndig) / tolerance_divisor;
                    if [s_y, s_u, s_lo, s_hi].iter().all(|s| 2.0 * s <= delta) {
                        converged = true;
                        break;
                    }
                }
                if values.len() + m > max_trials {
                    break;
                }
            }
            (stats.len(), converged, Some(delta))
        }
    };

    let trials = values.len();
    let (mean, sd) = mean_and_sd(&values);
    let n = trials as f64;
    if !mean.is_finite() || !sd.is_finite() {
        return Err(UncError::NotRepresentable(
            "the mean or the standard deviation of the model values overflows; express the quantities in other units"
                .into(),
        ));
    }
    let (mut m3, mut m4) = (0.0, 0.0);
    for &v in &values {
        let d = v - mean;
        let d2 = d * d;
        m3 += d2 * d;
        m4 += d2 * d2;
    }
    let pop_var = sd * sd * (n - 1.0) / n;
    let (skewness, excess_kurtosis) =
        if pop_var > 0.0 { (m3 / n / pop_var.powf(1.5), m4 / n / (pop_var * pop_var) - 3.0) } else { (0.0, 0.0) };
    let shortest_interval_se = shortest_endpoint_errors(&values, p);
    values.sort_unstable_by(f64::total_cmp);
    if sd * sd < f64::MIN_POSITIVE && values[0] < values[trials - 1] {
        return Err(UncError::NotRepresentable(
            "the standard deviation of the model values underflows; express the quantities in other units".into(),
        ));
    }
    let mut warnings = model_input_warnings(model);
    if !converged {
        warnings.push(McmWarning::NotConverged { trials });
    }
    let relative_standard_error = ((excess_kurtosis + 2.0).max(0.0) / (4.0 * n)).sqrt();
    // Where an input is known to leave the output quantity without a finite variance, that is the warning: more
    // trials, which the warning on the precision asks for, would not help.
    let no_variance = warnings.iter().any(|w| matches!(w, McmWarning::InfiniteVarianceInput { examined: true, .. }));
    if relative_standard_error > 0.01 && !no_variance {
        warnings.push(McmWarning::ImpreciseStandardUncertainty { excess_kurtosis, relative_standard_error, trials });
    }
    let (symmetric_interval, shortest_interval) = coverage_intervals(&values, p);
    let symmetric_interval_se = symmetric_endpoint_errors(&values, p);
    let expanded_about_estimate = half_width_about(&values, mean, p);
    let median = if trials % 2 == 1 { values[trials / 2] } else { 0.5 * (values[trials / 2 - 1] + values[trials / 2]) };
    let histogram = histogram(&values, options.histogram_bins.max(1));

    Ok(McmResult {
        estimate: mean,
        standard_uncertainty: sd,
        coverage_probability: p,
        symmetric_interval,
        shortest_interval,
        symmetric_interval_se,
        shortest_interval_se,
        expanded_about_estimate,
        median,
        skewness,
        excess_kurtosis,
        trials,
        runs,
        converged,
        tolerance,
        seed: options.seed,
        histogram,
        values: if options.keep_values { Some(values) } else { None },
        warnings,
    })
}

/// Histogram over the central 99.9 % of the sorted model values.
fn histogram(sorted: &[f64], bins: usize) -> Histogram {
    let m = sorted.len();
    let lo = sorted[((m as f64) * 0.0005) as usize];
    let hi = sorted[(((m as f64) * 0.9995) as usize).min(m - 1)];
    let width = if hi > lo { (hi - lo) / bins as f64 } else { 1.0 };
    let mut counts = vec![0u64; bins];
    let (mut under, mut over) = (0u64, 0u64);
    for &v in sorted {
        if v < lo {
            under += 1;
        } else {
            let b = ((v - lo) / width) as usize;
            if b < bins {
                counts[b] += 1;
            } else if v <= hi {
                counts[bins - 1] += 1;
            } else {
                over += 1;
            }
        }
    }
    Histogram { lower: lo, bin_width: width, counts, underflow: under, overflow: over }
}

/// What a comparison of the GUM uncertainty framework with the Monte Carlo
/// method shows.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Verdict {
    /// The results agree to the numerical tolerance.
    Validated,
    /// The results differ by more than the numerical tolerance.
    NotValidated,
    /// The Monte Carlo results are not determined well enough to decide: the
    /// difference lies within their sampling error of the tolerance, or the
    /// sampling error cannot be estimated.
    Inconclusive,
}

/// One comparison of a difference d with its tolerance, given the standard
/// error s of the Monte Carlo value in the difference.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Comparison {
    Within,
    Beyond,
    Unclear,
}

/// Compares a difference with a tolerance [JCGM 101 8.1.3, JCGM 102 8.1].
///
/// JCGM 101 8.2 asks that the Monte Carlo results of a validation be obtained
/// with the numerical tolerance δ/5, which the adaptive procedure reads as
/// 2s ≤ δ/5 (7.9.4). Where this holds the comparison is the one of the
/// document, d ≤ δ. Where it does not, the difference is known only to ±2s:
/// it is within the tolerance if d + 2s ≤ δ, beyond it if d − 2s > δ, and the
/// comparison shows nothing otherwise. Without an estimate of s it shows
/// nothing.
pub fn compare(d: f64, tolerance: f64, s: Option<f64>) -> Comparison {
    let Some(s) = s else {
        return Comparison::Unclear;
    };
    if !(d.is_finite() && s.is_finite()) {
        return Comparison::Unclear;
    }
    if 2.0 * s <= tolerance / 5.0 {
        return if d <= tolerance { Comparison::Within } else { Comparison::Beyond };
    }
    if d + 2.0 * s <= tolerance {
        Comparison::Within
    } else if d - 2.0 * s > tolerance {
        Comparison::Beyond
    } else {
        Comparison::Unclear
    }
}

/// The verdict of several comparisons: not validated if one is beyond its
/// tolerance, validated if all are within, inconclusive otherwise.
pub fn verdict_of(comparisons: &[Comparison]) -> Verdict {
    if comparisons.contains(&Comparison::Beyond) {
        Verdict::NotValidated
    } else if comparisons.contains(&Comparison::Unclear) {
        Verdict::Inconclusive
    } else {
        Verdict::Validated
    }
}

/// Outcome of comparing the GUM framework with MCM [JCGM 101 8.1].
#[derive(Clone, Debug, PartialEq)]
pub struct Validation {
    pub ndig: u32,
    pub tolerance: f64,
    /// True when δ is formed from u_c(y) of the GUM uncertainty framework
    /// because the Monte Carlo standard uncertainty does not exist.
    pub tolerance_from_gum: bool,
    pub d_low: f64,
    pub d_high: f64,
    /// Standard errors of the endpoints of the Monte Carlo interval that is
    /// compared; `None` when the trials are too few to estimate them.
    pub endpoint_errors: Option<(f64, f64)>,
    pub verdict: Verdict,
    /// `verdict == Verdict::Validated`.
    pub validated: bool,
}

/// Validates the GUM coverage interval y ± U_p against the MCM interval of
/// the given kind [JCGM 101 8.1.3]. δ is formed from the MCM u(y) [7.9.4 h)];
/// where the output quantity has no finite variance, so that this number
/// grows with the number of trials and stands for nothing, from u_c(y) of
/// the GUM uncertainty framework. The verdict takes into account how well
/// the Monte Carlo run determines the endpoints of its interval (see
/// [`compare`]).
pub fn validate_gum(gum: &GumResult, mcm: &McmResult, ndig: u32, kind: IntervalKind) -> Validation {
    let tolerance_from_gum = !mcm.standard_uncertainty_exists();
    let u = if tolerance_from_gum { gum.combined_standard_uncertainty } else { mcm.standard_uncertainty };
    let delta = numerical_tolerance(u, ndig);
    let (lo, hi) = mcm.interval(kind);
    let d_low = (gum.estimate - gum.expanded_uncertainty - lo).abs();
    let d_high = (gum.estimate + gum.expanded_uncertainty - hi).abs();
    let endpoint_errors = mcm.interval_se(kind);
    let verdict = verdict_of(&[
        compare(d_low, delta, endpoint_errors.map(|s| s.0)),
        compare(d_high, delta, endpoint_errors.map(|s| s.1)),
    ]);
    Validation {
        ndig,
        tolerance: delta,
        tolerance_from_gum,
        d_low,
        d_high,
        endpoint_errors,
        verdict,
        validated: verdict == Verdict::Validated,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tolerance_examples_of_jcgm101_7_9_2() {
        // Example 1: u = 0.000 35 g, ndig = 2 → δ = 0.000 005 g.
        assert!((numerical_tolerance(0.000_35, 2) - 0.000_005).abs() < 1e-18);
        // Example 2: ndig = 1 → δ = 0.000 05 g.
        assert!((numerical_tolerance(0.000_35, 1) - 0.000_05).abs() < 1e-18);
        // Example 3: u = 2 K, ndig = 1 → δ = 0.5 K.
        assert_eq!(numerical_tolerance(2.0, 1), 0.5);
        // 9.2.2.7: u = 2.0, ndig = 2 → δ = 0.05.
        assert!((numerical_tolerance(2.0, 2) - 0.05).abs() < 1e-15);
        // 9.3.2.6: u = 0.0754 → 0.08, ndig = 1 → δ = 0.005.
        assert!((numerical_tolerance(0.0754, 1) - 0.005).abs() < 1e-15);
        // Carry: 0.0996 with ndig = 1 is 1 × 10⁻¹ → δ = 0.05.
        assert!((numerical_tolerance(0.0996, 1) - 0.05).abs() < 1e-15);
    }

    fn normal_draws(m: usize, seed: u64) -> Vec<f64> {
        let mut rng = crate::rng::Rng::new(seed);
        (0..m).map(|_| rng.normal()).collect()
    }

    fn sorted(mut v: Vec<f64>) -> Vec<f64> {
        v.sort_unstable_by(f64::total_cmp);
        v
    }

    /// The standard error of a quantile is √(a(1 − a)/M)/g(quantile): 0.00845 for the 2.5 % quantile of
    /// 10⁵ standard normal values, and √(a(1 − a)/M) for a rectangular distribution over a unit interval.
    #[test]
    fn standard_errors_of_the_symmetric_endpoints_follow_the_quantile_formula() {
        let m = 100_000;
        let exact = (0.025_f64 * 0.975 / m as f64).sqrt() / 0.058_445_07;
        for seed in 1..=20 {
            let (low, high) = symmetric_endpoint_errors(&sorted(normal_draws(m, seed)), 0.95);
            assert!((low / exact - 1.0).abs() < 0.2 && (high / exact - 1.0).abs() < 0.2, "{low} {high} {exact}");
        }
        let mut rng = crate::rng::Rng::new(7);
        let uniform = sorted((0..m).map(|_| rng.uniform()).collect());
        let exact = (0.025_f64 * 0.975 / m as f64).sqrt();
        let (low, high) = symmetric_endpoint_errors(&uniform, 0.95);
        assert!((low / exact - 1.0).abs() < 0.2 && (high / exact - 1.0).abs() < 0.2, "{low} {high} {exact}");
        // Values that are all the same have no error.
        assert_eq!(symmetric_endpoint_errors(&vec![1.0; 1000], 0.95), (0.0, 0.0));
    }

    /// The endpoints of the shortest interval are less well determined than those of the symmetric one. The
    /// estimate from blocks is compared with the standard deviation of the endpoint over repeated runs.
    #[test]
    fn standard_errors_of_the_shortest_endpoints_agree_with_repeated_runs() {
        let (m, runs) = (100_000, 40);
        let (mut lows, mut estimates, mut symmetric) = (Vec::new(), Vec::new(), Vec::new());
        for seed in 0..runs {
            let draws = normal_draws(m, 100 + seed);
            let (low, _) = shortest_endpoint_errors(&draws, 0.95).unwrap();
            estimates.push(low);
            let draws = sorted(draws);
            lows.push(coverage_intervals(&draws, 0.95).1 .0);
            symmetric.push(symmetric_endpoint_errors(&draws, 0.95).0);
        }
        let observed = sd_of_average(&lows) * (runs as f64).sqrt();
        let mean = |v: &[f64]| v.iter().sum::<f64>() / v.len() as f64;
        let ratio = mean(&estimates) / observed;
        // The standard deviation of 40 runs is itself known to about 11 %.
        assert!((0.75..=1.8).contains(&ratio), "estimated {} observed {observed}", mean(&estimates));
        // No single estimate is far too small.
        assert!(estimates.iter().all(|&e| e > 0.5 * observed), "{estimates:?} {observed}");
        // About three times the error of the symmetric endpoint at this number of values.
        assert!(observed > 2.0 * mean(&symmetric), "{observed} {}", mean(&symmetric));
    }

    /// Within a rectangular distribution every interval of the right length is a shortest one: its position is
    /// not determined, however many values there are, and the estimate says so.
    #[test]
    fn standard_errors_of_the_shortest_endpoints_do_not_shrink_for_a_rectangular_distribution() {
        let mut rng = crate::rng::Rng::new(3);
        let draws: Vec<f64> = (0..1_000_000).map(|_| rng.uniform()).collect();
        let (low, high) = shortest_endpoint_errors(&draws, 0.95).unwrap();
        // The lower endpoint lies anywhere between 0 and 0.05: a standard deviation of 0.05/√12 = 0.0144.
        assert!(low > 0.007 && low < 0.03 && high > 0.007 && high < 0.03, "{low} {high}");
        let (s_low, _) = symmetric_endpoint_errors(&sorted(draws), 0.95);
        assert!(low > 30.0 * s_low, "{low} {s_low}");
    }

    /// Fewer than eight blocks of J = 100/(1 − p) values give no estimate.
    #[test]
    fn standard_errors_of_the_shortest_endpoints_need_enough_values() {
        assert!(shortest_endpoint_errors(&normal_draws(15_999, 1), 0.95).is_none());
        assert!(shortest_endpoint_errors(&normal_draws(16_000, 1), 0.95).is_some());
        assert!(shortest_endpoint_errors(&normal_draws(79_999, 1), 0.99).is_none());
        // Values that are all the same have no error.
        assert_eq!(shortest_endpoint_errors(&vec![2.0; 20_000], 0.95), Some((0.0, 0.0)));
    }

    /// The comparison of JCGM 101 8.1.3 where the Monte Carlo result is precise enough for it (8.2), and a
    /// comparison that allows for the error of that result where it is not.
    #[test]
    fn a_difference_is_compared_with_its_tolerance_given_the_error_of_the_monte_carlo_result() {
        use Comparison::*;
        // 2s ≤ δ/5: the rule as printed.
        assert_eq!(compare(0.9, 1.0, Some(0.1)), Within);
        assert_eq!(compare(1.0, 1.0, Some(0.1)), Within);
        assert_eq!(compare(1.01, 1.0, Some(0.1)), Beyond);
        assert_eq!(compare(1.01, 1.0, Some(0.0)), Beyond);
        // 2s > δ/5: the difference is known to ±2s only.
        assert_eq!(compare(0.5, 1.0, Some(0.2)), Within);
        assert_eq!(compare(0.7, 1.0, Some(0.2)), Unclear);
        assert_eq!(compare(1.3, 1.0, Some(0.2)), Unclear);
        assert_eq!(compare(1.41, 1.0, Some(0.2)), Beyond);
        assert_eq!(compare(0.0, 1.0, Some(0.6)), Unclear);
        // No estimate of the error, or values that are not numbers: nothing is shown.
        assert_eq!(compare(0.0, 1.0, None), Unclear);
        assert_eq!(compare(f64::NAN, 1.0, Some(0.0)), Unclear);
        assert_eq!(compare(0.0, 1.0, Some(f64::INFINITY)), Unclear);
        assert_eq!(compare(f64::INFINITY, 1.0, Some(0.1)), Unclear);
        // One difference beyond its tolerance decides; otherwise one that is unclear leaves the verdict open.
        assert_eq!(verdict_of(&[Within, Within]), Verdict::Validated);
        assert_eq!(verdict_of(&[Within, Unclear]), Verdict::Inconclusive);
        assert_eq!(verdict_of(&[Unclear, Beyond]), Verdict::NotValidated);
        assert_eq!(verdict_of(&[]), Verdict::Validated);
    }

    #[test]
    fn coverage_interval_indices() {
        // M = 100, p = 0.95 → q = 95, r = 3 (integer part of 6/2 = 3 when M − q = 5 is odd).
        let v: Vec<f64> = (1..=100).map(|i| i as f64).collect();
        let (sym, short) = coverage_intervals(&v, 0.95);
        assert_eq!(sym, (3.0, 98.0));
        assert_eq!(short.1 - short.0, 95.0);
        // M = 1000, p = 0.95 → q = 950, (M − q)/2 = 25 → [y(25), y(975)].
        let v: Vec<f64> = (1..=1000).map(|i| i as f64).collect();
        let (sym, _) = coverage_intervals(&v, 0.95);
        assert_eq!(sym, (25.0, 975.0));
    }

    #[test]
    fn cholesky_factor() {
        let v = vec![vec![4.0, 2.0], vec![2.0, 3.0]];
        let l = cholesky(&v).unwrap();
        for i in 0..2 {
            for j in 0..2 {
                let s: f64 = (0..2).map(|k| l[i][k] * l[j][k]).sum();
                assert!((s - v[i][j]).abs() < 1e-14);
            }
        }
        assert!(cholesky(&[vec![1.0, 2.0], vec![2.0, 1.0]]).is_none());
        // Perfect correlation is positive semi-definite and accepted.
        assert!(cholesky(&[vec![1.0, 1.0], vec![1.0, 1.0]]).is_some());
    }

    fn covariance(s1: f64, s2: f64, r: f64) -> Vec<Vec<f64>> {
        vec![vec![s1 * s1, r * s1 * s2], vec![r * s1 * s2, s2 * s2]]
    }

    #[test]
    fn cholesky_takes_a_pivot_as_zero_only_within_its_rounding_error() {
        // r = 1 − 10⁻¹³: the pivot 1 − r² = 2 × 10⁻¹³ is not zero.
        for (r, digits) in [(1.0 - 1e-13, 1e-2), (1.0 - 1e-12, 1e-3), (1.0 - 1e-9, 1e-6), (-1.0 + 1e-13, 1e-2)] {
            let l = cholesky(&covariance(1.0, 1.0, r)).unwrap();
            let exact = (1.0 - r * r).sqrt();
            assert!((l[1][1] / exact - 1.0).abs() < digits, "r = {r}: {} for {exact}", l[1][1]);
        }
        // Exactly ±1, with standard deviations that are not powers of two: the pivot is zero, not the rounding
        // error of r²·s² − (r·s)².
        let sds = [1e-150, 3e-7, 0.1, 1.0 / 3.0, 0.45, 7.0, 1234.5678, 1e77, 1e150];
        for s1 in sds {
            for s2 in sds {
                for r in [1.0, -1.0] {
                    let l = cholesky(&covariance(s1, s2, r)).unwrap_or_else(|| panic!("s = {s1:e}, {s2:e}, r = {r}"));
                    assert_eq!(l[1][1], 0.0, "s = {s1:e}, {s2:e}, r = {r}");
                    assert!((l[1][0] / (r * s2) - 1.0).abs() < 1e-15);
                }
            }
        }
        // Three quantities, two of them the same: X3 is a pure combination of X1 and X2.
        let v = vec![vec![1.0, 0.5, 1.0], vec![0.5, 1.0, 0.5], vec![1.0, 0.5, 1.0]];
        let l = cholesky(&v).unwrap();
        assert_eq!((l[2][2], l[2][1]), (0.0, 0.0));
    }

    #[test]
    fn cholesky_of_very_large_and_very_small_variances() {
        // Variances of 10¹⁵⁶ and 10³⁰⁰ are in range; their products are not.
        for s in [1e-150, 1e-78, 1e78, 1e120, 1e150] {
            let l = cholesky(&covariance(s, s, 0.5)).unwrap_or_else(|| panic!("s = {s:e}"));
            assert!((l[0][0] / s - 1.0).abs() < 1e-15 && (l[1][0] / (0.5 * s) - 1.0).abs() < 1e-15, "s = {s:e}");
            assert!((l[1][1] / (0.75_f64.sqrt() * s) - 1.0).abs() < 1e-15, "s = {s:e}: {}", l[1][1]);
            // Not positive semi-definite at any scale.
            assert!(cholesky(&covariance(s, s, 1.1)).is_none(), "s = {s:e}");
        }
        // Mixed scales.
        let l = cholesky(&covariance(1e-150, 1e150, 0.5)).unwrap();
        assert!((l[1][1] / (0.75_f64.sqrt() * 1e150) - 1.0).abs() < 1e-15);
    }

    #[test]
    fn cholesky_rejects_what_is_not_a_covariance_matrix() {
        // Not finite.
        assert!(cholesky(&[vec![f64::INFINITY, 0.0], vec![0.0, 1.0]]).is_none());
        assert!(cholesky(&[vec![1.0, f64::NAN], vec![f64::NAN, 1.0]]).is_none());
        // A negative variance.
        assert!(cholesky(&[vec![-1.0, 0.0], vec![0.0, 1.0]]).is_none());
        // r12 = r13 = 0.9 with r23 = −0.9.
        assert!(cholesky(&[vec![1.0, 0.9, 0.9], vec![0.9, 1.0, -0.9], vec![0.9, -0.9, 1.0]]).is_none());
        // A quantity with zero variance and a covariance.
        assert!(cholesky(&[vec![0.0, 0.5], vec![0.5, 1.0]]).is_none());
        // Zero variances without covariances are a valid (degenerate) matrix.
        let l = cholesky(&[vec![0.0, 0.0], vec![0.0, 4.0]]).unwrap();
        assert_eq!((l[0][0], l[1][1]), (0.0, 2.0));
        // Rounded correlation coefficients that miss positive semi-definiteness by their last digit are accepted.
        assert!(cholesky(&covariance(1.0, 1.0, 1.0 + 1e-13)).is_some());
        assert!(cholesky(&covariance(1.0, 1.0, 1.0 + 1e-9)).is_none());
    }

    #[test]
    fn the_tail_of_a_heavy_tailed_input_is_followed_through_the_model() {
        let inherits =
            |f: &dyn Fn(&[f64]) -> f64, x: &[f64], u: &[f64], nu: f64| inherits_infinite_variance(f, x, u, 0, 1.0, nu);
        // The output is the input, or grows with it.
        assert!(inherits(&|x| x[0], &[0.0], &[1.0], 1.0));
        assert!(inherits(&|x| 3.0 - 2.0 * x[0], &[5.0], &[1.0], 2.0));
        assert!(inherits(&|x| x[0] * x[0], &[0.0], &[1.0], 2.0));
        assert!(inherits(&|x| x[0].exp(), &[0.0], &[1.0], 1.0));
        // A product with a quantity whose estimate is zero grows only when that quantity is displaced.
        assert!(inherits(&|x| x[0] * x[1], &[0.0, 0.0], &[1.0, 1.0], 1.0));
        // Only one tail matters: max(x, 0).
        assert!(inherits(&|x| x[0].max(0.0), &[0.0], &[1.0], 2.0));
        assert!(inherits(&|x| (-x[0]).max(0.0), &[0.0], &[1.0], 2.0));
        // Bounded models: nothing is inherited.
        assert!(!inherits(&|x| x[0].atan(), &[0.0], &[1.0], 1.0));
        assert!(!inherits(&|x| x[0].tanh(), &[0.0], &[1.0], 1.0));
        assert!(!inherits(&|x| x[0] / (1.0 + x[0] * x[0]), &[0.0], &[1.0], 1.0));
        assert!(!inherits(&|x| x[0].sin(), &[0.0], &[1.0], 1.0));
        assert!(!inherits(&|x| x[1], &[0.0, 0.0], &[1.0, 1.0], 1.0));
        // A logarithm grows more slowly than every power.
        assert!(!inherits(&|x| (1.0 + x[0] * x[0]).ln(), &[0.0], &[1.0], 1.0));
        // |x|^(1/2): infinite variance for ν = 1, finite for ν = 2; |x|^(3/4): infinite for ν = 1.5, finite for 2.
        let root = |x: &[f64]| (1.0 + x[0].abs()).sqrt();
        assert!(inherits(&root, &[0.0], &[1.0], 1.0));
        assert!(!inherits(&root, &[0.0], &[1.0], 2.0));
        let power = |x: &[f64]| (1.0 + x[0].abs()).powf(0.75);
        assert!(inherits(&power, &[0.0], &[1.0], 1.5));
        assert!(!inherits(&power, &[0.0], &[1.0], 2.0));
        // 1/X is bounded in the tails; its own singularity is another matter (the check of the model values).
        assert!(!inherits(&|x| 1.0 / x[0], &[10.0], &[1.0], 1.0));
    }
}
