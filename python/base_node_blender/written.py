"""What a value a text leaves out means: the default of the Blender that wrote the text.

    // @written blender@4.5

A text says what wrote it, with `@written`, a directive of the language (the core reads it); a text
of Blender says the version, major and minor. A value it leaves out, a setting or an input of a node
its call does not write, is then what a new node of that version holds, whatever Blender builds the
text: as a .blend keeps its meaning in a newer Blender. A text that says nothing, or that another
tool wrote, means the defaults of the Blender that builds it (spec/blender.md, 1.1).

The defaults of each version are targets/defaults/blender-<x.y>.json, written from what Blender
reports (targets.blender_defaults). The checker reads a text through `Written`, the schema of the
Blender at hand whose new nodes hold the settings of the text's version; `pin` then gives the checked
graphs the settings and the input values they leave out where that Blender holds others, and
`migrate` writes them into the text, to say it in another version.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache

from ._core import BnError, Diagnostic, read_head

# The name of Blender after `@written`, and a version of it as a text writes it: major and minor
HOST = "blender"
VERSION = re.compile(r"\d+\.\d+")
# How close two defaults are to be the same: the files round floats to 6 decimals
TOLERANCE = 1e-6


def refusal(value):
    """Why `value` is no version of Blender in `@written blender@<value>` (what follows
    `@written 'blender@<value>': `), None when it is one."""
    if VERSION.fullmatch(value):
        return None
    from .targets import blender

    m = VERSION.match(value)
    guess = m.group(0) if m else blender().versions[-1]
    return f"the version of Blender that wrote the text, major and minor: '{HOST}@{guess}'"


def blender_of(head, get, filename):
    """(version, diagnostics) of the `@written` of a head that read_head read: the version of Blender
    that wrote the text, None when it says none or another tool wrote it; an error at the version
    when Blender's is not major and minor."""
    written = head.written
    if written is None or written.host != HOST:
        return None, []
    why = refusal(written.version)
    if why is None:
        return written.version, []
    value, line, col = get("written")
    return None, [Diagnostic(filename, line, col + value.index("@") + 1,
                             f"@written '{HOST}@{written.version}': {why}", code="@written")]


def directive(source, filename="<text>"):
    """(version, line, col) of the `// @written blender@<version>` of a source, version None when it
    says none or another tool wrote it; line and col are where the directive's value is. Raises BnError
    at the directive when it is not `host@version`, or Blender's version is not major and minor."""
    head, get, diags = read_head(source, filename)
    _value, line, col = get("written")
    version, wrong = blender_of(head, get, filename)
    wrong = [d for d in diags if d.code == "@written"] + wrong
    if wrong:
        raise BnError(wrong)
    return version, line, col


def version_of(source, filename="<text>"):
    """The version of Blender a source says it was written with (`// @written blender@4.5`), None
    when it says none or another tool wrote it. Raises BnError at the directive when it is malformed."""
    return directive(source, filename)[0]


def _dir():
    from .targets import DEFAULTS, _dir as targets_dir

    root = targets_dir()
    return root / DEFAULTS if root is not None else None


def versions():
    """The versions of Blender there are defaults of, the oldest first."""
    d = _dir()
    found = [re.fullmatch(r"blender-(\d+\.\d+)", p.stem) for p in d.glob("blender-*.json")] if d else []
    return sorted((m.group(1) for m in found if m), key=lambda v: tuple(int(x) for x in v.split(".")))


def no_catalog(version):
    return (f"@written {HOST}@{version}: no catalog of Blender {version}'s defaults in this version of Base Node "
            f"(catalogs: {', '.join(versions()) or 'none'})")


@lru_cache(maxsize=None)
def defaults(version):
    """{kind: {node: {"settings": {name: value}, "inputs": {key: value}}}} of a version of Blender.
    Raises LookupError, with no_catalog's message, when this version of Base Node has none."""
    if version not in versions():
        raise LookupError(no_catalog(version))
    return json.loads((_dir() / f"blender-{version}.json").read_text(encoding="utf-8"))["trees"]


def check_version(source, filename, running):
    """Raise BnError at the `@written` of a source the Blender `running` (`"5.3"`) cannot build as its
    version means it: a version that is not `running` and that there are no defaults of."""
    version, line, col = directive(source, filename)
    if version is not None and version != running and version not in versions():
        raise BnError([Diagnostic(filename, line, col, no_catalog(version), code="@written")])


def same(a, b):
    """Two defaults that hold the same value, as the files keep them: floats to 6 decimals."""
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= TOLERANCE * max(1.0, abs(a), abs(b))
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def fits(value, sock):
    """Whether a default of the files goes into a socket: its type takes that kind of value."""
    if isinstance(value, bool):
        return sock.type == "Bool"
    if isinstance(value, int):
        return sock.type == "Int"
    if isinstance(value, float):
        return sock.type == "Float"
    if isinstance(value, list):
        return sock.type in ("Vector", "Color", "Rotation") and (not sock.size or sock.size == len(value))
    return isinstance(value, str) and sock.type in ("String", "Menu")


def allowed(spec, name, value):
    """Whether a node of `spec` takes `value` for its setting `name`: an enum value it has (Blender 5.0
    replaced the Sky Texture's NISHITA, as it does when it opens an older .blend)."""
    prop = spec.props.get(name) if spec is not None else None
    if prop is None:
        return False
    return (not prop.items or value in prop.items) if prop.kind == "ENUM" else True


def plain(value):
    """A value of a new node as the files write it: a list for a vector or a color."""
    if not isinstance(value, str) and hasattr(value, "__len__"):
        return [plain(v) for v in value]
    return value


def changed_settings(was, now_settings, now_spec):
    """{name: value} of the settings a new node of the text's version holds otherwise than the other
    Blender's, which takes that value: `was` is the node's entry in the defaults of that version,
    `now_settings` the settings of the other's new node."""
    return {name: value for name, value in was.get("settings", {}).items()
            if name in now_settings and not same(value, now_settings[name]) and allowed(now_spec, name, value)}


def changed_inputs(was, sockets, now_inputs, n):
    """[(Socket, value)] of the inputs an ir.Node `n` leaves out (no value, no link) whose default in the
    text's version (`was`, its entry there) is not the other Blender's (`now_inputs`, by key), each
    taken by its key when the value fits it."""
    linked = {ident for ident, _link in n.links}
    given = was.get("inputs", {})
    out = []
    for sock in sockets:
        if sock.identifier in n.values or sock.identifier in linked or sock.key not in given:
            continue
        value = given[sock.key]
        if sock.key in now_inputs and fits(value, sock) and not same(value, now_inputs[sock.key]):
            out.append((sock, value))
    return out


class Written:
    """The schema of the Blender at hand (`schema`) for a text written in `version`: a new node holds
    the settings it holds in that version, where that Blender takes them. What the checker reads, so
    that a setting left out types the node as it did there (a Switch of Blender 4.5 is a Geometry one).
    Every other question goes to `schema`. With no defaults of `version`, it is `schema`."""

    def __init__(self, schema, version):
        self.schema, self.version = schema, version
        try:
            self.table = defaults(version)
        except LookupError:
            self.table = {}
        self._settings = {}

    def __getattr__(self, name):
        return getattr(self.schema, name)

    def settings(self, kind, spec):
        """{name: value} of the settings of the text's version a new node of `spec` takes here."""
        k = (kind, spec.name)
        if k not in self._settings:
            was = self.table.get(kind, {}).get(spec.name)
            self._settings[k] = changed_settings(was, self.schema.defaults(kind, spec, {})[1], spec) if was else {}
        return self._settings[k]

    def sockets(self, kind, spec, props):
        return self.schema.sockets(kind, spec, {**self.settings(kind, spec), **props})

    def inputs(self, kind, spec, props):
        return new_inputs(self.schema, kind, spec, props)


def new_inputs(schema, kind, spec, props):
    """{key: value} of the inputs of a new node of `schema`'s Blender once `props` are set."""
    values = schema.defaults(kind, spec, props)[0]
    return {s.key: plain(values[s.identifier]) for s in schema.sockets(kind, spec, props)[0]
            if values.get(s.identifier) is not None}


def written_schema(schema, version):
    """The schema a text of `version` is checked with: `Written`, or `schema` itself when the text says
    no version or `schema` cannot tell its new nodes' values (no `defaults`)."""
    if version is None or not hasattr(schema, "defaults"):
        return schema
    return Written(schema, version)


def node_specs(schema, kind):
    """{bl_idname: NodeSpec} of the nodes of a kind of tree."""
    found = (schema.node(kind, name) for name in schema.node_names(kind))
    return {s.bl_idname: s for s in found if s is not None}


def leaves_out(written, kind, spec, n):
    """(settings, inputs) an ir.Node of a checked graph leaves out that the text's version holds
    otherwise: {name: value} its call does not write, then [(Socket, value)] of the sockets those
    settings make."""
    settings = {k: v for k, v in written.settings(kind, spec).items() if k not in n.props}
    props = {**settings, **n.props}
    was = written.table.get(kind, {}).get(spec.name, {})
    sockets = written.schema.sockets(kind, spec, props)[0]
    return settings, changed_inputs(was, sockets, written.inputs(kind, spec, props), n)


def pin(graphs, schema, running):
    """Give each checked graph the values its text leaves out, as the version it says it was written
    in holds them, where the Blender `running` (`"5.3"`) holds others: what the add-on builds.

    `schema` answers for that Blender (`defaults(kind, spec, props)`, as host/schema.py). A graph of a
    text that says no version, or says `running`, is left as it is. Raises LookupError, with
    no_catalog's message, for a version there are no defaults of."""
    specs = {}
    for g in graphs:
        version = getattr(g, "blender", None)
        if version is None or version == running:
            continue
        defaults(version)  # none: LookupError
        written = Written(schema, version)
        if g.kind not in specs:
            specs[g.kind] = node_specs(schema, g.kind)
        for n in g.nodes:
            spec = None if n.group is not None else specs[g.kind].get(n.bl_idname)
            if spec is None or spec.name not in written.table.get(g.kind, {}):
                continue  # a group, a zone, the graph's input or output
            settings, inputs = leaves_out(written, g.kind, spec, n)
            n.props.update(settings)
            for sock, value in inputs:
                n.values[sock.identifier] = tuple(value) if isinstance(value, list) else value


class Between:
    """What `leaves_out` reads to say a text of one version in another, both from their files: the
    settings and the inputs of a new node there (`to`), and the schema the text was checked with."""

    def __init__(self, schema, was, to, to_schema):
        self.schema, self.table, self.to, self.to_schema = schema, defaults(was), defaults(to), to_schema
        self._settings = {}

    def settings(self, kind, spec):
        k = (kind, spec.name)
        if k not in self._settings:
            was = self.table.get(kind, {}).get(spec.name)
            now = self.to.get(kind, {}).get(spec.name)
            now_spec = self.to_schema.node(kind, spec.name)
            self._settings[k] = (changed_settings(was, now.get("settings", {}), now_spec)
                                 if was and now and now_spec is not None else {})
        return self._settings[k]

    def inputs(self, kind, spec, props):
        now = self.to_schema.node(kind, spec.name)
        return new_inputs(self.to_schema, kind, now, props) if now is not None else {}


def literal(value, setting):
    """The ast of a default as a text writes it: an enum value bare when it reads back as a name."""
    from ._core import ast, is_word

    if isinstance(value, bool):
        return ast.Bool(value, 0, 0)
    if isinstance(value, int):
        return ast.Number(value, True, 0, 0)
    if isinstance(value, float):
        return ast.Number(value, False, 0, 0)
    if isinstance(value, list):
        return ast.Tuple([literal(v, False) for v in value], 0, 0)
    return ast.Ref(value, 0, 0) if setting and is_word(value) else ast.String(value, 0, 0)


def migrate(source, to, filename="<text>", was=None, load=None):
    """The source said in Blender `to` (`"5.3"`): each value it leaves out whose default differs
    between its version and `to` written with the value of its version, and its `// @written` saying
    `to`. Nothing written is removed or changed. `was` is the version of a text that says none.

    `load` finds the modules of its `use` lines, as compile_source's. Raises BnError: the text does not
    read, says no version and `was` is None, or a version there are no defaults of."""
    from . import compile_source
    from ._core import ast, printer, tokenize
    from .backend import BackendSchema

    said, line, col = directive(source, filename)
    other = read_head(source, filename)[0].written
    if said is None and other is not None:
        raise BnError([Diagnostic(filename, line, col, f"@written {other.host}@{other.version}: another tool "
                                                       "wrote the text; Blender's defaults are not its own", code="@written")])
    version = said or was
    if version is None:
        raise BnError([Diagnostic(filename, 1, 1, "@written: the text says no version of Blender; "
                                                  "say the one it was written with (--from 4.5)", code="@written")])
    for v, at in ((version, (line, col) if said else (1, 1)), (to, (1, 1))):
        if v not in versions():
            raise BnError([Diagnostic(filename, at[0], at[1], no_catalog(v), code="@written")])
    schema = BackendSchema(version)
    between = Between(schema, version, to, BackendSchema(to))
    graphs = compile_source(source, schema, filename, load)
    adds = {}  # (line, col) of a call -> ({setting: ast}, {input key: ast})
    for g in graphs:
        if g.module is not None:
            continue  # a module's: its own text says its version
        specs = node_specs(schema, g.kind)
        for n in g.nodes:
            spec = None if n.group is not None else specs.get(n.bl_idname)
            if spec is None or not isinstance(n.origin, ast.Call) or n.origin.name != spec.name:
                continue  # a group, a zone, a node a formula makes, which writes its own values
            settings, inputs = leaves_out(between, g.kind, spec, n)
            if settings or inputs:
                mine = adds.setdefault((n.origin.line, n.origin.col), ({}, {}))
                for name, value in settings.items():
                    mine[0].setdefault(name, literal(value, True))
                for sock, value in inputs:
                    mine[1].setdefault(sock.key, literal(value, False))
    p = printer.Printer()
    tokens = tokenize(source, filename)
    edits = []  # (line, col, text), inserted before the character at line and col
    for i, t in enumerate(tokens):
        if (t.line, t.col) not in adds or t.kind != "IDENT":
            continue
        settings, inputs = adds[(t.line, t.col)]
        j = i + 1
        if tokens[j].text == "<":
            j = _closing(tokens, j, "<", ">") + 1
        if settings:
            text = ", ".join(p.setting(ast.Setting(k, v, 0, 0)) for k, v in settings.items())
            if tokens[j].text == "[":
                close = _closing(tokens, j, "[", "]")
                edits.append((tokens[close].line, tokens[close].col, (", " if close > j + 1 else "") + text))
            else:
                edits.append((tokens[j].line, tokens[j].col, f"[{text}]"))
        if tokens[j].text == "[":
            j = _closing(tokens, j, "[", "]") + 1
        if inputs:
            close = _closing(tokens, j, "(", ")")
            text = ", ".join(p.arg(ast.Arg(k, v, 0, 0)) for k, v in inputs.items())
            edits.append((tokens[close].line, tokens[close].col, (", " if close > j + 1 else "") + text))
    lines = source.split("\n")
    for at_line, at_col, text in sorted(edits, reverse=True):
        row = lines[at_line - 1]
        lines[at_line - 1] = row[:at_col - 1] + text + row[at_col - 1:]
    return _with_version("\n".join(lines), to, said is not None, line)


def _closing(tokens, j, opening, closing):
    """The index of the token that closes the one at `j`."""
    depth = 0
    for k in range(j, len(tokens)):
        if tokens[k].text == opening:
            depth += 1
        elif tokens[k].text == closing:
            depth -= 1
            if depth == 0:
                return k
    raise ValueError(f"no '{closing}' closes line {tokens[j].line}")


def _with_version(source, version, said, line):
    """The source with its `// @written` saying `version` of Blender: the line rewritten, else one added
    at the top of its head."""
    lines = source.split("\n")
    if said:
        row = lines[line - 1]
        at = row.index("@written")
        lines[line - 1] = row[:at] + f"@written {HOST}@{version}"
        return "\n".join(lines)
    return f"// @written {HOST}@{version}\n" + source
