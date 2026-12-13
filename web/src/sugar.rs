//! Formulas as the nodes they write, after the add-on's `blender/sugar.py`
//! (python/base_node_blender/sugar.py):
//! `a * 2`, `sin(t)` are Math nodes, Vector Math when an operand is a
//! vector (`v * 2.0` scales it), `<` `==` are Compare (its data type from
//! its operands; Math in a shader tree, which has no Compare), `and` `not`
//! are Boolean Math. So `a * b` and
//! `Math[MULTIPLY](value: a, value_001: b)` draw the same node:
//! its operation as its title and in its menu, its sockets as Blender
//! names them.

pub use base_node_blender::formula::{choose, math_compare, EPSILON};

pub const NODES: [&str; 4] = ["Math", "VectorMath", "Compare", "BooleanMath"];

/// The operation a node has when its call writes none.
pub fn default_operation(node: &str) -> &'static str {
    match node {
        "Compare" => "GREATER_THAN",
        "BooleanMath" => "AND",
        _ => "ADD",
    }
}

/// How Blender shows an operation of `node`: its menu entry, and the
/// node's title.
pub fn operation_label(node: &str, operation: &str) -> String {
    let label = match (node, operation) {
        (_, "SQRT") => "Square Root",
        (_, "INVERSE_SQRT") => "Inverse Square Root",
        (_, "ABSOLUTE") => "Absolute",
        (_, "EXPONENT") => "Exponent",
        (_, "FRACT") | (_, "FRACTION") => "Fraction",
        (_, "TRUNC") => "Truncate",
        (_, "SINH") => "Hyperbolic Sine",
        (_, "COSH") => "Hyperbolic Cosine",
        (_, "TANH") => "Hyperbolic Tangent",
        (_, "ARCTAN2") => "Arctan2",
        (_, "SMOOTH_MIN") => "Smooth Minimum",
        (_, "SMOOTH_MAX") => "Smooth Maximum",
        (_, "RADIANS") => "To Radians",
        (_, "DEGREES") => "To Degrees",
        ("Math", "MODULO") => "Truncated Modulo",
        (_, "FLOORED_MODULO") => "Floored Modulo",
        (_, "PINGPONG") => "Ping-Pong",
        (_, "LESS_EQUAL") => "Less Than or Equal",
        (_, "GREATER_EQUAL") => "Greater Than or Equal",
        ("BooleanMath", "XOR") => "Not Equal",
        ("BooleanMath", "XNOR") => "Equal",
        ("BooleanMath", "NAND") => "Not And",
        ("BooleanMath", "IMPLY") => "Imply",
        ("BooleanMath", "NIMPLY") => "Subtract",
        _ => return enum_label(operation),
    };
    label.to_owned()
}

/// How Blender shows the value `value` of an enum property: `RGBA` is
/// Color, `FLOAT_VECTOR` Vector, `LESS_THAN` Less Than.
pub fn enum_label(value: &str) -> String {
    let label = match value {
        "FLOAT" => "Float",
        "INT" => "Integer",
        "INT8" => "8-Bit Integer",
        "BOOLEAN" => "Boolean",
        "VECTOR" | "FLOAT_VECTOR" | "FLOAT2" => "Vector",
        "RGBA" | "FLOAT_COLOR" | "BYTE_COLOR" => "Color",
        "QUATERNION" => "Rotation",
        "FLOAT4X4" => "Matrix",
        "STRING" => "String",
        "RGB" => "RGB",
        _ => return crate::graph::humanize(&value.to_lowercase()),
    };
    label.to_owned()
}

/// The names Blender gives the first `count` inputs of `node` doing
/// `operation`.
pub fn input_names(node: &str, operation: &str, count: usize) -> Vec<String> {
    let names: Vec<&str> = match (node, operation) {
        ("Math", "POWER") => vec!["Base", "Exponent"],
        ("Math", "LOGARITHM") => vec!["Value", "Base"],
        ("Math", "COMPARE") => vec!["Value", "Value", "Epsilon"],
        ("Math", "SMOOTH_MIN" | "SMOOTH_MAX") => vec!["Value", "Value", "Distance"],
        ("Math", "WRAP") => vec!["Value", "Max", "Min"],
        ("Math", "SNAP") => vec!["Value", "Increment"],
        ("Math", "PINGPONG") => vec!["Value", "Scale"],
        ("Math", _) => vec!["Value"; 3],
        ("VectorMath", "SCALE") => vec!["Vector", "Scale"],
        ("VectorMath", _) => vec!["Vector"; 3],
        ("Compare", _) => vec!["A", "B", "Epsilon"],
        ("BooleanMath", _) => vec!["Boolean"; 2],
        _ => vec![],
    };
    (0..count)
        .map(|i| names.get(i).copied().unwrap_or("").to_owned())
        .collect()
}

/// The output of `node` doing `operation`: its name and type.
pub fn output(node: &str, operation: &str) -> (&'static str, &'static str) {
    match (node, operation) {
        ("VectorMath", "LENGTH" | "DISTANCE" | "DOT_PRODUCT") => ("Value", "Float"),
        ("VectorMath", _) => ("Vector", "Vector"),
        ("Compare", _) => ("Result", "Bool"),
        ("BooleanMath", _) => ("Boolean", "Bool"),
        _ => ("Value", "Float"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn as_the_add_on_chooses() {
        let f = choose("*", &[Some("Float"), Some("Float")]).unwrap();
        assert_eq!((f.node, f.operation.as_str()), ("Math", "MULTIPLY"));
        let f = choose("*", &[Some("Float"), Some("Vector")]).unwrap();
        assert_eq!(
            (f.node, f.operation.as_str(), f.swap),
            ("VectorMath", "SCALE", true)
        );
        let f = choose("==", &[Some("Int"), Some("Int")]).unwrap();
        assert_eq!((f.node, f.data_type), ("Compare", Some("INT")));
        let f = choose("sin", &[Some("Vector")]).unwrap();
        assert_eq!(f.node, "VectorMath");
        assert_eq!(choose("not", &[None]).unwrap().node, "BooleanMath");
        assert!(choose("noise", &[None]).is_none());
    }

    #[test]
    fn labels_as_blender_shows_them() {
        assert_eq!(operation_label("Math", "MULTIPLY"), "Multiply");
        assert_eq!(
            operation_label("Compare", "LESS_EQUAL"),
            "Less Than or Equal"
        );
        assert_eq!(operation_label("BooleanMath", "XOR"), "Not Equal");
        assert_eq!(enum_label("RGBA"), "Color");
        assert_eq!(input_names("Math", "POWER", 2), ["Base", "Exponent"]);
    }
}
