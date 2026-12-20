# Test coverage

Written by `tools/research/test_coverage.py` from `cargo llvm-cov --workspace` (source-based coverage of the
Rust toolchain): the share of lines, functions and regions that `cargo test` executes. A region is a
piece of code without internal branching, so region coverage is the nearest of the three to branch coverage.

Coverage shows which code the tests reach, not that its results are right. The results are tested against
the reference values of the example library (`project/tests/library.rs`), against closed-form distributions
and moments (`core/tests/analytical_mcm.rs`, `core/tests/analytical_gum.rs`,
`docs/research/analytical-mc.md`), and against invalid and degenerate input
(`project/tests/robustness.rs`, `docs/research/robustness.md`).

## By crate

| Crate | Content | Lines | Line coverage / % | Function coverage / % | Region coverage / % |
|---|---|---:|---:|---:|---:|
| `core` | numerical engine: every evaluation method | 9340 | 95.1 | 96.1 | 96.0 |
| `project` | project files, comparison with reference values, reports, workbooks | 13898 | 81.8 | 84.9 | 79.3 |
| `ffi` | interface to the application | 185 | 90.8 | 88.9 | 87.3 |
| `cli` | command line | 324 | 29.9 | 18.0 | 24.9 |
| all | | 23747 | 86.4 | 88.9 | 85.1 |
| all without the files tested outside `cargo test` | | 22147 | 92.2 | 91.8 | 92.4 |

The command line and three of the workbook exporters are exercised by the continuous-integration jobs that
run the binary (`standalone`, `spreadsheets`: every exported workbook is recalculated with LibreOffice and
compared with the program) and not by `cargo test`; they count as uncovered here.

## By file

| File | Lines | Line coverage / % | Function coverage / % | Region coverage / % | Remark |
|---|---:|---:|---:|---:|---|
| `cli/src/main.rs` | 324 | 29.9 | 18.0 | 24.9 | run by the continuous-integration jobs that call the binary, not by `cargo test` |
| `core/src/bias.rs` | 96 | 93.8 | 100.0 | 98.7 |  |
| `core/src/calibration.rs` | 82 | 89.0 | 83.3 | 94.5 |  |
| `core/src/conformity.rs` | 649 | 93.4 | 98.1 | 95.0 |  |
| `core/src/consensus.rs` | 1091 | 97.0 | 99.3 | 96.8 |  |
| `core/src/distribution.rs` | 325 | 96.3 | 97.2 | 97.0 |  |
| `core/src/error.rs` | 15 | 100.0 | 100.0 | 100.0 |  |
| `core/src/expr.rs` | 651 | 92.0 | 90.0 | 91.1 |  |
| `core/src/gls.rs` | 442 | 95.2 | 95.7 | 97.6 |  |
| `core/src/gum.rs` | 402 | 94.8 | 95.5 | 96.2 |  |
| `core/src/interlab.rs` | 571 | 94.7 | 98.1 | 96.7 |  |
| `core/src/mcm.rs` | 431 | 97.2 | 97.2 | 98.3 |  |
| `core/src/model.rs` | 271 | 91.9 | 85.7 | 91.6 |  |
| `core/src/multiconformity.rs` | 229 | 91.3 | 84.8 | 92.5 |  |
| `core/src/multivariate.rs` | 1039 | 94.8 | 95.1 | 96.1 |  |
| `core/src/pt.rs` | 500 | 95.0 | 96.4 | 95.7 |  |
| `core/src/qc.rs` | 436 | 96.8 | 98.4 | 97.1 |  |
| `core/src/report.rs` | 111 | 96.4 | 100.0 | 98.3 |  |
| `core/src/rng.rs` | 185 | 98.4 | 100.0 | 98.9 |  |
| `core/src/sampling.rs` | 318 | 98.1 | 100.0 | 98.8 |  |
| `core/src/special.rs` | 527 | 96.2 | 100.0 | 96.8 |  |
| `core/src/topdown.rs` | 519 | 94.8 | 100.0 | 95.9 |  |
| `core/src/weighing.rs` | 450 | 94.7 | 93.0 | 96.3 |  |
| `ffi/src/lib.rs` | 185 | 90.8 | 88.9 | 87.3 |  |
| `project/src/calibration.rs` | 278 | 81.3 | 73.9 | 77.9 |  |
| `project/src/conformity.rs` | 428 | 86.7 | 78.4 | 89.0 |  |
| `project/src/consensus.rs` | 286 | 88.8 | 72.4 | 87.6 |  |
| `project/src/interlab.rs` | 376 | 91.5 | 91.4 | 89.3 |  |
| `project/src/lib.rs` | 1100 | 93.0 | 90.7 | 93.6 |  |
| `project/src/multiconformity.rs` | 91 | 62.6 | 43.8 | 62.9 |  |
| `project/src/multivariate.rs` | 228 | 94.3 | 100.0 | 93.9 |  |
| `project/src/proficiency.rs` | 430 | 83.3 | 67.8 | 84.1 |  |
| `project/src/qc.rs` | 568 | 84.3 | 79.5 | 80.5 |  |
| `project/src/report.rs` | 1569 | 95.8 | 98.6 | 95.2 |  |
| `project/src/report/calibration.rs` | 256 | 85.2 | 100.0 | 84.9 |  |
| `project/src/report/conformity.rs` | 316 | 95.6 | 94.4 | 95.9 |  |
| `project/src/report/consensus.rs` | 353 | 98.0 | 96.3 | 98.6 |  |
| `project/src/report/interlab.rs` | 495 | 96.4 | 100.0 | 97.0 |  |
| `project/src/report/multiconformity.rs` | 100 | 99.0 | 100.0 | 96.4 |  |
| `project/src/report/multivariate.rs` | 527 | 96.8 | 100.0 | 97.4 |  |
| `project/src/report/pdf.rs` | 676 | 96.0 | 98.6 | 95.8 |  |
| `project/src/report/proficiency.rs` | 363 | 97.2 | 85.0 | 96.9 |  |
| `project/src/report/qc.rs` | 446 | 89.5 | 88.9 | 88.5 |  |
| `project/src/report/sampling.rs` | 310 | 94.5 | 89.3 | 93.7 |  |
| `project/src/report/validation.rs` | 289 | 73.0 | 75.8 | 80.0 |  |
| `project/src/report/weighing.rs` | 423 | 94.8 | 89.2 | 92.9 |  |
| `project/src/sampling.rs` | 362 | 89.5 | 91.8 | 89.8 |  |
| `project/src/schema.rs` | 85 | 83.5 | 87.5 | 80.5 |  |
| `project/src/sha256.rs` | 51 | 100.0 | 100.0 | 100.0 |  |
| `project/src/topdown.rs` | 953 | 90.2 | 85.2 | 89.2 |  |
| `project/src/weighing.rs` | 328 | 79.6 | 68.6 | 78.8 |  |
| `project/src/workbook/mod.rs` | 700 | 68.9 | 92.3 | 72.4 |  |
| `project/src/workbook/precision.rs` | 226 | 0.0 | 0.0 | 0.0 | workbook export; recomputed with LibreOffice in the `spreadsheets` job |
| `project/src/workbook/proficiency.rs` | 477 | 0.0 | 0.0 | 0.0 | workbook export; recomputed with LibreOffice in the `spreadsheets` job |
| `project/src/workbook/topdown.rs` | 573 | 0.0 | 0.0 | 0.0 | workbook export; recomputed with LibreOffice in the `spreadsheets` job |
| `project/src/xlsx.rs` | 235 | 99.1 | 100.0 | 98.0 |  |
