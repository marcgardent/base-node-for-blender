"""Records, enums, `with` and `match` (language 1.2) built in a Blender tree: a record is a Bundle, an
enum an Int, an enum with fields a Bundle holding its case, a table a geometry's points (records.lower)."""

import sys
from pathlib import Path

import pytest

from base_node_blender import BnError, check_targets, compile_source, parse
from base_node_blender.records import lower

ROOT = Path(__file__).resolve().parents[2]
CORE = ROOT / "core"
TICK = CORE / "conformance" / "tick.bn"
sys.path.insert(0, str(ROOT / "tools"))

import records_cases  # noqa: E402

TYPES = """record Player(position: Vector, lives: Int = 3, speed: Float = 4.0)
enum Mode(Idle, Walk, Dash, Dead)
enum Command(Spawn(object: String, at: Vector), Sound(name: String), Quit)
"""


def build(source, schema, load=None):
    return {g.name: g for g in compile_source(source, schema, "t.bn", load)}


def errors(source, schema, load=None):
    with pytest.raises(BnError) as err:
        compile_source(source, schema, "t.bn", load)
    return [d.message for d in err.value.diagnostics]


def nodes(g, bl_idname):
    return [n for n in g.nodes if n.bl_idname == bl_idname]


def test_a_record_is_a_bundle_its_fields_read_through_one_separate_bundle(schema):
    g = build(TYPES + """geometry graph hurt(player: Player) -> (player: Player, speed: Float) {
  return (player: player with (lives: player.lives - 1), speed: player.speed * 2.0)
}
""", schema)["hurt"]
    assert g.inputs == [("player", "Bundle")] and g.outputs == [("player", "Bundle"), ("speed", "Float")]
    (sep,) = nodes(g, "NodeSeparateBundle")
    assert sep.name == "player fields"
    assert sep.out_items == [("position", "Vector"), ("lives", "Int"), ("speed", "Float")]
    (store,) = nodes(g, "NodeStoreBundleItem")
    assert store.props == {"socket_type": "INT"} and store.values == {"Path": "lives"}
    assert dict(store.links)["Bundle"].node == "group_input"


def test_with_changes_each_field_in_turn(schema):
    g = build(TYPES + """geometry graph g(player: Player) -> Player {
  return player with (lives: 1, speed: 2.0)
}
""", schema)["g"]
    first, second = nodes(g, "NodeStoreBundleItem")
    assert (first.values, second.values) == ({"Path": "lives", "Item": 1}, {"Path": "speed", "Item": 2.0})
    assert dict(second.links)["Bundle"].node == first.id


def test_a_record_built_takes_every_field_the_defaults_and_zero_for_the_others(schema):
    g = build(TYPES + """geometry graph g(geometry: Geometry) -> Player {
  return Player(lives: 5)
}
""", schema)["g"]
    (combine,) = nodes(g, "NodeCombineBundle")
    assert combine.items == [("position", "Vector"), ("lives", "Int"), ("speed", "Float")]
    assert combine.values == {"#1": 5, "#2": 4.0}


def test_an_enum_is_an_int_its_cases_their_index(schema):
    g = build(TYPES + """geometry graph g(mode: Mode = Mode.Walk) -> Bool {
  return mode == Mode.Dead
}
""", schema)["g"]
    assert g.inputs == [("mode", "Int")]
    assert g.defaults == {"mode": {"value": 1, "min": 0, "max": 3}}
    assert g.options[("INPUT", "mode")] == {"description": "Mode: 0 Idle, 1 Walk, 2 Dash, 3 Dead"}
    (cmp,) = nodes(g, "FunctionNodeCompare")
    assert cmp.values == {"B": 3}


def test_match_is_an_index_switch_in_the_order_of_the_cases(schema):
    g = build(TYPES + """geometry graph g(mode: Mode, x: Float) -> Float {
  return match mode { Dash: 8.0, Walk: x, _: 0.0 }
}
""", schema)["g"]
    (switch,) = nodes(g, "GeometryNodeIndexSwitch")
    assert switch.values == {"0": 0.0, "2": 8.0, "3": 0.0}
    assert dict(switch.links)["1"].output == "x"


def test_an_enum_with_fields_is_a_bundle_of_its_case_and_match_reads_them(schema):
    g = build(TYPES + """geometry graph g(c: Command) -> Float {
  return match c { Spawn(at): at.x, Sound(name): 1.0, Quit: 2.0 }
}

geometry graph spawn(geometry: Geometry) -> Command {
  return Command::Spawn(object: "Bullet", at: (1.0, 2.0, 3.0))
}

geometry graph quit(geometry: Geometry) -> Command {
  return Command.Quit
}
""", schema)
    (case, at) = nodes(g["g"], "NodeSeparateBundle")
    assert case.out_items == [("case", "Int")] and at.out_items == [("at", "Vector")]
    (spawn,) = nodes(g["spawn"], "NodeCombineBundle")
    assert spawn.items == [("case", "Int"), ("object", "String"), ("at", "Vector")]
    assert spawn.values == {"#0": 0, "#1": "Bullet", "#2": (1.0, 2.0, 3.0)}
    (quit_,) = nodes(g["quit"], "NodeCombineBundle")
    assert quit_.items == [("case", "Int")] and quit_.values == {"#0": 2}


def test_a_table_reads_and_writes_its_columns_as_named_attributes(schema):
    g = build("""record Enemy(position: Vector, hp: Int = 3)
geometry graph hurt(enemies: Geometry(record: Enemy)) -> (enemies: Geometry(record: Enemy)) {
  return (enemies: enemies with (hp: enemies.hp - 1))
}
""", schema)["hurt"]
    assert g.inputs == [("enemies", "Geometry")] and g.outputs == [("enemies", "Geometry")]
    (read,) = nodes(g, "GeometryNodeInputNamedAttribute")
    assert read.props == {"data_type": "INT"} and read.values == {"Name": "hp"}
    (store,) = nodes(g, "GeometryNodeStoreNamedAttribute")
    assert store.props == {"data_type": "INT"} and store.values["Name"] == "hp"


def test_a_record_state_of_a_simulation(schema):
    g = build(TYPES + """geometry graph g(geometry: Geometry) -> Float {
  s = repeat(3, p: Player = Player(lives: 9)) -> {
    return (p: p with (lives: p.lives - 1))
  }
  return s.p.speed
}
""", schema)["g"]
    zin = next(n for n in g.nodes if n.bl_idname == "GeometryNodeRepeatInput")
    assert zin.items == [("p", "Bundle")]
    assert [n.name for n in nodes(g, "NodeSeparateBundle")][0] == "p fields"


def test_a_module_brings_its_types_and_builds_its_record_defaults(schema):
    module = """record Box(min: Vector, max: Vector = (1.0, 1.0, 1.0))
geometry graph size(box: Box = Box(min: (0.0, 0.0, 0.0))) -> Vector {
  return box.max - box.min
}

geometry graph grow(box: Box) -> (box: Box, size: Vector) {
  return (box: box with (max: box.max * 2.0), size: size(box))
}
"""

    def load(name, source):
        return module, "shapes.bn"

    g = build("""use shapes
geometry graph g(geometry: Geometry) -> Vector {
  b = shapes::grow(Box(min: (0.0, 0.0, 0.0))).box
  return shapes::size() + b.max
}
""", schema, load)["g"]
    calls = [n for n in g.nodes if n.group]
    assert [n.group for n in calls] == ["grow", "size"]
    # The default of size's box, built by the call that leaves it out
    built = nodes(g, "NodeCombineBundle")
    assert len(built) == 2 and dict(calls[1].links)["box"].node == built[1].id


@pytest.mark.parametrize("body,message", [
    ("  return p.life", "Player has no field 'life'; fields: position, lives, speed"),
    ("  return Player(life: 2).lives", "Player has no field 'life'; fields: position, lives, speed"),
    ("  return x with (a: 1)", "with changes the fields of a record or the columns of a table: 'x' is neither"),
    ("  return match x { A: 1.0 }", "match chooses by the case of an enum: 'x' is not one"),
    ("  return match m { Walk: 1.0 }", "match does not handle Idle, Dash, Dead of Mode: handle them or write _"),
    ("  return match m { Run: 1.0, _: 0.0 }", "Mode has no case 'Run'; cases: Idle, Walk, Dash, Dead"),
    ("  return Mode.Run", "Mode has no case 'Run'; cases: Idle, Walk, Dash, Dead"),
    ("  return match c { Spawn(where): 1.0, _: 0.0 }", "case 'Spawn' has no field 'where'; fields: object, at"),
    ("  return (p with (lives: Mode.Dead)).speed", None),
])
def test_what_is_refused(schema, body, message):
    src = TYPES + f"geometry graph g(p: Player, m: Mode, c: Command, x: Float) -> Float {{\n{body}\n}}\n"
    if message is None:
        build(src, schema)
    else:
        assert message in errors(src, schema)


def test_a_record_where_another_is_expected(schema):
    src = TYPES + """record Enemy(hp: Int = 3)
geometry graph g(p: Player) -> Player {
  return Enemy()
}
"""
    assert errors(src, schema) == ["expects Player, receives Enemy"]


def test_types_declared_twice_or_named_like_a_blender_type(schema):
    assert "type 'Mode' declared twice" in errors(TYPES + "enum Mode(A)\n", schema)
    assert "'Float' is a type of Blender: name the record otherwise" in errors("record Float(a: Int)\n", schema)


def test_tick_fits_blender_with_bundles():
    file = parse(TICK.read_text(encoding="utf-8"), TICK.name)
    for target in ("blender@5.2-lts", "blender@5.3"):
        assert check_targets(file, [target]) == [], target
    assert {i.name for i in check_targets(file, ["blender@4.5-lts"])} >= {"StoreBundleItem"}


def test_lowering_twice_changes_nothing():
    once = lower(parse(TICK.read_text(encoding="utf-8")))
    assert lower(once) is once


def test_a_text_without_records_is_left_as_it_is():
    file = parse("geometry graph g(geometry: Geometry) -> Geometry {\n  return geometry\n}\n")
    assert lower(file) is file


def test_the_cases_the_rust_library_lowers_the_same_are_up_to_date():
    # conformance/records/: the lowered texts, errors and issues rust/tests/records.rs checks
    records_cases.main(check=True)
