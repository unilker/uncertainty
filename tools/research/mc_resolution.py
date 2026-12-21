#!/usr/bin/env python3
"""How sensitive is the comparison of the library's Monte Carlo results with their reference values?

For every Monte Carlo reference value of the library the script takes the tolerance of the comparison and, for
models with one output quantity, divides it by the standard uncertainty u(y) of that output and by the sampling
standard error of the statistic (for a normal output and the project's number of trials M: u/√M for the mean,
u/√(2M) for the standard deviation, 2.67 u/√M for an endpoint of a 95 % interval). It also counts the reference
values by kind of statistic and the projects by the features of their models, and it adds to the program's result a
shift of a given fraction of u(y), the same for every model, and counts the comparisons that the shifted results would
fail. Writes docs/research/mc-resolution.md.

An error of the Monte Carlo implementation that is confined to one model and smaller than that model's tolerance
cannot be found by these comparisons; an error common to all models is found at a far smaller size, because some
comparisons have little room. The tests against closed forms (core/tests/analytical_mcm.rs,
docs/research/analytical-mc.md) are the sensitive ones.

Usage: mc_resolution.py [kapsam binary] [output.md]
"""
import collections
import glob
import json
import math
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EXE = sys.argv[1] if len(sys.argv) > 1 else "target/release/kapsam"
OUT = sys.argv[2] if len(sys.argv) > 2 else "docs/research/mc-resolution.md"
KINDS = ["mean", "standard deviation", "interval endpoint", "coverage factor or region", "correlation",
         "outcome of the validation of the GUM result (yes or no)", "other"]
SUB = ["all inputs normal", "t-distributed input (Type A or stated ν)", "rectangular, triangular or trapezoidal input",
       "arcsine (U-shaped) input", "exponential, gamma or beta input", "correlated inputs",
       "Monte Carlo u differs from the first-order u by more than 5 %", "skewed output (skewness beyond ±0.2)",
       "output far from normal in the tails (excess kurtosis beyond ±0.5)"]


def is_mc(what):
    return what.startswith("mcm.") or ".mcm" in what or "bootstrap" in what or "linear_pool" in what


def kind(what):
    w = what.lower()
    if "gum_validated" in w:
        return "outcome of the validation of the GUM result (yes or no)"
    if "fraction" in w or ".doe." in w:
        return "other"
    if any(k in w for k in ("k_ellipsoid", "k_rectangle", "k_p", "k_q", "region", "coverage")):
        return "coverage factor or region"
    if any(k in w for k in ("interval", "low", "high", "upper", "u95", "expanded")):
        return "interval endpoint"
    if ".r(" in w or "correlation" in w:
        return "correlation"
    if "standard_uncertaint" in w or w.endswith(".u") or ".u[" in w or w.endswith("_u") or ".u(" in w:
        return "standard deviation"
    if "estimate" in w or w.endswith(".value") or "mean" in w or "median" in w:
        return "mean"
    return "other"


def run(path):
    r = subprocess.run([EXE, "run", path, "--format", "json"], capture_output=True, text=True)
    return path, (json.loads(r.stdout) if r.returncode in (0, 1) else None)


def quantile(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(math.ceil(q * len(v))) - 1)]


def main():
    files = sorted(glob.glob("library/*/*.json"))
    rows, features = [], collections.Counter()
    projects = 0
    with ThreadPoolExecutor(8) as ex:
        for path, d in ex.map(run, files):
            if d is None:
                raise SystemExit(f"{path}: the program failed")
            checks = [c for c in d.get("checks", []) if is_mc(c["what"])]
            if not checks:
                continue
            projects += 1
            spec = json.loads(Path(path).read_text())
            m = d.get("mcm") or {}
            single = spec.get("model") is not None and m.get("standard_uncertainty")
            for c in checks:
                at_bound = "bounded" in c["what"] or (kind(c["what"]) == "interval endpoint" and c["expected"] == 0)
                rows.append((Path(path).stem, c["what"], kind(c["what"]), c["tolerance"],
                             m.get("standard_uncertainty") if single else None, m.get("trials") if single else None,
                             at_bound, c["computed"], c["expected"]))
            # features of the project
            section = next(k for k in ("model", "multivariate", "consensus", "calibration", "conformity",
                                       "multicomponent_conformity", "proficiency", "topdown") if spec.get(k) is not None)
            if section != "model":
                features[f"other evaluation: {section.replace('_', ' ')}"] += 1
                continue
            features["model with one output quantity"] += 1
            types = {q["distribution"]["type"] for q in spec["model"]["inputs"]}
            if types <= {"normal", "constant"}:
                features["all inputs normal"] += 1
            if types & {"t", "type_a"}:
                features["t-distributed input (Type A or stated ν)"] += 1
            if types & {"rectangular", "triangular", "trapezoidal", "curvilinear_trapezoid"}:
                features["rectangular, triangular or trapezoidal input"] += 1
            if "arcsine" in types:
                features["arcsine (U-shaped) input"] += 1
            if types & {"exponential", "gamma", "beta", "lognormal"}:
                features["exponential, gamma or beta input"] += 1
            if spec["model"].get("correlations"):
                features["correlated inputs"] += 1
            g = d.get("gum") or {}
            if g.get("standard_uncertainty") and m.get("standard_uncertainty"):
                if abs(m["standard_uncertainty"] / g["standard_uncertainty"] - 1) > 0.05:
                    features["Monte Carlo u differs from the first-order u by more than 5 %"] += 1
            if abs(m.get("skewness") or 0) > 0.2:
                features["skewed output (skewness beyond ±0.2)"] += 1
            if abs(m.get("excess_kurtosis") or 0) > 0.5:
                features["output far from normal in the tails (excess kurtosis beyond ±0.5)"] += 1

    by_kind = collections.Counter(r[2] for r in rows)
    out = [
        "# Resolution of the Monte Carlo comparisons of the library",
        "",
        "Written by `tools/research/mc_resolution.py`. The library compares Monte Carlo results with reference values",
        "within a tolerance (rule: `mc-seeds.md`). This record states what those comparisons can and cannot detect.",
        "",
        f"{len(rows)} Monte Carlo reference values in {projects} projects.",
        "",
        "## 1. Reference values by kind of statistic",
        "",
        "| Statistic | Reference values |",
        "|---|---:|",
    ]
    out += [f"| {k} | {by_kind[k]} |" for k in KINDS if by_kind[k]]
    single = [r for r in rows if r[4]]
    out += [
        "",
        "## 2. Tolerance relative to the standard uncertainty and to the sampling error",
        "",
        "For the means, standard deviations and interval endpoints of models with one output quantity, where u(y)",
        "and M are those of the project.",
        "The sampling standard error assumes a normal output.",
        "",
        "| Statistic | Values | Tolerance / u(y): median | 90 % | largest | Tolerance / standard error: median | smallest |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    factor = {"mean": 1.0, "standard deviation": math.sqrt(0.5), "interval endpoint": 2.671}
    exact = 0
    for k in KINDS:
        if k not in factor:
            continue
        # an interval that ends at a bound of the output's distribution (a shortest interval that starts at zero,
        # a quantity restricted to an interval) has a far smaller sampling error than the normal formula gives
        v = [(r[3] / r[4], r[3] / (factor[k] * r[4] / math.sqrt(r[5]))) for r in single if r[2] == k and not r[6]]
        exact += sum(1 for r in single if r[2] == k and r[6])
        a, b = [x[0] for x in v], [x[1] for x in v]
        out.append(f"| {k} | {len(v)} | {100 * statistics.median(a):.2g} % | {100 * quantile(a, 0.9):.2g} % "
                   f"| {100 * max(a):.2g} % | {statistics.median(b):.0f} | {min(b):.1f} |")
    if exact:
        out += ["", f"{exact} values of outputs at a bound of their distribution (a shortest interval that starts at "
                    "zero, a quantity restricted to an interval) are not in the table: there the normal formula for "
                    "the standard error does not apply."]
    # a shift of the program's result by d·u(y), the same for every model: which comparisons would fail?
    def failing(k, d):
        return sum(1 for r in single if r[2] == k and not r[6] and abs(r[7] + d * r[4] - r[8]) > r[3])

    ms = [k for k in ("mean", "standard deviation")]
    n_ms = sum(1 for r in single if r[2] in ms and not r[6])
    n_end = sum(1 for r in single if r[2] == "interval endpoint" and not r[6])
    room = [((r[8] + r[3] - r[7]) / r[4], (r[7] - r[8] + r[3]) / r[4]) for r in single if r[2] in ms and not r[6]]
    own = [r for r in single if r[2] == "mean" and not r[6]]
    own_pass = sum(1 for r in own if all(abs(r[7] + d * r[4] - r[8]) <= r[3] for d in (0.01, -0.01)))
    out += [
        "",
        "The tolerance is set by the number of digits to which a document prints its value (half a unit in the last",
        "digit) or by the dispersion of the program between seeds (`mc-seeds.md`); in the median it is many standard",
        "errors wide, and for an output that is not normal the measured dispersion between seeds can be larger than",
        "the normal formula gives.",
        "",
        "### 2.1 A shift common to all models",
        "",
        f"The program's result (with the project's own seed) is shifted by d·u(y), the same d for every model, and the",
        f"table counts the comparisons that the shifted results would fail: of the {n_ms} means and standard",
        f"deviations of the table above, and of its {n_end} interval endpoints.",
        "",
        "| d | means and standard deviations outside: d > 0 | d < 0 | interval endpoints outside: d > 0 | d < 0 |",
        "|---:|---:|---:|---:|---:|",
    ]
    for d in (0.001, 0.002, 0.003, 0.005, 0.0075, 0.01, 0.02, 0.03):
        out.append(f"| {100 * d:.2g} % | {failing('mean', d) + failing('standard deviation', d)} "
                   f"| {failing('mean', -d) + failing('standard deviation', -d)} "
                   f"| {failing('interval endpoint', d)} | {failing('interval endpoint', -d)} |")
    out += [
        "",
        f"The smallest room of a mean or standard deviation is {100 * min(x[0] for x in room):.2g} % of u(y) upwards and "
        f"{100 * min(x[1] for x in room):.2g} % downwards: a shift common to all models is detected from about this size.",
        f"An error confined to one model is detected only if it exceeds that model's own room: {own_pass} of the",
        f"{len(own)} means pass a shift of ±1 % of u(y) in both directions.",
        "",
        "The comparisons with the library therefore show that the program reproduces the published results to their",
        "printed digits; an error of about one per cent of u(y) common to all models would not pass them, an error of",
        "that size in one model could. Whether the implementation is biased beyond a few of its own sampling standard",
        "errors is tested separately, against closed forms (`analytical-mc.md` gives the standard errors and the largest",
        "deviations); a smaller bias is not excluded.",
        "",
        "## 3. What the projects with Monte Carlo reference values cover",
        "",
        "| Feature | Projects |",
        "|---|---:|",
    ]
    out.append(f"| model with one output quantity | {features['model with one output quantity']} |")
    out += [f"| — {k} | {features[k]} |" for k in SUB if features[k]]
    out += [f"| {k} | {features[k]} |" for k in sorted(features) if k.startswith("other evaluation")]
    out += ["", "A project can have several features."]
    Path(OUT).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{len(rows)} values in {projects} projects; written {OUT}")
    other = collections.Counter(r[1].split("[")[0].split("(")[0] for r in rows if r[2] == "other")
    if other:
        print("kind 'other':", dict(other))


if __name__ == "__main__":
    main()
