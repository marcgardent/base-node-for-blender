//! What a .bn file says of itself to Blender: the head the core reads (`base_node::header`), and
//! what the file offers when it is dropped on Blender.
//!
//! ```text
//! // @module mesh_maps
//! // @offer library, groups
//! ```
//!
//! `@target` names targets of targets/ (`blender@5.3 gltf`: a target, a version of it, a variant;
//! an alias such as `blender@latest` is the command line's, not a text's); `@written`, the core's,
//! the version of Blender the text was written with, whose defaults the values it leaves out are
//! (`@written blender@4.5`); `@offer`, `@example`, `@modifier` and `@mesh` tell the add-on
//! what it may do with the file (see [`OFFERS`]), and are checked against its graphs. The Python
//! package's `python/base_node_blender/header.py`, message for message.

use std::collections::{HashMap, HashSet};

use serde::Serialize;

use base_node::ast::{flatten, key, AssignValue, Expr, File, Graph, ReturnValue, Stmt};
use base_node::header::{read_head, unquote, unquoted, Directive};
use base_node::{parse, BnError, Diagnostic, ReadOptions, Written};

use crate::parts::children;
use crate::targets::promise_refusal;

/// What a dropped file may be used for, in the order a dialog lists them.
pub const OFFERS: [&str; 4] = ["library", "groups", "example", "modifier"];
/// The mesh `modifier` makes when no object takes the modifier.
pub const MESHES: [&str; 5] = ["cube", "plane", "sphere", "cylinder", "grid"];
const KNOWN: [&str; 4] = ["offer", "example", "modifier", "mesh"];
/// The name of Blender after `@written`: `// @written blender@4.5`.
pub const HOST: &str = "blender";

/// The directives of a file, checked against its graphs.
///
/// `offer` is what the file offers, as written or inferred; `example` and `modifier` the
/// graph each of these uses (none when not offered), `examples` and `modifiers` every graph
/// that could be used. `lines` keeps the line of each directive written.
#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub struct Header {
    pub module: Option<String>,
    pub version: Option<String>,
    /// The targets promised, none when not written.
    pub target: Vec<String>,
    /// What wrote the text and its version, as the core reads it.
    pub written: Option<Written>,
    pub edition: Option<String>,
    pub title: Option<String>,
    pub author: Option<String>,
    pub license: Option<String>,
    pub offer: Vec<String>,
    pub offer_written: bool,
    pub example: Option<String>,
    pub modifier: Option<String>,
    pub mesh: String,
    /// The version of Blender the text was written with (`@written blender@4.5`): what the values
    /// it leaves out are. None when not written, or another tool wrote the text: those of the
    /// Blender that builds it.
    pub blender: Option<String>,
    pub examples: Vec<String>,
    pub modifiers: Vec<String>,
    pub lines: HashMap<String, usize>,
}

impl Default for Header {
    fn default() -> Self {
        Self {
            module: None,
            version: None,
            target: Vec::new(),
            written: None,
            edition: None,
            title: None,
            author: None,
            license: None,
            offer: Vec::new(),
            offer_written: false,
            example: None,
            modifier: None,
            mesh: "cube".to_owned(),
            blender: None,
            examples: Vec::new(),
            modifiers: Vec::new(),
            lines: HashMap::new(),
        }
    }
}

/// The value of a tree setting the graph writes, as `geometry(is_modifier: true) graph`.
fn setting(g: &Graph, name: &str) -> Option<bool> {
    g.settings.iter().find_map(|a| match (&a.name, &a.value) {
        (Some(n), Expr::Bool(b)) if n == name => Some(b.value),
        _ => None,
    })
}

/// (examples, modifiers): the names of the graphs nobody calls that make their own geometry (a
/// Geometry output, no Geometry input), then of those that are modifiers (first input and first
/// output Geometry, as the Blender builder decides).
pub fn shapes(file: &File) -> (Vec<String>, Vec<String>) {
    let mut called = HashSet::new();
    for g in &file.graphs {
        calls_in(&g.body, &mut called);
    }
    let (mut examples, mut modifiers) = (Vec::new(), Vec::new());
    for g in &file.graphs {
        if g.kind != "geometry" || called.contains(&key(&g.name)) || !g.type_params.is_empty() {
            continue;
        }
        let ins: Vec<String> = flatten(&g.tree("INPUT"))
            .into_iter()
            .map(|p| p.type_name)
            .collect();
        let outs: Vec<String> = flatten(&g.tree("OUTPUT"))
            .into_iter()
            .map(|p| p.type_name)
            .collect();
        let modifier = setting(g, "is_modifier").unwrap_or_else(|| {
            ins.first().is_some_and(|t| t == "Geometry")
                && outs.first().is_some_and(|t| t == "Geometry")
        });
        if modifier {
            modifiers.push(g.name.clone());
        }
        if outs.iter().any(|t| t == "Geometry") && !ins.iter().any(|t| t == "Geometry") {
            examples.push(g.name.clone());
        }
    }
    (examples, modifiers)
}

fn calls_in(body: &[Stmt], out: &mut HashSet<String>) {
    for stmt in body {
        match stmt {
            Stmt::Assign(a) => match &a.value {
                AssignValue::Expr(e) => calls_of(e, out),
                AssignValue::BodyCall(z) => {
                    z.args.iter().for_each(|s| calls_of(&s.value, out));
                    calls_in(&z.body, out);
                }
                AssignValue::NamelessGraph(z) => calls_in(&z.body, out),
            },
            Stmt::Return(r) => match &r.value {
                ReturnValue::Expr(e) => calls_of(e, out),
                ReturnValue::Record(rec) => rec.fields.iter().for_each(|f| calls_of(&f.value, out)),
            },
            Stmt::Frame(f) => calls_in(&f.body, out),
        }
    }
}

fn calls_of(e: &Expr, out: &mut HashSet<String>) {
    if let Expr::Call(c) = e {
        out.insert(c.name.clone());
    }
    children(e).into_iter().for_each(|x| calls_of(x, out));
}

/// The checked header of a .bn source. Fails on a malformed directive, a choice offered that no
/// graph allows, a graph named that is not one of the file or not of its shape; a syntax error
/// is the parser's.
pub fn header(source: &str, filename: &str) -> Result<Header, BnError> {
    let file = parse(source, filename, ReadOptions::default())?;
    header_of(source, filename, &file)
}

/// The diagnostics a header collects, each in the file it reads.
struct Errors<'a> {
    filename: &'a str,
    diagnostics: Vec<Diagnostic>,
}

impl Errors<'_> {
    fn at(&mut self, name: &str, line: usize, col: usize, message: String) {
        self.diagnostics.push(Diagnostic {
            filename: self.filename.to_owned(),
            line,
            col,
            code: format!("@{name}"),
            message,
        });
    }

    /// Whether a directive of the file, written on `line`, is already in error.
    fn told(&self, line: Option<usize>) -> bool {
        self.diagnostics.iter().any(|x| Some(x.line) == line)
    }
}

/// The graph a directive (`@example`, `@modifier`) names: the last of the candidates when it is
/// not written, none (and a diagnostic) when what it names is no graph of the file or not a
/// candidate.
fn pick_graph(
    errors: &mut Errors,
    file: &File,
    directive: Option<&Directive>,
    kind: &str,
    candidates: &[String],
    shape: &str,
) -> Option<String> {
    let Some(d) = directive else {
        // The last graph is the file's main one.
        return candidates.last().cloned();
    };
    let Some(name) = unquote(&d.value) else {
        let message = format!(
            "@{kind} {}: a graph's name, quoted, or a bare identifier",
            d.value
        );
        errors.at(kind, d.line, d.col, message);
        return None;
    };
    let graph = if file.graphs.iter().any(|g| g.name == name) {
        Some(name.clone())
    } else {
        file.graphs
            .iter()
            .rev()
            .find(|g| key(&g.name) == key(&name))
            .map(|g| g.name.clone())
    };
    let Some(graph) = graph else {
        let message = format!("@{kind} '{name}': no graph of that name in this file");
        errors.at(kind, d.line, d.col, message);
        return None;
    };
    if !candidates.contains(&graph) {
        errors.at(kind, d.line, d.col, format!("@{kind} '{name}': {shape}"));
        return None;
    }
    Some(graph)
}

/// The mesh `@mesh` names, the default one when it is not written or not one of [`MESHES`].
fn read_mesh(errors: &mut Errors, directive: Option<&Directive>, default: String) -> String {
    let Some(d) = directive else {
        return default;
    };
    let mesh = unquoted(&d.value);
    if MESHES.contains(&mesh.as_str()) {
        return mesh;
    }
    let message = format!("@mesh '{}': one of {}", d.value, MESHES.join(", "));
    errors.at("mesh", d.line, d.col, message);
    default
}

/// The leading `major.minor` of `text`, as `4.5` of `4.5.17`.
fn leading_version(text: &str) -> Option<&str> {
    let major = text
        .find(|c: char| !c.is_ascii_digit())
        .unwrap_or(text.len());
    let rest = text[major..].strip_prefix('.')?;
    let minor = rest
        .find(|c: char| !c.is_ascii_digit())
        .unwrap_or(rest.len());
    (major > 0 && minor > 0).then(|| &text[..major + 1 + minor])
}

/// Why `value` is no version of Blender in `@written blender@<value>` (what follows
/// `@written 'blender@<value>': `), none when it is one: major and minor, as `4.5`.
pub fn blender_refusal(value: &str) -> Option<String> {
    match leading_version(value) {
        Some(v) if v.len() == value.len() => None,
        found => {
            let guess = found
                .map(str::to_owned)
                .or_else(crate::targets::latest_catalog)
                .unwrap_or_default();
            Some(format!(
                "the version of Blender that wrote the text, major and minor: '{HOST}@{guess}'"
            ))
        }
    }
}

/// The version of Blender `@written blender@<x.y>` says, none when it is not written, another tool
/// wrote the text, or it is not a version: an error at the version.
fn read_blender(
    errors: &mut Errors,
    written: Option<&Written>,
    directive: Option<&Directive>,
) -> Option<String> {
    let w = written.filter(|w| w.host == HOST)?;
    let d = directive?;
    match blender_refusal(&w.version) {
        None => Some(w.version.clone()),
        Some(why) => {
            let at = d.value.chars().position(|c| c == '@').unwrap_or(0) + 1;
            let message = format!("@written '{HOST}@{}': {why}", w.version);
            errors.at("written", d.line, d.col + at, message);
            None
        }
    }
}

/// What `@offer` lists, once each, a word that is not an offer in error.
fn offered_words<'d>(errors: &mut Errors, d: &'d Directive) -> Vec<&'d str> {
    let mut offered: Vec<&str> = Vec::new();
    let mut at = d.col;
    for part in d.value.split(',') {
        let word = part.trim();
        let lead = part.chars().count() - part.trim_start().chars().count();
        let where_ = at + lead;
        at += part.chars().count() + 1;
        if !OFFERS.contains(&word) {
            let message = format!("@offer '{word}': one of {}", OFFERS.join(", "));
            errors.at("offer", d.line, where_, message);
        } else if !offered.contains(&word) {
            offered.push(word);
        }
    }
    offered
}

/// Whether `word`, offered, has what it needs: false with the directive that would give it and
/// what is missing.
fn lacks(
    h: &Header,
    example: &Option<String>,
    modifier: &Option<String>,
    word: &str,
) -> Option<(&'static str, &'static str)> {
    match word {
        "library" if h.module.is_none() => {
            Some(("module", "there is no @module to install the file as"))
        }
        "example" if example.is_none() => Some((
            "example",
            "no geometry graph nobody calls makes its own geometry",
        )),
        "modifier" if modifier.is_none() => Some((
            "modifier",
            "no geometry graph nobody calls has Geometry as first input and output",
        )),
        _ => None,
    }
}

/// The offer a file writes: its words, each checked against the file's graphs.
fn written_offer(
    errors: &mut Errors,
    d: &Directive,
    h: &Header,
    example: &Option<String>,
    modifier: &Option<String>,
) -> Vec<String> {
    let offered = offered_words(errors, d);
    let mut missing = Vec::new();
    for word in &offered {
        if let Some((source, message)) = lacks(h, example, modifier, word) {
            // A directive already in error says why: once is enough.
            if !errors.told(h.lines.get(source).copied()) {
                missing.push(format!("@offer {word}: {message}"));
            }
        }
    }
    for message in missing {
        errors.at("offer", d.line, d.col, message);
    }
    OFFERS
        .iter()
        .filter(|o| offered.contains(o))
        .map(|o| o.to_string())
        .collect()
}

/// The offer of a file that writes none: what it can do.
fn inferred_offer(h: &Header, example: &Option<String>, modifier: &Option<String>) -> Vec<String> {
    [
        ("library", h.module.is_some()),
        ("groups", true),
        ("example", example.is_some()),
        ("modifier", modifier.is_some()),
    ]
    .iter()
    .filter(|(_, ok)| *ok)
    .map(|(o, _)| o.to_string())
    .collect()
}

/// The checked header of a source whose syntax tree `file` the caller has already.
pub fn header_of(source: &str, filename: &str, file: &File) -> Result<Header, BnError> {
    let options = ReadOptions {
        refuse: Some(&promise_refusal),
        extra: &KNOWN,
        ..Default::default()
    };
    let head = read_head(source, filename, options);
    let core = head.header.clone();
    let mut h = Header {
        module: core.module,
        version: core.version,
        target: core.target,
        written: core.written,
        edition: core.edition,
        title: core.title,
        author: core.author,
        license: core.license,
        lines: core.lines,
        ..Header::default()
    };
    let mut errors = Errors {
        filename,
        diagnostics: head.diagnostics.clone(),
    };
    h.blender = read_blender(&mut errors, h.written.as_ref(), head.get("written"));
    h.mesh = read_mesh(&mut errors, head.get("mesh"), h.mesh);
    (h.examples, h.modifiers) = shapes(file);
    let example = pick_graph(
        &mut errors,
        file,
        head.get("example"),
        "example",
        &h.examples,
        "not a geometry graph nobody calls that makes its own geometry (a Geometry output, no Geometry input)",
    );
    let modifier = pick_graph(
        &mut errors,
        file,
        head.get("modifier"),
        "modifier",
        &h.modifiers,
        "not a modifier: a geometry graph nobody calls whose first input and output are Geometry",
    );
    match head.get("offer") {
        Some(d) => {
            h.offer_written = true;
            h.offer = written_offer(&mut errors, d, &h, &example, &modifier);
        }
        None => h.offer = inferred_offer(&h, &example, &modifier),
    }
    h.example = example.filter(|_| h.offer.iter().any(|o| o == "example"));
    h.modifier = modifier.filter(|_| h.offer.iter().any(|o| o == "modifier"));
    if errors.diagnostics.is_empty() {
        Ok(h)
    } else {
        Err(BnError::from_diagnostics(errors.diagnostics))
    }
}
