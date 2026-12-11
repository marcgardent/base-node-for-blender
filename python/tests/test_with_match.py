"""`with` and `match`: the core reads them, and no destination builds them yet. A check says so, and
building a tree refuses them."""

import pytest

from base_node_blender import BnError, check_target, compile_source, parse
from fake_schema import FakeSchema

GRAPH = "geometry graph g(geometry: Geometry, x: Float) -> Geometry {{\n  y = {value}\n  return geometry\n}}\n"
VALUES = {"with": "geometry with (a: x + 1.0)", "match": "match x { A: x + 1.0, _: 0.0 }"}


@pytest.mark.parametrize("word", VALUES)
def test_a_check_says_no_destination_builds_it(word):
    issues = check_target(parse(GRAPH.format(value=VALUES[word])), "blender")
    assert word in [i.name for i in issues]


@pytest.mark.parametrize("word", VALUES)
def test_building_a_tree_refuses_it(word):
    with pytest.raises(BnError) as err:
        compile_source(GRAPH.format(value=VALUES[word]), FakeSchema(), "t.bn")
    assert [d.message for d in err.value.diagnostics] == [f"'{word}' is not built in a Blender tree yet"]
