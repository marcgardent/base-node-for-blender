"""Records, enums, `with` and `match` (language 1.2) lowered to the nodes of a Blender tree.

The core reads `record` and `enum` declarations, `with` and `match` into its syntax tree; what they
build is the host's. Here a text that uses them is rewritten, before it is checked, into the
language every earlier version of this library already builds:

- a **record** is a Bundle: `Player(lives: 2)` a Combine Bundle of every field (those left out
  take their default), `p.lives` a field of one Separate Bundle per name, shared by every read of
  it, `p with (lives: 2)` a Store Bundle Item per field changed;
- a **plain enum** (no case has fields) is an Int, the case's index: `Mode.Walk` is `1`, an input
  of that type an Int from 0 to the last case, its cases in its description;
- an **enum with fields** is a Bundle holding the case's index as `case` and the case's fields:
  `Command::Spawn(at: p)` a Combine Bundle;
- a **table** `Geometry(record: Enemy)` is a geometry whose points are rows and whose named
  attributes are columns: `enemies.hp` reads a column (Named Attribute), `enemies with (hp: …)`
  writes it (Store Named Attribute, on points);
- **match** is an Index Switch on the case's index, a case with fields reading them from the
  subject's Bundle.

A module's records and enums come with every `use` of it, by their names (a type is not written
`module::Type`), and its graphs' inputs and outputs keep their record type: a caller reads
`tick::timer(…).timer.left`. A record input's default is built by each call that leaves the input
out, since a Bundle input has no default of its own.

What a tree cannot say of itself, the types a graph sees and which of its inputs and outputs were
of a record, an enum or a table, `interface` gives, for the host to keep beside the tree: Tree →
Text writes them back with `lift`.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field, fields, is_dataclass, replace

from ._core import CHECK, Diagnostic, ast, key, printer, to_source
from .schema import ITEM_TYPES, TYPES

# The attribute types of a table's columns, by the column's type
ATTRIBUTE_TYPES = {"Float": "FLOAT", "Int": "INT", "Bool": "BOOLEAN", "Vector": "FLOAT_VECTOR",
                   "Color": "FLOAT_COLOR", "Rotation": "QUATERNION", "Matrix": "FLOAT4X4"}
# The Bundle item of an enum with fields that holds the index of its case
CASE = "case"
# The option of a geometry that makes it a table of a record: `Geometry(record: Enemy)`
TABLE_OPTION = "record"


class Shape:
    """What a value is beyond its Blender type: a record, an enum, an enum with fields, a table.

    Not a dataclass, so that the walkers of a syntax tree pass it by; copied, it stays itself, as
    two copies of a graph hold the same types."""

    __slots__ = ("kind", "decl")

    def __init__(self, kind, decl):
        self.kind = kind  # "record", "enum", "variant" (an enum with fields) or "table"
        self.decl = decl  # its ast.RecordType or ast.EnumType

    def __eq__(self, other):
        return isinstance(other, Shape) and self.kind == other.kind and self.decl is other.decl

    def __hash__(self):
        return hash((self.kind, id(self.decl)))

    def __deepcopy__(self, memo):
        return self

    def __repr__(self):
        return f"Shape({self.kind}, {self.decl.name})"

    @property
    def name(self):
        return f"Geometry(record: {self.decl.name})" if self.kind == "table" else self.decl.name

    @property
    def blender_type(self):
        return {"record": "Bundle", "variant": "Bundle", "enum": "Int", "table": "Geometry"}[self.kind]


@dataclass
class ShapedParam(ast.Param):
    """An input or an output of a lowered graph whose type was a record, an enum or a table: its
    Blender type, and the shape a caller reads it by."""
    shape: Shape | None = None
    # A record input's default, lowered: what a call that leaves the input out gives it
    built_default: object = None
    # …and as the text wrote it, which Tree → Text writes back
    written_default: object = None


@dataclass
class LoweredGraph(ast.Graph):
    """A graph of a lowered file, with the records and enums its text sees (its own and those its uses
    bring), in the order they are declared: what Tree → Text declares again."""
    seen: list = field(default_factory=list)


@dataclass
class Lowered(ast.File):
    """A file whose records, enums, `with` and `match` are lowered: lowering it again changes nothing."""


class Outputs:
    """The shapes of the outputs of a node with several (a graph's call, a zone): by key, in order."""

    __slots__ = ("by_key",)

    def __init__(self, by_key):
        self.by_key = by_key

    def __deepcopy__(self, memo):
        return self


def _is_plain(decl):
    return all(c.fields is None for c in decl.cases)


def shape_of(decl):
    """The Shape of a record or an enum declaration: a record, a plain enum, an enum with fields."""
    if isinstance(decl, ast.RecordType):
        return Shape("record", decl)
    return Shape("enum" if _is_plain(decl) else "variant", decl)


def module_types(file):
    """{name: declaration} of the records and enums a file declares."""
    return {t.name: t for t in getattr(file, "types", [])}


def lower(file, filename="<text>", diags=None, callables=None, imported=(), bundles=True):
    """The file with its records, enums, `with` and `match` lowered (see the module), a new File.

    `callables` is {name a call writes: ast.Graph} of the graphs its uses import (lowered already),
    `imported` the {name: declaration} of the types each of its uses brings, `bundles` whether the
    Blender that builds it has Bundles and their items (not 4.5). Errors go to `diags`;
    without it they are dropped and what they are about is left as written. A file that declares
    no type, imports none and writes no `with` nor `match` is returned as it is."""
    if isinstance(file, Lowered):
        return file
    if diags is None:
        diags = []
    types = {}
    for names in imported:
        for name, decl in names.items():
            types.setdefault(name, decl)
    if not file.types and not types and not _writes_sugar(file):
        return file
    own = {}
    for t in file.types:
        if t.name in own:
            diags.append(Diagnostic(filename, t.line, t.col, f"type '{t.name}' declared twice", code=CHECK))
        elif t.name in TYPES:
            diags.append(Diagnostic(filename, t.line, t.col, f"'{t.name}' is a type of Blender: name the "
                                                             f"{_word(t)} otherwise", code=CHECK))
        own[t.name] = t
    types.update(own)
    scope = _Types(types, filename, diags, bundles)
    for t in file.types:
        scope.check_declaration(t)
    lowered = {id(g): _Signature(scope, g).lowered() for g in file.graphs}
    signatures = dict(callables or {})
    for g in file.graphs:
        signatures[g.name] = signatures[key(g.name)] = lowered[id(g)]
    out = []
    for g in file.graphs:
        new = lowered[id(g)]
        new.body = _Body(scope, new, signatures).graph(copy.deepcopy(g.body))
        out.append(new)
    return Lowered(graphs=out, uses=file.uses, types=file.types)


def _word(t):
    return "record" if isinstance(t, ast.RecordType) else "enum"


def _writes_sugar(o):
    if isinstance(o, list):
        return any(_writes_sugar(x) for x in o)
    if isinstance(o, (ast.With, ast.Match)):
        return True
    if not is_dataclass(o):
        return False
    return any(_writes_sugar(getattr(o, f.name)) for f in fields(o))


class _Types:
    """The records and enums a file sees: its own and those its uses bring."""

    def __init__(self, types, filename, diags, bundles=True):
        self.types = types
        self.filename = filename
        self.diags = diags
        self.bundles = bundles
        self.refused = False  # a Bundle refused once: the rest of the text would say it again

    def bundle(self, shape, at):
        """A record or an enum with fields is a Bundle: refused where Blender has none."""
        if self.bundles or self.refused or not isinstance(shape, Shape) or shape.kind not in ("record", "variant"):
            return
        self.refused = True
        self.error(at, f"a {'record' if shape.kind == 'record' else 'enum with fields'} is a Bundle, "
                       f"which this Blender has not ({shape.name}): Blender 5.2 and later have them")

    def error(self, at, message):
        self.diags.append(Diagnostic(self.filename, at.line, at.col, message, code=CHECK))

    def find(self, name):
        """The declaration a name or a qualified name (`tick::Timer`) is, or None."""
        if name in self.types:
            return self.types[name]
        if "::" in name:
            return self.types.get(name.rsplit("::", 1)[1])
        return None

    def shape(self, type_name, options=(), at=None):
        """The Shape of a written type and its options, None for a type of Blender."""
        if type_name == "Geometry":
            table = next((o for o in options if o.name == TABLE_OPTION), None)
            if table is None:
                return None
            decl = self.find(table.value.name) if isinstance(table.value, ast.Ref) else None
            if not isinstance(decl, ast.RecordType):
                self.error(table, "a table's rows are a record: Geometry(record: Enemy)")
                return None
            return Shape("table", decl)
        decl = self.find(type_name)
        return shape_of(decl) if decl is not None else None

    def blender_type(self, param):
        """The Blender type of a field or of an input written with a record or an enum."""
        s = self.shape(param.type, param.options)
        return s.blender_type if s is not None else param.type

    def check_declaration(self, t):
        if isinstance(t, ast.RecordType):
            self.check_fields(t.fields, t.name)
            return
        seen = set()
        for c in t.cases:
            if c.name in seen:
                self.error(c, f"case '{c.name}' declared twice in {t.name}")
            seen.add(c.name)
            if c.fields is not None:
                self.check_fields(c.fields, f"{t.name}::{c.name}")
                for f in c.fields:
                    if key(f.name) == CASE:
                        self.error(f, f"'{CASE}' holds the index of the case of {t.name}: name the field otherwise")

    def check_fields(self, params, owner):
        seen = set()
        for f in params:
            if key(f.name) in seen:
                self.error(f, f"field '{f.name}' declared twice in {owner}")
            seen.add(key(f.name))
            if f.type not in TYPES and self.find(f.type) is None:
                self.error(f, f"unknown type '{f.type}' of field '{f.name}'; expected a record, an enum "
                              f"or one of: {', '.join(TYPES)}")
            elif f.type not in TYPES and isinstance(self.find(f.type), ast.EnumType) and f.default is not None:
                self.case_index(self.find(f.type), f.default)

    def case_index(self, decl, e):
        """The index of the case `e` names (`Mode.Walk`, `Walk`), or None after an error."""
        name = e.socket if isinstance(e, ast.Member) else e.name if isinstance(e, ast.Ref) else None
        for i, c in enumerate(decl.cases):
            if c.name == name:
                return i
        self.error(e, f"{decl.name} has no case '{name}'; cases: {', '.join(c.name for c in decl.cases)}")
        return None


def _number(value, at):
    return ast.Number(value, True, at.line, at.col)


def _string(value, at):
    return ast.String(value, at.line, at.col)


def _call(name, at, args=(), settings=(), outputs=None):
    return ast.Call(name, list(args), at.line, at.col, outputs=outputs, settings=list(settings))


def _arg(name, value, at, type_=None):
    return ast.Arg(name, value, at.line, at.col, type=type_)


def _setting(value, at):
    return ast.Setting(None, ast.Ref(value, at.line, at.col), at.line, at.col)


def _param(name, type_name, at):
    return ast.Param(name, type_name, at.line, at.col)


class _Signature:
    """A graph's inputs and outputs with their records, enums and tables lowered."""

    def __init__(self, types, g):
        self.types = types
        self.g = g

    def lowered(self):
        g = LoweredGraph(**{f.name: getattr(self.g, f.name) for f in fields(ast.Graph)},
                         seen=list(self.types.types.values()))
        g.params = [self.param(p, "INPUT") for p in g.params]
        g.outputs = [self.param(p, "OUTPUT") for p in g.outputs]
        by_name = {id(p): q for p, q in zip(self.g.params + self.g.outputs, g.params + g.outputs)}
        g.param_tree = self.tree(self.g.param_tree, by_name)
        g.output_tree = self.tree(self.g.output_tree, by_name)
        return g

    def tree(self, items, by_name):
        if items is None:
            return None
        out = []
        for i in items:
            if isinstance(i, ast.Panel):
                out.append(replace(i, items=self.tree(i.items, by_name)))
            else:
                out.append(by_name.get(id(i), i))
        return out

    def param(self, p, side):
        shape = self.types.shape(p.type, p.options, p)
        if shape is None:
            return p
        self.types.bundle(shape, p)
        options = [o for o in p.options if not (shape.kind == "table" and o.name == TABLE_OPTION)]
        q = ShapedParam(p.name, shape.blender_type, p.line, p.col, p.default, p.range, options, p.alias,
                        shape=shape)
        if shape.kind == "enum":
            self.enum_input(q, shape.decl, side)
        elif p.default is not None and side == "INPUT":
            if shape.kind != "record":
                self.types.error(p.default, f"an input of type {shape.name} has no default")
            else:
                # A Bundle input has no default: each call leaving the input out builds it
                q.built_default, found = _Body(self.types, self.g, {}).value(copy.deepcopy(p.default), {})
                if isinstance(found, Shape) and found != shape:
                    self.types.error(p.default, f"expects {shape.name}, receives {found.name}")
                q.written_default = p.default
            q.default = None
        if shape.kind in ("record", "variant") and self.g.kind != "geometry":
            self.types.error(p, f"{p.name}: a {shape.name} is a Bundle, which only a geometry tree has")
        return q

    def enum_input(self, q, decl, side):
        """An enum's input or output is an Int: its case's index, between 0 and the last case."""
        if q.default is not None:
            i = self.types.case_index(decl, q.default)
            q.default = _number(i or 0, q.default)
        if q.range is None and side == "INPUT":
            q.range = (_number(0, q), _number(len(decl.cases) - 1, q))
        if not any(o.name == "description" for o in q.options):
            cases = ", ".join(f"{i} {c.name}" for i, c in enumerate(decl.cases))
            q.options = q.options + [_arg("description", _string(f"{decl.name}: {cases}", q), q)]


class _Body:
    """The statements of a graph, lowered: each expression rewritten with the shape of its value."""

    def __init__(self, types, g, signatures):
        self.types = types
        self.g = g
        self.signatures = signatures
        self.shapes = {}  # name of the graph -> its Shape or Outputs
        for p in g.params:
            self.shapes[p.key] = getattr(p, "shape", None)
        # name -> the _Site that binds a record or an enum with fields: its fields are read through
        # one Separate Bundle, placed right after it. Scoped as the names are
        self.sites = {p.key: _Site(None, None, p.key, p, p.shape) for p in g.params
                      if getattr(p, "shape", None) is not None and p.shape.kind in ("record", "variant")}
        self.placed = []  # the _Sites whose fields are read, in the order they are first read
        self.hidden = set()  # the names given to Separate Bundles

    def error(self, at, message):
        self.types.error(at, message)

    # Statements

    def graph(self, body):
        """The graph's own block, lowered, with the Separate Bundles of what its names hold."""
        for site in self.sites.values():
            site.body = body  # an input's fields are read first in the graph
        self.block(body, {})
        self.place_separations()
        return body

    def block(self, body, bindings):
        for stmt in list(body):
            self.statement(stmt, body, bindings)
        return body

    def statement(self, stmt, body, bindings):
        if isinstance(stmt, ast.Frame):
            self.block(stmt.body, bindings)
        elif isinstance(stmt, ast.Assign):
            if isinstance(stmt.value, ast.BodyCall):
                stmt.value, shape = self.zone(stmt.value)
            elif isinstance(stmt.value, ast.NamelessGraph):
                stmt.value, shape = self.nameless(stmt.value), None
            else:
                stmt.value, shape = self.value(stmt.value, bindings)
            self.bind(stmt.name, shape, body, stmt, stmt)
        elif isinstance(stmt, ast.Return):
            stmt.value = self.returned(stmt.value, bindings)

    def returned(self, value, bindings, outputs=None):
        """A return's value, held to the shapes of the outputs it gives (the graph's, by default)."""
        outputs = self.g.outputs if outputs is None else outputs
        if isinstance(value, ast.Record):
            for f in value.fields:
                f.value, shape = self.value(f.value, bindings)
                out = next((o for o in outputs if key(o.name) == key(f.name)), None)
                self.expect(getattr(out, "shape", None), shape, f.value)
            return value
        value, shape = self.value(value, bindings)
        if len(outputs) == 1:
            self.expect(getattr(outputs[0], "shape", None), shape, value)
        return value

    def expect(self, wanted, found, at):
        if wanted is not None and isinstance(found, Shape) and found != wanted:
            self.error(at, f"expects {wanted.name}, receives {found.name}")

    def bind(self, name, shape, body, stmt, at):
        """`name` holds a value of `shape`; one that has fields is read through a Separate Bundle
        placed after `stmt` in `body` (first in `body` when `stmt` is None)."""
        self.shapes[name] = shape
        if isinstance(shape, Shape) and shape.kind in ("record", "variant"):
            self.sites[name] = _Site(body, stmt, name, at, shape)
        else:
            self.sites.pop(name, None)

    def separation(self, name, at):
        """The name of the Separate Bundle of the fields of what `name` holds, made on its first read."""
        site = self.sites[name]
        if site.hidden is None:
            hidden, n = f"{name} fields", 1
            while hidden in self.hidden:
                n += 1
                hidden = f"{name} fields {n}"
            self.hidden.add(hidden)
            site.hidden = hidden
            self.placed.append(site)
        return ast.Ref(site.hidden, at.line, at.col)

    def place_separations(self):
        """A Separate Bundle for each record bound to a name whose fields are read, right after the
        statement that binds it (first in its block for an input or a state), its outputs named by
        its fields."""
        for site in reversed(self.placed):
            at = site.at
            outputs = self.field_params(site.shape, at)
            sep = ast.Assign(site.hidden, _call("SeparateBundle", at, [_arg(None, ast.Ref(site.name, at.line,
                                                                                         at.col), at)],
                                                outputs=outputs), at.line, at.col)
            if site.stmt is None:
                site.body.insert(0, sep)
            else:
                site.body.insert(site.body.index(site.stmt) + 1, sep)

    def field_params(self, shape, at):
        if shape.kind == "variant":
            return [_param(CASE, "Int", at)]
        return [_param(f.name, self.types.blender_type(f), at) for f in shape.decl.fields]

    # Zones and nameless graphs

    def zone(self, e):
        """A call with a body: its items take their types lowered, its body the states' shapes."""
        inner = {}
        for a in e.args:
            if a.type is not None:
                shape = self.types.shape(a.type.type, a.type.options, a.type)
                if shape is not None:
                    a.type = replace(a.type, type=shape.blender_type)
                if not _no_value(a.value):
                    a.value, found = self.value(a.value, {})
                    self.expect(shape, found, a.value)
            else:
                a.value, shape = self.value(a.value, {})
            if a.name is not None:
                inner[a.alias or key(a.name)] = shape
        saved = dict(self.shapes), dict(self.sites)
        for k, shape in inner.items():
            self.bind(k, shape, e.body, None, e)
        states = [ShapedParam(k, "", e.line, e.col, shape=s) for k, s in inner.items()]
        for stmt in e.body:
            if isinstance(stmt, ast.Return):
                stmt.value = self.returned(stmt.value, {}, states)
            else:
                self.statement(stmt, e.body, {})
        self.shapes, self.sites = saved
        return e, Outputs(inner) if inner else None

    def nameless(self, e):
        saved = dict(self.shapes), dict(self.sites)
        sig = _Signature(self.types, ast.Graph(self.g.kind, "", e.params, e.outputs, e.single_output, [], e.line,
                                               e.col)).lowered()
        e.params, e.outputs = sig.params, sig.outputs
        for p in e.params:
            self.bind(p.key, getattr(p, "shape", None), e.body, None, p)
        for stmt in e.body:
            if isinstance(stmt, ast.Return):
                stmt.value = self.returned(stmt.value, {}, e.outputs)
            else:
                self.statement(stmt, e.body, {})
        self.shapes, self.sites = saved
        return e

    # Expressions

    def value(self, e, bindings):
        """(the expression lowered, the Shape or Outputs of its value, None for a type of Blender)."""
        if isinstance(e, ast.Ref):
            if e.name in bindings:
                return copy.deepcopy(bindings[e.name][0]), bindings[e.name][1]
            return e, self.shapes.get(e.name)
        if isinstance(e, ast.Member):
            return self.member(e, bindings)
        if isinstance(e, ast.Call):
            return self.call(e, bindings)
        if isinstance(e, ast.Pipe):
            e.left, left = self.value(e.left, bindings)
            if isinstance(e.call, ast.Member):
                e.call.target, shape = self.call(e.call.target, bindings, piped=left)
                out = shape.by_key.get(key(e.call.socket)) if isinstance(shape, Outputs) else None
                return e, out
            e.call, shape = self.call(e.call, bindings, piped=left)
            return e, shape
        if isinstance(e, ast.With):
            return self.with_(e, bindings)
        if isinstance(e, ast.Match):
            return self.match(e, bindings)
        if isinstance(e, ast.Cond):
            e.cond = self.value(e.cond, bindings)[0]
            e.then, a = self.value(e.then, bindings)
            e.orelse, b = self.value(e.orelse, bindings)
            if isinstance(a, Shape) and isinstance(b, Shape) and a != b:
                self.error(e, f"the two values of '?' are a {a.name} and a {b.name}")
            return e, a if a is not None else b
        if isinstance(e, ast.BinOp):
            e.left = self.value(e.left, bindings)[0]
            e.right = self.value(e.right, bindings)[0]
            return e, None
        if isinstance(e, (ast.Neg, ast.Not)):
            e.value = self.value(e.value, bindings)[0]
            return e, None
        if isinstance(e, ast.Tuple):
            e.items = [self.value(x, bindings)[0] for x in e.items]
        return e, None

    def member(self, e, bindings):
        if isinstance(e.target, ast.Ref) and e.target.name not in bindings and e.target.name not in self.shapes:
            decl = self.types.find(e.target.name)
            if isinstance(decl, ast.EnumType):
                return self.case(decl, e.socket, e, [])
            if isinstance(decl, ast.RecordType):
                self.error(e, f"{decl.name} is a record: build one with {decl.name}(…), read a field of a value")
                return e, None
        name = e.target.name if isinstance(e.target, ast.Ref) and e.target.name not in bindings else None
        e.target, shape = self.value(e.target, bindings)
        if isinstance(shape, Outputs):
            return e, shape.by_key.get(key(e.socket))
        if not isinstance(shape, Shape):
            return e, None
        if shape.kind == "enum":
            return e, None
        if shape.kind == "variant":
            self.error(e, f"{shape.name} is an enum: read the fields of its cases in a match")
            return e, None
        f = self.field(shape, e.socket, e)
        if f is None:
            return e, None
        found = self.types.shape(f.type, f.options)
        if shape.kind == "table":
            if f.type not in ATTRIBUTE_TYPES and not (found is not None and found.kind == "enum"):
                self.error(e, f"{shape.decl.name}.{f.name}: a table's column is a number, a vector, a color, "
                              f"a rotation or a matrix")
                return e, None
            read = _call("NamedAttribute", e, [_arg("name", _string(f.name, e), e)],
                         [_setting(ATTRIBUTE_TYPES.get(f.type, "INT"), e)])
            return ast.Member(read, "attribute", e.line, e.col), found
        if name is not None and name in self.sites:
            return ast.Member(self.separation(name, e), f.name, e.line, e.col), found
        sep = _call("SeparateBundle", e, [_arg(None, e.target, e)],
                    outputs=[_param(f.name, self.types.blender_type(f), e)])
        return ast.Member(sep, f.name, e.line, e.col), found

    def field(self, shape, name, at):
        f = next((f for f in shape.decl.fields if key(f.name) == key(name)), None)
        if f is None:
            self.error(at, f"{shape.decl.name} has no field '{name}'; fields: "
                           f"{', '.join(f.name for f in shape.decl.fields)}")
        return f

    def case(self, decl, name, at, args, bindings=None):
        """`Mode.Walk`, `Command::Spawn(at: p)`: a case's index, or the Bundle of a case with fields."""
        i = next((n for n, c in enumerate(decl.cases) if c.name == name), None)
        if i is None:
            self.error(at, f"{decl.name} has no case '{name}'; cases: {', '.join(c.name for c in decl.cases)}")
            return at, None
        shape = shape_of(decl)
        if shape.kind == "enum":
            if args:
                self.error(at, f"{decl.name}.{name} has no fields")
            return _number(i, at), shape
        self.types.bundle(shape, at)
        c = decl.cases[i]
        if c.fields is None and args:
            self.error(at, f"{decl.name}::{name} has no fields")
            return at, None
        items = [_arg(CASE, _number(i, at), at, _param(CASE, "Int", at))]
        items += self.items(c.fields or [], args, at, f"{decl.name}::{name}", bindings or {})
        return _call("CombineBundle", at, items), shape

    def items(self, params, args, at, owner, bindings):
        """The items of a Combine Bundle of a record or a case: every field, in order, typed."""
        given = {}
        for n, a in enumerate(args):
            if a.name is None:
                if n >= len(params):
                    self.error(a, f"{owner} has {len(params)} field(s)")
                    continue
                k = key(params[n].name)
            else:
                k = key(a.name)
            if k in given:
                self.error(a, f"field '{k}' given twice")
            given[k] = a
        names = {key(p.name) for p in params}
        for k, a in given.items():
            if k not in names:
                self.error(a, f"{owner} has no field '{k}'; fields: {', '.join(p.name for p in params)}")
        out = []
        for p in params:
            a = given.get(key(p.name))
            wanted = self.types.shape(p.type, p.options)
            t = _param(p.name, self.types.blender_type(p), a or at)
            if a is not None:
                v, found = self.value(a.value, bindings)
                self.expect(wanted, found, a.value)
            elif p.default is not None:
                v = self.default(p, wanted)
            else:
                v = ast.Ref("_", at.line, at.col)  # the type's zero, as an input with no default
            out.append(_arg(p.name, v, a or at, t))
        return out

    def default(self, p, wanted):
        if wanted is not None and wanted.kind == "enum":
            return _number(self.types.case_index(wanted.decl, p.default) or 0, p.default)
        return self.value(copy.deepcopy(p.default), {})[0]

    def call(self, e, bindings, piped=None):
        if not isinstance(e, ast.Call):
            return self.value(e, bindings)
        decl = self.types.find(e.name) if not e.settings and e.outputs is None else None
        if isinstance(decl, ast.RecordType) and e.name not in self.signatures and piped is None:
            self.types.bundle(Shape("record", decl), e)
            return _call("CombineBundle", e, self.items(decl.fields, e.args, e, decl.name, bindings)), \
                Shape("record", decl)
        if "::" in e.name and piped is None:
            owner, case = e.name.rsplit("::", 1)
            decl = self.types.find(owner)
            if isinstance(decl, ast.EnumType) and e.name not in self.signatures:
                return self.case(decl, case, e, e.args, bindings)
        callee = self.signatures.get(e.name) or self.signatures.get(key(e.name))
        shapes = []
        for a in e.args:
            a.value, shape = self.value(a.value, bindings)
            if a.type is not None:
                found = self.types.shape(a.type.type, a.type.options, a.type)
                if found is not None:
                    a.type = replace(a.type, type=found.blender_type)
            shapes.append((a, shape))
        if e.outputs is not None:
            e.outputs = [self.declared(p) for p in e.outputs]
        if callee is None:
            if e.outputs is not None:
                out = {p.key: getattr(p, "shape", None) for p in e.outputs}
                return e, (next(iter(out.values()), None) if e.single_output else Outputs(out))
            return e, None
        self.call_inputs(e, callee, shapes, piped)
        outs = {o.key: getattr(o, "shape", None) for o in callee.outputs}
        if callee.single_output:
            return e, next(iter(outs.values()), None)
        return e, Outputs(outs)

    def declared(self, p):
        """An output a call declares (`SeparateBundle(b) -> (p: Player)`), its type lowered."""
        shape = self.types.shape(p.type, p.options, p)
        if shape is None:
            return p
        options = [o for o in p.options if not (shape.kind == "table" and o.name == TABLE_OPTION)]
        return ShapedParam(p.name, shape.blender_type, p.line, p.col, None, p.range, options, p.alias, shape=shape)

    def call_inputs(self, e, callee, shapes, piped):
        """A graph's call: what it gives held to the inputs' shapes, the record inputs it leaves out built."""
        params = callee.params
        given = set()
        n = 0 if piped is None else 1
        if piped is not None and params:
            self.expect(getattr(params[0], "shape", None), piped, e)
            given.add(params[0].key)
        for a, shape in shapes:
            if a.name is None:
                if n < len(params):
                    self.expect(getattr(params[n], "shape", None), shape, a.value)
                    given.add(params[n].key)
                n += 1
            else:
                p = next((p for p in params if p.key == key(a.name) or key(p.name) == key(a.name)), None)
                if p is not None:
                    self.expect(getattr(p, "shape", None), shape, a.value)
                    given.add(p.key)
        for p in params:
            built = getattr(p, "built_default", None)
            if built is not None and p.key not in given:
                e.args.append(_arg(p.key, _relocated(copy.deepcopy(built), e), e))

    def with_(self, e, bindings):
        target, shape = self.value(e.target, bindings)
        if not isinstance(shape, Shape) or shape.kind not in ("record", "table"):
            self.error(e, f"with changes the fields of a record or the columns of a table: {_what(e.target, shape)} "
                          "is neither")
            return target, shape
        out = target
        for a in e.fields:
            f = self.field(shape, a.name, a)
            if f is None:
                continue
            v, found = self.value(a.value, bindings)
            wanted = self.types.shape(f.type, f.options)
            self.expect(wanted, found, a.value)
            if shape.kind == "table":
                if f.type not in ATTRIBUTE_TYPES and not (wanted is not None and wanted.kind == "enum"):
                    self.error(a, f"{shape.decl.name}.{f.name}: a table's column is a number, a vector, a color, "
                                  f"a rotation or a matrix")
                    continue
                out = _call("StoreNamedAttribute", a, [_arg("geometry", out, a), _arg("name", _string(f.name, a), a),
                                                       _arg("value", v, a)],
                            [_setting(ATTRIBUTE_TYPES.get(f.type, "INT"), a)])  # on points, its default domain
            else:
                item = ITEM_TYPES[self.types.blender_type(f)]
                out = _call("StoreBundleItem", a, [_arg("bundle", out, a), _arg("path", _string(f.name, a), a),
                                                   _arg("item", v, a)], [_setting(item, a)])
        return out, shape

    def match(self, e, bindings):
        subject, shape = self.value(e.subject, bindings)
        if not isinstance(shape, Shape) or shape.kind not in ("enum", "variant"):
            self.error(e, f"match chooses by the case of an enum: {_what(e.subject, shape)} is not one")
            return e, None
        decl = shape.decl
        cases = {}
        other = None
        for c in e.cases:
            if c.name == "_":
                if other is not None:
                    self.error(c, "'_' written twice in a match")
                other = c
                continue
            if c.name in cases:
                self.error(c, f"case '{c.name}' handled twice")
                continue
            if all(d.name != c.name for d in decl.cases):
                self.error(c, f"{decl.name} has no case '{c.name}'; cases: {', '.join(d.name for d in decl.cases)}")
                continue
            cases[c.name] = c
        missing = [d.name for d in decl.cases if d.name not in cases]
        if missing and other is None:
            self.error(e, f"match does not handle {', '.join(missing)} of {decl.name}: handle them or write _")
            return e, None
        if shape.kind == "enum":
            index = subject
        else:
            index = self.case_of(e.subject, subject, bindings)
        values, found = [], None
        for i, d in enumerate(decl.cases):
            c = cases.get(d.name)
            if c is None:
                v, s = self.value(copy.deepcopy(other.value), bindings)
            else:
                v, s = self.value(c.value, self.bound(c, d, subject, bindings))
            if isinstance(s, Shape) and isinstance(found, Shape) and s != found:
                self.error(c or other, f"the cases of a match give a {found.name} and a {s.name}")
            found = found if found is not None else s
            values.append(_arg(None, v, c or other))
        return _call("IndexSwitch", e, [_arg(None, index, e)] + values), found

    def case_of(self, written, subject, bindings):
        """The index of the case of an enum with fields: its Bundle's item `case`."""
        name = written.name if isinstance(written, ast.Ref) and written.name not in bindings else None
        if name is not None and name in self.sites:
            return ast.Member(self.separation(name, written), CASE, written.line, written.col)
        sep = _call("SeparateBundle", written, [_arg(None, copy.deepcopy(subject), written)],
                    outputs=[_param(CASE, "Int", written)])
        return ast.Member(sep, CASE, written.line, written.col)

    def bound(self, c, d, subject, bindings):
        """The names a case binds, each the read of its field from the subject's Bundle."""
        if c.bindings is None:
            return bindings
        if d.fields is None:
            self.error(c, f"case '{c.name}' has no fields")
            return bindings
        out = dict(bindings)
        for b in c.bindings:
            f = next((f for f in d.fields if key(f.name) == key(b)), None)
            if f is None:
                self.error(c, f"case '{c.name}' has no field '{b}'; fields: {', '.join(f.name for f in d.fields)}")
                continue
            sep = _call("SeparateBundle", c, [_arg(None, copy.deepcopy(subject), c)],
                        outputs=[_param(f.name, self.types.blender_type(f), c)])
            out[b] = (ast.Member(sep, f.name, c.line, c.col), self.types.shape(f.type, f.options))
        return out


class _Site:
    """Where a name holding a record (or an enum with fields) is bound, for its Separate Bundle."""

    def __init__(self, body, stmt, name, at, shape=None):
        self.body = body  # the block it is bound in; None for an input, until the graph's block is known
        self.stmt = stmt  # the statement that binds it; None for an input or a state: first in the block
        self.name = name
        self.at = at
        self.shape = shape
        self.hidden = None  # the name of its Separate Bundle, once a field is read


def _what(e, shape):
    """What a value is, for an error: `'p', a Player`, `'x'`, `this value`."""
    name = f"'{e.name}'" if isinstance(e, ast.Ref) else "this value"
    return f"{name}, a {shape.name}," if isinstance(shape, Shape) else name


def _no_value(e):
    return isinstance(e, ast.Ref) and e.name == "_"


def _relocated(o, at):
    """A copy of a built expression placed at `at`: a default built by a call is the call's."""
    if isinstance(o, list):
        for x in o:
            _relocated(x, at)
        return o
    if not is_dataclass(o):
        return o
    if hasattr(o, "line"):
        o.line, o.col = at.line, at.col
    for f in fields(o):
        _relocated(getattr(o, f.name), at)
    return o


def interface(g):
    """What a tree built from a lowered graph cannot say of itself, for Tree → Text (lift): None for a
    graph whose text has no record nor enum, else

        {"types": [each record and enum the text sees, as written],
         "INPUT": {key: {"type": "Box", "default": "Box(min: …)"}}, "OUTPUT": {key: {"type": "Timer"}}}

    of each input and output of a record, an enum or a table: its type as written, and a record
    input's default, which a Bundle socket has not."""
    if not isinstance(g, LoweredGraph):
        return None
    sides = {}
    for side, params in (("INPUT", g.params), ("OUTPUT", g.outputs)):
        sides[side] = {}
        for p in params:
            shape = getattr(p, "shape", None)
            if shape is None:
                continue
            kept = {"type": shape.name}
            if p.written_default is not None:
                kept["default"] = printer.expr(p.written_default)
            sides[side][p.key] = kept
    return {"types": [to_source(ast.File(types=[t])).rstrip("\n") for t in g.seen], **sides}


__all__ = ["Lowered", "LoweredGraph", "Shape", "ShapedParam", "interface", "lower", "module_types", "shape_of"]
