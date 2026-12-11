"""The .bnl file: the whole graph, its code and what its canvas shows, beside its .bn.

    // bnl 1 code sha256:<hex>
    <the code, canonical .bn>
    // layout
    node ripples::h at (360, 160) width 180
    frame ripples::"Waves" at (-400, 300) size (900, 500)
    wire ripples::h(Value) -> ripples::<reroute> -> ripples::return/0(Offset)
    graph ripples color_tag GEOMETRY

The code is the truth of the graph, the layout the truth of the canvas: the layout holds only what
no evaluation reads. Each layout line stands alone (a merge by lines keeps it whole) and names what
it places by an address taken from the syntax tree of the code (`addresses`), never from the
characters of a text: a .bn and a .bny of one graph have one .bnl.

This module is the format: reading and writing the file and its lines, the addresses, the hash. It
knows no destination: which attributes a line carries, and what they mean, is the host's (the
add-on's host/canvas.py for Blender). The format is specified in spec/bnl.md of base-node-language.
"""

from __future__ import annotations

import hashlib
import re
import struct
from dataclasses import dataclass, field

from ._core import ast, format_source, is_bare, printer, string_literal

VERSION = 1
EXTENSION = ".bnl"
HEAD = "// bnl"
LAYOUT = "// layout"

# The names of what a graph has but its text does not write: the Group Input nodes (one per copy),
# the Group Output, a zone's input node, the reroutes. Between angle brackets: no statement has such
# a name.
INPUT = "<input>"
OUTPUT = "<output>"
REROUTE = "<reroute>"


# The file


@dataclass
class File:
    code: str        # the graph's code, canonical .bn
    hash: str | None  # of the code the layout was written for; None when the head does not read
    lines: list      # of Line


def code_hash(source):
    """The hash of a code: of its canonical text, so that a .bn and a .bny of one tree, or a text
    formatted by hand, have the same."""
    try:
        canonical = format_source(source)
    except Exception:  # a text that does not parse: its own characters, which no .bnl will match
        canonical = source
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def write(code, lines):
    """The text of a .bnl: its head, the code, the layout lines in their order (see `sort`)."""
    code = code if code.endswith("\n") else code + "\n"
    return (f"{HEAD} {VERSION} code {code_hash(code)}\n" + code + LAYOUT + "\n"
            + "".join(str(line) + "\n" for line in lines))


def read(text):
    """The File of a .bnl text, or None when it is not one this reader knows (another version, no
    head). A layout line that does not read is dropped: the file still reads."""
    head, _, rest = text.partition("\n")
    words = head.split()
    if len(words) < 2 or " ".join(words[:2]) != HEAD or len(words) < 3 or words[2] != str(VERSION):
        return None
    digest = words[4] if len(words) >= 5 and words[3] == "code" else None
    code, sep, layout = rest.partition("\n" + LAYOUT + "\n")
    if not sep:
        if rest.startswith(LAYOUT + "\n"):
            code, layout = "", rest[len(LAYOUT) + 1:]
        else:
            code, layout = rest, ""
    lines = [line for line in map(parse_line, layout.splitlines()) if line is not None]
    return File(code + "\n" if code and not code.endswith("\n") else code, digest, lines)


def in_step(bnl, source):
    """True when the .bnl was written for this code (its hash is that of `source`)."""
    return bnl is not None and bnl.hash == code_hash(source)


# Lines

KINDS = ("graph", "node", "frame", "wire")
# The attributes that are a word alone; any other takes one value
FLAGS = {"collapsed", "custom_color", "free", "mute", "preview", "texture"}


@dataclass
class Line:
    kind: str           # graph, node, frame, wire
    place: str          # an address; a wire's ends and points, ` -> ` apart
    attrs: dict = field(default_factory=dict)  # word -> value (True for a flag), in written order

    def __str__(self):
        parts = [self.kind, self.place]
        for word, value in self.attrs.items():
            parts.append(word if value is True else f"{word} {value_text(value)}")
        return " ".join(parts)


TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\((?:"(?:\\.|[^"\\])*"|[^()"])*\)|[^\s"()]+')


def tokens(text):
    """Split a line into its tokens: a string, a parenthesis and what it holds, a run of other
    characters. An address is several of them with nothing between: they are joined back."""
    out, end = [], 0
    for m in TOKEN.finditer(text):
        if out and m.start() == end:
            out[-1] += m.group()
        else:
            out.append(m.group())
        end = m.end()
    return out


def parse_line(text):
    """A Line, or None when the line is empty, a comment, or does not read."""
    text = text.strip()
    if not text or text.startswith("//"):
        return None
    try:
        words = tokens(text)
        kind = words[0]
        if kind not in KINDS or len(words) < 2:
            return None
        i = 2
        place = words[1]
        if kind == "wire":
            while i + 1 < len(words) and words[i] == "->":
                place += " -> " + words[i + 1]
                i += 2
        attrs = {}
        while i < len(words):
            word = words[i]
            if word in FLAGS:
                attrs[word] = True
                i += 1
                continue
            if i + 1 >= len(words) or not re.fullmatch(r"[a-z_]+", word):
                return None
            attrs[word] = parse_value(words[i + 1])
            i += 2
        return Line(kind, place, attrs)
    except (IndexError, ValueError):
        return None


def parse_value(word):
    """A number, a string, a word, or a tuple of them, `(1, "a", b)`."""
    if word.startswith("("):
        inner = word[1:-1].strip()
        if not inner:
            return ()
        return tuple(parse_value(w.strip()) for w in split_commas(inner))
    if word.startswith('"'):
        s = string_literal(word)
        if s is not None:
            return s
    if "::" in word:
        return Place(word)
    if word.startswith('"'):
        raise ValueError(word)
    if re.fullmatch(r"-?\d+", word):
        return int(word)
    if re.fullmatch(r"-?(\d+\.\d*|\.\d+|\d+)(e-?\d+)?", word):
        return float(word)
    return Word(word)


def split_commas(text):
    return [m.group().strip() for m in re.finditer(r'(?:"(?:\\.|[^"\\])*"|[^,])+', text)]


def value_text(value):
    if isinstance(value, tuple):
        return "(" + ", ".join(value_text(v) for v in value) + ")"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return number(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, (Word, Place)):
        return str(value)
    return printer.quote(value)


class Word(str):
    """A value written bare (an enum's value: GEOMETRY, NONE): a string is quoted."""


class Place(str):
    """A value that is an address, written as one: `ripples::"Waves"`."""


def number(v):
    """A coordinate or a size, as Blender keeps it (a 32-bit float), in the fewest digits that read
    back as the same 32-bit float: `311.1086`, `140`."""
    v = float(v)
    single = float32(v)
    for digits in range(10):
        r = round(v, digits)
        if float32(r) == single:
            text = f"{r:.{digits}f}" if digits else str(int(r))
            return text.rstrip("0").rstrip(".") if "." in text else text
    return repr(v)


def float32(v):
    return struct.unpack("f", struct.pack("f", v))[0]


# Addresses


def graph_place(name):
    return name if is_bare(name) else printer.quote(name)


def step(key):
    return key if is_bare(key) else printer.quote(key)


def addresses(graph, framed=None):
    """({id of an expression or a statement value: its address}, {id of a frame block: its address})
    for an ast.Graph, in the order of the text. `framed`, a dict when given, is filled with {id of an
    expression: the address of the frame block its statement sits in}, for those in one.

    `ripples::h` is the expression bound to `h`, `ripples::h/0` and `ripples::h/offset` its
    arguments by position or by name, `ripples::p.x` an access to an output (the node a host makes of
    it, if any), `ripples::r::top` the statement `top` in the body of `r`. A pipe gives its left side
    to the call as its argument 0; an operator, a ternary, a negation are calls of their operands.
    """
    w = _walk(graph, framed)
    return w.exprs, w.frames


def owners(graph):
    """{address: the expression it names}, in the order of the text: the first one an address reaches
    (a pipe, rather than the call it is written around)."""
    return _walk(graph, None).owners


def _walk(graph, framed):
    w = _Walk(framed)
    w.body(graph.body, graph_place(graph.name), [], {}, None)
    return w


class _Walk:
    def __init__(self, framed):
        self.exprs, self.frames, self.owners = {}, {}, {}
        self.framed = framed if framed is not None else {}

    def body(self, body, scope, path, last, frame):
        """`path`: the titles of the frames around, as written in an address; `last`: (scope, path,
        title) -> address of the last frame of that title there, for a continued block; `frame`: the
        address of the frame block around."""
        counts = {}
        for s in body:
            if isinstance(s, ast.Frame):
                title = printer.quote(s.label or "")
                key = (scope, tuple(path), title)
                if s.continued and key in last:
                    here = last[key]
                else:
                    counts[title] = counts.get(title, 0) + 1
                    n = counts[title]
                    here = scope + "::" + "/".join([*path, title]) + (f"[{n}]" if n > 1 else "")
                    last[key] = here
                self.frames.setdefault(id(s), here)
                self.body(s.body, scope, [*path, title + (here[here.rfind("["):] if here.endswith("]") else "")],
                          last, here)
            elif isinstance(s, ast.Assign):
                self.expr(s.value, f"{scope}::{s.name}", frame)
            elif isinstance(s, ast.Return):
                if isinstance(s.value, ast.Record):
                    for f in s.value.fields:
                        self.expr(f.value, f"{scope}::return/{step(f.name)}", frame)
                elif s.value is not None:
                    self.expr(s.value, f"{scope}::return", frame)

    def args(self, args, at, frame, first=0):
        i = first
        for a in args:
            if a.name is None:
                self.expr(a.value, f"{at}/{i}", frame)
                i += 1
            else:
                self.expr(a.value, f"{at}/{step(a.name)}", frame)

    def place(self, e, at, frame):
        self.exprs.setdefault(id(e), at)
        self.owners.setdefault(at, e)
        if frame is not None:
            self.framed.setdefault(id(e), frame)

    def expr(self, e, at, frame):
        if isinstance(e, ast.Member):
            self.place(e, f"{at}.{step(e.socket)}", frame)
            self.expr(e.target, at, frame)
            return
        self.place(e, at, frame)
        if isinstance(e, ast.Call):
            self.args(e.args, at, frame)
        elif isinstance(e, ast.Pipe):
            call = e.call
            if isinstance(call, ast.Member):
                self.place(call, f"{at}.{step(call.socket)}", frame)
                call = call.target
            self.place(call, at, frame)
            self.expr(e.left, f"{at}/0", frame)
            self.args(call.args, at, frame, first=1)
        elif isinstance(e, ast.BinOp):
            self.expr(e.left, f"{at}/0", frame)
            self.expr(e.right, f"{at}/1", frame)
        elif isinstance(e, (ast.Neg, ast.Not)):
            self.expr(e.value, f"{at}/0", frame)
        elif isinstance(e, ast.Cond):
            self.expr(e.cond, f"{at}/0", frame)
            self.expr(e.then, f"{at}/1", frame)
            self.expr(e.orelse, f"{at}/2", frame)
        elif isinstance(e, ast.Tuple):
            for i, item in enumerate(e.items):
                self.expr(item, f"{at}/{i}", frame)
        elif isinstance(e, ast.BodyCall):
            self.args(e.args, at, frame)
            self.body(e.body, at, [], {}, None)
        elif isinstance(e, ast.NamelessGraph):
            self.body(e.body, at, [], {}, None)


def numbered(places):
    """The addresses of things that share one, in order: the first keeps it, the next are `~2`, `~3`."""
    seen = {}
    out = []
    for p in places:
        if p is None:
            out.append(None)
            continue
        seen[p] = seen.get(p, 0) + 1
        out.append(p if seen[p] == 1 else f"{p}~{seen[p]}")
    return out


def points(place):
    """The points of a wire's place, `[(address, socket text or None), …]`: split at the ` -> ` and
    the last `(…)` that are not in a quoted name (`"WPG_1(p1)"::<input>(scale)`)."""
    parts, quoted, start, i = [], False, 0, 0
    while i < len(place):
        c = place[i]
        if quoted and c == "\\":
            i += 1
        elif c == '"':
            quoted = not quoted
        elif not quoted and place.startswith(" -> ", i):
            parts.append(place[start:i])
            start = i + 4
            i += 3
        i += 1
    parts.append(place[start:])
    return [split_socket(p) for p in parts]


def split_socket(point):
    """`address(socket)` -> (address, "socket"); a point with no socket -> (point, None)."""
    quoted, depth, last, i = False, 0, None, 0
    while i < len(point):
        c = point[i]
        if quoted and c == "\\":
            i += 1
        elif c == '"':
            quoted = not quoted
        elif not quoted and c == "(":
            if depth == 0:
                last = i
            depth += 1
        elif not quoted and c == ")":
            depth -= 1
        i += 1
    if last is None or not point.endswith(")") or quoted:
        return point, None
    return point[:last], point[last + 1:-1]


def sort(lines, order):
    """The lines in the printer's order: graphs, then nodes, frames, wires, each in the order of the
    text (`order`: address -> its rank, what is not in it after, by address)."""
    rank = {kind: i for i, kind in enumerate(("graph", "node", "frame", "wire"))}

    def key(line):
        base = points(line.place)[0][0]
        return rank[line.kind], order.get(base, len(order)), line.place

    return sorted(lines, key=key)
