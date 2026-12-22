"""Origin of every recorded reference value of the library (D139): one row per value with the project, the name
of the check, the class of origin and its basis. Writes docs/research/target-origins.tsv and target-origins.md.

    cargo build --release -p uncertainty-cli
    python3 tools/research/target_origins.py [--exe target/release/kapsam] [--check]

Classes of origin:

* printed in the source: the number is printed in the cited document (or is a printed number in another unit);
* independent script: computed from the data of the source by a script of this repository that does not call the
  program (a research script, a generator, `validation/reference_values.py`);
* program first, then script: recorded from the program's own result and reproduced afterwards by such a script;
* external program: the output of another program;
* origin open: none of these can be shown.

The class of a value is taken from the first matching rule of the hand-kept file
`tools/research/target-origins-rules.tsv`. A value without a rule is "printed in the source" if the reference
statement of its project names only printed values (`tools/research/sources.py`, `reference_basis`); a value of a
project whose statement names a recomputation must have a rule.

The script fails (exit status 1) unless

* the number of rows equals the number of checks the program executes and the number of reference values recorded
  in the project files, project by project (the recorded values are counted here from the JSON files, without the
  program);
* every value of a project with a recomputation in its statement has a rule, every rule is used, and every script a
  rule names exists.

With `--check` nothing is written; the script also fails if the two output files differ from what it would write.
"""
import argparse
import fnmatch
import glob
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sources import reference_basis  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--exe", default="target/release/kapsam")
ap.add_argument("--check", action="store_true")
args = ap.parse_args()

RULES_FILE = "tools/research/target-origins-rules.tsv"
TSV, MD = "docs/research/target-origins.tsv", "docs/research/target-origins.md"
CLASSES = {"printed": "printed in the source", "script": "independent script",
           "program-script": "program first, then script", "external": "external program", "open": "origin open"}
MIXED = "partly or wholly an independent recomputation"
SHORT = {"printed values": "printed", "printed values, some of them Monte Carlo or MCMC estimates": "printed, some MC",
         MIXED: "recomputation named"}


def recorded(node, path="expected"):
    """Paths of the reference values recorded under `expected`: a number with a tolerance, a yes/no value or a
    bare number; `reference` is the statement, `level` identifies a level, and strings are identifiers."""
    if isinstance(node, bool):
        return [path]
    if isinstance(node, (int, float)):
        return [] if path.endswith(".level") else [path]
    if isinstance(node, list):
        return [p for i, v in enumerate(node) for p in recorded(v, f"{path}[{i}]")]
    if isinstance(node, dict):
        if "tolerance" in node and isinstance(node.get("value"), (int, float)):
            return [path]
        return [p for k, v in node.items() if not (path == "expected" and k == "reference")
                for p in recorded(v, f"{path}.{k}")]
    return []


def run(f):
    r = subprocess.run([args.exe, "run", f, "--format", "json"], capture_output=True, text=True)
    return f, (json.loads(r.stdout).get("checks", []) if r.returncode == 0 else None)


rules = []
for n, line in enumerate(Path(RULES_FILE).read_text(encoding="utf-8").splitlines(), 1):
    if not line.strip() or line.startswith("#") or line.startswith("project\t"):
        continue
    cells = line.split("\t")
    if len(cells) != 5 or cells[2] not in CLASSES:
        sys.exit(f"{RULES_FILE}:{n}: five tab-separated cells and a known class are needed")
    rules.append({"line": n, "project": cells[0], "what": re.compile(cells[1]), "origin": cells[2], "where": cells[3],
                  "basis": cells[4], "used": 0})

errors = []
for r in rules:
    if r["origin"] in ("script", "program-script"):
        errors += [f"{RULES_FILE}:{r['line']}: {w} does not exist" for w in r["where"].split("; ") if not Path(w).is_file()]
    elif r["origin"] == "external" and not r["where"]:
        errors.append(f"{RULES_FILE}:{r['line']}: an external program needs its name and version")

files = sorted(glob.glob("library/*/*.json"))
with ThreadPoolExecutor(max_workers=4) as ex:
    results = dict(ex.map(run, files))

rows = []
n_recorded = n_executed = 0
per_project = {}
for f in files:
    project = json.loads(Path(f).read_text(encoding="utf-8"))
    stem = Path(f).stem
    paths = recorded(project.get("expected", {}))
    checks = results[f]
    if checks is None:
        errors.append(f"{stem}: the program failed")
        continue
    n_recorded += len(paths)
    n_executed += len(checks)
    if len(paths) != len(checks):
        errors.append(f"{stem}: {len(paths)} reference values recorded, {len(checks)} checks executed")
    statement = reference_basis(project) if paths else ""
    per_project[stem] = (statement, len(checks))
    for c in checks:
        rule = next((r for r in rules if fnmatch.fnmatchcase(stem, r["project"]) and r["what"].fullmatch(c["what"])), None)
        if rule:
            rule["used"] += 1
            origin, where, basis = rule["origin"], rule["where"], rule["basis"]
        elif statement == MIXED:
            errors.append(f"{stem}: {c['what']} has no rule (the reference statement names a recomputation)")
            continue
        else:
            origin, where, basis = "printed", "", "reference statement of the project"
        rows.append({"project": stem, "what": c["what"], "value": c["expected"], "tolerance": c["tolerance"],
                     "origin": origin, "where": where, "basis": basis, "statement": statement})
errors += [f"{RULES_FILE}:{r['line']}: the rule matches no value" for r in rules if not r["used"]]
if not (len(rows) == n_executed == n_recorded):
    errors.append(f"rows {len(rows)}, checks executed {n_executed}, reference values recorded {n_recorded}: not equal")
if errors:
    print("\n".join(errors))
    sys.exit(1)


def num(v):
    return f"{v:.12g}"


tsv = ["project\tvalue\treference\ttolerance\torigin\twhere\tbasis\treference statement of the project"]
tsv += ["\t".join([r["project"], r["what"], num(r["value"]), num(r["tolerance"]), CLASSES[r["origin"]], r["where"],
                   r["basis"], SHORT[r["statement"]]]) for r in rows]

by_origin = Counter(r["origin"] for r in rows)
by_cell = Counter((r["statement"], r["origin"]) for r in rows)
projects_by_statement = Counter(s for s, n in per_project.values() if n)
values_by_statement = Counter()
for s, n in per_project.values():
    values_by_statement[s] += n
n_with = sum(1 for s, n in per_project.values() if n)

md = ["# Origin of the reference values", "",
      "Written by `tools/research/target_origins.py` from the project files, the program's checks and the hand-kept "
      "rules of `tools/research/target-origins-rules.tsv`; the rows are in `target-origins.tsv` (one row per recorded "
      "reference value: project, name of the check, value, tolerance, class of origin, script or program, basis).", "",
      f"- library projects: {len(files)}, of them with reference values: {n_with}",
      f"- reference values recorded in the project files: {n_recorded}",
      f"- checks executed by the program: {n_executed}",
      f"- rows of the table: {len(rows)}", "",
      "The script fails unless these three numbers are equal in every project.", "",
      "## Classes of origin", "",
      "| Class | Values | Projects |", "|---|---:|---:|"]
for k, name in CLASSES.items():
    md.append(f"| {name} | {by_origin[k]} | {len({r['project'] for r in rows if r['origin'] == k})} |")
md += [f"| all | {len(rows)} | {n_with} |", "",
       "*Printed in the source*: the number is printed in the cited document, or is a printed number in another "
       "unit or form (a percentage, a factor 10ⁿ, the complement 1 − x, a pair a ± b). A number that is recorded "
       "with more digits than the document prints, or that follows from printed numbers by arithmetic (a square "
       "root, half the width of an interval, a mean), is not printed. *Independent script*: computed from the data "
       "of the source by a script of this repository that does not call the program. *Program first, then script*: "
       "the value was recorded from the program's own result and a script that does not call the program reproduces "
       "it; such a value was not independent when it was recorded. *External program*: the output of another "
       "program. *Origin open*: none of these can be shown.", "",
       "What the classes rest on. For a value without a rule the class \"printed in the source\" rests on the reference "
       "statement of its project. The rules were written from the reference statements and notes of the projects, "
       "the generators and the research scripts, from scans of the statements (reference values with seven or more "
       "significant digits; statements with a word of derivation; statements that show a number with fewer digits "
       "than the record holds), and from a search of the documents themselves: `tools/research/printed_digits.py` "
       "looks for each printed value in the text of the document its project cites, and `printed-digits.md` gives "
       "the result, the documents searched and the groups of projects whose documents were not searched. For the "
       "latter the class rests on the reference statement alone. The yes/no values and counts are classed like the "
       "other values. The scripts named in the rules were run for this table where the next sections say so; for "
       "the other rules the script named is the place of the computation as the project states it.", "",
       "## The classifier of reference statements and the classes of origin", "",
       "`tools/research/sources.py` (`reference_basis`) reads the reference statement of a project and puts the "
       "project, with all its values, into one of three classes. The table sets these classes against the origin of "
       "the single values.", "",
       "| Reference statement of the project | Projects | Values | printed in the source | independent script | "
       "program first, then script | external program | origin open |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
order = ["printed values", "printed values, some of them Monte Carlo or MCMC estimates", MIXED]
for s in order:
    md.append(f"| {s} | {projects_by_statement[s]} | {values_by_statement[s]} | "
              + " | ".join(str(by_cell[(s, k)]) for k in CLASSES) + " |")
md.append(f"| all | {n_with} | {len(rows)} | " + " | ".join(str(by_origin[k]) for k in CLASSES) + " |")
n_printed_stmt = values_by_statement[order[0]] + values_by_statement[order[1]]
derived_in_printed = [r for r in rows if r["statement"] != MIXED and r["origin"] != "printed"]
printed_in_mixed = [r for r in rows if r["statement"] == MIXED and r["origin"] == "printed"]
md += ["", f"The two classes of printed statements hold {n_printed_stmt} values, the class that names a recomputation "
       f"{values_by_statement[MIXED]}. These are counts of projects' statements, not of origins: "
       f"{len(derived_in_printed)} values of {len({r['project'] for r in derived_in_printed})} projects with a printed "
       f"statement are not printed in the source, and {len(printed_in_mixed)} values of "
       f"{len({r['project'] for r in printed_in_mixed})} projects whose statement names a recomputation are printed. "
       f"By origin, {by_origin['printed']} of the {len(rows)} values are printed in the source and "
       f"{len(rows) - by_origin['printed']} are not.",
       "", "History of the statement counts. v0.1.5: 205 projects with 1217 values, 21 with 147 and 58 with 477 "
       "(1364 and 477 of 1841). D137 withdrew one value of `nist-tn1900-e11-step-attenuator` (printed statement, "
       "some Monte Carlo) and one of `nicob-pcb28-sediment-degrees-of-freedom` (recomputation named); D138 changed a "
       "value, not a count. No project changed its class."]


def table(title, intro, sel):
    out = ["", f"## {title}", "", intro, "", "| Project | Values | Class | Script or program | Basis |", "|---|---|---|---|---|"]
    groups = defaultdict(list)
    for r in sel:
        groups[(r["project"], r["origin"], r["where"], r["basis"])].append(r["what"])
    for (project, origin, where, basis), whats in sorted(groups.items()):
        names = ", ".join(f"`{w}`" for w in whats) if len(whats) <= 4 else f"{len(whats)} values: " + ", ".join(
            f"`{w}`" for w in whats[:2]) + ", …"
        cell = "; ".join(f"`{w}`" for w in where.split("; ")) if origin in ("script", "program-script") else where
        out.append(f"| {project} | {names} | {CLASSES[origin]} | {cell} | {basis} |")
    return out


first = [r for r in rows if r["origin"] in ("program-script", "external")]
md += table("Values recorded from the program or from another program",
            f"{sum(1 for r in first if r['origin'] == 'program-script')} values were recorded from the program's own "
            "result and are reproduced by a script that does not call it; "
            f"{sum(1 for r in first if r['origin'] == 'external')} values are the output of Suncal 1.7.1. "
            "The three scripts and Suncal 1.7.1 were run for this table: `e33_wtls.py` and `e33_propagation.py --check` "
            "give the eleven values of EMUE E3.3 within their tolerances (the fit to all printed digits, the "
            "uncertainties to five digits, a difference of the step of the central differences); `ex4_composition.py` "
            "gives the nineteen values of GUM-5 Example 4 to the digits it prints; `suncal.risk` of Suncal 1.7.1 gives "
            "the guard-band factors and risks to the seventeen digits recorded, and `tur_risks.py` to ten.", first)
md += table("Values without a shown origin",
            "These values are neither printed in the source nor reproduced by a script of the repository.",
            [r for r in rows if r["origin"] == "open"])
md += table("Values of projects with a printed statement that are not printed in the source",
            "`tools/research/derived_values.py --check` recomputes the values it is named for and compares them with "
            "the recorded values and tolerances; it was run for this table and all its values agree.",
            [r for r in derived_in_printed if r["origin"] == "script"])
md += table("Values computed by a script in projects whose statement names a recomputation",
            "The script named is the place of the computation as the project states it. Run for this table: "
            "`derived_values.py --check`, `e38_permeation.py`, `koepke2017.py`, `isrd06_bounded.py`, `ex12_posterior.py`, "
            "`odr_check.py` and `c1_standalone.py`, each of which gives the recorded values it is named for; the stored "
            "results of `validation/reference_values.py` and `nicob_doe.py` (`reference_values.json`, `nicob_doe.json`) "
            "hold the recorded values. The generators named were not run one by one for this table; "
            "`tools/research/generator_check.py` compares what every generator writes with the library.",
            [r for r in rows if r["statement"] == MIXED and r["origin"] == "script"])
md += ["", "## Scripts and the number of values they are named for", "", "| Script or program | Values |", "|---|---:|"]
per_where = Counter()
for r in rows:
    if r["where"]:
        for w in r["where"].split("; "):
            per_where[w] += 1
md += [f"| `{w}` | {n} |" if "/" in w else f"| {w} | {n} |" for w, n in sorted(per_where.items())]
md += ["", "A value with two scripts is counted for both."]

out_tsv, out_md = "\n".join(tsv) + "\n", "\n".join(md) + "\n"
if args.check:
    stale = [p for p, t in ((TSV, out_tsv), (MD, out_md)) if not Path(p).is_file() or Path(p).read_text(encoding="utf-8") != t]
    if stale:
        sys.exit("out of date: " + ", ".join(stale))
else:
    Path(TSV).write_text(out_tsv, encoding="utf-8")
    Path(MD).write_text(out_md, encoding="utf-8")
print(f"{len(rows)} rows = {n_executed} checks executed = {n_recorded} reference values recorded; "
      + ", ".join(f"{CLASSES[k]} {by_origin[k]}" for k in CLASSES))
