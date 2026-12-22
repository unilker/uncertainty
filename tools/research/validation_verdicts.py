#!/usr/bin/env python3
"""The verdict of the validation of JCGM 101:2008, clause 8, for every project of the library that has one.

    python3 tools/research/validation_verdicts.py [--bin PATH] [--out FILE] [--check]

Runs the program on every project of `library/` whose result carries the object `validation` (a measurement model
with one output quantity, evaluated with the GUM uncertainty framework and with the Monte Carlo method), once as
the project is recorded and once with each of five other seeds (`--seed`), and writes
docs/research/validation-verdicts.md: the verdict of each run, the largest endpoint difference and twice the
largest standard error of a Monte Carlo endpoint, both in units of the numerical tolerance δ, and whether the GUM
result carries a warning other than that of the validation. The counts of the record are those quoted in the user
guide (4.4). With `--check` nothing is written; the script fails if the record differs from what it would write
(the line that names the build is not compared, and d/δ and 2s/δ may differ by one unit of their last digit).

The runs are deterministic: the same build gives the same record again.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SEEDS = [101, 102, 103, 104, 105]
MARK = {"validated": "V", "not_validated": "N", "inconclusive": "?"}
OWN = ("not_validated", "validation_inconclusive")


def run(exe, path, seed):
    cmd = [exe, "run", path, "--format", "json"] + (["--seed", str(seed)] if seed is not None else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=3600, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(f"{path}: exit status {r.returncode}: {r.stderr.strip()[:300]}")
    d = json.loads(r.stdout)
    v = d.get("validation")
    if not v:
        return None
    warnings = [w["code"] for w in (d.get("gum") or {}).get("warnings", [])]
    return v, d["mcm"]["trials"], d["mcm"]["seed"], [w for w in warnings if w not in OWN]


def one(args):
    exe, path = args
    first = run(exe, path, None)
    if first is None:
        return None
    if first[2] in SEEDS:
        sys.exit(f"{path}: the recorded seed {first[2]} is one of the other seeds of this script")
    return path, first, [run(exe, path, s)[0]["verdict"] for s in SEEDS]


def same(recorded, text):
    """Equal but for the line that names the build and one unit of the last digit of d/δ and 2s/δ, which another
    mathematical library may give."""
    a, b = ([line for line in t.splitlines() if not line.startswith("Program: ")] for t in (recorded, text))
    if len(a) != len(b):
        return False
    for x, y in zip(a, b):
        if x == y:
            continue
        p, q = x.split("|"), y.split("|")
        if len(p) != 10 or len(q) != 10 or p[:6] + p[8:] != q[:6] + q[8:]:
            return False
        if any(abs(float(p[i]) - float(q[i])) > 0.0101 for i in (6, 7)):
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bin", default=os.path.join(ROOT, "target", "release", "kapsam"))
    ap.add_argument("--out", default=os.path.join(ROOT, "docs", "research", "validation-verdicts.md"))
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = sorted(glob.glob(os.path.join(ROOT, "library", "*", "*.json")), key=os.path.basename)
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as ex:
        rows = [r for r in ex.map(one, [(a.bin, os.path.relpath(f, ROOT)) for f in files]) if r]
    version = subprocess.run([a.bin, "--version"], capture_output=True, text=True).stdout.splitlines()[0].strip()
    at = Counter(r[1][0]["verdict"] for r in rows)
    changing = [r for r in rows if len({r[1][0]["verdict"], *r[2]}) > 1]
    opposite = [r for r in changing if {"validated", "not_validated"} <= {r[1][0]["verdict"], *r[2]}]
    alone = [r for r in rows if r[1][0]["verdict"] == "not_validated" and not r[1][3]]
    md = ["# Verdicts of the validation of the GUM result by the Monte Carlo method", "",
          "Written by `tools/research/validation_verdicts.py`; nothing below is typed by hand. For every project of "
          "the library whose result has a validation (JCGM 101:2008, clause 8: one output quantity, the GUM "
          "uncertainty framework and the Monte Carlo method) the program was run as the project is recorded and "
          f"with the seeds {', '.join(map(str, SEEDS))}. The verdict is *validated* (V) when both endpoint "
          "differences are within the numerical tolerance δ, *not validated* (N) when one exceeds it by more than "
          "twice the standard error of the Monte Carlo endpoint, and *inconclusive* (?) otherwise (user guide, 4.4).",
          "", f"Program: `{version}`.", "",
          f"- projects with a validation: {len(rows)}",
          f"- at the recorded seed: validated {at['validated']}, not validated {at['not_validated']}, "
          f"inconclusive {at['inconclusive']}",
          f"- not validated at the recorded seed without any other warning of the GUM result: {len(alone)}",
          f"- the same verdict with all six seeds: {len(rows) - len(changing)}; changing: {len(changing)}",
          f"- changing between validated and not validated: {len(opposite)}", "",
          "d/δ is the larger of the two endpoint differences and 2s/δ twice the larger standard error of a Monte "
          "Carlo endpoint, both at the recorded seed and in units of δ.", "",
          "| Project | n_dig | Trials | Recorded seed | Other seeds | d/δ | 2s/δ | Other warnings |",
          "|---|---:|---:|:---:|:---:|---:|---:|---|"]
    for path, (v, trials, _seed, other), verdicts in rows:
        s = max(v.get("s_low") or 0.0, v.get("s_high") or 0.0)
        md.append(f"| `{os.path.basename(path)[:-5]}` | {v['ndig']} | {trials} | {MARK[v['verdict']]} | "
                  f"{''.join(MARK[x] for x in verdicts)} | {max(v['d_low'], v['d_high']) / v['tolerance']:.2f} | "
                  f"{2 * s / v['tolerance']:.2f} | {', '.join(f'`{w}`' for w in dict.fromkeys(other))} |")
    text = "\n".join(md) + "\n"
    summary = (f"{len(rows)} projects: validated {at['validated']}, not validated {at['not_validated']} "
               f"({len(alone)} without another warning), inconclusive {at['inconclusive']}; changing {len(changing)}, "
               f"between validated and not validated {len(opposite)}")
    if a.check:
        with open(a.out, encoding="utf-8") as f:
            recorded = f.read()
        if not same(recorded, text):
            sys.exit(f"{a.out} is out of date ({summary})")
    else:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)
    print(summary)


if __name__ == "__main__":
    main()
