//! Records, enums, `with` and `match` (language 1.2) lowered to the nodes of a Blender tree, as
//! `records.lower` of the Python library lowers them.
//!
//! The core reads `record` and `enum` declarations, `with` and `match` into its syntax tree; what
//! they build is the host's. Here a text that uses them is rewritten into the language every
//! earlier version of this library already reads:
//!
//! - a **record** is a Bundle: `Player(lives: 2)` a Combine Bundle of every field (those left out
//!   take their default), `p.lives` a field of one Separate Bundle per name, shared by every read
//!   of it, `p with (lives: 2)` a Store Bundle Item per field changed;
//! - a **plain enum** (no case has fields) is an Int, the case's index: `Mode.Walk` is `1`, an
//!   input of that type an Int from 0 to the last case, its cases in its description;
//! - an **enum with fields** is a Bundle holding the case's index as `case` and the case's fields:
//!   `Command::Spawn(at: p)` a Combine Bundle;
//! - a **table** `Geometry(record: Enemy)` is a geometry whose points are rows and whose named
//!   attributes are columns: `enemies.hp` reads a column (Named Attribute), `enemies with (hp: …)`
//!   writes it (Store Named Attribute, on points);
//! - **match** is an Index Switch on the case's index, a case with fields reading them from the
//!   subject's Bundle.
//!
//! A module's records and enums come with every `use` of it, by their names, and its graphs'
//! inputs and outputs keep their record type for the calls that read them ([`Signature`]). A
//! record input's default is built by each call that leaves the input out, since a Bundle input
//! has no default of its own.

mod body;
mod interface;
mod nodes;
mod scope;

use std::collections::HashMap;
use std::rc::Rc;

use base_node::ast::{key, File, Graph, Param, ParamTreeItem, TypeDecl};
use base_node::Diagnostic;

use body::{Body, Signatures};
use interface::interface;
use nodes::BLENDER_TYPES;
use scope::Scope;

pub use interface::Signature;

/// The records and enums a file declares, each by its name: what a `use` of the file brings.
#[derive(Clone, Debug, Default)]
pub struct Types(Vec<Rc<TypeDecl>>);

impl Types {
    /// The types `file` declares; of two of one name, the last.
    pub fn of(file: &File) -> Self {
        let mut out: Vec<Rc<TypeDecl>> = Vec::new();
        for t in &file.types {
            match out.iter_mut().find(|o| o.name() == t.name()) {
                Some(slot) => *slot = Rc::new(t.clone()),
                None => out.push(Rc::new(t.clone())),
            }
        }
        Types(out)
    }
}

/// How a file is lowered: the types and graphs its uses bring, and whether the Blender that
/// builds it has Bundles.
#[derive(Clone, Debug)]
pub struct Lowering {
    filename: String,
    imported: Vec<Types>,
    callables: Signatures,
    bundles: bool,
}

impl Default for Lowering {
    fn default() -> Self {
        Lowering {
            filename: "<text>".to_owned(),
            imported: Vec::new(),
            callables: Signatures::new(),
            bundles: true,
        }
    }
}

impl Lowering {
    pub fn new() -> Self {
        Self::default()
    }

    /// The file its errors name.
    pub fn filename(mut self, filename: &str) -> Self {
        self.filename = filename.to_owned();
        self
    }

    /// The types a use brings; of a name two uses bring, the first one's.
    pub fn import(mut self, types: Types) -> Self {
        self.imported.push(types);
        self
    }

    /// A graph a use imports, by the name a call writes (`tick::timer`, `timer`), lowered.
    pub fn callable(mut self, name: &str, signature: Rc<Signature>) -> Self {
        self.callables.insert(name.to_owned(), signature);
        self
    }

    /// For a Blender with no Bundle (4.5): a record or an enum with fields is an error.
    pub fn without_bundles(mut self) -> Self {
        self.bundles = false;
        self
    }

    /// The file with its records, enums, `with` and `match` lowered. A file that declares no
    /// type, imports none and writes no `with` nor `match` is left as it is.
    pub fn lower(&self, file: &File) -> Lowered {
        let own = Types::of(file);
        let mut types: HashMap<String, Rc<TypeDecl>> = HashMap::new();
        for t in self.imported.iter().flat_map(|t| &t.0) {
            types
                .entry(t.name().to_owned())
                .or_insert_with(|| t.clone());
        }
        if file.types.is_empty() && types.is_empty() && !writes_sugar(file) {
            return Lowered::unchanged(file, own);
        }
        let mut scope = Scope::new(types, &self.filename, self.bundles);
        declare(&mut scope, file, &own);
        let interfaces: Vec<_> = file
            .graphs
            .iter()
            .map(|g| interface(&mut scope, &g.kind, &g.params, &g.outputs, g.single_output))
            .collect();
        let mut signatures = self.callables.clone();
        let mut graphs = Vec::with_capacity(file.graphs.len());
        for (g, i) in file.graphs.iter().zip(interfaces) {
            let signature = Rc::new(i.signature);
            signatures.insert(g.name.clone(), signature.clone());
            signatures.insert(key(&g.name), signature.clone());
            graphs.push((with_interface(g, i.params, i.outputs), signature));
        }
        let mut lowered = File {
            uses: file.uses.clone(),
            graphs: Vec::with_capacity(graphs.len()),
            types: file.types.clone(),
        };
        let mut kept = Vec::with_capacity(graphs.len());
        for (mut g, signature) in graphs {
            let body = std::mem::take(&mut g.body);
            g.body = Body::new(&mut scope, &g.kind, &signature, &signatures).graph(body);
            lowered.graphs.push(g);
            kept.push(signature);
        }
        Lowered {
            file: lowered,
            types: own,
            signatures: kept,
            diagnostics: scope.diagnostics,
        }
    }
}

/// The file with its records, enums, `with` and `match` lowered, nothing imported.
pub fn lower(file: &File) -> Lowered {
    Lowering::new().lower(file)
}

/// A file whose records, enums, `with` and `match` are lowered: what each graph builds, what a
/// call reads of it, and the errors found.
#[derive(Clone, Debug)]
pub struct Lowered {
    file: File,
    types: Types,
    signatures: Vec<Rc<Signature>>,
    diagnostics: Vec<Diagnostic>,
}

impl Lowered {
    fn unchanged(file: &File, types: Types) -> Self {
        Lowered {
            signatures: file
                .graphs
                .iter()
                .map(|g| Rc::new(Signature::plain(&g.params, &g.outputs, g.single_output)))
                .collect(),
            file: file.clone(),
            types,
            diagnostics: Vec::new(),
        }
    }

    pub fn file(&self) -> &File {
        &self.file
    }

    pub fn into_file(self) -> File {
        self.file
    }

    /// The types the file declares: what a use of it brings.
    pub fn types(&self) -> &Types {
        &self.types
    }

    /// What a call reads of graph `at` of the file.
    pub fn signature(&self, at: usize) -> Option<&Rc<Signature>> {
        self.signatures.get(at)
    }

    /// What could not be lowered, each said where it is written; what it is about is left as
    /// written.
    pub fn diagnostics(&self) -> &[Diagnostic] {
        &self.diagnostics
    }
}

/// The file's own types in `scope`, over those its uses bring, each checked.
fn declare(scope: &mut Scope, file: &File, own: &Types) {
    let mut seen = Vec::new();
    for t in &file.types {
        let word = match t {
            TypeDecl::Record(_) => "record",
            TypeDecl::Enum(_) => "enum",
        };
        if seen.contains(&t.name()) {
            scope.error(
                t.line(),
                col(t),
                format!("type '{}' declared twice", t.name()),
            );
        } else if BLENDER_TYPES.contains(&t.name()) {
            let message = format!(
                "'{}' is a type of Blender: name the {word} otherwise",
                t.name()
            );
            scope.error(t.line(), col(t), message);
        }
        seen.push(t.name());
    }
    for t in &own.0 {
        scope.declare(t.clone());
    }
    for t in &file.types {
        scope.check_declaration(t);
    }
}

fn col(t: &TypeDecl) -> usize {
    match t {
        TypeDecl::Record(r) => r.col,
        TypeDecl::Enum(e) => e.col,
    }
}

/// `g` with its inputs and outputs lowered, its panels holding them.
fn with_interface(g: &Graph, params: Vec<Param>, outputs: Vec<Param>) -> Graph {
    Graph {
        param_tree: g.param_tree.as_ref().map(|t| in_panels(t, &params)),
        output_tree: g.output_tree.as_ref().map(|t| in_panels(t, &outputs)),
        params,
        outputs,
        ..g.clone()
    }
}

/// The panels `tree`, their inputs (or outputs) replaced in order by `params`.
fn in_panels(tree: &[ParamTreeItem], params: &[Param]) -> Vec<ParamTreeItem> {
    fn walk(items: &[ParamTreeItem], params: &mut std::slice::Iter<Param>) -> Vec<ParamTreeItem> {
        items
            .iter()
            .map(|item| match item {
                ParamTreeItem::Param(p) => {
                    ParamTreeItem::Param(params.next().cloned().unwrap_or_else(|| p.clone()))
                }
                ParamTreeItem::Panel(panel) => {
                    let mut panel = panel.clone();
                    panel.items = walk(&panel.items, params);
                    ParamTreeItem::Panel(panel)
                }
            })
            .collect()
    }
    walk(tree, &mut params.iter())
}

/// Whether a `with` or a `match` is written anywhere in the file: in the syntax tree as serde
/// writes it, a variant of an expression is a key of its own.
fn writes_sugar(file: &File) -> bool {
    fn holds(v: &serde_json::Value) -> bool {
        match v {
            serde_json::Value::Object(m) => m
                .iter()
                .any(|(k, x)| k == "With" || k == "Match" || holds(x)),
            serde_json::Value::Array(items) => items.iter().any(holds),
            _ => false,
        }
    }
    serde_json::to_value(file).map_or(true, |v| holds(&v))
}
