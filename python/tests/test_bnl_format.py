"""The .bnl format alone: its head, its lines, the points of a wire (no Blender)."""

from base_node_blender import bnl

CODE = "graph g(Geometry) -> Geometry {\n  return Geometry\n}\n"


def test_write_read_round_trip():
    lines = [bnl.Line("graph", "g", {"color_tag": bnl.Word("GEOMETRY")}),
             bnl.Line("node", "g::<input>", {"at": (-200.0, 0.0), "width": 140.0, "collapsed": True}),
             bnl.Line("wire", "g::<input>(Geometry) -> g::<reroute> -> g::<output>(Geometry)", {"muted": (1,)})]
    text = bnl.write(CODE, lines)
    f = bnl.read(text)
    assert f is not None and bnl.in_step(f, CODE)
    assert bnl.write(f.code, f.lines) == text


def test_hash_follows_the_code():
    f = bnl.read(bnl.write(CODE, []))
    assert not bnl.in_step(f, CODE.replace("return Geometry", "return Geometry |> SubdivisionSurface()"))


def test_unknown_head_and_bad_lines():
    assert bnl.read("// bnl 2 code sha256:00\n") is None
    f = bnl.read(bnl.write(CODE, []) + "node\nnonsense here\n")
    assert f is not None and f.lines == []


def test_points_keep_quoted_names_whole():
    place = '"WPG_1(p1)"::<input>(scale) -> "WPG_1(p1)"::<reroute>~8 -> "a -> b"::x/0("a (b)")'
    assert bnl.points(place) == [('"WPG_1(p1)"::<input>', "scale"), ('"WPG_1(p1)"::<reroute>~8', None),
                                 ('"a -> b"::x/0', '"a (b)"')]
