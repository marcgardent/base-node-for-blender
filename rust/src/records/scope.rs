//! The records and enums a text sees, what a value of each is in a Blender tree (its Shape), and
//! the errors a lowering finds.

use std::collections::HashMap;
use std::rc::Rc;

use base_node::ast::{key, Arg, EnumType, Expr, Param, TypeDecl};
use base_node::Diagnostic;

use super::nodes::BLENDER_TYPES;

/// The code of an error of the checker, as `CHECK` of python/base_node_blender/_core.py.
const CHECK: &str = "blender.check";

/// The Bundle item of an enum with fields that holds the index of its case.
pub(super) const CASE: &str = "case";
/// The option of a geometry that makes it a table of a record: `Geometry(record: Enemy)`.
pub(super) const TABLE_OPTION: &str = "record";

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(super) enum Kind {
    Record,
    /// A plain enum: no case has fields.
    Enum,
    /// An enum with fields.
    Variant,
    Table,
}

/// What a value is beyond its Blender type: a record, an enum, an enum with fields, a table. Two
/// are the same of one declaration.
#[derive(Clone, Debug)]
pub(super) struct Shape {
    pub kind: Kind,
    pub decl: Rc<TypeDecl>,
}

impl PartialEq for Shape {
    fn eq(&self, other: &Self) -> bool {
        self.kind == other.kind && Rc::ptr_eq(&self.decl, &other.decl)
    }
}

impl Shape {
    /// The Shape of a record or an enum declaration.
    pub fn of(decl: &Rc<TypeDecl>) -> Self {
        let kind = match &**decl {
            TypeDecl::Record(_) => Kind::Record,
            TypeDecl::Enum(e) if e.cases.iter().all(|c| c.fields.is_none()) => Kind::Enum,
            TypeDecl::Enum(_) => Kind::Variant,
        };
        Shape {
            kind,
            decl: decl.clone(),
        }
    }

    pub fn name(&self) -> String {
        match self.kind {
            Kind::Table => format!("Geometry(record: {})", self.decl.name()),
            _ => self.decl.name().to_owned(),
        }
    }

    pub fn blender_type(&self) -> &'static str {
        match self.kind {
            Kind::Record | Kind::Variant => "Bundle",
            Kind::Enum => "Int",
            Kind::Table => "Geometry",
        }
    }

    /// A record or an enum with fields: a Bundle, its fields read through a Separate Bundle.
    pub fn has_fields(&self) -> bool {
        matches!(self.kind, Kind::Record | Kind::Variant)
    }

    /// The fields of a record or of the rows of a table.
    pub fn fields(&self) -> &[Param] {
        match &*self.decl {
            TypeDecl::Record(r) => &r.fields,
            TypeDecl::Enum(_) => &[],
        }
    }

    pub fn enum_decl(&self) -> Option<&EnumType> {
        match &*self.decl {
            TypeDecl::Enum(e) => Some(e),
            TypeDecl::Record(_) => None,
        }
    }
}

/// What a value is: of a Blender type alone, a Shape, or the outputs of a node with several (a
/// graph's call, a zone), each with its Shape, by key in order.
#[derive(Clone, Debug, Default)]
pub(super) enum Found {
    #[default]
    Plain,
    Shape(Shape),
    Outputs(Rc<Vec<(String, Option<Shape>)>>),
}

impl Found {
    pub fn from(shape: Option<Shape>) -> Self {
        shape.map_or(Found::Plain, Found::Shape)
    }

    pub fn shape(&self) -> Option<&Shape> {
        match self {
            Found::Shape(s) => Some(s),
            _ => None,
        }
    }

    /// The Shape of output `k` of a node with several.
    pub fn output(&self, k: &str) -> Option<Shape> {
        match self {
            Found::Outputs(by_key) => by_key.iter().find(|(o, _)| o == k)?.1.clone(),
            _ => None,
        }
    }

    /// The outputs of a node by key: the last of a key wins, in the place of its first.
    pub fn outputs(items: impl IntoIterator<Item = (String, Option<Shape>)>) -> Self {
        let mut by_key: Vec<(String, Option<Shape>)> = Vec::new();
        for (k, s) in items {
            match by_key.iter_mut().find(|(o, _)| *o == k) {
                Some(slot) => slot.1 = s,
                None => by_key.push((k, s)),
            }
        }
        Found::Outputs(Rc::new(by_key))
    }
}

/// The records and enums a file sees, its own and those its uses bring, by name; and the errors
/// found so far.
pub(super) struct Scope {
    types: HashMap<String, Rc<TypeDecl>>,
    filename: String,
    pub diagnostics: Vec<Diagnostic>,
    bundles: bool,
    /// A Bundle refused once: the rest of the text would say it again.
    refused: bool,
}

impl Scope {
    pub fn new(types: HashMap<String, Rc<TypeDecl>>, filename: &str, bundles: bool) -> Self {
        Scope {
            types,
            filename: filename.to_owned(),
            diagnostics: Vec::new(),
            bundles,
            refused: false,
        }
    }

    /// A type of the file: over one of that name a use brings.
    pub fn declare(&mut self, t: Rc<TypeDecl>) {
        self.types.insert(t.name().to_owned(), t);
    }

    pub fn error(&mut self, line: usize, col: usize, message: String) {
        self.diagnostics.push(Diagnostic {
            filename: self.filename.clone(),
            line,
            col,
            code: CHECK.to_owned(),
            message,
        });
    }

    pub fn error_at(&mut self, e: &Expr, message: String) {
        self.error(e.line(), e.col(), message);
    }

    /// A record or an enum with fields is a Bundle: refused where Blender has none.
    pub fn bundle(&mut self, shape: &Shape, line: usize, col: usize) {
        if self.bundles || self.refused || !shape.has_fields() {
            return;
        }
        self.refused = true;
        let what = if shape.kind == Kind::Record {
            "record"
        } else {
            "enum with fields"
        };
        self.error(
            line,
            col,
            format!(
                "a {what} is a Bundle, which this Blender has not ({}): Blender 5.2 and later have them",
                shape.name()
            ),
        );
    }

    /// The declaration a name or a qualified name (`tick::Timer`) is.
    pub fn find(&self, name: &str) -> Option<&Rc<TypeDecl>> {
        if let Some(t) = self.types.get(name) {
            return Some(t);
        }
        let (_, last) = name.rsplit_once("::")?;
        self.types.get(last)
    }

    pub fn find_record(&self, name: &str) -> Option<Rc<TypeDecl>> {
        self.find(name)
            .filter(|t| matches!(***t, TypeDecl::Record(_)))
            .cloned()
    }

    pub fn find_enum(&self, name: &str) -> Option<Rc<TypeDecl>> {
        self.find(name)
            .filter(|t| matches!(***t, TypeDecl::Enum(_)))
            .cloned()
    }

    /// The Shape of a written type and its options, none for a type of Blender.
    pub fn shape(&mut self, type_name: &str, options: &[Arg]) -> Option<Shape> {
        if type_name == "Geometry" {
            let table = options
                .iter()
                .find(|o| o.name.as_deref() == Some(TABLE_OPTION))?;
            let decl = match &table.value {
                Expr::Ref(r) => self.find_record(&r.name),
                _ => None,
            };
            if decl.is_none() {
                self.error(
                    table.line,
                    table.col,
                    "a table's rows are a record: Geometry(record: Enemy)".to_owned(),
                );
            }
            return decl.map(|decl| Shape {
                kind: Kind::Table,
                decl,
            });
        }
        self.find(type_name).map(Shape::of)
    }

    pub fn shape_of(&mut self, p: &Param) -> Option<Shape> {
        self.shape(&p.type_name, &p.options)
    }

    /// The Blender type of a field or of an input written with a record or an enum.
    pub fn blender_type(&mut self, p: &Param) -> String {
        self.shape_of(p)
            .map_or_else(|| p.type_name.clone(), |s| s.blender_type().to_owned())
    }

    pub fn check_declaration(&mut self, t: &TypeDecl) {
        let e = match t {
            TypeDecl::Record(r) => return self.check_fields(&r.fields, &r.name),
            TypeDecl::Enum(e) => e,
        };
        let mut seen = Vec::new();
        for c in &e.cases {
            if seen.contains(&&c.name) {
                self.error(
                    c.line,
                    c.col,
                    format!("case '{}' declared twice in {}", c.name, e.name),
                );
            }
            seen.push(&c.name);
            let Some(fields) = &c.fields else {
                continue;
            };
            self.check_fields(fields, &format!("{}::{}", e.name, c.name));
            for f in fields.iter().filter(|f| key(&f.name) == CASE) {
                self.error(
                    f.line,
                    f.col,
                    format!(
                        "'{CASE}' holds the index of the case of {}: name the field otherwise",
                        e.name
                    ),
                );
            }
        }
    }

    fn check_fields(&mut self, params: &[Param], owner: &str) {
        let mut seen = Vec::new();
        for f in params {
            let k = key(&f.name);
            if seen.contains(&k) {
                self.error(
                    f.line,
                    f.col,
                    format!("field '{}' declared twice in {owner}", f.name),
                );
            }
            seen.push(k);
            if BLENDER_TYPES.contains(&f.type_name.as_str()) {
                continue;
            }
            match self.find(&f.type_name).cloned() {
                None => self.error(
                    f.line,
                    f.col,
                    format!(
                        "unknown type '{}' of field '{}'; expected a record, an enum or one of: {}",
                        f.type_name,
                        f.name,
                        BLENDER_TYPES.join(", ")
                    ),
                ),
                Some(decl) => {
                    if let (TypeDecl::Enum(e), Some(d)) = (&*decl, &f.default) {
                        self.case_index(e, d);
                    }
                }
            }
        }
    }

    /// The index of the case `e` names (`Mode.Walk`, `Walk`), none after an error.
    pub fn case_index(&mut self, decl: &EnumType, e: &Expr) -> Option<usize> {
        let name = match e {
            Expr::Member(m) => Some(m.socket.as_str()),
            Expr::Ref(r) => Some(r.name.as_str()),
            _ => None,
        };
        let found = decl
            .cases
            .iter()
            .position(|c| Some(c.name.as_str()) == name);
        if found.is_none() {
            let message = format!(
                "{} has no case '{}'; cases: {}",
                decl.name,
                name.unwrap_or("None"),
                case_names(decl)
            );
            self.error_at(e, message);
        }
        found
    }
}

/// The names of the cases of an enum, a comma apart.
pub(super) fn case_names(decl: &EnumType) -> String {
    let names: Vec<&str> = decl.cases.iter().map(|c| c.name.as_str()).collect();
    names.join(", ")
}

/// The names of the fields of a record or a case, a comma apart.
pub(super) fn field_names(fields: &[Param]) -> String {
    let names: Vec<&str> = fields.iter().map(|f| f.name.as_str()).collect();
    names.join(", ")
}
