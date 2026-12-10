"""Values of a tree as the text writes them: numbers as Blender stores them, names bare or quoted."""

import struct

from ..lang import ast
from ..lang.names import is_word
from ..blender.typecheck import stored


def same(a, b):
    """Bit for bit: a value is written unless it is the one compared with, and -0.0 is not 0.0. A
    NaN is a NaN, whatever its payload."""
    if isinstance(a, float) or isinstance(b, float):
        if not (isinstance(a, (int, float)) and isinstance(b, (int, float))):
            return False
        a, b = float(a), float(b)
        return struct.pack("<d", a) == struct.pack("<d", b) or a != a and b != b
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    if hasattr(a, "__len__") and not isinstance(a, str) and hasattr(b, "__len__") and not isinstance(b, str):
        return same(tuple(a), tuple(b))
    return a == b


def number(v):
    """A float as few digits as give Blender's float32 back: the shortest decimal that reads back as
    it, the one the checker compares a number with (`precision lost: …` warns of any other)."""
    return ast.Number(stored(float(v)), False, 0, 0)


def enum_literal(value, taken=()):
    """An enum value, or a menu's item, bare when the text reads it back as that name (not `true`,
    `inf`, `_`), else in quotes. In a setting, a name of the text (`taken`) holds a value, which the
    parser refuses there: `AlignEulerToVector["X"](…)` beside an input `X`."""
    return ast.String(value, 0, 0) if value in taken else bare_name(value)


def bare_name(value):
    """A name written bare where a value goes when the text reads it back as that name, else in
    quotes: a reserved word is no name, and `_` is no value there."""
    if is_word(value):
        return ast.Ref(value, 0, 0)
    return ast.String(value, 0, 0)


def option_literal(item, option, value):
    if isinstance(value, bool):
        return ast.Bool(value, 0, 0)
    if isinstance(value, (int, float)):
        return number(value) if isinstance(value, float) else ast.Number(value, True, 0, 0)
    if item.bl_rna.properties[option].type == "ENUM":
        return enum_literal(value)
    return ast.String(value, 0, 0)
