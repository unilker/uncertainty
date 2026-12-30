"""Summary numbers for the article: library projects by section, field and source document; findings by class;
the class-c findings by impact and status; validation-matrix rows; the compared values and their tolerances.
Run from the repository root after `cargo build --release -p uncertainty-cli` (the binary can be given as the
first argument; default target/release/kapsam); writes docs/research/article-numbers.md,
docs/research/article-numbers.json (the same counts for the scripts that draw figures and build supplements, so that
no count is typed by hand) and docs/research/near-tolerance.md."""
import collections
import glob
import json
import re
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

SECTIONS = ("model", "topdown", "proficiency", "calibration", "precision_experiment", "multivariate", "control_chart",
            "sampling", "error_function", "multicomponent_conformity", "consensus")
sec, field, docs = collections.Counter(), collections.Counter(), collections.Counter()
mcm = 0
for f in sorted(glob.glob("library/*/*.json")):
    p = json.loads(Path(f).read_text(encoding="utf-8"))
    s = next((k for k in SECTIONS if k in p), "conformity")
    if s == "model" and "conformity" in p:
        s = "model + conformity"
    sec[s] += 1
    field[p["metadata"].get("field", "")] += 1
    for src in p["metadata"].get("sources", []):
        d = src["document"].split(",")[0].split(" (")[0].strip()
        docs[d] += 1
    if (p.get("analysis") or {}).get("mcm") is not None and s.startswith("model"):
        mcm += 1

log = Path("docs/research/research-log.md").read_text(encoding="utf-8")
FAMILIES = [("GUM-5", "JCGM GUM-5:2026"), ("JCGM 101", "JCGM 101"), ("JCGM 102", "JCGM 102"), ("JCGM 106", "JCGM 106"),
            ("GUM", "JCGM 100 (GUM)"), ("TR 537", "Nordtest TR 537"), ("Nordtest §", "Nordtest TR 537"),
            ("Nordtest Appendix", "Nordtest TR 537"), ("TR 569", "Nordtest TR 569"), ("MUPR", "Eurachem MUPR"),
            ("EURACHEM", "Eurachem QUAM"), ("QUAM", "Eurachem QUAM"), ("EA-4/02", "EA-4/02"), ("TN 1900", "NIST TN 1900"),
            ("NUM", "NIST Uncertainty Machine"), ("ISO 13528", "ISO 13528"), ("ISO 21748", "ISO 21748"),
            ("ISO 5725", "ISO 5725"), ("ISO 6143", "ISO 6143"), ("M3003", "UKAS M3003"), ("cg-18", "EURAMET cg-18"),
            ("cg-19", "EURAMET cg-19"), ("UfS", "Eurachem UfS"), ("RANOVA", "Eurachem UfS"), ("Bettencourt", "Bettencourt da Silva 2026"),
            ("Magnusson", "Magnusson & Ellison 2008"), ("Mateos", "Mateos et al. 2020"), ("Delker", "Delker 2021"),
            ("EMUE", "EMPIR EMUE"), ("IUPAC", "IUPAC 2024"), ("Koepke", "Koepke et al. 2017"), ("NICOB", "NIST Consensus Builder"),
            ("Possolo & Meija", "Possolo & Meija 2022"), ("BIPM ISRD", "BIPM ISRD"), ("compliance guide", "Eurachem/CITAC compliance 2021"),
            ("Second-order", "methodological"), ("Shortest", "methodological"), ("Two conventions", "methodological"),
            ("Bimodal", "ISO 13528"), ("Guidance documents", "summary"), ("Overall picture", "summary")]
log_ids = {int(x) for x in re.findall(r'^\*\*F(\d+)\.', log, re.M)}
active = [l.split("\t")[0] for l in Path("docs/research/finding-classes.tsv").read_text(encoding="utf-8").splitlines()[1:]]
withdrawn = [l.split("\t")[0] for l in
             Path("docs/research/withdrawn-findings.tsv").read_text(encoding="utf-8").splitlines()[1:]]
# Every identifier of the log is either an active finding or a withdrawn one, and none is both (D132).
assert len(set(active)) == len(active) and not set(active) & set(withdrawn), "finding listed twice"
assert {int(f[1:]) for f in active + withdrawn} == log_ids == set(range(1, max(log_ids) + 1)), "register and log differ"
n_ids, n_active = len(log_ids), len(active)
classes = collections.Counter()
by_doc = collections.defaultdict(collections.Counter)
for line in Path("docs/research/finding-classes.tsv").read_text(encoding="utf-8").splitlines()[1:]:
    f, cl, _doc, title = line.split("\t")
    classes[cl] += 1
    fam = next((name for key, name in FAMILIES if key in title), "other")
    for c in cl.split(","):
        by_doc[fam][c] += 1
# Each finding once, by its most severe class (c1 confirmed > other c > a > b > n), for Figure 3a (D110).
_c1 = {l.split("\t")[0] for l in Path("docs/research/class-c-impact.tsv").read_text(encoding="utf-8").splitlines()[1:]
       if l.split("\t")[2] == "c1" and l.split("\t")[3] != "open"}
by_doc_once = collections.defaultdict(collections.Counter)
for line in Path("docs/research/finding-classes.tsv").read_text(encoding="utf-8").splitlines()[1:]:
    f, cl, _doc, title = line.split("\t")
    fam = next((name for key, name in FAMILIES if key in title), "other")
    cls = cl.split(",")
    top = "c1" if f in _c1 else "c" if "c" in cls else "a" if "a" in cls else "b" if "b" in cls else "n"
    by_doc_once[fam][top] += 1
_matrix = Path("docs/research/validation-matrix.md").read_text(encoding="utf-8").splitlines()
rows = [l for l in _matrix if l.startswith("| ") and "✅" in l]
# All rows of the tables that have a status column, and those among them without the mark (D179): the matrix lists
# worked examples, variants of them and printed tables of factors, and a few rows are not marked as reproduced.
matrix_rows, _status = [], False
for _i, _l in enumerate(_matrix):
    if _l.startswith("|---") or _l.startswith("| ---"):
        _status = _matrix[_i - 1].strip().strip("|").split("|")[-1].strip() == "Status"
    elif not _l.startswith("|"):
        _status = _status and not _l.strip()
    elif _status and not _matrix[_i + 1].startswith(("|---", "| ---")):
        matrix_rows.append(_l)
assert all(l in matrix_rows for l in rows), "a marked row outside the tables with a status column"
unmarked = [l.split("|")[1].strip() for l in matrix_rows if "✅" not in l]
# Rows whose status cell (the cell with the mark) names a finding, and the distinct findings named there (D133).
row_findings = [set(re.findall(r"\bF\d+\b", next(c for c in l.split("|") if "✅" in c))) for l in rows]
rows_f = sum(1 for fs in row_findings if fs)
named = set().union(*row_findings)
assert named <= set(active), sorted(named - set(active))

out = ["# Numbers for the article", "", "Generated by `tools/research/article_stats.py`; do not edit by hand.", "",
       f"- Library projects: **{sum(sec.values())}**; model projects with a Monte Carlo evaluation: {mcm}.",
       f"- Validation-matrix rows marked ✅: **{len(rows)}** of {len(matrix_rows)} rows (not marked: "
       f"{', '.join(unmarked)}); {rows_f} of them name a finding in their status cell, "
       f"{len(named)} different findings in all.",
       f"- Findings: **{n_active}** (identifiers F1–F{n_ids} of the research log; withdrawn: {', '.join(withdrawn) or 'none'}); "
       "by class (`finding-classes.tsv`, D12/D73/D134): "
       + ", ".join(f"{k}: {v}" for k, v in sorted(classes.items())) + "; findings with a class c component: "
       + str(sum(v for k, v in classes.items() if "c" in k)) + ".",
       "", "## Projects by section", "", "| Section | Projects |", "|---|---:|"]
out += [f"| {k} | {v} |" for k, v in sec.most_common()]
out += ["", "## Projects by field", "", "| Field | Projects |", "|---|---:|"]
out += [f"| {k} | {v} |" for k, v in field.most_common()]
out += ["", "## Findings by document and class (a finding with two classes counts in both)", "",
        "| Document | a | b | c | n |", "|---|---:|---:|---:|---:|"]
out += [f"| {d} | {c['a']} | {c['b']} | {c['c']} | {c['n']} |" for d, c in sorted(by_doc.items(), key=lambda x: -sum(x[1].values()))]
out += ["", "## Findings by document, each finding once (by its most severe class)", "",
        "| Document | c1 | other c | a | b | n | total |", "|---|---:|---:|---:|---:|---:|---:|"]
out += [f"| {d} | {c['c1']} | {c['c']} | {c['a']} | {c['b']} | {c['n']} | {sum(c.values())} |"
        for d, c in sorted(by_doc_once.items(), key=lambda x: -sum(x[1].values()))]

# Class-c findings by impact and status (review 2026-11-08, item 7; docs/research/class-c-impact.tsv).
imp_rows = [l.split("\t") for l in Path("docs/research/class-c-impact.tsv").read_text(encoding="utf-8").splitlines()[1:]]
assert {r[0] for r in imp_rows} == {f for f, cl in ((l.split("\t")[0], l.split("\t")[1]) for l in
        Path("docs/research/finding-classes.tsv").read_text(encoding="utf-8").splitlines()[1:]) if "c" in cl.split(",")}, \
    "class-c-impact.tsv and the class c findings of finding-classes.tsv differ"
status = lambda st: "open" if st == "open" else ("erratum" if "erratum" in st else "confirmed")
imp = collections.Counter((r[2], status(r[3])) for r in imp_rows)
# The same rows by the kind of confirmation (D135): by the author alone, also by a second person or another author,
# corrected by an erratum, open.
kind = lambda st: {"confirmed": "author", "independently checked": "second", "open": "open"}.get(st, "erratum")
imp4 = collections.defaultdict(list)
for r in imp_rows:
    imp4[(r[2], kind(r[3]))].append(r[0])
out += ["", "## Class-c findings by impact and status (`class-c-impact.tsv`)", "",
        "c1: a final printed result (y, U or the stated outcome) is not reproduced at its printed digits; c2: only an "
        "intermediate value is; m: a difference of method or interpretation, not an inconsistency; e: corrected by a "
        "published erratum. Open findings await a check against another source and are not counted as findings.", "",
        "| Impact | confirmed | partly erratum / erratum | open |", "|---|---:|---:|---:|"]
for k in ["c1", "c2", "m", "e"]:
    out.append(f"| {k} | {imp[(k, 'confirmed')]} | {imp[(k, 'erratum')]} | {imp[(k, 'open')]} |")
KINDS = [("author", "recomputed by the author"), ("second", "also by a second person or another author"),
         ("erratum", "partly erratum / erratum"), ("open", "open")]
out += ["", "By the kind of confirmation (status column of `class-c-impact.tsv`: confirmed; independently checked; "
        "partly erratum or erratum; open):", "",
        "| Impact | " + " | ".join(t for _, t in KINDS) + " | total | findings |", "|---|---:|---:|---:|---:|---:|---|"]
for k in ["c1", "c2", "m", "e"]:
    cells = [imp4[(k, kk)] for kk, _ in KINDS]
    out.append(f"| {k} | " + " | ".join(str(len(c)) for c in cells) + f" | {sum(len(c) for c in cells)} | "
               + "; ".join(f"{t}: {', '.join(c)}" for (_, t), c in zip(KINDS, cells) if c) + " |")
out.append("| total | " + " | ".join(str(sum(len(imp4[(k, kk)]) for k in ["c1", "c2", "m", "e"])) for kk, _ in KINDS)
           + f" | {len(imp_rows)} | |")
n_c1 = imp[("c1", "confirmed")]
n_c2 = imp[("c2", "confirmed")] + imp[("c2", "erratum")]
n_m = imp[("m", "confirmed")]
n_e = imp[("e", "erratum")] + imp[("e", "confirmed")]
n_open = sum(v for (i_, s_), v in imp.items() if s_ == "open")
settled = n_c1 + n_c2 + n_m + n_e
out += ["", f"Confirmed inconsistencies that change a final printed result (c1): **{n_c1}**; in intermediate values only "
        f"(c2, including the parts outside the errata): {imp[('c2', 'confirmed')] + imp[('c2', 'erratum')]}; "
        f"method differences: {imp[('m', 'confirmed')] + imp[('m', 'open')]}; known errata: {imp[('e', 'erratum')]}; "
        f"open: {sum(v for (k, st), v in imp.items() if st == 'open')}."]

# Size of the difference for the settled c1 findings, on the two bases (D133). The numbers are those of
# c1_standalone.py (c1-standalone.tsv); class-c-impact.tsv repeats them and must agree.
num = lambda v: float(v.split()[0]) if v and v[0].isdigit() else None
std = {l.split("\t")[0]: l.split("\t") for l in
       Path("docs/research/c1-standalone.tsv").read_text(encoding="utf-8").splitlines()[1:]}
c1_settled = [r[0] for r in imp_rows if r[2] == "c1" and r[3] != "open"]
assert sorted(std) == sorted(c1_settled), (sorted(std), sorted(c1_settled))
ind = {}
for r in imp_rows:
    if r[0] not in std:
        continue
    s_ = std[r[0]]
    unr = max((v for v in (num(s_[5]), num(s_[6])) if v is not None), default=None)
    prt = num(s_[8])
    for mine, theirs in ((max((v for v in (num(r[7]), num(r[8])) if v is not None), default=None), unr),
                         (max((v for v in (num(r[10]), num(r[11])) if v is not None), default=None), prt)):
        assert (mine is None) == (theirs is None) and (mine is None or abs(mine - theirs) <= 1e-9), (r[0], mine, theirs)
    ind[r[0]] = (unr, prt, "estimate" if num(s_[5]) is not None else "uncertainty")
with_ind = [f for f in c1_settled if ind[f][0] is not None]
over_u = [f for f in with_ind if ind[f][0] > 0.1]
over_p = [f for f in with_ind if ind[f][1] > 0.1]
small = [f for f in with_ind if ind[f][0] <= 0.1]
out += ["", "## Settled c1 findings: size of the difference (`c1-standalone.tsv`)", "",
        "The change of the reported value or of its uncertainty, divided by the printed (expanded or standard) "
        "uncertainty: from the unrounded values, and from the values rounded to the printed digits.", "",
        "| Finding | Indicator of | unrounded | at the printed digits |", "|---|---|---:|---:|"]
out += [f"| {f} | {ind[f][2]} | {ind[f][0]:g} | {ind[f][1]:g} |" for f in with_ind]
out += [f"| {f} | — | — | — |" for f in c1_settled if f not in with_ind]
out += ["", f"With an indicator: {len(with_ind)} of {len(c1_settled)} (the others concern a printed list or data table, "
        "not a result). Above 0.1: "
        f"**{len(over_u)}** on the unrounded basis ({', '.join(over_u)}), **{len(over_p)}** at the printed digits "
        f"({', '.join(over_p)}). The other {len(small)} are at most {100 * max(ind[f][0] for f in small):.1f} % of the "
        f"uncertainty on the unrounded basis; {sum(1 for f in small if ind[f][0] < 0.03)} of them are below 3 % "
        f"(at the printed digits: {sum(1 for f in small if ind[f][1] < 0.03)})."]

# Compared values and tolerances (review items 12, 13): every check of every project, from the JSON results.
exe = Path(sys.argv[1] if len(sys.argv) > 1 else "target/release/kapsam")
if not exe.exists():
    raise SystemExit(f"{exe}: no such binary; build it (cargo build --release -p uncertainty-cli) or give its path")
checks = []
for f in sorted(glob.glob("library/*/*.json")):
    r = subprocess.run([str(exe), "run", f, "--format", "json"], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{f}: the program ended with status {r.returncode}")
    for c in json.loads(r.stdout).get("checks", []):
        checks.append((f, c))


def half_unit(v):
    """Half a unit in the last digit of the shortest decimal form of v."""
    d = Decimal(repr(float(v))).normalize()
    return 0.5 * 10.0 ** d.as_tuple().exponent if d != 0 else 0.0


# The values whose result depends on the seed: their tolerance is set by the rule of tools/research/mc_tolerances.py.
SEEDED = {tuple(line.split("\t")[:2])
          for line in Path(__file__).with_name("mc-documented-tolerances.tsv").read_text(encoding="utf-8").splitlines()
          if line and not line.startswith("#")}

if checks:
    def basis(f, c):
        what = c["what"]
        by_name = what.startswith("mcm.") or ".mcm" in what or "bootstrap" in what or "linear_pool" in what
        assert not by_name or (Path(f).stem, what) in SEEDED, (f, what)
        if (Path(f).stem, what) in SEEDED:
            return "dispersion over seeds (Monte Carlo and other sampled values)"
        h = half_unit(c["expected"])
        if c["tolerance"] <= 1.0001 * h:
            return "half a unit in the last digit"
        if c["tolerance"] <= 2.0001 * h:
            return "up to one unit in the last digit"
        return "wider (justified in the project's reference or notes)"
    by_basis = collections.Counter(basis(f, c) for f, c in checks)
    assert by_basis["dispersion over seeds (Monte Carlo and other sampled values)"] == len(SEEDED)
    ratios = sorted(abs(c["computed"] - c["expected"]) / c["tolerance"] for _, c in checks if c["tolerance"] > 0)
    zero_tol = [c for _, c in checks if not c["tolerance"] > 0]
    assert all(c["computed"] == c["expected"] for c in zero_tol)
    q = lambda p: ratios[min(len(ratios) - 1, int(p * len(ratios)))]
    files_wide = len({f for f, c in checks if basis(f, c).startswith("wider")})
    out += ["", "## Compared values and their tolerances", "",
            f"{len(checks)} values compared in {len({f for f, _ in checks})} projects (all reference values of the library, "
            "Monte Carlo included). Tolerance basis: a value whose result depends on the seed has the tolerance of the "
            "rule for such values (`mc_tolerances.py`; the values are those of `mc-documented-tolerances.tsv`); for "
            "the others the basis is inferred from the decimal form of the reference value:", "",
            "| Basis of the tolerance | Values |", "|---|---:|"]
    out += [f"| {k} | {v} |" for k, v in by_basis.most_common()]
    out += ["", f"Projects with at least one wider tolerance: {files_wide}. Distribution of |Δ|/tolerance over the "
            f"{len(ratios)} values with a non-zero tolerance: median "
            f"{q(0.5):.3f}, 90 % {q(0.9):.3f}, 99 % {q(0.99):.3f}, maximum {ratios[-1]:.3f}. The other {len(zero_tol)} "
            "values are counts and decisions (accepted or rejected, passed or failed) compared for equality; all are equal."]

# Values within 10 % of their tolerance (internal review, D110): whether such a value sits at the rounding limit of its
# printed digits (tolerance = half a unit) or has a wider, stated tolerance.
if checks:
    near = sorted(((abs(c["computed"] - c["expected"]) / c["tolerance"], Path(f).stem, c, basis(f, c)) for f, c in checks
                   if c["tolerance"] > 0 and abs(c["computed"] - c["expected"]) > 0.9 * c["tolerance"]),
                  key=lambda t: -t[0])
    nl = ["# Values close to their tolerance", "",
          "Generated by `tools/research/article_stats.py`. Every compared value with |Δ| > 0.9 × tolerance. The basis "
          "\"half a unit in the last digit\" means a tolerance of at most half a unit in the last digit of the recorded "
          "value; there a ratio near 1 means that the exact value lies near the rounding limit of the recorded one "
          "(e.g. 93.155 recorded as 93.16). The other tolerances are wider for the reason stated in the project "
          "file.", "", f"{len(near)} of {len(checks)} values; {sum(1 for *_, b in near if b.startswith('half'))} "
          "of them with a tolerance of at most half a unit in the last digit of the recorded value.", "",
          "| Project | Value | Reference | Computed | Tolerance | ∣Δ∣/tol | Basis of the tolerance |", "|---|---|---:|---:|---:|---:|---|"]
    nl += [f"| {pid} | {c['what'].replace('|', '∣')} | {c['expected']:.10g} | {c['computed']:.10g} | {c['tolerance']:.3g} | "
           f"{q:.3f} | {b} |" for q, pid, c, b in near]
    Path("docs/research/near-tolerance.md").write_text("\n".join(nl) + "\n", encoding="utf-8")

# Primary sources by kind and the basis of the reference values (D110)
import sys as _sys
_sys.path.insert(0, str(Path(__file__).parent))
import sources as _sources  # noqa: E402
prim, kinds, basis, basis_values = collections.Counter(), collections.Counter(), collections.Counter(), collections.Counter()
kind_values = collections.Counter()
nchecks = collections.Counter(f for f, _ in checks)
for f in sorted(glob.glob("library/*/*.json")):
    p = json.loads(Path(f).read_text(encoding="utf-8"))
    name, kind = _sources.primary(p)
    prim[(kind, name)] += 1
    kinds[kind] += 1
    kind_values[kind] += nchecks[f]
    b = _sources.reference_basis(p)
    basis[b] += 1
    basis_values[b] += nchecks[f]
out += ["", f"## Primary sources ({sum(1 for kk, _ in prim if kk != 'constructed')} documents and "
              f"{kinds['constructed']} constructed test cases; the first source of each project)", "",
        "| Kind | Documents | Projects | Reference values |", "|---|---:|---:|---:|"]
for k in ("guidance", "reference data", "paper or book", "constructed", "unpublished"):
    if not kinds[k]:
        continue
    out.append(f"| {_sources.KIND_TEXT[k]} | {sum(1 for kk, _ in prim if kk == k)} | {kinds[k]} | "
               f"{kind_values[k] if checks else '—'} |")
out += ["", "| Basis of the reference values | Projects | Values |", "|---|---:|---:|"]
out += [f"| {k} | {v} | {basis_values[k] if checks else '—'} |" for k, v in basis.most_common()]
# The counting chain (review item 12).
out += ["", "## From sources to findings", "", "| Step | Count | Definition |", "|---|---:|---|",
        f"| Primary sources | {sum(1 for kk, _ in prim if kk != 'constructed')} | the first source of each project: "
        f"{sum(1 for kk, _ in prim if kk == 'guidance')} guidance documents and standards, "
        f"{sum(1 for kk, _ in prim if kk == 'reference data')} BIPM reference data reports, "
        f"{sum(1 for kk, _ in prim if kk == 'paper or book')} journal papers and books (one book); "
        f"{kinds['constructed']} projects are test cases constructed for this work |",
        f"| Projects | {sum(sec.values())} | project files in `library/`; one worked example may give several (variants) |",
        f"| Rows of the verification matrix marked as reproduced | {len(rows)} | of {len(matrix_rows)} rows (worked "
        f"examples, variants of them and printed tables); {rows_f} of the marked rows name one of {len(named)} findings |",
        f"| Compared values | {len(checks) if checks else '—'} | reference values checked at every test run |",
        f"| Findings | {n_active} | F1–F{n_ids} of the research log"
        + (f" without the withdrawn {', '.join(withdrawn)}" if withdrawn else "")
        + " (a, b, c, n; a finding may cover several examples) |",
        f"| Class-c findings | {len(imp_rows)} | {settled} settled ({n_c1} c1, {n_c2} c2, {n_m} m, {n_e} e; Table 6 lists the c1 findings), "
        f"{n_open} open |"]
out += ["", f"## Source documents ({len(docs)})", "", "| Document (first part of the citation) | Projects |", "|---|---:|"]
out += [f"| {k} | {v} |" for k, v in docs.most_common()]
Path("docs/research/article-numbers.md").write_text("\n".join(out) + "\n", encoding="utf-8")
per_class = collections.Counter(c for cl, v in classes.items() for c in cl.split(",") for _ in range(v))
numbers = {
    "projects": sum(sec.values()), "matrix_rows": len(rows), "matrix_rows_all": len(matrix_rows), "matrix_rows_not_marked": unmarked,
    "matrix_rows_naming_a_finding": rows_f,
    "findings_named_in_matrix": len(named), "finding_identifiers": n_ids, "findings": n_active, "withdrawn": withdrawn,
    "class_combinations": dict(sorted(classes.items())), "class_totals": dict(sorted(per_class.items())),
    "class_c": {"findings": len(imp_rows), "settled": settled, "c1": n_c1, "c2": n_c2, "m": n_m, "e": n_e, "open": n_open,
                "by_kind": {k: {kk: imp4[(k, kk)] for kk, _ in KINDS} for k in ["c1", "c2", "m", "e"]}},
    "c1_indicators": {"settled": c1_settled, "with_indicator": with_ind, "above_0.1_unrounded": over_u,
                      "above_0.1_printed_digits": over_p,
                      "largest_of_the_others_unrounded": max(ind[f][0] for f in small),
                      "others_below_0.03_unrounded": [f for f in small if ind[f][0] < 0.03],
                      "others_below_0.03_printed_digits": [f for f in small if ind[f][1] < 0.03]},
    "compared_values": {"all": len(checks), "non_zero_tolerance": len(ratios), "zero_tolerance": len(zero_tol)}
    if checks else None,
}
Path("docs/research/article-numbers.json").write_text(json.dumps(numbers, ensure_ascii=False, indent=1) + "\n",
                                                     encoding="utf-8")
print("\n".join(out[:8]))
print("documents:", len(docs))
