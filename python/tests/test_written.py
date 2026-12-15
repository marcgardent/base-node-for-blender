"""`// @written blender@4.5`: a value a text leaves out is the default of the Blender that wrote it (written.py)."""

import json
from pathlib import Path

import pytest

from base_node_blender import BnError, compile_source, header
from base_node_blender.backend import BackendSchema
from base_node_blender.targets import blender
from base_node_blender.written import check_version, defaults, migrate, node_specs, pin, version_of, versions

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((ROOT / "conformance" / "blender-version.json").read_text(encoding="utf-8"))


def built(graphs, schema):
    """What the builder makes of checked graphs: each node, its settings but those a new node of
    `schema`'s Blender holds, and its values."""
    def props(kind, n):
        spec = node_specs(schema, kind).get(n.bl_idname)
        fresh = schema.defaults(kind, spec, {})[1] if spec is not None and n.group is None else {}
        return {k: v for k, v in n.props.items() if k not in fresh or fresh[k] != v}
    return [(g.name, [(n.bl_idname, props(g.kind, n), dict(n.values)) for n in g.nodes]) for g in graphs]


def errors_of(call):
    with pytest.raises(BnError) as err:
        call()
    return [str(d) for d in err.value.diagnostics]


@pytest.mark.parametrize("case", CASES["heads"], ids=lambda c: c["source"].split("\n")[0])
def test_heads_read_as_the_conformance_cases_say(case):
    if case.get("errors"):
        assert errors_of(lambda: header(case["source"], "t.bn")) == case["errors"]
    else:
        assert header(case["source"], "t.bn").blender == case["blender"]


@pytest.mark.parametrize("case", CASES["migrations"], ids=lambda c: c["name"])
def test_migrations_write_what_the_conformance_cases_say(case):
    def run():
        return migrate(case["source"], case["to"], "t.bn", case.get("from"))
    if "errors" in case:
        assert errors_of(run) == case["errors"]
    else:
        assert run() == case["expected"]


@pytest.mark.parametrize("case", [c for c in CASES["migrations"] if "expected" in c], ids=lambda c: c["name"])
def test_a_migrated_text_builds_what_its_version_meant(case):
    """The text as it was, built in Blender `to` with the defaults of its version, and the migrated
    text built there: the same nodes, settings and values."""
    schema = BackendSchema(case["to"])
    source = case["source"]
    if "from" in case:
        source = f"// @written blender@{case['from']}\n" + source
    graphs = compile_source(source, schema, "t.bn")
    pin(graphs, schema, case["to"])
    assert built(compile_source(case["expected"], schema, "t.bn"), schema) == built(graphs, schema)


def test_there_are_defaults_of_each_catalog():
    assert versions() == blender().versions
    for v in versions():
        assert defaults(v)["shader"]["Blackbody"]["inputs"]["temperature"] in (1500.0, 6500.0)


def test_a_text_of_blender_4_5_checks_as_it_did_there():
    """A Switch nothing types is a Geometry one in Blender 4.5, a Float one since 5.0: the checker reads
    the text of 4.5 with 4.5's settings, so it returns Geometry in Blender 5.3 too."""
    source = "geometry graph s(g: Geometry) -> Geometry {\n  return Switch(switch: true)\n}\n"
    schema = BackendSchema("5.3")
    assert errors_of(lambda: compile_source(source, schema, "t.bn")) == [
        "t.bn:2:10  output 'Geometry' expects Geometry, receives Float (Switch)"]
    graphs = compile_source("// @written blender@4.5\n" + source, schema, "t.bn")
    pin(graphs, schema, "5.3")
    switch = next(n for n in graphs[0].nodes if n.bl_idname == "GeometryNodeSwitch")
    assert switch.props == {"input_type": "GEOMETRY"}


def test_the_values_left_out_are_those_of_the_version_the_text_says():
    source = ("// @written blender@4.5\nshader graph glow(t: Float) -> (c: Color, x: Float) {\n"
              "  return (c: Blackbody(), x: Mix(b: t))\n}\n")
    schema = BackendSchema("5.3")
    graphs = compile_source(source, schema, "t.bn")
    assert graphs[0].blender == "4.5"
    pin(graphs, schema, "5.3")
    values = {n.bl_idname: n.values for n in graphs[0].nodes}
    assert values["ShaderNodeBlackbody"] == {"Temperature": 1500.0}
    assert values["ShaderNodeMix"] == {"Factor_Float": 0.5}


def test_a_text_built_in_its_own_version_or_saying_none_is_left_as_it_is():
    source = "shader graph glow() -> Color {\n  return Blackbody()\n}\n"
    for head, version in (("", "5.3"), ("// @written blender@5.3\n", "5.3"), ("// @written blender@4.5\n", "4.5")):
        schema = BackendSchema(version)
        graphs = compile_source(head + source, schema, "t.bn")
        before = built(graphs, schema)
        pin(graphs, schema, version)
        assert built(graphs, schema) == before


def test_a_module_keeps_the_version_of_its_own_text():
    module = "// @written blender@4.5\n// @module warm\nshader graph warm() -> Color {\n  return Blackbody()\n}\n"
    text = "// @written blender@5.3\nuse warm\nshader graph glow() -> (a: Color, b: Color) {\n  return (a: warm(), b: Blackbody())\n}\n"
    schema = BackendSchema("5.3")
    graphs = compile_source(text, schema, "t.bn", lambda name, _source: (module, "warm.bn"))
    pin(graphs, schema, "5.3")
    by_name = {g.name: g for g in graphs}
    assert (by_name["warm"].blender, by_name["glow"].blender) == ("4.5", "5.3")
    temperatures = {g.name: [n.values for n in g.nodes if n.bl_idname == "ShaderNodeBlackbody"] for g in graphs}
    assert temperatures == {"warm": [{"Temperature": 1500.0}], "glow": [{}]}


def test_a_version_there_are_no_defaults_of_builds_only_in_that_blender():
    source = "// @written blender@5.0\nshader graph glow() -> Color {\n  return Blackbody()\n}\n"
    check_version(source, "t.bn", "5.0")
    assert errors_of(lambda: check_version(source, "t.bn", "5.3")) == [
        "t.bn:1:13  @written blender@5.0: no catalog of Blender 5.0's defaults in this version of Base Node "
        "(catalogs: 4.5, 5.2, 5.3)"]


def test_a_text_another_tool_wrote_has_the_defaults_of_the_blender_that_builds_it():
    source = "// @written blade@0.105.0\nshader graph glow() -> Color {\n  return Blackbody()\n}\n"
    assert version_of(source, "t.bn") is None
    graphs = compile_source(source, BackendSchema("5.3"), "t.bn")
    assert graphs[0].blender is None


def test_a_directive_that_is_no_version_stops_the_build():
    source = "// @written blender@4.5.17\nshader graph glow() -> Color {\n  return Blackbody()\n}\n"
    assert errors_of(lambda: version_of(source, "t.bn")) == [
        "t.bn:1:21  @written 'blender@4.5.17': the version of Blender that wrote the text, major and minor: "
        "'blender@4.5'"]
    assert errors_of(lambda: compile_source(source, BackendSchema("5.3"), "t.bn")) == errors_of(
        lambda: version_of(source, "t.bn"))
