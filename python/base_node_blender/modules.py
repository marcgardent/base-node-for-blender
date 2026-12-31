"""A text and the modules it uses, checked: each module once, its graphs built for every kind of
tree and every type a call needs."""

import copy
import dataclasses
import itertools
from dataclasses import dataclass, replace

from . import records, sugar
from ._core import CHECK, BnError, Diagnostic, ast, parse
from .hints import short_list
from .lints import deprecated_calls, member_names, precision_warnings, unreturned_warnings
from .schema import TYPES, is_material, key
from .typecheck import GraphChecker, function_name, shown
from .written import version_of, written_schema


def check(file, schema, filename="<text>", load=None, warnings=None, blender=None):
    """Checked graphs, callees before callers, those of the modules first. Raises BnError.

    `load(name, source)` gives a module's (text, filename) for a `use`, or raises
    LookupError with the reason; without it, a `use` is an error. `warnings` is a list the
    warnings of a valid text are added to (see `deprecated_calls`): they stop nothing.
    `blender` is the version of Blender the text says it was written with (written.version_of): each
    graph keeps the one of its own text, a module's that of the module.
    """
    modules = Modules(schema, load)
    modules.written[None] = blender
    order = modules.check(file, filename).order
    if warnings is not None:
        warnings.extend(modules.warnings)
    return order


@dataclass
class Unit:
    """A checked file: its graphs by key, and every graph it needs, callees first."""
    graphs: dict  # key -> ast.Graph, its records and enums lowered (records.lower)
    order: list   # of ir.Graph, those of its own modules included
    types: dict = dataclasses.field(default_factory=dict)  # name -> the records and enums it declares


def variant_name(name, kind):
    """The node group a module's graph is built into for a tree of another kind: `bias (Compositor)`.
    Blender names node groups once for every kind of tree, so the variant needs a name of its own."""
    return f"{name} ({kind.capitalize()})"


def instance_name(name, types):
    """The node group a template is built into for its types: `attribute_or (Vector)`, `blend (Float, Color)`."""
    return f"{name} ({', '.join(types)})"


def specialize(g, types):
    """A copy of a template's ast.Graph with its type parameters replaced: `types` is {name: type}."""
    g = copy.deepcopy(g)
    g.type_params = []

    def walk(o):
        if isinstance(o, ast.Param) and o.type in types:
            o.type = types[o.type]
        if isinstance(o, (list, tuple)):
            for item in o:
                walk(item)
        elif dataclasses.is_dataclass(o):
            for f in dataclasses.fields(o):
                walk(getattr(o, f.name))
    walk(g)
    return g


class Modules:
    """Checks a file and the modules it uses, each module once."""

    def __init__(self, schema, load):
        self.schema = schema
        self.load = load
        self.done = {}  # (name, source) -> Unit
        self.units = {}  # id of a Use -> the Unit it loaded
        # id of a module's ast.Graph -> (module ident, what its graphs may call, filename, unsure)
        self.owners = {}
        self.variants = {}  # (module ident, graph key, kind) -> (ir.Graph or None, diagnostics)
        self.variant_graphs = {}  # name of a variant's group -> its ir.Graph
        self.collecting = []  # for each file being checked, the variants its graphs call
        self.warnings = []  # of the text checked, not of its modules: what a valid text should change
        # (filename, "arg" or "pipe", line, col) -> the name of the input a value by position goes to,
        # where a name is written (GraphChecker.by_name): what names.name_inputs writes. None: not kept
        self.fixes = None
        self.groups = {}  # id of an ast.Graph -> the node group it is built into, when not its name
        # (name, source) of a module, None for the text checked -> the version of Blender its text says
        # it was written with (`// @written blender@4.5`), None when it says none
        self.written = {}
        self.group_names = set()  # every node group name given so far

    def schema_of(self, ident):
        """The schema the graphs of a text are checked with, the text's (`ident` None) or a module's: its
        new nodes hold the settings of the version of Blender the text says it was written in."""
        return written_schema(self.schema, self.written.get(ident))

    def group_name(self, g):
        """The node group a graph is built into: its name, unless another graph took it first."""
        return self.groups.get(id(g), g.name)

    def name_groups(self, file, ident):
        """Give each graph of a file the node group it is built into. Blender names node groups once
        for the whole file, but a module's own uses are not the names of the text that uses it: the
        text's graphs keep their names, and a module's graph named like one already given (the text's
        `square` and the `square` of math, which planar2d uses) is built into `square (math)`."""
        for g in file.graphs:
            name = g.name
            if ident is not None and not is_material(g.settings):
                n = 1
                while name in self.group_names:
                    n += 1
                    name = f"{g.name} ({ident[0]})" if n == 2 else f"{g.name} ({ident[0]} {n - 1})"
                if name != g.name:
                    self.groups[id(g)] = name
            self.group_names.add(name)

    def check(self, file, filename, ident=None, stack=()):
        diags = []
        self.name_groups(file, ident)
        imported = self.imports(file, filename, stack, diags)
        file = self.lowered(file, filename, imported, diags)
        by_name = {}
        # Graphs are called by their key: "Smooth by Angle" is called as smooth_by_angle(...)
        for g in file.graphs:
            if key(g.name) in by_name:
                diags.append(Diagnostic(filename, g.line, g.col, f"graph '{key(g.name)}' defined twice", code=CHECK))
            elif key(g.name) in imported:
                diags.append(Diagnostic(filename, g.line, g.col, f"'{key(g.name)}' is defined here and imported from "
                                                                 f"{imported[key(g.name)][1].name}", code=CHECK))
            elif key(g.name) in sugar.FUNCS:
                # It would take every call of the function in the file, and of the files that use it
                diags.append(Diagnostic(filename, g.line, g.col, function_name(key(g.name)), code=CHECK))
            by_name[key(g.name)] = g
        callable_ = {k: g for k, (g, _u) in imported.items()} | by_name
        # A module that failed would make every call to it an unknown node too
        unsure = any(id(u) not in self.units for u in file.uses)
        if ident is not None:
            # A module's graphs may be built again in a tree of another kind, or for a template's types: see variant
            for g in file.graphs:
                self.owners[id(g)] = (ident, callable_, filename, unsure)
        variants = []
        self.collecting.append(variants)
        try:
            # A template is built for the types its calls give: checked here for each of its types
            graphs = [g for g in file.graphs if not g.type_params]
            own = check_graphs(graphs, by_name, callable_, self.schema_of(ident), filename, diags, unsure, self)
        finally:
            self.collecting.pop()
        for g in file.graphs:
            if g.type_params:
                self.check_template(g, callable_, filename, diags, unsure, self.schema_of(ident))
        if diags:
            raise BnError(diags)
        if ident is None:
            self.warnings += sorted(deprecated_calls(file.graphs, callable_, filename)
                                    + precision_warnings(file, filename) + unreturned_warnings(file, filename),
                                    key=lambda d: (d.line, d.col))
        for g in own:
            g.module = ident
            g.blender = self.written.get(ident)
        order = self.needed(file.uses, own + variants)
        seen = set()
        return Unit(by_name, [g for g in order + variants + own if not (g.name in seen or seen.add(g.name))],
                    records.module_types(file))

    def lowered(self, file, filename, imported, diags):
        """The file with its records, enums, `with` and `match` lowered, its graphs keeping the node
        groups name_groups gave them; the types a module declares come with every use of it."""
        types = [self.units[id(u)].types for u in file.uses if id(u) in self.units]
        bundles = self.schema.node("geometry", "StoreBundleItem") is not None
        before = len(diags)
        new = records.lower(file, filename, diags, {k: g for k, (g, _u) in imported.items()}, types, bundles)
        if len(diags) > before:
            # What a record or an enum would build is not known: checked, it would only say so again
            raise BnError(diags)
        for old, g in zip(file.graphs, new.graphs):
            if id(old) in self.groups:
                self.groups[id(g)] = self.groups.pop(id(old))
        return new

    def check_template(self, g, callable_, filename, diags, unsure, schema):
        """A template checked once for each of its types: an error of every type is written once,
        one of some types after the template and its types (`attribute_or<Matrix>: …`)."""
        ok = True
        seen = set()
        keys = {p.key for p in g.params} | {o.key for o in g.outputs}
        for t in g.type_params:
            def error(message):
                diags.append(Diagnostic(filename, t.line, t.col, message, code=CHECK))
            if t.name in TYPES:
                error(f"'{t.name}' is a type: name a type parameter otherwise, such as T")
                ok = False
            elif t.name in seen:
                error(f"type parameter '{t.name}' defined twice")
                ok = False
            elif t.name in keys:
                error(f"'{t.name}' is a type parameter and an input or output of '{key(g.name)}'")
                ok = False
            seen.add(t.name)
            for x in t.types:
                if x not in TYPES:
                    error(f"unknown type '{x}' in the constraint of {t.name}; expected: {', '.join(TYPES)}")
                    ok = False
        if not ok:
            return
        found = []  # (types, diagnostics) for each combination of types
        for types in itertools.product(*(list(dict.fromkeys(t.types)) for t in g.type_params)):
            mapping = dict(zip((t.name for t in g.type_params), types))
            local = []
            checker = GraphChecker(specialize(g, mapping), callable_, schema, filename, local,
                                   unsure=unsure, modules=self, type_args=mapping)
            # The groups its calls build while it is checked are not the text's: no caller needs them
            self.collecting.append([])
            try:
                checker.run()
            finally:
                self.collecting.pop()
            found.append((types, local))
        common = set.intersection(*({(d.line, d.col, d.message) for d in local} for _t, local in found))
        written = set()
        for types, local in found:
            for d in local:
                at = (d.line, d.col, d.message)
                if at in common:
                    if at not in written:
                        written.add(at)
                        diags.append(d)
                else:
                    diags.append(replace(d, message=f"{shown(key(g.name), types)}: {d.message}"))

    def variant(self, callee, kind, types=()):
        """(ir.Graph, diagnostics) of a module's graph built for a tree of `kind` and, for a template,
        for its `types`; or (None, why).

        Its body is checked again as a graph of that kind and those types: a graph of math nodes alone
        (Math, Map Range, Mix…) works in every tree. `why` is None when the graph is not a module's: a
        text calls its own graphs from their own kind of tree only, and its templates through a use
        only, for Tree → Text to write the call back from the group's tags.
        """
        owner = self.owners.get(id(callee))
        if owner is None:
            return None, None
        ident, callable_, filename, unsure = owner
        at = (ident, key(callee.name), tuple(types), kind)
        if at not in self.variants:
            # Being built: a call of the same graph inside it is a recursion
            self.variants[at] = (None, [Diagnostic(filename, callee.line, callee.col,
                                                   f"recursive call: '{shown(key(callee.name), types)}' "
                                                   "calls itself", code=CHECK)])
            mapping = dict(zip((t.name for t in callee.type_params), types))
            g = specialize(callee, mapping)
            g.kind = kind
            diags = []
            checker = GraphChecker(g, callable_, self.schema_of(ident), filename, diags, unsure=unsure, modules=self,
                                   type_args=mapping, variant=kind != callee.kind)
            made = checker.run()
            if made is None or diags:
                self.variants[at] = (None, diags or [Diagnostic(filename, callee.line, callee.col, "not built", code=CHECK)])
            else:
                group = self.group_name(callee)
                made.name = instance_name(group, types) if types else group
                if kind != callee.kind:
                    made.name = variant_name(made.name, kind)
                made.called_as = callee.name
                made.module = ident
                made.blender = self.written.get(ident)
                if types:
                    made.types = list(types)
                    made.type_inputs = [[i for i, p in enumerate(callee.params) if p.type == t.name]
                                        for t in callee.type_params]
                self.variants[at] = (made, [])
                self.variant_graphs[made.name] = made
        made, diags = self.variants[at]
        if made is not None and self.collecting:
            self.collect(made, self.collecting[-1])
        return made, diags

    def collect(self, g, into):
        """A variant into the list of the file calling it, after the variants it calls."""
        if g in into:
            return
        for n in g.nodes:
            callee = self.variant_graphs.get(n.group)
            if callee is not None and callee is not g:
                self.collect(callee, into)
        into.append(g)

    def imports(self, file, filename, stack, diags):
        """{key: (ast.Graph, its Use)} of the graphs the uses bring."""
        imported = {}
        names = set()
        for u in file.uses:
            def error(message):
                diags.append(Diagnostic(filename, u.line, u.col, message, code=CHECK))
            if u.name in names:
                error(f"module '{u.name}' imported twice: only one use per module")
                continue
            names.add(u.name)
            unit = self.unit(u, stack, error)
            if unit is None:
                continue
            self.units[id(u)] = unit
            wanted = u.names if u.names is not None else list(unit.graphs)
            for k in wanted:
                if k not in unit.graphs:
                    error(f"'{k}' is not in module {u.name}; graphs: {short_list(sorted(unit.graphs))}")
                elif is_material(unit.graphs[k].settings):
                    if u.names is not None:
                        error(f"'{k}' is a material: a use brings node groups only")
                    continue
                elif k in imported and imported[k][1].name != u.name:
                    error(f"'{k}' is in {imported[k][1].name} and in {u.name}: "
                          f"disambiguate with use {u.name} (…)")
                else:
                    imported[k] = (unit.graphs[k], u)

            # Register namespaced calls: <alias>::<func> and <name>::<func>, the graph by its key or by
            # its name, quoted when it is no identifier: `c2::parallel_contour_2d`, `c2::"parallel contour 2d"`
            prefixes = [getattr(u, "alias", None) or u.name] + ([u.name] if getattr(u, "alias", None) else [])
            for k, g in unit.graphs.items():
                if is_material(g.settings):
                    continue
                for prefix in prefixes:
                    for written in member_names(k, g):
                        imported[f"{prefix}::{written}"] = (g, u)
        return imported

    def unit(self, u, stack, error):
        ident = (u.name, u.source)
        if ident in stack:
            error("circular import: " + " -> ".join(n for n, _s in stack + (ident,)))
            return None
        if ident in self.done:
            return self.done[ident]
        if self.load is None:
            error("use: no module loader configured")
            return None
        try:
            text, filename = self.load(u.name, u.source)
        except LookupError as e:
            error(f"module '{u.name}': {e.args[0] if e.args else e}")
            return None
        try:
            self.written[ident] = version_of(text, filename)
            unit = self.check(parse(text, filename), filename, ident, stack + (ident,))
        except BnError as e:
            first, n = e.diagnostics[0], len(e.diagnostics)
            error(f"module '{u.name}': {first}" + (f" (+{n - 1} error(s))" if n > 1 else ""))
            return None
        self.done[ident] = unit
        return unit

    def needed(self, uses, callers):
        """The modules' graphs to build: a whole module, or the names listed, the graphs `callers`
        call by the module's name (`base::sq` beside `use base (un)`), and what they call."""
        called = {n.group for g in callers for n in g.nodes if n.group}
        out = []
        for u in uses:
            unit = self.units.get(id(u))
            if unit is None:
                continue
            if u.names is None:
                # A module's materials stay in it: a use brings node groups
                out += [g for g in unit.order if not is_material(g.settings)]
                continue
            by_ir = {g.name: g for g in unit.order}
            keep = set()
            todo = [self.group_name(unit.graphs[k]) for k in u.names if k in unit.graphs] + sorted(called & set(by_ir))
            while todo:
                name = todo.pop()
                if name in keep or name not in by_ir:
                    continue
                keep.add(name)
                todo += [n.group for n in by_ir[name].nodes if n.group]
            out += [g for g in unit.order if g.name in keep]
        return out


def check_graphs(graphs, by_name, callable_, schema, filename, diags, unsure=False, modules=None):
    """The file's own graphs, checked, callees before callers."""
    checked, calls = {}, {}
    for g in graphs:
        c = GraphChecker(g, callable_, schema, filename, diags, unsure=unsure, modules=modules)
        checked[key(g.name)] = c.run()
        calls[key(g.name)] = c.calls

    order = []
    state = {}

    def visit(name, via):
        if state.get(name) == "done":
            return
        if state.get(name) == "open":
            g = by_name[via]
            diags.append(Diagnostic(filename, g.line, g.col, f"recursive call: '{via}' calls '{name}'", code=CHECK))
            return
        state[name] = "open"
        for callee in calls.get(name, ()):
            visit(callee, name)
        state[name] = "done"
        if checked.get(name):
            order.append(checked[name])

    for g in graphs:
        visit(key(g.name), key(g.name))
    return order
