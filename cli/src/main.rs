//! `kapsam` — command-line front end of KAPSAM (measurement uncertainty
//! software / ölçüm belirsizliği yazılımı).

use std::path::{Path, PathBuf};
use std::process::ExitCode;
use std::time::{SystemTime, UNIX_EPOCH};
use uncertainty_project::{self as project, report, Lang, Overrides, CITATION, SOFTWARE_NAME};

const HELP: &str = "\
KAPSAM — measurement uncertainty
evaluation by the GUM (JCGM 100) and the Monte Carlo method (JCGM 101), or
top-down from validation and quality-control data (Nordtest TR 537,
Eurachem/CITAC MUPR); statistics for proficiency testing (ISO 13528);
calibration with uncertainties in both variables (ISO 6143); conformity
assessment (JCGM 106); repeatability and reproducibility from interlaboratory
experiments (ISO 5725-2); models with several output quantities (JCGM 102);
control charts for internal quality control (Nordtest TR 569); uncertainty
arising from sampling (Eurachem UfS:2019); error approximation functions of
weighing instruments (EURAMET cg-18, Appendix C).

USAGE:
    kapsam run <project.json> [options]
    kapsam check <file-or-directory>... [--lab <file-or-directory>]... [--no-mcm] [--report FILE.md|FILE.html|FILE.pdf] [--workbooks DIR] [--lang en|tr]
    kapsam template [--topdown | --proficiency | --calibration | --conformity | --precision | --multivariate | --control-chart | --sampling | --error-function | --consensus]
    kapsam catalogue <file-or-directory>... [--lang en|tr] [--output FILE]
    kapsam --version | --help

RUN OPTIONS:
    --lang en|tr          report language (default en)
    --format md|html|json|pdf|xlsx  report format (default md, or from the --output extension); xlsx writes a
                          spreadsheet verification workbook that recomputes the result with spreadsheet
                          formulas (measurement models, proficiency tests, precision experiments, top-down)
    --output FILE         write the report to FILE instead of standard output
    --no-mcm              skip the Monte Carlo evaluation
    --trials N            fixed number of Monte Carlo trials (overrides the project)
    --seed S              random-number seed (overrides the project)
    --strict              exit status 1 if the result carries a warning of the GUM uncertainty framework or of
                          the Monte Carlo method, if the estimate lies outside the physical bounds of the
                          measurand, or if the comparison with the Monte Carlo method does not validate the
                          result, be it that it refutes it or that it shows nothing (the report is written
                          all the same; the warnings are repeated on standard error, in English)

CHECK:
    Runs every project file (directories are searched recursively for *.json)
    and compares the results with the reference values stored in the file.
    The exit status is 1 if any comparison fails or if a stored reference
    value is not compared (for example values of an evaluation that the
    project does not perform); the last line counts the reference values
    recorded and compared. With --report (for example
    --report verification.pdf), writes a software verification report for
    the laboratory's records: software version and commit, compiler, the
    SHA-256 of every file and of the whole set. The report is one input to
    the laboratory's validation of its software (ISO/IEC 17025 7.11.2).
    Files given after --lab are the laboratory's own projects (its scope,
    its reference values) and are reported in a section of their own. With
    --workbooks DIR, writes a spreadsheet verification workbook for every
    project that has one into DIR and lists them in the report, for
    recalculation in Excel or LibreOffice Calc.

CATALOGUE:
    Writes the worked-examples chapter of the user guide (Markdown) from the
    given project files, recomputing every result (without Monte Carlo).

TEMPLATE:
    Prints a minimal project file to start from: a measurement model, with
    --topdown a top-down evaluation from raw validation data, or with
    --proficiency a proficiency test round (ISO 13528), with --calibration a
    calibration with uncertainties in both variables (ISO 6143), with
    --conformity a conformity assessment (JCGM 106), with --precision an
    interlaboratory precision experiment (ISO 5725-2), with --multivariate a
    model with several output quantities (JCGM 102), with --control-chart a
    control chart for internal quality control (Nordtest TR 569), or with
    --sampling the duplicate method for the uncertainty from sampling
    (Eurachem UfS:2019), with --error-function the error approximation
    function of a weighing instrument (EURAMET cg-18, Appendix C), or with
    --consensus the consensus value of an interlaboratory comparison (NIST
    Consensus Builder procedures).
";

const TEMPLATE: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Concentration of a calibration standard", "tr": "Kalibrasyon standardının derişimi" },
    "field": "chemistry",
    "sources": [ { "document": "EURACHEM/CITAC Guide CG 4, QUAM:2012", "section": "Example A1" } ]
  },
  "model": {
    "output": { "name": "c", "unit": "mg/L", "expression": "1000 * m * P / V" },
    "inputs": [
      { "name": "m", "unit": "mg", "distribution": { "type": "normal", "mean": 100.28, "sd": 0.05 } },
      { "name": "P", "distribution": { "type": "rectangular", "value": 0.9999, "half_width": 0.0001 } },
      { "name": "V", "unit": "mL", "distribution": { "type": "triangular", "value": 100.0, "half_width": 0.1 } }
    ]
  },
  "analysis": {
    "gum": { "coverage_factor": 2 },
    "mcm": { "adaptive": { "ndig": 2 }, "seed": 1 }
  },
  "reporting": { "significant_digits": 2 }
}
"#;

const TEMPLATE_TOPDOWN: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Ammonium in water (top-down)", "tr": "Suda amonyum (top-down)" },
    "field": "chemistry"
  },
  "topdown": {
    "quantity": "c(NH4-N)",
    "unit": "µg/L",
    "levels": [10, 100],
    "precision": [
      { "name": "u(Rw), control sample", "data": { "type": "series", "values": [101.2, 98.7, 100.4, 99.1, 102.3, 100.8], "relative": true } },
      { "name": "s_r, duplicates", "data": { "type": "duplicates", "pairs": [[7.46, 7.25], [9.01, 9.17], [3.60, 3.10]] },
        "range": { "max": 30 } }
    ],
    "bias": [
      { "kind": "proficiency_tests", "references": [
          { "label": "PT 1", "reference": 81, "mean": 83, "sd_reproducibility_percent": 10, "labs": 31 },
          { "label": "PT 2", "reference": 73, "mean": 75, "sd_reproducibility_percent": 7, "labs": 36 } ] }
    ],
    "components": [ { "name": "stock solution", "u_percent": 0.5 } ]
  },
  "reporting": { "significant_digits": 2 }
}
"#;

const TEMPLATE_PROFICIENCY: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Proficiency test round", "tr": "Yeterlilik testi turu" },
    "field": "chemistry"
  },
  "proficiency": {
    "quantity": "c(Pb)",
    "unit": "mg/kg",
    "results": [
      { "lab": "L01", "value": 10.2, "expanded": 0.8, "k": 2 },
      { "lab": "L02", "value": 9.7, "expanded": 0.9, "k": 2 },
      { "lab": "L03", "value": 10.5, "expanded": 1.0, "k": 2 },
      { "lab": "L04", "value": 12.9, "expanded": 0.6, "k": 2 },
      { "lab": "L05", "value": 9.9, "expanded": 0.7, "k": 2 },
      { "lab": "L06", "value": 10.1, "expanded": 1.2, "k": 2 }
    ],
    "assigned_value": { "method": "algorithm_a" },
    "sd_pt": { "method": "given", "percent": 10 }
  }
}
"#;

const TEMPLATE_CALIBRATION: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Calibration with uncertainties in both variables", "tr": "Her iki değişkende belirsizlikli kalibrasyon" },
    "field": "chemistry"
  },
  "calibration": {
    "analyte": "NO",
    "unit": "µmol/mol",
    "points": [
      { "name": "M1", "x": 4.5, "u_x": 0.045, "y": 0.1969, "u_y": 0.003938 },
      { "name": "M2", "x": 18.75, "u_x": 0.1875, "y": 0.7874, "u_y": 0.015748 },
      { "name": "M3", "x": 50.0, "u_x": 0.5, "y": 2.0228, "u_y": 0.040456 }
    ],
    "function": "linear",
    "samples": [ { "name": "S1", "y": 0.6, "u_y": 0.012 } ]
  }
}
"#;

const TEMPLATE_PRECISION: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Interlaboratory precision experiment", "tr": "Laboratuvarlar arası kesinlik deneyi" },
    "field": "chemistry"
  },
  "precision_experiment": {
    "quantity": "Mass fraction of analyte",
    "unit": "%",
    "laboratories": ["A", "B", "C", "D", "E"],
    "levels": [
      { "name": "1", "results": [[1.02, 1.05], [0.98, 1.00], [1.07, 1.04], [1.01, 0.99], [1.03, 1.06]] },
      { "name": "2", "results": [[5.10, 5.18], [4.95, 5.02], [5.21, 5.15], [5.04, 5.00], [5.12, 5.20]] }
    ]
  }
}
"#;

const TEMPLATE_MULTIVARIATE: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Resistance and reactance", "tr": "Direnç ve reaktans" },
    "field": "electrical"
  },
  "multivariate": {
    "outputs": [
      { "name": "R", "unit": "Ω", "expression": "V/I*cos(phi)" },
      { "name": "X", "unit": "Ω", "expression": "V/I*sin(phi)" }
    ],
    "inputs": [
      { "name": "V", "unit": "V", "distribution": { "type": "normal", "mean": 4.999, "sd": 0.0032 } },
      { "name": "I", "unit": "A", "distribution": { "type": "normal", "mean": 0.019661, "sd": 0.0000095 } },
      { "name": "phi", "unit": "rad", "distribution": { "type": "normal", "mean": 1.04446, "sd": 0.00075 } }
    ],
    "correlations": [ { "a": "V", "b": "I", "r": -0.36 }, { "a": "V", "b": "phi", "r": 0.86 }, { "a": "I", "b": "phi", "r": -0.65 } ]
  },
  "analysis": { "mcm": { "trials": 200000 } }
}
"#;

const TEMPLATE_CONFORMITY: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Conformity assessment", "tr": "Uygunluk değerlendirmesi" },
    "field": "general"
  },
  "conformity": {
    "quantity": "Y",
    "unit": "mm²/s",
    "lower": 12.5,
    "upper": 16.3,
    "rule": "guarded_acceptance",
    "r": 1,
    "u": 0.2,
    "results": [ { "name": "sample 1", "value": 13.6 }, { "name": "sample 2", "value": 16.1 } ]
  }
}
"#;

const TEMPLATE_CONSENSUS: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Consensus value of an interlaboratory comparison", "tr": "Laboratuvarlar arası karşılaştırmanın uzlaşı değeri" },
    "field": "chemistry"
  },
  "consensus": {
    "measurand": "w(Ni)",
    "unit": "mg/kg",
    "results": [
      { "name": "Lab A", "value": 1.930, "u": 0.110 }, { "name": "Lab B", "value": 1.984, "u": 0.020 },
      { "name": "Lab C", "value": 2.022, "u": 0.023 }, { "name": "Lab D", "value": 2.050, "u": 0.020 },
      { "name": "Lab E", "value": 2.077, "u": 0.035 }, { "name": "Lab F", "value": 2.150, "u": 0.030 }
    ],
    "linear_pool": true,
    "bayes": {},
    "trials": 100000
  }
}
"#;

const TEMPLATE_SAMPLING: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Uncertainty from sampling by the duplicate method", "tr": "Çift numune yöntemiyle numune alma belirsizliği" },
    "field": "chemistry"
  },
  "sampling": {
    "quantity": "Dissolved iron in groundwater, one well",
    "unit": "mg/L",
    "duplicates": [
      [0.815, 0.834, 0.912, 0.893], [1.8, 1.83, 1.94, 1.93], [1.69, 1.68, 1.79, 1.77],
      [2.62, 2.61, 2.83, 2.84], [1.66, 1.63, 1.58, 1.59], [1.52, 1.53, 1.47, 1.50]
    ],
    "labels": ["99.474", "99.468", "99.469", "99.916", "99.327", "99.371"]
  }
}
"#;

const TEMPLATE_ERROR_FUNCTION: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "Error approximation function of a balance", "tr": "Terazinin hata yaklaşım fonksiyonu" },
    "field": "mass"
  },
  "error_function": {
    "instrument": "Electronic balance, Max 400 g, d = 0.1 mg",
    "unit": "g",
    "error_unit": "mg",
    "error_factor": 1000,
    "through_zero": true,
    "s_m": 0.05,
    "points": [
      {"indication": 0.0, "reference": 0.0, "u_reference": 0.0, "u_indication": 0.041633},
      {"indication": 50.000067, "reference": 50.000006, "u_reference": 0.014201, "u_indication": 0.051174},
      {"indication": 100.0001, "reference": 99.999987, "u_reference": 0.023057, "u_indication": 0.052678},
      {"indication": 150.000233, "reference": 149.999993, "u_reference": 0.037282, "u_indication": 0.055095},
      {"indication": 200.000267, "reference": 200.000013, "u_reference": 0.038426, "u_indication": 0.05831},
      {"indication": 250.0001, "reference": 250.000019, "u_reference": 0.052835, "u_indication": 0.062199},
      {"indication": 300.0002, "reference": 300.0, "u_reference": 0.06152, "u_indication": 0.066646},
      {"indication": 350.000267, "reference": 350.000006, "u_reference": 0.075871, "u_indication": 0.071545},
      {"indication": 400.0004, "reference": 400.00001, "u_reference": 0.076852, "u_indication": 0.076811}
    ],
    "readings": [ { "reading": 120 } ]
  }
}
"#;

const TEMPLATE_CONTROL_CHART: &str = r#"{
  "format": "uncertainty-calculations/project",
  "version": 1,
  "metadata": {
    "title": { "en": "X-chart of a control sample", "tr": "Kontrol numunesinin X-grafiği" },
    "field": "chemistry"
  },
  "control_chart": {
    "quantity": "Zn, control solution 60.0 µg/L",
    "unit": "µg/L",
    "values": [64.5, 66.3, 61.1, 59.7, 57.4, 56.2, 58.4, 58.2, 63.0, 59.5, 56.0, 59.4, 60.2, 62.9, 60.5, 60.8, 61.5, 58.5, 58.9, 60.5],
    "reference": 60.0,
    "limits": { "basis": "statistical" }
  }
}
"#;

#[derive(Clone, Copy, PartialEq)]
enum Format {
    Markdown,
    Html,
    Json,
    Pdf,
    /// Spreadsheet verification workbook (.xlsx).
    Xlsx,
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    // `kapsam run --help` and the like: there is one help text for all commands.
    let asks_help = args.iter().skip(1).any(|a| a == "--help" || a == "-h");
    let result = match args.first().map(String::as_str) {
        None | Some("-h" | "--help" | "help") => {
            print!("{HELP}");
            Ok(true)
        }
        Some("run" | "check" | "template" | "catalogue" | "catalog") if asks_help => {
            print!("{HELP}");
            Ok(true)
        }
        Some("-V" | "--version" | "version") => {
            println!("{SOFTWARE_NAME} {}\n{}\n{CITATION}", project::software_identity(), project::SOFTWARE_COMPILER);
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--topdown") => {
            print!("{TEMPLATE_TOPDOWN}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--proficiency") => {
            print!("{TEMPLATE_PROFICIENCY}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--conformity") => {
            print!("{TEMPLATE_CONFORMITY}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--multivariate") => {
            print!("{TEMPLATE_MULTIVARIATE}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--precision") => {
            print!("{TEMPLATE_PRECISION}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--control-chart") => {
            print!("{TEMPLATE_CONTROL_CHART}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--error-function") => {
            print!("{TEMPLATE_ERROR_FUNCTION}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--consensus") => {
            print!("{TEMPLATE_CONSENSUS}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--sampling") => {
            print!("{TEMPLATE_SAMPLING}");
            Ok(true)
        }
        Some("template") if args.get(1).is_some_and(|a| a == "--calibration") => {
            print!("{TEMPLATE_CALIBRATION}");
            Ok(true)
        }
        Some("template") => {
            print!("{TEMPLATE}");
            Ok(true)
        }
        Some("run") => cmd_run(&args[1..]),
        Some("check") => cmd_check(&args[1..]),
        Some("catalogue" | "catalog") => cmd_catalogue(&args[1..]),
        Some(other) => Err(format!("unknown command '{other}' (see kapsam --help)")),
    };
    match result {
        Ok(true) => ExitCode::SUCCESS,
        Ok(false) => ExitCode::from(1),
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::from(2)
        }
    }
}

fn value<'a>(args: &'a [String], i: &mut usize, flag: &str) -> Result<&'a str, String> {
    *i += 1;
    args.get(*i).map(String::as_str).ok_or_else(|| format!("{flag} needs a value"))
}

fn load(path: &Path) -> Result<project::schema::Project, String> {
    let text = std::fs::read_to_string(path).map_err(|e| format!("{}: {e}", path.display()))?;
    project::parse(&text).map_err(|e| format!("{}: {e}", path.display()))
}

fn cmd_run(args: &[String]) -> Result<bool, String> {
    let mut file = None;
    let mut lang = Lang::En;
    let mut format = None;
    let mut output: Option<PathBuf> = None;
    let mut ov = Overrides::default();
    let mut strict = false;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--lang" => lang = value(args, &mut i, "--lang")?.parse()?,
            "--strict" => strict = true,
            "--format" => {
                format = Some(match value(args, &mut i, "--format")? {
                    "md" | "markdown" => Format::Markdown,
                    "html" => Format::Html,
                    "json" => Format::Json,
                    "pdf" => Format::Pdf,
                    "xlsx" => Format::Xlsx,
                    other => return Err(format!("unknown format '{other}' (use md, html, json, pdf or xlsx)")),
                })
            }
            "--output" | "-o" => output = Some(value(args, &mut i, "--output")?.into()),
            "--no-mcm" => ov.skip_mcm = true,
            "--trials" => {
                let n: u64 = value(args, &mut i, "--trials")?.parse().map_err(|_| "--trials needs an integer")?;
                if n < 2 {
                    return Err("--trials must be at least 2".into());
                }
                ov.trials = Some(n as usize);
            }
            "--seed" => ov.seed = Some(value(args, &mut i, "--seed")?.parse().map_err(|_| "--seed needs an integer")?),
            a if a.starts_with('-') => return Err(format!("unknown option '{a}'")),
            a if file.is_none() => file = Some(PathBuf::from(a)),
            a => return Err(format!("unexpected argument '{a}'")),
        }
        i += 1;
    }
    let file = file.ok_or("run needs a project file")?;
    let format = format.unwrap_or_else(|| {
        match output.as_ref().and_then(|o| o.extension()).and_then(|e| e.to_str()).map(str::to_ascii_lowercase) {
            Some(e) if e == "html" || e == "htm" => Format::Html,
            Some(e) if e == "json" => Format::Json,
            Some(e) if e == "pdf" => Format::Pdf,
            Some(e) if e == "xlsx" => Format::Xlsx,
            _ => Format::Markdown,
        }
    });
    let p = load(&file)?;
    let a = project::run(&p, &ov).map_err(|e| format!("{}: {e}", file.display()))?;
    let generated = today();
    let bytes: Vec<u8> = match format {
        Format::Markdown => report::markdown(&p, &a, lang, Some(&generated)).into_bytes(),
        Format::Html => report::html(&p, &a, lang, Some(&generated)).into_bytes(),
        Format::Json => (serde_json::to_string_pretty(&project::results_json(&p, &a)).map_err(|e| e.to_string())?
            + "\n")
            .into_bytes(),
        Format::Pdf => report::pdf_report(&p, &a, lang, Some(&generated)),
        Format::Xlsx => {
            project::workbook::verification_workbook(&p, &a, lang).map_err(|e| format!("{}: {e}", file.display()))?
        }
    };
    match output {
        Some(path) => std::fs::write(&path, bytes).map_err(|e| format!("{}: {e}", path.display()))?,
        None => {
            use std::io::Write as _;
            std::io::stdout().write_all(&bytes).map_err(|e| e.to_string())?;
        }
    }
    if strict {
        let signals = project::signals(&a);
        for (code, message) in &signals {
            eprintln!("warning: {code}: {message}");
        }
        return Ok(signals.is_empty());
    }
    Ok(true)
}

fn collect(path: &Path, out: &mut Vec<PathBuf>) -> Result<(), String> {
    if path.is_dir() {
        let mut entries: Vec<PathBuf> = std::fs::read_dir(path)
            .map_err(|e| format!("{}: {e}", path.display()))?
            .filter_map(|e| e.ok().map(|e| e.path()))
            .collect();
        entries.sort();
        for e in entries {
            if e.is_dir() || e.extension().is_some_and(|x| x == "json") {
                collect(&e, out)?;
            }
        }
    } else {
        out.push(path.to_path_buf());
    }
    Ok(())
}

fn cmd_check(args: &[String]) -> Result<bool, String> {
    let mut ov = Overrides::default();
    let mut files = Vec::new();
    let mut lab_files = Vec::new();
    let mut report_path: Option<PathBuf> = None;
    let mut workbooks: Option<PathBuf> = None;
    let mut lang = Lang::En;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--no-mcm" => ov.skip_mcm = true,
            "--workbooks" => workbooks = Some(value(args, &mut i, "--workbooks")?.into()),
            "--lab" => collect(Path::new(value(args, &mut i, "--lab")?), &mut lab_files)?,
            "--report" => report_path = Some(value(args, &mut i, "--report")?.into()),
            "--lang" => lang = value(args, &mut i, "--lang")?.parse()?,
            o if o.starts_with('-') => return Err(format!("unknown option '{o}'")),
            p => collect(Path::new(p), &mut files)?,
        }
        i += 1;
    }
    if files.is_empty() && lab_files.is_empty() {
        return Err("check needs at least one file or directory".into());
    }
    let (mut passed, mut failed, mut without) = (0, 0, 0);
    // Reference values recorded in the files, comparisons executed, and Monte
    // Carlo values left out with `--no-mcm`.
    let (mut recorded, mut compared, mut monte_carlo_skipped) = (0, 0, 0);
    let mut items = Vec::new();
    let n_files = files.len() + lab_files.len();
    let tagged = files.iter().map(|f| (f, false)).chain(lab_files.iter().map(|f| (f, true)));
    for (f, laboratory) in tagged {
        let sha256 = std::fs::read(f).ok().map(|b| project::sha256::sha256_hex(&b));
        let loaded = load(f);
        let outcome = loaded.clone().and_then(|p| project::run(&p, &ov).map(|a| (p, a)).map_err(|e| e.to_string()));
        let file = f.display().to_string().replace('\\', "/");
        match outcome {
            Err(e) => {
                failed += 1;
                println!("ERROR {}: {e}", f.display());
                items.push(report::ValidationItem {
                    file,
                    project: loaded.ok(),
                    result: Err(e),
                    sha256,
                    laboratory,
                    workbook: None,
                });
            }
            Ok((p, a)) => {
                let checks = project::check(&p, &a);
                // Every reference value recorded in the file must have been
                // compared: one that was not is an error, not a pass.
                let done = project::completeness(&p, &checks, ov.skip_mcm);
                recorded += done.recorded;
                compared += done.compared;
                monte_carlo_skipped += done.monte_carlo_skipped.len();
                let complete = done.not_compared.is_empty();
                if complete && checks.is_empty() {
                    without += 1;
                    match done.monte_carlo_skipped.len() {
                        0 => println!("  --  {} (no reference values)", f.display()),
                        n => {
                            println!("  --  {} (no reference values compared; {n} Monte Carlo, --no-mcm)", f.display())
                        }
                    }
                } else if complete && checks.iter().all(|c| c.passed) {
                    passed += 1;
                    println!("  ok  {} ({} values)", f.display(), checks.len());
                } else {
                    failed += 1;
                    println!("FAIL  {}", f.display());
                    for c in checks.iter().filter(|c| !c.passed) {
                        match c.verdicts() {
                            Some((computed, expected)) => println!(
                                "        {}: computed {} , reference {}",
                                c.what,
                                project::verdict_code(computed),
                                project::verdict_code(expected)
                            ),
                            None => println!(
                                "        {}: computed {} , reference {} ± {}",
                                c.what, c.computed, c.expected, c.tolerance
                            ),
                        }
                    }
                    for name in &done.not_compared {
                        println!("        {name}: reference value recorded, not compared");
                    }
                }
                let workbook = match &workbooks {
                    Some(dir) if project::workbook::supported(&p, &a) => {
                        let bytes =
                            project::workbook::verification_workbook(&p, &a, lang).map_err(|e| e.to_string())?;
                        std::fs::create_dir_all(dir).map_err(|e| format!("{}: {e}", dir.display()))?;
                        let stem =
                            f.file_stem().map(|s| s.to_string_lossy().into_owned()).unwrap_or_else(|| "project".into());
                        let name = format!("{stem}.xlsx");
                        let path = dir.join(&name);
                        std::fs::write(&path, &bytes).map_err(|e| format!("{}: {e}", path.display()))?;
                        Some((name, project::sha256::sha256_hex(&bytes)))
                    }
                    _ => None,
                };
                let result = if complete {
                    Ok(checks)
                } else {
                    Err(format!("reference values recorded but not compared: {}", done.not_compared.join(", ")))
                };
                items.push(report::ValidationItem { file, project: Some(p), result, sha256, laboratory, workbook });
            }
        }
    }
    println!("\n{passed} passed, {failed} failed, {without} without reference values ({n_files} files)");
    let mut counts = format!("reference values: {recorded} recorded, {compared} compared");
    if monte_carlo_skipped > 0 {
        let s = if monte_carlo_skipped == 1 { "" } else { "s" };
        counts += &format!(", {monte_carlo_skipped} Monte Carlo value{s} not compared (--no-mcm)");
    }
    if recorded > compared + monte_carlo_skipped {
        counts += &format!(", {} not compared", recorded - compared - monte_carlo_skipped);
    }
    println!("{counts}");
    if let Some(path) = report_path {
        let ext = path.extension().and_then(|e| e.to_str()).map(str::to_ascii_lowercase).unwrap_or_default();
        let date = today();
        let bytes = match ext.as_str() {
            "html" | "htm" => report::validation_html(&items, !ov.skip_mcm, lang, &date).into_bytes(),
            "pdf" => report::validation_pdf(&items, !ov.skip_mcm, lang, &date),
            _ => report::validation_markdown(&items, !ov.skip_mcm, lang, &date).into_bytes(),
        };
        std::fs::write(&path, bytes).map_err(|e| format!("{}: {e}", path.display()))?;
        println!("verification report written to {}", path.display());
    }
    Ok(failed == 0)
}

fn cmd_catalogue(args: &[String]) -> Result<bool, String> {
    let mut lang = Lang::En;
    let mut output: Option<PathBuf> = None;
    let mut files = Vec::new();
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--lang" => lang = value(args, &mut i, "--lang")?.parse()?,
            "--output" | "-o" => output = Some(value(args, &mut i, "--output")?.into()),
            o if o.starts_with('-') => return Err(format!("unknown option '{o}'")),
            p => collect(Path::new(p), &mut files)?,
        }
        i += 1;
    }
    if files.is_empty() {
        return Err("catalogue needs at least one file or directory".into());
    }
    let ov = Overrides { skip_mcm: true, ..Overrides::default() };
    let mut items = Vec::new();
    for f in &files {
        let p = load(f)?;
        let e = project::run(&p, &ov).map_err(|e| format!("{}: {e}", f.display()))?;
        items.push((f.display().to_string().replace('\\', "/"), p, e));
    }
    let text = report::catalogue(&items, lang);
    match output {
        Some(path) => std::fs::write(&path, text).map_err(|e| format!("{}: {e}", path.display()))?,
        None => print!("{text}"),
    }
    Ok(true)
}

/// Today's date (UTC) as YYYY-MM-DD, from the system clock.
fn today() -> String {
    let days = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() / 86_400).unwrap_or(0) as i64;
    // Civil-from-days (H. Hinnant's algorithm).
    let z = days + 719_468;
    let era = z.div_euclid(146_097);
    let doe = z - era * 146_097;
    let yoe = (doe - doe / 1460 + doe / 36_524 - doe / 146_096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    let y = yoe + era * 400 + i64::from(m <= 2);
    format!("{y:04}-{m:02}-{d:02}")
}
