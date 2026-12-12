//! The formulas of conformance/formula-cases.json: the cases python/tests/test_formula_cases.py
//! reads too, so that the Python and the Rust tables write the same node.

use base_node_blender::formula::choose;
use serde_json::Value;

#[test]
fn formula_cases() {
    let text = std::fs::read_to_string("../conformance/formula-cases.json").unwrap();
    let cases: Vec<Value> = serde_json::from_str(&text).unwrap();
    assert!(!cases.is_empty());
    for case in &cases {
        let op = case["op"].as_str().unwrap();
        let types: Vec<&str> = case["types"]
            .as_array()
            .unwrap()
            .iter()
            .map(|t| t.as_str().unwrap())
            .collect();
        let types: Vec<Option<&str>> = types.into_iter().map(Some).collect();
        let got = choose(op, &types);
        let label = format!("{op} on {types:?}");
        match case["node"].as_str() {
            None => assert!(got.is_none(), "{label} writes no node"),
            Some(node) => {
                let f = got.unwrap_or_else(|| panic!("{label} writes a node"));
                assert_eq!(f.node, node, "{label}");
                assert_eq!(f.operation, case["operation"].as_str().unwrap(), "{label}");
                assert_eq!(f.data_type, case["data_type"].as_str(), "{label}");
                assert_eq!(f.swap, case["swap"].as_bool().unwrap_or(false), "{label}");
            }
        }
    }
}
