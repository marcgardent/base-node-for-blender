"""The layout of a .bnl carried over to an edited .bn: the nodes matched as a diff does (no Blender)."""

from base_node_blender import bnl
from base_node_blender.bnl_carry import carry

OLD = '''geometry graph ripples(mesh: Geometry, height: Float = 0.4) -> Geometry {
  t = SceneTime().seconds
  h = Math[SINE](Position().x * 6.0 - t) * height
  return mesh |> SetPosition(offset: CombineXYZ(0.0, 0.0, h))
}
'''

LINES = [
    bnl.Line("graph", "ripples", {"color_tag": bnl.Word("GEOMETRY")}),
    bnl.Line("node", "ripples::<input>", {"at": (-600, 0)}),
    bnl.Line("node", "ripples::t", {"at": (-500, 100)}),
    bnl.Line("node", "ripples::h", {"at": (100, 50)}),
    bnl.Line("node", "ripples::h/0", {"at": (0, 50)}),
    bnl.Line("node", "ripples::h/0/0/0/0", {"at": (-400, 0)}),
    bnl.Line("node", "ripples::h/0/0/0/0.x", {"at": (-300, 0)}),
    bnl.Line("node", "ripples::return", {"at": (400, 0)}),
    bnl.Line("node", "ripples::return/offset", {"at": (250, 0)}),
    bnl.Line("frame", 'ripples::"Waves"', {"at": (-700, 300)}),
    bnl.Line("wire", "ripples::h(Value) -> ripples::<reroute> -> ripples::return/offset(Z)", {}),
]


def places(lines):
    return {line.place: line.attrs.get("at") for line in lines}


def test_same_code_keeps_every_line():
    assert [str(line) for line in carry(OLD, OLD, LINES)] == [str(line) for line in LINES]


def test_a_renamed_statement_keeps_its_lines():
    new = OLD.replace("h = ", "wave = ").replace(", h)", ", wave)")
    moved = places(carry(OLD, new, LINES))
    assert moved["ripples::wave"] == (100, 50)
    assert moved["ripples::wave/0"] == (0, 50)
    assert "ripples::h" not in moved
    wire = [line.place for line in carry(OLD, new, LINES) if line.kind == "wire"]
    assert wire == ["ripples::wave(Value) -> ripples::<reroute> -> ripples::return/offset(Z)"]


def test_a_statement_inlined_and_split_follows_its_node():
    joined = OLD.replace("  t = SceneTime().seconds\n", "").replace(" - t)", " - SceneTime().seconds)")
    moved = places(carry(OLD, joined, LINES))
    assert moved["ripples::h/0/0/1"] == (-500, 100)
    split = OLD.replace("  h = Math", "  s = Position().x * 6.0 - t\n  h = Math").replace(
        "Math[SINE](Position().x * 6.0 - t)", "Math[SINE](s)")
    moved = places(carry(OLD, split, LINES))
    assert moved["ripples::s/0/0"] == (-400, 0)
    assert moved["ripples::s/0/0.x"] == (-300, 0)
    assert moved["ripples::h/0"] == (0, 50)


def test_a_changed_value_keeps_the_node():
    moved = places(carry(OLD, OLD.replace("6.0", "8.0").replace("0.4", "1.0"), LINES))
    assert moved["ripples::h/0"] == (0, 50)
    assert moved["ripples::h/0/0/0/0"] == (-400, 0)


def test_a_node_moved_to_another_argument():
    new = OLD.replace("CombineXYZ(0.0, 0.0, h)", "CombineXYZ(h, 0.0, 0.0)")
    moved = places(carry(OLD, new, LINES))
    assert moved["ripples::return/offset"] == (250, 0)
    assert moved["ripples::h"] == (100, 50)


def test_a_node_gone_takes_its_lines_and_a_new_one_gets_none():
    new = OLD.replace("Math[SINE](Position().x * 6.0 - t)", "Math[COSINE](Index() - t)")
    out = carry(OLD, new, LINES)
    moved = places(out)
    assert "ripples::h/0/0/0/0" not in moved and "ripples::h/0/0/0/0.x" not in moved
    assert not any("Index" in line.place for line in out)
    assert moved["ripples::h/0"] == (0, 50)  # a Math still, at the same place: its setting changed


def test_the_lines_without_a_node_of_the_code_stay():
    moved = places(carry(OLD, OLD.replace("h = ", "wave = ").replace(", h)", ", wave)"), LINES))
    assert moved["ripples::<input>"] == (-600, 0)
    assert 'ripples::"Waves"' in moved
    assert "ripples" in moved


def test_a_renamed_graph_takes_its_lines():
    new = OLD.replace("graph ripples(", "graph waves(")
    moved = places(carry(OLD, new, LINES))
    assert moved["waves::h"] == (100, 50)
    assert moved["waves::<input>"] == (-600, 0)
    assert 'waves::"Waves"' in moved and "waves" in moved


def test_a_code_that_does_not_parse_keeps_the_lines():
    assert carry(OLD, "geometry graph {", LINES) == LINES


# The corpus: every graph of every tree kind, its code carried over to itself and to itself renamed

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from base_node_blender._core import parse  # noqa: E402
from base_node_blender.bnl_carry import _head  # noqa: E402

CORPUS = sorted((Path(__file__).resolve().parents[2] / "corpus").rglob("*.bn"))


def node_lines(code):
    """A node line for every node the code writes, its rank as its place on the canvas."""
    out = []
    for g in parse(code).graphs:
        for address, e in bnl.owners(g).items():
            if _head(e) is not None:
                out.append(bnl.Line("node", address, {"at": (len(out), 0)}))
    return out


@pytest.mark.parametrize("path", CORPUS, ids=lambda p: str(p.relative_to(p.parents[2])))
def test_corpus_carries_over_to_itself(path):
    code = path.read_text(encoding="utf-8")
    try:
        lines = node_lines(code)
    except Exception:
        pytest.skip("not a text of the core's grammar")
    assert places(carry(code, code, lines)) == places(lines)
