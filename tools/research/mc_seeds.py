"""Monte Carlo reference values under other seeds (internal review, D110, D112): every library project with a
seed-dependent check is run with ten seeds other than its own (101-110), with twenty seeds that were not used to set
any tolerance (201-210, 301-310) and with three further blocks of twenty seeds (4001-4020, 54001-54020, 91001-91020;
D143), and every seed-dependent result is compared with its reference value and tolerance. Two sets are counted
separately: the Monte Carlo values by name (`is_mc`), which were given the tolerance rule of D113 from the start, and
the other seed-dependent values (intervals of the consensus bootstrap, expanded uncertainties of degrees of
equivalence, multicomponent risks), which kept the tolerances stated in their projects until the rule was applied to them as well (D157).
Writes docs/research/mc-seeds.md.

    cargo build --release -p uncertainty-cli
    python3 tools/research/mc_seeds.py [--exe target/release/kapsam] [--out docs/research/mc-seeds.md]
"""
import argparse
import glob
import json
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_ap = argparse.ArgumentParser()
_ap.add_argument("--exe", default="target/release/kapsam")
_ap.add_argument("--out", default="docs/research/mc-seeds.md")
_args = _ap.parse_args()
EXE = _args.exe
SEEDS = range(101, 111)
FRESH = list(range(201, 211)) + list(range(301, 311))  # not used to set any tolerance (R1.5; D112)
FURTHER = [range(4001, 4021), range(54001, 54021), range(91001, 91021)]  # three further blocks (D143)
# What this test showed before two values were withdrawn (D137); the counts are those of the run on the library of
# v0.1.5, with 265 values under the rule.
HISTORY_K14 = [
    "", "D137: the rule that a Monte Carlo standard deviation or correlation is not a reference value where a sampled "
    "input is t-distributed with ν ≤ 4 was applied to every project (`tools/research/heavy_tail_targets.py`, "
    "`heavy-tail-targets.md`). Two more values were withdrawn: the standard deviation of the Linear Pool of "
    "`nicob-pcb28-sediment-degrees-of-freedom` (one laboratory has ν = 2) and the Monte Carlo standard uncertainty "
    "of `nist-tn1900-e11-step-attenuator` (t₃ input). With these two values the test had 265 values and the four "
    "blocks of twenty seeds of the last section gave 0, 0, 0 and 2 comparisons outside the tolerance of 5300 each "
    "(2 of 21 200); one of the two was the pool standard deviation (seed 91008, ∣Δ∣/tolerance 1.04). The other, a "
    "Monte Carlo mean, is still in the table below. D138: the input u(q_m2) of `emue-e3.8-ammonia-permeation` was "
    "corrected to the value the source states; the references of its two Monte Carlo values follow the printed "
    "digits and their tolerances are unchanged."]
# The seven values whose tolerances were reset from the program's seed and the seeds 101-110 (D110).
RESET = [("gum5-e14-radioactive-decay-bi207", "mcm.estimate"), ("gum5-e15-wire-rope-breaking-force", "mcm.estimate"),
         ("num-3-ratio-abc", "mcm.interval_low"), ("num-8-end-gauge-gaussian", "mcm.estimate"),
         ("nist-tn1900-e8-molecular-weight-co2", "mcm.interval_high"),
         ("jcgm102-9.4-resistance-reactance", "multivariate.mcm.r("),
         ("jcgm102-9.4-resistance-reactance-alternative", "multivariate.mcm.r(")]


def is_mc(what):
    return what.startswith("mcm.") or ".mcm" in what or "bootstrap" in what or "linear_pool" in what


def run(job):
    f, seed = job
    args = [EXE, "run", f, "--format", "json"] + ([] if seed is None else ["--seed", str(seed)])
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        return f, seed, None
    return f, seed, json.loads(r.stdout).get("checks", [])


# The projects with a seed-dependent check: every project is run with its own seed and with the seeds 101 and 102; a
# check is seed-dependent if its computed value differs between these runs or if it is a Monte Carlo value (`is_mc`;
# this includes the yes/no outcomes of the GUM validation, which must not change with the seed).
ALL = sorted(glob.glob("library/*/*.json"))
with ThreadPoolExecutor(max_workers=4) as ex:
    _probe = list(ex.map(run, [(f, s) for f in ALL for s in (None, 101, 102)]))
_seen = {}
for f, seed, checks in _probe:
    for c in checks or []:
        _seen.setdefault((f, c["what"]), []).append(c["computed"])
RULE = {k for k in _seen if is_mc(k[1])}
OTHER = {k for k, v in _seen.items() if not is_mc(k[1]) and len(set(map(repr, v))) > 1}
files = sorted({f for f, _ in RULE | OTHER})
N_ALL = len(_seen)

RAW = {}  # (file, what) -> {seed: computed}
YESNO = set()  # (file, what) of the yes/no outcomes of the comparison of the two methods
INCONCLUSIVE = {}  # (file, what) -> seeds with which the comparison showed neither outcome


def evaluate(seeds, keys):
    """Compare the checks in `keys` with their reference values for the given seeds."""
    todo = [(f, s) for f in files for s in seeds if (f, s) not in _done]
    with ThreadPoolExecutor(max_workers=4) as ex:
        for f, seed, checks in ex.map(run, todo):
            _done[(f, seed)] = checks
    ratios, fails, errors, by_value = [], [], 0, {}
    for f in files:
        for seed in seeds:
            checks = _done[(f, seed)]
            if checks is None:
                errors += 1
                continue
            for c in checks:
                if (f, c["what"]) not in keys:
                    continue
                RAW.setdefault((f, c["what"]), {})[seed] = c["computed"]
                if c["tolerance"] > 0:
                    q = abs(c["computed"] - c["expected"]) / c["tolerance"]
                else:  # a yes/no outcome (the GUM validation): no seed may give the opposite outcome
                    YESNO.add((f, c["what"]))
                    if c["computed"] is None:
                        # The trials of this seed do not decide the comparison: neither outcome, counted apart.
                        INCONCLUSIVE.setdefault((f, c["what"]), set()).add(seed)
                        q = 0.0
                    else:
                        q = 0.0 if c["computed"] == c["expected"] else float("inf")
                ratios.append(q)
                key = (Path(f).stem, c["what"])
                by_value[key] = max(by_value.get(key, 0.0), q)
                if q > 1:
                    fails.append((f, seed, c["what"], c["computed"], c["expected"], c["tolerance"], q))
    ratios.sort()
    return ratios, fails, errors, by_value


_done = {}


def summary(ratios, fails, errors, seeds, what="Monte Carlo values"):
    pct = lambda p: ratios[min(len(ratios) - 1, int(p * len(ratios)))]  # noqa: E731
    return [f"- comparisons: {len(ratios)} ({len(ratios) // len(seeds)} {what} × {len(seeds)} seeds); "
            f"runs that failed: {errors}",
            f"- |Δ|/tolerance: median {statistics.median(ratios):.3f}, 90 % {pct(0.9):.3f}, 99 % {pct(0.99):.3f}, "
            f"maximum {ratios[-1]:.3f}",
            f"- outside the tolerance: {len(fails)}"]


def fail_table(fails):
    if not fails:
        return []
    return (["", "| Project | Seed | Value | Computed | Reference | Tolerance | ∣Δ∣/tol |", "|---|---|---|---|---|---|---|"]
            + [f"| {Path(f).stem} | {s} | {w} | {c:.6g} | {e:.6g} | {t:.3g} | {q:.2f} |" for f, s, w, c, e, t, q in fails])


n_rule_files = len({f for f, _ in RULE})
ratios, fails, errors, _ = evaluate(SEEDS, RULE)
fr, ff, fe, fby = evaluate(FRESH, RULE)
lines = ["# Monte Carlo results under other seeds", "",
         "Written by `tools/research/mc_seeds.py`. Each of the " f"{n_rule_files} library projects with a Monte Carlo "
         f"check was run with the ten seeds {SEEDS.start}–{SEEDS.stop - 1} instead of its own, and every Monte Carlo "
         "result was compared with its reference value and tolerance.", ""]
lines += summary(ratios, fails, errors, SEEDS)
lines += ["", "The rule (D113): tolerance = max(documented tolerance, h + 5 s), the second term rounded up to two "
          "significant digits, where the documented tolerance is the one stated in the project before D112 (half a unit "
          "in the last printed digit and, for a reference that is itself a Monte Carlo or MCMC estimate, its sampling "
          "error), h is half a unit in the last digit of the reference value, at most the documented tolerance, and s is "
          "the standard deviation of the program's result over the project's own seed and the seeds 101–110 "
          "(`tools/research/mc_tolerances.py`, which also states which of the two terms is the larger). No term depends on the distance between the program's result and the "
          "reference value. Because the seeds 101–110 enter the tolerance, the run above is not a test of it; the test "
          "is the run with seeds that set no tolerance, below.", "",
          "History. D110: the first run of this test found 20 comparisons from 7 values outside their tolerance; their "
          "tolerances had been set from the program's own seed and were reset from eleven seeds. D112: a test with the "
          "seeds 201–210 found 31 comparisons outside tolerance, 24 of them from the Monte Carlo standard deviations and "
          "correlations of JCGM 102 9.4, whose inputs are t-distributed with ν = 3 (their sample standard deviations "
          "converge as M^(−1/3) and single seeds differ by a factor of two, D115), and 3 changes of the GUM validation "
          "outcome of NUM §10; these values were withdrawn "
          "as reference values (14 values, finding F102), and a rule that added the program's distance from the "
          "reference was applied to every value. D113: that distance term was removed (it lets any systematic "
          "difference pass); the GUM-5 Example 14 comparison of the Monte Carlo result with the printed GUM estimate, "
          "a different quantity, was withdrawn; and `--seed` now reaches the consensus bootstrap and the multicomponent "
          "risks, which earlier runs of this test had left at their own seed."]
lines += HISTORY_K14
lines += fail_table(fails)
lines += ["", "## Seeds not used to set any tolerance", "",
          "The same projects with the twenty seeds 201–210 and 301–310 (D112, D113), which were not used to set any "
          "tolerance:", ""]
lines += summary(fr, ff, fe, FRESH)
lines += ["", "The seven values whose tolerances were reset in D110 (largest |Δ|/tolerance over the twenty seeds):", "",
          "| Project | Value | max ∣Δ∣/tol |", "|---|---|---|"]
for stem, prefix in RESET:
    keys = sorted(k for k in fby if k[0] == stem and k[1].startswith(prefix))
    q = max((fby[k] for k in keys), default=float("nan"))
    if keys:
        lines.append(f"| {stem} | {', '.join(k[1] for k in keys)} | {q:.2f} |")
    else:
        why = "t₃ inputs" if stem.startswith("jcgm102") else "compared with the printed GUM estimate"
        lines.append(f"| {stem} | {prefix} | withdrawn as reference values ({why}) |")
lines += fail_table(ff)

# Three further blocks of twenty seeds, and the seed-dependent values that were not given the rule (D143).
blocks = [("201–210, 301–310", FRESH)] + [(f"{b.start}–{b.stop - 1}", b) for b in FURTHER]
rows, all_fails = [], []
tot = {"rule": [0, 0], "other": [0, 0]}
for label, seeds in blocks:
    r1, f1, e1, _ = evaluate(seeds, RULE)
    r2, f2, e2, _ = evaluate(seeds, OTHER)
    rows.append(f"| {label} | {len(f1)} / {len(r1)} | {max(r1):.2f} | {len(f2)} / {len(r2)} | {max(r2):.2f} |")
    for key, f_, r_ in (("rule", f1, r1), ("other", f2, r2)):
        tot[key][0] += len(f_)
        tot[key][1] += len(r_)
    all_fails += [(x, "rule") for x in f1] + [(x, "other") for x in f2]
other_files = sorted({f for f, _ in OTHER})
both = sorted({f for f, _ in OTHER} & {f for f, _ in RULE})
lines += ["", "## Further seeds, and the other seed-dependent values", "",
          f"Besides the {len(RULE)} Monte Carlo values above, {len(OTHER)} recorded values of {len(other_files)} projects "
          "depend on the seed: intervals of the consensus bootstrap, expanded uncertainties of degrees of equivalence "
          "(leave-one-out, bilateral, and those of the Bayesian model) and multicomponent risks. Until D157 their tolerances were those set in the projects from the sampling "
          "error of the reference and of the program (D89 to D93), and 14 of their 3360 comparisons with the eighty "
          "seeds below lay outside (largest ∣Δ∣/tolerance 1.27, D143). In D157 the rule above was applied to them as "
          "well: `mc_tolerances.py` takes every recorded value whose result changes with the seed, and the rule set "
          "12 of these 42 tolerances larger than the one stated in the project (the others were already the larger "
          "term). None of the eighty seeds enters a tolerance. "
          f"{len(both)} of these projects also hold Monte Carlo values, so that {len(files)} projects have a "
          "seed-dependent value. The table counts the comparisons outside the tolerance in the twenty seeds above and "
          "in three further blocks of twenty seeds, for the two sets separately. A seed gives the same random stream "
          "in every project, so the comparisons of one seed are not independent trials.", "",
          "| Seeds | Monte Carlo values: outside / comparisons | largest ∣Δ∣/tol | Other seed-dependent values: outside / comparisons | largest ∣Δ∣/tol |",
          "|---|---:|---:|---:|---:|"]
lines += rows
lines += [f"| all eighty seeds | {tot['rule'][0]} / {tot['rule'][1]} | | {tot['other'][0]} / {tot['other'][1]} | |"]
# How many of the values under the rule are distinct sequences of results.
seq = {}
flags = 0
for k in sorted(RULE):
    v = RAW.get(k, {})
    series = tuple(repr(v[s]) for s in sorted(v))
    if k in YESNO:
        flags += len(set(series)) == 1
        continue
    seq.setdefault(series, []).append(k)
dup = sum(len(v) - 1 for v in seq.values())
n_all_seeds = len(SEEDS) + sum(len(b) for _, b in blocks)
opposite = [x for x, _ in all_fails if x[5] == 0] + [x for x in fails if x[5] == 0]
lines += ["", f"Of the {len(RULE)} Monte Carlo values, {len(YESNO)} are yes/no outcomes of the comparison of the "
          f"two methods (the validation of the GUM uncertainty framework), and {dup} of the others carry exactly the "
          "same sequence of results as another value (the same Monte Carlo sample in a variant of the project): "
          f"{len(seq)} sequences are distinct.", "",
          f"The yes/no outcomes over all {n_all_seeds} seeds (101–110 and the eighty above). The comparison has three "
          "outcomes: the interval is validated, it is not, or the trials do not decide (`validation-verdicts.md`); the "
          "third matches neither recorded outcome and is counted here, not among the comparisons outside the "
          f"tolerance. {flags} of the {len(YESNO)} outcomes were the recorded one with every seed"
          + ("; no seed gave the opposite of a recorded outcome." if not opposite else
             f"; {len(opposite)} comparisons gave the opposite of the recorded outcome (in the tables above).")]
if INCONCLUSIVE:
    lines += ["", "The outcomes for which the trials of some seeds did not decide:", "",
              f"| Project | Value | Recorded outcome | Undecided, of {n_all_seeds} seeds | Seeds |", "|---|---|---|---:|---|"]
    for (f, w), seeds in sorted(INCONCLUSIVE.items()):
        e = next(c["expected"] for c in _done[(f, min(seeds))] if c["what"] == w)
        lines.append(f"| {Path(f).stem} | {w} | {'validated' if e == 1 else 'not validated'} | {len(seeds)} | "
                     f"{', '.join(map(str, sorted(seeds)))} |")
    lines += ["", "With the project's own seed each of these comparisons gives the recorded outcome (`kapsam check`). "
              "They stay reference values: a comparison that the trials do not decide does not contradict the "
              "recorded outcome, and a recorded outcome is withdrawn where seeds give both outcomes (D112)."]
if all_fails:
    lines += ["", "Comparisons outside the tolerance in the eighty seeds:", "",
              "| Project | Seed | Value | Set | Computed | Reference | Tolerance | ∣Δ∣/tol |", "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {Path(f).stem} | {s} | {w} | {'Monte Carlo value' if k == 'rule' else 'other'} | {c:.6g} | {e:.6g} | {t:.3g} | {q:.2f} |"
              for (f, s, w, c, e, t, q), k in sorted(all_fails, key=lambda x: (x[0][1], x[0][0], x[0][2]))]
# The other seed-dependent values that were outside their tolerance, by value (D143).
by_other = {}
for (f, s, w, c, e, t, q), k in all_fails:
    if k == "other":
        n, m = by_other.get((f, w, e, t), (0, 0.0))
        by_other[(f, w, e, t)] = (n + 1, max(m, q))
n_seeds = sum(len(b) for _, b in blocks)
if by_other:
    lines += ["", "The other seed-dependent values with a comparison outside the tolerance; the mean and the standard "
              f"deviation are those of the program's result over the {n_seeds} seeds:", "",
              f"| Project | Value | Reference ± tolerance | Outside, of {n_seeds} seeds | largest ∣Δ∣/tol | "
              "(mean − reference)/tol | s.d./tol |", "|---|---|---|---:|---:|---:|---:|"]
    for (f, w, e, t), (n, m) in sorted(by_other.items()):
        v = list(RAW[(f, w)].values())
        lines.append(f"| {Path(f).stem} | {w} | {e:.9g} ± {t:.3g} | {n} | {m:.2f} | "
                     f"{(statistics.mean(v) - e) / t:+.2f} | {statistics.stdev(v) / t:.2f} |")
    lines += ["", "The interval endpoints of the DerSimonian–Laird bootstrap in the projects of Koepke et al. (2017) are "
              "derived values: they are compared with an independent NumPy bootstrap of 10⁵ replicates "
              "(`tools/research/consensus/koepke2017.py`), not with a printed interval (the project of G states the "
              "printed interval, which has fewer digits, separately; the two half-life projects record none). Such a "
              "reference is one sample estimate, rounded to its last digit; "
              "the last two columns give the distance of the program's mean from it and the program's seed-to-seed "
              "standard deviation in units of the tolerance. The references were not changed after these runs "
              "(D142); the tolerances are those of the rule (D157), which no seed of these runs enters."]
lines += ["", "The other seed-dependent values:", "", "| Project | Values |", "|---|---|"]
for f in other_files:
    lines.append(f"| {Path(f).stem} | {', '.join(sorted(w for g, w in OTHER if g == f))} |")
Path(_args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
