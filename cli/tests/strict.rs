//! `kapsam run --strict`: the exit status is 1 when the result carries a warning of the GUM uncertainty
//! framework or of the Monte Carlo method, or when the comparison with the Monte Carlo method does not validate
//! it, be it that it refutes it or that it shows nothing. The report is written all the same, and the warnings
//! are repeated on standard error.

use std::path::PathBuf;
use std::process::Command;

fn project(expression: &str, x2: f64) -> String {
    format!(
        r#"{{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {{ "title": {{ "en": "strict", "tr": "sıkı" }} }},
  "model": {{
    "output": {{ "name": "Y", "expression": "{expression}" }},
    "inputs": [
      {{ "name": "X1", "distribution": {{ "type": "normal", "mean": 0.0, "sd": 1.0 }} }},
      {{ "name": "X2", "distribution": {{ "type": "normal", "mean": {x2}, "sd": 1.0 }} }}
    ]
  }},
  "analysis": {{ "gum": {{}}, "mcm": {{ "trials": 200000, "seed": 1, "interval": "symmetric", "validation_ndig": 1 }} }}
}}"#
    )
}

/// Runs `kapsam run` on one project text; returns (exit status, stdout, stderr).
fn run(name: &str, text: &str, args: &[&str]) -> (i32, String, String) {
    let dir = std::env::temp_dir().join(format!("kapsam-strict-{}-{name}", std::process::id()));
    std::fs::create_dir_all(&dir).unwrap();
    let file: PathBuf = dir.join("project.json");
    std::fs::write(&file, text).unwrap();
    let out = Command::new(env!("CARGO_BIN_EXE_kapsam")).arg("run").arg(&file).args(args).output().unwrap();
    let _ = std::fs::remove_dir_all(&dir);
    (
        out.status.code().unwrap_or(-1),
        String::from_utf8_lossy(&out.stdout).into_owned(),
        String::from_utf8_lossy(&out.stderr).into_owned(),
    )
}

#[test]
fn a_result_without_warnings_passes() {
    let text = project("X1 + X2", 0.0);
    for args in
        [&["--format", "json"][..], &["--format", "json", "--strict"], &["--strict", "--no-mcm", "--format", "md"]]
    {
        let (code, out, err) = run("clean", &text, args);
        assert_eq!(code, 0, "{args:?}: {err}");
        assert!(!out.is_empty() && err.is_empty(), "{args:?}: {err}");
    }
}

#[test]
fn a_warning_of_the_gum_framework_fails_under_strict_only() {
    // Y = X1·X2 at x1 = x2 = 0: the law of propagation gives u = 0.
    let text = project("X1 * X2", 0.0);
    let (code, plain, err) = run("gum", &text, &["--format", "json", "--no-mcm"]);
    assert_eq!(code, 0, "{err}");
    assert!(err.is_empty(), "{err}");
    let (code, strict, err) = run("gum", &text, &["--format", "json", "--no-mcm", "--strict"]);
    assert_eq!(code, 1, "{err}");
    assert!(err.contains("warning: zero_sensitivity:"), "{err}");
    // The report is the same with and without the option.
    assert_eq!(plain, strict);
}

#[test]
fn a_result_that_is_not_validated_fails_under_strict() {
    let text = project("X1 * X2", 0.0);
    let (code, out, err) = run("validation", &text, &["--format", "json", "--strict"]);
    assert_eq!(code, 1, "{err}");
    assert!(err.contains("warning: zero_sensitivity:") && err.contains("warning: not_validated:"), "{err}");
    assert!(out.contains("\"validated\": false"), "{out}");
}

/// With the endpoints of the shortest interval and two significant digits, 200 000 trials do not decide the
/// comparison for this linear model: the result is not refuted, and not validated either.
#[test]
fn a_comparison_that_shows_nothing_fails_under_strict() {
    let text = project("X1 + X2", 0.0).replace(r#", "interval": "symmetric", "validation_ndig": 1"#, "");
    let (code, out, err) = run("open", &text, &["--format", "json"]);
    assert_eq!(code, 0, "{err}");
    assert!(err.is_empty() && out.contains("\"verdict\": \"inconclusive\""), "{err}{out}");
    let (code, _, err) = run("open", &text, &["--format", "json", "--strict"]);
    assert_eq!(code, 1, "{err}");
    assert!(err.starts_with("warning: validation_inconclusive:") && err.lines().count() == 1, "{err}");
    // The warnings on standard error are in English, whatever the language of the report.
    let (code, out, err) = run("open", &text, &["--lang", "tr", "--strict"]);
    assert_eq!(code, 1, "{err}");
    assert!(out.contains("karar verilemedi") && err.contains("does not show whether"), "{err}");
}

#[test]
fn a_warning_of_the_monte_carlo_method_fails_under_strict() {
    // The reciprocal of a quantity whose distribution covers zero.
    let text = project("X1 + 1 / X2", 0.5);
    let (code, _, err) = run("mcm", &text, &["--format", "json"]);
    assert_eq!(code, 0, "{err}");
    let (code, _, err) = run("mcm", &text, &["--format", "json", "--strict"]);
    assert_eq!(code, 1, "{err}");
    assert!(err.lines().all(|l| l.starts_with("warning: ")), "{err}");
}

#[test]
fn strict_does_not_hide_an_error() {
    let (code, _, err) = run("error", &project("X1 + ln(X2 - 5)", 0.0), &["--strict"]);
    assert_ne!(code, 0);
    assert!(err.contains("error"), "{err}");
}

/// `--help` after a command prints the help and is no unknown option.
#[test]
fn help_after_a_command_prints_the_help() {
    for args in [&["run", "--help"][..], &["check", "-h"], &["run", "project.json", "--help"], &["--help"]] {
        let out = Command::new(env!("CARGO_BIN_EXE_kapsam")).args(args).output().unwrap();
        let text = String::from_utf8_lossy(&out.stdout);
        assert_eq!(out.status.code(), Some(0), "{args:?}: {}", String::from_utf8_lossy(&out.stderr));
        assert!(text.contains("USAGE:") && text.contains("RUN OPTIONS:"), "{args:?}: {text}");
    }
    // An option that does not exist is still refused.
    let out = Command::new(env!("CARGO_BIN_EXE_kapsam")).args(["run", "--no-such-option"]).output().unwrap();
    assert_eq!(out.status.code(), Some(2));
}
