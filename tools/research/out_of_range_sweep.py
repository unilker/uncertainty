#!/usr/bin/env python3
"""Sweep of the project format for values out of range that stop the program instead of an error.

1. Every numeric value present in a project of the library is set to 0 and to -1 (names of probabilities also to 1
   and 2): one representative per key path, where the path carries the `type` tag of every object on the way.
2. Every numeric field name of the project format (taken from the structs of project/src) is put into every kind of
   object of the library projects with the same values, to reach optional fields that no project states.

One value is changed per run; the reference values are removed and Monte Carlo runs are shortened to 20 000 trials.
A run counts as bad when the exit status is not 0, 1 or 2 (101 is a panic of the Rust runtime) or when it does not
end within 120 s. The sweep shows what stops the program for these values, not that no other input does: it changes
one field at a time and does not change the structure of a file.

Usage: python3 tools/research/out_of_range_sweep.py [--bin PATH] [--out FILE]
  --bin PATH   the program (default target/release/kapsam)
  --out FILE   JSON list of the bad runs (default: not written)
The last line printed gives the number of runs by exit status. About two minutes on four cores.
"""
import argparse
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("--bin", default="target/release/kapsam")
ap.add_argument("--out")
args = ap.parse_args()
root = Path(__file__).resolve().parents[2]
binary = str(Path(args.bin).resolve())
env = dict(os.environ, RAYON_NUM_THREADS="1")
PROB = re.compile(r"(confidence|probability|alpha|significance|risk|level)", re.I)
SKIP = ("metadata", "expected", "notes", "reference")

names = set()
for f in (root / "project/src").glob("*.rs"):
    for m in re.finditer(r"^\s*(?:pub )?(\w+): (?:Option<)?(?:f64|usize|u32|u64|i64)>?,", f.read_text(encoding="utf-8"), re.M):
        names.add(m.group(1))

def tag(o):
    return f"[{o['type']}]" if isinstance(o, dict) and isinstance(o.get("type"), str) else ""

def walk(o, path=(), pat=""):
    """Yields (path, pattern, object) for dicts and (path, pattern, number) for numeric scalars."""
    if isinstance(o, dict):
        here = pat + tag(o)
        yield path, here, o
        for k, v in o.items():
            if k in SKIP:
                continue
            yield from walk(v, path + (k,), here + "/" + k)
    elif isinstance(o, list):
        numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in o)
        for i, v in enumerate(o[:2] if numeric else o):
            yield from walk(v, path + (i,), pat + "/*")
    elif isinstance(o, (int, float)) and not isinstance(o, bool):
        yield path, pat, o

def values(name):
    return [0, -1] + ([1, 2] if PROB.search(str(name)) else [])

cases, seen = [], set()
for f in sorted((root / "library").rglob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    kind = "+".join(sorted(k for k in d if k not in ("format", "version", "metadata", "expected")))
    for path, pat, v in walk(d):
        if isinstance(v, dict):
            if not path:
                continue
            for n in sorted(names):
                if n in v or (kind, pat, "inject", n) in seen:
                    continue
                seen.add((kind, pat, "inject", n))
                cases += [(f, path + (n,), val, pat + "/+" + n) for val in values(n)]
        else:
            if (kind, pat) in seen:
                continue
            seen.add((kind, pat))
            cases += [(f, path, val, pat) for val in values(path[-1] if not isinstance(path[-1], int) else path[-2]) if val != v]
print(len(names), "field names;", len(cases), "runs", file=sys.stderr)
tmp = Path(tempfile.mkdtemp(prefix="panik-"))

def one(i_case):
    i, (f, path, val, pat) = i_case
    d = json.loads(f.read_text(encoding="utf-8"))
    d.pop("expected", None)
    o = d
    for p in path[:-1]:
        o = o[p]
    o[path[-1]] = val
    a = d.get("analysis")
    if isinstance(a, dict) and isinstance(a.get("mcm"), dict) and path[-1] != "trials" and isinstance(a["mcm"].get("trials"), (int, float)) and a["mcm"]["trials"] > 20000:
        a["mcm"]["trials"] = 20000
    g = tmp / f"{i}.json"
    g.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    try:
        r = subprocess.run([binary, "run", str(g), "--format", "json"], env=env, capture_output=True, text=True, timeout=120)
        rc, lines = r.returncode, r.stderr.strip().splitlines()
        msg = next((l for l in lines if "panicked" in l), lines[0] if lines else "")
        nxt = lines[lines.index(msg) + 1] if msg in lines and lines.index(msg) + 1 < len(lines) else ""
    except subprocess.TimeoutExpired:
        rc, msg, nxt = "timeout", "", ""
    g.unlink()
    return {"file": str(f.relative_to(root)), "pattern": pat, "at": "/".join(map(str, path)), "value": val, "rc": rc, "msg": (msg + " | " + nxt)[:400]}

with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, enumerate(cases)))
by = {}
for r in res:
    by[str(r["rc"])] = by.get(str(r["rc"]), 0) + 1
bad = [r for r in res if r["rc"] not in (0, 1, 2)]
if args.out:
    Path(args.out).write_text(json.dumps({"runs": len(res), "by_exit_status": by, "bad": bad}, indent=1, ensure_ascii=False),
                              encoding="utf-8")
for r in bad:
    print(f"{r['rc']}  {r['pattern']} = {r['value']}  ({r['file']})  {r['msg']}")
print("runs", len(res), "by exit status", dict(sorted(by.items())))
sys.exit(1 if bad else 0)
