"""Search of the source documents for the reference values classed as "printed in the source".

`docs/research/target-origins.tsv` classes a recorded reference value as printed where the reference statement of
its project says so. This script reads the numbers out of the text of the cited document and looks for each such
value among them. A number of the text and a recorded value are compared by their significant digits (leading and
trailing zeros apart) and by the place of the decimal sign. Because a short number can stand anywhere in a long
document, the place counts as well: the projects of one example (the same beginning of the name up to the number of
the example) are taken together, the stretch of the text in which most of their values are found is taken as the
pages of the example, and a value counts as found only inside it. Where a document is given as several files (two
parts, a list of errata), each file has its own stretch.

* *as recorded*: in the pages of the example a number has the same digits and the same place of the decimal sign;
* *another power of ten*: there a number has the same digits, the decimal sign stands elsewhere (another unit, a
  percentage, a factor 10ⁿ written beside the number);
* *elsewhere only*: the digits stand in the document, but not in the pages of the example;
* *not found*: no number of the document has these digits.

For a value with two significant digits a match says little; these are only counted, and the ones whose digits
do not stand in the pages of the example are listed. Values with one digit are not searched. The documents are not part of the repository:
each is given as a text file (for example the output of `pdftotext -layout`).

    python3 tools/research/printed_digits.py --doc "PREFIX=NAME=FILE[,FILE...]" ... [--out docs/research/printed-digits.md]

PREFIX is the beginning of the project names the document belongs to, NAME the name written into the record. The
example of a project is PREFIX and the next part of its name; "PREFIX:2" takes the next two parts.
"""
import argparse
import collections
import csv
import decimal
import itertools
import re
import sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--doc", action="append", default=[], help="PREFIX=NAME=FILE[,FILE...]")
ap.add_argument("--tsv", default="docs/research/target-origins.tsv")
ap.add_argument("--out")
ap.add_argument("--lines", action="store_true", help="print the line of the document for each value found with another power of ten")
args = ap.parse_args()

NUMBER = re.compile(r"(?<![\d.,])\d+(?:[.,]\d+)?(?![\d])")
WINDOW = 700  # lines of text taken as the pages of one example (about ten pages)


def key(text):
    """(significant digits without leading and trailing zeros, place of the decimal sign) of a decimal number."""
    whole, _, frac = text.replace(",", ".").partition(".")
    digits = (whole + frac).lstrip("0")
    place = len(whole.lstrip("0")) if whole.strip("0") else -(len(frac) - len(frac.lstrip("0")))
    return digits.rstrip("0"), place


docs = []  # (prefix, name, {digits: {(place, line)}}, parts of the name that make the example, ends of the files)
for item in args.doc:
    prefix, name, files = item.split("=", 2)
    prefix, _, depth = prefix.partition(":")
    texts = [Path(f).read_text(encoding="utf-8", errors="replace") for f in files.split(",")]
    raw = "\n".join(texts)
    ends = list(itertools.accumulate(t.count("\n") + 1 for t in texts))  # first line after each file
    for a, b in (("\u2212", "-"), ("\u00a0", " "), ("\u202f", " "), ("\u2009", " ")):
        raw = raw.replace(a, b)
    numbers = collections.defaultdict(set)
    # the text as it is; with the spaces of digit grouping removed (groups of three, and any single space between
    # digits); each of them also with the spaces at a decimal sign removed. No variant changes the lines.
    variants = [raw, re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", raw), re.sub(r"(?<=\d) (?=\d)", "", raw)]
    variants += [re.sub(r"(?<=\d) ?([.,]) ?(?=\d)", r"\1", v) for v in variants] + \
                [re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", re.sub(r"(?<=\d) ?([.,]) ?(?=\d)", r"\1", raw))]
    for text in variants:
        for number, line in enumerate(text.split("\n")):
            for m in NUMBER.finditer(line):
                digits, place = key(m.group(0))
                if digits:
                    numbers[digits].add((place, number))
    docs.append((prefix, name, numbers, int(depth or 1), ends, raw.split("\n")))

rows = [r for r in csv.DictReader(open(args.tsv, encoding="utf-8"), delimiter="\t") if r["origin"] == "printed in the source"]
short, unsearched = 0, collections.Counter()
groups = collections.defaultdict(list)  # (document, example) -> [(row, digits, place)]
for r in rows:
    doc = next((d for d in docs if r["project"].startswith(d[0])), None)
    if doc is None:
        unsearched[re.match(r"[a-z]+[0-9]*", r["project"]).group(0)] += 1
        continue
    digits, place = key(format(abs(decimal.Decimal(r["reference"])), "f"))
    if len(digits) < 2:
        short += 1
        continue
    example = doc[0] + "-".join(r["project"][len(doc[0]):].split("-")[:doc[3]])
    groups[(docs.index(doc), example)].append((r, digits, place))

found = collections.Counter()
missing, shifted, elsewhere, exact, two = [], [], [], [], [0, []]
per_doc = collections.defaultdict(lambda: [0, 0, 0, 0])
for (d, example), members in sorted(groups.items()):
    numbers, name = docs[d][2], docs[d][1]
    lines = [sorted({line for _, line in numbers.get(digits, ())}) for _, digits, _ in members]
    long_ones = [(m, ls) for m, ls in zip(members, lines) if len(m[1]) >= 3 and ls] or list(zip(members, lines))
    # in each file of the document, the window of WINDOW lines in which the most values of the example are found
    # (longer numbers weigh more); a file counts if its window holds at least a third of the best one, or if the
    # file is no longer than two windows (a list of errata)
    windows = []
    for first, end in zip([0] + docs[d][4], docs[d][4]):
        best, best_score = None, 0
        for start in sorted({line for _, ls in long_ones for line in ls if first <= line < end}):
            score = sum(min(len(digits), 6) ** 2 for (_, digits, _), ls in long_ones
                        if any(start <= line < min(start + WINDOW, end) for line in ls))
            if score > best_score:
                best, best_score = start, score
        if best is not None:
            windows.append((best_score, max(first, best - WINDOW // 2), min(end, best + WINDOW + WINDOW // 2), end - first))
    top = max((w[0] for w in windows), default=0)
    windows = [w for w in windows if 3 * w[0] >= top or w[3] <= 2 * WINDOW]
    for (r, digits, place), ls in zip(members, lines):
        if len(digits) == 2:  # two digits stand in any document; only their absence from the pages says something
            if any(low <= line < high for _, line in numbers.get(digits, ()) for _, low, high, _ in windows):
                two[0] += 1
            else:
                two[1].append(r)
            continue
        per_doc[name][0] += 1
        if not ls:
            missing.append(r)
            continue
        inside = {p for p, line in numbers[digits] if any(low <= line < high for _, low, high, _ in windows)}
        if place in inside:
            found[min(len(digits), 5)] += 1
            per_doc[name][1] += 1
            if args.lines and len(digits) == 3:
                hits = sorted(line for p, line in numbers[digits] if p == place and any(low <= line < high for _, low, high, _ in windows))
                exact.append((r, [" ".join(docs[d][5][h].split()) for h in hits[:3]]))
        elif inside:
            where = min(line for _, line in numbers[digits] if any(low <= line < high for _, low, high, _ in windows))
            shifted.append((r, len(digits), " ".join(docs[d][5][where].split())))
            per_doc[name][2] += 1
        else:
            elsewhere.append(r)
            per_doc[name][3] += 1

searched = sum(found.values()) + len(shifted) + len(elsewhere) + len(missing)
weak = [r for r, n, _ in shifted if n == 3]
out = ["# The printed reference values in the source documents", "",
       "Written by `tools/research/printed_digits.py` from `target-origins.tsv` and the text of the documents named "
       "below, which are not part of the repository. The script reads the numbers out of the text of a document and "
       "looks among them for every reference value that is classed as printed in the source and belongs to a project "
       "citing the document. Numbers are compared by their significant digits and by the place of the decimal sign, "
       f"and a value counts as found only in the pages of its example: the stretch of {WINDOW} lines of the text in which "
       "most values of the projects of that example are found, with half as much before and after. For a value with "
       "two significant digits a match says little, so these are only counted; values with one digit are not searched.", "",
       f"- values classed as printed in the source: {len(rows)}",
       f"- of them in projects of the documents searched, with three or more significant digits: {searched}",
       f"- found as recorded in the pages of the example: {sum(found.values())} (three digits {found[3]}, four digits {found[4]}, five or more {found[5]})",
       f"- found there with another power of ten (another unit, a percentage, a factor 10ⁿ beside the number): {len(shifted)}, "
       f"of them with three digits {len(weak)}",
       f"- digits in the document, but not in the pages of the example: {len(elsewhere)}",
       f"- not found: {len(missing)}",
       f"- values with two significant digits: {two[0] + len(two[1])}; the digits stand in the pages of the example for {two[0]} "
       f"and do not for {len(two[1])}",
       f"- values with one significant digit, not searched: {short}",
       f"- projects of documents that were not searched: {sum(unsearched.values())}", "",
       "## Documents searched", "",
       "| Document | Values searched | As recorded | Another power of ten | Elsewhere only | Not found |", "|---|---:|---:|---:|---:|---:|"]
out += [f"| {name} | {n} | {k} | {j} | {e} | {n - k - j - e} |" for name, (n, k, j, e) in sorted(per_doc.items())]
out += ["", "## Values not found in the pages of their example", ""]
if missing or elsewhere:
    out += ["Each of these was looked up by hand; the basis of the class says what the document prints.", "",
            "| Project | Value | Recorded | Basis of the class |", "|---|---|---:|---|"]
    out += [f"| `{r['project']}` | `{r['value']}` | {r['reference']} | {r['basis']} |" for r in elsewhere + missing]
else:
    out += ["None."]
out += ["", "## Not searched", "",
        "The values of these groups of projects are classed as printed on the reference statement of the project alone: "
        + ", ".join(f"`{k}` {v}" for k, v in sorted(unsearched.items())) + ".", ""]
text = "\n".join(out)
if args.out:
    Path(args.out).write_text(text, encoding="utf-8")
for r in two[1]:
    print("  two digits, not in the pages:", r["project"], r["value"], r["reference"], "±", r["tolerance"], "|", r["basis"][:50])
print(f"printed {len(rows)}: searched {searched}, as recorded {sum(found.values())}, another power of ten {len(shifted)} "
      f"(three digits {len(weak)}), elsewhere only {len(elsewhere)}, not found {len(missing)}, short {short}, "
      f"two digits {two[0]} + {len(two[1])}, not searched {sum(unsearched.values())}")
if args.lines:
    for r, hits in exact:
        print(f"  = {r['project']} {r['value']} {r['reference']} | " + " ¦ ".join(h[:110] for h in hits))
    for r, n, line in shifted:
        print(f"  {r['project']} {r['value']} {r['reference']} | {line[:150]}")
for r in elsewhere:
    print("  elsewhere only:", r["project"], r["value"], r["reference"], "±", r["tolerance"], "|", r["basis"][:50])
for r in missing:
    print("  not found:", r["project"], r["value"], r["reference"], "±", r["tolerance"], "|", r["basis"][:50])
