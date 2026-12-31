//! Records, enums, `with` and `match` lowered as Python lowers them: each case of
//! conformance/records/cases.json lowers to the text of conformance/records/<name>.bn, with the
//! errors of its `diagnostics`, and is outside each version of Blender by the `issues` Python's
//! check_targets finds; all written by the Python library (tools/records_cases.py).

use base_node::{ReadOptions, Syntax};
use std::fs;
use std::rc::Rc;

use base_node::ast::key;
use base_node::{format_file, parse};
use base_node_blender::check_targets;
use base_node_blender::records::{lower, Lowered, Lowering};
use serde_json::Value;

const DIR: &str = "../conformance/records";
const FILENAME: &str = "t.bn";

/// A case's text, or a module's: written in it, or the file of the repository it names.
fn source(entry: &Value) -> String {
    match entry.get("text") {
        Some(text) => text.as_str().unwrap().to_owned(),
        None => {
            let path = format!("../{}", entry["file"].as_str().unwrap());
            fs::read_to_string(&path).unwrap_or_else(|e| panic!("{path}: {e}"))
        }
    }
}

fn lowered(case: &Value) -> Lowered {
    let mut lowering = Lowering::new().filename(FILENAME);
    if let Some(modules) = case.get("modules").and_then(Value::as_object) {
        for (name, module) in modules {
            let file = parse(
                &source(module),
                &format!("{name}.bn"),
                ReadOptions::default(),
            )
            .unwrap();
            let m = lower(&file);
            lowering = lowering.import(m.types().clone());
            for (i, g) in m.file().graphs.iter().enumerate() {
                let signature = Rc::clone(m.signature(i).unwrap());
                lowering = lowering
                    .callable(&format!("{name}::{}", key(&g.name)), signature.clone())
                    .callable(&key(&g.name), signature);
            }
        }
    }
    if case.get("bundles") == Some(&Value::Bool(false)) {
        lowering = lowering.without_bundles();
    }
    let file = parse(&source(case), FILENAME, ReadOptions::default()).unwrap();
    lowering.lower(&file)
}

#[test]
fn every_case_lowers_as_python_lowers_it() {
    let cases: Value =
        serde_json::from_str(&fs::read_to_string(format!("{DIR}/cases.json")).unwrap()).unwrap();
    let cases = cases["cases"].as_array().unwrap();
    assert!(cases.len() > 30);
    let mut wrong = Vec::new();
    for case in cases {
        let name = case["name"].as_str().unwrap();
        let out = lowered(case);
        let expected = fs::read_to_string(format!("{DIR}/{name}.bn")).unwrap();
        let text = format_file(out.file(), Syntax::Bn).unwrap();
        if text != expected {
            wrong.push(format!(
                "{name}: the text\n{text}\n--- Python's:\n{expected}"
            ));
        }
        let diagnostics: Vec<String> = out
            .diagnostics()
            .iter()
            .map(|d| format!("{}:{}: {}", d.line, d.col, d.message))
            .collect();
        let want: Vec<&str> = case["diagnostics"]
            .as_array()
            .unwrap()
            .iter()
            .map(|d| d.as_str().unwrap())
            .collect();
        if diagnostics != want {
            wrong.push(format!(
                "{name}: the errors {diagnostics:#?}, Python's {want:#?}"
            ));
        }
        let file = parse(&source(case), FILENAME, ReadOptions::default()).unwrap();
        for (target, want) in case["issues"].as_object().unwrap() {
            let found: Vec<String> = check_targets(&file, &[target])
                .unwrap()
                .iter()
                .map(|i| format!("{} {} {} {}:{}", i.graph, i.what, i.name, i.line, i.col))
                .collect();
            let want: Vec<&str> = want
                .as_array()
                .unwrap()
                .iter()
                .map(|i| i.as_str().unwrap())
                .collect();
            if found != want {
                wrong.push(format!(
                    "{name} against {target}: {found:#?}, Python's {want:#?}"
                ));
            }
        }
    }
    assert!(wrong.is_empty(), "{}", wrong.join("\n\n"));
}

#[test]
fn lowering_a_lowered_text_changes_nothing() {
    let src = fs::read_to_string("../stdlib/tick.bn").unwrap();
    let once = lower(&parse(&src, "tick.bn", ReadOptions::default()).unwrap());
    let twice = lower(once.file());
    assert_eq!(
        format_file(twice.file(), Syntax::Bn).unwrap(),
        format_file(once.file(), Syntax::Bn).unwrap()
    );
    assert!(twice.diagnostics().is_empty());
}
