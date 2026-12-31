"""Each error of this library has a code (core/spec/reference.md, "Errors"): a program tells one kind from
another by it, never by the message."""

import pytest

from base_node_blender import BnError, compile_source
from base_node_blender.header import header
from fake_schema import FakeSchema

GRAPH = "geometry graph g(x: Float) -> Float {\n  return x\n}\n"
CASES = [
    ("geometry graph g() -> Float {\n  return nope\n}\n", "blender.check"),
    ("record R(a: Float)\nrecord R(a: Float)\n" + GRAPH, "blender.check"),
    ("geometry graph g(x: Float) -> Float {\n  return math_add(x, 1.0)\n}\n", "blender.check"),
]


def codes(call):
    with pytest.raises(BnError) as err:
        call()
    return {d.code for d in err.value.diagnostics}


@pytest.mark.parametrize("source, code", CASES)
def test_an_error_of_the_checker(source, code):
    assert codes(lambda: compile_source(source, FakeSchema())) == {code}


@pytest.mark.parametrize("directive, code", [("// @mesh torus", "@mesh"), ("// @offer nothing", "@offer"),
                                             ("// @example g", "@example"), ("// @written blender@4", "@written")])
def test_an_error_of_a_directive(directive, code):
    assert codes(lambda: header(f"{directive}\n\n{GRAPH}")) == {code}
