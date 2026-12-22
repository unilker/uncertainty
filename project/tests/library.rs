//! Runs every project file of the example library (`library/`) and compares
//! the results with the reference values stored in the file.

use std::path::{Path, PathBuf};
use uncertainty_project::{check, completeness, parse, recorded_references, report, run, Lang, Overrides};

fn collect(dir: &Path, out: &mut Vec<PathBuf>) {
    for entry in std::fs::read_dir(dir).unwrap() {
        let path = entry.unwrap().path();
        if path.is_dir() {
            collect(&path, out);
        } else if path.extension().is_some_and(|e| e == "json") {
            out.push(path);
        }
    }
}

#[test]
fn every_library_example_reproduces_its_reference_values() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../library");
    let mut files = Vec::new();
    collect(&root, &mut files);
    files.sort();
    assert!(files.len() >= 203, "library has only {} files", files.len());
    let mut failures = Vec::new();
    for f in &files {
        let text = std::fs::read_to_string(f).unwrap();
        let p = parse(&text).unwrap_or_else(|e| panic!("{}: {e}", f.display()));
        let id = p.metadata.id.clone().unwrap_or_default();
        assert_eq!(
            Some(id.as_str()),
            f.file_stem().and_then(|s| s.to_str()),
            "{}: id must match the file name",
            f.display()
        );
        assert!(p.metadata.title.tr.is_some(), "{id}: Turkish title missing");
        assert!(!p.metadata.sources.is_empty(), "{id}: no source");
        let reference = p.expected.as_ref().and_then(|e| e.reference.as_ref());
        assert!(reference.is_some_and(|r| r.tr.is_some()), "{id}: bilingual reference text missing");
        let a = run(&p, &Overrides::default()).unwrap_or_else(|e| panic!("{id}: {e}"));
        let checks = check(&p, &a);
        assert!(!checks.is_empty(), "{id}: no reference values");
        for c in checks.iter().filter(|c| !c.passed) {
            failures.push(format!("{id}: {} = {} (reference {} ± {})", c.what, c.computed, c.expected, c.tolerance));
        }
        for lang in [Lang::En, Lang::Tr] {
            let md = report::markdown(&p, &a, lang, None);
            assert!(md.contains(uncertainty_project::CITATION), "{id}: citation missing from report");
            let html = report::html(&p, &a, lang, None);
            assert!(html.contains("<svg"), "{id}: charts missing from HTML report");
            assert!(!md.contains("{p}") && !md.contains("{v}"), "{id}: unfilled label template");
        }
    }
    assert!(failures.is_empty(), "{} failures:\n{}", failures.len(), failures.join("\n"));
}

/// The recorded reference values of `expected` in its JSON form, by the rule of `recorded_references`: the
/// path of each and its JSON pointer.
fn recorded_places(v: &serde_json::Value, path: &str, pointer: &str, out: &mut Vec<(String, String)>) {
    use serde_json::Value;
    match v {
        Value::Bool(_) => out.push((path.to_string(), pointer.to_string())),
        Value::Number(_) if !path.ends_with(".level") => out.push((path.to_string(), pointer.to_string())),
        Value::Array(items) => {
            for (i, item) in items.iter().enumerate() {
                recorded_places(item, &format!("{path}[{i}]"), &format!("{pointer}/{i}"), out);
            }
        }
        Value::Object(map) => {
            if map.contains_key("tolerance") && map.get("value").is_some_and(Value::is_number) {
                out.push((path.to_string(), pointer.to_string()));
            } else {
                for (key, item) in map {
                    if !(path == "expected" && key == "reference") {
                        let escaped = key.replace('~', "~0").replace('/', "~1");
                        recorded_places(item, &format!("{path}.{key}"), &format!("{pointer}/{escaped}"), out);
                    }
                }
            }
        }
        _ => {}
    }
}

/// `expected` with the recorded value at `pointer` changed so that its comparison must fail.
fn with_one_value_changed(expected: &serde_json::Value, pointer: &str) -> serde_json::Value {
    use serde_json::{json, Value};
    let mut changed = expected.clone();
    let at = changed.pointer_mut(pointer).unwrap();
    *at = match &*at {
        Value::Bool(b) => json!(!b),
        Value::Number(n) if n.is_u64() => json!(n.as_u64().unwrap() + 1),
        Value::Number(n) if n.is_i64() => json!(n.as_i64().unwrap() + 1),
        Value::Number(n) => json!(n.as_f64().unwrap() + 1.0),
        Value::Object(map) => {
            let (value, tolerance) = (map["value"].as_f64().unwrap(), map["tolerance"].as_f64().unwrap());
            let mut map = map.clone();
            map.insert("value".into(), json!(value + 3.0 * tolerance + 1e-9 * value.abs() + f64::MIN_POSITIVE));
            Value::Object(map)
        }
        other => panic!("{pointer}: {other} is not a recorded value"),
    };
    changed
}

/// Every reference value recorded in a library project is compared: the
/// number of comparisons equals the number of recorded values, project by
/// project, and without the Monte Carlo method only Monte Carlo values are
/// left out. Each recorded value decides one comparison of its own: with that
/// value alone changed (a number by more than its tolerance, a yes/no value
/// reversed, a count raised by one) exactly one comparison fails.
/// The numbers of a JSON text outside its strings, as written.
fn number_tokens(text: &str) -> Vec<&str> {
    let bytes = text.as_bytes();
    let mut out = Vec::new();
    let mut i = 0;
    while i < bytes.len() {
        match bytes[i] {
            b'"' => {
                i += 1;
                while i < bytes.len() && bytes[i] != b'"' {
                    i += if bytes[i] == b'\\' { 2 } else { 1 };
                }
                i += 1;
            }
            b'-' | b'0'..=b'9' => {
                let start = i;
                while i < bytes.len() && matches!(bytes[i], b'-' | b'+' | b'.' | b'e' | b'E' | b'0'..=b'9') {
                    i += 1;
                }
                out.push(&text[start..i]);
            }
            _ => i += 1,
        }
    }
    out
}

#[test]
fn every_number_of_the_library_is_read_as_the_nearest_double() {
    // The parser of the standard library rounds a decimal number to the nearest double; the parser of the
    // project files must give the same number. Without the feature `float_roundtrip` of serde_json, 61 numbers
    // of the library were read one unit in the last place off: 59 written with sixteen or seventeen significant
    // digits and two short ones with a large negative exponent (9.334e-20).
    for (text, value) in
        [("0.1", 0.1_f64), ("1e-05", 1e-5), ("-2.5E3", -2500.0), ("17.000000000000004", 17.000000000000004)]
    {
        assert_eq!(number_tokens(text), [text]);
        assert_eq!(serde_json::from_str::<f64>(text).unwrap().to_bits(), value.to_bits(), "{text}");
    }
    assert_eq!(number_tokens(r#"{"a 1": [1, -2.5e-3], "b": "3 \" 4", "c": 5E+2}"#), ["1", "-2.5e-3", "5E+2"]);
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../library");
    let mut files = Vec::new();
    collect(&root, &mut files);
    files.sort();
    let (mut numbers, mut long) = (0, 0);
    let mut off = Vec::new();
    for f in &files {
        let text = std::fs::read_to_string(f).unwrap();
        for token in number_tokens(&text) {
            let nearest: f64 = token.parse().unwrap_or_else(|e| panic!("{}: {token}: {e}", f.display()));
            let read: f64 = serde_json::from_str(token).unwrap_or_else(|e| panic!("{}: {token}: {e}", f.display()));
            numbers += 1;
            long += usize::from(token.bytes().filter(u8::is_ascii_digit).count() >= 16);
            if read.to_bits() != nearest.to_bits() {
                off.push(format!("{}: {token} read as {read:e}", f.display()));
            }
        }
    }
    assert!(numbers > 10_000 && long > 100, "{numbers} numbers, {long} with sixteen digits or more");
    assert!(
        off.is_empty(),
        "{} of {numbers} numbers are not read as the nearest double:\n{}",
        off.len(),
        off.join("\n")
    );
}

#[test]
fn every_recorded_reference_value_of_the_library_is_compared() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../library");
    let mut files = Vec::new();
    collect(&root, &mut files);
    files.sort();
    let (mut recorded, mut compared, mut skipped, mut changed) = (0, 0, 0, 0);
    let mut failures = Vec::new();
    for f in &files {
        let p = parse(&std::fs::read_to_string(f).unwrap()).unwrap();
        let id = p.metadata.id.clone().unwrap_or_default();
        let a = run(&p, &Overrides::default()).unwrap();
        let checks = check(&p, &a);
        let done = completeness(&p, &checks, false);
        recorded += done.recorded;
        compared += done.compared;
        if done.recorded != done.compared || !done.not_compared.is_empty() || !done.monte_carlo_skipped.is_empty() {
            failures
                .push(format!("{id}: {} recorded, {} compared; {:?}", done.recorded, done.compared, done.not_compared));
        }
        let expected = serde_json::to_value(p.expected.as_ref().unwrap()).unwrap();
        let mut places = Vec::new();
        recorded_places(&expected, "expected", "", &mut places);
        let paths: Vec<String> = places.iter().map(|(path, _)| path.clone()).collect();
        assert_eq!(paths, recorded_references(&p), "{id}");
        for (path, pointer) in &places {
            let mut q = p.clone();
            q.expected = Some(serde_json::from_value(with_one_value_changed(&expected, pointer)).unwrap());
            let failed: Vec<String> = check(&q, &a).into_iter().filter(|c| !c.passed).map(|c| c.what).collect();
            changed += 1;
            if failed.len() != 1 {
                failures.push(format!("{id}: with {path} changed, {} comparisons fail: {failed:?}", failed.len()));
            }
        }
        let without = Overrides { skip_mcm: true, ..Overrides::default() };
        let checks = check(&p, &run(&p, &without).unwrap());
        let done = completeness(&p, &checks, true);
        skipped += done.monte_carlo_skipped.len();
        if !done.not_compared.is_empty() || done.recorded != done.compared + done.monte_carlo_skipped.len() {
            failures.push(format!("{id} without Monte Carlo: {:?}", done.not_compared));
        }
    }
    assert!(failures.is_empty(), "{} projects:\n{}", failures.len(), failures.join("\n"));
    assert_eq!(recorded, compared);
    assert_eq!(recorded, changed);
    assert!(recorded >= 1839, "only {recorded} reference values");
    assert!(skipped > 0);
}

/// The worked-examples chapter of the user guide must match the library.
#[test]
fn guide_catalogue_is_up_to_date() {
    let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let mut files = Vec::new();
    collect(&repo.join("library"), &mut files);
    let ov = Overrides { skip_mcm: true, ..Overrides::default() };
    let items: Vec<_> = files
        .iter()
        .map(|f| {
            let p = parse(&std::fs::read_to_string(f).unwrap()).unwrap();
            let e = run(&p, &ov).unwrap();
            let rel = f.strip_prefix(&repo).unwrap().to_string_lossy().replace('\\', "/");
            (rel, p, e)
        })
        .collect();
    for (lang, code) in [(Lang::En, "en"), (Lang::Tr, "tr")] {
        let path = repo.join(format!("docs/guide/{code}/examples.md"));
        let committed = std::fs::read_to_string(&path).unwrap_or_default();
        assert!(
            committed == report::catalogue(&items, lang),
            "{} is out of date: run `kapsam catalogue library --lang {code} -o docs/guide/{code}/examples.md`",
            path.display()
        );
    }
}

/// The library bundled with the graphical interface must match `library/`.
#[test]
fn app_library_bundle_is_up_to_date() {
    let repo = Path::new(env!("CARGO_MANIFEST_DIR")).join("..");
    let mut files = Vec::new();
    collect(&repo.join("library"), &mut files);
    files.sort();
    let bundle_path = repo.join("app/assets/library.json");
    let bundle: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&bundle_path).unwrap_or_else(|_| "[]".into())).unwrap();
    let expected: Vec<serde_json::Value> = files
        .iter()
        .map(|f| {
            let rel = f.strip_prefix(&repo).unwrap().to_string_lossy().replace('\\', "/");
            let project: serde_json::Value = serde_json::from_str(&std::fs::read_to_string(f).unwrap()).unwrap();
            serde_json::json!({ "path": rel, "project": project })
        })
        .collect();
    assert!(
        bundle == serde_json::Value::Array(expected),
        "{} is out of date: run `dart run tool/bundle_library.dart` in app/",
        bundle_path.display()
    );
}

/// Every character of every library report (both languages) can be set in
/// the font embedded in the PDF reports.
#[test]
fn pdf_font_covers_every_library_report() {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).join("../library");
    let mut files = Vec::new();
    collect(&root, &mut files);
    let ov = Overrides { skip_mcm: true, ..Overrides::default() };
    let mut text = String::new();
    for f in &files {
        let p = parse(&std::fs::read_to_string(f).unwrap()).unwrap();
        let e = run(&p, &ov).unwrap();
        for lang in [Lang::En, Lang::Tr] {
            text.push_str(&report::markdown(&p, &e, lang, None));
        }
    }
    let missing = report::pdf::missing_glyphs(&text);
    assert!(missing.is_empty(), "characters without a glyph: {missing:?}");
}

#[test]
fn the_seed_on_the_command_line_reaches_the_consensus_bootstrap() {
    // Research log D113: `--seed` used to change only model and multivariate Monte Carlo runs.
    let root =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../library/chemistry/nicob-pcb28-sediment-degrees-of-freedom.json");
    let p = parse(&std::fs::read_to_string(root).unwrap()).unwrap();
    let u = |seed: u64| match run(&p, &Overrides { seed: Some(seed), ..Default::default() }).unwrap() {
        uncertainty_project::Evaluation::Consensus(c) => c.bootstrap.expect("bootstrap").u,
        _ => panic!("not a consensus project"),
    };
    assert_ne!(u(2), u(3));
    assert_eq!(u(2), u(2));
}
