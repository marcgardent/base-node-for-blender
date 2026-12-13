//! Formulas as the nodes they write, after the add-on's `blender/sugar.py`
//! (python/base_node_blender/sugar.py): the one table of Rust of which operator or function is which
//! operation of which node. `a * 2`, `sin(t)` are Math nodes, Vector Math when an operand is a vector
//! (`v * 2.0` scales it), `<` `==` are Compare, `and` `not` are Boolean Math.
//!
//! The checker (`targets`) and the web view both read these tables; conformance/formula-cases.json
//! holds the cases both this module and the Python one answer the same.

/// A name written in a formula, and the operation it is.
pub type Table = [(&'static str, &'static str)];

pub const ARITHMETIC: [(&str, &str); 4] = [
    ("+", "ADD"),
    ("-", "SUBTRACT"),
    ("*", "MULTIPLY"),
    ("/", "DIVIDE"),
];
/// The products of two vectors, as a sign or as a word.
pub const PRODUCTS: [(&str, &str); 5] = [
    ("⋅", "DOT_PRODUCT"),
    ("×", "CROSS_PRODUCT"),
    ("dot", "DOT_PRODUCT"),
    ("cross", "CROSS_PRODUCT"),
    ("·", "DOT_PRODUCT"),
];
pub const COMPARISONS: [(&str, &str); 6] = [
    ("<", "LESS_THAN"),
    ("<=", "LESS_EQUAL"),
    (">", "GREATER_THAN"),
    (">=", "GREATER_EQUAL"),
    ("==", "EQUAL"),
    ("!=", "NOT_EQUAL"),
];
/// The operators of Boolean Math.
pub const LOGIC: [(&str, &str); 4] = [("and", "AND"), ("or", "OR"), ("xor", "XOR"), ("not", "NOT")];
/// Boolean Math written as a function.
pub const BOOL_FUNCS: [(&str, &str); 6] = [
    ("xor", "XOR"),
    ("xnor", "XNOR"),
    ("nand", "NAND"),
    ("nor", "NOR"),
    ("imply", "IMPLY"),
    ("nimply", "NIMPLY"),
];
/// Math written as a function.
pub const MATH_FUNCS: [(&str, &str); 28] = [
    ("sin", "SINE"),
    ("cos", "COSINE"),
    ("tan", "TANGENT"),
    ("asin", "ARCSINE"),
    ("acos", "ARCCOSINE"),
    ("atan", "ARCTANGENT"),
    ("atan2", "ARCTAN2"),
    ("sinh", "SINH"),
    ("cosh", "COSH"),
    ("tanh", "TANH"),
    ("sqrt", "SQRT"),
    ("abs", "ABSOLUTE"),
    ("exp", "EXPONENT"),
    ("log", "LOGARITHM"),
    ("pow", "POWER"),
    ("min", "MINIMUM"),
    ("max", "MAXIMUM"),
    ("floor", "FLOOR"),
    ("ceil", "CEIL"),
    ("fract", "FRACT"),
    ("round", "ROUND"),
    ("trunc", "TRUNC"),
    ("sign", "SIGN"),
    ("mod", "MODULO"),
    ("radians", "RADIANS"),
    ("degrees", "DEGREES"),
    ("smooth_min", "SMOOTH_MIN"),
    ("smooth_max", "SMOOTH_MAX"),
];
/// Vector Math written as a function (the products are PRODUCTS' words too).
pub const VECTOR_FUNCS: [(&str, &str); 16] = [
    ("sin", "SINE"),
    ("cos", "COSINE"),
    ("tan", "TANGENT"),
    ("abs", "ABSOLUTE"),
    ("min", "MINIMUM"),
    ("max", "MAXIMUM"),
    ("floor", "FLOOR"),
    ("ceil", "CEIL"),
    ("fract", "FRACTION"),
    ("sign", "SIGN"),
    ("mod", "MODULO"),
    ("length", "LENGTH"),
    ("normalize", "NORMALIZE"),
    ("dot", "DOT_PRODUCT"),
    ("cross", "CROSS_PRODUCT"),
    ("distance", "DISTANCE"),
];

/// The operation `name` is in `table`.
pub fn operation_of(table: &Table, name: &str) -> Option<&'static str> {
    table.iter().find(|(k, _)| *k == name).map(|(_, v)| *v)
}

/// Whether `table` has `name`.
pub fn has(table: &Table, name: &str) -> bool {
    operation_of(table, name).is_some()
}

/// The node an operator is built as, by the table it is in (`Math` for arithmetic, which Vector
/// Math also takes on vectors).
pub fn operator_node(op: &str) -> &'static str {
    if has(&ARITHMETIC, op) {
        "Math"
    } else if has(&PRODUCTS, op) {
        "VectorMath"
    } else if has(&COMPARISONS, op) {
        "Compare"
    } else {
        "BooleanMath"
    }
}

/// The node a formula writes.
#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Formula {
    /// `Math`, `VectorMath`, `Compare` or `BooleanMath`.
    pub node: &'static str,
    /// Blender's identifier: `MULTIPLY`, `LESS_THAN`.
    pub operation: String,
    /// Compare's data type: `FLOAT`, `INT`, `VECTOR`, `STRING`, `RGBA`.
    pub data_type: Option<&'static str>,
    /// The operands go in the other order (a number times a vector).
    pub swap: bool,
}

#[derive(PartialEq, Eq, Clone, Copy)]
enum Kind {
    Scalar,
    Vector,
}

/// A type's kind; an unknown type counts as a number, as most are.
fn kind(t: Option<&str>) -> Kind {
    match t {
        Some("Vector" | "Color") => Kind::Vector,
        _ => Kind::Scalar,
    }
}

/// The node `op` (an operator, `neg`, `not`, or a function) writes on
/// operands of `types`; none when it writes none.
pub fn choose(op: &str, types: &[Option<&str>]) -> Option<Formula> {
    let formula = |node, operation: &str| Formula {
        node,
        operation: operation.to_owned(),
        data_type: None,
        swap: false,
    };
    if let Some(operation) = operation_of(&COMPARISONS, op) {
        let data = if types.contains(&Some("String")) {
            "STRING"
        } else if !types.is_empty() && types.iter().all(|t| *t == Some("Color")) {
            "RGBA"
        } else if types.iter().any(|t| kind(*t) == Kind::Vector) {
            "VECTOR"
        } else if !types.is_empty() && types.iter().all(|t| *t == Some("Int")) {
            "INT"
        } else {
            "FLOAT"
        };
        return Some(Formula {
            data_type: Some(data),
            ..formula("Compare", operation)
        });
    }
    if let Some(operation) = operation_of(&PRODUCTS, op) {
        return Some(formula("VectorMath", operation));
    }
    if let Some(operation) = operation_of(&LOGIC, op).or_else(|| operation_of(&BOOL_FUNCS, op)) {
        return Some(formula("BooleanMath", operation));
    }
    let kinds: Vec<Kind> = types.iter().map(|t| kind(*t)).collect();
    let vector = kinds.contains(&Kind::Vector);
    if op == "neg" {
        return Some(if vector {
            formula("VectorMath", "SCALE")
        } else {
            formula("Math", "MULTIPLY")
        });
    }
    if let Some(operation) = operation_of(&ARITHMETIC, op) {
        if !vector {
            return Some(formula("Math", operation));
        }
        if op == "*" && kinds.len() == 2 && kinds[0] != kinds[1] {
            // A vector times a number scales it; Vector Math takes the vector first.
            return Some(Formula {
                swap: kinds[0] != Kind::Vector,
                ..formula("VectorMath", "SCALE")
            });
        }
        return Some(formula("VectorMath", operation));
    }
    if vector {
        return operation_of(&VECTOR_FUNCS, op).map(|o| formula("VectorMath", o));
    }
    if let Some(operation) = operation_of(&MATH_FUNCS, op) {
        return Some(formula("Math", operation));
    }
    // A vector function on numbers still is a Vector Math node.
    if matches!(op, "length" | "normalize" | "distance") {
        return operation_of(&VECTOR_FUNCS, op).map(|o| formula("VectorMath", o));
    }
    None
}

/// What `==` and `!=` give Math's Compare as its Epsilon: the Epsilon of a new Compare node.
pub const EPSILON: &str = "0.001";

/// A comparison where the tree has no Compare node (a shader tree): Math's
/// operation, and whether its result is taken from 1 (`a >= b` is
/// `1 - (a < b)`).
pub fn math_compare(op: &str) -> Option<(&'static str, bool)> {
    Some(match op {
        ">" => ("GREATER_THAN", false),
        "<" => ("LESS_THAN", false),
        ">=" => ("LESS_THAN", true),
        "<=" => ("GREATER_THAN", true),
        "==" => ("COMPARE", false),
        "!=" => ("COMPARE", true),
        _ => return None,
    })
}
