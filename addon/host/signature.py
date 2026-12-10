"""A tree's interface and settings -> the header of its graph: Params, Panels, tree settings."""

from ..lang import ast
from ..blender.schema import DEPRECATED, IMPLICIT, MATERIAL, MATERIAL_OUTPUTS, TYPES, key, snake
from . import outputs as material_outputs
from .literals import bare_name, enum_literal, number, option_literal, same
from .schema import (DEPRECATION, PANEL_OPTIONS, TREE_FLAGS, fresh_item, fresh_options, option_names, root_panel,
                     same_option, snapshot, socket_keys)

IMPLICIT_CALLS = {mode: name for name, (mode, _type) in IMPLICIT.items()}
INTERFACE_TYPES = {v: k for k, v in TYPES.items()}
FIRST_OPTIONS = {"is_panel_toggle": 0, "dimensions": 1, "subtype": 2, "description": 3}


class Signature:
    """Reads the header of a tree's graph. `material` is the material owning the tree, or None;
    `called` whether another graph of the text calls it; `warn(message)` reports what the text
    cannot hold."""

    def __init__(self, tree, material, called, warn):
        self.tree = tree
        self.material = material
        self.called = called
        self.warn = warn

    def interface_params(self):
        """{(side, interface socket identifier): its Param}: an input and an output may share an
        identifier."""
        written = {}
        for io in ("INPUT", "OUTPUT"):
            for item in self.tree.interface.items_tree:
                if item.item_type == "SOCKET" and item.in_out == io:
                    p = self.param(item)
                    written[(io, item.identifier)] = self.defaults(p, item) if io == "INPUT" else p
            for ident, k in socket_keys(self.tree, io).items():
                if k != key(written[(io, ident)].name):
                    written[(io, ident)].alias = k
        return written

    def param(self, item):
        type = INTERFACE_TYPES.get(item.socket_type)
        if type is None:
            type = item.socket_type.removeprefix("NodeSocket")
            self.warn(f"unknown interface socket type {item.socket_type}")
        p = ast.Param(item.name, type, 0, 0)
        fresh = fresh_options(item.socket_type, item.in_out, self.tree.bl_idname)
        # The subtype and the description first, as one reads them; then Blender's order
        for option in sorted(option_names(item), key=lambda o: FIRST_OPTIONS.get(o, len(FIRST_OPTIONS))):
            value = getattr(item, option)
            if option in fresh and not same_option(option, value, fresh[option]):
                p.options.append(ast.Arg(option, option_literal(item, option, value), 0, 0))
        return p

    def defaults(self, p, item):
        """The default, bounds and implicit field of an input, when they differ from a new socket's."""
        fresh = fresh_item(item.socket_type, self.tree.bl_idname)
        if "default_input" in fresh and item.default_input != fresh["default_input"]:
            call = IMPLICIT_CALLS.get(item.default_input)
            if call is not None and IMPLICIT[call][1] == p.type:
                p.default = ast.Call(call, [], 0, 0)
            else:
                self.warn(f"input '{item.name}': implicit value {item.default_input} not exported")
        elif "default_value" in fresh and not same(snapshot(item), fresh["default_value"]):
            p.default = self.default_literal(item, p.type)
        if "min_value" in fresh:
            bounds = [None if bounded(v, f) else ast.Number(int(v), True, 0, 0) if p.type == "Int" else number(v)
                      for v, f in ((item.min_value, fresh["min_value"]), (item.max_value, fresh["max_value"]))]
            if bounds != [None, None]:
                p.range = tuple(bounds)
        return p

    def default_literal(self, item, type):
        value = snapshot(item)
        if type == "Float":
            return number(value)
        if type == "Int":
            return ast.Number(int(value), True, 0, 0)
        if type == "Bool":
            return ast.Bool(bool(value), 0, 0)
        if type in ("Vector", "Rotation", "Color") and isinstance(value, tuple):
            if type == "Color" and len(value) == 4 and same(value[3], 1.0):
                value = value[:3]
            return ast.Tuple([number(v) for v in value], 0, 0)
        if type == "Menu":
            return enum_literal(value)
        if type == "Material" and value:
            return bare_name(value)
        if isinstance(value, str):
            return ast.String(value, 0, 0)
        self.warn(f"default value of '{item.name}' ({type}) not exported")
        return None

    def interface(self, written):
        """(inputs, outputs) as the header writes them: Params, and Panels around them.

        A panel goes in the inputs when it holds inputs, or holds nothing, or when a panel
        after it there does: the order of the panels is the inputs', then the outputs'.
        Its settings go where it is written first."""
        given = set()

        def holds(panel, io):
            return any(c.item_type == "SOCKET" and c.in_out == io or c.item_type == "PANEL" and holds(c, io)
                       for c in panel.interface_items)

        def items(panel, io):
            out = [written[(io, c.identifier)] for c in panel.interface_items
                   if c.item_type == "SOCKET" and c.in_out == io]
            subs = [c for c in panel.interface_items if c.item_type == "PANEL"]
            if io == "INPUT":
                wanted = [c for c in subs if holds(c, "INPUT") or not holds(c, "OUTPUT")]
                last = subs.index(wanted[-1]) if wanted else -1
                subs = subs[:last + 1]
            else:
                subs = [c for c in subs if holds(c, "OUTPUT")]
            for c in subs:
                out.append(ast.Panel(c.name, items(c, io), 0, 0, self.panel_options(c, given)))
            return out

        root = root_panel(self.tree)
        if root is None:
            return [], []
        return items(root, "INPUT"), items(root, "OUTPUT")

    def panel_options(self, panel, given):
        # A panel of Blender 4.5 has no identifier: its persistent_uid is as unique
        key = getattr(panel, "identifier", None) or panel.persistent_uid
        if key in given:
            return []
        given.add(key)
        out = []
        for option, fresh in PANEL_OPTIONS.items():
            value = getattr(panel, option)
            if value != fresh:
                out.append(ast.Arg(option, option_literal(panel, option, value), 0, 0))
        return out

    def settings(self, incoming):
        """`geometry(is_tool: true) graph …`: the tree's settings that differ from a new tree's.

        is_modifier only when the builder would decide otherwise: it makes a modifier of a
        graph nobody calls whose first input and output are geometries."""
        if self.material is not None:
            out = self.material_output(incoming)[0]
            # The render engine its Material Output is for, when not every one
            target = [ast.Arg("target", ast.Ref(out.target, 0, 0), 0, 0)] if out and out.target != "ALL" else []
            return [ast.Arg(MATERIAL, ast.Bool(True, 0, 0), 0, 0)] + target
        tree = self.tree
        sockets = [i for i in tree.interface.items_tree if i.item_type == "SOCKET"]
        geometry_first = all(next((i.socket_type for i in sockets if i.in_out == io), None) == "NodeSocketGeometry"
                             for io in ("INPUT", "OUTPUT"))
        fresh = dict(TREE_FLAGS, is_modifier=geometry_first and not self.called)
        flags = [ast.Arg(f, ast.Bool(getattr(tree, f), 0, 0), 0, 0) for f in TREE_FLAGS
                 if hasattr(tree, f) and getattr(tree, f) != fresh[f]]
        # What the text said of the group's leaving, kept on it by the builder
        said = tree.get(DEPRECATION)
        if isinstance(said, str):
            value = ast.String(said, 0, 0) if said else ast.Bool(True, 0, 0)
            flags.append(ast.Arg(DEPRECATED, value, 0, 0))
        return flags

    def material_output(self, incoming):
        """(the Material Output the return stands for, the outputs it writes): its linked
        sockets, by key. The active one for every render engine first."""
        outs = [n for n in self.tree.nodes if n.bl_idname == material_outputs.MATERIAL_OUTPUT]
        out = next((n for n in outs if n.is_active_output and n.target == "ALL"), None) \
            or next((n for n in outs if n.is_active_output), outs[0] if outs else None)
        if out is None:
            return None, []
        linked = incoming.get(out.name, {})
        found = [ast.Param(snake(s.name), MATERIAL_OUTPUTS[snake(s.name)], 0, 0) for s in out.inputs
                 if snake(s.name) in MATERIAL_OUTPUTS and linked.get(s.identifier)]
        return out, found


def bounded(value, fresh):
    """No bound written: the new socket's, bit for bit."""
    return same(value, fresh)
