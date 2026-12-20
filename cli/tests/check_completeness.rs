//! `kapsam check` must compare every reference value recorded under
//! `expected`: a recorded value that the evaluation does not compare is an
//! error that names the section and the fields, with exit status 1.

use std::path::PathBuf;
use std::process::Command;

fn project(analysis: &str, extra: &str, expected: &str) -> String {
    format!(
        r#"{{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {{ "title": {{ "en": "Cd standard", "tr": "Cd standardı" }} }},
  "model": {{
    "output": {{ "name": "c", "unit": "mg/L", "expression": "1000 * m * P / V" }},
    "inputs": [
      {{ "name": "m", "unit": "mg", "distribution": {{ "type": "normal", "mean": 100.28, "sd": 0.05 }} }},
      {{ "name": "P", "distribution": {{ "type": "rectangular", "value": 0.9999, "half_width": 0.0001 }} }},
      {{ "name": "V", "unit": "mL", "distribution": {{ "type": "normal", "mean": 100.0, "expanded": 0.14, "k": 2 }} }}
    ]
  }},
  "analysis": {analysis},{extra}
  "expected": {expected}
}}"#
    )
}

// Without the key `mcm` the Monte Carlo method runs with its defaults; `null` switches it off.
const GUM_ONLY: &str = r#"{ "gum": { "coverage_factor": 2 }, "mcm": null }"#;
const GUM_AND_MCM: &str = r#"{ "gum": { "coverage_factor": 2 }, "mcm": { "trials": 20000, "seed": 1 } }"#;
const GUM: &str = r#""gum": { "estimate": { "value": 1002.7, "tolerance": 0.05 },
           "standard_uncertainty": { "value": 0.864, "tolerance": 0.001 } }"#;
const MCM: &str = r#""mcm": { "estimate": { "value": 1002.7, "tolerance": 0.1 } }"#;
const TOPDOWN: &str = r#""topdown": { "levels": [ { "level": 1.0, "value": { "value": 900, "tolerance": 0 } } ] }"#;
const CONFORMITY: &str = r#""conformity": { "results": { "c": { "accepted": true } } }"#;

/// Runs `kapsam check` on one project text; returns (exit status, stdout).
fn check(name: &str, text: &str, args: &[&str]) -> (i32, String) {
    let dir = std::env::temp_dir().join(format!("kapsam-check-{}-{name}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let file: PathBuf = dir.join("project.json");
    std::fs::write(&file, text).unwrap();
    let out = Command::new(env!("CARGO_BIN_EXE_kapsam")).arg("check").arg(&file).args(args).output().unwrap();
    let _ = std::fs::remove_dir_all(&dir);
    (out.status.code().unwrap_or(-1), String::from_utf8_lossy(&out.stdout).into_owned())
}

#[test]
fn a_complete_project_passes_and_the_summary_counts_recorded_and_compared() {
    let (code, out) = check("complete", &project(GUM_AND_MCM, "", &format!("{{ {GUM}, {MCM} }}")), &[]);
    assert_eq!(code, 0, "{out}");
    assert!(out.contains("  ok  "), "{out}");
    assert!(out.contains("reference values: 3 recorded, 3 compared"), "{out}");
}

#[test]
fn a_section_of_another_kind_of_evaluation_is_an_error() {
    // Correct GUM values and a top-down level in a measurement model.
    let (code, out) = check("topdown", &project(GUM_ONLY, "", &format!("{{ {GUM}, {TOPDOWN} }}")), &[]);
    assert_eq!(code, 1, "{out}");
    assert!(out.contains("FAIL"), "{out}");
    assert!(out.contains("expected.topdown.levels[0].value"), "{out}");
    assert!(out.contains("reference values: 3 recorded, 2 compared"), "{out}");
}

#[test]
fn a_project_whose_only_reference_values_are_not_compared_is_an_error() {
    let (code, out) = check("only", &project(GUM_ONLY, "", &format!("{{ {TOPDOWN} }}")), &[]);
    assert_eq!(code, 1, "{out}");
    assert!(out.contains("FAIL"), "{out}");
    assert!(!out.contains("no reference values)"), "{out}");
    assert!(out.contains("expected.topdown.levels[0].value"), "{out}");
}

#[test]
fn monte_carlo_values_without_a_monte_carlo_evaluation_are_an_error() {
    let (code, out) = check("mcm", &project(GUM_ONLY, "", &format!("{{ {GUM}, {MCM} }}")), &[]);
    assert_eq!(code, 1, "{out}");
    assert!(out.contains("expected.mcm.estimate"), "{out}");
}

#[test]
fn conformity_values_without_a_conformity_assessment_are_an_error() {
    let (code, out) = check("conformity", &project(GUM_ONLY, "", &format!("{{ {GUM}, {CONFORMITY} }}")), &[]);
    assert_eq!(code, 1, "{out}");
    assert!(out.contains("expected.conformity.results.c.accepted"), "{out}");
}

#[test]
fn no_mcm_skips_the_monte_carlo_values_and_says_so() {
    let (code, out) = check("nomcm", &project(GUM_AND_MCM, "", &format!("{{ {GUM}, {MCM} }}")), &["--no-mcm"]);
    assert_eq!(code, 0, "{out}");
    assert!(
        out.contains("reference values: 3 recorded, 2 compared, 1 Monte Carlo value not compared (--no-mcm)"),
        "{out}"
    );
}
