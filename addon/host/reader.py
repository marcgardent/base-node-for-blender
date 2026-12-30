"""Node group -> AST, the other way round from builder.py.

A node becomes a named statement when several links use it, when its
name was given by hand, when it sits in another frame than its user, when
nothing uses it (a viewer, a gizmo, a warning) or when it is shown otherwise
than a new node (`@look mute`); otherwise it is written inline where it is used. Frames become blocks
around their statements, reroutes are followed. What text cannot hold
yet is reported as warnings, never as a failed export.
"""

import re
from collections import Counter

import bpy

from ..blender import compile_source, parse, sugar
from ..blender.lift import lift
from ..lang import ast
from ..lang.names import is_bare
from ..lang.printer import quote, to_source
from ..blender.lints import float32
from ..blender.typecheck import (MIX_TYPES, SWITCH, SWITCH_PROP, SWITCH_VALUES, branches_type, infer_type,
                                switch_value_type)
from ..blender.node_settings import OUTPUT_PROPS, VALUE_PROPS, type_setting
from ..blender.ir import (CLOSURE_INPUT, CLOSURE_OUTPUT, FOREACH_INPUT, FOREACH_OUTPUT, REPEAT_INPUT, REPEAT_OUTPUT,
                       SIMULATION_INPUT, SIMULATION_OUTPUT, ZONE_INPUTS, ZONE_OUTPUTS)
from ..blender.schema import (CLOSURE_TO_LIST, COMBINE_BUNDLE, DATABLOCKS, EVALUATE_CLOSURE, FIELD_TYPES, IMPLICIT, ITEM_NODES, ITEM_TYPES, NO_VALUE,
                           CURVE, CURVES, RAMP, SEPARATE_BUNDLE, SIGNATURE_ITEMS,
                           SIGNATURE_NODES, by_position, enum_settings, input_key, key, snake)
from . import comments, modules, shapes, outputs as material_outputs
from .modules import graph_name, module_of, template_of
from .builder import LITERAL, running_version
from .framing import Framer, frame_name, frame_path, shared
from .literals import bare_name, enum_literal, number, option_literal, same
from .signature import Signature
from .wiring import SKIP, Wiring, resolve_links
from .schema import (SOCKET_TYPES, TREE_TYPES, BlenderSchema, implicit_field,
                     data_value, fresh_item, fresh_item_options, fresh_item_value,
                     item_option_names, prop_value, snapshot,
                     socket_keys, text_name, ui_name)

KINDS = {v: k for k, v in TREE_TYPES.items()}
GROUP_NODES = {"GeometryNodeGroup", "ShaderNodeGroup", "CompositorNodeGroup"}

# Zone inputs whose states may go by a key of their own, see states
STATE_INPUTS = {REPEAT_INPUT, SIMULATION_INPUT}

# Values of an assignment that hold a body of statements
ZONE_VALUES = ast.BODIES

# Kept for statements even when they hold their default
ALWAYS = {"operation"}

JOIN = "GeometryNodeJoinGeometry"
MATH, MIX, MIX_SHADER = "ShaderNodeMath", "ShaderNodeMix", "ShaderNodeMixShader"
# What a node works on, written first and unnamed, passed from call to call as a pipe:
# the geometry of a geometry tree, the image of a compositor's filter
SUBJECTS = {"geometry": "GEOMETRY", "compositor": "RGBA"}

# Input nodes that hold a constant: read as `size = 10`, always a statement of its own.
# The Blender property holding the value, or None when the node's output holds it
CONST_NODES = {"ShaderNodeValue": None, "FunctionNodeInputInt": "integer", "FunctionNodeInputBool": "boolean",
               "FunctionNodeInputVector": "vector", "FunctionNodeInputColor": "value",
               "FunctionNodeInputString": "string", "ShaderNodeRGB": None,
               "CompositorNodeRGB": None}

# Outputs of a zone's input node that its body reads by a name of their own
BODY_NAMES = {REPEAT_INPUT: {"Iteration": "iteration"}, SIMULATION_INPUT: {"Delta Time": "delta_time"},
              FOREACH_INPUT: {"Index": "index", "Element": "element"}, CLOSURE_INPUT: {}}
# Names the text gives the zone itself, or its items, otherwise
HEAD_NAMES = {REPEAT_INPUT: (), SIMULATION_INPUT: ("skip",), FOREACH_INPUT: ("domain", "selection"), CLOSURE_INPUT: ()}
# Sockets written to a zone item have no literal: an empty item is written by its type alone
NO_LITERAL = {"GEOMETRY", "MATRIX", "BUNDLE", "CLOSURE", "SHADER"}
FORMULA_NODES = {"ShaderNodeMath": "Math", "ShaderNodeVectorMath": "VectorMath", "FunctionNodeCompare": "Compare",
                 "FunctionNodeBooleanMath": "BooleanMath"}
COMPONENT = {"X": "x", "Y": "y", "Z": "z"}

ITEM_TYPE_NAMES = {v: k for k, v in ITEM_TYPES.items()}
# Where a node declared by the text keeps its items: (input items, output items), as the builder makes them
SIGNATURE_READ = {COMBINE_BUNDLE: ("bundle_items", None), SEPARATE_BUNDLE: (None, "bundle_items"),
                  EVALUATE_CLOSURE: ("input_items", "output_items"), CLOSURE_TO_LIST: (None, "list_items")}


def export_tree(tree, portable=False, name=None, readers=None):
    """(text, warnings) for a node group and every group it calls, callees first.

    `portable` writes a text that builds in any file: see read_tree. `name`, when given, is
    the name the text gives the tree's own graph. `readers`, a list when given, is filled as read_tree fills it.
    """
    holders = {}
    with BlenderSchema() as schema:
        file, warnings = read_tree(tree, schema, holders, portable, readers)
    if name is not None:
        file.graphs[-1].name = name  # callees first: the tree's own graph is the last one
    notes = comments.notes_of(tree)
    # The targets the text promised, kept with its tree: the tree promises nothing of its own; then the
    # Blender the tree is of, whose defaults the values the text leaves out are
    header = "".join(line + "\n" for line in notes.get("target", [])) + f"// @written blender@{running_version()}\n\n"
    head = "".join(line + "\n" for line in notes.get("head", []))
    uses = "".join(line + "\n" for line in notes.get("file", []))
    return (head + "\n" if head else "") + header + uses + comments.write(file, holders), warnings


def read_tree(tree, schema, holders=None, portable=False, readers=None):
    """(ast.File, warnings) for a node group and the groups it calls.

    `readers`, a list when given, is given (ast.Graph, its tree, its GraphReader) for each graph written:
    what the .bnl needs to tell which node each expression stands for (host/canvas.py).
    `holders`, when given, is filled with what holds the comments of each statement: see comments.write.
    `portable` writes only the uses another file finds too, those of the bundled standard library:
    the groups of any other module are written in the text, as the tree's own callees are.
    The records and enums the builder kept on the trees are written back (lift).
    """
    warnings = []
    graphs = {}
    order = []
    # A group another module built is written as a use of that module, not copied
    home = module_of(tree)
    uses = {}
    checked = {}  # group -> whether it reads as its module builds it

    decided = {}  # group -> the (name, source) of the use that writes it, None when the text holds it
    read = []  # (graph, its tree, its GraphReader), callees first

    def written_by(callee):
        if callee in decided:
            return decided[callee]
        module = module_of(callee)
        if module is not None and module != home and not as_built(callee, module, schema, checked):
            # Edited since its module built it: the text holds it, as it is
            module = None
        if module is not None and module != home and portable:
            shared = modules.shared(module)
            if shared is None and graph_name(callee) == callee.name:
                module = None
            else:
                if shared is None:
                    # Built for another kind of tree than its graph's: its text is the module's alone
                    warnings.append(f"{callee.name}: module '{module[0]}' is not in the standard library; "
                                    "the text builds only where it is found")
                module = shared or module
        decided[callee] = module if module != home else None
        return decided[callee]

    def visit(t, seen):
        if t in graphs or t in seen:
            return
        reader = GraphReader(t, schema, warnings)
        # The builder makes a modifier of a graph that no other one of the text calls
        reader.called = t is not tree
        # A call names a group the text holds by the group's own name, that of the graph the text
        # writes for it (`sdf circle (Shader)`), and one a use writes by the name of its module's graph
        reader.call_name = lambda callee: graph_name(callee) if written_by(callee) is not None else callee.name
        graph = reader.read()
        read.append((graph, t, reader))
        if holders is not None:
            holders.update(reader.holders)
        # The groups its nodes call are exported with it
        for callee in sorted(reader.callees, key=lambda c: c.name):
            module = written_by(callee)
            if module is not None:
                uses.setdefault(module, set()).add(key(graph_name(callee)))
            else:
                visit(callee, seen | {t})
        graphs[t] = graph
        order.append(graph)

    visit(tree, frozenset())
    file = ast.File(order, [ast.Use(name, sorted(names), source, 0, 0) for (name, source), names in uses.items()])
    lifted(file, read)
    if readers is not None:
        readers.extend(read)
    return file, warnings


def lifted(file, read):
    """The records and enums the builder kept on the trees read (shapes), written back in `file`; the
    expressions it replaces kept by each reader, for the .bnl to find their nodes."""
    kept = {id(graph): shapes.of(t) for graph, t, _reader in read}
    callees = {key(reader.call_name(c)): shapes.of(c) for _graph, _t, reader in read for c in reader.callees}
    kept = {k: v for k, v in kept.items() if v is not None}
    callees = {k: v for k, v in callees.items() if v is not None}
    if not kept and not callees:
        return
    rewritten = {}
    lift(file, kept, callees, shapes.brought(file.uses), rewritten)
    for _graph, _t, reader in read:
        reader.rewritten.update(rewritten)


def implicit_inputs(name, source, call, types):
    """[(input key, type)] of the module's graph `call` whose default is a field a geometry tree takes
    from the context (`p: Vector = Position()`), for the template's `types`; [] when it is not found."""
    try:
        text, filename = modules.load(name, source)
        graph = next((g for g in parse(text, filename).graphs if key(g.name) == call), None)
    except Exception:
        return []
    if graph is None:
        return []
    mapping = dict(zip((t.name for t in graph.type_params), types))
    return [(p.key, mapping.get(p.type, p.type)) for p in graph.params
            if isinstance(p.default, ast.Call) and p.default.name in IMPLICIT]


def as_built(group, module, schema, checked):
    """Whether a group a module built reads as the module builds it now: the text of the group against
    the text of the module's graph built afresh beside it, for the same kind of tree and the same
    types, both read as any tree is. A group edited in the file, or a module that changed or that is
    not found, is not: the text then writes the group as it is."""
    if group in checked:
        return checked[group]
    from .builder import Builder, mark, pin

    checked[group] = False
    # The stdlib's module is read where it is bundled, whatever path File > Import kept
    name, source = modules.shared(module) or module
    kind = KINDS.get(group.bl_idname)
    call = key(graph_name(group))
    template = template_of(group)
    types = f"<{', '.join(template[0])}>" if template else ""
    use = f"use {name} ({call})" + (f" from {quote(source)}" if source else "")
    # An input a geometry tree takes from the context (`p: Vector = Position()`) is given by the call
    # in any other tree: the probe gives it one of its own inputs
    given = implicit_inputs(name, source, call, template[0] if template else ())
    params = ", ".join(f"given_{k}: {t}" for k, t in given)
    args = ", ".join(f"{k}: given_{k}" for k, _t in given)
    probe = f"{use}\n\n{kind} graph probe({params}) -> () {{\n  x = {call}{types}({args})\n}}\n"
    try:
        graphs = compile_source(probe, schema, "probe.bn", modules.load, [])
        pin(graphs, schema, "probe.bn")
    except Exception:
        return False
    if not any(g.module is not None and g.name == group.name for g in graphs):
        return False
    builder = Builder("probe.bn", graphs, [])
    made, scratch = [], {}
    try:
        for g in graphs:
            if g.module is None:
                continue
            t = bpy.data.node_groups.new(f".base_node_check_{g.name}", TREE_TYPES[g.kind])
            made.append(t)
            scratch[g.name] = t
            builder.build(g, t, scratch)
            mark(t, g.module, g.called_as, g.types, g.type_inputs)
            t[modules.GRAPH] = g.called_as or g.name  # called by the name its group has
        checked[group] = graph_text(scratch[group.name], group.name, schema) == graph_text(group, group.name, schema)
    except Exception:
        checked[group] = False
    finally:
        bpy.data.batch_remove(made)
    return checked[group]


def graph_text(tree, name, schema):
    """The canonical text of one tree's graph, by `name`, without its comments."""
    reader = GraphReader(tree, schema, [])
    reader.called = True
    graph = reader.read()
    graph.name = name
    return to_source(ast.File([graph], []))


class GraphReader:
    def __init__(self, tree, schema, warnings):
        self.tree = tree
        self.schema = schema
        self.kind = KINDS.get(tree.bl_idname)
        # A material's own tree: written as `shader(material: true) graph`, by the material's name
        self.material = material_outputs.owner(tree) if self.kind == "shader" else None
        self.name = self.material.name if self.material is not None else tree.name
        self.warnings = warnings
        self.index = {n.name: i for i, n in enumerate(tree.nodes)}
        self.exprs = {}
        self.accesses = {}  # name of a Separate XYZ written as v.x -> the Member expressions it is
        # id of a node's expression -> (it, the one the text writes in its place): kept, so that no id is reused
        self.rewritten = {}
        self.chain_heads = set()  # ids of calls whose first argument is a geometry (or image) name
        self.aliases = {}  # node name -> the key of each of its items, see item_aliases
        self.called = False  # another graph of the text calls it
        self.shown = set()  # nodes whose look the text holds
        self.holders = {}  # id of an AST object -> (tree or node, slot prefix): see comments.write
        self.framer = Framer(tree, self.index, self.holders, self.warn)
        self.state_keys = {}  # repeat or simulate output name -> {state name: the key it goes by}
        self.outer = {}  # (zone input, socket) -> the key its body binds it to, see outer_names
        self.call_name = graph_name  # a called group -> the name its call gives, see read_tree

    def warn(self, message):
        self.warnings.append(f"{self.name}: {message}")

    def read(self):
        if self.kind is None:
            raise ValueError(f"{self.tree.name} is not a readable node tree")
        self.header = Signature(self.tree, self.material, self.called, self.warn)
        param_tree, output_tree = self.header.interface(self.header.interface_params())
        params, outputs = ast.flatten(param_tree), ast.flatten(output_tree)
        self.param_keys = [p.key for p in params]
        paneled = any(isinstance(i, ast.Panel) for i in output_tree)
        single = len(outputs) == 1 and outputs[0].name == outputs[0].type and not outputs[0].options and not paneled
        self.incoming = resolve_links(self.tree, self.warn)
        out, outputs, single = self.group_output(outputs, single)
        reached = self.reached(out)
        uses = self.count_uses(reached)
        self.inline_separates(reached, uses)
        self.bind(reached, out, uses)
        self.outer = self.outer_names(reached)
        graph = ast.Graph(self.kind, self.name, params, outputs, single, self.body(out, outputs, single), 0, 0)
        self.holders[id(graph)] = (self.tree, "")
        if any(isinstance(i, ast.Panel) for i in param_tree):
            graph.param_tree = param_tree
        if paneled:
            graph.output_tree = output_tree
        graph.settings = self.header.settings(self.incoming)
        if self.tree.description:
            graph.description = self.tree.description
        self.unwritten()
        return graph

    def group_output(self, outputs, single):
        """(the output node the graph returns through, its outputs, single): a material's Material
        Output, else the active Group Output; the other outputs are not written."""
        if self.material is not None:
            out, outputs = self.header.material_output(self.incoming)
            return out, outputs, False
        outs = [n for n in self.tree.nodes if n.bl_idname == "NodeGroupOutput"]
        out = next((n for n in outs if n.is_active_output), outs[0] if outs else None)
        others = [n for n in outs if n != out]
        if others:
            self.warn(f"{len(others)} inactive group output(s) not exported; "
                      "their inputs are still written")
        return out, outputs, single

    def reached(self, out):
        """The nodes the text writes: those `out` reaches, and those nothing uses (`roots`). A
        zone's output reaches its input even when no link joins them."""
        self.pairs = {n.paired_output.name: n for n in self.tree.nodes
                      if n.bl_idname in ZONE_INPUTS and n.paired_output is not None}
        wiring = Wiring(self.tree, self.incoming, self.pairs)
        self.roots = wiring.dead_roots(wiring.reach([out]))
        reached = wiring.reach([out] + self.roots)
        self.zone_of = wiring.zones(reached)
        self.callees = {n.node_tree for n in reached if n.bl_idname in GROUP_NODES and n.node_tree is not None}
        return reached

    def count_uses(self, reached):
        """{node name: how many links read it}; `self.user` gets the last node using each."""
        uses, self.user = {}, {}
        for n in reached:
            for links in self.incoming.get(n.name, {}).values():
                for src, _sock in links:
                    uses[src.name] = uses.get(src.name, 0) + 1
                    self.user[src.name] = n
        return uses

    def inline_separates(self, reached, uses):
        """A Separate XYZ of a vector, a color or an integer vector reads as v.x: it vanishes, and
        v is written once per component. The text makes one Separate XYZ per vector: a second one
        of the same vector stays a call."""
        self.separates = {}
        separated = set()
        for n in sorted(reached, key=lambda n: self.index[n.name]):
            vector = self.incoming.get(n.name, {}).get("Vector")
            source = vector and ("GI" if vector[0][0].bl_idname == "NodeGroupInput" else vector[0][0].name,
                                 vector[0][1].identifier)
            if n.bl_idname == "ShaderNodeSeparateXYZ" and vector \
                    and vector[0][1].type in ("VECTOR", "RGBA", "INT_VECTOR") and source not in separated \
                    and not self.hand_named(n) and not self.look(n) and comments.KEY not in n:
                separated.add(source)
                self.separates[n.name] = vector[0]
                src = vector[0][0].name
                uses[src] = uses.get(src, 0) + uses.get(n.name, 0) - 1

    def bind(self, reached, out, uses):
        """Name the nodes written as statements of their own, in `self.bound`; `self.taken` holds
        every name of the text."""
        taken = set(self.param_keys)
        for rout, rin in self.pairs.items():
            if rout in self.zone_of or any(n.name == rout for n in reached):
                taken.update(self.body_names(rin))
        self.taken = taken
        self.bound = {}
        for n in sorted(reached, key=lambda n: self.index[n.name]):
            if n.bl_idname in ("NodeGroupInput", "NodeGroupOutput", *ZONE_INPUTS) or n.name in self.separates \
                    or n == out:
                continue
            if n.bl_idname in ZONE_OUTPUTS or self.own_statement(n, uses):
                self.bound[n.name] = unique(self.binding_name(n), taken)

    def own_statement(self, n, uses):
        """Whether a node is a statement of its own rather than written inline where it is used:
        used more than once, named by hand, in another frame than its user (inline, it would land
        in its user's frame), a join in a join (inline it would melt into it: `a + b + c` is one
        node), unused, shown otherwise than a new node, a constant, or holding a comment. A constant
        the builder made for a literal (Builder.literal_node) is that literal again, in place."""
        used_by = self.user.get(n.name)
        while used_by is not None and used_by.name in self.separates:
            used_by = self.user.get(used_by.name)
        framed_apart = used_by is not None and frame_name(n) != frame_name(used_by)
        nested = used_by is not None and self.joins(n) and self.joins(used_by)
        in_place = n.get(LITERAL) and uses.get(n.name, 0) == 1
        return bool(uses.get(n.name, 0) > 1 or self.hand_named(n) or framed_apart or nested or n in self.roots
                    or self.look(n) or self.constant(n) is not None and not in_place or comments.KEY in n)

    def body(self, out, outputs, single):
        """The statements of the graph, framed, and its return: a tree with no Group Output node
        has none."""
        fields = self.return_fields(out, outputs)
        body = [(self.tree.nodes[name], self.assign(self.tree.nodes[name])) for name in self.statement_order(None)]
        if single and fields:
            value = fields[0][1]
        else:
            value = ast.Record([ast.Arg(n, v, 0, 0) for n, v in fields], 0, 0)
        if out is not None or self.material is not None:
            body.append((out, ast.Return(value, 0, 0, self.looked(out) if out is not None else None)))
        body = self.framer.framed(body)
        self.framer.continuations(body)
        self.framer.frame_comments(body)
        return body

    def return_fields(self, out, outputs):
        """(name, value) of each output the graph returns. A name two outputs share is no name: each
        goes by its key, the second by its alias. An output nothing feeds, which a shader group
        gives, is written when it is not the value a new output starts with."""
        if out is None:
            return []
        out_inputs = [s for s in out.inputs if s.type != "CUSTOM"]
        if self.material is not None:
            out_inputs = [s for s in out_inputs if snake(s.name) in {o.key for o in outputs}]
        shared = [o.name for o in outputs]
        fields = []
        for sock, o in zip(out_inputs, outputs):
            links = self.incoming.get(out.name, {}).get(sock.identifier)
            name = o.alias or (o.name if shared.count(o.name) == 1 else o.key)
            if links:
                fields.append((name, self.use(*links[0])))
            elif self.material is None:
                value = self.output_value(sock)
                if value is not None:
                    fields.append((name, value))
        return fields

    def unwritten(self):
        """Say what the text leaves out: how the nodes look."""
        # What `@ …` could not carry: the Group Input nodes, which the text has none of, and
        # the input nodes of zones, which have no statement of their own
        looks = {"": Counter(), "of Group Input ": Counter(), "of zone inputs ": Counter()}
        for n in self.tree.nodes:
            if n.bl_idname in SKIP or n.name in self.shown:
                continue
            if n.mute:
                self.warn(f"'{n.name}' is muted; text exports it as active")
            counts = looks["of Group Input " if n.bl_idname == "NodeGroupInput" else
                           "of zone inputs " if n.bl_idname in ZONE_INPUTS else ""]
            counts["label"] += bool(n.label)
            counts["color"] += n.use_custom_color
            counts["collapsed"] += n.hide
        lost = [n.name for n in self.tree.nodes if comments.KEY in n
                and n.bl_idname in comments.UNWRITTEN]
        if lost:
            self.warn(f"comments not exported, their nodes have no statement: {', '.join(sorted(lost))}")
        for what, counts in looks.items():
            if +counts:
                self.warn(f"appearance {what}not exported: " + ", ".join(f"{k} ({v})" for k, v in counts.items() if v))

    # Looks

    def look(self, node):
        """`@look label: "Label", color: teal, hide, mute` for a node shown otherwise than a new one, else None."""
        if node.bl_idname in ("NodeGroupInput", *ZONE_INPUTS):
            return None  # not a statement of the text
        label = node.label or None
        color = tuple(node.color) if node.use_custom_color else None
        flags = [f for f in ("hide", "mute") if getattr(node, f)]
        if label is None and color is None and not flags:
            return None
        return ast.Look(flags, 0, 0, label, color)

    def looked(self, node):
        """The look of a node as it is written, which the text then holds."""
        look = self.look(node)
        if look is not None:
            self.shown.add(node.name)
        return look

    def assign(self, node):
        # A zone's output shows its look on the return of its body
        look = None if node.bl_idname in ZONE_OUTPUTS else self.looked(node)
        return ast.Assign(self.bound[node.name], self.expr(node), 0, 0, look)

    def items(self, sockets):
        return [s for s in sockets if s.type != "CUSTOM"]

    def body_names(self, zin):
        """The names a zone's body sees from its input node: its own, then its items'."""
        fixed = BODY_NAMES[zin.bl_idname]
        return list(fixed.values()) + [key(s.name) for s in self.items(zin.outputs)[len(fixed):]]

    # Names

    def hand_named(self, node):
        if not is_bare(node.name) or node.name == NO_VALUE:
            return False
        # A node's name that is a node's or a function's would hide it: `ColorRamp`, Blender 2.8's
        # default name, is the call `ColorRamp(…)`
        if node.name in sugar.FUNCS or self.schema.node(self.kind, node.name) is not None:
            return False
        labels = {node.bl_label, bpy.app.translations.pgettext_data(node.bl_label)}
        return not any(re.fullmatch(re.escape(lb) + r"(\.\d+)?", node.name) for lb in labels)

    def binding_name(self, node):
        if self.hand_named(node):
            return node.name
        if node.bl_idname == FOREACH_OUTPUT:
            return "foreach_output"
        spec = self.spec(node)
        base = spec.name if spec else ui_name(node.bl_idname) or text_name(node.bl_idname)
        return snake(re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", base))

    def constant(self, node):
        """The literal a constant input node holds (`10`, `(1.0, 0.0, 0.0)`), else None."""
        # A 4D vector would read as a color
        if node.bl_idname not in CONST_NODES or node.bl_idname == "FunctionNodeInputVector" \
                and getattr(node, "vector_dimensions", 3) not in (2, 3):
            return None
        prop = CONST_NODES[node.bl_idname]
        value = node.outputs[0].default_value if prop is None else getattr(node, prop)
        if node.bl_idname == "ShaderNodeValue":
            return number(value)
        if node.bl_idname == "FunctionNodeInputInt":
            return ast.Number(int(value), True, 0, 0)
        if node.bl_idname == "FunctionNodeInputBool":
            return ast.Bool(bool(value), 0, 0)
        if node.bl_idname == "FunctionNodeInputString":
            return ast.String(value, 0, 0)
        return ast.Tuple([number(v) for v in value], 0, 0)

    def spec(self, node):
        return self.schema.node_of(self.kind, node.bl_idname)

    # Expressions

    def body_ref(self, node, sock):
        """The name a zone's body knows an output of its input node by: `iteration`, a state."""
        own = BODY_NAMES[node.bl_idname].get(sock.identifier)
        if own is None and node.bl_idname in STATE_INPUTS and node.paired_output is not None:
            own = self.states(node.paired_output).get(sock.name)
        return ast.Ref(own or key(sock.name), 0, 0)

    def body_namespace(self, zout):
        """Every name the body of a zone sees of its own."""
        names = set(self.body_names(self.pairs[zout]))
        node = self.tree.nodes[zout]
        if node.bl_idname in (REPEAT_OUTPUT, SIMULATION_OUTPUT):
            names |= set(self.states(node).values())
        return names

    def outer_names(self, reached):
        """{(zone input, socket identifier): key} for the names of a zone's body read inside a zone
        it holds that has a name of its own alike: the `iteration` of the outer repeat, read in the
        inner one. The outer body binds them to a key of their own, `iteration_2 = iteration`."""
        found = {}
        for n in sorted(reached, key=lambda n: self.index[n.name]):
            at = self.written_in(n)
            for links in self.incoming.get(n.name, {}).values():
                for src, sock in links:
                    if src.bl_idname not in BODY_NAMES or src.paired_output is None \
                            or (src.name, sock.identifier) in found:
                        continue
                    name, z = self.body_ref(src, sock).name, at
                    while z is not None and z != src.paired_output.name:
                        if name in self.body_namespace(z):
                            found[(src.name, sock.identifier)] = unique(name, self.taken)
                            break
                        z = self.zone_of.get(z)
        return found

    def written_in(self, node):
        """The zone whose body holds the text of a node's inputs (None: the graph's). A node used
        once and not bound is written in its user, which may sit in a zone it holds."""
        while node.bl_idname not in ZONE_OUTPUTS:
            used_by = self.user.get(node.name)
            if node.name in self.bound or node.bl_idname in ZONE_INPUTS or used_by is None:
                return self.zone_of.get(node.name)
            node = used_by
        return node.name

    def outer_statements(self, zin):
        """`iteration_2 = iteration`, first in a zone's body: its names a zone it holds hides."""
        return [(zin, ast.Assign(k, self.body_ref(zin, s), 0, 0))
                for (name, ident), k in self.outer.items() if name == zin.name
                for s in zin.outputs if s.identifier == ident]

    def use(self, node, sock):
        """The expression for one output of a node, at the place it is used."""
        if node.bl_idname in BODY_NAMES:
            outer = self.outer.get((node.name, sock.identifier))
            return ast.Ref(outer, 0, 0) if outer else self.body_ref(node, sock)
        if node.bl_idname == "NodeGroupInput":
            i = [s for s in node.outputs if s.type != "CUSTOM"].index(sock)
            return ast.Ref(self.param_keys[i], 0, 0)
        if node.name in self.separates:
            access = self.member(self.use(*self.separates[node.name]), COMPONENT[sock.identifier])
            # The accesses a Separate XYZ is written as: the .bnl places it at the first of them
            self.accesses.setdefault(node.name, []).append(access)
            return access
        outputs = [s for s in node.outputs if not s.is_unavailable and s.type != "CUSTOM"]
        if node.name in self.bound:
            target = ast.Ref(self.bound[node.name], 0, 0)
        else:
            target = self.expr(node)
        # With one output there is nothing to pick; with several, say which
        if len(outputs) == 1 and sock == outputs[0] or node.bl_idname == FOREACH_OUTPUT and sock == outputs[0]:
            return target
        if node.bl_idname in (REPEAT_OUTPUT, SIMULATION_OUTPUT) and sock.name in self.states(node):
            return self.member(target, self.states(node)[sock.name])
        if node.bl_idname in ZONE_OUTPUTS:
            # A key two outputs share (a generation item `Geometry` beside the main geometry)
            # is no name: the checker knows a zone item by its own name too
            shared = [snake(s.name) for s in outputs].count(snake(sock.name)) > 1
            return self.member(target, sock.name if shared else snake(sock.name))
        # Group sockets and items are named in text, not numbered: Item_1 means nothing there
        named = node.bl_idname in GROUP_NODES or node.bl_idname in ITEM_NODES or node.bl_idname in SIGNATURE_NODES
        shape = ITEM_NODES.get(node.bl_idname)
        if shape is not None and shape.out:
            every = [s for s in node.outputs if s.type != "CUSTOM"][shape.outputs:]
            alias = self.item_aliases(node)[every.index(sock)] if sock in every else None
            if alias:
                return self.member(target, alias)
        return self.member(target, socket_name(sock, outputs, named, group_keys(node, "OUTPUT")))

    def member(self, target, name):
        """`target.name`; a pipe made again around its last call is the one the .bnl finds the node at."""
        made = member(target, name)
        if isinstance(target, ast.Pipe):
            self.rewritten[id(target)] = (target, made)
        return made

    def expr(self, node):
        if node.name not in self.exprs:
            if node.bl_idname == CLOSURE_OUTPUT:
                self.exprs[node.name] = self.closure(node)
            elif node.bl_idname == FOREACH_OUTPUT:
                self.exprs[node.name] = self.foreach(node)
            elif node.bl_idname in ZONE_OUTPUTS:
                self.exprs[node.name] = self.state_zone(node)
            elif node.bl_idname in SIGNATURE_READ:
                self.exprs[node.name] = self.signature(node)
            elif self.constant(node) is not None:
                self.exprs[node.name] = self.constant(node)
            else:
                self.exprs[node.name] = self.call(node)
        return self.exprs[node.name]

    def state_zone(self, zout):
        """`repeat(count, state: start, …) -> { … return (state: next, …) }` for a Repeat zone,
        `simulate(state: start, …) -> { … return (state: next, …, skip: c) }` for a Simulation zone:
        calls that take a body, in the tree of the text."""
        zin = self.pairs[zout.name]
        repeat = zout.bl_idname == REPEAT_OUTPUT
        word = "repeat" if repeat else "simulate"
        incoming = self.incoming.get(zin.name, {})
        sockets = self.items(zin.inputs)
        heads = sockets[1:] if repeat else sockets
        values = [self.zone_item(word, zout, zin, s, incoming, outside=True) for s in sockets]
        keys = self.states(zout)
        for v in values:
            v.alias = keys.get(v.name)
        for sock, v in zip(sockets, values):
            if v.value is None:
                self.warn(f"{word} '{zout.name}': '{sock.name}' ({sock.type}) has no value, "
                          "not yet supported in text")
                v.value = ast.Ref(NO_VALUE, 0, 0)
        states = values[len(sockets) - len(heads):]
        if not repeat:
            lost = [(i.name, i.attribute_domain) for i in zout.state_items if i.attribute_domain != "POINT"]
            for item, domain in lost:
                self.warn(f"simulate '{zout.name}': domain {domain} of state '{item}', "
                          "not yet supported in text")
        self.zone_names(word, zout, zin, [keys.get(s.name, s.name) for s in heads])

        statements = self.outer_statements(zin) + [
            (self.tree.nodes[n], self.assign(self.tree.nodes[n])) for n in self.statement_order(zout.name)]
        fields = []
        outgoing = self.incoming.get(zout.name, {})
        returned = self.items(zout.inputs)
        skip = None
        if not repeat:
            sock, returned = returned[0], returned[1:]
            links = outgoing.get(sock.identifier)
            skip = self.use(*links[0]) if links else ast.Bool(True, 0, 0) if snapshot(sock) else None
        for sock in returned:
            links = outgoing.get(sock.identifier)
            if links and links[0][0] == zin and links[0][1].identifier == sock.identifier:
                continue  # unchanged: the text leaves it out
            field = self.zone_item(word, zout, zout, sock, outgoing)
            if sock.name in keys:
                field.name = keys[sock.name]
                if field.type is not None:
                    field.type.name = field.name
            if field.value is not None:
                fields.append(field)
        if skip is not None:
            fields.append(ast.Arg("skip", skip, 0, 0))
        if len(heads) == 1 and fields and skip is None and fields[0].type is None:
            ret = ast.Return(fields[0].value, 0, 0, self.looked(zout))
        else:
            ret = ast.Return(ast.Record(fields, 0, 0), 0, 0, self.looked(zout))
        body = self.framer.framed(statements + [(zout, ret)], base=frame_path(zout), notes=False)
        if repeat:
            return ast.BodyCall("repeat", [ast.Arg(None, values[0].value, 0, 0)] + states, body, 0, 0)
        return ast.BodyCall("simulate", states, body, 0, 0)

    def foreach(self, zout):
        """`foreach[FACE](geometry, item: field, …) -> { … return (main: v, …, mesh: g, attribute: a) }`."""
        zin = self.pairs[zout.name]
        incoming = self.incoming.get(zin.name, {})
        sockets = self.items(zin.inputs)
        geometry = self.zone_item("foreach", zout, zin, sockets[0], incoming, outside=True).value
        args = []
        settings = [ast.Setting(None, ast.Ref(zout.domain, 0, 0), 0, 0)] if zout.domain != "POINT" else []
        links = incoming.get(sockets[1].identifier)
        if links:
            args.append(ast.Arg("selection", self.use(*links[0]), 0, 0))
        elif not snapshot(sockets[1]):
            args.append(ast.Arg("selection", ast.Bool(False, 0, 0), 0, 0))
        for sock in sockets[2:]:
            args.append(self.zone_item("foreach", zout, zin, sock, incoming, outside=True))
        self.zone_names("foreach", zout, zin, [s.name for s in sockets[2:]])

        statements = self.outer_statements(zin) + [
            (self.tree.nodes[n], self.assign(self.tree.nodes[n])) for n in self.statement_order(zout.name)]
        generation = list(zout.generation_items)
        if generation and generation[0].socket_type != "GEOMETRY":
            self.warn(f"foreach '{zout.name}': generated item '{generation[0].name}' does not follow any geometry, "
                      "not yet supported in text")
        for item in generation:
            if item.socket_type != "GEOMETRY" and item.domain != "POINT":
                self.warn(f"foreach '{zout.name}': domain {item.domain} of generated attribute '{item.name}', "
                          "not yet supported in text")
        outgoing = self.incoming.get(zout.name, {})
        returned = self.items(zout.inputs)
        fields = [self.zone_item("foreach", zout, zout, s, outgoing) for s in returned]
        keys = [key(s.name) for s in returned]
        if len(set(keys)) < len(keys):
            self.warn(f"foreach '{zout.name}': duplicate item names, not yet supported in text")
        ret = ast.Return(ast.Record([f for f in fields if f.value is not None], 0, 0), 0, 0, self.looked(zout))
        body = self.framer.framed(statements + [(zout, ret)], base=frame_path(zout), notes=False)
        return ast.BodyCall("foreach", [ast.Arg(None, geometry, 0, 0)] + args, body, 0, 0, settings=settings)

    def zone_item(self, word, zout, node, sock, incoming, outside=False):
        """`name: value` for an item of a zone or a node the text declares: its link or its value,
        `name: Type = value` when that value does not tell the item's type, and its type alone,
        `name: Bundle`, when it has none. `outside`: the item heads the zone, read before its body's names."""
        links = incoming.get(sock.identifier)
        wanted = SOCKET_TYPES.get(sock.type)
        if links:
            value, given = self.use(*links[0]), SOCKET_TYPES.get(links[0][1].type)
        elif sock.type == "MENU":
            self.warn(f"{word} '{zout.name}': menu value of '{sock.name}', "
                      "not yet supported in text")
            return self.no_value(sock.name, wanted, zout if outside else None)
        elif sock.type in NO_LITERAL or not hasattr(sock, "default_value"):
            if not wanted:
                return ast.Arg(sock.name, None, 0, 0)
            return self.no_value(sock.name, wanted, zout if outside else None)
        else:
            value = self.literal(node, sock, {})
            # A datablock is written by its name: a String to the checker
            given = "String" if isinstance(value, ast.String) else literal_type(snapshot(sock), sock)
        arg = ast.Arg(sock.name, value, 0, 0)
        if value is not None and wanted is not None and given != wanted:
            arg.type = ast.Param(sock.name, wanted, 0, 0)
        return arg

    def no_value(self, name, type, zone=None):
        """`name: Type`, an item with no value; `name: Type = _` when a name of the text is that type's.
        A zone's own names do not count at its head."""
        own = set(self.body_names(self.pairs[zone.name])) if zone is not None and zone.name in self.pairs else set()
        if type in self.taken - own or type in self.param_keys:
            return ast.Arg(name, ast.Ref(NO_VALUE, 0, 0), 0, 0, type=ast.Param(name, type, 0, 0))
        return ast.Arg(name, ast.Ref(type, 0, 0), 0, 0)

    def states(self, zout):
        """{state name: key} of the states of a repeat or simulate whose key is taken: by a name
        of the zone (`"Delta Time"` beside the elapsed time) or by an earlier state. They are
        written `"Delta Time" as delta_time_2: …` and go by that key. So is a state named like a
        group input the body reads, which it would hide: `Geometry as geometry_2: …`."""
        if zout.name not in self.state_keys:
            zin = self.pairs.get(zout.name)
            items = zout.repeat_items if zout.bl_idname == REPEAT_OUTPUT else zout.state_items
            own = set(BODY_NAMES[zin.bl_idname].values()) | set(HEAD_NAMES[zin.bl_idname]) if zin else set()
            read = self.inputs_read(zout)
            taken = own | read | set(self.param_keys) | {key(i.name) for i in items}
            seen, keys = set(), {}
            for i in items:
                k = key(i.name)
                if k in own or k in seen or k in read:
                    keys[i.name] = unique(k, taken)
                seen.add(k)
            self.state_keys[zout.name] = keys
        return self.state_keys[zout.name]

    def zone_names(self, word, zout, zin, items):
        """Warn of the item names the text cannot hold: twice the same key, a name of the zone
        itself, or one that hides a group input the body reads."""
        keys = [key(n) for n in items]
        own = set(BODY_NAMES[zin.bl_idname].values()) | set(HEAD_NAMES[zin.bl_idname])
        if len(set(keys)) < len(keys) or own & set(keys):
            self.warn(f"{word} '{zout.name}': items share the same name, or a zone name "
                      f"({', '.join(sorted(own))}), not yet supported in text")
        # In the body an item, or a name of the zone, hides the group input of the same name
        hidden = (set(keys) | set(BODY_NAMES[zin.bl_idname].values())) & set(self.param_keys)
        for k in sorted(self.inputs_read(zout) & hidden):
            self.warn(f"{word} '{zout.name}': body reads input '{k}', shadowed by state of same name; "
                      "not yet supported in text")

    def inputs_read(self, zout):
        """The keys of the group inputs the body of a zone reads."""
        inside = [n for n, z in self.zone_of.items() if z == zout.name] + [zout.name]
        gin = [s for n in inside for links in self.incoming.get(n, {}).values() for s in links
               if s[0].bl_idname == "NodeGroupInput"]
        return {self.param_keys[self.items(src.outputs).index(sock)] for src, sock in gin}

    def closure(self, cout):
        """`graph(x: Float, …) -> (r: Float, …) { … return … }`, a graph with no name, for a Closure zone."""
        cin = self.pairs[cout.name]
        params = self.declared(cout, "items")
        outputs = self.declared(cout, "out_items")
        single = len(outputs) == 1 and outputs[0].name == outputs[0].type and not outputs[0].options
        if cout.define_signature:
            self.warn(f"closure '{cout.name}': define_signature not exported")
        self.zone_names("closure", cout, cin, [i.name for i in cout.input_items])

        statements = self.outer_statements(cin) + [
            (self.tree.nodes[n], self.assign(self.tree.nodes[n])) for n in self.statement_order(cout.name)]
        fields = []
        outgoing = self.incoming.get(cout.name, {})
        for sock, item in zip(self.items(cout.inputs), cout.output_items):
            links = outgoing.get(sock.identifier)
            if links:
                fields.append((sock.name, self.use(*links[0])))
            elif not same(snapshot(sock), fresh_item_value(CLOSURE_OUTPUT, "output_items", item.socket_type)):
                value = self.literal(cout, sock, {})
                if value is not None:
                    fields.append((sock.name, value))
        if len(outputs) == 1 and fields:
            ret = ast.Return(fields[0][1], 0, 0, self.looked(cout))
        else:
            ret = ast.Return(ast.Record([ast.Arg(n, v, 0, 0) for n, v in fields], 0, 0), 0, 0, self.looked(cout))
        body = self.framer.framed(statements + [(cout, ret)], base=frame_path(cout), notes=False)
        return ast.NamelessGraph(params, outputs, single, body, 0, 0)

    def declared(self, node, attr):
        """`name: Type(structure_type: …)` for each item of a list a node declares: a closure's, `-> (…)`."""
        shape = SIGNATURE_ITEMS[(node.bl_idname, attr)]
        items = list(getattr(node, shape.collection))
        params = []
        for item, options in zip(items, self.item_settings(node, shape, items)):
            type = ITEM_TYPE_NAMES.get(item.socket_type)
            if type is None:
                type = item.socket_type.title()
                self.warn(f"item '{item.name}' of type {item.socket_type}, not yet supported in text")
            params.append(ast.Param(item.name, type, 0, 0, options=options))
        return params

    def item_settings(self, node, shape, items, sockets=None):
        """[options] of each item of one collection: the settings that differ from those the builder gives it."""
        made = [(i.name, ITEM_TYPE_NAMES.get(i.socket_type, "Float")) for i in items]
        fresh = fresh_item_options(node.bl_idname, made, shape)
        return [self.item_options(node, shape, i, f, s if sockets else None)
                for i, f, s in zip(items, fresh, sockets or [None] * len(items))]

    def signature(self, node):
        """CombineBundle(name: value, …), SeparateBundle(b) -> (name: Type, …) and the evaluation of a closure:
        `f(x: …)` when the items are those of the closure zone it is given, else EvaluateClosure(f, …) -> (…)."""
        kind = node.bl_idname
        spec = self.spec(node)
        inputs_at, outputs_at = SIGNATURE_READ[kind]
        fixed = SIGNATURE_NODES[kind]["inputs"][0]
        sockets = self.items(node.inputs)
        incoming = self.incoming.get(node.name, {})
        given = getattr(node, inputs_at) if inputs_at else []

        positional = []
        if fixed:
            for s in sockets[:fixed]:
                links = incoming.get(s.identifier)
                if links:
                    positional.append(ast.Arg(None, self.use(*links[0]), 0, 0))
                else:
                    lit = self.literal(node, s, {})
                    if lit is not None:
                        positional.append(ast.Arg(None, lit, 0, 0))
        closure = self.closure_of(node) if kind == EVALUATE_CLOSURE else None
        args = []
        settings = self.item_settings(node, SIGNATURE_ITEMS[(kind, "items")], list(given), sockets[fixed:]) \
            if inputs_at else []
        for sock, item, options in zip(sockets[fixed:], given, settings):
            args.extend(self.item_arg(spec.name, node, sock, item, options, closure is not None))
        settings = [ast.Setting("define_signature", ast.Bool(True, 0, 0), 0, 0)] \
            if getattr(node, "define_signature", False) else []
        if closure is not None:
            target = positional[0].value
            if isinstance(target, ast.Ref) and self.callable_name(target.name) and not settings:
                return ast.Call(target.name, args, 0, 0)
            return ast.Call(spec.name, positional + args, 0, 0, settings=settings)
        call = ast.Call(spec.name, positional + args, 0, 0, settings=settings)
        if outputs_at:
            call.outputs = self.declared(node, "out_items")
            call.single_output = len(call.outputs) == 1 and call.outputs[0].name == call.outputs[0].type \
                and not call.outputs[0].options
        return call

    def closure_of(self, node):
        """The Closure zone an Evaluate Closure is given, when its items are that closure's own: the text
        then leaves them out."""
        links = self.incoming.get(node.name, {}).get(node.inputs[0].identifier)
        if not links or node.define_signature or links[0][0].bl_idname != CLOSURE_OUTPUT:
            return None
        cout = links[0][0]

        def items(coll):
            return [(i.name, i.socket_type, i.structure_type) for i in coll]
        if items(cout.input_items) != items(node.input_items) or items(cout.output_items) != items(node.output_items):
            return None
        return cout

    def callable_name(self, name):
        """A call on this name evaluates the closure it holds: no graph, group, node or function is called so."""
        return (name not in sugar.FUNCS and self.schema.node(self.kind, name) is None
                and all(key(g.name) != name for g in bpy.data.node_groups))

    def item_arg(self, name, node, sock, item, options, inferred):
        """The argument of an input item: as a zone item's (see zone_item), with its options.

        `inferred`: the items are the closure's, so only values that differ from a new item's are written."""
        incoming = self.incoming.get(node.name, {})
        if inferred:
            if not incoming.get(sock.identifier) and same(
                    snapshot(sock), fresh_item_value(node.bl_idname, "input_items", item.socket_type)):
                return []
            value = self.use(*incoming[sock.identifier][0]) if incoming.get(sock.identifier) else \
                self.literal(node, sock, {})
            return [ast.Arg(item.name, value, 0, 0)] if value is not None else []
        arg = self.zone_item(name, node, node, sock, incoming)
        arg.options = options
        return [arg]

    def call(self, node):
        group = node.bl_idname in GROUP_NODES
        spec = None if group else self.spec(node)
        if group and node.node_tree is None:
            # Without a tree a Group node has no socket: nothing in or out to write
            self.warn(f"'{node.name}': Group node with no tree, written as Group()")
            return ast.Call("Group", [], 0, 0)
        name = self.callee(node, group, spec)
        props, data, prop_defaults = self.changed_settings(node, spec)
        sugared = self.sugared(node, spec, props)
        if sugared is not None:
            return sugared
        args, written, geometry_first = self.arguments(node, name, group, self.input_defaults(node, group, spec, props),
                                                       props)
        incoming = self.incoming.get(node.name, {})
        if spec is not None and spec.bl_idname == SWITCH and SWITCH_PROP in spec.props:
            self.switch_type(node, spec, incoming, written, props, prop_defaults)
        settings = self.call_settings(node, spec, props, data) if spec is not None else []
        type_args = self.template_types(node, incoming, written) if group else None
        call = ast.Call(name, args, 0, 0, type_args=type_args, settings=settings)
        if not (geometry_first and args and args[0].name is None):
            return call
        return self.piped_call(call)

    def callee(self, node, group, spec):
        """The name a node's call goes by; a node the text cannot write yet is warned of."""
        if group:
            return key(self.call_name(node.node_tree))
        if spec is None:
            name = ui_name(node.bl_idname) or text_name(node.bl_idname)
            self.warn(f"{name} ('{node.name}') is not yet supported in text")
            return name
        if has_items(node) and node.bl_idname not in ITEM_NODES:
            self.warn(f"{spec.name} ('{node.name}') has manually added sockets, "
                      "not yet supported in text")
        return spec.name

    def changed_settings(self, node, spec):
        """(props, data, prop defaults): the settings of a node that a new one does not hold, and
        the Ramp or Curve(s) call of each ramp or curves that a new node does not have."""
        props, data, prop_defaults = {}, {}, {}
        if spec is None:
            return props, data, prop_defaults
        fresh = self.schema.fresh_data(self.kind, spec) if spec.data else {}
        for p in spec.data.values():
            value = data_value(getattr(node, p.name))
            if not same(value, fresh[p.name]):
                data[p.name] = data_literal(p, value, fresh[p.name])
        _values, prop_defaults = self.schema.defaults(self.kind, spec, {})
        for p in spec.props.values():
            value = prop_value(node, p.name)
            if p.name in ALWAYS or not same(value, prop_defaults.get(p.name)):
                props[p.name] = value
        return props, data, prop_defaults

    def sugared(self, node, spec, props):
        """The node written as an operator rather than a call: a join, a formula, a ternary; or None."""
        if spec is None:
            return None
        if spec.bl_idname == JOIN and not props:
            return self.join(node)
        if spec.bl_idname in FORMULA_NODES:
            return self.formula(node, spec, props)
        if spec.bl_idname in (SWITCH, MIX, MIX_SHADER):
            return self.ternary(node, spec, props)
        return None

    def input_defaults(self, node, group, spec, props):
        """{input identifier: the value a new node of these settings holds}."""
        if group:
            return {i.identifier: snapshot(i) for i in node.node_tree.interface.items_tree
                    if i.item_type == "SOCKET" and i.in_out == "INPUT"}
        if spec is not None:
            return self.schema.defaults(self.kind, spec, props)[0]
        return {}

    def arguments(self, node, name, group, defaults, props):
        """(args, written, geometry_first) of a call.

        Every input is named, as nobody can tell an input by its rank, but where a name cannot be
        written: the items of a switch (IndexSwitch(0, a, b)) and the values of a multi-input, and
        the inputs before them. The geometry (or image) a node works on comes first, unnamed: the
        pipe's. `written` maps a socket identifier to (its values, whether linked): what a
        template's call infers from."""
        args = []
        inputs = [s for s in node.inputs if not s.is_unavailable and s.type != "CUSTOM"]
        incoming = self.incoming.get(node.name, {})
        shape = ITEM_NODES.get(node.bl_idname)
        every, item_of, aliases = [], {}, []
        if shape is not None:
            self.item_types(node, shape, inputs[shape.inputs:], incoming, props)
            every, item_of, aliases = self.item_sockets(node, shape)
        written = {}
        positional = True
        by_position = shape is not None and not shape.named or any(s.is_multi_input for s in inputs)
        geometry_first = False
        for i, sock in enumerate(inputs):
            item = shape is not None and i >= shape.inputs
            links = incoming.get(sock.identifier)
            if item and shape.typed and shape.named:
                # Its value, its type when the value does not tell it, or its type alone
                arg = self.zone_item(name, node, node, sock, incoming)
                if arg.value is None:
                    self.warn(f"{name} ('{node.name}'): item '{sock.name}' has neither link nor writable value; omitted")
                else:
                    arg.options = self.item_options(node, shape, *item_of[sock.identifier], sock)
                    arg.alias = aliases[every.index(sock)]
                    args.append(arg)
                positional = False
                continue
            values = self.input_values(node, sock, links, item, shape, defaults)
            written[sock.identifier] = (values, bool(links))
            if not values and item and not shape.typed:
                values = [ast.Ref(NO_VALUE, 0, 0)]
            elif not values and item:
                self.warn(f"{name} ('{node.name}'): item '{sock.name}' has neither link nor writable value; omitted")
            if not values:
                positional = False
                continue
            if item and shape.named:
                positional = False
            subject = i == 0 and sock.type == SUBJECTS.get(self.kind) and not sock.is_multi_input and links
            if not (by_position or subject):
                positional = False
            label = None if positional else sock.name if item else \
                socket_name(sock, inputs, group, group_keys(node, "INPUT"))
            if subject:
                geometry_first = True
            options = self.item_options(node, shape, *item_of[sock.identifier], sock) if item else []
            for v in values:
                args.append(ast.Arg(label, v, 0, 0, options))
                if item and shape.named:
                    args[-1].alias = aliases[every.index(sock)]
            if sock.is_multi_input:
                # Every positional value goes to a multi-input: the inputs after it are named
                positional = False
        return args, written, geometry_first

    def item_sockets(self, node, shape):
        """(item sockets, {identifier: (item, its fresh options)}, aliases) of a node that holds
        items: unavailable fixed sockets aside, sockets and items go in step."""
        every = [s for s in node.inputs if s.type != "CUSTOM"][shape.inputs:]
        made = [(s.name, SOCKET_TYPES.get(s.type) if shape.typed else None) for s in every]
        fresh = fresh_item_options(node.bl_idname, made)
        item_of = {s.identifier: (i, f) for s, i, f in zip(every, getattr(node, shape.collection), fresh)}
        return every, item_of, self.item_aliases(node)

    def input_values(self, node, sock, links, item, shape, defaults):
        """The values an input is written with: what its links bring, else its literal. An item is
        made by its value: it is always written, and so are the inputs before items given by position
        (IndexSwitch(0, a, b)), which follow them."""
        if links:
            return [self.use(*src) for src in links]
        lit = self.literal(node, sock, {} if item or shape is not None and not shape.named else defaults)
        return [lit] if lit is not None else []

    def piped_call(self, call):
        """A call whose first argument is the geometry (or image) passed from call to call, as a pipe.
        A node of several outputs passes on the one it picks, in every tree kind:
        `image |> Glare(…).image |> ColorBalance(…)`, `mesh |> TransferAttributes(…).target |> …`."""
        args = call.args
        first = args[0].value
        rest = ast.Call(call.name, args[1:], 0, 0, type_args=call.type_args, settings=call.settings)
        if isinstance(first, ast.Pipe):
            return self.piped(call, ast.Pipe(first, rest, 0, 0))
        socket = first.socket if isinstance(first, ast.Member) and isinstance(first.target, ast.Call) else None
        if socket is not None:
            first = first.target
        if isinstance(first, ast.Call):
            if id(first) in self.chain_heads:
                # The chain starts from the inner call's own geometry
                inner = ast.Call(first.name, first.args[1:], 0, 0, type_args=first.type_args,
                                 settings=first.settings)
                self.rewritten[id(first)] = (first, inner)
                first = ast.Pipe(first.args[0].value, inner if socket is None else ast.Member(inner, socket, 0, 0), 0, 0)
            elif socket is not None:
                first = ast.Member(first, socket, 0, 0)
            return self.piped(call, ast.Pipe(first, rest, 0, 0))
        self.chain_heads.add(id(call))
        return call

    def piped(self, call, pipe):
        """The pipe a call is written as: the .bnl finds the call's node at it."""
        self.rewritten[id(call)] = (call, pipe)
        return pipe

    def call_settings(self, node, spec, props, data):
        """The settings of a call, in brackets: an enum value by position when it goes back to its
        setting, as the checker reads it (schema.by_position: no other enum setting of the node holds
        it), the others by name; those by position first, each in Blender's order. Then the value of
        an input node no literal makes (VALUE_PROPS), the one a node holds on an output (OUTPUT_PROPS),
        its ramps and curves."""
        positional, named = [], []
        enums = enum_settings(spec)
        for pname, value in props.items():
            prop = spec.props[pname]
            if prop.kind == "ENUM" and by_position(enums, value) == pname:
                positional.append(ast.Setting(None, prop_literal(prop, value, self.taken), 0, 0))
            else:
                named.append(ast.Setting(pname, prop_literal(prop, value, self.taken), 0, 0))
        if node.bl_idname in VALUE_PROPS:
            # The value of a Rotation, a 4D Vector, an Integer Vector: no literal makes those nodes
            pname, integers = VALUE_PROPS[node.bl_idname]
            value = tuple(getattr(node, pname))
            if any(value):
                named.append(ast.Setting(pname, ast.Tuple([ast.Number(int(v), True, 0, 0) if integers else number(v)
                                                           for v in value], 0, 0), 0, 0))
        if node.bl_idname in OUTPUT_PROPS:
            # A Normal holds its vector on its output
            pname, output = OUTPUT_PROPS[node.bl_idname]
            value = tuple(node.outputs[output].default_value)
            if not same(value, self.schema.fresh_outputs(self.kind, spec).get(output)):
                named.append(ast.Setting(pname, ast.Tuple([number(v) for v in value], 0, 0), 0, 0))
        for pname, value in data.items():
            named.append(ast.Setting(pname, value, 0, 0))
        return positional + named

    def ternary(self, node, spec, props):
        """`cond ? a : b` for the node the checker builds from one (typecheck.ternary), None for any other.

        In a geometry tree, a Switch whose condition is linked, whose branches can both be written (a
        link, or a literal: a ternary always writes both) and give it its type. In a shader or a
        compositor tree, a Mix whose settings but its type are a new one's, or a Mix Shader, whose
        factor comes from a condition: a Bool or a comparison. A Switch there, and a Mix in a geometry
        tree, stay calls."""
        switch = spec.bl_idname == SWITCH
        if switch != (self.kind == "geometry"):
            return None
        inputs = [s for s in node.inputs if not s.is_unavailable and s.type != "CUSTOM"]
        if len(inputs) != 3 or set(props) - {SWITCH_PROP, "data_type"}:
            return None
        incoming = self.incoming.get(node.name, {})
        cond = incoming.get(inputs[0].identifier)
        if not cond or not (switch or condition(*cond[0], self.incoming)):
            return None
        found, branches = [], []
        for sock in inputs[1:]:
            links = incoming.get(sock.identifier)
            if not links and (not hasattr(sock, "default_value") or SOCKET_TYPES.get(sock.type) not in LITERALS):
                return None
            e = self.use(*links[0]) if links else self.literal(node, sock, {})
            if e is None:
                return None
            if links:
                found.append((sock.identifier, SOCKET_TYPES.get(links[0][1].type), True, 0))
            else:
                found.append((sock.identifier, literal_text_type(e), False,
                              len(e.items) if isinstance(e, ast.Tuple) else 0))
            branches.append(e)
        t = branches_type(found)
        if switch:
            fits = t is not None and type_setting(t, spec.props[SWITCH_PROP].items) == node.input_type
        elif spec.bl_idname == MIX:
            fits = MIX_TYPES.get(t) == node.data_type
        else:
            fits = t == "Shader"
        if not fits:
            return None
        return ast.Cond(self.use(*cond[0]), branches[1], branches[0], 0, 0)

    def switch_type(self, node, spec, incoming, written, props, fresh):
        """A Switch's input_type, written when it is not a new Switch's, as every setting, and also
        where its values as read back would give it another (typecheck.switch_type): a linked value
        gives its type, else a literal its own. With a tuple, tuple_type decides."""
        found = []  # (input, type, linked), as the checker sees the call read back
        for ident in SWITCH_VALUES:
            values, linked = written.get(ident, ([], False))
            links = (incoming.get(ident) or []) if linked else []
            for v, src in zip(values, links or [None] * len(values)):
                if isinstance(v, ast.Tuple):
                    return
                t = literal_text_type(v)
                if t is None and src is not None:
                    found.append((ident, SOCKET_TYPES.get(src[1].type), True))
                else:
                    found.append((ident, t, False))
        t = switch_value_type(found)
        wanted = type_setting(t, spec.props[SWITCH_PROP].items) if t is not None else None
        if (wanted or fresh.get(SWITCH_PROP)) != node.input_type:
            props[SWITCH_PROP] = node.input_type

    def template_types(self, node, incoming, written):
        """The types of a call of a template's group, written only when its arguments as read back do
        not infer them: a linked value gives its type, else a literal its own (typecheck.template_types)."""
        template = template_of(node.node_tree)
        if template is None:
            return None
        types, positions = template
        sockets = [s for s in node.inputs if s.type != "CUSTOM"]
        for t, places in zip(types, positions):
            found = []  # (input, type, linked), as the checker sees the call read back
            for i in places:
                if i >= len(sockets) or sockets[i].identifier not in written:
                    continue
                values, linked = written[sockets[i].identifier]
                if linked:
                    found += [(i, SOCKET_TYPES.get(src[1].type), True)
                              for src in incoming.get(sockets[i].identifier) or []]
                else:
                    found += [(i, literal_text_type(v), False) for v in values]
            if infer_type(found)[0] != t:
                return list(types)
        return None if len(positions) == len(types) else list(types)

    def item_types(self, node, shape, items, incoming, props):
        """A named item says its type when its value does not (zone_item); say when an item given
        by position cannot, and write a switch's data_type only when its first item does not tell it."""
        for sock in items:
            links = incoming.get(sock.identifier)
            given = SOCKET_TYPES.get(links[0][1].type) if links else literal_type(snapshot(sock), sock)
            wanted = SOCKET_TYPES.get(sock.type)
            if shape.typed and not shape.named and given is not None and given != wanted:
                self.warn(f"'{node.name}': item '{sock.name}' is a {wanted} receiving a {given}; "
                          f"reread as {given}")
        if not shape.typed:
            # As the checker reads it: the type of the first item that has a value
            given = "Float"
            for sock in items:
                links = incoming.get(sock.identifier)
                t = SOCKET_TYPES.get(links[0][1].type) if links else literal_type(snapshot(sock), sock)
                if t == "Menu" and not links:
                    given = None  # a menu item's name tells no type: data_type: MENU is written
                    break
                if t is not None:
                    given = t
                    break
            if ITEM_TYPES.get(given) == node.data_type:
                props.pop("data_type", None)
            else:
                props["data_type"] = node.data_type

    def item_options(self, node, shape, item, fresh, sock):
        """`name(option: value): …`: the settings of an item that differ from those the builder
        gives it (`fresh`)."""
        options = []
        field = sock is not None and SOCKET_TYPES.get(sock.type) in FIELD_TYPES
        for option in item_option_names(item, shape):
            value = getattr(item, option)
            if option not in fresh or same(value, fresh[option]) or option in shape.field_only and not field:
                continue
            options.append(ast.Arg(option, option_literal(item, option, value), 0, 0))
        if options and not shape.named:
            # Items given by position have no name to hang options on
            self.warn(f"'{node.name}': {', '.join(a.name for a in options)} of item '{sock.name}' "
                      "not exported")
            return []
        return options

    def item_aliases(self, node):
        """The key of each item of a node of ITEM_NODES, None for an item that goes by its name.

        An item named like an input, an output or a setting of its node would read back
        as that one: it is written `Selection as selection_2`."""
        if node.name not in self.aliases:
            shape = ITEM_NODES[node.bl_idname]
            every = [s for s in node.inputs if s.type != "CUSTOM"][shape.inputs:]
            fixed = [s for s in node.inputs if s.type != "CUSTOM"][:shape.inputs] + \
                [s for s in node.outputs if s.type != "CUSTOM"][:shape.outputs]
            spec = self.spec(node)
            taken = {s.identifier for s in fixed} | {s.name for s in fixed} | {snake(s.name) for s in fixed}
            taken |= set(spec.props) if spec is not None else set()
            used = taken | {snake(s.name) for s in every}
            self.aliases[node.name] = [
                unique(snake(s.name), used) if shape.named and (s.name in taken or snake(s.name) in taken) else None
                for s in every]
        return self.aliases[node.name]

    def joins(self, node):
        """A Join Geometry written `a + b`: two links or more."""
        return node.bl_idname == JOIN and len(self.incoming.get(node.name, {}).get(node.inputs[0].identifier, [])) > 1

    def join(self, node):
        """`a + b + c` for a Join Geometry of two links or more.

        A Join feeding another one gets a name: inline, it would melt into it,
        and come back one node fewer.
        """
        links = self.incoming.get(node.name, {}).get(node.inputs[0].identifier, [])
        if len(links) < 2:
            return None
        terms = []
        for src in links:
            terms += plus_terms(self.use(*src))
        e = terms[0]
        for t in terms[1:]:
            e = ast.BinOp("+", e, t, 0, 0)
        return e

    def formula(self, node, spec, props):
        """`a * 2.0 + sin(t)`, `h > 0.5`, `a and not b` for a Math, Vector Math, Compare or Boolean Math node,
        when it reads back as that node. `props` are the node's non-default props."""
        name = FORMULA_NODES[spec.bl_idname]
        inputs = self.formula_inputs(node, spec, props, name)
        if inputs is None:
            return None
        operands = []
        for sock in inputs:
            written = self.operand(node, sock)
            if written is None:
                return None
            operands.append(written)
        if name == "Math" and self.schema.node(self.kind, "Compare") is None:
            compared = self.math_comparison(node, props, operands)
            if compared is not None:
                return compared
        return self.negation(node, props, name, operands) or self.spelled(node, props, name, operands)

    def formula_inputs(self, node, spec, props, name):
        """The inputs a formula writes, its operands; None when another input is linked or holds
        anything but its default: a formula does not write it, and it must be left alone."""
        inputs = [s for s in node.inputs if not s.is_unavailable]
        if name not in sugar.OPERANDS:
            return inputs
        defaults, _props = self.schema.defaults(self.kind, spec, props)
        for sock in inputs[sugar.OPERANDS[name]:]:
            if self.incoming.get(node.name, {}).get(sock.identifier) \
                    or not same(snapshot(sock), defaults.get(sock.identifier)):
                return None
        return inputs[:sugar.OPERANDS[name]]

    def operand(self, node, sock):
        """[(expression, type)] an input may be written as, the likeliest last; None when no literal
        holds its value."""
        links = self.incoming.get(node.name, {}).get(sock.identifier)
        if links:
            src = links[0][1]
            # As the schema names it: an integer vector (Image Info's Dimensions) is Int_Vector
            return [(self.use(*links[0]), SOCKET_TYPES.get(src.type, src.type.title()))]
        value = snapshot(sock)
        if sock.type == "VALUE":
            return [(number(value), "Float")]
        if sock.type == "VECTOR":
            lit = [(ast.Tuple([number(v) for v in value], 0, 0), "Vector")]
            if len(set(value)) == 1:
                lit.insert(0, (number(value[0]), "Float"))  # (1, 1, 1) reads as 1.0 where it means the same
            return lit
        if sock.type == "BOOLEAN":
            return [(ast.Bool(bool(value), 0, 0), "Bool")]
        if sock.type == "INT":
            return [(ast.Number(int(value), True, 0, 0), "Int")]
        if sock.type == "STRING":
            return [(ast.String(value, 0, 0), "String")]
        if sock.type == "RGBA":
            return [(ast.Tuple([number(v) for v in value], 0, 0), "Color")]
        return None

    def means(self, node, props, name, op, types):
        """Whether the checker builds this very node from `op` on operands of `types`."""
        try:
            node_name, chosen, order = sugar.choose(op, types)
        except ValueError:
            return False
        return (node_name == name and order == tuple(range(len(types))) and set(props) <= set(chosen)
                and all(getattr(node, k) == v for k, v in chosen.items()))

    def negation(self, node, props, name, operands):
        """`-x` of a name or a node, a multiplication by -1; of a literal it is a number, `-0.5`, which
        no node computes. None otherwise."""
        if (name, node.operation) not in (("Math", "MULTIPLY"), ("VectorMath", "SCALE")) or len(operands) != 2:
            return None
        last = operands[1][-1][0]
        linked = self.incoming.get(node.name, {})
        if isinstance(last, ast.Number) and last.value == -1.0 and linked.get(node.inputs[0].identifier) \
                and not linked.get(node.inputs[1].identifier if name == "Math" else "Scale"):
            expr, t = operands[0][0]
            if self.means(node, props, name, "neg", [t, "Float"]):
                return ast.Neg(expr, 0, 0)
        return None

    def spelled(self, node, props, name, operands):
        """The first spelling of the node's operation, on a choice of its operands' expressions, that
        means the node: an operator, `not`, or a function call. None when none does."""
        for op in sugar.spellings(name, node.operation):
            for choice in combinations(operands):
                if not self.means(node, props, name, op, [t for _e, t in choice]):
                    continue
                exprs = [e for e, _t in choice]
                if op == "not":
                    return ast.Not(exprs[0], 0, 0)
                if op in sugar.BINOPS or op in sugar.PRODUCTS or op in sugar.COMPARE or op in sugar.LOGIC:
                    if len(exprs) == 2:
                        return ast.BinOp(op, exprs[0], exprs[1], 0, 0)
                    continue
                return ast.Call(op, [ast.Arg(None, e, 0, 0) for e in exprs], 0, 0)
        return None

    def math_comparison(self, node, props, operands):
        """`a > b`, `a == b`, `a >= b` for a Math node of a tree with no Compare node (a shader tree),
        as the checker writes them (sugar.MATH_COMPARE): Greater Than and Less Than; Compare whose
        Epsilon is the one `==` gives it; and Subtract of such a node, written inline, from 1."""
        if set(props) - {"operation"}:
            return None
        exprs = [choices[0][0] for choices in operands]
        types = [choices[0][1] for choices in operands]
        linked = [bool(self.incoming.get(node.name, {}).get(s.identifier))
                  for s in node.inputs if not s.is_unavailable]
        if any(sugar.kind(t) != "scalar" for t in types):
            return None
        operation = node.operation
        if operation in ("GREATER_THAN", "LESS_THAN") and len(exprs) == 2:
            return ast.BinOp(sugar.math_comparison(operation), exprs[0], exprs[1], 0, 0)
        if operation == "COMPARE" and len(exprs) == 3 and not linked[2] \
                and same(snapshot(node.inputs[2]), float32(sugar.EPSILON)):
            return ast.BinOp(sugar.math_comparison(operation), exprs[0], exprs[1], 0, 0)
        if operation == "SUBTRACT" and len(exprs) == 2 and not linked[0] and linked[1] \
                and snapshot(node.inputs[0]) == 1.0:
            # A comparison bound to a name is a node of its own: `1.0 - name` stays
            inner = exprs[1]
            src = self.incoming[node.name][node.inputs[1].identifier][0][0]
            if isinstance(inner, ast.BinOp) and src.bl_idname == node.bl_idname \
                    and sugar.math_comparison(src.operation) == inner.op:
                return ast.BinOp(sugar.math_comparison(src.operation, True), inner.left, inner.right, 0, 0)
        return None

    def output_value(self, sock):
        """The literal of an unlinked input of the Group Output, None when a new output holds it."""
        item = next((i for i in self.tree.interface.items_tree if i.item_type == "SOCKET"
                     and i.in_out == "OUTPUT" and i.identifier == sock.identifier), None)
        if item is None or not hasattr(sock, "default_value"):
            return None
        fresh = fresh_item(item.socket_type, self.tree.bl_idname, "OUTPUT").get("default_value")
        value = snapshot(sock)
        if isinstance(value, tuple) and isinstance(fresh, tuple):
            fresh = fresh[:len(value)]  # a vector of 2 dimensions holds the first two of a new one's
        if fresh is None or same(value, fresh):
            return None
        return self.literal(sock.node, sock, {}, output=True)

    def literal(self, node, sock, defaults, output=False):
        if not hasattr(sock, "default_value") or node.bl_idname == "NodeGroupOutput" and not output:
            return None
        if not output and implicit_field(node, sock):
            return None  # an implicit field feeds it: Blender does not read its value, nor does the text
        value = snapshot(sock)
        if sock.identifier in defaults and same(value, defaults[sock.identifier]):
            return None
        if value is None and SOCKET_TYPES.get(sock.type) in DATABLOCKS and defaults.get(sock.identifier) is not None:
            # No datablock where a new node holds one: a String to Curves without its font
            return ast.Ref(NO_VALUE, 0, 0)
        if value is None:
            return None
        t = sock.type
        if t == "VALUE":
            return number(value)
        if t == "INT":
            return ast.Number(int(value), True, 0, 0)
        if t == "BOOLEAN":
            return ast.Bool(bool(value), 0, 0)
        if t in ("VECTOR", "RGBA", "ROTATION") and isinstance(value, tuple):
            return ast.Tuple([number(v) for v in value], 0, 0)
        if t == "MENU" and not value:
            return None  # a menu that picks nothing yet: Blender takes no empty name back
        if t == "MENU":
            # A menu item named like an input or a name of the text is written as a string
            if value in self.taken:
                return ast.String(value, 0, 0)
            return enum_literal(value)
        if SOCKET_TYPES.get(t) == "Material" and value not in self.taken:
            # A material by its name, as a graph is called: in quotes when it makes no identifier
            return bare_name(value)
        if t in ("STRING",) or SOCKET_TYPES.get(t) in ("Object", "Collection", "Material", "Image", "Texture", "Font",
                                                                 "Sound", "Scene", "Mask", "Text"):
            return ast.String(value, 0, 0)
        self.warn(f"value of '{node.name}.{sock.name}' ({t}) not exported")
        return None

    def statement_order(self, zone):
        """Bound nodes of a zone's body (None: the graph's), each after the ones it uses,
        staying in the current frame when it can, else in tree order."""
        names = [n for n in self.bound if self.zone_of.get(n) == zone]
        level = {self.bound[n] for n in names}
        deps = {}
        for name in names:
            deps[name] = {r for r in refs(self.expr(self.tree.nodes[name])) if r in level}
        by_binding = {b: n for n, b in self.bound.items()}
        waiting = {n: {by_binding[d] for d in ds if by_binding[d] != n} for n, ds in deps.items()}
        ready = [n for n, ds in waiting.items() if not ds]
        order, path = [], []
        while ready:
            n = min(ready, key=lambda n: (-shared(path, frame_path(self.tree.nodes[n])), self.index[n]))
            ready.remove(n)
            order.append(n)
            path = frame_path(self.tree.nodes[n])
            for m, ds in waiting.items():
                if n in ds:
                    ds.discard(n)
                    if not ds:
                        ready.append(m)
        return order


def member(target, name):
    """`target.name`, put inside a pipe's last call rather than around the pipe."""
    if isinstance(target, ast.Pipe):
        return ast.Pipe(target.left, ast.Member(target.call, name, 0, 0), 0, 0)
    return ast.Member(target, name, 0, 0)


def combinations(operands):
    """Every pick of one spelling per operand, the plainest first."""
    if not operands:
        yield []
        return
    for first in operands[0]:
        for rest in combinations(operands[1:]):
            yield [first] + rest


def literal_type(value, sock):
    """The text type of the literal written for an unlinked socket, as the checker reads it back."""
    if value is None or sock.type in ("GEOMETRY", "MATRIX", "SHADER", "BUNDLE", "CLOSURE"):
        return None
    if isinstance(value, bool):
        return "Bool"
    if isinstance(value, int) and sock.type == "INT":
        return "Int"
    if isinstance(value, (int, float)):
        return "Float"
    if isinstance(value, tuple):
        return "Color" if len(value) == 4 else "Vector"
    return SOCKET_TYPES.get(sock.type)


def has_items(node):
    """Nodes whose sockets are a user-edited list: Capture Attribute, Menu Switch, Bake…"""
    return any(p.type == "COLLECTION" and p.identifier.endswith("items") for p in node.bl_rna.properties)


def unique(name, taken):
    base, i = name, 2
    while name in taken:
        name, i = f"{base}_{i}", i + 1
    taken.add(name)
    return name


def socket_name(sock, sockets, group, keys=None):
    """How text names this socket: its key when unique, else what tells it apart:
    for a group's socket, the key its graph gives it (see interface_keys); an input of INPUT_KEYS
    has a key of its own (MixShader's `a` and `b`)."""
    alias = "" if sock.is_output else input_key(sock.node.bl_idname, sock.identifier)
    if alias:
        return alias
    snakes = [snake(s.name) for s in sockets]
    if snakes.count(snake(sock.name)) == 1:
        return snake(sock.name)
    if keys and sock.identifier in keys:
        return keys[sock.identifier]
    return sock.name if group else sock.identifier


def group_keys(node, io):
    """{socket identifier: text key} of a group node's inputs or outputs; None for another node."""
    if node.bl_idname not in GROUP_NODES or node.node_tree is None:
        return None
    return socket_keys(node.node_tree, io)


def prop_literal(prop, value, taken=()):
    if prop.kind == "ENUM":
        return enum_literal(value, taken)
    if prop.kind == "ENUM_FLAG":
        return ast.Tuple([enum_literal(v, taken) for v in value], 0, 0)
    if prop.kind == "BOOLEAN":
        return ast.Bool(bool(value), 0, 0)
    if prop.kind == "INT":
        return ast.Number(int(value), True, 0, 0)
    if prop.kind == "FLOAT":
        return number(value)
    if prop.kind == "ID" and value is None:
        return ast.Ref(NO_VALUE, 0, 0)  # no datablock where a new node holds one: Font[font: _]()
    return ast.String(str(value), 0, 0)


def data_literal(prop, value, fresh):
    """`Ramp(…)`, `Curve(…)` or `Curves(c: Curve(…), …)` for a data_value, its settings and
    curves written when they differ from a new node's."""
    def tup(values):
        return ast.Tuple([number(v) for v in values], 0, 0)

    def options():
        return [ast.Arg(o, option_value(v), 0, 0) for o, v in value["options"].items()
                if not same(v, fresh["options"][o])]

    if prop.kind == "RAMP":
        stops = [ast.Arg(None, ast.Tuple([number(pos), tup(color)], 0, 0), 0, 0) for pos, color in value["stops"]]
        return ast.Call(RAMP, stops + options(), 0, 0)

    def curve(points):
        return [ast.Arg(None, ast.Tuple([number(x), number(y)] + ([] if h == "AUTO" else [ast.Ref(h, 0, 0)]), 0, 0),
                        0, 0) for x, y, h in points]

    if not prop.items:
        return ast.Call(CURVE, curve(value["curves"][0]) + options(), 0, 0)
    curves = [ast.Arg(name, ast.Call(CURVE, curve(value["curves"][i]), 0, 0), 0, 0)
              for i, name in enumerate(prop.items) if not same(value["curves"][i], fresh["curves"][i])]
    return ast.Call(CURVES, curves + options(), 0, 0)


def option_value(v):
    """A setting of a ramp or a curve mapping as the text writes it."""
    if isinstance(v, bool):
        return ast.Bool(v, 0, 0)
    if isinstance(v, str):
        return ast.Ref(v, 0, 0)
    if isinstance(v, tuple):
        return ast.Tuple([number(x) for x in v], 0, 0)
    return number(v)


def plus_terms(e):
    """Terms of a Join read inline: its operands are geometries, so every + is a join."""
    if isinstance(e, ast.BinOp) and e.op == "+":
        return plus_terms(e.left) + plus_terms(e.right)
    return [e]


def refs(e):
    """Every bare name an expression uses."""
    if isinstance(e, ast.Ref):
        yield e.name
    elif isinstance(e, ast.Member):
        yield from refs(e.target)
    elif isinstance(e, ast.Call):
        # A call may name a closure: `f(x: …)`
        yield e.name
        for a in e.args:
            yield from refs(a.value)
    elif isinstance(e, ast.Pipe):
        yield from refs(e.left)
        yield from refs(e.call)
    elif isinstance(e, ast.Tuple):
        for i in e.items:
            yield from refs(i)
    elif isinstance(e, ast.BinOp):
        yield from refs(e.left)
        yield from refs(e.right)
    elif isinstance(e, (ast.Neg, ast.Not)):
        yield from refs(e.value)
    elif isinstance(e, ast.Cond):
        for x in (e.cond, e.then, e.orelse):
            yield from refs(x)
    elif isinstance(e, ast.BODIES):
        for a in e.args if isinstance(e, ast.BodyCall) else []:
            yield from refs(a.value)
        for s in e.body:
            yield from statement_refs(s)


def statement_refs(s):
    if isinstance(s, ast.Frame):
        for inner in s.body:
            yield from statement_refs(inner)
    elif isinstance(s, ast.Return) and isinstance(s.value, ast.Record):
        for f in s.value.fields:
            yield from refs(f.value)
    else:
        yield from refs(s.value)


# The types whose value a ternary can write when a branch is not linked
LITERALS = ("Float", "Int", "Bool", "Vector", "Color", "Rotation", "String")


def condition(node, sock, incoming):
    """Whether an output says yes or no, as the checker sees it (typecheck.is_condition): a Bool, or
    a Math node that is Greater Than, Less Than or Compare, or 1 minus such a one."""
    if sock.type == "BOOLEAN":
        return True
    if node.bl_idname != MATH:
        return False
    if node.operation in {m for m, _negated in sugar.MATH_COMPARE.values()}:
        return True
    first, second = node.inputs[0], node.inputs[1]
    links = incoming.get(node.name, {})
    if node.operation != "SUBTRACT" or links.get(first.identifier) or snapshot(first) != 1.0 \
            or not links.get(second.identifier):
        return False
    return condition(*links[second.identifier][0], incoming)


def literal_text_type(e):
    """The type the checker gives a literal as printed: `2.0` a Float, `(x, y, z)` a Vector."""
    if isinstance(e, ast.Neg):
        e = e.value
    if isinstance(e, ast.Number):
        return "Int" if e.is_int else "Float"
    if isinstance(e, ast.Bool):
        return "Bool"
    if isinstance(e, ast.String):
        return "String"
    if isinstance(e, ast.Tuple):
        return {3: "Vector", 4: "Color"}.get(len(e.items))
    return None
