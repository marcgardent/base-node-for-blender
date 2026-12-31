"""Warnings of a valid text: what stops nothing, but its author should change."""

import dataclasses
import math
import struct

from ._core import Diagnostic, ast
from .schema import DEPRECATED, key

# The code of the warnings of this file: the text builds, and something in it should change
LINT = "blender.lint"


def deprecation(g):
    """What an ast.Graph says of its leaving, `kind(deprecated: "use curl2") graph curl(…)`: None when
    it stays, else what its author wrote of it, "" for `deprecated: true`."""
    for a in g.settings:
        if a.name == DEPRECATED:
            if isinstance(a.value, ast.String):
                return a.value.value
            return "" if isinstance(a.value, ast.Bool) and a.value.value else None
    return None


def _calls(node):
    """Every ast.Call under an AST node."""
    if isinstance(node, (list, tuple)):
        for item in node:
            yield from _calls(item)
    elif dataclasses.is_dataclass(node):
        if isinstance(node, ast.Call):
            yield node
        for f in dataclasses.fields(node):
            value = getattr(node, f.name)
            if isinstance(value, (list, tuple)) or dataclasses.is_dataclass(value):
                yield from _calls(value)


def deprecated_calls(graphs, callable_, filename="<text>"):
    """A warning at each call, in `graphs`, of a graph marked deprecated, with what its author says.

    `callable_` is {the name a call writes: ast.Graph}, the graphs of the text and those its uses
    bring. A graph that is deprecated itself calls the others without a word: it leaves with them.
    """
    marked = {k: deprecation(g) for k, g in callable_.items()}
    marked = {k: m for k, m in marked.items() if m is not None}
    if not marked:
        return []
    out = []
    for g in graphs:
        if deprecation(g) is not None:
            continue
        for c in _calls(g.body):
            if c.name in marked:
                said = f": {marked[c.name]}" if marked[c.name] else ""
                out.append(Diagnostic(filename, c.line, c.col, f"'{c.name}' is deprecated{said}", "warning", code=LINT))
    return sorted(out, key=lambda d: (d.line, d.col))


def deprecations(file, filename="<text>", find=None):
    """The warnings of a parsed text, for a reader with no schema to check it with: `deprecated_calls`
    of its graphs. `find(name)` gives the parsed module of a `use`, or None: by default the standard
    library's, as a check against a target finds it."""
    if find is None:
        from .targets import _module as find
    callable_ = {}
    for u in file.uses:
        module = find(u.name)
        if module is None:
            continue
        for g in module.graphs:
            k = key(g.name)
            if u.names is None or k in u.names:
                callable_[k] = g
            for prefix in {u.alias or u.name, u.name}:
                for written in member_names(k, g):
                    callable_[f"{prefix}::{written}"] = g
    callable_.update((key(g.name), g) for g in file.graphs)
    return deprecated_calls(file.graphs, callable_, filename)


def member_names(k, g):
    """The names a call after `module::` gives a module's graph by: its key, and its name as written
    (`c2::parallel_contour_2d` and `c2::"parallel contour 2d"`), the one the printer writes."""
    return dict.fromkeys((k, g.name))


def float32(v):
    """The nearest float32 of v, IEEE 754's: past the largest one by half a step and more, infinity."""
    try:
        return struct.unpack("f", struct.pack("f", v))[0]
    except OverflowError:
        return math.copysign(math.inf, v)


def stored(v):
    """The shortest decimal that reads back as the float32 of v: what a tree reads back to."""
    kept = float32(v)
    for digits in range(1, 10):
        written = float(f"{kept:.{digits}g}")
        if float32(written) == kept:
            return written
    return kept


def unreturned_warnings(file, filename="<text>"):
    """A warning at each graph of outputs with no return: its tree has no Group Output node, and the outputs
    give nothing."""
    def returns(body):
        return any(isinstance(s, ast.Return) or isinstance(s, ast.Frame) and returns(s.body) for s in body)

    return [Diagnostic(filename, g.line, g.col, f"no return in '{g.name}': its tree has no Group Output node, "
                                                "its outputs give nothing", "warning", code=LINT)
            for g in file.graphs if g.outputs and not returns(g.body)]


def precision_warnings(file, filename="<text>"):
    """A warning at each number written with a point or an exponent that Blender cannot keep as
    written: every such number lands in a 32-bit float (a Float socket or setting, a component of a
    vector, a color or a rotation, a default or a bound of a Float input). Blender's value is the
    one the tree holds and reads back: `16777217.0` is 16777216.0 there, `0.1` stays 0.1."""
    out = []

    def walk(o):
        if isinstance(o, (list, tuple)):
            for item in o:
                walk(item)
        elif isinstance(o, ast.Number):
            if not o.is_int and math.isfinite(o.value) and stored(o.value) != o.value:
                out.append(Diagnostic(filename, o.line, o.col,
                                      f"precision lost: {o.value!r} is stored as {stored(o.value)!r} "
                                      "(IEEE 754 single precision)", "warning", code=LINT))
        elif dataclasses.is_dataclass(o) and not isinstance(o, type):
            for f in dataclasses.fields(o):
                walk(getattr(o, f.name))

    walk(file.graphs)
    return sorted(out, key=lambda d: (d.line, d.col))
