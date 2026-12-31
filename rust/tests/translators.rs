//! Translators and bridges: a target of another destination, added to this library's, that a text
//! of `blender` reaches through its translator and its bridge (spec/targets.md, A target of another
//! destination). The target is a fixture of the tests, conformance/targets/pixels.json, not
//! shipped. The same cases as python/tests/test_translators.py.

use base_node::{ReadOptions, Syntax};
use std::fs;
use std::sync::Once;

use base_node::{format_source, parse, File};
use base_node_blender::targets::{infer, is_bridge, translate};
use base_node_blender::Issue;

const FILES: &[(&str, &str)] = &[(
    "pixels",
    include_str!("../../conformance/targets/pixels.json"),
)];
const BRIDGES: &[(&str, &str)] = &[(
    "pixels/interop.bn",
    include_str!("../../conformance/targets/pixels/interop.bn"),
)];

/// The target `pixels` known to this library, before any check: this file is a test binary of its own.
fn setup() {
    static ADDED: Once = Once::new();
    ADDED.call_once(|| base_node_blender::targets::add_targets(FILES, BRIDGES).unwrap());
}

/// The Issues of the text outside a target.
fn check_target(f: &File, target: &str) -> Vec<Issue> {
    setup();
    base_node_blender::check_target(f, target).unwrap()
}

#[test]
fn an_added_target_is_a_target_of_its_own() {
    setup();
    assert!(base_node_blender::target_names().contains(&"pixels"));
    for name in ["pixels@1.0", "pixels gltf"] {
        assert!(base_node_blender::load_target(name).is_err(), "{name}");
    }
    // A name there is already is refused, and so is any target once they are read
    assert!(base_node_blender::targets::add_targets(FILES, BRIDGES).is_err());
}

#[test]
fn what_inference_holds() {
    setup();
    let inf = infer(&parse(COMPOSITE, "c.bn", ReadOptions::default()).unwrap());
    let fits: Vec<(&str, Option<&str>)> = inf
        .fits
        .iter()
        .map(|(t, v)| (t.as_str(), v.as_deref()))
        .collect();
    assert_eq!(fits, [("blender", None), ("pixels", Some("blender"))]);
    assert_eq!(
        inf.lines(),
        ["Compatible: blender, pixels (translated from blender)"]
    );
}

#[test]
fn the_head_promises_an_added_target() {
    setup();
    let src = "// @target \"blender@5.3  gltf\", pixels\n\ngeometry graph g() -> Float {\n  return 1.0\n}\n";
    let h = base_node_blender::header(src, "f.bn").unwrap();
    assert_eq!(h.target, ["blender@5.3 gltf", "pixels"]);
}

const PAINT: &str = "compositor graph paint(image: Color) -> Color {
  soft = Kuwahara(image, size: 8.0)
  return Mix(factor: 0.5, a: image, b: Kuwahara(soft))
}
";

const PAINTED: &str = "use interop

pixel graph paint(image: Color) -> Color {
  soft = interop::kuwahara(image, size: 8.0)
  return Mix(factor: 0.5, a: image, b: interop::kuwahara(soft))
}
";

#[test]
fn a_bridge_carries_a_node_the_target_has_not() {
    setup();
    let f = parse(PAINT, "p.bn", ReadOptions::default()).unwrap();
    assert_eq!(
        infer(&f).fits.get("pixels"),
        Some(&Some("blender".to_owned()))
    );
    let text = base_node::format_file(
        &translate(&f, "blender", "pixels").unwrap(),
        base_node::Syntax::Bn,
    )
    .unwrap();
    // The call is the bridge's, the text uses its module once
    assert_eq!(text, PAINTED);
    let out = parse(&text, "p.bn", ReadOptions::default()).unwrap();
    assert!(check_target(&out, "pixels").is_empty());
    let fits: Vec<(String, Option<String>)> = infer(&out).fits.into_iter().collect();
    assert_eq!(fits, [("pixels".to_owned(), None)]);
}

#[test]
fn the_bridge_module_fits_its_target() {
    setup();
    let src = fs::read_to_string("../conformance/targets/pixels/interop.bn").unwrap();
    assert_eq!(
        base_node_blender::load_target("pixels").unwrap().bridges,
        ["pixels/interop.bn"]
    );
    assert!(check_target(
        &parse(&src, "interop.bn", ReadOptions::default()).unwrap(),
        "pixels"
    )
    .is_empty());
}

const COMPOSITE: &str = "compositor graph soften(image: Color, size: Float = 4.0) -> Color {
  blurred = Blur(image, size: size)
  return Mix(factor: 0.5, a: image, b: blurred)
}
";

#[test]
fn a_compositor_text_reaches_the_target_through_its_translator() {
    setup();
    let f = parse(COMPOSITE, "c.bn", ReadOptions::default()).unwrap();
    let inf = infer(&f);
    assert_eq!(inf.fits.get("blender"), Some(&None));
    assert_eq!(inf.fits.get("pixels"), Some(&Some("blender".to_owned())));
    let out = translate(&f, "blender", "pixels").unwrap();
    assert_eq!(out.graphs[0].kind, "pixel");
    assert!(format_source(
        &base_node::format_file(&out, base_node::Syntax::Bn).unwrap(),
        "out.bn",
        ReadOptions::default(),
        Syntax::Bn
    )
    .unwrap()
    .contains("pixel graph soften"));
    assert_eq!(f.graphs[0].kind, "compositor");
    let lines = inf.lines();
    assert!(lines[0].starts_with("Compatible: blender"), "{lines:?}");
    assert!(
        lines[0].contains("pixels (translated from blender)"),
        "{lines:?}"
    );
    assert!(
        !lines.iter().any(|l| l.starts_with("Outside blender ")),
        "{lines:?}"
    );

    let pixelate = parse(
        &COMPOSITE.replace("Blur(image, size: size)", "Pixelate(image)"),
        "k.bn",
        ReadOptions::default(),
    )
    .unwrap();
    assert!(infer(&pixelate).outside.contains_key("pixels"));
    let err = translate(&pixelate, "blender", "pixels").unwrap_err();
    assert!(err.contains("Pixelate"), "{err}");

    let curves = parse(
        "compositor graph g(image: Color) -> Color {\n  return RGBCurves(image)\n}\n",
        "r.bn",
        ReadOptions::default(),
    )
    .unwrap();
    let out = translate(&curves, "blender", "pixels").unwrap();
    let base_node::ast::Stmt::Return(r) = &out.graphs[0].body[0] else {
        panic!()
    };
    let base_node::ast::ReturnValue::Expr(base_node::ast::Expr::Call(c)) = &r.value else {
        panic!()
    };
    assert_eq!(c.name, "Curves");
}

#[test]
fn a_translator_renames_inputs_and_settings() {
    setup();
    let ramp = "Ramp((0.0, (0.0, 0.0, 0.0, 1.0)), (1.0, (1.0, 1.0, 1.0, 1.0)))";
    // A Mix every promised version has: Blender 4.5's (fac, Image, Image_001), Blender 5's (factor, a, b)
    let f = parse(
        &format!("compositor graph g(image: Color) -> Color {{\n  blurred = Blur(image, size: 4.0)\n  mixed = Mix[MULTIPLY](1.0, image, blurred)\n  return ColorRamp[color_ramp: {ramp}](mixed)\n}}\n"),
        "m.bn",
        ReadOptions::default(),
    )
    .unwrap();
    let out = translate(&f, "blender", "pixels").unwrap();
    let text = base_node::format_file(&out, base_node::Syntax::Bn).unwrap();
    assert!(text.contains("Blur(image, radius: 4.0)"), "{text}");
    // A setting by position stays as it is written, one by name takes its new name
    assert!(
        text.contains("Mix[MULTIPLY](1.0, image, blurred)"),
        "{text}"
    );
    assert!(
        text.contains(&format!("ColorRamp[ramp: {ramp}](mixed)")),
        "{text}"
    );
    // The Mix of Blender 5 (MixLegacy, color1 and color2) is not Blender 4.5's: outside `blender`,
    // it reaches no translator of `blender`
    let legacy = parse(
        "compositor graph g(image: Color) -> Color {\n  blurred = Blur(image, size: 4.0)\n  return MixLegacy[MULTIPLY](color1: image, color2: blurred)\n}\n",
        "m.bn",
        ReadOptions::default(),
    )
    .unwrap();
    assert_eq!(
        translate(&legacy, "blender", "pixels").unwrap_err(),
        "Graph 'g': node 'MixLegacy' outside target 'blender@4.5-lts' (line 3)"
    );
}

#[test]
fn the_translator_reaches_nodes_of_the_target() {
    setup();
    let pixels = base_node_blender::targets::load_target("pixels").unwrap();
    for rename in pixels.translators["blender"].nodes.values() {
        let node = rename.node();
        let reached = if node.contains("::") {
            is_bridge(pixels, node)
        } else {
            pixels.nodes.iter().any(|n| n == node)
        };
        assert!(reached, "{node}");
    }
}
