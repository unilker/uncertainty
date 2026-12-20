#!/usr/bin/env python3
"""Coverage of the Rust code by the test suite (`cargo test`), per crate and per file.

Runs `cargo llvm-cov` (needs the cargo-llvm-cov subcommand and the llvm-tools component of the toolchain) and writes
docs/research/test-coverage.md. Coverage says which lines the tests execute; it does not say that the results on those
lines are right. That is what the reference values of the library, the closed-form tests
(core/tests/analytical_*.rs) and the tests of invalid and degenerate input (project/tests/robustness.rs) are for.

The measurement is made with incremental compilation on (CARGO_INCREMENTAL=1, whatever the environment says).
With it off, as the continuous-integration runners set it, the compiler inlines small functions of the engine into
the programs that call them and compiles no copy of them in the library; the report tool then cannot match the
records of those functions with the profile, warns "N functions have mismatched data" and counts lines that the
tests execute as not executed (research log, D146). The script stops with status 1 if the report tool gives that
warning. What counts as a line and as a region is decided by the compiler, so the record states the versions it was
measured with.

Usage: test_coverage.py [--json FILE [--rustc TEXT]] [--min-core PERCENT] [--out FILE]
  --json FILE   read the summary written by `cargo llvm-cov --workspace --json --summary-only` instead of running it
  --rustc TEXT  with --json: the output of `rustc --version` of the compiler the summary was made with
  --min-core P  exit with status 1 if the line coverage of the numerical engine (core/) is below P per cent
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CRATES = [
    ("core", "numerical engine: every evaluation method"),
    ("project", "project files, comparison with reference values, reports, workbooks"),
    ("ffi", "interface to the application"),
    ("cli", "command line"),
]
NOTES = {
    "cli/src/main.rs": "run by the continuous-integration jobs that call the binary, not by `cargo test`",
    "project/src/workbook/precision.rs": "workbook export; recomputed with LibreOffice in the `spreadsheets` job",
    "project/src/workbook/proficiency.rs": "workbook export; recomputed with LibreOffice in the `spreadsheets` job",
    "project/src/workbook/topdown.rs": "workbook export; recomputed with LibreOffice in the `spreadsheets` job",
}


def pct(covered, count):
    return "—" if count == 0 else f"{100 * covered / count:.1f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--rustc")
    ap.add_argument("--min-core", type=float)
    ap.add_argument("--out", default="docs/research/test-coverage.md")
    a = ap.parse_args()
    if a.json:
        data = json.loads(Path(a.json).read_text())
        rustc, how = a.rustc, ""
    else:
        env = dict(os.environ, CARGO_INCREMENTAL="1")
        cmd = ["cargo", "llvm-cov", "--workspace", "--json", "--summary-only"]
        run = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if run.returncode != 0:
            sys.stderr.write(run.stderr[-4000:])
            return run.returncode
        mismatched = re.search(r"(\d+) functions have mismatched data", run.stderr)
        if mismatched:
            print(
                f"the report tool could not match {mismatched.group(1)} functions with the profile; "
                "lines that the tests execute would count as not executed",
                file=sys.stderr,
            )
            return 1
        data = json.loads(run.stdout)
        version = subprocess.run(["rustc", "--version"], check=True, capture_output=True, text=True, env=env)
        rustc, how = version.stdout.strip(), ", with incremental compilation on"
    tool = data.get("cargo_llvm_cov", {}).get("version")
    measured = " and ".join(x for x in [rustc, f"cargo-llvm-cov {tool}" if tool else None] if x)
    measured = f"Measured with {measured}{how}." if measured else "The versions of the tools were not recorded."
    root = Path.cwd().resolve()
    files = []
    for f in data["data"][0]["files"]:
        name = str(Path(f["filename"]).resolve().relative_to(root))
        s = f["summary"]
        files.append((name, s["lines"], s["functions"], s["regions"]))
    files.sort()

    def total(rows, k):
        return sum(r[k]["covered"] for r in rows), sum(r[k]["count"] for r in rows)

    out = [
        "# Test coverage",
        "",
        "Written by `tools/research/test_coverage.py` from `cargo llvm-cov --workspace` (source-based coverage of the",
        "Rust toolchain): the share of lines, functions and regions that `cargo test` executes. A region is a",
        "piece of code without internal branching, so region coverage is the nearest of the three to branch coverage.",
        "",
        "Coverage shows which code the tests reach, not that its results are right. The results are tested against",
        "the reference values of the example library (`project/tests/library.rs`), against closed-form distributions",
        "and moments (`core/tests/analytical_mcm.rs`, `core/tests/analytical_gum.rs`,",
        "`docs/research/analytical-mc.md`), and against invalid and degenerate input",
        "(`project/tests/robustness.rs`, `docs/research/robustness.md`).",
        "",
        measured,
        "What counts as a line and as a region is decided by the compiler, so the figures of two versions of the",
        "compiler differ in the last digits. With incremental compilation off the report counts lines that the tests",
        "execute as not executed; the script stops if the report tool warns of it (research log, D146).",
        "",
        "## By crate",
        "",
        "| Crate | Content | Lines | Line coverage / % | Function coverage / % | Region coverage / % |",
        "|---|---|---:|---:|---:|---:|",
    ]
    core_lines = None
    for crate, what in CRATES:
        rows = [(n, l, f, r) for n, l, f, r in files if n.startswith(crate + "/")]
        lc, ln = total([{"l": r[1]} for r in rows], "l")
        fc, fn = total([{"f": r[2]} for r in rows], "f")
        rc, rn = total([{"r": r[3]} for r in rows], "r")
        if crate == "core":
            core_lines = 100 * lc / ln
        out.append(f"| `{crate}` | {what} | {ln} | {pct(lc, ln)} | {pct(fc, fn)} | {pct(rc, rn)} |")
    lc, ln = total([{"l": r[1]} for r in files], "l")
    fc, fn = total([{"f": r[2]} for r in files], "f")
    rc, rn = total([{"r": r[3]} for r in files], "r")
    out.append(f"| all | | {ln} | {pct(lc, ln)} | {pct(fc, fn)} | {pct(rc, rn)} |")
    all_lines = pct(lc, ln)
    tested = [r for r in files if r[0] not in NOTES]
    lc, ln = total([{"l": r[1]} for r in tested], "l")
    fc, fn = total([{"f": r[2]} for r in tested], "f")
    rc, rn = total([{"r": r[3]} for r in tested], "r")
    out += [
        f"| all without the files tested outside `cargo test` | | {ln} | {pct(lc, ln)} | {pct(fc, fn)} | {pct(rc, rn)} |",
        "",
        "The command line and three of the workbook exporters are exercised by the continuous-integration jobs that",
        "run the binary (`standalone`, `spreadsheets`: every exported workbook is recalculated with LibreOffice and",
        "compared with the program) and not by `cargo test`; they count as uncovered here.",
        "",
        "## By file",
        "",
        "| File | Lines | Line coverage / % | Function coverage / % | Region coverage / % | Remark |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for n, l, f, r in files:
        out.append(
            f"| `{n}` | {l['count']} | {pct(l['covered'], l['count'])} | {pct(f['covered'], f['count'])} "
            f"| {pct(r['covered'], r['count'])} | {NOTES.get(n, '')} |"
        )
    Path(a.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"core: {core_lines:.1f} % of lines; all: {all_lines} %; written {a.out}")
    print(measured)
    if a.min_core is not None and core_lines < a.min_core:
        print(f"line coverage of core/ is below {a.min_core} %", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
