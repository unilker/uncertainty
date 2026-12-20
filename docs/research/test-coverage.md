# Test coverage

Written by `tools/research/test_coverage.py` from `cargo llvm-cov --workspace` (source-based coverage of the
Rust toolchain): the share of lines, functions and regions that `cargo test` executes. A region is a
piece of code without internal branching, so region coverage is the nearest of the three to branch coverage.

Coverage shows which code the tests reach, not that its results are right. The results are tested against
the reference values of the example library (`project/tests/library.rs`), against closed-form distributions
and moments (`core/tests/analytical_mcm.rs`, `core/tests/analytical_gum.rs`,
`docs/research/analytical-mc.md`), and against invalid and degenerate input
(`project/tests/robustness.rs`, `docs/research/robustness.md`).

Measured with rustc 1.100.1 (20ddd0171 2026-11-25) and cargo-llvm-cov 0.9.4, with incremental compilation on.
What counts as a line and as a region is decided by the compiler, so the figures of two versions of the
compiler differ in the last digits. With incremental compilation off the report counts lines that the tests
execute as not executed; the script stops if the report tool warns of it (research log, D146).

## By crate

| Crate | Content | Lines | Line coverage / % | Function coverage / % | Region coverage / % |
|---|---|---:|---:|---:|---:|
| `core` | numerical engine: every evaluation method | 8963 | 94.9 | 96.1 | 95.7 |
| `project` | project files, comparison with reference values, reports, workbooks | 13587 | 81.2 | 86.5 | 77.1 |
| `ffi` | interface to the application | 181 | 90.1 | 88.9 | 87.9 |
| `cli` | command line | 304 | 28.0 | 19.6 | 22.6 |
| all | | 23035 | 85.9 | 89.5 | 83.7 |
| all without the files tested outside `cargo test` | | 21453 | 91.8 | 92.2 | 91.0 |

The command line and three of the workbook exporters are exercised by the continuous-integration jobs that
run the binary (`standalone`, `spreadsheets`: every exported workbook is recalculated with LibreOffice and
compared with the program) and not by `cargo test`; they count as uncovered here.

## By file

| File | Lines | Line coverage / % | Function coverage / % | Region coverage / % | Remark |
|---|---:|---:|---:|---:|---|
| `cli/src/main.rs` | 304 | 28.0 | 19.6 | 22.6 | run by the continuous-integration jobs that call the binary, not by `cargo test` |
| `core/src/bias.rs` | 89 | 94.4 | 100.0 | 98.5 |  |
| `core/src/calibration.rs` | 81 | 88.9 | 83.3 | 92.9 |  |
| `core/src/conformity.rs` | 622 | 93.2 | 98.2 | 94.5 |  |
| `core/src/consensus.rs` | 1033 | 96.8 | 99.3 | 96.4 |  |
| `core/src/distribution.rs` | 291 | 95.9 | 97.2 | 97.0 |  |
| `core/src/error.rs` | 15 | 100.0 | 100.0 | 100.0 |  |
| `core/src/expr.rs` | 611 | 91.5 | 90.3 | 91.9 |  |
| `core/src/gls.rs` | 424 | 95.0 | 95.7 | 97.4 |  |
| `core/src/gum.rs` | 383 | 93.2 | 95.5 | 95.4 |  |
| `core/src/interlab.rs` | 559 | 94.6 | 98.2 | 95.7 |  |
| `core/src/mcm.rs` | 417 | 97.1 | 97.5 | 97.7 |  |
| `core/src/model.rs` | 262 | 91.2 | 84.0 | 91.9 |  |
| `core/src/multiconformity.rs` | 220 | 90.9 | 84.8 | 90.1 |  |
| `core/src/multivariate.rs` | 991 | 94.8 | 95.2 | 95.5 |  |
| `core/src/pt.rs` | 487 | 94.9 | 96.4 | 95.3 |  |
| `core/src/qc.rs` | 432 | 96.8 | 98.4 | 96.9 |  |
| `core/src/report.rs` | 110 | 96.4 | 100.0 | 98.2 |  |
| `core/src/rng.rs` | 180 | 98.3 | 100.0 | 99.0 |  |
| `core/src/sampling.rs` | 317 | 98.1 | 100.0 | 98.8 |  |
| `core/src/special.rs` | 508 | 96.1 | 100.0 | 97.1 |  |
| `core/src/topdown.rs` | 495 | 94.5 | 100.0 | 95.2 |  |
| `core/src/weighing.rs` | 436 | 94.3 | 93.2 | 95.1 |  |
| `ffi/src/lib.rs` | 181 | 90.1 | 88.9 | 87.9 |  |
| `project/src/calibration.rs` | 265 | 80.4 | 75.5 | 72.5 |  |
| `project/src/conformity.rs` | 419 | 85.9 | 81.7 | 82.9 |  |
| `project/src/consensus.rs` | 313 | 87.9 | 81.6 | 85.5 |  |
| `project/src/interlab.rs` | 366 | 90.7 | 92.9 | 88.8 |  |
| `project/src/lib.rs` | 1081 | 92.7 | 91.8 | 91.7 |  |
| `project/src/multiconformity.rs` | 94 | 62.8 | 56.5 | 52.5 |  |
| `project/src/multivariate.rs` | 227 | 93.4 | 97.0 | 93.1 |  |
| `project/src/proficiency.rs` | 465 | 84.1 | 83.2 | 75.1 |  |
| `project/src/qc.rs` | 575 | 84.5 | 84.0 | 76.6 |  |
| `project/src/report.rs` | 1509 | 94.8 | 98.6 | 94.6 |  |
| `project/src/report/calibration.rs` | 245 | 84.5 | 100.0 | 82.3 |  |
| `project/src/report/conformity.rs` | 306 | 95.4 | 94.7 | 95.5 |  |
| `project/src/report/consensus.rs` | 342 | 98.2 | 96.3 | 98.3 |  |
| `project/src/report/interlab.rs` | 467 | 96.8 | 100.0 | 94.9 |  |
| `project/src/report/multiconformity.rs` | 97 | 95.9 | 100.0 | 95.6 |  |
| `project/src/report/multivariate.rs` | 500 | 96.0 | 100.0 | 96.4 |  |
| `project/src/report/pdf.rs` | 636 | 95.8 | 98.6 | 95.7 |  |
| `project/src/report/proficiency.rs` | 348 | 96.8 | 85.4 | 97.7 |  |
| `project/src/report/qc.rs` | 434 | 88.9 | 85.7 | 86.9 |  |
| `project/src/report/sampling.rs` | 290 | 94.1 | 89.3 | 93.8 |  |
| `project/src/report/validation.rs` | 289 | 72.7 | 77.1 | 81.9 |  |
| `project/src/report/weighing.rs` | 398 | 94.0 | 89.5 | 93.5 |  |
| `project/src/sampling.rs` | 359 | 89.7 | 92.3 | 85.3 |  |
| `project/src/schema.rs` | 85 | 83.5 | 87.5 | 81.6 |  |
| `project/src/sha256.rs` | 47 | 100.0 | 100.0 | 100.0 |  |
| `project/src/topdown.rs` | 907 | 89.9 | 86.9 | 81.9 |  |
| `project/src/weighing.rs` | 329 | 79.0 | 72.3 | 72.3 |  |
| `project/src/workbook/mod.rs` | 702 | 69.5 | 90.0 | 71.5 |  |
| `project/src/workbook/precision.rs` | 217 | 0.0 | 0.0 | 0.0 | workbook export; recomputed with LibreOffice in the `spreadsheets` job |
| `project/src/workbook/proficiency.rs` | 498 | 0.0 | 0.0 | 0.0 | workbook export; recomputed with LibreOffice in the `spreadsheets` job |
| `project/src/workbook/topdown.rs` | 563 | 0.0 | 0.0 | 0.0 | workbook export; recomputed with LibreOffice in the `spreadsheets` job |
| `project/src/xlsx.rs` | 214 | 99.5 | 100.0 | 97.9 |  |
