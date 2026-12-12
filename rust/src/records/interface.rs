//! A graph's inputs and outputs with their records, enums and tables lowered, and what a call
//! reads of them: its [`Signature`].

use std::collections::HashMap;

use base_node::ast::{EnumType, Expr, Param};

use super::body::Body;
use super::nodes::At;
use super::scope::{Found, Kind, Scope, Shape, TABLE_OPTION};

/// What a call reads of a lowered graph: the shape of each input and output, and the default of
/// each record input, which the calls that leave the input out build (a Bundle input has none).
#[derive(Clone, Debug, Default)]
pub struct Signature {
    pub(super) params: Vec<Port>,
    pub(super) outputs: Vec<Port>,
    pub(super) single_output: bool,
}

/// An input or an output of a lowered graph.
#[derive(Clone, Debug)]
pub(super) struct Port {
    pub key: String,
    pub name: String,
    pub at: At,
    pub shape: Option<Shape>,
    /// A record input's default, lowered: what a call that leaves the input out gives it
    pub built_default: Option<Expr>,
}

impl Port {
    pub fn plain(p: &Param) -> Self {
        Port {
            key: p.key(),
            name: p.name.clone(),
            at: At::new(p.line, p.col),
            shape: None,
            built_default: None,
        }
    }
}

impl Signature {
    /// The signature of a graph whose interface holds no record nor enum.
    pub(super) fn plain(params: &[Param], outputs: &[Param], single_output: bool) -> Self {
        Signature {
            params: params.iter().map(Port::plain).collect(),
            outputs: outputs.iter().map(Port::plain).collect(),
            single_output,
        }
    }

    /// What a call of it gives: the Shape of its output, or of each.
    pub(super) fn found(&self) -> Found {
        let shapes = self
            .outputs
            .iter()
            .map(|o| (o.key.clone(), o.shape.clone()));
        if self.single_output {
            Found::from(self.outputs.first().and_then(|o| o.shape.clone()))
        } else {
            Found::outputs(shapes)
        }
    }
}

/// A graph's interface lowered: its inputs and outputs as Blender has them, and its Signature.
pub(super) struct Interface {
    pub params: Vec<Param>,
    pub outputs: Vec<Param>,
    pub signature: Signature,
}

#[derive(Clone, Copy, PartialEq, Eq)]
enum Side {
    Input,
    Output,
}

/// The interface of a graph of `kind`, its records, enums and tables lowered.
pub(super) fn interface(
    scope: &mut Scope,
    kind: &str,
    params: &[Param],
    outputs: &[Param],
    single_output: bool,
) -> Interface {
    let mut lowering = Ports {
        scope,
        kind,
        written: params,
    };
    let (params, inputs): (Vec<_>, Vec<_>) =
        params.iter().map(|p| lowering.port(p, Side::Input)).unzip();
    let (outputs, outs): (Vec<_>, Vec<_>) = outputs
        .iter()
        .map(|p| lowering.port(p, Side::Output))
        .unzip();
    Interface {
        params,
        outputs,
        signature: Signature {
            params: inputs,
            outputs: outs,
            single_output,
        },
    }
}

struct Ports<'a> {
    scope: &'a mut Scope,
    kind: &'a str,
    /// The graph's inputs as written: what a record input's default sees
    written: &'a [Param],
}

impl Ports<'_> {
    fn port(&mut self, p: &Param, side: Side) -> (Param, Port) {
        let mut port = Port::plain(p);
        let Some(shape) = self.scope.shape_of(p) else {
            return (p.clone(), port);
        };
        self.scope.bundle(&shape, p.line, p.col);
        let mut q = Param {
            type_name: shape.blender_type().to_owned(),
            options: p
                .options
                .iter()
                .filter(|o| !(shape.kind == Kind::Table && o.name.as_deref() == Some(TABLE_OPTION)))
                .cloned()
                .collect(),
            ..p.clone()
        };
        if let Some(decl) = shape.enum_decl().filter(|_| shape.kind == Kind::Enum) {
            self.enum_port(&mut q, decl, side);
        } else if let (Some(default), Side::Input) = (&p.default, side) {
            if shape.kind != Kind::Record {
                let message = format!("an input of type {} has no default", shape.name());
                self.scope.error_at(default, message);
            } else {
                port.built_default = Some(self.built(default, &shape));
            }
            q.default = None;
        }
        if shape.has_fields() && self.kind != "geometry" {
            let message = format!(
                "{}: a {} is a Bundle, which only a geometry tree has",
                p.name,
                shape.name()
            );
            self.scope.error(p.line, p.col, message);
        }
        port.shape = Some(shape);
        (q, port)
    }

    /// A record input's default, built: what each call that leaves the input out gives it.
    fn built(&mut self, default: &Expr, shape: &Shape) -> Expr {
        let plain = Signature::plain(self.written, &[], false);
        let none = HashMap::new();
        let (built, found) =
            Body::new(self.scope, self.kind, &plain, &none).value(default.clone(), &HashMap::new());
        if let Some(found) = found.shape().filter(|f| *f != shape) {
            let message = format!("expects {}, receives {}", shape.name(), found.name());
            self.scope.error_at(default, message);
        }
        built
    }

    /// An enum's input or output is an Int: its case's index, between 0 and the last case, its
    /// cases in its description.
    fn enum_port(&mut self, q: &mut Param, decl: &EnumType, side: Side) {
        let at = At::new(q.line, q.col);
        if let Some(default) = q.default.take() {
            let i = self.scope.case_index(decl, &default);
            q.default = Some(At::of(&default).number(i.unwrap_or(0)));
        }
        if q.range.is_none() && side == Side::Input {
            let last = decl.cases.len().saturating_sub(1);
            q.range = Some((Some(at.number(0)), Some(at.number(last))));
        }
        if !q
            .options
            .iter()
            .any(|o| o.name.as_deref() == Some("description"))
        {
            let cases: Vec<String> = decl
                .cases
                .iter()
                .enumerate()
                .map(|(i, c)| format!("{i} {}", c.name))
                .collect();
            let text = format!("{}: {}", decl.name, cases.join(", "));
            q.options
                .push(at.arg(Some("description"), at.string(&text), None));
        }
    }
}
