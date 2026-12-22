"""What the generators write, set against the library (D141). Writes docs/research/generator-check.md.

    python3 tools/research/generator_check.py [--check] [--keep DIR]

The JSON files of `library/` are the maintained source (tools/generators/README.md); the generators in
`tools/generators` wrote them and are kept so that every number can be traced. This script shows how far the two
agree. It copies `tools/` and the two test files that a generator reads into a temporary directory with an empty
library, runs every generator there (the working tree is not touched) and classes every library file (and the two
projects of `laboratory/`, which one generator writes):

* identical: the generator writes the file byte for byte;
* text: only texts differ (titles, explanations, notes, the reference statement);
* tolerance: the same reference values, one or more with another tolerance;
* set: reference values that only the library or only the generator has;
* model: the model, the data or the settings of the analysis differ;
* not generated: no generator writes the file.

A file with several kinds of difference is counted under the last that applies in the order text, model, tolerance,
set; the table of the output names every kind.

The script fails (exit status 1) if

* a generator ends with an error;
* a reference value that the library and the generator both have differs;
* a tolerance differs for a value that is not seed-dependent (a Monte Carlo or bootstrap value by its name, or a
  value listed in `tools/research/mc-documented-tolerances.tsv`), or the generator's tolerance is the wider one.
  The tolerances of the seed-dependent values in the library follow the rule of D113
  (`tools/research/mc_tolerances.py --write`: the larger of the documented tolerance and h + 5 s over eleven seeds);
  a generator writes the documented tolerance, the first term of that rule.

With `--check` nothing is written; the script also fails if the output file differs from what it would write.
`--keep DIR` leaves the generated library in DIR.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--check", action="store_true")
ap.add_argument("--keep")
args = ap.parse_args()

OUT = "docs/research/generator-check.md"
# Every script of tools/generators with its arguments, in an order in which a generator that reads a library file
# (iupac2024.py reads the EA-4/02 S2 project) finds it. Three of them are cross-checks and write no project.
ORDER = ["gen_library.py library", "gen_topdown.py library", "tn1900.py", "num.py", "iso13528.py", "iso13528b.py",
         "iso21748.py", "iso5725.py", "iso5725_2.py", "iso5725_2_lib.py", "iso6143.py", "mc6143.py 50",
         "odr_check.py", "jcgm106.py", "j106.py", "jcgm102.py", "palma2019.py", "bettencourt2026.py", "gum5.py",
         "emue.py", "iupac2024.py", "possolo_meija2022.py", "bipm_isrd.py", "possolo_bodnar2018.py",
         "merkatas2019.py", "ume_procedure.py", "tur_guard_bands.py", "koepke2017.py", "eurachem_compliance.py",
         "tr569.py", "m3003.py", "ufs.py", "cg18.py", "cg18b.py", "cg18h4.py", "cg18inuse.py", "cg19.py",
         "nicob_examples.py"]
READ_BY_GENERATORS = ["core/tests/topdown_examples.rs", "core/tests/eurachem_examples.rs"]
KINDS = ["text", "model", "tolerance", "set"]


def is_mc(name):
    """A Monte Carlo or bootstrap value, as in tools/research/mc_tolerances.py."""
    return ".mcm." in name or ".mcm[" in name or "bootstrap" in name or "linear_pool" in name


def seed_dependent_values():
    """The seed-dependent values of tools/research/mc_tolerances.py, as (project, path in `expected`)."""
    out = set()
    listed = Path(__file__).with_name("mc-documented-tolerances.tsv").read_text(encoding="utf-8").splitlines()
    for line in listed:
        if line and not line.startswith("#"):
            stem, what, _ = line.split("\t")
            out.add((stem, "expected." + what.replace("[", ".").replace("]", "")))
    return out


SEED_DEPENDENT = seed_dependent_values()


def references(expected):
    """The reference values under `expected`: path -> (value, tolerance); a yes/no value or a count has no
    tolerance. The reference statement is a text."""
    out = {}

    def walk(o, path):
        if isinstance(o, dict):
            if "tolerance" in o and isinstance(o.get("value"), (int, float)) and not isinstance(o["value"], bool):
                out[path] = (o["value"], o["tolerance"])
                return
            for k, v in o.items():
                if not (path == "expected" and k == "reference"):
                    walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        elif isinstance(o, bool) or (isinstance(o, (int, float)) and not path.endswith(".level")):
            out[path] = (o, None)

    walk(expected, "expected")
    return out


def flat(o, path=()):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from flat(v, path + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from flat(v, path + (i,))
    else:
        yield path, o


def generated(root):
    return glob.glob("library/*/*.json", root_dir=root) + glob.glob("laboratory/*.json", root_dir=root)


def generate(root):
    """Runs every generator in `root`; returns the scripts that ended with an error and, for every file, the
    generators that wrote it."""
    for d in ("tools",):
        shutil.copytree(d, root / d, ignore=shutil.ignore_patterns("__pycache__"))
    for f in READ_BY_GENERATORS:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(f, root / f)
    for d in sorted({Path(f).parent for f in LIBRARY + LABORATORY}):
        (root / d).mkdir(parents=True)
    env = {"PATH": os.environ["PATH"], "HOME": os.environ.get("HOME", "/root"), "LANG": "C.UTF-8",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}
    failed, writers, seen = [], {}, {}
    for item in ORDER:
        name, *rest = item.split()
        r = subprocess.run([sys.executable, "-B", f"tools/generators/{name}", *rest], cwd=root, env=env,
                           capture_output=True, text=True)
        if r.returncode != 0:
            failed.append((name, (r.stderr.strip().splitlines() or [""])[-1]))
        now = {f: os.path.getmtime(root / f) for f in generated(root)}
        for f, t in now.items():
            if seen.get(f) != t:
                writers.setdefault(f, []).append(name)
        seen = now
    return failed, writers


LIBRARY = sorted(glob.glob("library/*/*.json"))
LABORATORY = sorted(glob.glob("laboratory/*.json"))
assert sorted(p.split()[0] for p in ORDER) == sorted(os.path.basename(f) for f in glob.glob("tools/generators/*.py")), \
    "ORDER does not name every script of tools/generators"

tmp = Path(args.keep) if args.keep else Path(tempfile.mkdtemp(prefix="generator-check-"))
if args.keep:
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
failed, writers = generate(tmp)

rows, errors = [], [f"{name} ended with an error: {msg}" for name, msg in failed]
count = Counter()
tolerance_values = tolerance_files = 0
for f in LIBRARY + LABORATORY:
    g = tmp / f
    counted = f in LIBRARY
    row = {"file": f, "generators": writers.get(f, []), "kinds": [], "only_library": [], "only_generator": [],
           "tolerances": [], "model": [], "texts": []}
    rows.append(row)
    if not g.exists():
        row["class"] = "not generated"
        count["not generated"] += counted
        continue
    a, b = Path(f).read_bytes(), g.read_bytes()
    if a == b:
        row["class"] = "identical"
        count["identical"] += counted
        continue
    lib, gen = json.loads(a), json.loads(b)
    rl, rg = references(lib.get("expected", {})), references(gen.get("expected", {}))
    row["only_library"] = sorted(set(rl) - set(rg))
    row["only_generator"] = sorted(set(rg) - set(rl))
    for k in sorted(set(rl) & set(rg)):
        if rl[k][0] != rg[k][0]:
            errors.append(f"{f}: {k}: library {rl[k][0]}, generator {rg[k][0]}")
        if rl[k][1] != rg[k][1]:
            row["tolerances"].append((k, rl[k][1], rg[k][1]))
            ruled = is_mc(k) or (Path(f).stem, k) in SEED_DEPENDENT
            if not ruled or rg[k][1] is None or rl[k][1] is None or rl[k][1] < rg[k][1]:
                errors.append(f"{f}: {k}: tolerance {rl[k][1]} in the library, {rg[k][1]} from the generator")
    fl, fg = dict(flat(lib)), dict(flat(gen))
    for k in sorted(set(fl) | set(fg), key=str):
        if fl.get(k, None) == fg.get(k, None) and (k in fl) == (k in fg):
            continue
        if k[0] == "expected":
            if k[1] == "reference":
                row["texts"].append("expected.reference")
            continue
        (row["texts"] if k[0] == "metadata" else row["model"]).append(".".join(map(str, k)))
    row["texts"] = sorted(set(row["texts"]))
    for kind, has in (("text", row["texts"]), ("model", row["model"]), ("tolerance", row["tolerances"]),
                      ("set", row["only_library"] or row["only_generator"])):
        if has:
            row["kinds"].append(kind)
    if not row["kinds"]:  # the same content written differently (order of keys, spacing)
        row["kinds"].append("text")
        row["texts"].append("(layout of the file)")
    row["class"] = row["kinds"][-1]
    count[row["class"]] += counted
    tolerance_values += len(row["tolerances"]) if counted else 0
    tolerance_files += bool(row["tolerances"]) and counted
extra = sorted(set(generated(tmp)) - set(LIBRARY + LABORATORY))
errors += [f"{f}: written by a generator, not in the library" for f in extra]

if not args.keep:
    shutil.rmtree(tmp, ignore_errors=True)

NAMES = {"identical": "identical", "text": "texts differ only", "model": "model, data or analysis differs",
         "tolerance": "a tolerance differs", "set": "set of reference values differs",
         "not generated": "not generated"}
n_other = len(LIBRARY) - count["identical"]
lines = ["# The generators and the library", "",
         "Written by `tools/research/generator_check.py`. The JSON files of `library/` are the maintained source; "
         "the generators of `tools/generators` wrote them and are kept so that every number can be traced. Every "
         f"generator was run into an empty copy of the library and its {len(LIBRARY)} files were compared with what "
         "the generators write. A file with several kinds of difference is counted once, under the last kind that "
         "applies in the order of the table.", "",
         "| Result | Files |", "|---|---:|"]
lines += [f"| {NAMES[k]} | {count[k]} |" for k in ["identical", "text", "model", "tolerance", "set", "not generated"]]
lines += [f"| all | {len(LIBRARY)} |", "",
          f"{n_other} files are not identical. No reference value that the library and a generator both have "
          f"differs. {tolerance_values} tolerances differ, in {tolerance_files} files; all of them belong to "
          "seed-dependent values (Monte Carlo and bootstrap values, consensus intervals, multicomponent risks) and are wider in the library: the library carries the tolerance of the rule max(documented tolerance, h + 5 s over eleven "
          "seeds) (`tools/research/mc_tolerances.py --write`, D113), a generator writes the documented tolerance. "
          "After a generator has written a project with such a value, `mc_tolerances.py --write` has to be run "
          "before the file replaces the one in the library."]
lab = [r for r in rows if r["file"] in LABORATORY]
if lab:
    lines += ["", f"The {len(lab)} projects of `laboratory/` are written by `ume_procedure.py`: "
              + "; ".join(f"{Path(r['file']).stem} {NAMES[r['class']]}" for r in lab) + "."]


def short(names, n=6):
    names = [x.removeprefix("expected.") for x in names]
    return ", ".join(f"`{x}`" for x in names[:n]) + (f" and {len(names) - n} more" if len(names) > n else "")


def table(cls, head, cells):
    sel = [r for r in rows if r["class"] == cls and r["file"] in LIBRARY]
    if not sel:
        return
    lines.extend(["", f"## {NAMES[cls][0].upper() + NAMES[cls][1:]} ({len(sel)})", "", head,
                  "|" + "---|" * (head.count("|") - 1)])
    lines.extend("| " + " | ".join([Path(r["file"]).stem] + cells(r)) + " |" for r in sel)


def also(r):
    return ", ".join(k for k in r["kinds"][:-1]) or "–"


table("not generated", "| Project |", lambda r: [])
table("set", "| Project | Only in the library | Only from the generator | Tolerances that differ | Also |",
      lambda r: [short(r["only_library"]) or "–", short(r["only_generator"]) or "–", str(len(r["tolerances"])),
                 also(r)])
table("tolerance", "| Project | Values: tolerance in the library (from the generator) | Also |",
      lambda r: ["; ".join(f"`{k.removeprefix('expected.')}` {tl:g} ({tg:g})" for k, tl, tg in r["tolerances"]),
                 also(r)])
table("model", "| Project | Fields | Also |", lambda r: [short(r["model"], 4), also(r)])
table("text", "| Project | Fields |", lambda r: [short(r["texts"], 4)])
text = "\n".join(lines) + "\n"

for e in errors:
    print("ERROR", e)
print(", ".join(f"{NAMES[k]}: {count[k]}" for k in ["identical", "text", "model", "tolerance", "set", "not generated"]))
if args.check:
    if not Path(OUT).exists() or Path(OUT).read_text(encoding="utf-8") != text:
        print(f"{OUT} is not what this script writes")
        errors.append(OUT)
else:
    Path(OUT).write_text(text, encoding="utf-8")
sys.exit(1 if errors else 0)
