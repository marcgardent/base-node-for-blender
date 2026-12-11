"""Tree → Text's records, enums, `with` and `match`: the other way round from records.lower.

A tree read back is first a text of what Blender holds: Bundles, Separate Bundles, Store Bundle Items,
Ints and Index Switches. The host keeps beside each tree it builds what the tree cannot say of itself
(records.interface): the records and enums its text saw, and which of its inputs and outputs were of
a record, an enum or a table. `lift` gives the text its types again, by the shapes records.lower
builds:

- an input or an output kept as a record, an enum or a table takes its type back; an enum's default
  is its case again (`Easing.Smooth`), and the range and the description of its cases, which the
  lowering gave it, go; a record input takes back the default its calls built;
- a Separate Bundle of a record reads its fields: `timer.left`;
- Store Bundle Items of a record's fields are a `with`, those chained on one value one `with`;
- a Combine Bundle of a record's fields is the record, `Timer(left: 0.5)`, a field that holds its
  default left out; of an enum's case and its fields, the case: `Command::Spawn(at: p)`, `Command.Quit`;
- an Int literal given where an enum is expected is its case, `Easing.In`;
- an Index Switch on an enum, one item per case, is a `match`; a value two cases or more share is its
  `_`;
- on a table (`Geometry(record: Enemy)`), a Store Named Attribute of a column is a `with`, and a Named
  Attribute of a column is a read of it (`enemies.hp`) where one table in scope has that column;
- a call leaves out a record input given its default, which the call built;
- a Repeat or Simulation zone's state takes the record of its value, and its body reads it as one.

What matches no record nor enum stays as it is: a Bundle made by hand is a Bundle. Every rewrite is
one the lowering undoes into the same nodes, so the text builds the tree it was read from.
"""

from __future__ import annotations

import copy

from . import records
from ._core import ast, key, parse, printer
from .schema import ITEM_TYPES

SEPARATE, COMBINE, STORE = "SeparateBundle", "CombineBundle", "StoreBundleItem"
SWITCH, READ, WRITE = "IndexSwitch", "NamedAttribute", "StoreNamedAttribute"
# The data type a node has when its call writes none
DEFAULT_ITEM, DEFAULT_ATTRIBUTE = "FLOAT", "FLOAT"


def lift(file, kept, callees, brought=(), rewritten=None):
    """`file`, as Tree → Text read it, with its records and enums written back, in place; returns it.

    `kept` is {id of a graph of the file: records.interface of its tree, its sockets by key}, with
    "outputs", the keys of all its outputs; `callees` the same of each group a call names, by the key
    of that name; `brought` the names of the types the file's uses bring, not declared again.
    `rewritten`, a dict when given, gets {id of an expression replaced: (it, what replaces it)}, by
    which the .bnl finds the node of an expression."""
    scope = _Scope([t for info in list(kept.values()) + list(callees.values()) for t in info.get("types", [])])
    if not scope.decls:
        return file
    found = set()
    for g in file.graphs:
        info = kept.get(id(g))
        _Graph(scope, g, info or {}, callees, rewritten if rewritten is not None else {}).lift()
        found |= _named(g, scope)
    wanted = scope.closure(found)
    file.types = [_unplaced(d) for d in scope.decls.values() if d.name in wanted and d.name not in brought]
    return file


class _Scope:
    """The records and enums the trees kept, by name: the first one kept of a name."""

    def __init__(self, texts):
        self.decls = {}
        for text in texts:
            try:
                types = parse(text).types
            except Exception:
                continue  # a type this core cannot read: what it is about stays a Bundle
            for t in types:
                self.decls.setdefault(t.name, t)

    def find(self, name):
        if name in self.decls:
            return self.decls[name]
        return self.decls.get(name.rsplit("::", 1)[1]) if "::" in name else None

    def shape(self, type_name, options=()):
        """The Shape of a written type, None for a type of Blender."""
        if type_name == "Geometry":
            table = next((o for o in options if o.name == records.TABLE_OPTION), None)
            decl = self.find(table.value.name) if table is not None and isinstance(table.value, ast.Ref) else None
            return records.Shape("table", decl) if isinstance(decl, ast.RecordType) else None
        decl = self.find(type_name)
        return records.shape_of(decl) if decl is not None else None

    def blender_type(self, f):
        s = self.shape(f.type, f.options)
        return s.blender_type if s is not None else f.type

    def closure(self, names):
        """The names and those of the types their fields are of."""
        out, todo = set(), list(names)
        while todo:
            name = todo.pop()
            decl = self.decls.get(name)
            if decl is None or name in out:
                continue
            out.add(name)
            params = decl.fields if isinstance(decl, ast.RecordType) else \
                [f for c in decl.cases for f in c.fields or []]
            for f in params:
                todo.append(f.type)
                todo += [o.value.name for o in f.options if o.name == records.TABLE_OPTION
                         and isinstance(o.value, ast.Ref)]
        return out


class _Outputs:
    """The shapes of the outputs of a node with several: a graph's call, a zone; by key, in order."""

    def __init__(self, by_key):
        self.by_key = by_key

    def single(self):
        """(key, Shape) of its one output, else None."""
        return next(iter(self.by_key.items())) if len(self.by_key) == 1 else None


class _Graph:
    """One graph's signature and body, lifted."""

    def __init__(self, scope, g, kept, callees, rewritten):
        self.scope = scope
        self.g = g
        self.kept = kept
        self.callees = callees
        self.rewritten = rewritten
        self.env = {}  # name -> its Shape or _Outputs
        self.seps = {}  # name of a Separate Bundle of a name -> (that name's expression, its Shape)
        self.dropped = {}  # …-> the Separate Bundle's call, until its first field read stands for it

    def replaced(self, old, new):
        """`new`, an expression or (an expression, its shape), standing where `old` stood."""
        made = new[0] if isinstance(new, tuple) else new
        if old is not made:
            self.rewritten[id(old)] = (old, made)
        return new

    # Signature

    def lift(self):
        for p in self.g.params:
            self.env[p.key] = self.param(p, "INPUT")
        for o in self.g.outputs:
            self.param(o, "OUTPUT")
        self.single()
        self.block(self.g.body)

    def param(self, p, side):
        """The type a kept input or output takes back, and what the lowering added to it; its Shape."""
        info = self.kept.get(side, {}).get(p.key)
        written = _written(info)
        shape = self.scope.shape(written.type, written.options) if written is not None else None
        if shape is None or shape.blender_type != p.type:
            return None
        p.type = written.type
        p.options = [o for o in p.options if o.name != records.TABLE_OPTION] + \
            [o for o in written.options if o.name == records.TABLE_OPTION]
        if shape.kind == "enum":
            cases = shape.decl.cases
            p.options = [o for o in p.options if not (o.name == "description" and isinstance(o.value, ast.String)
                                                      and o.value.value == _description(shape.decl))]
            if p.range is not None and [_int(b) for b in p.range] == [0, len(cases) - 1]:
                p.range = None
            if p.default is not None:
                p.default = self.case(shape, p.default) or p.default
        elif shape.kind == "record" and side == "INPUT":
            p.default = written.default
        return shape

    def single(self):
        """`-> Button` again, for one output named as its type."""
        outs = self.g.outputs
        if self.g.single_output or len(outs) != 1 or outs[0].name != outs[0].type or outs[0].options \
                or self.g.output_tree is not None:
            return
        self.g.single_output = True
        for stmt in _returns(self.g.body):
            if isinstance(stmt.value, ast.Record) and len(stmt.value.fields) == 1:
                stmt.value = stmt.value.fields[0].value

    # Statements

    def block(self, body, outputs=None):
        kept = []
        for stmt in body:
            if isinstance(stmt, ast.Frame):
                self.block(stmt.body, outputs)
            elif isinstance(stmt, ast.Assign):
                if not self.assign(stmt):
                    continue
            elif isinstance(stmt, ast.Return):
                stmt.value = self.returned(stmt.value, outputs)
            kept.append(stmt)
        body[:] = kept

    def assign(self, stmt):
        """Lift a statement; False when it goes: a Separate Bundle of a name, read as its fields."""
        v = stmt.value
        sep = self.separation(v) if _is_call(v, SEPARATE) else None
        if sep is not None:
            subject, shape = sep
            if _is_name(subject):
                self.seps[stmt.name] = sep
                self.dropped[stmt.name] = v
                return False
            # Of a value that is no name: the name holds the record, its fields read from it
            stmt.value = self.replaced(v, subject)
            self.env[stmt.name] = shape
            return True
        if isinstance(v, ast.BodyCall):
            stmt.value, self.env[stmt.name] = self.zone(v)
        elif isinstance(v, ast.NamelessGraph):
            self.nameless(v)
            self.env[stmt.name] = None
        else:
            stmt.value, self.env[stmt.name] = self.value(v)
        self.seps.pop(stmt.name, None)
        return True

    def returned(self, value, outputs=None):
        """A return's value, each output's expected shape given: the graph's outputs by default."""
        wants = outputs if outputs is not None else {o.key: self.scope.shape(o.type, o.options)
                                                     for o in self.g.outputs}
        if isinstance(value, ast.Record):
            for f in value.fields:
                f.value = self.value(f.value, wants.get(key(f.name)))[0]
            return value
        want = next(iter(wants.values()), None) if len(wants) == 1 else None
        return self.value(value, want)[0]

    def zone(self, e):
        """A call with a body: its states take the shapes of their values, its body sees them."""
        states = {}
        for a in e.args:
            a.value, shape = self.value(a.value)
            if a.name is None:
                continue
            if isinstance(shape, records.Shape) and a.type is not None and a.type.type == shape.blender_type \
                    and shape.kind != "table":
                a.type.type = shape.name
            states[a.alias or key(a.name)] = shape
        saved = dict(self.env), dict(self.seps)
        self.env.update(states)
        self.block(e.body, states)
        self.env, self.seps = saved
        return e, _Outputs(states)

    def nameless(self, e):
        saved = dict(self.env), dict(self.seps)
        for p in e.params:
            self.env[p.key] = None
        self.block(e.body, {o.key: None for o in e.outputs})
        self.env, self.seps = saved

    # Expressions

    def value(self, e, want=None):
        """(the expression lifted, the Shape or _Outputs of its value, None for a type of Blender)."""
        if isinstance(e, ast.Number):
            case = self.case(want, e)
            return self.replaced(e, (case, want)) if case is not None else (e, None)
        if isinstance(e, ast.Ref):
            return e, self.env.get(e.name)
        if isinstance(e, ast.Member):
            return self.member(e)
        if isinstance(e, ast.Call):
            return self.call(e, want)
        if isinstance(e, ast.Pipe):
            return self.pipe(e)
        if isinstance(e, ast.Cond):
            e.cond = self.value(e.cond)[0]
            e.then, a = self.value(e.then, want)
            e.orelse, b = self.value(e.orelse, want)
            return e, a if a is not None else b
        if isinstance(e, ast.BinOp):
            e.left, a = self.value(e.left)
            e.right, b = self.value(e.right, a if e.op in ("==", "!=") else None)
            if e.op in ("==", "!=") and b is not None and a is None:
                e.left = self.value(e.left, b)[0]
            return e, None
        if isinstance(e, (ast.Neg, ast.Not)):
            e.value = self.value(e.value)[0]
            return e, None
        if isinstance(e, ast.Tuple):
            e.items = [self.value(x)[0] for x in e.items]
        if isinstance(e, ast.With):
            e.target, shape = self.value(e.target)
            return e, shape
        return e, None

    def case(self, want, e):
        """`Easing.In` for the Int literal of its index where an enum is expected, else None."""
        if not isinstance(want, records.Shape) or want.kind != "enum" or not isinstance(e, ast.Number) \
                or e.value != int(e.value) or not 0 <= e.value < len(want.decl.cases):
            return None
        return ast.Member(ast.Ref(want.decl.name, 0, 0), want.decl.cases[int(e.value)].name, 0, 0)

    def member(self, e):
        t = e.target
        if isinstance(t, ast.Ref) and t.name in self.seps:
            subject, shape = self.seps[t.name]
            read = self.replaced(e, self.field(copy.deepcopy(subject), shape, e.socket))
            if t.name in self.dropped:
                self.replaced(self.dropped.pop(t.name), read)
            return read
        if _is_call(t, SEPARATE):
            sep = self.separation(t)
            if sep is not None:
                return self.replaced(t, self.field(sep[0], sep[1], e.socket))
        if _is_call(t, READ) and e.socket == "attribute":
            column = self.column(t)
            if column is not None:
                return self.replaced(t, column)
        if isinstance(t, ast.Ref) and t.name not in self.env and isinstance(self.scope.find(t.name), ast.EnumType):
            return e, records.shape_of(self.scope.find(t.name))  # a case, lifted already
        e.target, shape = self.value(t)
        if isinstance(shape, _Outputs):
            return e, shape.by_key.get(key(e.socket))
        if isinstance(shape, records.Shape) and shape.kind == "record":
            f = _field(shape.decl, e.socket)
            return e, self.scope.shape(f.type, f.options) if f is not None else None
        return e, None

    def field(self, subject, shape, name):
        """(`subject.name`, the shape of the field): a variant's `case` is its index, no field."""
        if shape.kind != "record":
            return ast.Member(subject, name, 0, 0), None
        f = _field(shape.decl, name)
        return ast.Member(subject, name, 0, 0), self.scope.shape(f.type, f.options)

    def separation(self, e):
        """(the value a Separate Bundle reads, its Shape) when its outputs are fields of a record of it
        (or the `case` of an enum with fields), else None. Of a zone of one state, that state."""
        if len(e.args) != 1 or e.args[0].name is not None or not e.outputs:
            return None
        subject, shape = self.value(e.args[0].value)
        e.args[0].value = subject
        if isinstance(shape, _Outputs) and shape.single() is not None:
            state, shape = shape.single()
            subject = ast.Member(subject, state, 0, 0)
        if not isinstance(shape, records.Shape):
            return None
        if shape.kind == "variant":
            return (subject, shape) if [o.name for o in e.outputs] == [records.CASE] else None
        if shape.kind != "record":
            return None
        for o in e.outputs:
            f = _field(shape.decl, o.name)
            if f is None or self.scope.blender_type(f) != o.type:
                return None
        return subject, shape

    def call(self, e, want):
        if e.name == SEPARATE and e.outputs and len(e.outputs) == 1:
            sep = self.separation(e)
            if sep is not None:
                return self.replaced(e, self.field(sep[0], sep[1], e.outputs[0].name))
        if e.name == STORE:
            return self.store(e)
        if e.name == COMBINE:
            return self.combine(e, want)
        if e.name == SWITCH:
            return self.switch(e, want)
        if e.name == WRITE:
            written = self.write(e, None)
            if written is not None:
                return written
        callee = self.callees.get(key(e.name))
        if callee is None:
            made = self.scope.find(e.name)
            self.generic(e)
            return e, records.shape_of(made) if made is not None else None  # a record or a case, lifted already
        inputs = callee.get("INPUT", {})
        args = []
        for a in e.args:
            written = _written(inputs.get(key(a.name))) if a.name is not None else None
            want = self.scope.shape(written.type, written.options) if written is not None else None
            a.value = self.value(a.value, want)[0]
            if written is not None and written.default is not None \
                    and printer.expr(a.value) == printer.expr(written.default):
                continue  # the default the call built
            args.append(a)
        e.args = args
        outs = {k: self.scope.shape(_written(v).type, _written(v).options)
                for k, v in callee.get("OUTPUT", {}).items()}
        every = callee.get("outputs", list(outs))
        if len(every) == 1:
            return e, outs.get(every[0])
        return e, _Outputs({k: outs.get(k) for k in every})

    def pipe(self, e):
        e.left, shape = self.value(e.left)
        if _is_call(e.call, WRITE):
            written = self.write(e.call, (e.left, shape))
            if written is not None:
                return self.replaced(e, written[0]), written[1]
        e.call, shape = self.value(e.call)
        return e, shape

    def store(self, e):
        """`b with (f: v)` for Store Bundle Items of the fields of a record."""
        args = _named_args(e, ("bundle", "path", "item"))
        if args is None:
            return self.generic(e)
        b, path, item = args
        target, shape = self.value(b.value)
        f = _field(shape.decl, path.value.value) if isinstance(shape, records.Shape) and shape.kind == "record" \
            and isinstance(path.value, ast.String) else None
        if f is None or _setting(e, DEFAULT_ITEM) != ITEM_TYPES.get(self.scope.blender_type(f)):
            b.value = target
            item.value = self.value(item.value)[0]
            return e, shape if f is not None else None
        v = self.value(item.value, self.scope.shape(f.type, f.options))[0]
        return self.replaced(e, _with(target, f.name, v)), shape

    def write(self, e, piped):
        """`t with (column: v)` for a Store Named Attribute of a column of a table on its points, else None."""
        args = list(e.args)
        if piped is None:
            if not args or args[0].name not in (None, "geometry"):
                return None
            target, shape = self.value(args[0].value)
            args[0].value = target
            args = args[1:]
        else:
            target, shape = piped
        given = {a.name: a for a in args}
        if not isinstance(shape, records.Shape) or shape.kind != "table" or set(given) != {"name", "value"} \
                or not isinstance(given["name"].value, ast.String):
            return None
        f = _field(shape.decl, given["name"].value.value)
        if f is None or _setting(e, DEFAULT_ATTRIBUTE) != _attribute_type(self.scope, f):
            return None
        v = self.value(given["value"].value, self.scope.shape(f.type, f.options))[0]
        return self.replaced(e, _with(target, f.name, v)), shape

    def column(self, e):
        """(`t.column`, its shape) for a Named Attribute of a column of the one table in scope that has
        it, else None."""
        name = next((a.value for a in e.args if a.name == "name"), None)
        if not isinstance(name, ast.String) or len(e.args) != 1:
            return None
        found = []
        for n, shape in self.env.items():
            if isinstance(shape, records.Shape) and shape.kind == "table":
                f = _field(shape.decl, name.value)
                if f is not None and _setting(e, DEFAULT_ATTRIBUTE) == _attribute_type(self.scope, f):
                    found.append((n, f))
        if len(found) != 1:
            return None
        n, f = found[0]
        return ast.Member(ast.Ref(n, 0, 0), f.name, 0, 0), self.scope.shape(f.type, f.options)

    def combine(self, e, want):
        """A record, or the case of an enum with fields, for a Combine Bundle of its fields in order."""
        if any(a.name is None for a in e.args):
            return self.generic(e)
        names = [key(a.name) for a in e.args]
        if isinstance(want, records.Shape) and want.kind in ("record", "variant"):
            decls = [want.decl]
        else:
            decls = list(self.scope.decls.values())
        made = [m for m in (self.made(d, names, e) for d in decls) if m is not None]
        if len(made) != 1:
            return self.generic(e)
        decl, params, case = made[0]
        shape = records.shape_of(decl)
        values = e.args[1:] if case is not None else e.args
        args = []
        for p, a in zip(params, values):
            v = self.value(a.value, self.scope.shape(p.type, p.options))[0]
            if p.default is not None and printer.expr(v) == printer.expr(p.default):
                continue
            args.append(ast.Arg(p.name, v, 0, 0))
        if case is None:
            return self.replaced(e, ast.Call(decl.name, args, 0, 0)), shape
        if case.fields is None:
            return self.replaced(e, ast.Member(ast.Ref(decl.name, 0, 0), case.name, 0, 0)), shape
        return self.replaced(e, ast.Call(f"{decl.name}::{case.name}", args, 0, 0)), shape

    def made(self, decl, names, e):
        """(decl, its fields, its case or None) when the Combine Bundle `e` makes a value of it, else None."""
        if isinstance(decl, ast.RecordType):
            params, case = decl.fields, None
        else:
            first = e.args[0].value if e.args else None
            if not names or names[0] != records.CASE or not isinstance(first, ast.Number) \
                    or not 0 <= first.value < len(decl.cases) or first.value != int(first.value) \
                    or records.shape_of(decl).kind != "variant":
                return None
            case = decl.cases[int(first.value)]
            params = case.fields or []
            names = names[1:]
        if names != [key(p.name) for p in params]:
            return None
        args = e.args[1:] if case is not None else e.args
        for p, a in zip(params, args):
            if a.type is not None and a.type.type != self.scope.blender_type(p):
                return None
        return decl, params, case

    def switch(self, e, want):
        """`match` for an Index Switch on an enum, one item per case."""
        if any(a.name is not None for a in e.args) or len(e.args) < 2:
            return self.generic(e)
        subject, shape = self.subject(e.args[0].value)
        values = e.args[1:]
        if not isinstance(shape, records.Shape) or shape.kind not in ("enum", "variant") \
                or len(values) != len(shape.decl.cases):
            e.args[0].value = subject
            for a in values:
                a.value = self.value(a.value, want)[0]
            return e, None
        found = None
        lifted = []
        for c, a in zip(shape.decl.cases, values):
            bindings = None
            v = a.value
            if shape.kind == "variant" and c.fields:
                v, bindings = _bound(v, subject, c)
            v, s = self.value(v, want)
            found = found if found is not None else s
            lifted.append((c.name, bindings, v))
        texts = [printer.expr(v) for _c, b, v in lifted]
        other = max(set(texts), key=lambda t: (texts.count(t), -texts.index(t)))
        fold = texts.count(other) > 1 and all(b is None for _c, b, v in lifted)
        cases = [ast.MatchCase(name, b, v, 0, 0) for (name, b, v), t in zip(lifted, texts) if not (fold and t == other)]
        if fold:
            cases.append(ast.MatchCase("_", None, lifted[texts.index(other)][2], 0, 0))
        return self.replaced(e, ast.Match(subject, cases, 0, 0)), found

    def subject(self, index):
        """(what a match chooses by, its Shape): the index of a plain enum, or the value of an enum with
        fields whose `case` the index reads."""
        if isinstance(index, ast.Member) and index.socket == records.CASE:
            t = index.target
            if isinstance(t, ast.Ref) and t.name in self.seps and self.seps[t.name][1].kind == "variant":
                return copy.deepcopy(self.seps[t.name][0]), self.seps[t.name][1]
            if _is_call(t, SEPARATE):
                sep = self.separation(t)
                if sep is not None and sep[1].kind == "variant":
                    return sep
        if _is_call(index, SEPARATE) and [o.name for o in index.outputs or []] == [records.CASE]:
            sep = self.separation(index)
            if sep is not None and sep[1].kind == "variant":
                return sep
        return self.value(index)

    def generic(self, e):
        for a in e.args:
            a.value = self.value(a.value)[0]
        return e, None


def _named(g, scope):
    """The names of the types a lifted graph writes."""
    found = set()

    def walk(o):
        if isinstance(o, list):
            for x in o:
                walk(x)
            return
        if isinstance(o, ast.Param):
            found.add(o.type)
            found.update(a.value.name for a in o.options if a.name == records.TABLE_OPTION
                         and isinstance(a.value, ast.Ref))
        elif isinstance(o, ast.Call):
            found.add(o.name.split("::")[0])
        elif isinstance(o, ast.Member) and isinstance(o.target, ast.Ref) \
                and isinstance(scope.decls.get(o.target.name), ast.EnumType):
            found.add(o.target.name)
        if hasattr(o, "__dataclass_fields__"):
            for f in o.__dataclass_fields__:
                walk(getattr(o, f))

    walk([g.params, g.outputs, g.body])
    return {n for n in found if n in scope.decls}


def _written(info):
    """The Param of a kept socket, its type and default as the text wrote them; None for none."""
    if not info or "type" not in info:
        return None
    default = f" = {info['default']}" if info.get("default") else ""
    try:
        return parse(f"record Kept(x: {info['type']}{default})").types[0].fields[0]
    except Exception:
        return None


def _description(decl):
    """The description records.lower gives an enum's socket: `Easing: 0 Linear, 1 Smooth`."""
    return f"{decl.name}: " + ", ".join(f"{i} {c.name}" for i, c in enumerate(decl.cases))


def _int(e):
    return int(e.value) if isinstance(e, ast.Number) and e.value == int(e.value) else None


def _returns(body):
    for stmt in body:
        if isinstance(stmt, ast.Return):
            yield stmt
        elif isinstance(stmt, ast.Frame):
            yield from _returns(stmt.body)


def _is_call(e, name):
    return isinstance(e, ast.Call) and e.name == name


def _is_name(e):
    """A name, or an output of a name: read again at each field, it builds nothing more."""
    return isinstance(e, ast.Ref) or isinstance(e, ast.Member) and _is_name(e.target)


def _field(decl, name):
    return next((f for f in decl.fields if key(f.name) == key(name)), None)


def _named_args(e, names):
    """The arguments of a call, in the order of `names`, when it gives each by name and nothing else."""
    given = {a.name: a for a in e.args}
    if len(given) != len(e.args) or set(given) != set(names):
        return None
    return [given[n] for n in names]


def _setting(e, default):
    """The data type a call's node is set to: its one setting, else the node's default."""
    if not e.settings:
        return default
    if len(e.settings) == 1 and e.settings[0].name is None and isinstance(e.settings[0].value, ast.Ref):
        return e.settings[0].value.name
    return None


def _attribute_type(scope, f):
    s = scope.shape(f.type, f.options)
    return "INT" if s is not None and s.kind == "enum" else records.ATTRIBUTE_TYPES.get(f.type)


def _with(target, name, value):
    """`target with (name: value)`, a field more of a `with` that does not change it yet."""
    if isinstance(target, ast.With) and all(key(a.name) != key(name) for a in target.fields):
        target.fields.append(ast.Arg(name, value, 0, 0))
        return target
    return ast.With(target, [ast.Arg(name, value, 0, 0)], 0, 0)


def _bound(value, subject, case):
    """(the value with each read of a field of the case from the subject named by the field, the names
    it binds, in the order of the case, or None when it binds none)."""
    text = printer.expr(subject)
    names = {key(f.name): f.name for f in case.fields}
    used = set()

    def walk(o):
        if isinstance(o, list):
            return [walk(x) for x in o]
        read = _read_field(o, text)
        if read is not None and key(read) in names:
            used.add(key(read))
            return ast.Ref(names[key(read)], 0, 0)
        if hasattr(o, "__dataclass_fields__"):
            for f in o.__dataclass_fields__:
                setattr(o, f, walk(getattr(o, f)))
        return o

    value = walk(value)
    bindings = [f.name for f in case.fields if key(f.name) in used]
    return value, bindings or None


def _read_field(o, subject_text):
    """The field `o` reads from the value printed `subject_text` with a Separate Bundle of it, else None."""
    if isinstance(o, ast.Member) and _is_call(o.target, SEPARATE):
        call, name = o.target, o.socket
    elif _is_call(o, SEPARATE) and o.outputs and len(o.outputs) == 1:
        call, name = o, o.outputs[0].name
    else:
        return None
    if len(call.args) != 1 or printer.expr(call.args[0].value) != subject_text:
        return None
    return name if any(p.name == name for p in call.outputs or []) else None


def _unplaced(decl):
    """A declaration of another text, placed before the graphs of this one."""
    decl = copy.deepcopy(decl)
    decl.line = decl.end = 0
    return decl


__all__ = ["lift"]
