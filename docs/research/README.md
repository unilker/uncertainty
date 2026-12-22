# Research notes

This folder is kept as if every entry will be read by a journal reviewer.

| File | Purpose |
|---|---|
| `research-log.md` | dated laboratory notebook: decisions (D), findings (F), open questions (Q) |
| `literature-review.md` | standards, methodological papers, competing software, gap analysis, search protocol |
| `validation-matrix.md` | verification matrix: every reference case, its source, published vs. computed values, tolerances |
| `article-numbers.md` | summary numbers for the article, generated from the library and the findings (`tools/research/article_stats.py`) |
| `article-numbers.json` | the counts of `article-numbers.md` for the scripts that draw figures and build supplements, so that no count is typed by hand (`tools/research/article_stats.py`, D133) |
| `finding-classes.tsv` | the register of the findings in force: class a, b, c or n of each finding (kept by hand; D12, D73, D134) |
| `class-c-impact.tsv` | the class c findings: effect (c1, c2, m, e), status, printed and recomputed value, and the size of the difference on the unrounded basis and at the printed digits (kept by hand; D84, D133) |
| `withdrawn-findings.tsv` | entries of the research log that are no longer findings, with the decision that withdrew each (D132) |
| `article-tables.md` | two tables of the article with their captions, copied from `article-numbers.md` (`tools/research/article_figures.py`) |
| `references.bib` | BibTeX of sources actually read or confirmed |
| `findings-index.md` | generated index of all findings and decisions (`tools/research/findings_index.py`) |
| `drive-inventory-2026-11.md` | the author's document folder: every file, its status and the order of use |
| `sources-provenance.md` | where every document read came from |
| `search-2026-10/` | raw data and scripts of the October 2026 literature search |
| `status.md` | where the work stands, what is pending and what comes next (TR) |
| `documents-needed.md` | paywalled / missing documents the author will obtain (TR) |
| `analytical-mc.md` | the Monte Carlo method and the second-order terms against closed forms (`core/tests/analytical_*.rs`) |
| `mc-resolution.md` | what the Monte Carlo comparisons of the library can detect: tolerances relative to u(y) and to the sampling error, kinds of statistics, features covered (`tools/research/mc_resolution.py`) |
| `robustness.md` | behaviour outside the worked examples: invalid input, undefined models, heavy tails, results out of range (`project/tests/robustness.rs`) |
| `test-coverage.md` | share of the Rust code executed by the tests, per crate and file (`tools/research/test_coverage.py`) |
| `c1-standalone.tsv` | the thirteen settled c1 findings recomputed without the program, with the indicators on the unrounded and on the rounded basis (`tools/research/c1_standalone.py --tsv`) |
| `iso17025-mapping.md` | ISO/IEC 17025:2017 clauses on uncertainty, reporting and software, mapped to the program and its gaps |
| `mc-seeds.md` | the seed-dependent reference values under other seeds: the Monte Carlo values by name and the other seed-dependent values, all with the tolerances of one rule, in four blocks of twenty seeds (`tools/research/mc_seeds.py`) |
| `heavy-tail-targets.md` | projects with a sampled input without a fourth moment and the Monte Carlo dispersion statistics that are not reference values there (`tools/research/heavy_tail_targets.py`) |
| `target-origins.tsv`, `target-origins.md` | origin of every recorded reference value: printed in the source, independent script, program first and then script, external program, origin open (`tools/research/target_origins.py`) |
| `printed-digits.md` | the reference values classed as printed in the source, looked up in the text of the documents: how many stand in the pages of their example as recorded, with another power of ten, elsewhere only or not at all, and which documents were not searched (`tools/research/printed_digits.py`; the texts of the documents are not part of the repository) |
| `validation-verdicts.md` | the verdict of the validation of JCGM 101:2008, clause 8, for every library project that has one, as recorded and with five other seeds; the counts quoted in the user guide, 4.4 (`tools/research/validation_verdicts.py`) |
| `generator-check.md` | what the generators of `tools/generators` write, set against the library: identical files and every kind of difference (`tools/research/generator_check.py`) |
| `known-limitations.md`, `limitations/` | known limitations of the program: for each the range of inputs, the smallest project file that shows it, the command, what the program returns, an independent reference value, whether it is present in the build that was run, and a workaround (`tools/research/known_limitations.py`); written again when the program changes |
| `known-limitations-0.1.5.md` | the same record written with the binary of release 0.1.5 (D145), kept as it was written then: the table of 14 items, without the section that was added to the script later |
| `known-limitations-0.1.6.md` | the same record written with the binary of release 0.1.6 (D153); written again with that binary when rows are added to the script. What was found after the release is in its section "Found after the release" and is not counted in its table |

Rules: cite primary sources by clause; mark anything not yet read as
*to verify*; never edit past log entries — add a new dated entry instead;
every number in the article must be reproducible from the repository.
