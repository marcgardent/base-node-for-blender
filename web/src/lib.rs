//! A `.bn` or `.pybn` text for the browser, read-only: its highlighted code,
//! the same text in the other syntax, a node graph per graph of the text
//! (SVG), the backends it runs on, and what it offers as a `.bn` file dragged
//! on a host. Compiled to wasm for the `<bn-view>` Web Component
//! (`site/view/bn-view.js`).

mod backends;
mod code;
mod drop;
mod graph;
mod layout;
mod notes;
mod sugar;
mod svg;
mod syntax;

use backends::Backend;
use serde::Serialize;
use syntax::Syntax;
use wasm_bindgen::prelude::wasm_bindgen;

#[derive(Serialize, Debug)]
struct View {
    /// The syntax the text is written in.
    syntax: Syntax,
    /// The text, highlighted: a `<span class="line">` per line.
    code: String,
    /// The same text in the other syntax, its comments kept; none when it does not parse.
    twin: Option<String>,
    /// The text as `.bn`, to download, when it is `.pybn`.
    bn: Option<String>,
    /// Why the text does not parse; none when it does.
    error: Option<Problem>,
    graphs: Vec<GraphView>,
    backends: Vec<Backend>,
    /// The targets the text fits (`blender`, `blender gltf`…), translated ones last.
    targets: Vec<backends::Fit>,
    /// The text as a `.bn` file to drag on a host; none when it does not parse.
    drop: Option<drop::Drop>,
}

#[derive(Serialize, Debug)]
struct Problem {
    line: usize,
    col: usize,
    message: String,
}

impl Problem {
    fn of(d: &base_node::Diagnostic) -> Self {
        Self {
            line: d.line,
            col: d.col,
            message: d.message.clone(),
        }
    }
}

#[derive(Serialize, Debug)]
struct GraphView {
    name: String,
    kind: String,
    description: Option<String>,
    svg: String,
    nodes: usize,
    /// The line of its declaration in the text.
    line: usize,
}

fn view(source: &str) -> View {
    let syntax = Syntax::of(source);
    let code = code::highlight(source, syntax);
    match syntax.parse(source) {
        Ok(file) => {
            let backends = backends::backends(&file);
            let mut trees = graph::trees(&file);
            notes::attach(&mut trees, source, syntax);
            let twin = syntax.twin(source).ok();
            let bn = match syntax {
                Syntax::Bn => None,
                Syntax::Pybn => twin.clone(),
            };
            View {
                syntax,
                code,
                graphs: trees
                    .iter()
                    .zip(&file.graphs)
                    .map(|(t, g)| GraphView {
                        name: t.name.clone(),
                        kind: t.kind.clone(),
                        description: t.description.clone(),
                        svg: svg::svg(t),
                        nodes: t.nodes.len(),
                        line: g.line,
                    })
                    .collect(),
                drop: drop_of(bn.as_deref().unwrap_or(source), &backends),
                error: None,
                twin,
                bn,
                backends,
                targets: backends::targets(&file),
            }
        }
        Err(e) => View {
            syntax,
            code,
            twin: None,
            bn: None,
            error: Some(parse_problem(&e)),
            graphs: Vec::new(),
            backends: Vec::new(),
            targets: Vec::new(),
            drop: None,
        },
    }
}

/// The view of `source`, as JSON.
#[wasm_bindgen]
pub fn render(source: &str) -> String {
    serde_json::to_string(&view(source)).unwrap_or_else(|_| "{}".to_owned())
}

/// What `source` (`.bn` or `.pybn`) gives as a `.bn` file dragged on a host,
/// alone (no code, no graph), as JSON: `{"drop": …, "bn": …}` (`bn`, the
/// text as `.bn` when it is `.pybn`), or `{"error": …}` when it does not
/// parse.
#[wasm_bindgen]
pub fn file(source: &str) -> String {
    serde_json::to_string(&file_view(source)).unwrap_or_else(|_| "{}".to_owned())
}

#[derive(Serialize, Debug)]
struct FileView {
    error: Option<Problem>,
    drop: Option<drop::Drop>,
    /// The text as `.bn`, to download, when it is `.pybn`.
    bn: Option<String>,
}

fn file_view(source: &str) -> FileView {
    let syntax = Syntax::of(source);
    match syntax.parse(source) {
        Ok(file) => {
            let bn = match syntax {
                Syntax::Bn => None,
                Syntax::Pybn => syntax.twin(source).ok(),
            };
            FileView {
                error: None,
                drop: drop_of(bn.as_deref().unwrap_or(source), &backends::backends(&file)),
                bn,
            }
        }
        Err(e) => FileView {
            error: Some(parse_problem(&e)),
            drop: None,
            bn: None,
        },
    }
}

/// The `.bn` text as a file, offering what it offers only if the Blender add-on reads it; none
/// when it does not parse.
fn drop_of(bn: &str, backends: &[Backend]) -> Option<drop::Drop> {
    let file = base_node::parse(bn, "view.bn").ok()?;
    let blender = backends.iter().any(|b| b.runs_on("Blender"));
    Some(drop::drop(bn, &file, blender))
}

/// The first reason a text does not parse.
fn parse_problem(e: &base_node::BnError) -> Problem {
    e.diagnostics.first().map_or_else(
        || Problem {
            line: 0,
            col: 0,
            message: "cannot parse".to_owned(),
        },
        Problem::of,
    )
}

/// The version of base-node it reads.
#[wasm_bindgen]
pub fn version() -> String {
    base_node::VERSION.to_owned()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_example_and_stdlib_module_renders() {
        let root = concat!(env!("CARGO_MANIFEST_DIR"), "/..");
        let mut seen = 0;
        for dir in ["examples", "stdlib"] {
            let Ok(entries) = std::fs::read_dir(format!("{root}/{dir}")) else {
                continue;
            };
            for e in entries.flatten() {
                let p = e.path();
                if p.extension().is_some_and(|x| x == "bn") {
                    let src = std::fs::read_to_string(&p).unwrap();
                    let v = view(&src);
                    assert!(v.error.is_none(), "{}: {:?}", p.display(), v.error);
                    assert!(!v.graphs.is_empty(), "{}", p.display());
                    assert!(v.graphs.iter().all(|g| g.svg.starts_with("<svg")));
                    // Its twin in .pybn draws the same graphs, and downloads as .bn
                    let py = view(v.twin.as_deref().expect("a twin"));
                    assert_eq!(py.syntax, Syntax::Pybn, "{}", p.display());
                    assert!(py.error.is_none(), "{}: {:?}", p.display(), py.error);
                    assert_eq!(py.graphs.len(), v.graphs.len(), "{}", p.display());
                    for (a, b) in py.graphs.iter().zip(&v.graphs) {
                        assert_eq!((&a.name, a.nodes), (&b.name, b.nodes), "{}", p.display());
                    }
                    assert_eq!(
                        py.drop.map(|d| d.blender_reads()),
                        v.drop.map(|d| d.blender_reads()),
                        "{}",
                        p.display()
                    );
                    seen += 1;
                }
            }
        }
        assert!(seen > 3);
    }

    #[test]
    fn only_a_text_blender_reads_offers_it_anything() {
        let pixel = view("pixel graph g(x: Float) -> Float {\n  return x\n}\n");
        assert!(!pixel.drop.unwrap().blender_reads());
        let geometry = view("geometry graph g() -> Geometry {\n  return Grid()\n}\n");
        assert!(geometry.drop.unwrap().blender_reads());
    }

    #[test]
    fn a_file_alone_gives_its_head() {
        let src = std::fs::read_to_string("../examples/drop_example.bn").unwrap();
        let f = file_view(&src);
        assert!(f.error.is_none());
        assert!(f.drop.unwrap().blender_reads());
        assert!(file_view("geometry graph (").error.is_some());
    }

    #[test]
    fn a_pybn_text_reads_as_its_bn() {
        let py = "# @title Grid\n\n@geometry\ndef g() -> Geometry:\n    return Grid()\n";
        let v = view(py);
        assert_eq!(v.syntax, Syntax::Pybn);
        assert!(v.error.is_none(), "{:?}", v.error);
        assert_eq!(v.graphs.len(), 1);
        let bn = v.bn.as_deref().unwrap();
        assert!(bn.contains("geometry graph g() -> Geometry {"), "{bn}");
        assert_eq!(v.twin.as_deref(), Some(bn));
        assert!(v.drop.unwrap().blender_reads());
        assert!(file_view(py).drop.is_some());
        // The .pybn error, where it stands
        let e = view("@geometry\ndef g() -> Geometry:\n    for x in y:\n        pass\n");
        assert_eq!(e.error.as_ref().map(|e| e.line), Some(3));
        assert!(e.code.contains(r#"<span class="k">for</span>"#));
    }

    #[test]
    fn a_parse_error_keeps_the_code() {
        let v = view("geometry graph g( {\n");
        assert!(v.error.is_some());
        assert!(v.code.contains("geometry"));
    }
}
