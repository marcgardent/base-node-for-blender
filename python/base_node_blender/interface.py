"""The interface of a graph as the text writes it: its params' defaults, bounds and options, its
panels, whether it is a material; and the options of a zone's or a bundle's items."""

from . import ir
from ._core import ast
from .schema import DATABLOCKS, IMPLICIT, MATERIAL, MATERIAL_OUTPUTS, NO_DEFAULT, RANGED
from .values import Lit

# The sockets whose value is a name, written bare when nothing of the graph is bound to it:
# a menu's item (`mode: Read`), a material (`material: Rust`, a graph of the text or of the file)
BARE_NAMES = ("Menu", "Material")

# Interface settings the text writes in their own way, not as options
WRITTEN_ELSEWHERE = {
    "name": "before the colon", "socket_type": "after the colon: x: Float",
    "bl_socket_idname": "with type and subtype", "default_value": "after =: x: Float = 1.0",
    "min_value": "with in: x: Float in 0.0..1.0", "max_value": "with in: x: Float in 0.0..1.0",
    "default_input": "after =: p: Vector = Position()", "dimensions": "from default size: (0.5, 0.5) (an output's: Vector(dimensions: 2))",
}


class InterfaceChecker:
    """Checks the header of `graph`. `error(at, message)` reports; `eval(e)` is the checker's value of
    a literal; `variant`: a module's graph checked again for another kind of tree."""

    def __init__(self, graph, error, eval, variant):
        self.g = graph
        self.error = error
        self.eval = eval
        self.variant = variant

    def material(self, graph):
        """A material's own tree: no input, and the Material Output's sockets as outputs."""
        g = self.g
        if not isinstance(graph.settings[MATERIAL], bool):
            self.error(g, f"setting '{MATERIAL}': true or false")
            return
        if not graph.settings[MATERIAL]:
            return
        if g.kind != "shader":
            self.error(g, f"only a shader graph is a material, not a {g.kind} graph")
            return
        if g.params:
            self.error(g.params[0], "a material takes no input: its values are written in its nodes")
        for o in g.outputs:
            wanted = MATERIAL_OUTPUTS.get(o.key)
            if wanted is None:
                self.error(o, f"'{o.key}' is not a Material Output socket; outputs: "
                              + ", ".join(f"{k}: {t}" for k, t in MATERIAL_OUTPUTS.items()))
            elif o.type != wanted:
                self.error(o, f"Material Output '{o.key}' is a {wanted}, not a {o.type}")


    def panels(self):
        """(ir panels, {(side, key): panel id}) from the panels of both lists, one per path of names."""
        found = {}  # path of names -> (ir.Panel, whether its settings were given)
        panel_of = {}

        def walk(items, side, path, parent):
            seen_panel = None
            names = set()
            for n, item in enumerate(items):
                if isinstance(item, ast.Param):
                    if seen_panel is not None:
                        self.error(item, f"'{item.name}' comes after panel '{seen_panel.name}': "
                                         "Blender places sockets before panels")
                    if parent is not None:
                        panel_of[(side, item.key)] = parent.id
                    self.toggle(item, side, parent, n)
                    continue
                seen_panel = item
                if item.name in names:
                    self.error(item, f"panel '{item.name}' written twice in the same list")
                    continue
                names.add(item.name)
                here = path + (item.name,)
                if here not in found:
                    panel = ir.Panel(f"p{len(found)}", item.name, parent.id if parent else None,
                                     line=item.line, col=item.col)
                    found[here] = (panel, False)
                panel, given = found[here]
                if item.options:
                    if given:
                        self.error(item, f"panel '{item.name}' settings given twice: "
                                         "define them once, in the first list where it appears")
                    else:
                        panel.options = self.literal_options(item.options, "setting")
                        found[here] = (panel, True)
                walk(item.items, side, here, panel)

        walk(self.g.tree("INPUT"), "INPUT", (), None)
        if not self.g.single_output:
            walk(self.g.tree("OUTPUT"), "OUTPUT", (), None)
        return [p for p, _given in found.values()], panel_of


    def toggle(self, p, side, panel, position):
        """`"Settings": Bool(is_panel_toggle: true)` turns its panel on and off, as Blender has it."""
        flag = next((a for a in p.options if a.name == "is_panel_toggle"), None)
        if flag is None or not (isinstance(flag.value, ast.Bool) and flag.value.value):
            return
        if side != "INPUT" or panel is None or p.type != "Bool":
            self.error(flag, "is_panel_toggle: must be a Bool input, the first in a panel")
        elif position != 0:
            self.error(flag, f"is_panel_toggle: toggle switch must be first in panel '{panel.name}'")
        elif p.name != panel.name:
            self.error(flag, f"is_panel_toggle: toggle switch must match panel name '{panel.name}'")


    def literal_options(self, items, what):
        """{name: value} of `(name: value, …)` settings, each a plain value: Blender checks the names."""
        found = {}
        for a in items:
            if a.name in found:
                self.error(a, f"{what} '{a.name}' given twice")
                continue
            value = self.option_value(a, what)
            if value is not None:
                found[a.name] = value
        return found


    def defaults(self):
        """{input key: {"value", "min", "max", "implicit"}} from `name: Type = default in lo..hi`."""
        for o in self.g.outputs:
            if o.default is not None or o.range is not None:
                self.error(o, f"output '{o.name}' has no default value or range")
        out = {}
        for p in self.g.params:
            spec = {}
            d = p.default
            if isinstance(d, ast.Call) and d.name in IMPLICIT:
                mode, wanted = IMPLICIT[d.name]
                if d.args:
                    self.error(d, f"{d.name}() default value does not take arguments")
                elif self.g.kind != "geometry":
                    # A field taken from the context: geometry trees have them, the others not.
                    # A module's graph built for another tree has none: its callers give the value
                    if not self.variant:
                        self.error(d, f"{d.name}() default value only applies in a geometry tree")
                elif p.type != wanted:
                    self.error(d, f"{d.name}() default value only applies to a {wanted} input")
                else:
                    spec["implicit"] = mode
            elif d is not None:
                value = self.default_value(p, d)
                if value is not None:
                    spec["value"] = value
            if p.range is not None:
                bounds = self.bounds(p)
                if bounds is not None:
                    spec.update((k, v) for k, v in zip(("min", "max"), bounds) if v is not None)
            if spec:
                out[p.key] = spec
        return out


    def options(self):
        """{(side, name): {property: value}} from `x: Float(subtype: FACTOR, …)`.

        The property names are Blender's, checked by the builder; here only their values are."""
        out = {}
        for side, params in (("INPUT", self.g.params), ("OUTPUT", self.g.outputs)):
            for p in params:
                found = {}
                for a in p.options:
                    # An output has no default to give its size: its dimensions are an option
                    if a.name in WRITTEN_ELSEWHERE and not (side == "OUTPUT" and a.name == "dimensions"):
                        self.error(a, f"{a.name} is written {WRITTEN_ELSEWHERE[a.name]}")
                        continue
                    if a.name in found:
                        self.error(a, f"option '{a.name}' given twice")
                        continue
                    value = self.option_value(a)
                    if value is not None:
                        found[a.name] = value
                if found:
                    out[(side, p.key)] = found
        return out


    def option_value(self, a, what="option"):
        """The value of `option: value`, a literal or an enum name; None after an error."""
        v = a.value
        if isinstance(v, ast.Ref):
            return v.name
        if isinstance(v, (ast.Number, ast.String, ast.Bool, ast.Neg)) and isinstance(self.eval(v), Lit):
            return self.eval(v).value
        self.error(a, f"{what} '{a.name}': expected number, true/false, string, or enum value like FACTOR")
        return None


    def item_options(self, c, a):
        """{option: value} from `name(option: value): …`, by the item's Blender property names.

        The names are checked by the builder, against the item; here only the values are."""
        found = {}
        for o in a.options:
            if o.name in ("name", "socket_type", "data_type", "type"):
                self.error(o, f"{c.name}: item name and type must be written 'name: value'")
                continue
            if o.name in found:
                self.error(o, f"option '{o.name}' given twice")
                continue
            value = self.option_value(o)
            if value is not None:
                found[o.name] = value
        return found


    def default_value(self, p, d):
        t = p.type
        if t in NO_DEFAULT:
            self.error(d, f"a {t} input does not take a default value")
            return None
        if t in BARE_NAMES and isinstance(d, (ast.Ref, ast.String)):
            return d.name if isinstance(d, ast.Ref) else d.value
        if not isinstance(d, (ast.Number, ast.String, ast.Bool, ast.Tuple, ast.Neg)):
            self.error(d, f"default value for '{p.name}': expected number, tuple, true/false, string"
                          f" or {', '.join(n + '()' for n in IMPLICIT)}")
            return None
        v = self.eval(d)
        if v is None:
            return None
        if t == "Float" and v.type in ("Int", "Float"):
            return float(v.value)
        if t in ("Int", "Bool") and v.type == t:
            return v.value
        # A Vector of 2 or 4 numbers sets the socket's dimensions
        if t == "Vector" and isinstance(v.value, tuple) or t == "Rotation" and v.type == "Vector" and len(v.value) == 3:
            return v.value
        if t == "Color" and v.type in ("Vector", "Color") and len(v.value) in (3, 4):
            return v.value
        if (t == "String" or t in DATABLOCKS) and v.type == "String":
            return v.value
        self.error(d, f"default value of type {v.type} for a {t} input")
        return None


    def bounds(self, p):
        at = p.range[0] or p.range[1]
        if p.type not in RANGED:
            self.error(at, f"a {p.type} input does not take bounds; bounds apply to: {', '.join(sorted(RANGED))}")
            return None
        values = []
        for b in p.range:
            if b is None:
                values.append(None)
                continue
            v = self.eval(b) if isinstance(b, (ast.Number, ast.Neg)) else None
            if not (isinstance(v, Lit) and v.type in ("Int", "Float")) or p.type == "Int" and v.type != "Int":
                self.error(b, f"bound for '{p.name}': expected a{'n integer' if p.type == 'Int' else ''} number")
                return None
            values.append(v.value if p.type == "Int" else float(v.value))
        if None not in values and values[0] > values[1]:
            self.error(at, f"bounds for '{p.name}': min exceeds max")
            return None
        return tuple(values)

