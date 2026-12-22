#!/usr/bin/env python3
"""Known limitations of the program, each with the smallest input that shows it.

For every item the script runs the program on the project files of docs/research/limitations/, evaluates a
predicate "the limitation is present" on what the program does (exit status, a named error, a warning, a number
compared with an independent reference value) and writes docs/research/known-limitations.md.  No predicate looks at
the version of the program, so the same script, run with a later build, shows which items that build has removed.

The reference values are computed here and never with the program:

* the global risks of JCGM 106:2012, 9.5, for an upper tolerance limit T, an acceptance limit A, a prior density g
  and a normal measuring system with standard uncertainty u,
      R_C = ∫_T^∞ g(x) Φ((A − x)/u) dx,   R_P = ∫_0^T g(x) Φ((x − A)/u) dx,   P(accept) = G(T) − R_P + R_C,
  by Gauss–Legendre quadrature (NumPy, 96 nodes on each piece between the points A ± k·u) and again with mpmath
  (30 digits, tanh-sinh quadrature, its own density and distribution functions); the script stops if the two differ
  by more than 1e-9 relative.  The acceptance limit for a required R_C is the root found by SciPy's brentq;
* quantiles of the normal and the t-distribution from SciPy, checked with the incomplete beta function of mpmath;
* standard uncertainties of the small models in exact rational arithmetic on the numbers of the project files;
* the total global consumer's risk of the note at the end by a NumPy Monte Carlo run with a fixed seed;
* for the items found after the release (section "Found after the release" of the record, not counted in its
  table): the variances of products of powers of independent normal quantities from their raw moments in rational
  arithmetic (item A1), the global risks for a limit at the mean of a normal process, arctan(u/s)/(2π), checked
  with an mpmath quadrature (item A2), the endpoints of the shortest coverage interval of samples drawn with
  NumPy (item A7), the quantiles of the reciprocal of a normal and of a t-distributed quantity from those of the
  quantity itself (item A8), the values of small models in rational arithmetic (item A9), the probability
  that a normal quantity lies where a model has no value (item A10) and the leading principal minors of a
  correlation matrix in rational arithmetic (item A11).

For the numbered items the predicates and the expected results were written down before the program was run on the
inputs.  The items found after the release were found by running the program; their predicates compare what it
returns with the reference values above and do not look at the build.  Controls are inputs just outside the range
of an item; the reference and the program must agree there in every build.

Usage: known_limitations.py [--bin PATH] [--out FILE] [--quick]
  --bin PATH   the program (default target/release/kapsam)
  --out FILE   the record to write (default docs/research/known-limitations.md); the record of a release is kept
               beside it, for example docs/research/known-limitations-0.1.6.md, written with the binary of that
               release
  --quick      leave out the count over 60 seeds of the note at the end; the record then says that the count was
               not made.  The full run needs about 3.5 minutes of processor time (1.5 to 2 minutes on four cores,
               most of it for the 60 seeds), the quick one about half a minute
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")  # the matrix products here are small; more threads only cost time

import mpmath as mp  # noqa: E402
import numpy as np  # noqa: E402
from scipy import optimize, special, stats  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DIR = "docs/research/limitations"
DEFAULT_OUT = ROOT / "docs/research/known-limitations.md"
E21 = "library/chemistry/emue-e2.1-multicomponent-medication.json"
REL = 1e-6  # a deterministic value "agrees" with its reference within this relative difference
ABS_P = 1e-12  # ... or, for a probability, within this absolute difference
mp.mp.dps = 30
Z95 = float(stats.norm.ppf(0.975))


# ---------------------------------------------------------------------------------------------------------------
# Running the program
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class Run:
    exit: int
    out: str
    err: str
    data: dict | None = None

    @property
    def crashed(self):
        return self.exit == 101 or "panicked" in self.err

    def error(self):
        """Standard error on one line, without the number of the thread that newer compilers print."""
        lines = [ln.strip() for ln in self.err.splitlines() if ln.strip() and not ln.startswith("note:")]
        return re.sub(r"thread '(\w+)' \(\d+\)", r"thread '\1'", " ".join(lines))


class Program:
    def __init__(self, exe):
        self.exe = str(exe)
        self.env = dict(os.environ, RAYON_NUM_THREADS="1")
        self.runs = 0
        self.lock = threading.Lock()

    def call(self, *args):
        with self.lock:
            self.runs += 1
        r = subprocess.run([self.exe, *args], capture_output=True, text=True, encoding="utf-8", env=self.env,
                           cwd=ROOT, check=False)
        return Run(r.returncode, r.stdout, r.stderr)

    def json(self, file, *extra):
        r = self.call("run", file, *extra, "--format", "json")
        if r.exit == 0:
            r.data = json.loads(r.out)
        return r

    def version(self):
        r = self.call("--version")
        if r.exit != 0 or not r.out.strip():
            raise SystemExit(f"{self.exe}: --version failed")
        return r.out.splitlines()[0].strip()


def command(*args):
    return "kapsam " + " ".join(args)


def path(name):
    return f"{DIR}/{name}"


def spec(name):
    return json.loads((ROOT / DIR / name).read_text(encoding="utf-8"))


def num(v):
    """A number of the JSON output: non-finite values are written as strings or null."""
    if v is None:
        return math.nan
    if isinstance(v, str):
        return {"inf": math.inf, "-inf": -math.inf}.get(v.lower(), math.nan)
    return float(v)


def warnings_in(node):
    """All entries of lists called `warnings` anywhere in the JSON output."""
    found = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "warnings" and isinstance(v, list):
                found.extend(v)
            else:
                found.extend(warnings_in(v))
    elif isinstance(node, list):
        for v in node:
            found.extend(warnings_in(v))
    return found


def codes(warnings):
    return [w.get("code", "?") if isinstance(w, dict) else str(w) for w in warnings]


def agrees(x, ref, rel=REL, abs_=0.0):
    return math.isfinite(x) and abs(x - ref) <= max(rel * abs(ref), abs_)


def fmt(x, digits=6):
    if isinstance(x, str):
        return x
    if x is None or math.isnan(x):
        return "not a number"
    if math.isinf(x):
        return "∞" if x > 0 else "−∞"
    if x == 0:
        return "−0.0" if math.copysign(1.0, x) < 0 else "0"
    s = f"{x:.{digits}g}"
    if "e" in s:
        mantissa, exponent = s.split("e")
        s = f"{mantissa}e{int(exponent)}"
    return s.replace("-", "−")


def val(x):
    """A number of an input file, as written there."""
    return fmt(float(x), 12)


def count(n):
    """An integer with spaces between groups of three digits."""
    return f"{n:,}".replace(",", " ")


def trials_of(name):
    return spec(name)["analysis"]["mcm"]["trials"]


def warn_text(warnings):
    return "warnings: " + (", ".join(f"`{c}`" for c in codes(warnings)) if warnings else "none")


# ---------------------------------------------------------------------------------------------------------------
# Independent reference values
# ---------------------------------------------------------------------------------------------------------------
GL_X, GL_W = np.polynomial.legendre.leggauss(96)
LADDER = (0, 0.5, 1, 2, 3, 4, 6, 8, 10, 14, 20, 30, 40)


class Prior:
    """Prior (process) density of a conformity project, on (0, ∞): gamma or lognormal.  The integrals are taken
    in the variable v = x (gamma) or v = ln x (lognormal), in which the density has no narrow peak."""

    def __init__(self, process):
        self.kind = process["distribution"]
        if self.kind == "gamma":
            mean, sd = process["mean"], process["sd"]
            self.shape, self.scale = (mean / sd) ** 2, sd * sd / mean
            self.dist = stats.gamma(self.shape, scale=self.scale)
            # Upper end of the range over which the program integrates (core/src/conformity.rs).
            self.program_end = mean + 40 * sd
        elif self.kind == "lognormal":
            self.m, self.s = process["meanlog"], process["sdlog"]
            self.dist = stats.lognorm(self.s, scale=math.exp(self.m))
            self.program_end = math.exp(self.m + 12 * self.s)
        else:
            raise ValueError(self.kind)

    def to_v(self, x):
        if self.kind == "gamma":
            return x
        return math.log(x) if x > 0 else self.m - 40 * self.s

    # NumPy/SciPy: density with respect to v, and x(v)
    def weight(self, v):
        if self.kind == "gamma":
            return self.dist.pdf(v), v
        return stats.norm.pdf(v, self.m, self.s), np.exp(v)

    def cdf(self, x):
        return float(self.dist.cdf(x))

    # mpmath, written out from the definitions
    def weight_mp(self, v):
        if self.kind == "gamma":
            a, b = mp.mpf(self.shape), mp.mpf(self.scale)
            if v <= 0:
                return mp.mpf(0), v
            return mp.exp((a - 1) * mp.log(v) - v / b - a * mp.log(b) - mp.loggamma(a)), v
        return mp.npdf(v, mp.mpf(self.m), mp.mpf(self.s)), mp.exp(v)

    def cdf_mp(self, x):
        if self.kind == "gamma":
            return mp.gammainc(mp.mpf(self.shape), 0, mp.mpf(x) / mp.mpf(self.scale), regularized=True)
        return mp.ncdf((mp.log(mp.mpf(x)) - mp.mpf(self.m)) / mp.mpf(self.s))

    def pieces(self, lo, hi, centre, u):
        """Points between lo and hi (in x) at centre ± k·u, mapped to v; for a lognormal prior also every 4 sdlog."""
        xs = {lo, hi}
        for k in LADDER:
            for sign in (-1, 1):
                x = centre + sign * k * u
                if lo < x < hi:
                    xs.add(x)
        vs = {self.to_v(x) for x in xs}
        if self.kind == "lognormal":
            a, b = min(vs), max(vs)
            vs.update(v for v in (self.m + 4 * j * self.s for j in range(-10, 11)) if a < v < b)
        return sorted(vs)


@dataclass
class Risks:
    rc: float
    rp: float
    conforming: float
    accepted: float


def _gauss(prior, pts, sign, A, u):
    total = 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        v = 0.5 * (b - a) * GL_X + 0.5 * (a + b)
        w, x = prior.weight(v)
        total += 0.5 * (b - a) * float(np.sum(GL_W * w * special.ndtr(sign * (A - x) / u)))
    return total


def _tanh_sinh(prior, pts, sign, A, u):
    A, u = mp.mpf(A), mp.mpf(u)

    def f(v):
        w, x = prior.weight_mp(v)
        return w * mp.ncdf(sign * (A - x) / u)

    return mp.quad(f, [mp.mpf(p) for p in pts])


def risk_integrals(prior, T, A, u, precise=False):
    """R_C and R_P for the upper tolerance limit T and the acceptance limit A.  Beyond 40 u from A the factor
    Φ is zero in double precision (below 1e-349), so the integrals end there."""
    integral = _tanh_sinh if precise else _gauss
    hi = A + 40 * u
    rc = integral(prior, prior.pieces(T, hi, A, u), +1, A, u) if hi > T else 0.0
    lo = max(0.0, A - 40 * u)
    rp = integral(prior, prior.pieces(lo, T, A, u), -1, A, u) if lo < T else 0.0
    return rc, rp


def risks(prior, T, A, u):
    """The four probabilities, by both routes; stops if the routes disagree."""
    rc, rp = risk_integrals(prior, T, A, u)
    rc_mp, rp_mp = risk_integrals(prior, T, A, u, precise=True)
    for name, a, b in (("R_C", rc, rc_mp), ("R_P", rp, rp_mp), ("G(T)", prior.cdf(T), prior.cdf_mp(T))):
        if abs(a - float(b)) > 1e-9 * abs(float(b)):
            raise SystemExit(f"reference {name}: the two routes disagree ({a!r}, {float(b)!r})")
    conforming = prior.cdf(T)
    return Risks(rc, rp, conforming, conforming - rp + rc)


def limit_for_risk(prior, T, u, target):
    """Acceptance limit A with R_C(A) = target, for a guard band of at most ±20 u as in the program (|r| ≤ 10)."""
    f = lambda A: risk_integrals(prior, T, A, u)[0] - target  # noqa: E731
    A = optimize.brentq(f, T - 20 * u, T + 20 * u, xtol=1e-15, rtol=1e-15, maxiter=300)
    check = float(risk_integrals(prior, T, A, u, precise=True)[0])
    if abs(check - target) > 1e-8 * target:
        raise SystemExit(f"reference root: R_C at the root is {check!r}, not {target!r}")
    return A


def t_quantile(nu, p=0.975):
    """Quantile of the t-distribution (SciPy), checked with the regularized incomplete beta function of mpmath."""
    q = float(stats.t.ppf(p, nu))
    tail = mp.betainc(mp.mpf(nu) / 2, mp.mpf(1) / 2, 0, mp.mpf(nu) / (mp.mpf(nu) + mp.mpf(q) ** 2), regularized=True)
    if abs(float(1 - tail / 2) - p) > 1e-10:
        raise SystemExit(f"reference t quantile for ν = {nu}: SciPy and mpmath disagree")
    return q


def exact_sqrt(fraction):
    return float(mp.sqrt(mp.mpf(fraction.numerator) / mp.mpf(fraction.denominator)))


def sum_of_squares_moments(sds, r=0.0):
    """Mean and standard deviation of X1² + X2² (+ …) for normal quantities with mean zero: tr Σ and √(2 tr Σ²)."""
    s = np.asarray(sds, dtype=float)
    cov = np.outer(s, s) * (np.full((len(s), len(s)), r) + (1 - r) * np.eye(len(s)))
    return float(np.trace(cov)), math.sqrt(2 * float(np.trace(cov @ cov)))


# ---------------------------------------------------------------------------------------------------------------
# Record
# ---------------------------------------------------------------------------------------------------------------
@dataclass
class Case:
    label: str
    what: str
    file: str
    commands: list
    returns: str
    correct: str
    present: bool | None = None  # a case: None if the output could not be read; unused for the other kinds
    kind: str = "case"  # "case", "control" or "workaround"
    ok: bool | None = None  # controls and workarounds
    remark: str = ""  # printed when the row is not present

    def status(self):
        if self.kind == "control":
            return "control: agrees" if self.ok else "control: DOES NOT AGREE"
        if self.kind == "workaround":
            return "the workaround works" if self.ok else "the workaround DOES NOT WORK"
        if self.present is None:
            return NOT_DETERMINED
        return "present" if self.present else "not present in this build"


NOT_DETERMINED = "not determined (the output of this build could not be read)"


@dataclass
class Item:
    number: str
    title: str
    limitation: str = ""
    concerns: str = ""
    workaround: str = ""
    reference: str = ""
    cases: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    unreadable: str = ""  # set when the output of the program could not be read for this item

    def rows(self):
        return [c for c in self.cases if c.kind == "case"]

    def status(self):
        if any(c.present for c in self.rows()):
            return "present"
        if self.unreadable or any(c.present is None for c in self.rows()):
            return NOT_DETERMINED
        return "not present in this build"


TITLES = {
    "1": "Global consumer's risk when the measurement uncertainty is very small",
    "2": "The result of the search for a required consumer's risk is not verified",
    "3": "Probability of acceptance and producer's risk with a lognormal prior of large sdlog",
    "4": "Coverage factor when every first-order sensitivity coefficient is zero",
    "5": "Truncation of the effective degrees of freedom to an integer",
    "6": "t-distributed input with fewer than one degree of freedom",
    "7": "Correlations between input quantities",
    "8": "Very small and very large standard deviations",
    "9": "Beta distribution with a negative standard deviation",
    "10": "Reported result: calibration and measurement capability, and an estimate outside a bound",
    "11": "What the Monte Carlo warnings cover",
    "12": "`kapsam check` compares only the reference values of the project's own type",
    "13": "Values out of range that stop the program instead of an error",
    "14": "Posterior conformance probability when the measured value lies far from the process distribution",
}


def failed(r):
    """What the program returned when it did not exit with status 0."""
    kind = "the program crashed" if r.crashed else "the program stopped with an error"
    return f"{kind}: exit status {r.exit}; standard error: `{r.error()}`"


def control(label, what, file, commands, returns, correct, ok):
    return Case(label, what, file, commands, returns, correct, None, "control", ok)


# ---------------------------------------------------------------------------------------------------------------
# 1, 2, 3  Global risks of a conformity project
# ---------------------------------------------------------------------------------------------------------------
FIXED_LIMIT = [
    ("1.1", "01-gamma-simple-u0.011.json", True),
    ("1.2", "01-gamma-simple-u0.010.json", False),
    ("1.3", "01-gamma-r1-u0.0160.json", True),
    ("1.4", "01-gamma-r1-u0.0146.json", False),
    ("1.5", "01-gamma-r2-u0.0272.json", True),
    ("1.6", "01-gamma-r2-u0.0237.json", False),
    ("1.7", "01-lognormal-sdlog0.40.json", True),
    ("1.8", "01-lognormal-sdlog0.45.json", False),
    ("1.9", "01-lognormal-sdlog1.5.json", False),
]
TARGET = [
    ("1.10", "2.1", "01-target-1e-4-u0.020.json", True),
    ("1.11", "2.2", "01-target-1e-4-u0.012.json", False),
    ("1.12", "2.3", "01-target-1e-4-u0.010.json", False),
    ("1.13", "2.4", "01-target-1e-5-u0.010.json", False),
    ("1.14", "2.5", "01-target-1e-5-u0.001.json", False),
]


def describe_conformity(c, prior):
    p = c["process"]
    if prior.kind == "gamma":
        text = f"gamma prior, mean {val(p['mean'])}, s.d. {val(p['sd'])}"
    else:
        text = f"lognormal prior, meanlog {val(p['meanlog'])}, sdlog {val(p['sdlog'])}"
    text += f"; upper limit {val(c['upper'])}; u = {val(c['u'])}"
    if "target_consumer_risk" in c:
        text += f"; required R_C {val(c['target_consumer_risk'])}"
    elif c.get("rule") == "guarded_acceptance":
        text += f"; guard band r = {val(c['r'])}"
    else:
        text += "; acceptance limit = tolerance limit"
    return text + f"; L/u = {ratio_l_u(c, prior)}"


def ratio_l_u(c, prior):
    x = (prior.program_end - c["upper"]) / c["u"]
    return f"{x:.1f}" if x < 1000 else f"{x:.0f}" if x < 1e6 else fmt(x, 3)


def input_limit(c):
    if "acceptance_upper" in c:
        return c["acceptance_upper"]
    if c.get("rule") == "guarded_acceptance":
        return c["upper"] - 2 * c["r"] * c["u"]
    return c["upper"]


def residual(g):
    return num(g["accepted"]) - num(g["conforming"]) + num(g["producer_risk"]) - num(g["consumer_risk"])


def items_1_2_3(prog):
    one = Item(
        "1", TITLES["1"],
        "The global consumer's risk R_C of a conformity project with a process (prior) distribution, and what is "
        "derived from it — the guard band found for `target_consumer_risk`, the acceptance limit and the name of the "
        "rule — can be wrong when the standard uncertainty u of the measuring system is very small against the "
        "distance L from the tolerance limit to the end of the range over which the program integrates the prior "
        "(mean ± 12 s.d. for a normal prior, mean + 40 s.d. for a gamma prior, exp(meanlog + 12 sdlog) for a "
        "lognormal prior). The program then returns an R_C near zero, or an acceptance limit at which the true risk "
        "is a multiple of the required one, with exit status 0 and without a warning.",
        "",  # written after the rows, from their numbers
        "",  # the same
        "R_C from the integral of the header of the script, at the acceptance limit that follows from the input "
        "(the tolerance limit, the tolerance limit less 2ru, or the limit given). For a required R_C: the "
        "acceptance limit at which the integral equals the requirement (root by brentq), and the integral at the "
        "limit that the program returns.")
    two = Item(
        "2", TITLES["2"],
        "With `target_consumer_risk` the program searches the guard-band multiplier r by bisection and reports the "
        "result without checking that the risk at that r equals the requirement. The R_C printed with the result "
        "can differ from the requirement, and the rule can be reported as `guarded_rejection` (with |r| below "
        "1e-10) although the input asks for `guarded_acceptance`; the report nevertheless states that r was found "
        "for the required risk.",
        "The inputs of item 1 with `target_consumer_risk`: the search fails where R_C itself is wrong.",
        "Compare the printed R_C with the requirement and the printed rule with the rule of the input; if either "
        "differs, the result is not valid.",
        "None is needed: the requirement and the rule are those of the input file.")
    three = Item(
        "3", TITLES["3"],
        "With a lognormal prior the global producer's risk R_P carries an error that grows in proportion to the "
        "upper end of the integration range, exp(meanlog + 12 sdlog), and the probability of acceptance fails once "
        "that range is too long for the depth of the quadrature. For a large sdlog both are wrong in the first "
        "digits and can exceed 1; exit status 0, no warning.",
        "Lognormal prior with sdlog from about 2.5–3. The rows show sdlog 2.5, 3.0 and 3.5 for the tolerance limit "
        "1 and u = 0.1. The control is sdlog 1.5, where the error of R_P is at the limit of what counts as "
        "agreement here (10⁻⁶ relative).",
        "None in the program. A probability outside [0, 1] shows the failure, a smaller error does not; the residual "
        "of item 1 is not zero in these rows.",
        "R_P and R_C from the integrals of the header of the script; P(accept) = G(T) − R_P + R_C.")

    worst, edge, calm, calm_n, small_u = 0.0, [], 0.0, 0, {"gamma": [], "lognormal": []}
    for label, name, is_control in FIXED_LIMIT:
        c = spec(name)["conformity"]
        prior = Prior(c["process"])
        T, u, A = c["upper"], c["u"], input_limit(c)
        ref = risks(prior, T, A, u)
        r = prog.json(path(name))
        cmd = [command("run", path(name), "--format", "json")]
        correct = f"R_C = {fmt(ref.rc, 7)}"
        if r.exit != 0:
            returns, wrong, ok = failed(r), False, False
        else:
            cf = r.data["conformity"]
            g = cf["global"]
            rc, a_prog = num(g["consumer_risk"]), num(cf["acceptance"]["upper"])
            warned = warnings_in(r.data)
            res = residual(g)
            bad = not agrees(rc, ref.rc, abs_=ABS_P) or abs(a_prog - A) > 1e-12
            wrong, ok = bad and not warned, not bad
            returns = (f"exit status 0; acceptance limit {fmt(a_prog, 7)}; R_C = {fmt(rc, 7)}; residual "
                       f"P(accept) − P(conform) + R_P − R_C = {fmt(res, 4)}; {warn_text(warned)}")
            if bad and not is_control:
                worst = max(worst, abs(rc + res - ref.rc) / ref.rc)
                small_u[prior.kind].append(100 * u / (c["process"]["sd"] if prior.kind == "gamma" else T))
            if ok and is_control:
                calm, calm_n = max(calm, abs(res)), calm_n + 1
        what = describe_conformity(c, prior)
        edge.append((label, ratio_l_u(c, prior), "agrees" if ok else "is wrong" if r.exit == 0 else "is not returned"))
        if is_control:
            one.cases.append(control(label, what, path(name), cmd, returns, correct, ok))
        else:
            one.cases.append(Case(label, what, path(name), cmd, returns, correct, wrong))
    one.notes.append("*Where the result changes in these inputs.* "
                     + "; ".join(f"{kind}: R_C {edge[i][2]} at L/u = {edge[i][1]} ({edge[i][0]}) and "
                                 f"{edge[i + 1][2]} at {edge[i + 1][1]} ({edge[i + 1][0]})"
                                 for i, kind in ((0, "gamma prior, no guard band"), (2, "guard band r = 1"),
                                                 (4, "guard band r = 2"),
                                                 (6, "lognormal prior, no guard band")))
                     + f". With sdlog 1.5 ({edge[8][0]}) it {edge[8][2]}.")

    def span(values, unit):
        if not values:
            return "R_C is wrong in no row of this build"
        low, high = f"{min(values):.2g}", f"{max(values):.2g}"
        return ("in the rows where R_C is wrong, u is " + (low if low == high else f"{low} % to {high}")
                + f" % of {unit}")

    one.concerns = (
        "Whether R_C is right depends on the ratio L/u and on the guard band. The rows below give L/u for each "
        "input; the controls are inputs just outside the range, and the paragraph after the rows says between "
        "which values of L/u the result changes in these inputs. With the gamma prior, "
        f"{span(small_u['gamma'], 'the standard deviation of the process')}. No row has a normal prior; its "
        "range of integration is shorter, so that the same L/u means a smaller u. A lognormal prior meets the "
        "limitation with a larger u, because L grows as exp(12 sdlog): "
        f"{span(small_u['lognormal'], 'the tolerance limit')}.")
    one.workaround = (
        "The four probabilities that the program prints must satisfy P(accept) − P(conform) + R_P − R_C = 0. If "
        "this residual is not zero" + (f" (in the controls 1.1–1.7 it is at most {fmt(calm, 2)})" if calm_n else "")
        + ", R_C is wrong; where P(accept) and R_P are right, the residual is the missing risk (last paragraph of "
        "this section; for a lognormal prior with a large sdlog see item 3). For a required R_C, check also that "
        "the R_C printed with the limit equals the requirement (item 2).")

    for label1, label2, name, is_control in TARGET:
        c = spec(name)["conformity"]
        prior = Prior(c["process"])
        T, u, target = c["upper"], c["u"], c["target_consumer_risk"]
        a_ref = limit_for_risk(prior, T, u, target)
        r = prog.json(path(name))
        md = prog.call("run", path(name))
        cmd = [command("run", path(name), "--format", "json")]
        what = describe_conformity(c, prior)
        correct1 = (f"acceptance limit {a_ref:.6f} (r = {(T - a_ref) / (2 * u):.4f}), where R_C = {val(target)}")
        correct2 = (f"R_C = {val(target)} with the rule `{c['rule']}`, or an error that the requirement cannot be "
                    "met")
        if r.exit != 0:
            returns1 = returns2 = failed(r)
            wrong1 = wrong2 = ok1 = ok2 = False
        else:
            cf = r.data["conformity"]
            a_prog, shown = num(cf["acceptance"]["upper"]), num(cf["global"]["consumer_risk"])
            warned = warnings_in(r.data)
            true = risks(prior, T, a_prog, u).rc
            bad1 = abs(true - target) > REL * target
            bad2 = abs(shown - target) > REL * target or cf["rule"] != c["rule"]
            wrong1, wrong2, ok1, ok2 = bad1 and not warned, bad2 and not warned, not bad1, not bad2
            res = residual(cf["global"])
            returns1 = (f"exit status 0; acceptance limit {a_prog!r}; r = {fmt(num(cf['r']), 4)}; printed R_C = "
                        f"{fmt(shown, 7)}; residual {fmt(res, 4)}; {warn_text(warned)}")
            correct1 += (f"; at the limit that the program returns the risk is {fmt(true, 7)} (ratio to the "
                         f"requirement {true / target:.3f})")
            sentence = re.search(r"The guard-band multiplier r was found for the required[^\n]*?%\.", md.out)
            returns2 = (f"exit status 0; printed R_C = {fmt(shown, 7)} against the requirement {val(target)}; "
                        f"rule `{cf['rule']}`, r = {fmt(num(cf['r']), 4)}; {warn_text(warned)}; the Markdown "
                        "report " + (f"says: \"{sentence.group(0)}\"" if sentence
                                     else "has no sentence that r was found"))
        cmd2 = cmd + [command("run", path(name))]
        if is_control:
            one.cases.append(control(label1, what, path(name), cmd, returns1, correct1, ok1))
            two.cases.append(control(label2, what, path(name), cmd2, returns2, correct2, ok2))
        else:
            one.cases.append(Case(label1, what, path(name), cmd, returns1, correct1, wrong1))
            two.cases.append(Case(label2, what, path(name), cmd2, returns2, correct2, wrong2))
    one.notes.append(
        "*The residual as a diagnostic.* In the rows 1.1–1.9 where R_C is wrong, R_C plus the residual of the "
        f"program's own numbers differs from the reference R_C by at most {fmt(worst, 2)} relative."
        if worst > 0 else
        "*The residual as a diagnostic.* No row 1.1–1.9 has a wrong R_C in this build, so there is nothing to "
        "diagnose.")

    for n, name in enumerate(("01-lognormal-sdlog1.5.json", "03-lognormal-sdlog2.5.json",
                              "03-lognormal-sdlog3.0.json", "03-lognormal-sdlog3.5.json"), 1):
        c = spec(name)["conformity"]
        prior = Prior(c["process"])
        T, u, A = c["upper"], c["u"], input_limit(c)
        ref = risks(prior, T, A, u)
        r = prog.json(path(name))
        correct = f"P(accept) = {fmt(ref.accepted, 7)}; R_P = {fmt(ref.rp, 7)}"
        if r.exit != 0:
            returns, wrong, bad = failed(r), False, True
        else:
            g = r.data["conformity"]["global"]
            acc, rp = num(g["accepted"]), num(g["producer_risk"])
            warned = warnings_in(r.data)
            inside = all(math.isfinite(v) and 0 <= v <= 1 for v in (acc, rp))
            bad = not (inside and agrees(acc, ref.accepted, abs_=ABS_P) and agrees(rp, ref.rp, abs_=ABS_P))
            wrong = bad and not warned
            returns = (f"exit status 0; P(accept) = {fmt(acc, 7)}; R_P = {fmt(rp, 7)} (differences from the "
                       f"reference {fmt(acc - ref.accepted, 3)} and {fmt(rp - ref.rp, 3)}); residual "
                       f"{fmt(residual(g), 4)}; {warn_text(warned)}")
        cmd = [command("run", path(name), "--format", "json")]
        if n == 1:
            three.cases.append(control("3.1", describe_conformity(c, prior), path(name), cmd, returns, correct,
                                       not bad))
        else:
            three.cases.append(Case(f"3.{n}", describe_conformity(c, prior), path(name), cmd, returns, correct,
                                    wrong))
    return one, two, three


# ---------------------------------------------------------------------------------------------------------------
# 4, 5, 6  Effective degrees of freedom and coverage factor
# ---------------------------------------------------------------------------------------------------------------
def gum_line(g, warned):
    lo, hi = (num(v) for v in g["interval"])
    return (f"exit status 0; y = {fmt(num(g['estimate']))}; u = {fmt(num(g['standard_uncertainty']))}; ν_eff = "
            f"{fmt(num(g['effective_dof']), 17)}; k = {fmt(num(g['coverage_factor']))}; U = "
            f"{fmt(num(g['expanded_uncertainty']))}; interval [{fmt(lo)}, {fmt(hi)}]; {warn_text(warned)}")


def item_4(prog):
    t1 = t_quantile(1.0)
    it = Item(
        "4", TITLES["4"],
        "When all first-order sensitivity coefficients are zero at the estimates and the standard uncertainty comes "
        "from the higher-order terms (`higher_order: true`), the effective degrees of freedom come out as −0.0 "
        f"instead of infinite. The coverage factor for 95 % is then that of one degree of freedom, {t1:.2f} instead "
        f"of {Z95:.2f}, so that the expanded uncertainty and the coverage interval of the GUM uncertainty framework "
        f"are {t1 / Z95:.2f} times too wide, without a warning; the estimate and the standard uncertainty are "
        "right. With `dof_rounding: exact` the program crashes instead of returning a result. A related case: when "
        "an input with zero sensitivity contributes only through the higher-order terms, ν_eff is limited to the "
        "sum of the degrees of freedom of the other components, and the expanded uncertainty is too large.",
        "Models evaluated at a point where every first derivative is zero, for example Y = X1² + X2² at "
        "x1 = x2 = 0: the three library projects of JCGM 101:2008, 9.4, with x1 = 0 "
        "(`jcgm101-9.4-comparison-loss-x000`, `-x000-correlated`, `-x000-correlated-higher-order`). Row 4.3 has the "
        "model and the data of the first of them. Its consequence: the 95 % coverage interval of the GUM "
        "uncertainty framework with higher-order terms that the documents print for this row — half-width 98 × "
        "10⁻⁶ = 1.96 × 50 × 10⁻⁶, [−98, 98] × 10⁻⁶ in Table 8 of JCGM 101:2008 and [−48, 148] × 10⁻⁶ in Table 16.1 "
        "of JCGM GUM-5:2026 — is not reproduced; the estimate and the standard uncertainty of that row are, and the "
        "library compares only these and the Monte Carlo results.",
        "State the coverage factor in the project (`analysis.gum.coverage_factor`, row 4.5), or report the Monte "
        "Carlo coverage interval, which is not affected.",
        "ν_eff is infinite when no input has finite degrees of freedom, and the coverage factor is then the normal "
        "quantile z₀.₉₇₅ (SciPy). The standard uncertainty of a sum of squares of normal quantities with mean zero "
        "is √(2 tr Σ²) and its mean tr Σ (NumPy). Row 4.4: Welch–Satterthwaite formula with the combined variance, "
        "in rational arithmetic.")

    def zero_case(label, name, what):
        y_ref, u_ref = sum_of_squares_moments([1.0])
        r = prog.json(path(name))
        correct = (f"y = {fmt(y_ref)}; u = {fmt(u_ref)}; ν_eff = ∞; k = {fmt(Z95)}; U = {fmt(Z95 * u_ref)}")
        if r.exit != 0:
            returns, wrong = failed(r), r.crashed
        else:
            g = r.data["gum"]
            wrong = not (num(g["effective_dof"]) == math.inf and agrees(num(g["coverage_factor"]), Z95))
            returns = gum_line(g, warnings_in(r.data))
        it.cases.append(Case(label, what, path(name), [command("run", path(name), "--format", "json")], returns,
                             correct, wrong))

    zero_case("4.1", "04-zero-sensitivity.json", "Y = X1², X1 normal with mean 0 and s.d. 1, higher-order terms")
    zero_case("4.2", "04-zero-sensitivity-exact.json", "the same with `dof_rounding: exact`")

    name = "04-comparison-loss-x1-0.json"
    sds = [q["distribution"]["sd"] for q in spec(name)["model"]["inputs"]]
    y_ref, u_ref = (1e6 * v for v in sum_of_squares_moments(sds))
    half = Z95 * u_ref
    r = prog.json(path(name))
    correct = (f"y = {fmt(y_ref)}; u = {fmt(u_ref)}; ν_eff = ∞; k = {fmt(Z95)}; U = {fmt(half)}; interval "
               f"[{fmt(y_ref - half)}, {fmt(y_ref + half)}]")
    if r.exit != 0:
        returns, wrong = failed(r), r.crashed
    else:
        g = r.data["gum"]
        lo, hi = (num(v) for v in g["interval"])
        wrong = not agrees(0.5 * (hi - lo), half)
        returns = gum_line(g, warnings_in(r.data)) + f"; half-width {0.5 * (hi - lo) / half:.4g} times the reference"
    it.cases.append(Case("4.3", "δY = 10⁶ (X1² + X2²), x1 = x2 = 0, u(x1) = u(x2) = 0.005, higher-order terms "
                         "(unit 10⁻⁶)", path(name), [command("run", path(name), "--format", "json")], returns,
                         correct, wrong))

    name = "04-zero-sensitivity-mixed.json"
    x1, x2 = spec(name)["model"]["inputs"]
    var_high = 2 * Fraction(x1["distribution"]["sd"]) ** 4  # variance of X1², mean zero
    var_x2 = Fraction(x2["distribution"]["sd"]) ** 2
    nu_ref = float((var_high + var_x2) ** 2 / (var_x2**2 / Fraction(x2["dof"])))
    k_ref = t_quantile(nu_ref)
    u_ref = exact_sqrt(var_high + var_x2)
    r = prog.json(path(name))
    correct = f"u = {fmt(u_ref)}; ν_eff = {fmt(nu_ref)}; k = {fmt(k_ref)}; U = {fmt(k_ref * u_ref)}"
    if r.exit != 0:
        returns, wrong = failed(r), r.crashed
    else:
        g = r.data["gum"]
        wrong = not agrees(num(g["effective_dof"]), nu_ref)
        returns = (gum_line(g, warnings_in(r.data))
                   + f"; U {num(g['expanded_uncertainty']) / (k_ref * u_ref):.4g} times the reference")
    it.cases.append(Case("4.4", "Y = X1² + X2, both normal with mean 0 and s.d. 1, X2 with 4 degrees of freedom, "
                         "higher-order terms", path(name), [command("run", path(name), "--format", "json")],
                         returns, correct, wrong))

    name = "04-zero-sensitivity-k2.json"
    u_ref = sum_of_squares_moments([1.0])[1]
    r = prog.json(path(name))
    if r.exit != 0:
        returns, ok = failed(r), False
    else:
        g = r.data["gum"]
        ok = agrees(num(g["expanded_uncertainty"]), 2 * u_ref)
        returns = gum_line(g, warnings_in(r.data))
    it.cases.append(Case("4.5", "as 4.1 with `coverage_factor: 2`", path(name),
                         [command("run", path(name), "--format", "json")], returns, f"U = 2u = {fmt(2 * u_ref)}",
                         None, "workaround", ok))
    return it


def item_5(prog):
    it = Item(
        "5", TITLES["5"],
        "By default the effective degrees of freedom are truncated to the next lower integer before the coverage "
        "factor is taken from the t-distribution. When the Welch–Satterthwaite formula gives an integer in exact "
        "arithmetic, rounding in floating point can leave the computed value one unit in the last place below that "
        "integer, and the coverage factor is then that of ν − 1.",
        "A single component with finite degrees of freedom, or equal components; whether the last place is lost "
        "depends on the numbers. The error is on the safe side (k too large): by a factor of "
        f"{t_quantile(1.0) / t_quantile(2.0):.2f} for ν = 2, by {100 * (t_quantile(6.0) / t_quantile(7.0) - 1):.1f} % "
        "for ν = 7, less for larger ν.",
        "`dof_rounding: exact` uses the value without truncation; or state the coverage factor.",
        "ν from the Welch–Satterthwaite formula in rational arithmetic on the numbers of the file; k = t₀.₉₇₅(ν) "
        "from SciPy, checked with mpmath.")
    rows = (("5.1", "05-two-equal-components.json", "Y = X1 + X2, both with u = 0.45 and 1 degree of freedom"),
            ("5.2", "05-single-t-dof7.json", "Y = X1, a t-distribution with 7 degrees of freedom and scale 0.45"))
    for label, name, what in rows:
        variances, dofs = [], []
        for q in spec(name)["model"]["inputs"]:
            d = q["distribution"]
            if d["type"] == "t":
                nu = Fraction(d["dof"])
                variances.append(Fraction(d["scale"]) ** 2 * nu / (nu - 2))
                dofs.append(nu)
            else:
                variances.append(Fraction(d["sd"]) ** 2)
                dofs.append(Fraction(q["dof"]))
        nu_exact = sum(variances) ** 2 / sum(v * v / n for v, n in zip(variances, dofs))
        nu_ref = float(nu_exact)
        k_ref = t_quantile(nu_ref)
        r = prog.json(path(name))
        correct = f"ν_eff = {nu_exact}; k = {fmt(k_ref)}"
        if r.exit != 0:
            returns, wrong = failed(r), False
        else:
            g = r.data["gum"]
            k = num(g["coverage_factor"])
            wrong = not agrees(k, k_ref)
            returns = (f"exit status 0; ν_eff = {fmt(num(g['effective_dof']), 17)}; k = {fmt(k)}, "
                       f"{k / k_ref:.4g} times the reference; {warn_text(warnings_in(r.data))}")
        it.cases.append(Case(label, what, path(name), [command("run", path(name), "--format", "json")], returns,
                             correct, wrong))
    return it


def item_6(prog):
    it = Item(
        "6", TITLES["6"],
        "A t-distribution with ν < 1 is accepted, but the Monte Carlo sampler and the coverage factor of the GUM "
        "uncertainty framework treat it as ν = 1: the Monte Carlo coverage interval and k are those of one degree of "
        "freedom. The warning that the program gives (no finite variance) says that the coverage interval remains "
        "valid, which is not the case here.",
        "Inputs of type `t` with `dof` below 1.",
        "None; do not use ν < 1.",
        "The 97.5 % quantile of the t-distribution with ν degrees of freedom (SciPy, checked with mpmath) is the "
        "half-width of the 95 % interval of Y = X and the coverage factor.")
    name = "06-t-dof0.5.json"
    nu = spec(name)["model"]["inputs"][0]["distribution"]["dof"]
    trials, seed = trials_of(name), spec(name)["analysis"]["mcm"]["seed"]
    q, q1 = t_quantile(nu), t_quantile(1.0)
    se = math.sqrt(0.025 * 0.975 / trials) / float(stats.t.pdf(q, nu)) / q
    it.reference += (f" From {count(trials)} trials the quantile has a relative standard error of "
                     f"{100 * se:.1f} % (√(p(1 − p)/M) over the density at the quantile); the predicate allows 10 %.")
    r = prog.json(path(name))
    correct = (f"interval ±{fmt(q)}; k = {fmt(q)} (for comparison, one degree of freedom: {fmt(q1)})")
    if r.exit != 0:
        returns, wrong = failed(r), False
    else:
        lo, hi = (num(v) for v in r.data["mcm"]["symmetric_interval"])
        half = 0.5 * (hi - lo)
        k = num(r.data["gum"]["coverage_factor"])
        wrong = abs(half - q) > 0.10 * q or not agrees(k, q)
        coverage = float(stats.t.cdf(hi, nu) - stats.t.cdf(lo, nu))
        returns = (f"exit status 0; Monte Carlo 95 % interval [{fmt(lo)}, {fmt(hi)}], which holds "
                   f"{100 * coverage:.1f} % of the distribution; k = {fmt(k)}; "
                   f"{warn_text(warnings_in(r.data))}")
    it.cases.append(Case("6.1", f"Y = X, X a t-distribution with ν = {nu:g} and scale 1; "
                         f"{count(trials)} trials, seed {seed}",
                         path(name), [command("run", path(name), "--format", "json")], returns, correct, wrong))
    return it


# ---------------------------------------------------------------------------------------------------------------
# 7, 8, 9  Correlations, scale, input check
# ---------------------------------------------------------------------------------------------------------------
def linear_u(name, signs):
    """Standard uncertainty of Σ sign·X in rational arithmetic, from the values of the file (last pair wins)."""
    m = spec(name)["model"]
    idx = {q["name"]: i for i, q in enumerate(m["inputs"])}
    s = [Fraction(q["distribution"]["sd"]) * sign for q, sign in zip(m["inputs"], signs)]
    var = sum(x * x for x in s)
    pairs = {}
    for c in m.get("correlations", []):
        pairs[frozenset((idx[c["a"]], idx[c["b"]]))] = Fraction(c["r"])
    for pair, r in pairs.items():
        i, j = tuple(pair)
        var += 2 * r * s[i] * s[j]
    return exact_sqrt(var)


def model_run(prog, name, *extra):
    r = prog.json(path(name), *extra)
    return r, [command("run", path(name), *extra, "--format", "json")]


def item_7(prog):
    it = Item(
        "7", TITLES["7"],
        "(a) Whether the correlation matrix is positive semi-definite is checked only when the Monte Carlo method "
        "runs; without it the GUM uncertainty framework accepts a matrix that is no correlation matrix. (b) When "
        "the same pair of quantities is given twice, the last value is used without a message. (c) With a "
        "correlation coefficient of exactly ±1 and a model in which the two contributions cancel, the combined "
        "variance is the sum of the squared contributions plus a correlation term that removes it again; a third "
        "contribution that is small against the two is rounded away in the sum, and the GUM standard uncertainty "
        "can be 0. (d) In the Monte Carlo method the factorisation of the covariance matrix treats a pivot below "
        "10⁻¹² (relative) as zero: a correlation with 1 − r² ≤ 10⁻¹² is sampled as exactly ±1, so that the standard "
        "uncertainty of a difference of the two quantities is wrong.",
        "(a) projects without Monte Carlo (`\"mcm\": null` or `--no-mcm`); (b) any project; (c) |r| = 1 with a "
        f"third contribution whose variance is below about {fmt(float(np.finfo(float).eps), 2)} (the spacing of "
        "double-precision numbers) of the two that cancel: it is lost entirely, a larger one in part; (d) "
        "1 − r² ≤ 10⁻¹², that is |r| closer to 1 than about 5 × 10⁻¹³, where the result depends on the difference of "
        "the correlated quantities.",
        "(a) run the Monte Carlo method once, which reports the error; (b) give each pair once; (c), (d) compare "
        "the GUM and the Monte Carlo standard uncertainty: in the rows below they differ where one of them is "
        "wrong, and the validation of the GUM result (JCGM 101, clause 8) then fails.",
        "Eigenvalues of the correlation matrix (NumPy). Standard uncertainty of a sum or difference with "
        "correlation, u² = Σ u_i² + 2 Σ r_ij s_i s_j u_i u_j, in rational arithmetic on the numbers of the file. "
        "The predicate allows 5 % for Monte Carlo values.")
    trials = trials_of("07-correlation-1-1e-13.json")
    it.reference += (f" From {count(trials)} trials a Monte Carlo standard uncertainty has a relative standard error "
                     f"of {100 / math.sqrt(2 * (trials - 1)):.2f} % (1/√(2(M − 1)), normal output).")

    name = "07-not-positive-definite.json"
    m = spec(name)["model"]
    idx = {q["name"]: i for i, q in enumerate(m["inputs"])}
    R = np.eye(len(idx))
    for c in m["correlations"]:
        R[idx[c["a"]], idx[c["b"]]] = R[idx[c["b"]], idx[c["a"]]] = c["r"]
    eig = float(np.linalg.eigvalsh(R).min())
    r1, cmd1 = model_run(prog, name, "--no-mcm")
    r2, cmd2 = model_run(prog, name)
    first = (f"exit status 0, u = {fmt(num(r1.data['gum']['standard_uncertainty']))}, "
             f"{warn_text(warnings_in(r1.data))}" if r1.exit == 0 else failed(r1))
    second = ("exit status 0" if r2.exit == 0 else failed(r2))
    it.cases.append(Case("7.1", "Y = X1 + X2 + X3, s.d. 1 each, r = 0.9, 0.9, −0.9", path(name), cmd1 + cmd2,
                         f"without Monte Carlo: {first}; with Monte Carlo: {second}",
                         f"an error in both runs: the smallest eigenvalue of the matrix is {fmt(eig)}",
                         r1.exit == 0 and eig < 0))

    name = "07-pair-given-twice.json"
    values = [c["r"] for c in spec(name)["model"]["correlations"]]
    u_each = [math.sqrt(2 + 2 * v) for v in values]
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), False
    else:
        warned = warnings_in(r.data)
        wrong = not warned
        returns = f"exit status 0; u = {fmt(num(r.data['gum']['standard_uncertainty']))}; {warn_text(warned)}"
    it.cases.append(Case("7.2", f"Y = X1 + X2, s.d. 1 each, r(X1, X2) = {val(values[0])} and r(X2, X1) = "
                         f"{val(values[1])}",
                         path(name), cmd, returns,
                         f"an error: the two values contradict each other (u = {fmt(u_each[0])} with the first, "
                         f"{fmt(u_each[1])} with the second)", wrong))

    name = "07-full-correlation-cancellation.json"
    u_ref = linear_u(name, (1, -1, 1))
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), False
    else:
        u = num(r.data["gum"]["standard_uncertainty"])
        wrong = not agrees(u, u_ref) and not r.data["gum"]["warnings"]
        returns = (f"exit status 0; GUM u = {fmt(u)}; Monte Carlo u = "
                   f"{fmt(num(r.data['mcm']['standard_uncertainty']))}; {warn_text(warnings_in(r.data))}")
    it.cases.append(Case("7.3", "Y = X1 − X2 + X3, s.d. 1, 1 and 10⁻⁹, r(X1, X2) = 1", path(name), cmd, returns,
                         f"u = {fmt(u_ref)}", wrong))

    for label, name, is_control in (("7.4", "07-correlation-1-1e-12.json", True),
                                    ("7.5", "07-correlation-1-1e-13.json", False)):
        rho = spec(name)["model"]["correlations"][0]["r"]
        u_ref = linear_u(name, (1, -1))
        r, cmd = model_run(prog, name)
        what = f"Y = X1 − X2, s.d. 1 each, r = {rho!r} (1 − r² = {fmt(float(1 - Fraction(rho) ** 2), 3)})"
        if r.exit != 0:
            returns, bad = failed(r), False
        else:
            u = num(r.data["mcm"]["standard_uncertainty"])
            bad = not agrees(u, u_ref, rel=0.05)
            returns = (f"exit status 0; GUM u = {fmt(num(r.data['gum']['standard_uncertainty']))}; Monte Carlo u = "
                       f"{fmt(u)}; {warn_text(warnings_in(r.data))}")
        correct = f"u = {fmt(u_ref)}"
        if is_control:
            it.cases.append(control(label, what, path(name), cmd, returns, correct, r.exit == 0 and not bad))
        else:
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, bad))
    return it


def item_8(prog):
    tiny, huge = float(np.finfo(float).tiny), float(np.finfo(float).max)
    it = Item(
        "8", TITLES["8"],
        "(a) The standard uncertainty of an input is taken from the variance of its distribution. When the square "
        "of the standard deviation is below the range of normal double-precision numbers it loses digits and then "
        "becomes zero; the input is then treated as exactly known and the GUM standard uncertainty is 0, without a "
        "warning, also when the sensitivity coefficient is so large that the contribution is of ordinary size. "
        "(b) The Monte Carlo sampling of correlated inputs multiplies two variances; when that product overflows, "
        "the samples have no spread and the Monte Carlo standard uncertainty is 0. "
        "(c) The Welch–Satterthwaite formula has the fourth powers of the standard uncertainties; when they "
        "overflow or underflow, the effective degrees of freedom are returned as the sum of the degrees of freedom "
        "of the inputs, without a warning, and the coverage factor is too small.",
        f"(a) standard deviations below about {fmt(math.sqrt(tiny), 3)} (the square root of the smallest normal "
        f"double); the square is zero below about {fmt(float(mp.sqrt(mp.mpf(5e-324) / 2)), 2)}. (b) correlated "
        f"inputs with standard deviations above about {fmt(huge ** 0.25, 3)} (the fourth root of the largest "
        "double). (c) inputs with finite degrees of freedom and a combined standard uncertainty above about "
        f"{fmt(huge ** 0.25, 3)} or below about {fmt(tiny ** 0.25, 3)}. Quantities expressed in ordinary units are "
        "far from all three.",
        "Express the quantities in other units. In both cases the GUM and the Monte Carlo standard uncertainty "
        "differ, and the validation of the GUM result fails.",
        "u(y) = |c| u(x) for Y = cX and u(y) = c √(u₁² + u₂² + 2 r u₁ u₂) for Y = c (X1 + X2), with mpmath (30 "
        "digits) on the numbers of the file. The predicate allows 5 % for Monte Carlo values"
        f" ({count(trials_of('08-sd-1e-170.json'))} trials). For (c): ν_eff from the Welch–Satterthwaite formula "
        "in rational arithmetic on the numbers of the file, truncated to an integer; k = t₀.₉₇₅(ν) from SciPy, "
        "checked with mpmath.")

    for label, name, is_control in (("8.1", "08-sd-1e-150.json", True), ("8.2", "08-sd-1e-170.json", False)):
        m = spec(name)["model"]
        sd = m["inputs"][0]["distribution"]["sd"]
        factor = float(m["output"]["expression"].split("*")[0])
        u_ref = float(mp.mpf(factor) * mp.mpf(sd))
        r, cmd = model_run(prog, name)
        what = f"Y = {val(factor)} · X, X normal with s.d. {val(sd)}"
        if r.exit != 0:
            returns, bad, warned = failed(r), False, []
        else:
            g = r.data["gum"]
            u, warned = num(g["standard_uncertainty"]), g["warnings"]
            bad = not agrees(u, u_ref)
            returns = (f"exit status 0; GUM u = {fmt(u)}; Monte Carlo u = "
                       f"{fmt(num(r.data['mcm']['standard_uncertainty']))}; {warn_text(warnings_in(r.data))}")
        correct = f"u = {fmt(u_ref)}"
        if is_control:
            it.cases.append(control(label, what, path(name), cmd, returns, correct, r.exit == 0 and not bad))
        else:
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, bad and not warned))

    for label, name, is_control in (("8.3", "08-sd-1e77-correlated.json", True),
                                    ("8.4", "08-sd-1e78-correlated.json", False)):
        m = spec(name)["model"]
        s1, s2 = (mp.mpf(q["distribution"]["sd"]) for q in m["inputs"])
        rho = m["correlations"][0]["r"]
        factor = float(m["output"]["expression"].split("*")[0])
        u_ref = float(mp.mpf(factor) * mp.sqrt(s1 * s1 + s2 * s2 + 2 * mp.mpf(rho) * s1 * s2))
        r, cmd = model_run(prog, name)
        what = (f"Y = {val(factor)} · (X1 + X2), both normal with s.d. {val(float(s1))}, r = {val(rho)}")
        if r.exit != 0:
            returns, bad = failed(r), False
        else:
            u = num(r.data["mcm"]["standard_uncertainty"])
            bad = not agrees(u, u_ref, rel=0.05)
            returns = (f"exit status 0; GUM u = {fmt(num(r.data['gum']['standard_uncertainty']))}; Monte Carlo u = "
                       f"{fmt(u)}; {warn_text(warnings_in(r.data))}")
        correct = f"u = {fmt(u_ref)}"
        if is_control:
            it.cases.append(control(label, what, path(name), cmd, returns, correct, r.exit == 0 and not bad))
        else:
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, bad))

    for label, name, is_control in (("8.5", "08-dof-sd-1e70.json", True), ("8.6", "08-dof-sd-1e80.json", False)):
        inputs = spec(name)["model"]["inputs"]
        variances = [Fraction(q["distribution"]["sd"]) ** 2 for q in inputs]
        dofs = [Fraction(q["dof"]) for q in inputs]
        nu_exact = sum(variances) ** 2 / sum(v * v / n for v, n in zip(variances, dofs))
        k_ref = t_quantile(float(math.floor(nu_exact)))
        r, cmd = model_run(prog, name)
        what = ("Y = X1 + X2, normal with s.d. " + " and ".join(val(q["distribution"]["sd"]) for q in inputs)
                + ", " + " and ".join(str(n) for n in dofs) + " degrees of freedom")
        if r.exit != 0:
            returns, bad, warned = failed(r), False, []
        else:
            g = r.data["gum"]
            k, warned = num(g["coverage_factor"]), g["warnings"]
            bad = not agrees(k, k_ref)
            returns = (f"exit status 0; ν_eff = {fmt(num(g['effective_dof']))}; k = {fmt(k)}, {k / k_ref:.4g} times "
                       f"the reference; {warn_text(warnings_in(r.data))}")
        correct = f"ν_eff = {nu_exact} = {fmt(float(nu_exact))}; k = {fmt(k_ref)}"
        if is_control:
            it.cases.append(control(label, what, path(name), cmd, returns, correct, r.exit == 0 and not bad))
        else:
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, bad and not warned))
    return it


def item_9(prog):
    it = Item(
        "9", TITLES["9"],
        "A beta distribution given by its mean and standard deviation is accepted with a negative standard "
        "deviation; the result is that of the absolute value. Other distributions reject a negative standard "
        "deviation with an error (control).",
        "Inputs of type `beta` given by `mean` and `sd`.",
        "None needed beyond a correct input; a sign error in the file is not detected.",
        "None: a negative number is not a standard deviation, so the correct outcome is an error.")
    name = "09-beta-negative-sd.json"
    d = spec(name)["model"]["inputs"][0]["distribution"]
    r, cmd = model_run(prog, name)
    returns = (f"exit status 0; u = {fmt(num(r.data['gum']['standard_uncertainty']))}; "
               f"{warn_text(warnings_in(r.data))}" if r.exit == 0 else failed(r))
    it.cases.append(Case("9.1", f"Y = X, X a beta distribution with mean {val(d['mean'])} and s.d. {val(d['sd'])}",
                         path(name), cmd, returns, "an error that names the standard deviation", r.exit == 0))
    name = "09-normal-negative-sd.json"
    d = spec(name)["model"]["inputs"][0]["distribution"]
    r, cmd = model_run(prog, name)
    returns = "exit status 0" if r.exit == 0 else failed(r)
    it.cases.append(control("9.2", f"Y = X, X normal with mean {val(d['mean'])} and s.d. {val(d['sd'])}", path(name),
                            cmd, returns, "an error that names the standard deviation",
                            r.exit not in (0, 101) and not r.crashed))
    return it


# ---------------------------------------------------------------------------------------------------------------
# 10, 11, 12  Reporting, Monte Carlo warnings, kapsam check
# ---------------------------------------------------------------------------------------------------------------
REPORTED = re.compile(r"\*\*Reported result:\*\*\s*(\S+ = \([^)]*\))")


def item_10(prog):
    it = Item(
        "10", TITLES["10"],
        "(a) When the evaluated expanded uncertainty is smaller than the laboratory's calibration and measurement "
        "capability (CMC), the CMC is reported instead. It is then rounded to two significant digits by the rule "
        "for expanded uncertainties (ordinary rounding unless that lowers the value by more than 5 %), so that a "
        "CMC given with more digits can be reported up to 5 % below its own value. (b) When the estimate lies outside "
        "a physical bound of the measurand (`lower_bound`, `upper_bound`), the interval y ± U truncated at the bound "
        "is written with its lower end above its upper end. The report says in the same sentence that the estimate "
        "lies outside the bounds and that the Monte Carlo result restricted to the bounds should be reported.",
        "(a) a CMC given with more than two significant digits whose rounding to two digits goes down (1.04 → 1.0; "
        "1.06 → 1.1 is the control); (b) an estimate beyond a bound by more than U.",
        "(a) give the CMC with two significant digits; (b) report the Monte Carlo result, as the report says.",
        "(a) the CMC of the file; a reported expanded uncertainty must not be below it. (b) the two ends of the "
        "interval as the program prints them.")
    for label, name, is_control in (("10.1", "10-cmc-1.04.json", False), ("10.2", "10-cmc-1.06.json", True)):
        cmc = spec(name)["reporting"]["cmc"]["expanded"]
        md = prog.call("run", path(name))
        js = prog.json(path(name))
        cmds = [command("run", path(name)), command("run", path(name), "--format", "json")]
        up = math.ceil(cmc * 10 - 1e-9) / 10
        correct = f"a reported U not below the CMC {val(cmc)}: {val(up)} with two significant digits"
        m = REPORTED.search(md.out)
        if md.exit != 0 or js.exit != 0:
            returns, bad, ok = failed(md if md.exit else js), False, False
        elif not m or "±" not in m.group(1):
            returns, bad, ok = "exit status 0; no line \"Reported result\" with ± in the Markdown report", None, False
        else:
            reported = float(m.group(1).split("±")[1].strip(" )").replace("−", "-").replace(",", "."))
            bad, ok = reported < cmc, reported >= cmc
            returns = (f"exit status 0; evaluated U = {fmt(num(js.data['gum']['expanded_uncertainty']), 4)}; the "
                       f"Markdown report gives \"{m.group(1)}\"")
        what = f"Y = X1, normal with mean 1 and s.d. 0.01; CMC {val(cmc)} as an expanded uncertainty"
        if is_control:
            it.cases.append(control(label, what, path(name), cmds, returns, correct, ok))
        else:
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, bad))

    name = "10-estimate-outside-bound.json"
    out = spec(name)["model"]
    md = prog.call("run", path(name))
    js = prog.json(path(name))
    cmds = [command("run", path(name), "--format", "json"), command("run", path(name))]
    if js.exit != 0:
        returns, bad = failed(js), False
    else:
        b, g = js.data.get("bounded") or {}, js.data["gum"]
        given = b.get("gum_interval")
        interval = [num(v) for v in (given or [math.nan, math.nan])]
        bad = interval[0] > interval[1]
        m = REPORTED.search(md.out)
        shown = (f"[{fmt(interval[0], 7)}, {fmt(interval[1], 7)}]" if given else
                 "null" + ("; `bounded.gum_outside` = true" if b.get("gum_outside") else ""))
        returns = (f"exit status 0; `bounded.gum_interval` = {shown}; "
                   f"y ± U = [{fmt(num(g['interval'][0]), 7)}, {fmt(num(g['interval'][1]), 7)}]; the Markdown "
                   f"report gives \"{m.group(1) if m else '?'}\"")
    it.cases.append(Case("10.3", f"Y = X1, normal with mean {val(out['inputs'][0]['distribution']['mean'])} and "
                         f"s.d. {val(out['inputs'][0]['distribution']['sd'])}; `upper_bound` "
                         f"{val(out['output']['upper_bound'])}",
                         path(name), cmds, returns,
                         "no interval whose lower end is above its upper end: the whole of y ± U lies beyond the "
                         "bound", bad))
    return it


def item_11(prog):
    it = Item(
        "11", TITLES["11"],
        "(a) The warning that the Monte Carlo standard uncertainty does not converge is given from the inputs: it "
        "appears for every t-distributed input with ν ≤ 2, also when the output is bounded and its standard "
        "deviation is finite. (b) A model that divides by a quantity whose density is not zero at zero has no "
        "variance, but a warning appears only when the sample shows it (a large kurtosis), that is, when trials "
        "come near zero. (c) In the adaptive procedure the trials are run in batches of 10 000; a `max_trials` "
        "below that is exceeded by the first batch. (d) Row 11.4 checks whether a run of the adaptive procedure "
        "that did not converge says so anywhere but in the field `converged` of the JSON output.",
        "(a) bounded functions (atan, a saturating response) of heavy-tailed inputs; (b) denominators many standard "
        "deviations away from zero; (c) `adaptive` with `max_trials` below 10 000.",
        "(a) the warning can be disregarded when the output is known to be bounded; (b) see the record "
        "`robustness.md` for the probability of a denominator near zero; (c) give at least 10 000.",
        "(a) atan of a standard Cauchy quantity is rectangular on (−π/2, π/2), standard deviation π/√12. (b) "
        "P(X ≤ 0) and the density of X at zero from the normal distribution (SciPy). (c) the `max_trials` of the "
        "file.")
    name = "11-atan-t1.json"
    u_ref = math.pi / math.sqrt(12)
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), False
    else:
        u = num(r.data["mcm"]["standard_uncertainty"])
        w = [x for x in r.data["mcm"]["warnings"] if x.get("code") == "infinite_variance_input"]
        wrong = bool(w) and agrees(u, u_ref, rel=0.01)
        returns = (f"exit status 0; Monte Carlo u = {fmt(u)}; {warn_text(r.data['mcm']['warnings'])}"
                   + (f": \"{w[0]['message']}\"" if w else ""))
    it.cases.append(Case("11.1", "Y = atan(X), X a t-distribution with ν = 1 and scale 1; "
                         f"{count(trials_of(name))} trials", path(name), cmd, returns,
                         f"u = π/√12 = {fmt(u_ref)}, a finite standard deviation that the sample estimates; no "
                         "warning that it must not be reported", wrong))

    name = "11-reciprocal-normal.json"
    d = spec(name)["model"]["inputs"][0]["distribution"]
    trials = spec(name)["analysis"]["mcm"]["trials"]
    p0 = float(stats.norm.cdf(0, d["mean"], d["sd"]))
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), False
    else:
        wrong = not r.data["mcm"]["warnings"]
        returns = (f"exit status 0; Monte Carlo u = {fmt(num(r.data['mcm']['standard_uncertainty']))}; "
                   f"{warn_text(r.data['mcm']['warnings'])}")
    it.cases.append(Case("11.2", f"Y = 1/X, X normal with mean {val(d['mean'])} and s.d. {val(d['sd'])}; "
                         f"{count(trials)} trials", path(name), cmd, returns,
                         "1/X has no variance: the density of X at zero is "
                         f"{fmt(float(stats.norm.pdf(0, d['mean'], d['sd'])), 3)}, "
                         f"not zero. P(X ≤ 0) = {fmt(p0, 3)}, so that {count(trials)} trials do not come near "
                         "zero and the sample cannot show it", wrong))

    name = "11-adaptive-max-trials-1000.json"
    limit = spec(name)["analysis"]["mcm"]["adaptive"]["max_trials"]
    r, cmd = model_run(prog, name)
    what = f"Y = X, X normal; adaptive procedure, `ndig` 2, `max_trials` {limit}"
    correct = f"at most {limit} trials, or an error that `max_trials` is smaller than one block"
    if r.exit != 0:
        it.cases.append(Case("11.3", what, path(name), cmd, failed(r), correct, False))
    else:
        m = r.data["mcm"]
        it.cases.append(Case("11.3", what, path(name), cmd,
                             f"exit status 0; trials = {m['trials']}; `converged` = {str(m['converged']).lower()}",
                             correct, m["trials"] > limit))

    # A limit of two batches, which every build accepts and which is too small for two significant digits.
    name = "11-adaptive-max-trials-20000.json"
    limit = spec(name)["analysis"]["mcm"]["adaptive"]["max_trials"]
    r, cmd = model_run(prog, name)
    md = prog.call("run", path(name))
    what = (f"Y = X, X normal; adaptive procedure, `ndig` 2, `max_trials` {limit}: where the program says that the "
            "procedure did not converge")
    correct = "the report says that the procedure did not converge"
    if r.exit != 0:
        it.cases.append(Case("11.4", what, path(name), cmd, failed(r), correct, False))
        return it
    m = r.data["mcm"]
    flag = [ln.strip() for ln in md.out.splitlines()
            if "⚠" in ln or re.search(r"did not reach|not converge|maximum number of trials", ln)]
    if m["converged"]:
        remark = "With this build the procedure converges for this input, so that the row does not apply."
    elif flag and not m["warnings"]:
        remark = ("Not reproduced with the input above: the Markdown report has the line quoted in the row. The list "
                  "`warnings` of the JSON output has no entry for it, so that a program that reads the JSON output "
                  "must look at the field `converged`.")
    else:
        remark = ("Not reproduced with the input above: the program says it where the row quotes it, in the "
                  "Markdown report and in the list `warnings` of the JSON output.")
    it.cases.append(Case("11.4", what, path(name), cmd + [command("run", path(name))],
                         f"JSON: trials = {m['trials']}; `converged` = {str(m['converged']).lower()}, "
                         f"{warn_text(m['warnings'])}; Markdown report: "
                         + (f"\"{flag[0]}\"" if flag else "no line about it"),
                         correct, (not m["converged"]) and not m["warnings"] and not flag, remark=remark))
    return it


def item_12(prog):
    it = Item(
        "12", TITLES["12"],
        "`kapsam check` compares the results with the section of `expected` that belongs to the type of the project "
        "(`gum` and `mcm` for a measurement model, `topdown` for a top-down evaluation, and so on). Reference values "
        "in another section, and Monte Carlo reference values of a project whose Monte Carlo evaluation does not "
        "run, are skipped without a message: the project counts as passed, or as having no reference values. "
        "Separately, `--trials` of `kapsam run` is not applied to the total global risks of a multicomponent "
        "conformity project (`--seed` is).",
        "Project files written by hand, where a reference value can end up in the wrong section. In the library "
        "every reference value is in the section of its project type.",
        "Count the values: the line `ok … (n values)` gives the number compared; it must equal the number of "
        "reference values in the file. For the trials, set `global_trials` in the file.",
        "The number of reference values in the file (rows 12.1–12.3 hold one value that cannot be right, 900 ± 0, "
        "so a complete comparison fails); the number of trials asked for on the command line.")
    rows = (("12.1", "12-check-other-section.json", "ok", "1 values", "1 passed, 0 failed, 0 without",
             "a model project with `expected.gum.estimate` 0 ± 0 and `expected.topdown.components.test` 900 ± 0"),
            ("12.2", "12-check-only-other-section.json", "--", "no reference values", "0 passed, 0 failed, 1 without",
             "a model project with only `expected.topdown.components.test` 900 ± 0"),
            ("12.3", "12-check-mcm-not-run.json", "ok", "1 values", "1 passed, 0 failed, 0 without",
             "a model project with `\"mcm\": null`, `expected.gum.estimate` 0 ± 0 and `expected.mcm.estimate` 900 ± 0"))
    for label, name, mark, count, summary, what in rows:
        r = prog.call("check", path(name))
        lines = [ln.strip() for ln in (r.out + r.err).splitlines() if ln.strip()]
        silent = [f"{mark}  {path(name)} ({count})", f"{summary} reference values (1 files)"]
        n = sum(len(v) for v in spec(name)["expected"].values())
        it.cases.append(Case(label, what, path(name), [command("check", path(name))],
                             f"exit status {r.exit}; output: " + " / ".join(f"`{ln}`" for ln in lines),
                             f"a failure (the value 900 is not the result), or a message that names the value that "
                             f"was not compared; the file holds {n} reference value{'s' if n > 1 else ''}",
                             r.exit == 0 and lines == silent))
    name = "12-multicomponent-trials.json"
    in_file = spec(name)["multicomponent_conformity"]["global_trials"]
    asked = 1000
    r = prog.json(path(name), "--trials", str(asked))
    if r.exit != 0:
        returns, wrong = failed(r), False
    else:
        used = r.data["multicomponent_conformity"]["global"]["trials"]
        wrong = used != asked
        returns = f"exit status 0; trials = {used}"
    it.cases.append(Case("12.4", f"two components, `global_trials` {in_file} in the file, `--trials {asked}` on the "
                         "command line", path(name),
                         [command("run", path(name), "--trials", str(asked), "--format", "json")], returns,
                         f"trials = {asked}", wrong))
    return it


# ---------------------------------------------------------------------------------------------------------------
# Note: one reference value of the library
# ---------------------------------------------------------------------------------------------------------------
NOTE_TITLE = "## Note. One Monte Carlo reference value of the library and other seeds"
SEED_BLOCKS = ((4001, 4020), (54001, 54020), (91001, 91020))
NUMPY_TRIALS = 40_000_000


def item_13(prog):
    it = Item(
        "13", TITLES["13"],
        "Four values of a project file that are outside the range of what they stand for reach a routine that does "
        "not accept them, and the program stops with a panic (exit status 101 and a message of the Rust runtime) "
        "instead of an error that names the field: degrees of freedom of zero or below for the coverage factor of a "
        "top-down evaluation (`coverage_dof`) and for the significance test of its recovery (`dof`), a confidence "
        "of that test outside (0, 1), and zero significant digits for the validation of the GUM result "
        "(`validation_ndig`). A recovery block with one test without repeated results has no degrees of freedom "
        "for the significance test (Σ(nᵢ − 1) = 0 and N − 1 = 0) and stops in the same way, although every value of "
        "the file is in range.",
        "Top-down projects with `coverage_probability` and `coverage_dof`, or with a `recovery` block; projects "
        "with one or several output quantities that state `validation_ndig`. No result is returned, so no wrong "
        "number is reported.",
        "State values in range; for a single recovery test without repeated results state `dof` of the recovery "
        "block.",
        "None is needed for the four values out of range: the correct outcome is an error that names the field. "
        "Control: the coverage factor for 19 degrees of freedom, t₀.₉₇₅(19) from SciPy, checked with mpmath.")
    name = "13-topdown-coverage-dof-19.json"
    r = prog.json(path(name))
    k_ref = t_quantile(float(spec(name)["topdown"]["coverage_dof"]))
    if r.exit != 0:
        returns, ok = failed(r), False
    else:
        k = num(r.data["topdown"]["coverage_factor"])
        returns, ok = f"exit status 0; k = {fmt(k)}", agrees(k, k_ref)
    it.cases.append(control("13.1", "top-down evaluation with `coverage_probability` 0.95 and `coverage_dof` 19",
                            path(name), [command("run", path(name), "--format", "json")], returns,
                            f"k = {fmt(k_ref)}", ok))
    rows = (("13.2", "13-topdown-coverage-dof-0.json", "the same with `coverage_dof` 0",
             "an error that names `coverage_dof`"),
            ("13.3", "13-recovery-one-test.json", "the same without `coverage_dof`, with one recovery test given by "
             "its recovery and standard uncertainty", "an error that says that the test has no degrees of freedom"),
            ("13.4", "13-recovery-confidence-1.json", "two recovery tests, `confidence` 1 for the significance test",
             "an error that names `confidence`"),
            ("13.5", "13-validation-ndig-0.json", "Y = X1 + X2 with the Monte Carlo method and `validation_ndig` 0",
             "an error that names `validation_ndig`"))
    for label, name, what, correct in rows:
        r = prog.json(path(name))
        returns = "exit status 0: a result is returned" if r.exit == 0 else failed(r)
        it.cases.append(Case(label, what, path(name), [command("run", path(name), "--format", "json")], returns,
                             correct, r.crashed or r.exit == 0))
    return it


def posterior_reference(c):
    """Conformance probability of the first result from the posterior of prior × normal likelihood (no program
    code): the normal posterior in closed form for a normal prior, Gauss–Legendre quadrature for a gamma prior."""
    pr, y, u = c["process"], mp.mpf(str(c["results"][0]["value"])), mp.mpf(str(c["u"]))
    tl = None if c.get("lower") is None else mp.mpf(str(c["lower"]))
    tu = None if c.get("upper") is None else mp.mpf(str(c["upper"]))
    if pr["distribution"] == "normal":
        m0, s0 = mp.mpf(str(pr["mean"])), mp.mpf(str(pr["sd"]))
        var = 1 / (1 / s0**2 + 1 / u**2)
        mean, sd = var * (m0 / s0**2 + y / u**2), mp.sqrt(var)
        below = lambda t: mp.erfc(-(t - mean) / sd / mp.sqrt(2)) / 2  # noqa: E731
        return (below(tu) if tu is not None else 1) - (below(tl) if tl is not None else 0)
    if pr["distribution"] != "gamma":
        raise ValueError(pr["distribution"])
    m0, s0 = mp.mpf(str(pr["mean"])), mp.mpf(str(pr["sd"]))
    shape, rate = (m0 / s0) ** 2, m0 / s0**2
    log_post = lambda x: (shape - 1) * mp.log(x) - rate * x - ((x - y) / u) ** 2 / 2  # noqa: E731
    lo, hi = max(y - 40 * u, mp.mpf(0)), y + 40 * u
    top = max(log_post(lo + (hi - lo) * i / 3200) for i in range(1, 3200))  # scaled: quad stops at an absolute error
    post = lambda x: mp.exp(log_post(x) - top) if x > 0 else mp.mpf(0)  # noqa: E731

    def integral(a, b):
        if not a < b:
            return mp.mpf(0)
        return mp.quad(post, sorted({a, b} | {y + k * u / 2 for k in range(-79, 80) if a < y + k * u / 2 < b}))

    return integral(max(lo, tl) if tl is not None else lo, min(hi, tu) if tu is not None else hi) / integral(lo, hi)


def item_14(prog):
    it = Item(
        "14", TITLES["14"],
        "With `posterior: true` the conformance probability of a measured value is the ratio of two integrals of "
        "the process distribution (the prior) times the normal likelihood of the measured value. The integrals "
        "are evaluated with an absolute tolerance, over a range that is cut where the bulk of the prior ends (12 "
        "standard deviations of a normal prior, 12 of ln η of a lognormal prior, 40 of a gamma prior). When the "
        "measured value lies far from the process distribution both integrals are very small numbers and their "
        "ratio loses digits: from about 7 standard deviations of the predictive distribution of the measured value "
        "the probability is wrong in the third significant digit. When the posterior reaches the end of the range "
        "the part of it outside is left out, and the probability returned is that of the part inside.",
        "Conformity projects with a process distribution, `posterior: true` and a measured value that the process "
        "distribution makes practically impossible (at 7 standard deviations of the predictive distribution the "
        "probability of a value that far is below 10⁻¹¹). Such a value puts the process distribution or the "
        "measurement in doubt before it says anything about the item; the program gives no message about it. "
        "For measured values within 6 standard deviations the probability agrees with the reference to 10⁻⁹ or "
        "better (control 14.1; tests of `core/tests/posterior_conformance.rs`).",
        "None in the program. For a normal prior the posterior is normal, with mean and variance by precision "
        "weighting, and the probability can be computed by hand.",
        "Normal prior: the closed form of the normal posterior. Gamma prior: Gauss–Legendre quadrature of prior "
        "times likelihood with mpmath at 30 digits, the integrand divided by its largest value on a grid.")
    rows = (("14.1", "14-posterior-normal-5sd.json", "control",
             "prior N(1, 0.1), u = 0.1, upper limit 1.3, measured value 1.71 (5.0 predictive standard deviations "
             "from the process mean)"),
            ("14.2", "14-posterior-normal-8sd.json", "case",
             "prior N(1, 0.02), u = 0.1, upper limit 1.02, measured value 1.82 (8.0 predictive standard deviations)"),
            ("14.3", "14-posterior-two-sided.json", "case",
             "prior N(10, 0.05), u = 0.2, tolerance interval [9.95, 10.05], measured value 11.8 (8.7 predictive "
             "standard deviations)"),
            ("14.4", "14-posterior-gamma-41sd.json", "case",
             "gamma prior with mean 1 and s.d. 0.5, u = 0.05, upper limit 21.48, measured value 21.5 (41 standard "
             "deviations of the prior above its mean)"))
    for label, name, kind, what in rows:
        r = prog.json(path(name))
        ref = float(posterior_reference(spec(name)["conformity"]))
        correct = f"conformance probability {fmt(ref, 9)}"
        cmds = [command("run", path(name), "--format", "json")]
        if r.exit != 0:
            returns, wrong = failed(r), r.crashed
        else:
            pc = num(r.data["conformity"]["results"][0]["conformance_probability"])
            returns = (f"exit status 0; conformance probability {fmt(pc, 9)}, relative difference from the reference "
                       f"{abs(pc - ref) / ref:.1e}; {warn_text(warnings_in(r.data))}")
            wrong = not agrees(pc, ref)
        if kind == "control":
            it.cases.append(control(label, what, path(name), cmds, returns, correct, r.exit == 0 and not wrong))
        else:
            remark = "" if r.exit == 0 else "The program refuses the input with an error by name instead of a number."
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, wrong, remark=remark))
    return it


def e21_numpy(trials=NUMPY_TRIALS, seed=20261220):
    """Total global consumer's risk of the library project by NumPy: c ~ N(m, R∘ssᵀ), c_m = c + u_rel·|c|·e with
    e ~ N(0, R); accepted if every c_m lies in the tolerance interval, conforming if every c does."""
    s = json.loads((ROOT / E21).read_text(encoding="utf-8"))["multicomponent_conformity"]
    mean = np.array([c["prior_mean"] for c in s["components"]])
    sd = np.array([c["prior_sd"] for c in s["components"]])
    lo = np.array([c["lower"] for c in s["components"]])
    hi = np.array([c["upper"] for c in s["components"]])
    R = np.array(s["correlation"], dtype=float)
    lc, lr = np.linalg.cholesky(R * np.outer(sd, sd)), np.linalg.cholesky(R)
    rng = np.random.default_rng(seed)
    block, hits = 1_000_000, 0
    for _ in range(trials // block):
        c = mean + rng.standard_normal((block, len(mean))) @ lc.T
        cm = c + (rng.standard_normal((block, len(mean))) @ lr.T) * s["u_relative"] * np.abs(c)
        conforming = np.all((c >= lo) & (c <= hi), axis=1)
        accepted = np.all((cm >= lo) & (cm <= hi), axis=1)
        hits += int(np.sum(accepted & ~conforming))
    p = hits / trials
    return p, math.sqrt(p * (1 - p) / trials), s["global_trials"], s["seed"]


def note_e21(prog, quick, trials_fixed):
    """The reference value of one library project against other seeds.  Returns the lines of the note and whether
    the comparison fails for the seed 54004.  The tolerance is that of the library as it is; where the project
    stated a smaller one before the rule for the seed-dependent values was applied to it
    (mc-documented-tolerances.tsv), the note gives the figures for that tolerance as well."""
    seed = 54004
    exp = json.loads((ROOT / E21).read_text(encoding="utf-8"))["expected"]["multicomponent_conformity"]
    ref, tol = exp["global_consumer_risk"]["value"], exp["global_consumer_risk"]["tolerance"]
    p, se, trials, own_seed = e21_numpy()
    se_run = math.sqrt(p * (1 - p) / trials)
    end = ref + tol if p > ref else ref - tol
    before = None
    listed = ROOT / "tools" / "research" / "mc-documented-tolerances.tsv"
    for line in listed.read_text(encoding="utf-8").splitlines():
        cells = line.split("\t")
        if cells[:2] == [Path(E21).stem, "multicomponent_conformity.global_consumer_risk"]:
            before = float(cells[2])

    def outside(q, t=None):
        t = tol if t is None else t
        s_q = math.sqrt(q * (1 - q) / trials)
        return float(stats.norm.sf((ref + t - q) / s_q) + stats.norm.cdf((ref - t - q) / s_q))

    lines = [NOTE_TITLE, ""]
    lines.append(
        "This is a statement about a reference value of the library, not about the program. The project "
        f"`{E21}` (EMUE compendium, Example E2.1) compares the total global consumer's risk, a Monte Carlo result of "
        f"{count(trials)} trials, with the value {val(ref)} of the document, within ± {val(tol)}. An "
        "independent Monte "
        f"Carlo run with NumPy ({NUMPY_TRIALS // 1_000_000} × 10⁶ trials, fixed seed) gives {p:.6f} with a standard "
        f"error of {se:.6f}, {'above' if p > ref else 'below'} the middle of that interval. One run of the program "
        f"has a standard error of {se_run:.6f}, so that the {'upper' if p > ref else 'lower'} end of the interval, "
        f"{val(end)}, is {abs(end - p) / se_run:.1f} "
        "standard errors away: a run with another seed falls outside the interval with a probability of "
        f"{100 * outside(p):.1f} % ({100 * outside(p - 2 * se):.1f} % to {100 * outside(p + 2 * se):.1f} % when the "
        "NumPy value is moved by two of its standard errors).")
    lines.append("")
    if before is not None and before < tol:
        end_b = ref + before if p > ref else ref - before
        lines.append(
            f"The tolerance ± {val(tol)} is that of the rule for the values whose result depends on the seed, which "
            "was applied to this value with research log D157 (`tools/research/mc_tolerances.py`). Before, the "
            f"project stated ± {val(before)}: the end of that interval, {val(end_b)}, is "
            f"{abs(end_b - p) / se_run:.1f} standard errors away, a run with another seed fell outside it with a "
            f"probability of {100 * outside(p, before):.1f} %, and the seed {seed} did (the record of release "
            "0.1.5). The runs below are compared with the tolerance of the library as it is.")
        lines.append("")

    def one(s):
        r = prog.json(E21, "--seed", str(s))
        if r.exit != 0:
            return s, None, None, r
        check = [c for c in r.data["checks"] if c["what"].endswith("global_consumer_risk")][0]
        return s, float(check["computed"]), bool(check["passed"]), r

    def bullet(s, value, passed, r):
        lines.append(f"- Command: `{command('run', E21, '--seed', str(s), '--format', 'json')}`")
        if value is None:
            lines.append(f"- The program returns: {failed(r)}")
        else:
            lines.append(f"- The program returns: total global consumer's risk {value:.7f}; the comparison with "
                         f"{val(ref)} ± {val(tol)} " + ("passes" if passed else "fails"))

    own = one(own_seed)
    lines.append(f"With the seed of the project file ({own_seed}):")
    lines.append("")
    bullet(*own)
    lines.append("")
    lines.append(f"With the seed {seed}:")
    lines.append("")
    if quick:
        runs = {seed: one(seed)}
    else:
        seeds = [s for a, b in SEED_BLOCKS for s in range(a, b + 1)]
        with ThreadPoolExecutor(min(4, os.cpu_count() or 1)) as pool:
            runs = {x[0]: x for x in pool.map(one, seeds)}
    bullet(*runs[seed])
    reproduced = runs[seed][2] is False
    if reproduced:
        lines.append("- Status: reproduced")
    elif before is not None and before < tol:
        lines.append(f"- Status: the comparison passes with the tolerance of the library as it is (± {val(tol)})")
    else:
        lines.append("- Status: not reproduced in this build")
    lines.append("")
    blocks = ", ".join(f"{a}–{b}" for a, b in SEED_BLOCKS)
    if quick:
        lines.append(f"The count over the {sum(b - a + 1 for a, b in SEED_BLOCKS)} seeds {blocks} was not made in "
                     "this run (`--quick`).")
    else:
        values = [x[1] for x in runs.values() if x[1] is not None]
        out = sorted((s, v) for s, v, passed, _ in runs.values() if passed is False)
        if values:
            lines.append(
                f"Over the {len(runs)} seeds {blocks} ({len(values)} runs returned a value): mean "
                f"{np.mean(values):.6f}, smallest {min(values):.7f}, largest {max(values):.7f}; {len(out)} outside "
                "the interval" + (": " + ", ".join(f"seed {s} ({v:.7f})" for s, v in out) if out else "") + ".")
        else:
            lines.append(f"Over the {len(runs)} seeds {blocks} no run returned a value.")
    lines.append("")
    if trials_fixed:
        lines.append("The number of trials of this project type cannot be raised from the command line (row 12.4), "
                     "so the comparison cannot be made sharper there; the tolerance of the reference value or the "
                     "number of trials in the file would have to change.")
        lines.append("")
    return lines, reproduced


# ---------------------------------------------------------------------------------------------------------------
# Found after the release: A1 to A11
# ---------------------------------------------------------------------------------------------------------------
AFTER_TITLE = "## Found after the release"
AFTER_DATE = "21 and 22 December 2026"
AFTER_RELEASE = "0.1.6"
TITLES["A1"] = "Models whose first- and second-order terms are all zero at the estimates"
TITLES["A2"] = "Global risks for tolerance limits far from zero"
TITLES["A3"] = "Contributions that cancel through a correlation coefficient of ±1"
TITLES["A4"] = "The reported result of an evaluation that the Monte Carlo method does not validate"
TITLES["A5"] = "Several output quantities: no warnings of the law of propagation"
TITLES["A6"] = "Coverage factor for a very large number of effective degrees of freedom"
TITLES["A7"] = "Verdict of the validation when the trials do not establish the Monte Carlo endpoints"
TITLES["A8"] = ("Numerical tolerance of the validation formed from a Monte Carlo standard deviation that does not "
                "measure the output quantity")
TITLES["A9"] = "Model values rounded by an amount comparable to the standard uncertainty"
TITLES["A10"] = "Models that have no finite value within one standard uncertainty of the estimates"
TITLES["A11"] = "Correlation matrices that a joint distribution has, refused for a coefficient next to ±1"


def normal_moment(k, mu, sd):
    """E X^k for X normal with mean mu and standard deviation sd, in rational arithmetic."""
    mu, sd = Fraction(mu), Fraction(sd)
    m = [Fraction(1), mu]
    for j in range(2, k + 1):
        m.append(mu * m[j - 1] + (j - 1) * sd * sd * m[j - 2])
    return m[k]


def monomial_variance(powers):
    """Variance of a product of powers of independent normal quantities [(power, mean, s.d.), …]."""
    e1 = e2 = Fraction(1)
    for a, mu, sd in powers:
        e1 *= normal_moment(a, mu, sd)
        e2 *= normal_moment(2 * a, mu, sd)
    return e2 - e1 * e1


def item_a1(prog):
    it = Item(
        "A1", TITLES["A1"],
        "When every first- and second-order partial derivative of the model is zero at the estimates, the law of "
        "propagation, also with the higher-order terms (`higher_order: true`), returns a standard uncertainty of "
        "zero, or only the contribution of the other inputs, with exit status 0 and without a warning. The "
        "higher-order terms of the program are those of GUM 5.1.2, note: second derivatives and the third "
        "derivatives that come with them; they are exact for a model of degree two in normal inputs, not for a "
        "model of higher degree. The warning `zero_sensitivity` is given only when the higher-order terms are not "
        "zero (control A1.5).",
        "Models of degree three or more in which every input appears at a power whose derivatives vanish at its "
        "estimate, for example Y = X1² X2 or X1² X2² at x1 = x2 = 0; near such a point (row A1.4) the result is "
        "too small as well. No project of the library has such a model.",
        "Run the Monte Carlo method as well: its standard uncertainty is right, and the validation of the GUM "
        "result (JCGM 101, clause 8) then fails and says so (row A1.6).",
        "Exact variances of products of powers of independent normal quantities from their raw moments, "
        "E Xᵏ = μ E Xᵏ⁻¹ + (k − 1) σ² E Xᵏ⁻², in rational arithmetic: Var(X1² X2) = E X1⁴ E X2² = μ1⁴ + 6μ1²σ1² + "
        "3σ1⁴ for x2 = 0 and σ2 = 1, and Var(X1² X2²) = 9 − 1 = 8 for standard normal inputs.")

    def row(label, name, what, terms, kind="case"):
        var = sum(monomial_variance(t) * Fraction(c) ** 2 for c, t in terms)
        u_ref = exact_sqrt(var)
        r = prog.json(path(name))
        correct = f"u = {fmt(u_ref)}"
        if r.exit != 0:
            returns, wrong = failed(r), r.crashed
            ok = False
        else:
            g = r.data["gum"]
            u = num(g["standard_uncertainty"])
            w = warnings_in(r.data["gum"])
            returns = (f"exit status 0; y = {fmt(num(g['estimate']))}; u = {fmt(u)}; {warn_text(w)}")
            wrong = not agrees(u, u_ref) and not w
            ok = agrees(u, u_ref)
        if kind == "case":
            it.cases.append(Case(label, what, path(name), [command("run", path(name), "--format", "json")], returns,
                                 correct, wrong))
        else:
            it.cases.append(control(label, what, path(name), [command("run", path(name), "--format", "json")],
                                    returns, correct, ok))

    std = (0, 1)
    row("A1.1", "A1-x1sq-x2.json", "Y = X1² X2, X1 and X2 normal with mean 0 and s.d. 1, higher-order terms",
        [(1, [(2, *std), (1, *std)])])
    row("A1.2", "A1-x1sq-x2sq.json", "Y = X1² X2², as A1.1", [(1, [(2, *std), (2, *std)])])
    row("A1.3", "A1-x1sq-x2-plus-x3.json", "Y = X1² X2 + 0.1 X3, all normal with mean 0 and s.d. 1, first order",
        [(1, [(2, *std), (1, *std)]), (Fraction(1, 10), [(1, *std)])])
    row("A1.4", "A1-x1sq-x2-at-0.05.json", "Y = X1² X2 with x1 = 0.05, higher-order terms",
        [(1, [(2, Fraction(1, 20), 1), (1, *std)])])
    row("A1.5", "A1-x1-x2.json", "Y = X1 X2 at x1 = x2 = 0, higher-order terms: the second-order terms are exact",
        [(1, [(1, *std), (1, *std)])], kind="control")

    name = "A1-x1sq-x2-mcm.json"
    u_ref = exact_sqrt(monomial_variance([(2, *std), (1, *std)]))
    r = prog.json(path(name))
    if r.exit != 0:
        returns, ok = failed(r), False
    else:
        m, v = r.data["mcm"], r.data.get("validation") or {}
        um = num(m["standard_uncertainty"])
        ok = abs(um / u_ref - 1) <= 0.01 and v.get("validated") is False
        returns = (f"law of propagation u = {fmt(num(r.data['gum']['standard_uncertainty']))}; Monte Carlo u = "
                   f"{fmt(um)}; validation of the GUM result: "
                   + ("passed" if v.get("validated") else "failed" if v.get("validated") is False else "not made"))
    it.cases.append(Case("A1.6", f"A1.1 with the Monte Carlo method ({count(trials_of(name))} trials, fixed seed)",
                         path(name), [command("run", path(name), "--format", "json")], returns,
                         f"Monte Carlo u within 1 % of {fmt(u_ref)}; the validation fails", None, "workaround", ok))
    return it


def item_a2(prog):
    u, sd = 0.1, 1.0
    ref = math.atan(u / sd) / (2 * math.pi)
    # the same probability as an integral, with mpmath: R_C = ∫_0^∞ φ(x) Φ(−x/u) dx (limit and mean at zero)
    ref_mp = float(mp.quad(lambda x: mp.npdf(x) * mp.ncdf(-x / mp.mpf(u)), [0, 1, 10, mp.inf]))
    if abs(ref - ref_mp) > 1e-12 * ref:
        raise SystemExit("reference A2: the closed form and the integral disagree")
    it = Item(
        "A2", TITLES["A2"],
        "The global risks of a conformity project are evaluated by quadrature in the variable of the measured "
        "quantity. When the tolerance limit and the process distribution lie far from zero compared with the "
        "measurement uncertainty, the points of the quadrature lose digits in double precision: the global "
        "consumer's and producer's risks lose accuracy, at first slightly, then, beyond about 10¹⁴ times the "
        "measurement uncertainty, by per cent, with exit status 0 and without a warning. In between, the program "
        "stops with an error that names the cause (row A2.1). A build in which this item is not present evaluates "
        "a normal process distribution about its mean and refuses, with an error by name, a limit or a mean that "
        "lies more than about 7 × 10¹⁰ measurement uncertainties from zero: there the distance between "
        "neighbouring floating-point numbers exceeds 1/65536 of the measurement uncertainty, and a number of the "
        "project file is rounded, when it is read, by an amount that nothing shows. Rows A2.5 and A2.6 lie "
        "beyond that distance and below the one at which the risks lose accuracy; the controls A2.7 and A2.8 lie "
        "below both. The search for the guard band of a required consumer's risk (item 2) fails much nearer to "
        "zero: the acceptance limit T − w is formed from the limit as it is given and moves in steps of the "
        "distance between neighbouring floating-point numbers at T, the risk at the limit that the search returns "
        "then misses the requirement by more than the 10⁻⁸ that the program asks for, and the program stops with "
        "an error although the problem has a solution (row A2.9, at 10¹⁰ u). A build in which this is not present "
        "searches about the mean of the process distribution as well, and finds the guard band of the same "
        "problem about zero (row A2.10). The acceptance limits that it prints are the floating-point numbers "
        "nearest to T ∓ w, and the risk that it prints is the risk at these limits.",
        "Projects in which the tolerance limits and the process distribution are given in a unit in which they "
        "are about 10¹⁴ times the measurement uncertainty or more (a wrong number), or about 7 × 10¹⁰ times or "
        "more (an error by name in a build that refuses them). The rows have u = 0.1, a normal process "
        "distribution with s.d. 1, and an upper limit equal to the process mean b; the risks do not depend on b.",
        "Give the limits and the process distribution relative to a reference value near them, for example as "
        "deviations from a nominal value (row A2.4).",
        f"With the limit at the process mean, R_C = R_P = arctan(u/s)/(2π) = {fmt(ref, 12)} for every b "
        "(closed form, and the integral ∫₀^∞ φ(x) Φ(−x/u) dx with mpmath; they agree within 10⁻¹²). For rows A2.9 "
        "and A2.10: the guard band w at which the consumer's risk of the acceptance interval [T_L + w, T_U − w] "
        "equals the requirement, with the risk as an integral in mpmath (30 digits) and the root by brentq, on the "
        "numbers of the file less b in rational arithmetic. Row A2.9 counts as present when the program does not "
        "return this guard band, be it another number or an error.")

    def row(label, name, what, kind="case"):
        r = prog.json(path(name))
        correct = f"R_C = R_P = {fmt(ref, 9)}"
        remark = ""
        if r.exit != 0:
            returns, wrong, ok = failed(r), r.crashed, False
            remark = "The program refuses the input with an error by name instead of a number."
        else:
            g = r.data["conformity"]["global"]
            rc, rp = num(g["consumer_risk"]), num(g["producer_risk"])
            w = warnings_in(r.data["conformity"])
            returns = (f"exit status 0; R_C = {fmt(rc, 9)}; R_P = {fmt(rp, 9)} ({100 * (rc / ref - 1):+.2g} % of "
                       f"the reference); {warn_text(w)}")
            ok = agrees(rc, ref) and agrees(rp, ref)
            wrong = not ok and not w
        cmds = [command("run", path(name), "--format", "json")]
        if kind == "case":
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, wrong, remark=remark))
        else:
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, None, kind, ok))

    row("A2.1", "A2-limit-1e13.json", "b = 10¹³, that is 10¹⁴ u")
    row("A2.2", "A2-limit-1e14.json", "b = 10¹⁴")
    row("A2.3", "A2-limit-1e15.json", "b = 10¹⁵")
    row("A2.4", "A2-limit-0.json", "b = 0: the same project relative to b", kind="workaround")
    row("A2.5", "A2-limit-1e11.json", "b = 10¹¹, that is 10¹² u")
    row("A2.6", "A2-limit-1e12.json", "b = 10¹²")
    row("A2.7", "A2-limit-1e9.json", "b = 10⁹, that is 10¹⁰ u", kind="control")
    row("A2.8", "A2-limit-6e9.json", "b = 6 × 10⁹, that is 6 × 10¹⁰ u", kind="control")

    def guard_band(name, b):
        """The guard band of the file's problem, with its numbers less b."""
        c = spec(name)["conformity"]
        lo, hi, m = (float(Fraction(x) - b) for x in (c["lower"], c["upper"], c["process"]["mean"]))
        s_, um, target = mp.mpf(c["process"]["sd"]), mp.mpf(c["u"]), c["target_consumer_risk"]

        def rc(w):
            al, au = lo + w, hi - w
            f = lambda x: mp.npdf(x, m, s_) * (mp.ncdf((au - x) / um) - mp.ncdf((al - x) / um))  # noqa: E731
            return float(mp.quad(f, [hi, hi + 2 * um, hi + 10 * um, hi + 40 * um])
                         + mp.quad(f, [lo - 40 * um, lo - 10 * um, lo - 2 * um, lo]))

        w = optimize.brentq(lambda w: rc(w) - target, 0.0, 10 * float(um), xtol=1e-15, rtol=1e-15, maxiter=300)
        if abs(rc(w) - target) > 1e-9 * target:
            raise SystemExit(f"reference A2: R_C at the root is {rc(w)!r}, not {target!r}")
        return w, target

    def target_row(label, name, b, what, kind="case"):
        w_ref, target = guard_band(name, b)
        r = prog.json(path(name))
        cmds = [command("run", path(name), "--format", "json")]
        correct = f"guard band w = {fmt(w_ref, 10)}, at which R_C = {fmt(target)}"
        if r.exit != 0:
            returns, ok = failed(r), False
        else:
            c = r.data["conformity"]
            w, rc = num(c["guard_band"]), num(c["global"]["consumer_risk"])
            a = c["acceptance"]
            ok = agrees(w, w_ref, rel=1e-8)
            returns = (f"exit status 0; guard band w = {fmt(w, 10)}; acceptance limits {a['lower']!r} and "
                       f"{a['upper']!r}, at which R_C = {fmt(rc, 10)}; {warn_text(warnings_in(c))}")
        if kind == "case":
            remark = ("" if r.exit == 0 else "The program stops with an error that states what the search found; "
                      "the problem has the solution of the same problem about zero.")
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, not ok, remark=remark))
        else:
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, None, kind, ok))

    target_row("A2.9", "A2-target-1e9.json", Fraction(10 ** 9),
               "guard band for R_C = 0.001; limits b − 2 and b + 2, process mean b + 0.5, b = 10⁹, that is 10¹⁰ u")
    target_row("A2.10", "A2-target-0.json", Fraction(0), "the project of row A2.9 relative to b", kind="workaround")
    return it


def contributions(name, coefficients):
    """c_i·s_i as rational numbers, from the numbers of the file as the program reads them (doubles)."""
    m = spec(name)
    inputs = (m.get("model") or m["multivariate"])["inputs"]
    return [Fraction(c) * Fraction(q["distribution"]["sd"]) for c, q in zip(coefficients, inputs)]


def item_a3(prog):
    eps = float(np.finfo(float).eps)
    it = Item(
        "A3", TITLES["A3"],
        "With r(X1, X2) = ±1 and sensitivity coefficients for which the two contributions cancel, the combined "
        "variance (c1 u1 ∓ c2 u2)² was formed as the sum c1²u1² + c2²u2² ∓ 2 c1 u1 c2 u2 of rounded products. "
        "(a) When the two contributions are not the same floating-point number (7 × 0.1 and 0.7), the rounding of "
        "the products is of the size of a third, small contribution: it is lost or replaced by rounding error, "
        "without a warning (row 7.3 has the case in which the two are the same number). (b) The sum can come out "
        "negative by a few units in the last place; the program then stops with the error that the combined "
        "variance is negative and refuses a valid input. In a search over 400 models of this kind with random "
        "numbers this happened for 19. (c) The covariance matrix of several output quantities (JCGM 102) is "
        "formed by matrix products in the same way: its diagonal can carry the rounding error instead of the small "
        "contribution, and the matrix is not exactly symmetric.",
        "Models with a correlation coefficient of exactly ±1 between inputs whose contributions cancel "
        "(differences of fully correlated quantities).",
        "State the model in the quantity that does not cancel (the difference itself as one input), or run the "
        "Monte Carlo method, whose standard uncertainty is right; the validation of the GUM result then fails.",
        "The contributions c_i s_i in rational arithmetic on the numbers of the file as double-precision numbers: "
        "u² = (c1 s1 − c2 s2)² + s3². A standard uncertainty that should be zero is taken as right when it is below "
        f"4ε = {fmt(4 * eps, 2)} of one of the contributions that cancel.")

    name = "A3-rounded-contributions.json"
    a = contributions(name, (7, -1, 1))
    u_ref = exact_sqrt((a[0] + a[1]) ** 2 + a[2] ** 2)
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), True
    else:
        g = r.data["gum"]
        u, w = num(g["standard_uncertainty"]), g["warnings"]
        wrong = not agrees(u, u_ref) and not w
        returns = f"exit status 0; u = {fmt(u)}; {warn_text(w)}"
    it.cases.append(Case("A3.1", "Y = 7 X1 − X2 + X3, s.d. 0.1, 0.7 and 10⁻⁹, r(X1, X2) = 1", path(name), cmd, returns,
                         f"u = {fmt(u_ref)}", wrong))

    name = "A3-full-correlation-valid.json"
    m = spec(name)["model"]
    c = [float(x) for x in re.findall(r"\d+\.\d+", m["output"]["expression"])]
    a = contributions(name, (c[0], -c[1]))
    u_ref = float(abs(a[0] + a[1]))
    bound = 4 * eps * float(a[0])
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), True
    else:
        g = r.data["gum"]
        u, w = num(g["standard_uncertainty"]), g["warnings"]
        wrong = not (0 <= u <= bound)
        returns = f"exit status 0; u = {fmt(u)}; {warn_text(w)}"
    it.cases.append(Case("A3.2", f"Y = {c[0]!r} X1 − {c[1]!r} X2, s.d. "
                         + " and ".join(repr(q["distribution"]["sd"]) for q in m["inputs"])
                         + ", r = 1: c1 s1 = c2 s2 within rounding", path(name), cmd, returns,
                         f"a result, not an error: u = {fmt(u_ref)} in exact arithmetic on these numbers, zero within "
                         f"their rounding (below {fmt(bound, 2)})", wrong))

    name = "A3-several-outputs.json"
    a = contributions(name, (7, -1, 1))
    u_ref = exact_sqrt((a[0] + a[1]) ** 2 + a[2] ** 2)
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, wrong = failed(r), True
    else:
        g = r.data["multivariate"]["gum"]
        u = num(g["standard_uncertainties"][0])
        cov = g["covariance"]
        wrong = not agrees(u, u_ref)
        returns = (f"exit status 0; u(Y1) = {fmt(u)}; covariance matrix "
                   + ("symmetric" if num(cov[0][1]) == num(cov[1][0]) else
                      f"not symmetric ({fmt(num(cov[0][1]), 3)} and {fmt(num(cov[1][0]), 3)})"))
    it.cases.append(Case("A3.3", "the inputs of A3.1 with two output quantities, Y1 = 7 X1 − X2 + X3 and "
                         "Y2 = X1 + X2", path(name), cmd, returns, f"u(Y1) = {fmt(u_ref)}", wrong))
    return it


def item_a4(prog):
    name = "A4-not-validated.json"
    m = spec(name)
    d = {q["name"]: q["distribution"] for q in m["model"]["inputs"]}
    trials = 1_000_000
    rng = np.random.default_rng(20261221)
    y = (rng.normal(d["a"]["mean"], d["a"]["sd"], trials) * rng.normal(d["b"]["mean"], d["b"]["sd"], trials)
         / rng.triangular(d["c"]["lower"], 0.5 * (d["c"]["lower"] + d["c"]["upper"]), d["c"]["upper"], trials))
    lo, hi = (float(v) for v in np.quantile(y, [0.025, 0.975]))
    u_mc = float(y.std(ddof=1))
    y0 = d["a"]["mean"] * d["b"]["mean"] / (0.5 * (d["c"]["lower"] + d["c"]["upper"]))
    sd_c = (d["c"]["upper"] - d["c"]["lower"]) / (2 * math.sqrt(6))
    u_gum = y0 * math.sqrt((d["a"]["sd"] / d["a"]["mean"]) ** 2 + (d["b"]["sd"] / d["b"]["mean"]) ** 2
                           + (sd_c / (0.5 * (d["c"]["lower"] + d["c"]["upper"]))) ** 2)
    it = Item(
        "A4", TITLES["A4"],
        "When the Monte Carlo method does not validate the result of the GUM uncertainty framework (JCGM 101:2008, "
        "clause 8), the report says so in its section on the validation, and the JSON output in the field "
        "`validation.validated`. The statement of the reported result, which is what a certificate takes over, "
        "gives y ± U of the GUM uncertainty framework without a word about it, and the list `gum.warnings` of the "
        "JSON output has no entry.",
        "Every project that runs both methods and whose GUM result is not validated; in the library these are the "
        "projects that show this on purpose.",
        "Read the validation section of the report, or the field `validation.validated`, before the statement is "
        "used (row A4.2).",
        f"The law of propagation in closed form for Y = a b / c: y = {fmt(y0, 4)}, u = {fmt(u_gum, 4)}, interval "
        f"[{fmt(y0 - Z95 * u_gum, 4)}, {fmt(y0 + Z95 * u_gum, 4)}]; a NumPy Monte Carlo run of {count(trials)} "
        f"draws with a fixed seed gives u = {fmt(u_mc, 4)} and the 95 % interval [{fmt(lo, 4)}, {fmt(hi, 4)}]. The "
        "endpoints differ by far more than the numerical tolerance 0.5 (two significant digits of u), so that the "
        "result is not validated.")
    if not (abs(lo - (y0 - Z95 * u_gum)) > 0.5 and abs(hi - (y0 + Z95 * u_gum)) > 0.5):
        raise SystemExit("reference A4: the two intervals agree, the input does not show the item")
    js = prog.json(path(name))
    md = prog.call("run", path(name))
    cmds = [command("run", path(name)), command("run", path(name), "--format", "json")]
    if js.exit != 0 or md.exit != 0:
        returns, wrong, ok, shown = failed(js if js.exit else md), False, False, ""
    else:
        v = (js.data.get("validation") or {}).get("validated")
        line = next((ln for ln in md.out.splitlines() if ln.startswith("**Reported result:**")), "")
        says = bool(re.search(r"validat", line))
        coded = "not_validated" in codes(js.data["gum"]["warnings"])
        wrong = v is False and not says and not coded
        ok = v is False
        reported = REPORTED.search(md.out)
        shown = (f"exit status 0; `validation.validated` = {str(v).lower()}; the statement of the reported result "
                 f"gives \"{reported.group(1) if reported else '?'}\" and "
                 + ("says that the Monte Carlo method does not validate it" if says else
                    "does not mention the validation")
                 + "; `gum.warnings` "
                 + ("has the entry `not_validated`" if coded else "has no entry for it"))
        returns = shown
    it.cases.append(Case("A4.1", f"Y = a b / c, a and b normal, c triangular on [{val(d['c']['lower'])}, "
                         f"{val(d['c']['upper'])}]; {count(trials_of(name))} trials, fixed seed", path(name), cmds,
                         returns, "the statement of the reported result says that the result of the GUM uncertainty "
                         "framework is not validated and gives the Monte Carlo result (JCGM 101:2008, 8.1.3)", wrong))
    it.cases.append(Case("A4.2", "the same run: the field `validation.validated` of the JSON output", path(name),
                         cmds[1:], f"`validation.validated` = {str(ok and False).lower() if ok else 'not false'}"
                         if js.exit == 0 else returns, "`validation.validated` = false", None, "workaround", ok))
    return it


def item_a5(prog):
    u_ref = math.sqrt(2.0)
    it = Item(
        "A5", TITLES["A5"],
        "For a model with one output quantity the law of propagation warns when it cannot see the uncertainty: a "
        "sensitivity coefficient of zero at the estimates of a model that is curved there, a dependence that the "
        "derivatives do not show, terms beyond the second order, and contributions that cancel. A model with "
        "several output quantities (JCGM 102:2011) is evaluated by the first-order law of propagation without "
        "these checks: a standard uncertainty of zero for an output such as Y1 = X1² at x1 = 0 is returned without "
        "a warning, for an explicit model (row A5.1) and for an implicit one (row A5.2).",
        "Projects with several output quantities (`multivariate`) that are evaluated without the Monte Carlo "
        "method and whose outputs are not close to linear over the uncertainties of the inputs.",
        "Run the Monte Carlo method (row A5.3): its results do not depend on the linearisation, and the comparison "
        "of JCGM 102:2011, 8.3, then fails, which the report shows (`kapsam run --strict` exits with status 1 "
        "where the program has that option); JCGM 102:2011, 8.1, then advises that the use of the Monte Carlo "
        "results be considered. Or evaluate the output in question as a model with one output quantity, where "
        "the warnings are given.",
        "Y1 = X1² with X1 standard normal has the standard deviation √2.")
    for number, name, what in (
            ("A5.1", "A5-several-outputs.json", "Y1 = X1², Y2 = X1 + X2"),
            ("A5.2", "A5-several-outputs-implicit.json",
             "the same as an implicit model, Y1 − X1² = 0 and Y2 − X1 − X2 = 0")):
        r, cmd = model_run(prog, name)
        if r.exit != 0:
            returns, wrong = failed(r), False
        else:
            g = r.data["multivariate"]["gum"]
            u = num(g["standard_uncertainties"][0])
            w = warnings_in(r.data)
            wrong = not agrees(u, u_ref) and not w
            returns = f"exit status 0; u(Y1) = {fmt(u)}; {warn_text(w)}"
        it.cases.append(Case(number, f"{what}, X1 and X2 normal with mean 0 and s.d. 1; without the Monte Carlo "
                             "method", path(name), cmd, returns,
                             f"u(Y1) = {fmt(u_ref)}, or a warning that the law of propagation gives zero for it",
                             wrong))
    name = "A5-several-outputs-mcm.json"
    r, cmd = model_run(prog, name)
    if r.exit != 0:
        returns, ok = failed(r), False
    else:
        mv = r.data["multivariate"]
        um = num(mv["mcm"]["standard_uncertainties"][0])
        v = (mv.get("validation") or {}).get("moments_validated")
        ok = abs(um / u_ref - 1) <= 0.02 and v is False
        returns = (f"law of propagation u(Y1) = {fmt(num(mv['gum']['standard_uncertainties'][0]))}; Monte Carlo "
                   f"u(Y1) = {fmt(um)}; comparison of the two: "
                   + ("passed" if v else "failed" if v is False else "not made"))
    it.cases.append(Case("A5.3", f"the explicit model with the Monte Carlo method ({count(trials_of(name))} trials, "
                         "fixed seed)", path(name), cmd, returns,
                         f"Monte Carlo u(Y1) within 2 % of {fmt(u_ref)}; the comparison fails", None, "workaround",
                         ok))
    return it


# ---------------------------------------------------------------------------------------------------------------
# Writing the record
# ---------------------------------------------------------------------------------------------------------------
UNREADABLE = (KeyError, IndexError, TypeError, ValueError, AttributeError, ArithmeticError, Warning)


def item_a6(prog):
    it = Item(
        "A6", TITLES["A6"],
        "The coverage factor is the quantile of the t-distribution with the effective degrees of freedom. For a "
        "very large finite number of degrees of freedom the quantile loses accuracy and then fails: from about "
        "ν_eff = 10¹¹ the coverage factor differs from its value in the fifth digit, near 10¹³ in the third, and "
        "from about 10¹⁵ it is another number (1.75 or 2.83 instead of 1.96 at 95 %), with exit status 0 and without "
        "a warning. An infinite number of degrees of freedom, for which the normal quantile is used, is not "
        "concerned.",
        "Models in which u_c(y) comes from inputs without degrees of freedom and the only inputs with finite ν "
        "contribute very little: ν_eff = ν_i (u_c/u_i)⁴ exceeds 10¹¹ when u_c/u_i exceeds about 330 for ν_i = 9, "
        "and 10¹⁵ when it exceeds about 3300 — a Type A evaluation of ten readings whose standard uncertainty is "
        "three thousand times smaller than the combined one. The rows are Y = X1 + X2 with X1 normal, s.d. 1, and "
        "X2 t-distributed with 9 degrees of freedom and the scale given, which the GUM uncertainty framework takes "
        "as its standard uncertainty.",
        "State the coverage factor (`coverage_factor`, row A6.8), or give the negligible input without degrees of "
        "freedom, as a normal distribution with the same standard uncertainty (row A6.7).",
        "ν_eff from the Welch–Satterthwaite formula in rational arithmetic on the numbers of the file; "
        "k = t₀.₉₇₅(ν_eff) from SciPy, checked with the regularized incomplete beta function of mpmath (30 digits).")

    def reference(name):
        variances, dofs = [], []
        for q in spec(name)["model"]["inputs"]:
            d = q["distribution"]
            if d["type"] == "t":  # the GUM uncertainty framework takes the scale as the standard uncertainty
                variances.append(Fraction(d["scale"]) ** 2)
                dofs.append(Fraction(d["dof"]))
            else:
                variances.append(Fraction(d["sd"]) ** 2)
                dofs.append(None)
        u = math.sqrt(float(sum(variances)))
        finite = [(v, n) for v, n in zip(variances, dofs) if n is not None]
        if not finite:
            return u, math.inf, Z95
        nu_ref = float(sum(variances) ** 2 / sum(v * v / n for v, n in finite))
        return u, nu_ref, t_quantile(nu_ref)

    def row(label, name, kind="case"):
        scale = spec(name)["model"]["inputs"][1]["distribution"].get("scale")
        u_ref, nu_ref, k_ref = reference(name)
        r = prog.json(path(name))
        cmds = [command("run", path(name), "--format", "json")]
        what = f"scale {val(scale)}: u_c/u(x₂) = {fmt(u_ref / scale, 3)}, ν_eff = {fmt(nu_ref, 3)}"
        correct = f"k = {fmt(k_ref, 10)}; U = {fmt(k_ref * u_ref, 10)}"
        if r.exit != 0:
            returns, wrong, ok = failed(r), False, False
        else:
            g = r.data["gum"]
            k = num(g["coverage_factor"])
            ok = agrees(k, k_ref) and agrees(num(g["expanded_uncertainty"]), k_ref * u_ref)
            wrong = not ok
            returns = (f"exit status 0; ν_eff = {fmt(num(g['effective_dof']), 3)}; k = {fmt(k, 10)} "
                       f"({100 * (k / k_ref - 1):+.2g} % of the reference); U = "
                       f"{fmt(num(g['expanded_uncertainty']), 10)}; {warn_text(warnings_in(r.data))}")
        if kind == "case":
            it.cases.append(Case(label, what, path(name), cmds, returns, correct, wrong))
        else:
            it.cases.append(control(label, what, path(name), cmds, returns, correct, ok))

    row("A6.1", "A6-large-dof-scale-0.003.json")
    row("A6.2", "A6-large-dof-scale-0.001.json")
    row("A6.3", "A6-large-dof-scale-0.0003.json")
    row("A6.4", "A6-large-dof-scale-0.0001.json")
    row("A6.5", "A6-large-dof-scale-0.03.json", kind="control")
    row("A6.6", "A6-large-dof-scale-0.01.json", kind="control")
    # the workarounds for the inputs of A6.3
    u_ref = reference("A6-large-dof-scale-0.0003.json")[0]
    for label, name, what, k_ref in (
            ("A6.7", "A6-large-dof-normal.json",
             "the inputs of A6.3 with X2 as a normal distribution of the same standard uncertainty", Z95),
            ("A6.8", "A6-large-dof-k2.json", "the inputs of A6.3 with `coverage_factor` 2", 2.0)):
        r = prog.json(path(name))
        if r.exit != 0:
            returns, ok = failed(r), False
        else:
            g = r.data["gum"]
            k, big_u = num(g["coverage_factor"]), num(g["expanded_uncertainty"])
            ok = agrees(k, k_ref) and agrees(big_u, k_ref * u_ref)
            returns = f"exit status 0; k = {fmt(k, 10)}; U = {fmt(big_u, 10)}"
        it.cases.append(Case(label, what, path(name), [command("run", path(name), "--format", "json")], returns,
                             f"k = {fmt(k_ref, 10)}; U = {fmt(k_ref * u_ref, 10)}", None, "workaround", ok))
    return it


def item_a7(prog):
    name, easier = "A7-linear-normal.json", "A7-linear-normal-ndig1.json"
    m = spec(name)
    sds = [q["distribution"]["sd"] for q in m["model"]["inputs"]]
    y, u = sum(q["distribution"]["mean"] for q in m["model"]["inputs"]), math.hypot(*sds)
    trials = trials_of(name)
    seeds = list(range(1, 21))
    # numerical tolerance of JCGM 101:2008, 7.9.2: u = c × 10^l with c an integer of n_dig digits, δ = ½ × 10^l
    exponent = math.floor(math.log10(u)) - 1
    if round(u / 10 ** exponent) >= 100:
        exponent += 1
    delta = 0.5 * 10 ** exponent
    lo_exact, hi_exact = y - Z95 * u, y + Z95 * u
    # standard error of an endpoint of the probabilistically symmetric interval: √(a(1 − a)/M) / density
    s_symmetric = math.sqrt(0.025 * 0.975 / trials) / (float(stats.norm.pdf(Z95)) / u)
    # the rule of 8.1.3 alone, on samples drawn here: the shortest 95 % interval of each sample against the exact one
    rng = np.random.default_rng(20261222)
    samples, errors = 100, []
    width = int(round(0.95 * trials))
    for _ in range(samples):
        x = np.sort(rng.normal(y, u, trials))
        i = int(np.argmin(x[width:] - x[:trials - width]))
        errors.append((abs(float(x[i]) - lo_exact), abs(float(x[i + width]) - hi_exact)))
    s_shortest = math.sqrt(float(np.mean(np.square(errors))))
    beyond = sum(max(d) > delta for d in errors)
    far_beyond = sum(max(d) > delta + 2 * s_shortest for d in errors)
    it = Item(
        "A7", TITLES["A7"],
        "The validation compares the endpoints of the coverage intervals of the two methods with the numerical "
        "tolerance δ (JCGM 101:2008, 8.1.3) and reports the result as validated or not validated "
        "(`validation.validated`), whatever the number of trials. The rule supposes Monte Carlo results that are "
        "themselves established to δ/5 (8.2). With fewer trials the endpoints of the Monte Carlo interval scatter "
        "by more than δ, and a GUM result that is exact is reported as not validated for most seeds: the verdict "
        "is that of the random numbers (JCGM 101, 9.2.3.4, shows such a case).",
        "Projects that run both methods with a fixed number of trials. With the default 10⁶ trials and the "
        "shortest coverage interval the standard error of an endpoint is about 0.012 u(y), while δ for two "
        "significant digits lies between 0.005 u(y) and 0.05 u(y), according to the leading digits of u(y). The "
        "row has a sum of two normal quantities with u(y) = 9.7, for which δ = 0.05 is 0.005 u(y); its output "
        "quantity is normal, so that the result of the GUM uncertainty framework is exact.",
        "Compare to one significant digit (`validation_ndig: 1`, row A7.2), for which δ is ten times larger; or "
        "let the adaptive procedure run until the results are established (`adaptive` with `tolerance_divisor: 5`), "
        "which for this row needs far more than 10⁶ trials.",
        f"The exact 95 % interval is y ± {fmt(Z95, 7)} u = [{fmt(lo_exact, 7)}, {fmt(hi_exact, 7)}], that of the GUM "
        f"uncertainty framework; δ = {fmt(delta)} from u = {fmt(u, 5)}. With {count(trials)} trials the standard "
        f"error of an endpoint of the probabilistically symmetric interval is √(a(1 − a)/M) divided by the density, "
        f"{fmt(s_symmetric, 3)}, so that even there twice the standard error exceeds δ. A NumPy simulation of "
        f"{samples} samples of {count(trials)} normal draws (fixed seed) gives for the endpoints of the shortest "
        f"interval a root-mean-square error of {fmt(s_shortest, 3)} ({fmt(s_shortest / u, 3)} u), an endpoint "
        f"beyond δ in {beyond} of the {samples} samples, and an endpoint beyond δ by more than twice that error in "
        f"{far_beyond}. A verdict that allows for the dispersion of the Monte Carlo endpoints therefore reports "
        f"this exact result as not validated for a few seeds in a hundred at most; the row counts as present when "
        f"more than 2 of the 20 seeds are reported as not validated.")
    if not (beyond > samples // 2 and far_beyond <= 5):
        raise SystemExit("reference A7: the simulation does not support the predicate of the row")
    if not 2 * s_symmetric > delta:
        raise SystemExit("reference A7: the input does not show the item")

    def over_seeds(file):
        runs = [prog.json(path(file), "--seed", str(seed)) for seed in seeds]
        bad = next((r for r in runs if r.exit != 0), None)
        return runs, bad

    cmds = [command("run", path(name), "--seed", "N", "--format", "json") + " for N = 1 to 20"]
    runs, bad = over_seeds(name)
    if bad is not None:
        returns, wrong = failed(bad), False
    else:
        vs = [r.data["validation"] for r in runs]
        verdicts = [v.get("verdict") for v in vs]
        refuted = sum(v.get("validated") is False and verdict in (None, "not_validated")
                      for v, verdict in zip(vs, verdicts))
        by_rule = sum(max(num(v["d_low"]), num(v["d_high"])) > num(v["tolerance"]) for v in vs)
        if any(verdicts):
            detail = "; ".join(f"`{name_}` for {verdicts.count(name_)}"
                               for name_ in ("validated", "inconclusive", "not_validated") if name_ in verdicts)
            detail = f"verdicts over the 20 seeds: {detail}"
        else:
            detail = "`validation.validated` = false there; the output has no field `verdict`"
        returns = (f"exit status 0 for the 20 seeds; the result is reported as not validated for {refuted} of them "
                   f"({detail}); an endpoint differs by more than δ = {fmt(num(vs[0]['tolerance']))} for {by_rule}")
        wrong = refuted > 2
    it.cases.append(Case("A7.1", f"Y = X1 + X2, normal with s.d. {val(sds[0])} and {val(sds[1])}; {count(trials)} "
                         "trials, seeds 1 to 20", path(name), cmds, returns,
                         "reported as not validated for at most 2 of the 20 seeds: the result of the GUM uncertainty "
                         "framework is exact for this model", wrong))
    runs, bad = over_seeds(easier)
    if bad is not None:
        returns, ok = failed(bad), False
    else:
        n = sum(r.data["validation"].get("validated") is True for r in runs)
        returns, ok = f"exit status 0 for the 20 seeds; `validation.validated` = true for {n} of them", n == len(seeds)
    it.cases.append(Case("A7.2", "the same project with `validation_ndig` 1 (δ = 0.5), seeds 1 to 20", path(easier),
                         [command("run", path(easier), "--seed", "N", "--format", "json") + " for N = 1 to 20"],
                         returns, "`validation.validated` = true for the 20 seeds", None, "workaround", ok))
    return it


def numerical_tolerance(u, ndig=2):
    """δ of JCGM 101:2008, 7.9.2: u = c × 10^l with c an integer of n_dig digits, δ = ½ × 10^l."""
    exponent = math.floor(math.log10(u)) - (ndig - 1)
    if round(u / 10 ** exponent) >= 10 ** ndig:
        exponent += 1
    return 0.5 * 10 ** exponent


def item_a8(prog):
    name_n, name_t, name_0 = "A8-reciprocal-normal.json", "A8-reciprocal-t2.json", "A8-constant-sum.json"
    # Y = 1/X, X normal: for y > 0, P(Y ≤ y) = P(X < 0) + P(X ≥ 1/y)
    d = spec(name_n)["model"]["inputs"][0]["distribution"]
    p0_n = float(stats.norm.cdf(0, d["mean"], d["sd"]))
    exact_n = (1 / float(stats.norm.ppf(1 - (0.025 - p0_n), d["mean"], d["sd"])),
               1 / float(stats.norm.ppf(0.025 + p0_n, d["mean"], d["sd"])))
    density_n = float(stats.norm.pdf(0, d["mean"], d["sd"]))
    # Y = 1/(1 + X), X = s T with T a t-distribution: for y > 0, P(Y ≤ y) = P(X < −1) + P(X ≥ 1/y − 1)
    t = spec(name_t)["model"]["inputs"][0]["distribution"]
    p0_t = float(stats.t.cdf(-1 / t["scale"], t["dof"]))
    exact_t = (1 / (1 + t["scale"] * float(stats.t.ppf(0.975 + p0_t, t["dof"]))),
               1 / (1 + t["scale"] * float(stats.t.ppf(0.025 + p0_t, t["dof"]))))
    density_t = float(stats.t.pdf(-1 / t["scale"], t["dof"])) / t["scale"]
    if not (0 < p0_n < 0.025 and 0 < p0_t < 0.025 and 0 < exact_n[0] < exact_n[1] and 0 < exact_t[0] < exact_t[1]):
        raise SystemExit("reference A8: the quantiles of the reciprocal are not those of the closed form used")
    u_0 = linear_u(name_0, (1, 1, 1))
    sds_0 = [q["distribution"]["sd"] for q in spec(name_0)["model"]["inputs"]]
    rounding = 64 * float(np.finfo(float).eps) * sum(sds_0)
    if u_0 != 0:
        raise SystemExit("reference A8: the sum of the third input file is not a constant")
    it = Item(
        "A8", TITLES["A8"],
        "The numerical tolerance δ of the validation (JCGM 101:2008, 7.9.2 and 8.1.3) is formed from the standard "
        "deviation of the Monte Carlo values, whatever that number is. (a) An output quantity without a variance "
        "has no standard deviation: the number from the sample is carried by a few trials and is far larger than "
        "u_c(y), the tolerance formed from it is correspondingly wide, and a result of the GUM uncertainty "
        "framework whose interval differs from the Monte Carlo interval by a large fraction of its length is "
        "reported as validated. The warning `imprecise_standard_uncertainty` is given, but the verdict does not "
        "take it into account. (b) An output quantity that is constant has a Monte Carlo standard deviation of a "
        "few units in the last place of its value, the rounding of the arithmetic; the tolerance formed from it "
        "is smaller still, and two results that are both zero within that rounding are reported as not validated.",
        "(a) models with a denominator whose distribution includes zero, with both methods run; (b) models whose "
        "contributions cancel exactly through their correlations.",
        "(a) do not use the verdict where the warning `imprecise_standard_uncertainty` is given (row A8.4), and "
        "compare the endpoints of the two intervals directly; (b) none is needed for the result, which is right: "
        "u_c(y) = 0.",
        f"(a) The quantiles of a reciprocal from those of the quantity (SciPy). For Y = 1/X with X normal, mean "
        f"{val(d['mean'])} and s.d. {val(d['sd'])}: P(X < 0) = {fmt(p0_n, 3)}, and for y > 0, P(Y ≤ y) = P(X < 0) + "
        f"P(X ≥ 1/y), so that the probabilistically symmetric 95 % interval of Y is [{fmt(exact_n[0])}, "
        f"{fmt(exact_n[1])}]; the density of X at zero is {fmt(density_n, 3)}, not zero, so that Y has no variance. "
        f"For Y = 1/(1 + X) with X a t-distribution of ν = {val(t['dof'])} and scale {val(t['scale'])}: "
        f"P(X < −1) = {fmt(p0_t, 3)}, the interval is [{fmt(exact_t[0])}, {fmt(exact_t[1])}], and the density of X at "
        f"−1 is {fmt(density_t, 3)}. The tolerance of the reference is formed from u_c(y), which exists: for two "
        "significant digits δ = ½ × 10^l with u_c(y) = c × 10^l and c an integer of two digits. The rule of 8.1.3 "
        "validates when both endpoints differ by δ at most. (b) The variance of the sum in rational arithmetic on "
        f"the numbers of the file is {fmt(u_0)}; a sum of three terms of magnitude {val(sds_0[0])} is rounded by "
        f"less than 64 ε Σ|c_i u(x_i)| = {fmt(rounding, 2)} (ε the spacing of double-precision numbers at 1), "
        "and endpoints that differ by less than this agree.")

    def reciprocal(label, name, what, exact):
        r, cmd = model_run(prog, name)
        if r.exit != 0:
            it.cases.append(Case(label, what, path(name), cmd, failed(r), "the result is not validated", False))
            return None
        g, m, v = r.data["gum"], r.data["mcm"], r.data["validation"]
        y, u, big = num(g["estimate"]), num(g["standard_uncertainty"]), num(g["expanded_uncertainty"])
        delta = numerical_tolerance(u)
        d_low, d_high = abs(exact[0] - (y - big)), abs(exact[1] - (y + big))
        said = v.get("validated")
        returns = (f"exit status 0; `validation.validated` = {str(said).lower()} with the tolerance "
                   f"{fmt(num(v['tolerance']))}; GUM y = {fmt(y)}, u_c(y) = {fmt(u)}, interval [{fmt(y - big)}, "
                   f"{fmt(y + big)}]; Monte Carlo standard deviation {fmt(num(m['standard_uncertainty']), 4)}, "
                   f"interval [{fmt(num(m['symmetric_interval'][0]))}, {fmt(num(m['symmetric_interval'][1]))}]; "
                   f"{warn_text(m['warnings'])}")
        correct = (f"not validated: the endpoints of y ± U differ from those of the exact interval "
                   f"[{fmt(exact[0])}, {fmt(exact[1])}] by {fmt(d_low, 3)} and {fmt(d_high, 3)}, which is "
                   f"{fmt(d_low / delta, 2)} and {fmt(d_high / delta, 2)} times the tolerance δ = {fmt(delta)} "
                   f"formed from u_c(y)")
        it.cases.append(Case(label, what, path(name), cmd, returns, correct,
                             said is True and max(d_low, d_high) > delta))
        return r

    r_n = reciprocal("A8.1", name_n, f"Y = 1/X1, X1 normal with mean {val(d['mean'])} and s.d. {val(d['sd'])}; "
                     f"{count(trials_of(name_n))} trials, probabilistically symmetric interval", exact_n)
    r_t = reciprocal("A8.2", name_t, f"Y = 1/(1 + X1), X1 a t-distribution with ν = {val(t['dof'])} and scale "
                     f"{val(t['scale'])}; {count(trials_of(name_t))} trials, probabilistically symmetric interval",
                     exact_t)

    r, cmd = model_run(prog, name_0)
    what = (f"Y = X1 + X2 + X3, s.d. {val(sds_0[0])} each, correlation coefficients −1/2; "
            f"{count(trials_of(name_0))} trials")
    correct = ("validated: u_c(y) = 0, and the endpoints of the two intervals agree within the rounding of the sum")
    if r.exit != 0:
        it.cases.append(Case("A8.3", what, path(name_0), cmd, failed(r), correct, False))
    else:
        g, m, v = r.data["gum"], r.data["mcm"], r.data["validation"]
        worst = max(num(v["d_low"]), num(v["d_high"]))
        said = v.get("validated")
        it.cases.append(Case(
            "A8.3", what, path(name_0), cmd,
            f"exit status 0; `validation.validated` = {str(said).lower()} with the tolerance "
            f"{fmt(num(v['tolerance']), 2)}; GUM u_c(y) = {fmt(num(g['standard_uncertainty']), 2)}; Monte Carlo "
            f"standard deviation {fmt(num(m['standard_uncertainty']), 2)}; the endpoints differ by "
            f"{fmt(num(v['d_low']), 2)} and {fmt(num(v['d_high']), 2)}", correct,
            said is False and num(g["standard_uncertainty"]) <= rounding and worst <= rounding))

    both = [x for x in (r_n, r_t) if x is not None]
    warned = [x for x in both if "imprecise_standard_uncertainty" in codes(x.data["mcm"]["warnings"])]
    it.cases.append(Case("A8.4", "the runs of rows A8.1 and A8.2: the warning on the Monte Carlo standard deviation",
                         f"{path(name_n)}, {path(name_t)}",
                         [command("run", path(n), "--format", "json") for n in (name_n, name_t)],
                         f"`imprecise_standard_uncertainty` in `mcm.warnings` of {len(warned)} of the {len(both)} "
                         "runs",
                         "the warning in both runs", None, "workaround", len(both) == 2 and len(warned) == 2))
    return it


def item_a9(prog):
    def exact(name, terms):
        """Σ sign × value in rational arithmetic on the decimal numbers of the file."""
        dist = {q["name"]: q["distribution"] for q in spec(name)["model"]["inputs"]}
        return sum(sign * (Fraction(repr(float(dist[q]["mean"]))) if isinstance(q, str) else Fraction(q))
                   for sign, q in terms)

    offset, resolved, rewritten, constants = ("A9-offset-1e9.json", "A9-offset-1e9-u1e-3.json",
                                              "A9-offset-rewritten.json", "A9-constants-4e14.json")
    shift = [(1, "X1"), (1, 10 ** 9), (-1, 10 ** 9)]
    it = Item(
        "A9", TITLES["A9"],
        "A model is evaluated in double-precision arithmetic, which carries about 16 significant digits. Where "
        "large terms cancel in the model, the value that is left has the rounding error of the large terms; if "
        "that error is comparable to the standard uncertainty, the estimate is off by a fraction of u_c(y), and the "
        "Monte Carlo values lie on a grid of that spacing. The program gives the estimate as it comes out, without "
        "a warning.",
        "Models in which a small quantity is added to a number about 10⁹ times larger than its standard "
        "uncertainty or more and the large number is taken off again: offsets (a temperature in kelvin of which a "
        "reference is subtracted, a frequency near a carrier), constants entered as quantities without "
        "uncertainty.",
        "Write the model so that the large terms cancel first, or in differences from a reference value (row "
        "A9.4).",
        "The value of the model in rational arithmetic on the numbers of the file, which has no rounding; the "
        "standard uncertainty is that of the one input with an uncertainty, since its sensitivity coefficient is "
        "1. The spacing of double-precision numbers at the large term is given with each row (NumPy). A row "
        "counts as present when the estimate differs from the exact value by more than 0.05 u_c(y), half a unit "
        "of the second significant digit of the uncertainty, and no warning says that the model value is rounded.")

    def row(label, name, what, terms, large, kind="case"):
        y_ref = exact(name, terms)
        u_ref = next(q["distribution"]["sd"] for q in spec(name)["model"]["inputs"] if q["distribution"]["sd"] > 0)
        r, cmd = model_run(prog, name)
        correct = f"y = {fmt(float(y_ref), 12)}, u_c(y) = {fmt(u_ref)}"
        if r.exit != 0:
            it.cases.append(Case(label, what, path(name), cmd, failed(r), correct, False, kind, False))
            return
        g = r.data["gum"]
        y, u = num(g["estimate"]), num(g["standard_uncertainty"])
        off = float((Fraction(repr(y)) - y_ref) / Fraction(repr(float(u_ref))))
        named = any("rounding" in w.get("message", "") for w in g["warnings"])
        returns = (f"exit status 0; y = {fmt(y, 12)}, which differs from the exact value by {fmt(off, 3)} u_c(y); "
                   f"u_c(y) = {fmt(u)}; {warn_text(g['warnings'])}")
        if large:
            returns += (f"; the spacing of double-precision numbers at {fmt(float(large), 3)} is "
                        f"{fmt(float(np.spacing(float(large))), 3)}")
        wrong = abs(off) > 0.05 and not named
        if kind == "case":
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, wrong))
        else:
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, None, kind,
                                 abs(off) <= 0.05 and agrees(u, u_ref)))

    row("A9.1", offset, "Y = (X1 + 10⁹) − 10⁹, X1 normal with mean 0.001 and s.d. 10⁻⁷", shift, 10 ** 9)
    row("A9.2", constants, "Y = X3 + K1 − K2, X3 normal with mean 0.3 and s.d. 0.07, K1 = K2 = 4 × 10¹⁴ without "
        "uncertainty", [(1, "X3"), (1, "K1"), (-1, "K2")], 4 * 10 ** 14)
    row("A9.3", resolved, "the model of row A9.1 with s.d. 10⁻³, which the arithmetic resolves", shift, 10 ** 9,
        "control")
    row("A9.4", rewritten, "the quantities of row A9.1 with the model Y = X1 + (10⁹ − 10⁹)", shift, None,
        "workaround")
    return it


def item_a10(prog):
    rows = (("A10.1", "A10-ln.json", "ln(X1)", "the logarithm has no value for X1 ≤ 0"),
            ("A10.2", "A10-sqrt.json", "sqrt(X1)", "the square root has no value for X1 < 0"),
            ("A10.3", "A10-reciprocal.json", "1/X1", "the reciprocal has a pole at X1 = 0, where the density of X1 "
             "is not zero, so that Y has neither an expectation nor a variance"))
    it = Item(
        "A10", TITLES["A10"],
        "The law of propagation uses the model at the estimates only (JCGM 100:2008, 5.1.2). A model that has no "
        "finite value for values of the input quantities within one standard uncertainty of their estimates — the "
        "logarithm or the square root of a quantity that can be negative, a denominator that can be zero — "
        "defines no output quantity for a substantial part of the distribution assigned to the inputs. Without "
        "the Monte Carlo method the program returns y ± U for it; the warning `nonlinear_estimate`, which it "
        "gives, speaks of the curvature of the model and not of this.",
        "Projects evaluated with the GUM uncertainty framework alone (`\"mcm\": null` or `--no-mcm`) whose model "
        "has a boundary of its domain, or a pole, within one standard uncertainty of the estimates.",
        "Run the Monte Carlo method, which stops with a named error at a trial without a finite model value (row "
        "A10.5); then revise the model or the distributions of the inputs.",
        "The probability that the input lies where the model has no value, from the normal distribution "
        "(SciPy), and the density of the input at a pole. A row counts as present when the program returns a "
        "result and none of its warnings says that the model has no finite value there.")
    says = re.compile(r"no finite value|not defined|undefined")

    def run_row(label, name, expression, why, kind="case"):
        d = spec(name)["model"]["inputs"][0]["distribution"]
        p0 = float(stats.norm.cdf(0, d["mean"], d["sd"]))
        what = (f"Y = {expression}, X1 normal with mean {val(d['mean'])} and s.d. {val(d['sd'])}; GUM uncertainty "
                "framework alone")
        r, cmd = model_run(prog, name)
        if kind == "case":
            correct = (f"a warning or an error: {why}; P(X1 ≤ 0) = {fmt(p0, 3)}, and the density of X1 at 0 is "
                       f"{fmt(float(stats.norm.pdf(0, d['mean'], d['sd'])), 3)}")
        else:
            correct = (f"y = 0, u_c(y) = {fmt(d['sd'] / d['mean'])} without such a warning: P(X1 ≤ 0) = "
                       f"{fmt(p0, 3)}")
        if r.exit != 0:
            it.cases.append(Case(label, what, path(name), cmd, failed(r), correct, False, kind, False))
            return
        g = r.data["gum"]
        named = any(says.search(w.get("message", "")) for w in warnings_in(r.data))
        returns = (f"exit status 0; y = {fmt(num(g['estimate']))}, u_c(y) = {fmt(num(g['standard_uncertainty']))}, "
                   f"U = {fmt(num(g['expanded_uncertainty']))}; {warn_text(g['warnings'])}"
                   + ("; one of them says that the model has no finite value near the estimates" if named else
                      "; none of them says that the model has no finite value near the estimates"
                      if g["warnings"] else ""))
        if kind == "case":
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, p0 > 0.01 and not named))
        else:
            it.cases.append(Case(label, what, path(name), cmd, returns, correct, None, kind,
                                 not named and agrees(num(g["standard_uncertainty"]), d["sd"] / d["mean"])))

    for label, name, expression, why in rows:
        run_row(label, name, expression, why)
    run_row("A10.4", "A10-ln-defined.json", "ln(X1)", "", "control")
    name = "A10-ln-mcm.json"
    r = prog.json(path(name))
    stopped = r.exit not in (0, 101) and not r.crashed and bool(re.search(r"non-finite|not defined", r.error()))
    it.cases.append(Case("A10.5", f"the project of row A10.1 with the Monte Carlo method, {count(trials_of(name))} "
                         "trials", path(name), [command("run", path(name), "--format", "json")],
                         failed(r) if r.exit != 0 else "exit status 0",
                         "an error that says that the model is not defined over the support of the inputs", None,
                         "workaround", stopped))
    return it


def item_a11(prog):
    it = Item(
        "A11", TITLES["A11"],
        "The check that a correlation matrix is positive semi-definite factors the matrix and takes a pivot below "
        "10⁻¹² as zero (item 7 (d)): two quantities with a correlation coefficient closer to ±1 than about "
        "5 × 10⁻¹³ are then taken as fully correlated, and the coefficients of a third quantity with the two have "
        "to be equal. A matrix in which they differ by the small amount that the coefficient allows is positive "
        "definite, and the program stops with the error that it is not.",
        "Three or more correlated quantities of which two have a coefficient closer to ±1 than about 5 × 10⁻¹³, "
        "where the coefficients of another quantity with the two differ by more than 10⁻¹². With r(X1, X2) = 1 − d "
        "the coefficients of X3 may differ by up to √(2d (1 − r²(X1, X3))): 3.9 × 10⁻⁷ for d = 10⁻¹³ and "
        "r(X1, X3) = 0.5.",
        "None within the program. The standard uncertainty of a linear model follows from "
        "u² = Σ c_i c_j r_ij u_i u_j outside it. Stating the coefficient further from ±1 is another problem.",
        "A symmetric matrix is positive definite if and only if its leading principal minors are positive "
        "(Sylvester's criterion); the minors, and the variance u² = Σ c_i c_j r_ij u_i u_j of the linear model, are "
        "computed in rational arithmetic on the numbers of the file. A row counts as present when the matrix is "
        "positive definite and the program stops with an error, or returns a standard uncertainty that differs "
        "from the reference (5 % are allowed for the Monte Carlo value).")

    def exact(name):
        m = spec(name)["model"]
        idx = {q["name"]: i for i, q in enumerate(m["inputs"])}
        n = len(idx)
        R = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
        for c in m["correlations"]:
            R[idx[c["a"]]][idx[c["b"]]] = R[idx[c["b"]]][idx[c["a"]]] = Fraction(c["r"])
        det2 = R[0][0] * R[1][1] - R[0][1] * R[1][0]
        det3 = (R[0][0] * (R[1][1] * R[2][2] - R[1][2] * R[2][1]) - R[0][1] * (R[1][0] * R[2][2] - R[1][2] * R[2][0])
                + R[0][2] * (R[1][0] * R[2][1] - R[1][1] * R[2][0]))
        # Y = k (X2 − X1) + X3 with unit standard deviations
        k = Fraction(re.match(r"(\S+) \* \(X2 - X1\) \+ X3$", m["output"]["expression"]).group(1))
        sens = [-k, k, Fraction(1)]
        var = sum(sens[i] * sens[j] * R[i][j] for i in range(n) for j in range(n))
        return R, det2, det3, k, var

    rows = (("A11.1", "A11-coefficient-1e-13.json", "case"), ("A11.2", "A11-coefficient-1e-14.json", "case"),
            ("A11.3", "A11-not-a-correlation-matrix.json", "control"))
    for label, name, kind in rows:
        R, det2, det3, k, var = exact(name)
        definite = det2 > 0 and det3 > 0
        power = {10 ** 6: "10⁶", 10 ** 7: "10⁷"}[int(k)]
        what = (f"Y = {power} (X2 − X1) + X3, s.d. 1 each, r(X1, X2) = {float(R[0][1])!r}, "
                f"r(X1, X3) = {float(R[0][2])!r}, r(X2, X3) = {float(R[1][2])!r}; {count(trials_of(name))} trials")
        minors = f"the leading principal minors are 1, {fmt(float(det2), 3)} and {fmt(float(det3), 3)}"
        r, cmd = model_run(prog, name)
        if r.exit != 0:
            returns, right = failed(r), False
        else:
            u, um = num(r.data["gum"]["standard_uncertainty"]), num(r.data["mcm"]["standard_uncertainty"])
            right = definite and agrees(u, exact_sqrt(var)) and agrees(um, exact_sqrt(var), rel=0.05)
            returns = f"exit status 0; GUM u = {fmt(u)}; Monte Carlo u = {fmt(um)}; {warn_text(warnings_in(r.data))}"
        if kind == "case":
            assert definite, name
            it.cases.append(Case(label, what, path(name), cmd, returns,
                                 f"u = {fmt(exact_sqrt(var))}: the matrix is positive definite ({minors})", not right))
        else:
            assert det3 < 0, name
            refused = r.exit not in (0, 101) and not r.crashed and "positive definite" in r.error()
            it.cases.append(control(label, what, path(name), cmd, returns,
                                    f"an error: no joint distribution has this matrix ({minors})", refused))
    return it


def build(function, prog, numbers):
    """The items of one function; if the output of the program cannot be read (another structure of the JSON
    output in a later build), the items are written as not determined instead of stopping the script."""
    try:
        items = function(prog)
        return list(items) if isinstance(items, tuple) else [items]
    except UNREADABLE as e:
        return [Item(n, TITLES[n], unreadable=f"{type(e).__name__}: {e}") for n in numbers]


def render(version, items, note, out_option="", after=()):
    out = ["# Known limitations", ""]
    out.append(
        "Written by `tools/research/known_limitations.py`; nothing below is typed by hand except the descriptions. "
        "Each item is a property of the program that a user should know, with the smallest project files that "
        "show it (`docs/research/limitations/`), the command, what the program returns, what a correct evaluation "
        "gives, and a workaround where there is one.")
    out.append("")
    out.append(f"Program: `{version}`.")
    out.append("")
    out.append(
        "*How the status is decided.* For every row the script evaluates a predicate on what the program does: "
        "the exit status, a named error, a warning, or a number compared with a reference value that the script "
        "computes itself with NumPy, SciPy and mpmath (never with the program). The version of the program is not "
        "used. A deterministic number agrees with its reference within 10⁻⁶ relative (probabilities: or within "
        "10⁻¹² absolute); Monte Carlo numbers within the fraction stated in the item. A row is `present` when the "
        "program returns the wrong result without an error or a warning that says so; when the program stops with "
        "a named error instead, the row is `not present in this build` and the error is shown. An item is "
        "`present` when one of its rows is. Controls are inputs just outside the range of an item; there the "
        "program and the reference must agree in every build.")
    out.append("")
    out.append("*Commands.* Run from the root of the repository, with `kapsam` for the binary and the environment "
               "variable `RAYON_NUM_THREADS=1`. Every input that runs the Monte Carlo method has a fixed seed. To "
               "write this file again: `python3 -W error tools/research/known_limitations.py --bin <binary>"
               f"{out_option}`.")
    out.append("")
    out.append("| No | Limitation | Rows present | Status |")
    out.append("|---|---|---|---|")
    for it in items:
        rows = it.rows()
        out.append(f"| {it.number} | {it.title} | {sum(bool(c.present) for c in rows)} of {len(rows)} | "
                   f"{it.status()} |")
    out.append("")
    absent = [c.label for it in items for c in it.rows() if c.present is False]
    out.append("Rows that are not present in this build: " + (", ".join(absent) if absent else "none") + ".")
    out.append("")
    others = [c for it in items for c in it.cases if c.kind != "case"]
    bad = [c.label for c in others if not c.ok]
    out.append("Controls and workarounds: " + (
        "none evaluated." if not others else f"all {len(others)} agree." if not bad else
        "rows " + ", ".join(bad) + " DO NOT AGREE; there the reference of the item, or the program outside the "
        "range of the item, is in doubt."))
    out.append("")
    if after:
        out.append(f"Found after the release ({AFTER_DATE}; section \"Found after the release\", not counted in the "
                   "table): " + "; ".join(f"{it.number} {it.title[0].lower() + it.title[1:]}: {it.status()}" for it in after) + ".")
        others = [c for it in after for c in it.cases if c.kind != "case"]
        bad = [c.label for c in others if not c.ok]
        out.append("Their controls and workarounds: " + (
            "none evaluated." if not others else f"all {len(others)} agree." if not bad else
            "rows " + ", ".join(bad) + " DO NOT AGREE."))
        out.append("")
    unread = [it.number for it in items if it.unreadable]
    if unread:
        out.append("Items for which the output of this build could not be read: " + ", ".join(unread) + ".")
        out.append("")
    sections = list(items)
    if after:
        sections.append(None)
        sections.extend(after)
    for it in sections:
        if it is None:
            out.append(AFTER_TITLE)
            out.append("")
            out.append(
                f"The items below were found by further searches after the release of version {AFTER_RELEASE} "
                f"({AFTER_DATE}). They are recorded in the same way as the items above but are not counted in the "
                "table at the top, which is the record of the search made for that release; the status of each "
                "says whether the build named at the top still has it. No reference value of the library is "
                "concerned.")
            out.append("")
            continue
        heading = "###" if it.number.startswith("A") else "##"
        out.append(f"{heading} {it.number}. {it.title}")
        out.append("")
        out.append(f"**Status: {it.status()}.**")
        out.append("")
        if it.unreadable:
            out.append(f"The output of this build could not be read for this item ({it.unreadable}).")
            out.append("")
            continue
        out.append(f"*Limitation.* {it.limitation}")
        out.append("")
        out.append(f"*Inputs concerned.* {it.concerns}")
        out.append("")
        out.append(f"*Workaround.* {it.workaround}")
        out.append("")
        out.append(f"*Reference.* {it.reference}")
        out.append("")
        for c in it.cases:
            out.append(f"**{c.label}** — {c.what}")
            out.append("")
            out.append(f"- Input: `{c.file}`")
            for cmd in c.commands:
                out.append(f"- Command: `{cmd}`")
            out.append(f"- The program returns: {c.returns}")
            out.append(f"- A correct evaluation gives: {c.correct}")
            out.append(f"- Status: {c.status()}")
            if c.remark and c.kind == "case" and c.present is False:
                out.append(f"- Remark: {c.remark}")
            out.append("")
        for n in it.notes:
            out.append(n)
            out.append("")
    out.extend(note)
    return "\n".join(out).rstrip("\n") + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bin", default="target/release/kapsam", help="the program (default target/release/kapsam)")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="the record to write")
    ap.add_argument("--quick", action="store_true", help="leave out the 60 seeds of the note at the end")
    args = ap.parse_args()
    exe = Path(args.bin).resolve()
    if not exe.is_file():
        raise SystemExit(f"{exe}: no such file (build with `cargo build --release -p uncertainty-cli`)")
    start = time.monotonic()
    prog = Program(exe)
    version = prog.version()
    items = []
    for function, numbers in ((items_1_2_3, "123"), (item_4, ["4"]), (item_5, ["5"]), (item_6, ["6"]),
                              (item_7, ["7"]), (item_8, ["8"]), (item_9, ["9"]), (item_10, ["10"]),
                              (item_11, ["11"]), (item_12, ["12"]), (item_13, ["13"]), (item_14, ["14"])):
        items.extend(build(function, prog, list(numbers)))
    after = []
    for function, number in ((item_a1, "A1"), (item_a2, "A2"), (item_a3, "A3"), (item_a4, "A4"), (item_a5, "A5"),
                             (item_a6, "A6"), (item_a7, "A7"), (item_a8, "A8"), (item_a9, "A9"),
                             (item_a10, "A10"), (item_a11, "A11")):
        after.extend(build(function, prog, [number]))
    trials_row = [c for it in items for c in it.cases if c.label == "12.4"]
    try:
        note, reproduced = note_e21(prog, args.quick, bool(trials_row and trials_row[0].present))
    except UNREADABLE as e:
        note, reproduced = [NOTE_TITLE, "", "The output of this build could not be read for this note "
                            f"({type(e).__name__}: {e}).", ""], None
    out = Path(args.out).resolve()
    out_option = "" if out == DEFAULT_OUT.resolve() else f" --out {os.path.relpath(out, ROOT)}"
    Path(args.out).write_text(render(version, items, note, out_option, after), encoding="utf-8")
    print(version)
    for it in items + after:
        rows = it.rows()
        print(f"{it.number:>3}  {it.status():<26} {sum(bool(c.present) for c in rows)}/{len(rows)}  {it.title}")
        for c in it.cases:
            if c.kind != "case" and not c.ok:
                print(f"       {c.label}: {c.status()}")
    print("note  " + ("not determined" if reproduced is None else "reproduced" if reproduced else "not reproduced"))
    print(f"{prog.runs} runs of the program, {time.monotonic() - start:.0f} s; wrote {args.out}")
    disagree = [c.label for it in items + after for c in it.cases if c.kind != "case" and not c.ok]
    if disagree:
        return "controls or workarounds that do not agree: " + ", ".join(disagree)
    return 0


if __name__ == "__main__":
    sys.exit(main())
