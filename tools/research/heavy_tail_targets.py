"""Monte Carlo dispersion statistics of projects with a sampled input that has no fourth moment (D137).

    cargo build --release -p uncertainty-cli
    python3 tools/research/heavy_tail_targets.py [--exe target/release/kapsam] [--check] [--no-seeds]

Rule (fixed in writing before the library was scanned): a standard deviation, standard uncertainty, covariance or
correlation obtained from Monte Carlo sampling is not a reference value if one of the sampled inputs of the project
comes from a distribution without a fourth moment, that is a Student t-distribution with ν ≤ 4 degrees of freedom.
Scaled and shifted t-distributions are included: a Type A evaluation of n ≤ 5 indications is sampled as t with
ν = n − 1 (JCGM 101 6.4.9), a pooled one with its pooled degrees of freedom, the joint t-distribution of JCGM 102
5.3.2 with ν = n − N, and a component with ν ≤ 4 of a Linear Pool. Estimates (means), medians and interval endpoints
based on quantiles remain reference values.

Reason: the sample standard deviation of such a quantity converges as M^(-1/3) or more slowly, and for ν ≤ 2 the
variance does not exist, so that no fixed tolerance holds for every seed (tools/research/heavy_tail_convergence.py).
The rule was first applied to JCGM 102 Example 9.4 and NIST TN 1900 E13 (D112); this script applies it to the whole
library.

Which recorded values are dispersion statistics of a sample that contains the t draws:
- measurement models: `mcm.standard_uncertainty`, `mcm.bounded_standard_uncertainty`;
- models with several outputs: `multivariate.mcm.u[...]`, `multivariate.mcm.r(...)`;
- consensus: `consensus.linear_pool_u`. The DerSimonian–Laird parametric bootstrap draws the measured values from
  normal distributions and uses ν only to draw the standard uncertainties that enter the weights
  (core/src/consensus.rs, dl_bootstrap_samples), so `consensus.bootstrap_u` is the standard deviation of a bounded
  combination of normal draws and is not under the rule.

The script lists, for every library project, the sampled inputs with ν ≤ 4 and the recorded values under the rule;
with --check it fails if any such value is recorded. For information it lists the Monte Carlo means recorded in
projects with an input of ν ≤ 2 (not under the rule). Unless --no-seeds is given it also runs the values that were
withdrawn by this rule (WITHDRAWN) with other seeds and counts how often the withdrawn reference value would have
been missed. Writes docs/research/heavy-tail-targets.md; with --no-seeds the record is left as it is and the scan is
only printed (continuous integration: --check --no-seeds).
"""
import argparse
import glob
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

EXACT = ("mcm.standard_uncertainty", "mcm.bounded_standard_uncertainty", "consensus.linear_pool_u")
PREFIX = ("multivariate.mcm.u[", "multivariate.mcm.r(")
MEANS_EXACT = ("mcm.estimate", "mcm.bounded_estimate", "consensus.linear_pool_mean")
MEANS_PREFIX = ("multivariate.mcm.estimate[",)

# Values withdrawn as reference values by this rule: project -> (check, path in the JSON result, withdrawn reference
# value, its tolerance, origin of the reference value).
WITHDRAWN = {
    "nicob-pcb28-sediment-degrees-of-freedom": (
        "consensus.linear_pool_u", ("consensus", "linear_pool", "standard_uncertainty"), 1.55, 0.1,
        "NIST Consensus Builder manual, Exhibit 7 (Lab 4 has ν = 2: the pool has no variance)"),
    "nist-tn1900-e11-step-attenuator": (
        "mcm.standard_uncertainty", ("mcm", "standard_uncertainty"), 0.0224, 0.0002,
        "NIST TN 1900 E11, Exhibit 17 (L_S is t-distributed with ν = 3)"),
}
BLOCKS = [("201–210, 301–310, 4001–4020, 54001–54020, 91001–91020 (the eighty seeds of mc-seeds.md)",
           list(range(201, 211)) + list(range(301, 311)) + list(range(4001, 4021)) + list(range(54001, 54021))
           + list(range(91001, 91021))),
          ("30001–31000", list(range(30001, 31001)))]


def is_dispersion(what):
    return what in EXACT or what.startswith(PREFIX)


def is_mean(what):
    return what in MEANS_EXACT or what.startswith(MEANS_PREFIX)


def heavy_inputs(p):
    """[(name, kind, ν)] of the sampled inputs of a project with ν ≤ 4."""
    out = []
    for sec in ("model", "multivariate"):
        s = p.get(sec) or {}
        for q in s.get("inputs", []):
            d = q.get("distribution", {})
            nu = {"t": lambda: d["dof"], "type_a": lambda: len(d["observations"]) - 1,
                  "type_a_pooled": lambda: d["pooled_dof"]}.get(d.get("type"), lambda: None)()
            if nu is not None and nu <= 4:
                out.append((q["name"], {"t": "t", "type_a": "Type A", "type_a_pooled": "pooled Type A"}[d["type"]], nu))
        for g in s.get("indications", []):
            nu = len(g["values"]) - len(g["inputs"])
            if nu <= 4:
                out.append(("(" + ", ".join(g["inputs"]) + ")", "joint t of the indications", nu))
    for i, r in enumerate((p.get("consensus") or {}).get("results", [])):
        nu = r.get("dof")
        if nu is not None and nu <= 4:
            out.append((str(r.get("name", i + 1)), "measured value of a consensus project", nu))
    return out


def run(exe, f, seed=None):
    args = [exe, "run", f, "--format", "json"] + ([] if seed is None else ["--seed", str(seed)])
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{f}: {r.stderr}")
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", default="target/release/kapsam")
    ap.add_argument("--check", action="store_true", help="fail if a value under the rule is recorded")
    ap.add_argument("--no-seeds", action="store_true", help="skip the runs of the withdrawn values with other seeds")
    ap.add_argument("--out", default="docs/research/heavy-tail-targets.md")
    a = ap.parse_args()
    rows, under_rule, means = [], [], []
    paths = {}
    for f in sorted(glob.glob("library/*/*.json")):
        p = json.loads(Path(f).read_text(encoding="utf-8"))
        paths[Path(f).stem] = f
        heavy = heavy_inputs(p)
        if not heavy:
            continue
        checks = run(a.exe, f).get("checks", [])
        pid = Path(f).stem
        hit = [c["what"] for c in checks if is_dispersion(c["what"])]
        mean = [c["what"] for c in checks if is_mean(c["what"])] if min(nu for _, _, nu in heavy) <= 2 else []
        mc = sum(1 for c in checks if c["what"].startswith("mcm.") or ".mcm" in c["what"] or "linear_pool" in c["what"])
        rows.append((pid, "; ".join(f"{n} ({k}, ν = {nu:g})" for n, k, nu in heavy), mc, hit, mean))
        under_rule += [(pid, w) for w in hit]
        means += [(pid, w) for w in mean]
    lines = ["# Monte Carlo dispersion statistics and inputs without a fourth moment", "",
             "Written by `tools/research/heavy_tail_targets.py` (D137). Rule: a standard deviation, standard "
             "uncertainty, covariance or correlation obtained from Monte Carlo sampling is not a reference value if one "
             "of the sampled inputs of the project is t-distributed with ν ≤ 4 degrees of freedom (no fourth moment; "
             "Type A evaluations of at most five indications, pooled evaluations with ν ≤ 4, the joint t-distribution "
             "of JCGM 102 5.3.2 and components of a Linear Pool included). Means, medians and interval endpoints based "
             "on quantiles remain reference values.", "",
             f"Projects with such an input: {len(rows)}. Recorded values under the rule: **{len(under_rule)}**.", "",
             "| Project | Sampled inputs with ν ≤ 4 | Recorded Monte Carlo values | Of them under the rule |",
             "|---|---|---:|---|"]
    lines += [f"| {pid} | {desc} | {mc} | {', '.join(hit) or '—'} |" for pid, desc, mc, hit, _ in rows]
    lines += ["", "Most of these projects record no Monte Carlo value at all: their reference values are the printed "
              "GUM results. For information, Monte Carlo means recorded in projects with an input of ν ≤ 2 (the rule does "
              "not cover them; the mean of the input exists, its variance does not): "
              + ("; ".join(f"{p}: {w}" for p, w in means) or "none") + "."]
    if not a.no_seeds:
        lines += ["", "## The values withdrawn by this rule, under other seeds", "",
                  "Each withdrawn value was computed with other seeds and compared with its former reference value and "
                  "tolerance. The counts show why a fixed tolerance does not hold; they are the record of the "
                  "comparisons that were made before the withdrawal.", "",
                  "| Project | Value | Former reference ± tolerance | Seeds | Outside | Largest ∣Δ∣/tol | Median | Largest |",
                  "|---|---|---|---|---:|---:|---:|---:|"]
        for pid, (what, path, ref, tol, origin) in WITHDRAWN.items():
            for label, seeds in BLOCKS:
                with ThreadPoolExecutor(max_workers=4) as ex:
                    res = list(ex.map(lambda s: run(a.exe, paths[pid], s), seeds))
                vals = []
                for j in res:
                    for k in path:
                        j = j[k]
                    vals.append(j)
                out = sum(1 for v in vals if abs(v - ref) > tol)
                vals.sort()
                lines.append(f"| {pid} | {what} | {ref:g} ± {tol:g} | {label} | {out} of {len(vals)} | "
                             f"{max(abs(v - ref) for v in vals) / tol:.2f} | {vals[len(vals) // 2]:.6g} | {vals[-1]:.6g} |")
        lines += ["", "Origin of the former reference values: "
                  + "; ".join(f"{pid}: {o}" for pid, (_, _, _, _, o) in WITHDRAWN.items()) + "."]
    if not a.no_seeds:  # the record has the section on the seeds; a run without it must not replace the record
        Path(a.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    if a.check and under_rule:
        sys.exit("values under the rule are recorded as reference values: " + ", ".join(f"{p}:{w}" for p, w in under_rule))


if __name__ == "__main__":
    main()
