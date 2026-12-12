//! The pieces a lowering writes: the nodes a record, an enum, `with` and `match` build, as the
//! syntax tree of the core holds them, each placed where what it stands for is written.

use base_node::ast::{Arg, BoolLit, Call, Expr, Member, Number, Param, Ref, Setting, StringLit};

/// The types of Blender a socket has (`schema.TYPES` of the Python library): a record or an enum
/// may take none of these names.
pub(super) const BLENDER_TYPES: [&str; 23] = [
    "Float",
    "Int",
    "Bool",
    "Vector",
    "Color",
    "Rotation",
    "Matrix",
    "String",
    "Menu",
    "Geometry",
    "Shader",
    "Object",
    "Collection",
    "Material",
    "Image",
    "Texture",
    "Font",
    "Sound",
    "Scene",
    "Mask",
    "Text",
    "Bundle",
    "Closure",
];

/// The attribute type of a table's column, by the column's type: what a Named Attribute reads.
pub(super) fn attribute_type(type_name: &str) -> Option<&'static str> {
    Some(match type_name {
        "Float" => "FLOAT",
        "Int" => "INT",
        "Bool" => "BOOLEAN",
        "Vector" => "FLOAT_VECTOR",
        "Color" => "FLOAT_COLOR",
        "Rotation" => "QUATERNION",
        "Matrix" => "FLOAT4X4",
        _ => return None,
    })
}

/// The socket type of a Bundle's item, by its type: what a Store Bundle Item writes. None for a
/// type no item holds.
pub(super) fn item_type(type_name: &str) -> Option<&'static str> {
    Some(match type_name {
        "Float" => "FLOAT",
        "Int" => "INT",
        "Bool" => "BOOLEAN",
        "Vector" => "VECTOR",
        "Color" => "RGBA",
        "Rotation" => "ROTATION",
        "Matrix" => "MATRIX",
        "String" => "STRING",
        "Menu" => "MENU",
        "Geometry" => "GEOMETRY",
        "Shader" => "SHADER",
        "Object" => "OBJECT",
        "Collection" => "COLLECTION",
        "Material" => "MATERIAL",
        "Image" => "IMAGE",
        "Texture" => "TEXTURE",
        "Bundle" => "BUNDLE",
        "Closure" => "CLOSURE",
        _ => return None,
    })
}

/// Where a piece goes: the line and column of what it stands for.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) struct At {
    pub line: usize,
    pub col: usize,
}

impl At {
    pub fn of(e: &Expr) -> Self {
        At {
            line: e.line(),
            col: e.col(),
        }
    }

    pub fn new(line: usize, col: usize) -> Self {
        At { line, col }
    }

    pub fn number(self, value: usize) -> Expr {
        Expr::Number(Number {
            value: value as f64,
            is_int: true,
            line: self.line,
            col: self.col,
        })
    }

    pub fn string(self, value: &str) -> Expr {
        Expr::String(StringLit {
            value: value.to_owned(),
            line: self.line,
            col: self.col,
        })
    }

    pub fn reference(self, name: &str) -> Expr {
        Expr::Ref(Ref {
            name: name.to_owned(),
            line: self.line,
            col: self.col,
        })
    }

    pub fn member(self, target: Expr, socket: &str) -> Expr {
        Expr::Member(Member {
            target: Box::new(target),
            socket: socket.to_owned(),
            line: self.line,
            col: self.col,
        })
    }

    /// A node's call: its arguments, the enum value of its first setting, the outputs it declares.
    pub fn call(
        self,
        name: &str,
        args: Vec<Arg>,
        setting: Option<&str>,
        outputs: Option<Vec<Param>>,
    ) -> Expr {
        Expr::Call(Call {
            name: name.to_owned(),
            args,
            line: self.line,
            col: self.col,
            outputs,
            single_output: false,
            type_args: None,
            settings: setting
                .map(|s| Setting {
                    name: None,
                    value: self.reference(s),
                    line: self.line,
                    col: self.col,
                })
                .into_iter()
                .collect(),
        })
    }

    pub fn arg(self, name: Option<&str>, value: Expr, type_decl: Option<Param>) -> Arg {
        Arg {
            name: name.map(str::to_owned),
            value,
            line: self.line,
            col: self.col,
            options: Vec::new(),
            type_decl,
            alias: None,
        }
    }

    pub fn param(self, name: &str, type_name: &str) -> Param {
        Param {
            name: name.to_owned(),
            type_name: type_name.to_owned(),
            line: self.line,
            col: self.col,
            default: None,
            range: None,
            options: Vec::new(),
            alias: None,
        }
    }
}

/// `_`: no value, a type's zero.
pub(super) fn is_no_value(e: &Expr) -> bool {
    matches!(e, Expr::Ref(r) if r.name == "_")
}

/// A copy of a built expression placed at `at`, every piece of it: a default a call builds is the
/// call's.
pub(super) fn relocated(mut e: Expr, at: At) -> Expr {
    relocate(&mut e, at);
    e
}

fn relocate(e: &mut Expr, at: At) {
    match e {
        Expr::Number(Number { line, col, .. })
        | Expr::String(StringLit { line, col, .. })
        | Expr::Bool(BoolLit { line, col, .. })
        | Expr::Ref(Ref { line, col, .. }) => (*line, *col) = (at.line, at.col),
        Expr::Tuple(t) => {
            (t.line, t.col) = (at.line, at.col);
            t.items.iter_mut().for_each(|x| relocate(x, at));
        }
        Expr::Member(m) => {
            (m.line, m.col) = (at.line, at.col);
            relocate(&mut m.target, at);
        }
        Expr::Call(c) => {
            (c.line, c.col) = (at.line, at.col);
            c.args.iter_mut().for_each(|a| relocate_arg(a, at));
            for s in &mut c.settings {
                (s.line, s.col) = (at.line, at.col);
                relocate(&mut s.value, at);
            }
            c.outputs
                .iter_mut()
                .flatten()
                .for_each(|p| relocate_param(p, at));
        }
        Expr::Pipe(p) => {
            (p.line, p.col) = (at.line, at.col);
            relocate(&mut p.left, at);
            relocate(&mut p.call, at);
        }
        Expr::BinOp(b) => {
            (b.line, b.col) = (at.line, at.col);
            relocate(&mut b.left, at);
            relocate(&mut b.right, at);
        }
        Expr::Neg(n) => {
            (n.line, n.col) = (at.line, at.col);
            relocate(&mut n.value, at);
        }
        Expr::Not(n) => {
            (n.line, n.col) = (at.line, at.col);
            relocate(&mut n.value, at);
        }
        Expr::Cond(c) => {
            (c.line, c.col) = (at.line, at.col);
            relocate(&mut c.cond, at);
            relocate(&mut c.then, at);
            relocate(&mut c.orelse, at);
        }
        Expr::With(w) => {
            (w.line, w.col) = (at.line, at.col);
            relocate(&mut w.target, at);
            w.fields.iter_mut().for_each(|a| relocate_arg(a, at));
        }
        Expr::Match(m) => {
            (m.line, m.col) = (at.line, at.col);
            relocate(&mut m.subject, at);
            for c in &mut m.cases {
                (c.line, c.col) = (at.line, at.col);
                relocate(&mut c.value, at);
            }
        }
    }
}

fn relocate_arg(a: &mut Arg, at: At) {
    (a.line, a.col) = (at.line, at.col);
    relocate(&mut a.value, at);
    a.options.iter_mut().for_each(|o| relocate_arg(o, at));
    if let Some(p) = &mut a.type_decl {
        relocate_param(p, at);
    }
}

fn relocate_param(p: &mut Param, at: At) {
    (p.line, p.col) = (at.line, at.col);
    if let Some(d) = &mut p.default {
        relocate(d, at);
    }
    if let Some((lo, hi)) = &mut p.range {
        lo.iter_mut()
            .chain(hi.iter_mut())
            .for_each(|x| relocate(x, at));
    }
    p.options.iter_mut().for_each(|o| relocate_arg(o, at));
}
