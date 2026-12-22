# The printed reference values in the source documents

Written by `tools/research/printed_digits.py` from `target-origins.tsv` and the text of the documents named below, which are not part of the repository. The script reads the numbers out of the text of a document and looks among them for every reference value that is classed as printed in the source and belongs to a project citing the document. Numbers are compared by their significant digits and by the place of the decimal sign, and a value counts as found only in the pages of its example: the stretch of 700 lines of the text in which most values of the projects of that example are found, with half as much before and after. For a value with two significant digits a match says little, so these are only counted; values with one digit are not searched.

- values classed as printed in the source: 1452
- of them in projects of the documents searched, with three or more significant digits: 676
- found as recorded in the pages of the example: 553 (three digits 303, four digits 115, five or more 135)
- found there with another power of ten (another unit, a percentage, a factor 10ⁿ beside the number): 115, of them with three digits 34
- digits in the document, but not in the pages of the example: 4
- not found: 4
- values with two significant digits: 265; the digits stand in the pages of the example for 265 and do not for 0
- values with one significant digit, not searched: 225
- projects of documents that were not searched: 286

## Documents searched

| Document | Values searched | As recorded | Another power of ten | Elsewhere only | Not found |
|---|---:|---:|---:|---:|---:|
| EA-4/02 M:2022 | 18 | 13 | 5 | 0 | 0 |
| EMUE compendium of examples (2021) | 12 | 8 | 4 | 0 | 0 |
| EURAMET cg-18 v4.0 (2015) | 94 | 65 | 29 | 0 | 0 |
| EURAMET cg-19 v4.1 (2025) | 4 | 4 | 0 | 0 | 0 |
| Eurachem/CITAC MUPR, 1st ed. (2026) | 32 | 23 | 9 | 0 | 0 |
| Eurachem/CITAC QUAM:2012 | 16 | 16 | 0 | 0 | 0 |
| Eurachem/CITAC UfS:2019, with its errata 1.4a (2023) | 45 | 45 | 0 | 0 | 0 |
| ISO 21748:2017 | 4 | 4 | 0 | 0 | 0 |
| ISO 5725-2:2019 and ISO 5725-3 (1994 and 2023) | 102 | 96 | 2 | 4 | 0 |
| ISO 6143:2025 | 67 | 20 | 47 | 0 | 0 |
| JCGM 100:2008 | 8 | 7 | 1 | 0 | 0 |
| JCGM 101:2008, with JCGM GUM-5:2026 and JCGM 100:2008 | 17 | 17 | 0 | 0 | 0 |
| JCGM 102:2011, with JCGM GUM-5:2026 | 76 | 74 | 0 | 0 | 2 |
| JCGM 106:2012 | 3 | 2 | 0 | 0 | 1 |
| JCGM GUM-5:2026 | 20 | 19 | 1 | 0 | 0 |
| NIST Technical Note 1900 (2015) | 31 | 21 | 10 | 0 | 0 |
| NIST Uncertainty Machine, user's manual 1.4 (2020), with JCGM 100:2008 | 19 | 17 | 2 | 0 | 0 |
| Nordtest TR 537 ed. 4 (2017) | 17 | 17 | 0 | 0 | 0 |
| Nordtest TR 569 ed. 6 (2026) | 49 | 48 | 0 | 0 | 1 |
| Possolo & Meija, Measurement Uncertainty: A Reintroduction, 2nd ed. (2022) | 7 | 7 | 0 | 0 | 0 |
| UKAS M3003 ed. 6 (2024) | 35 | 30 | 5 | 0 | 0 |

## Values not found in the pages of their example

Each of these was looked up by hand; the basis of the class says what the document prints.

| Project | Value | Recorded | Basis of the class |
|---|---|---:|---|
| `iso5725-2-c3-creosote-oil` | `precision_experiment.relationships[s_r II].1` | 0.0154 | Tables 1–4 of 8.5, which fit the relationships to the data of C.3 |
| `iso5725-2-c3-creosote-oil` | `precision_experiment.relationships[s_r III].0` | 0.0612 | Tables 1–4 of 8.5, which fit the relationships to the data of C.3 |
| `iso5725-2-c3-creosote-oil` | `precision_experiment.relationships[s_r III].1` | 0.0178 | Tables 1–4 of 8.5, which fit the relationships to the data of C.3 |
| `iso5725-2-c3-creosote-oil` | `precision_experiment.relationships[s_r IV].0` | -1.5065 | Tables 1–4 of 8.5, which fit the relationships to the data of C.3 |
| `tr569-ex11-micropipette-tolerance` | `control_chart.upper_action` | 1.01 | Example 11 prints the action limits as 1.00 ± 0.01 mL |
| `jcgm106-9.5-ball-bearings` | `conformity.conforming` | 0.958 | the example of 9.5.4 prints the non-conformance probability 0.042 (about 4.2 %) |
| `jcgm102-9.4-resistance-reactance-alternative` | `multivariate.gum.r(X, Z)` | 0.99251 | Table 11 prints 1 − r(X, Z) = 0.749 × 10⁻² |
| `jcgm102-9.4-resistance-reactance` | `multivariate.gum.r(X, Z)` | 0.99251 | Table 11 prints 1 − r(X, Z) = 0.749 × 10⁻² |

## Not searched

The values of these groups of projects are classed as printed on the reference statement of the project alone: `bipm` 19, `ilac` 3, `iso13528` 164, `iupac2024` 24, `koepke2017` 24, `merkatas2019` 14, `nicob` 19, `palma2019` 14, `possolo` 5.
