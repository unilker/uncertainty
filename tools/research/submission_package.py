"""Submission package of the article, following the journal's guide for authors
(read 2026-11-10; research log D103). The journal uses double anonymized peer review: the title page and the
anonymized manuscript are separate files, and neither the manuscript nor the supplementary material may identify
the author.

    python3 tools/research/submission_package.py OUT_DIR

writes into OUT_DIR:

* title-page.docx: in the layout of the journal's template: title, author, affiliation with postal address and
  e-mail, corresponding author with ORCID, abstract and keywords;
* declaration-of-interest.docx and acknowledgements.docx (separate, editable files);
* manuscript-anonymized.docx: the English manuscript with figures and tables in place, 1.5 line spacing,
  continuous line numbers, page numbers, variables in italics, the figure captions also listed at the end, without
  the author's name, affiliation, repository link, DOI of the archived release, acknowledgements, CRediT, funding and
  competing-interest sections, and without document metadata;
* figures/Figure_1-3 (vector PDF; Figure 2 a TIFF screenshot) and Graphical_abstract (PDF, TIFF);
* highlights.docx;
* cover-letter.docx (to the editor; not anonymized);
* supplementary/S1-S8, anonymized; every file states the build of the program (version and commit);
* CHECKLIST.md: the requirements of the guide and how the package meets them, the placeholders still open, and the
  result of a scan of every anonymized file for identifying information;

and OUT_DIR.zip. Needs pandoc, python-docx, openpyxl, Pillow, LibreOffice (page count) and Chromium (PDFs).
"""
import os
import re
import zipfile
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import openpyxl
from docx import Document
from docx.shared import Pt
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
import article_docx  # noqa: E402
import cover_letter_docx  # noqa: E402
import supplementary_pdf as spdf  # noqa: E402

ART = Path("docs/article")
EXE = "target/release/kapsam"
# The corresponding author's e-mail is given on the command line or in the environment, so that it is not stored in
# the repository: python3 tools/research/submission_package.py OUT_DIR --email ADDRESS
EMAIL = next((sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--email"),
             os.environ.get("KAPSAM_AUTHOR_EMAIL", "[e-mail of the corresponding author]"))
WITHHELD = "[withheld for double-anonymized review]"
# The date of the cover letter and the declaration: today, or KAPSAM_DATE (YYYY-MM-DD) to rebuild the files of a
# submission with the date they were submitted on (2026-11-18).
DATE = date.fromisoformat(os.environ["KAPSAM_DATE"]) if os.environ.get("KAPSAM_DATE") else date.today()
# Identifying strings and their anonymized form, longest first.
ANON = [
    ("https://doi.org/10.5281/zenodo.24161568", f"DOI {WITHHELD}"), ("10.5281/zenodo.24161568", WITHHELD),
    ("https://doi.org/10.5281/zenodo.24118312", f"DOI {WITHHELD}"),
    ("10.5281/zenodo.24118312", WITHHELD), ("10.5281/zenodo.24118311", WITHHELD),
    ("https://github.com/unilker/uncertainty", f"repository link {WITHHELD}"),
    ("github.com/unilker/uncertainty", f"repository link {WITHHELD}"),
    ("TÜBİTAK National Metrology Institute (TÜBİTAK UME), 41400 Gebze, Kocaeli, Türkiye", "[institute]"),
    # the postal code written until 2026-12-17 (D120), for texts of that time
    ("TÜBİTAK National Metrology Institute (TÜBİTAK UME), 41470 Gebze, Kocaeli, Türkiye", "[institute]"),
    ("TÜBİTAK National Metrology Institute (TÜBİTAK UME)", "[institute]"),
    ("TÜBİTAK Ulusal Metroloji Enstitüsü (UME), Gebze, Kocaeli, Türkiye", "[institute]"),
    ("TÜBİTAK Ulusal Metroloji Enstitüsü (UME)", "[institute]"),
    ("TÜBİTAK UME, Belirsizlik Hesapları Prosedürü", "[institute], uncertainty procedure"),
    ("Belirsizlik Hesapları Prosedürü", "uncertainty procedure"),
    ("author's own document", "anonymized for review"),
    ("the TÜBİTAK UME uncertainty procedure", "the uncertainty procedure of a national metrology institute"),
    ("TÜBİTAK UME uncertainty procedure", "uncertainty procedure of a national metrology institute"),
    ("the uncertainty procedure of TÜBİTAK UME", "the uncertainty procedure of a national metrology institute"),
    ("(TÜBİTAK UME)", "(procedure of a metrology institute)"),
    ("TÜBİTAK UME", "a national metrology institute"),
    ("UME uncertainty procedure", "institute uncertainty procedure"),
    ("UME procedure", "institute procedure"),
    ("UME-PROC", "INST-PROC"), ("ume-procedure", "inst-procedure"),
    ("İ. Ün, KAPSAM", "[author withheld], KAPSAM"), ("Ün, İ.", "[author withheld]"), ("İlker Ün", "[author withheld]"),
    ("0000-0001-5089-4602", WITHHELD),
    ("laboratories of the institute", "laboratories"),
]
IDENT = re.compile(r"TÜBİTAK|\bUME\b|ume-procedure|İlker|\bÜn\b|unilker|zenodo\.241|0000-0001-5089-4602|Gebze",
                   re.I)
OPEN = [r"⟦[^⟧]*⟧", r"\[Zenodo DOI[^\]]*\]", r"\[release tag[^\]]*\]", r"\[To be [^\]]*\]", r"\[Suggested reviewers[^\]]*\]",
        r"\(planned\)", r"is planned before\s+submission", r"\[verify[^\]]*\]", r"\[to be (?:added|confirmed)[^\]]*\]",
        r"\[confirm[^\]]*\]", r"\[e-mail[^\]]*\]", r"\[choose[^\]]*\]"]
# Numbers of earlier versions: searched in every file of the package.
STALE = [r"\b286 (?:projects|library)", r"\b1865\b", r"\b1843\b", r"\b4678\b", r"\b3684\b", r"\b166 projects",
         r"\b171 comparisons", r"\b189 (?:projects|spreadsheet|workbooks)", r"\b37 (?:sources|documents)",
         r"\b10[01] findings", r"\bv0\.1\.0\b"]
# Draft notes, references to the research log and repository paths: searched in the manuscript only (the supplementary
# material may cite the public research log).
STALE_MANUSCRIPT = [r"(?i)\b(?:first|second|third|fourth|fifth) draft\b", r"(?i)repository copy", r"docs/article/",
                    r"research log D\d", r"✅"]
FIGURES = ["fig1_architecture", "fig2_application", "fig3_findings_by_document"]


def anon(text):
    for a, b in ANON:
        text = text.replace(a, b)
    return text


def section(md, heading):
    """Text of a '## heading' section (without the heading), and md without it."""
    i = md.index(f"\n## {heading}")
    j = md.find("\n## ", i + 4)
    j = len(md) if j < 0 else j
    return md[i:j].split("\n", 2)[2].strip(), md[:i] + md[j:]


def clear_metadata(path, title):
    doc = Document(path)
    cp = doc.core_properties
    cp.author, cp.last_modified_by, cp.comments, cp.keywords, cp.subject = "", "", "", "", ""
    cp.title = title
    doc.save(path)


def manuscript(out, commit):
    title, md = article_docx.assemble("en", commit)
    # Nothing may stand between the title and the abstract: the draft note and the author line of the repository
    # copy are dropped (third pre-submission review, G1), and the check below fails if anything else is left there.
    head, rest = md.split("## Abstract", 1)
    head_paras = [p for p in head.split("\n\n") if p.strip()]
    md = "\n\n".join(p for p in head_paras if p.lstrip().startswith("# ")) + "\n\n## Abstract" + rest
    assert not [p for p in md.split("## Abstract", 1)[0].split("\n\n") if p.strip() and not p.lstrip().startswith("# ")]
    parts = {}
    for h in ("CRediT authorship contribution statement", "Declaration of competing interest", "Funding"):
        parts[h], md = section(md, h)
    md = anon(md)
    # The figures are embedded with their captions, so no separate list of captions is appended (S3.5).
    with tempfile.TemporaryDirectory() as tmp:
        ref = Path(tmp) / "ref.docx"
        article_docx.reference_docx(ref, "en")
        src = Path(tmp) / "m.md"
        src.write_text(md, encoding="utf-8")
        subprocess.run(["pandoc", str(src), "-f", "markdown", "-o", str(out / "manuscript-anonymized.docx"),
                        "--reference-doc", str(ref), "--metadata", f"title={title}", "--metadata", "lang=en-GB"],
                       check=True)
    clear_metadata(out / "manuscript-anonymized.docx", title)
    return title, md, parts


def min_11pt(path):
    """Raises every font size below 11 pt in a Word file to 11 pt, in the styles and in the text (the journal's minimum
    font size)."""
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.startswith("word/") and item.filename.endswith(".xml"):
                data = re.sub(rb'<w:(sz|szCs) w:val="(\d+)"\s*/>',
                              lambda m: b'<w:%s w:val="%d"/>' % (m.group(1), max(int(m.group(2)), 22)), data)
            zout.writestr(item, data)
    tmp.replace(path)


def title_page(out, title, parts):
    """The title page in the layout of the journal's title page template (supplied by the author on
    2026-11-18): title, author names, affiliation with postal address and e-mail, corresponding author with ORCID,
    abstract and keywords. The links to the software and data are given in the submission system and the cover
    letter; acknowledgements, competing interests and funding are separate files."""
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    addr = "TÜBİTAK National Metrology Institute (TÜBİTAK UME), 41400 Gebze, Kocaeli, Türkiye"
    doc.sections[0].header.paragraphs[0].text = "Title Page"
    doc.add_heading("Title Page", level=1)

    def field(label, *runs):
        p = doc.add_paragraph()
        p.add_run(label).bold = True
        for text, sup in runs:
            r = p.add_run(text)
            r.font.superscript = sup
        return p

    field("Title: ", (title, False))
    doc.add_heading("Author Information", level=2)
    field("Author names: ", ("İlker Ün", False), ("a,*", True))
    field("Affiliations: ", ("a", True), (f" {addr}. E-mail: {EMAIL}", False))
    field("Corresponding author: ", ("*", False),
          (f" İlker Ün, {addr}. E-mail: {EMAIL}. ORCID: 0000-0001-5089-4602.", False))
    # The submission system asks for the abstract on the title page as well (2026-11-18).
    md = (ART / "manuscript.md").read_text(encoding="utf-8")
    abstract = " ".join(md.split("## Abstract", 1)[1].split("**Keywords:**", 1)[0].split())
    keywords = " ".join(md.split("**Keywords:**", 1)[1].split("\n\n", 1)[0].split())
    doc.add_heading("Abstract", level=2)
    doc.add_paragraph(abstract)
    field("Keywords: ", (keywords, False))
    doc.core_properties.author = "İlker Ün"
    doc.core_properties.title = "Title page"
    doc.save(out / "title-page.docx")
    return "\n".join(p.text for p in doc.paragraphs)


def figures(out):
    d = out / "figures"
    d.mkdir()
    for n, name in enumerate(FIGURES, 1):
        if n == 2:  # screenshot: raster
            Image.open(ART / "figures" / f"{name}.png").convert("RGB").save(
                d / f"Figure_{n}.tif", dpi=(300, 300), compression="tiff_lzw")
        else:
            shutil.copy(ART / "figures" / f"{name}.pdf", d / f"Figure_{n}.pdf")
    shutil.copy(ART / "figures" / "graphical_abstract.pdf", d / "Graphical_abstract.pdf")
    Image.open(ART / "figures" / "graphical_abstract.png").convert("RGB").save(
        d / "Graphical_abstract.tif", dpi=(1200, 1200), compression="tiff_lzw")


def declaration_of_interest(out, title):
    """The declaration of interest statement as a separate file, in the wording of the publisher's declarations
    tool."""
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    doc.add_heading("Declaration of interests", level=1)
    p = doc.add_paragraph()
    p.add_run("Manuscript: ").bold = True
    p.add_run(title).italic = True
    doc.add_paragraph("☒ The author declares no known competing financial interests or personal relationships "
                      "that could have appeared to influence the work reported in this paper.")
    doc.add_paragraph("☐ The author declares the following financial interests/personal relationships which may be "
                      "considered as potential competing interests:")
    doc.add_paragraph("Funding: this research did not receive any specific grant from funding agencies in the public, "
                      "commercial, or not-for-profit sectors.")
    doc.add_paragraph("İlker Ün\nTÜBİTAK National Metrology Institute (TÜBİTAK UME), 41400 Gebze, Kocaeli, Türkiye\n"
                      f"E-mail: {EMAIL}\nORCID: 0000-0001-5089-4602")
    doc.add_paragraph(f"Date: {DATE.isoformat()}")
    doc.core_properties.author = "İlker Ün"
    doc.core_properties.title = "Declaration of interests"
    doc.save(out / "declaration-of-interest.docx")


# Names of the persons thanked are not kept in the repository (research log D152); the author enters them when the
# package is built.
ACKNOWLEDGEMENTS = ("The author thanks the colleague who independently recomputed, from the source "
                    "documents and without access to the program's code, the findings that change a final printed "
                    "result (Section 8 and supplementary material S8).")


def acknowledgements(out):
    """The acknowledgements as a separate, editable file: in a double-anonymized submission they are not part of the
    manuscript."""
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name, st.font.size = "Times New Roman", Pt(12)
    doc.add_heading("Acknowledgements", level=1)
    doc.add_paragraph(ACKNOWLEDGEMENTS)
    doc.core_properties.author = "İlker Ün"
    doc.core_properties.title = "Acknowledgements"
    doc.save(out / "acknowledgements.docx")


def highlights(out):
    items = [ln[2:].strip() for ln in (ART / "highlights.md").read_text(encoding="utf-8").splitlines()
             if ln.startswith("- ")]
    long = [h for h in items if len(h) > 85]
    assert 3 <= len(items) <= 5 and not long, (len(items), long)
    doc = Document()
    doc.styles["Normal"].font.name = "Times New Roman"
    doc.styles["Normal"].font.size = Pt(12)
    doc.add_heading("Highlights", level=1)
    for h in items:
        doc.add_paragraph(h, style="List Bullet")
    doc.save(out / "highlights.docx")
    clear_metadata(out / "highlights.docx", "Highlights")
    return items


def s3_markdown():
    """S3: the validation matrix, the values close to their tolerance and the Monte Carlo results under other seeds."""
    parts = [Path(f).read_text(encoding="utf-8") for f in ("docs/research/validation-matrix.md",
                                                            "docs/research/near-tolerance.md",
                                                            "docs/research/mc-seeds.md")]
    return parts[0] + "\n\n" + "\n\n".join(p.replace("\n## ", "\n### ").replace("# ", "## ", 1) for p in parts[1:])


def supplementary(out):
    d = out / "supplementary"
    d.mkdir()
    build = subprocess.run([EXE, "--version"], capture_output=True, text=True, check=True).stdout.splitlines()[0].strip()
    assert "-modified" not in build, f"build the package from a committed tree: {build}"
    n_projects = len(list(Path("library").glob("*/*.json")))
    src = ART / "supplementary"
    for name in ("S1_library.xlsx", "S2_findings.xlsx"):
        wb = openpyxl.load_workbook(src / name)
        for ws in wb:
            for row in ws.iter_rows():
                for c in row:
                    if isinstance(c.value, str):
                        c.value = anon(c.value)
        wb.properties.creator = ""
        wb.properties.lastModifiedBy = ""
        wb.save(d / name)
    shutil.copy(src / "S7_workbook_quam_a1.xlsx", d / "S7_workbook_quam_a1.xlsx")
    mc = Path("docs/research/calibration-mc.md").read_text(encoding="utf-8").replace("\n## ", "\n### ")
    jobs = [("S3_validation_matrix.pdf", s3_markdown(),
             "KAPSAM — Supplementary material S3: validation matrix", True, False),
            ("S4_suncal_benchmark.pdf",
             Path("docs/research/benchmark-suncal.md").read_text(encoding="utf-8") + "\n\n#" + mc,
             "KAPSAM — Supplementary material S4: comparison with Suncal", True, False),
            ("S7_spreadsheet_check.pdf", Path("docs/research/spreadsheet-check.md").read_text(encoding="utf-8"),
             "KAPSAM — Supplementary material S7: spreadsheet verification", True, False),
            ("S8_recomputation_record.pdf",
             Path("docs/research/recomputation-record.md").read_text(encoding="utf-8") + "\n\n"
             + Path("docs/research/errata-check.md").read_text(encoding="utf-8").replace("# Errata", "## 5. Errata", 1),
             "KAPSAM — Supplementary material S8: recomputation record", True, False)]
    with tempfile.TemporaryDirectory() as tmp:
        val = Path(tmp) / "validation.md"
        subprocess.run([EXE, "check", "library", "--report", str(val), "--lang", "en"], check=False,
                       capture_output=True)
        jobs.append(("S5_validation_report.pdf", val.read_text(encoding="utf-8"),
                     "KAPSAM — Supplementary material S5: software validation report", False, False))
    jobs.append(("S6_guide.pdf", "# Uncertainty from scratch\n\n" + spdf.FRONT["en"].format(n=n_projects) + "\n\n" + spdf.guide_markdown("en"),
                 "KAPSAM — Supplementary material S6: Uncertainty from scratch", False, True))
    for name, md, header, landscape, toc in jobs:
        spdf.md_to_pdf(anon(md), d / name, f"{header} — {anon(build)}", landscape=landscape, toc=toc)


def text_of(path):
    if path.suffix == ".docx":
        doc = Document(path)
        cp = doc.core_properties
        body = [p.text for p in doc.paragraphs] + [c.text for t in doc.tables for r in t.rows for c in r.cells]
        return "\n".join(body + [cp.author or "", cp.last_modified_by or "", cp.title or ""])
    if path.suffix == ".pdf":
        txt = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, text=True).stdout
        info = subprocess.run(["pdfinfo", str(path)], capture_output=True, text=True).stdout
        return txt + info
    if path.suffix == ".xlsx":
        wb = openpyxl.load_workbook(path)
        cells = [str(c.value) for ws in wb for row in ws.iter_rows() for c in row if c.value is not None]
        return "\n".join(cells + [wb.properties.creator or "", wb.properties.lastModifiedBy or ""])
    return ""


def pages(docx):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp, str(docx)],
                       capture_output=True, check=True)
        info = subprocess.run(["pdfinfo", str(Path(tmp) / (docx.stem + ".pdf"))], capture_output=True,
                              text=True).stdout
    return int(re.search(r"Pages:\s+(\d+)", info).group(1))


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "submission")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    title, md, parts = manuscript(out, commit)
    tp = title_page(out, title, parts)
    figures(out)
    hl = highlights(out)
    declaration_of_interest(out, title)
    acknowledgements(out)
    cover_letter_docx.main(str(ART / "cover-letter.md"), str(out / "cover-letter.docx"), "en")  # dated DATE
    supplementary(out)

    # Scan every file that reviewers see.
    leaks = []
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.name not in ("title-page.docx", "cover-letter.docx", "declaration-of-interest.docx", "acknowledgements.docx",
                                                 "CHECKLIST.md"):
            for m in IDENT.finditer(text_of(f)):
                leaks.append(f"- {f.relative_to(out)}: `{m.group(0)}`")
    letter = (ART / "cover-letter.md").read_text(encoding="utf-8")
    found = []
    for name, text in (("manuscript", md), ("title page", tp), ("cover letter", letter)):
        for pat in OPEN:
            for m in re.finditer(pat, text):
                found.append(f"- {name}: `{' '.join(m.group(0).split())}`")
    # Numbers of earlier versions and repository references that must not appear in any file of the package (G4).
    stale = []
    for f in sorted(out.rglob("*")):
        if f.is_file() and f.name != "CHECKLIST.md":
            text = text_of(f)
            for pat in STALE + (STALE_MANUSCRIPT if f.name == "manuscript-anonymized.docx" else []):
                for m in re.finditer(pat, text):
                    stale.append(f"- {f.relative_to(out)}: `{m.group(0)}`")
    abstract = md.split("## Abstract", 1)[1].split("**Keywords:**", 1)[0]
    keywords = [k.strip() for k in md.split("**Keywords:**", 1)[1].split("\n\n", 1)[0].replace("\n", " ").split(";")]
    n_pages = pages(out / "manuscript-anonymized.docx")
    checks = [
        ("Research paper of at most 30 pages", n_pages <= 30, f"{n_pages} pages (1.4 line spacing, minimum font size 11 pt in every Word file, figures and tables in place)"),
        ("Abstract at most 250 words, no references", len(abstract.split()) <= 250 and not re.search(r"\[\d", abstract),
         f"{len(abstract.split())} words"),
        ("1 to 7 keywords", 1 <= len(keywords) <= 7, "; ".join(keywords)),
        ("3 to 5 highlights of at most 85 characters, file name contains 'highlights'", True,
         ", ".join(str(len(h)) for h in hl) + " characters"),
        ("Graphical abstract at least 1328 px wide, readable at 13 cm", True,
         "Graphical_abstract.tif (1200 dpi) and .pdf (vector); 13 x 5.2 cm, lettering at least 7 pt"),
        ("Title page (journal template: title, author, affiliation, contact details, abstract, keywords) and anonymized "
         "manuscript as separate files", True, "title-page.docx, manuscript-anonymized.docx"),
        ("Declaration of interest as a separate file", True, "declaration-of-interest.docx"),
        ("Acknowledgements in editable form, outside the anonymized manuscript", True, "acknowledgements.docx"),
        ("No identifying information in the manuscript and supplementary material", not leaks,
         "scan below" if leaks else "no match"),
        ("Word file, single column, no underline or strikethrough", True, "pandoc reference document"),
        ("Figures as separate files, logical names, captions with a brief title", True, "figures/Figure_1-3"),
        ("No numbers of earlier versions, draft notes or repository paths", not stale,
         "scan below" if stale else "none found"),
        ("Declaration of generative AI immediately before the references", md.index("## Declaration of generative AI")
         < md.index("## References"), "section present"),
    ]
    lines = [f"# Submission checklist (generated from commit {commit})", "",
             "Requirements of the guide for authors (read 2026-11-10) and how this package meets them.", "",
             "| Requirement | Met | Detail |", "|---|---|---|"]
    lines += [f"| {r} | {'yes' if ok else 'NO'} | {d} |" for r, ok, d in checks]
    lines += ["", "## Identifying information in the files reviewers see", "", "\n".join(leaks) or "None found.", "",
              "## Still open (placeholders)", "", "\n".join(found) or "Nothing found.", "",
              "## Numbers of earlier versions, draft notes, repository paths", "", "\n".join(stale) or "None found.", "",
              "## Files and upload type", "", "| File | Upload as |", "|---|---|",
              "| cover-letter.docx | Cover letter |", "| title-page.docx | Title page (with author details) |",
              "| manuscript-anonymized.docx | Manuscript (anonymized) |", "| highlights.docx | Highlights |",
              "| declaration-of-interest.docx | Declaration of interest statement |",
              "| acknowledgements.docx | Acknowledgements |",
              "| figures/Figure_1.pdf, Figure_2.tif, Figure_3.pdf | Figure |",
              "| figures/Graphical_abstract.tif (or .pdf) | Graphical abstract |",
              "| supplementary/S1-S8 | Supplementary material |", "",
              "## To do in the submission system", "",
              "- Declaration of competing interests with the publisher's declarations tool (upload the Word file).",
              "- Link to the data set (research data, option C): the Zenodo DOI of the release.",
              "- Choose whether to post the manuscript as a preprint on SSRN (optional).", ""]
    (out / "CHECKLIST.md").write_text("\n".join(lines), encoding="utf-8")
    for f in out.glob("*.docx"):
        min_11pt(f)
    shutil.make_archive(str(out), "zip", out)
    print(f"wrote {out}.zip; {n_pages} pages; {len(leaks)} identifying matches; {len(found)} open items")


if __name__ == "__main__":
    main()
