"""The canvas of a tree in a .bnl: Blender's side of the format of blender/bnl.py.

`export_bnl(tree)` writes the whole graph: its code, as export_tree writes it, then a line for each
thing the canvas shows that the code leaves out. `apply(lines, graphs, made, built)` puts them back on
the trees the builder just made from that code. The code builds the same trees without the lines:
nothing here is read by an evaluation.

What a line holds, Blender's attributes:

    graph   color_tag, node_width (default_group_node_width)
    node    at (location_absolute), width, name, hide_in / hide_out (the hidden sockets, see
            socket_key), pins / pins_out (pin_gizmo), height, options off (show_options), preview, texture,
            expand_in / expand_out (show_expanded),
            warnings (warning_propagation), panels (open or closed, each panel of the node),
            active_index and the other ACTIVE_ROWS (the row of a list shown as active); for what has no statement of its own (a Group Input,
            a zone's input, a reroute): label, custom_color, collapsed, mute; color (exact, used or
            not) for any node whose color is used or is not a new node's; parent (the address of its
            frame, or none) where the frame differs from the one the code puts it in
    frame   at, size, name, free (shrink off), label_size, text (the Text datablock it shows: its name),
            text_body (its content)
    wire    a link the code has through reroutes, from another Group Input than the first, or muted:
            its source (address and output), the reroutes it goes through, its input (address and
            input); `muted (i, …)` the segments that are muted

Every node of the tree is placed by its address (bnl.addresses); a node no address reaches (a node
the reader folds into another one's expression) gets no line, and is arranged by the host.
"""

import re

import bpy

from ..blender import bnl, ir
from ..blender.ir import ZONE_INPUTS, ZONE_OUTPUTS

FRAME_LABEL_SIZE = 20  # a new frame's label_size
NODE_COLOR = 0.608  # each component of a new node's color, used or not
# Which row of a node's lists the editor shows as active, when not the first
NODE_HEIGHT = 100.0  # a new node's
ACTIVE_ROWS = ("active_index", "active_input_index", "active_output_index", "active_generation_index",
               "active_main_index")


# Tree -> .bnl


def export_bnl(tree, portable=False, name=None):
    """(text, warnings): the .bnl of a node group and of every group it calls."""
    from .reader import export_tree  # the reader builds on the builder, which applies the canvas
    readers = []
    code, warnings = export_tree(tree, portable, name, readers)
    lines = []
    for graph, t, reader in readers:
        lines += graph_lines(graph, t, reader)
    return bnl.write(code, lines), warnings


def code_frames(exprs, framed):
    """{address: the address of the frame the code puts its node in}, for those the code frames."""
    return {exprs[k]: f for k, f in framed.items() if k in exprs}


def base_place(place):
    return re.sub(r"~\d+$", "", place)


def graph_lines(graph, tree, reader):
    framed = {}
    exprs, frame_blocks = bnl.addresses(graph, framed)
    in_frame = code_frames(exprs, framed)
    scope = bnl.graph_place(graph.name)
    rank = {a: i for i, a in enumerate(dict.fromkeys([*exprs.values(), *frame_blocks.values()]))}
    places = node_places(tree, reader, exprs, scope, rank)
    frame_of = {}
    for block, place in frame_blocks.items():
        name = reader.framer.block_frame.get(block) or reader.framer.note_frame.get(block)
        if name is not None:
            frame_of.setdefault(name, place)
    # The nodes of the code in the order of the tree, which a reader of the tree depends on and the
    # builder follows (order); then those it makes after them, the host or the builder, in the
    # order of their addresses
    lines = [graph_line(tree, scope)]
    after = []
    for node in tree.nodes:
        if node.name in places and node.bl_idname != "NodeFrame":
            place = places[node.name]
            line = bnl.Line("node", place, node_attrs(node, frame_of, in_frame.get(base_place(place))))
            made_after = pseudo(place) is not None or node.bl_idname in ZONE_INPUTS
            (after if made_after else lines).append(line)
    lines += sorted(after, key=lambda l: (rank.get(base_place(l.place).rsplit("::", 1)[0], len(rank)),
                                          base_place(l.place), copy_number(l.place)))
    lines += bnl.sort([bnl.Line("frame", frame_of[f.name], frame_attrs(f)) for f in tree.nodes
                       if f.bl_idname == "NodeFrame" and f.name in frame_of], rank)
    return lines + bnl.sort(wires(tree, places), rank)


def node_places(tree, reader, exprs, scope, rank):
    """{node name: its address}."""
    out = {}

    def at(e):
        while e is not None and id(e) in reader.rewritten and reader.rewritten[id(e)][0] is e:
            e = reader.rewritten[id(e)][1]
        return exprs.get(id(e)) if e is not None else None

    for node in tree.nodes:
        if node.bl_idname in ("NodeFrame", "NodeReroute", "NodeGroupInput") or node.bl_idname in ZONE_INPUTS:
            continue
        if node.bl_idname == "NodeGroupOutput":
            if node.is_active_output:
                out[node.name] = f"{scope}::{bnl.OUTPUT}"
            continue
        place = at(reader.exprs.get(node.name))
        if place is None and node.name in reader.accesses:
            found = [p for p in map(at, reader.accesses[node.name]) if p is not None]
            place = min(found, key=lambda p: rank.get(p, len(rank))) if found else None
        if place is not None:
            out[node.name] = place
    # Two nodes at one address: the next ones are numbered, in the order of the tree
    names = list(out)
    for name, place in zip(names, bnl.numbered([out[n] for n in names])):
        out[name] = place
    for node in tree.nodes:
        if node.bl_idname in ZONE_INPUTS:
            paired = getattr(node, "paired_output", None)
            if paired is not None and paired.name in out:
                out[node.name] = f"{out[paired.name]}::{bnl.INPUT}"
    for kind, idname in ((bnl.INPUT, "NodeGroupInput"), (bnl.REROUTE, "NodeReroute")):
        nodes = [n for n in tree.nodes if n.bl_idname == idname]
        for node, place in zip(nodes, bnl.numbered([f"{scope}::{kind}"] * len(nodes))):
            out[node.name] = place
    return out


def own_look(node):
    """True for what the code writes no statement for: its look is the .bnl's."""
    return node.bl_idname in ("NodeGroupInput", "NodeReroute") or node.bl_idname in ZONE_INPUTS


def xy(v):
    return (bnl.number(v[0]), bnl.number(v[1]))


def coords(v):
    return (float(bnl.number(v[0])), float(bnl.number(v[1])))


def node_attrs(node, frame_of, code_frame):
    """`code_frame`: the address of the frame the code puts the node in, if any."""
    a = {"at": coords(node.location_absolute)}
    if node.bl_idname != "NodeReroute":
        a["width"] = float(bnl.number(node.width))
    # Kept by the file, drawn by no editor since 2.8, but there: a node of old files has its own
    if node.bl_idname != "NodeFrame" and node.height != NODE_HEIGHT:
        a["height"] = float(bnl.number(node.height))
    a["name"] = node.name
    for side, sockets in (("hide_in", node.inputs), ("hide_out", node.outputs)):
        hidden = tuple(socket_key(s, sockets) for s in sockets if s.hide)
        if hidden:
            a[side] = hidden
    for side, sockets, prop in (("expand_in", node.inputs, "show_expanded"), ("expand_out", node.outputs, "show_expanded"),
                                ("pins", node.inputs, "pin_gizmo"), ("pins_out", node.outputs, "pin_gizmo")):
        keys = tuple(socket_key(s, sockets) for s in sockets if getattr(s, prop, False))
        if keys:
            a[side] = keys
    if not node.show_options:
        a["options"] = bnl.Word("off")
    if node.show_preview:
        a["preview"] = True
    if node.show_texture:
        a["texture"] = True
    states = getattr(node, "panel_states", None)
    if states is not None and len(states):
        a["panels"] = tuple(bnl.Word("closed" if p.is_collapsed else "open") for p in states)
    for ident in ACTIVE_ROWS:
        if getattr(node, ident, 0):
            a[ident] = getattr(node, ident)
    if node.parent is None:
        if code_frame is not None:
            a["parent"] = bnl.Word("none")
    elif node.parent.name in frame_of and frame_of[node.parent.name] != code_frame:
        a["parent"] = bnl.Place(frame_of[node.parent.name])
    if getattr(node, "warning_propagation", "ALL") != "ALL":
        a["warnings"] = bnl.Word(node.warning_propagation)
    # Exact, used or not: the code's #rrggbb has 8 bits a channel
    if node.use_custom_color or any(bnl.number(c) != bnl.number(NODE_COLOR) for c in node.color):
        a["color"] = tuple(float(bnl.number(c)) for c in node.color)
    if own_look(node):
        if node.label:
            a["label"] = node.label
        if node.use_custom_color:
            a["custom_color"] = True
        if node.hide:
            a["collapsed"] = True
        if node.mute:
            a["mute"] = True
    return a


def frame_attrs(frame):
    a = {"at": coords(frame.location_absolute), "size": coords((frame.width, frame.height)), "name": frame.name}
    if not frame.shrink:
        a["free"] = True
    if frame.label_size != FRAME_LABEL_SIZE:
        a["label_size"] = frame.label_size
    if frame.text is not None:
        a["text"] = frame.text.name
        a["text_body"] = frame.text.as_string()
    return a


def graph_line(tree, scope):
    a = {}
    if hasattr(tree, "color_tag"):
        a["color_tag"] = bnl.Word(tree.color_tag)
    if hasattr(tree, "default_group_node_width"):
        a["node_width"] = float(bnl.number(tree.default_group_node_width))
    return bnl.Line("graph", scope, a)


def wires(tree, places):
    """The links the code alone would not draw as they are: through reroutes, from another Group
    Input than the first, or muted."""
    first_input = next((n for n in tree.nodes if n.bl_idname == "NodeGroupInput"), None)
    out = []
    # From tree.links alone: a socket's links wait for the tree's update, which a tree just built
    # has not had
    into = {l.to_node.name: l for l in tree.links if l.to_node.bl_idname == "NodeReroute"}
    feeding = {l.from_node.name for l in tree.links}
    ends = [l for l in tree.links if l.to_node.bl_idname != "NodeReroute"]
    # A reroute nothing goes out of ends a wire of its own
    ends += [into[r.name] for r in tree.nodes
             if r.bl_idname == "NodeReroute" and r.name not in feeding and r.name in into]
    for last in ends:
        chain = [last]
        while chain[0].from_node.bl_idname == "NodeReroute" and chain[0].from_node.name in into:
            chain.insert(0, into[chain[0].from_node.name])
        source = chain[0].from_node
        through = [l.to_node for l in chain[:-1]]
        muted = tuple(i for i, l in enumerate(chain) if l.is_muted)
        other_input = source.bl_idname == "NodeGroupInput" and source != first_input
        if not through and not muted and not other_input and source.bl_idname != "NodeReroute":
            continue
        if source.name not in places or last.to_node.name not in places:
            continue
        points = [end(places, source, chain[0].from_socket)]
        points += [places[r.name] for r in through]
        points.append(end(places, last.to_node, last.to_socket))
        a = {"muted": muted} if muted else {}
        out.append(bnl.Line("wire", " -> ".join(points), a))
    return out


def end(places, node, sock):
    if node.bl_idname == "NodeReroute":
        return places[node.name]
    key = socket_key(sock, node.inputs if sock.is_output is False else node.outputs)
    return f"{places[node.name]}({key if isinstance(key, int) else bnl.step(key)})"


def dynamic(node):
    """True for a node whose sockets are made from a list (a group's interface, a zone's or a node's
    items): their identifiers are the file's own, a tree built again numbers them anew."""
    return (node.bl_idname in ("NodeGroupInput", "NodeGroupOutput") or getattr(node, "node_tree", None) is not None
            or node.bl_idname in ZONE_INPUTS or node.bl_idname in ZONE_OUTPUTS
            or any(p.identifier.endswith("_items") for p in node.bl_rna.properties))


def socket_key(sock, sockets):
    """How a line names a socket: its identifier (`Vector_001`); on a dynamic node its name, its index
    among the sockets of its side when another has that name."""
    if not dynamic(sock.node):
        return sock.identifier
    if sum(s.name == sock.name for s in sockets) == 1:
        return sock.name
    return next(i for i, s in enumerate(sockets) if s == sock)


def find_socket(node, key, side):
    sockets = getattr(node, side)
    if isinstance(key, (int, float)):
        i = int(key)
        return sockets[i] if 0 <= i < len(sockets) else None
    if dynamic(node):
        return next((s for s in sockets if s.name == key), None)
    return next((s for s in sockets if s.identifier == key), None)


# .bnl -> tree


def ir_places(g, nodes, frames):
    """({address: the node the builder made}, {address: the frame}, {address: the address of the
    frame the code puts its node in}) for a graph the builder built."""
    in_frame = {}
    exprs, frame_blocks = bnl.addresses(g.origin, in_frame)
    kept = [n for n in g.nodes if n.id in nodes]
    placed = {p: nodes[n.id] for p, n in zip(ir_node_places(g, kept, exprs), kept) if p is not None}
    framed = {}
    for f in g.frames:
        place = frame_blocks.get(id(f.origin))
        if place is not None and f.id in frames:
            framed.setdefault(place, frames[f.id])
    return placed, framed, code_frames(exprs, in_frame)


def ir_node_places(g, ir_nodes, exprs):
    """The address of each of `ir_nodes`, None for one no address reaches."""
    scope = bnl.graph_place(g.origin.name)
    order = []
    for n in ir_nodes:
        if n.id == ir.GROUP_INPUT:
            place = f"{scope}::{bnl.INPUT}"
        elif n.id == ir.GROUP_OUTPUT:
            place = f"{scope}::{bnl.OUTPUT}"
        elif n.bl_idname in ZONE_INPUTS:
            base = exprs.get(id(n.origin))
            place = f"{base}::{bnl.INPUT}" if base is not None else None
        else:
            place = exprs.get(id(n.origin))
        order.append(place)
    return bnl.numbered(order)


def order(lines, graphs):
    """Put the nodes and the frames of the graphs in the order of the .bnl's lines, the order of the
    tree it was written from, before they are built: a tree is read in its order. What no line names
    keeps its place after the node before it."""
    rank = {line.place: i for i, line in enumerate(lines) if line.kind in ("node", "frame")}
    if not rank:
        return
    for g in graphs:
        if g.origin is None or g.module is not None:
            continue
        exprs, _frames = bnl.addresses(g.origin)
        keys, last = [], -1
        for p in ir_node_places(g, g.nodes, exprs):
            last = rank.get(p, last) if p is not None else last
            keys.append(last)
        g.nodes[:] = [n for _, _, n in sorted(zip(keys, range(len(keys)), g.nodes))]


def apply(lines, graphs, made, built):
    """Put the canvas of the .bnl lines back on the trees just built: `graphs` the ir.Graphs,
    `made` the builder's {graph name: (nodes, frames)}, `built` {graph name: tree}. A line that
    names nothing is dropped, as is any value Blender refuses: the trees stay as the code built them."""
    by_scope = {}
    for line in lines:
        scope = scope_of(line.place)
        if scope is not None:
            by_scope.setdefault(scope, []).append(line)
    for g in graphs:
        if g.origin is None or g.module is not None or g.name not in made:
            continue
        mine = by_scope.get(bnl.graph_place(g.origin.name))
        if mine:
            apply_graph(mine, g, built[g.name], *made[g.name])


def scope_of(place):
    m = re.match(r'^("(?:\\.|[^"\\])*"|[^:\s"]+)', place)
    return m.group(1) if m else None


def apply_graph(lines, g, tree, nodes, frames):
    placed, framed, in_frame = ir_places(g, nodes, frames)
    # What the code makes no node for: the other Group Inputs, the reroutes
    # In the order of their numbers, the order of the tree they were written from
    for line in sorted(lines, key=lambda l: copy_number(l.place)):
        if line.kind == "node" and line.place not in placed:
            idname = pseudo(line.place)
            if idname is not None:
                placed[line.place] = tree.nodes.new(idname)
    # A tree with no Group Input: the code's one goes when nothing comes out of it
    first = f"{bnl.graph_place(g.origin.name)}::{bnl.INPUT}"
    if any(l.kind == "graph" for l in lines) and not any(l.kind == "node" and l.place == first for l in lines):
        made = placed.pop(first, None)
        if made is not None and made.name not in {l.from_node.name for l in tree.links}:
            tree.nodes.remove(made)
    names = {}
    for line in lines:
        if line.kind == "graph":
            graph_apply(tree, line.attrs)
        elif line.kind == "frame" and line.place in framed:
            frame_apply(framed[line.place], line.attrs, names)
    for line in lines:
        if line.kind == "node" and line.place in placed:
            node_apply(placed[line.place], line.attrs, framed, in_frame.get(base_place(line.place)), names)
    # A frame the code made that the lines emptied and do not name: the tree had none there
    named = {framed[l.place] for l in lines if l.kind == "frame" and l.place in framed}
    for frame in [n for n in tree.nodes if n.bl_idname == "NodeFrame"]:
        if frame not in named and not any(n.parent == frame for n in tree.nodes):
            tree.nodes.remove(frame)
    for line in lines:
        if line.kind == "wire":
            wire_apply(tree, line, placed)
    # A Group Input of the code's that the wires left with nothing coming out: the tree had none there
    kept = set(placed.values())
    feeding = {l.from_node.name for l in tree.links}
    for made in [n for n in tree.nodes if n.bl_idname == "NodeGroupInput"]:
        if made not in kept and any(l.kind == "node" for l in lines) and made.name not in feeding:
            tree.nodes.remove(made)
    for line in lines:
        if line.kind == "node" and line.place in placed:
            sockets_apply(placed[line.place], line.attrs)
    rename(names)


def copy_number(place):
    m = re.search(r"~(\d+)$", place)
    return int(m.group(1)) if m else 1


def pseudo(place):
    """The node type of a place the code has no node for, else None."""
    last = place.rsplit("::", 1)[-1]
    base = last.split("~")[0]
    return {bnl.INPUT: "NodeGroupInput", bnl.REROUTE: "NodeReroute"}.get(base) if "::" in place else None


def safely(set_value):
    try:
        set_value()
    except (AttributeError, TypeError, ValueError, RuntimeError):
        pass  # a value this Blender does not take: the line says nothing to it


def graph_apply(tree, a):
    if "color_tag" in a:
        safely(lambda: setattr(tree, "color_tag", a["color_tag"]))
    if "node_width" in a:
        safely(lambda: setattr(tree, "default_group_node_width", a["node_width"]))


def frame_apply(frame, a, names):
    if "free" in a:
        frame.shrink = False
    if "label_size" in a:
        safely(lambda: setattr(frame, "label_size", a["label_size"]))
    if "text" in a:
        text = bpy.data.texts.get(a["text"])
        if text is None:
            text = bpy.data.texts.new(a["text"])
            text.from_string(a.get("text_body", ""))
        frame.text = text
    if "size" in a:
        safely(lambda: setattr(frame, "width", a["size"][0]))
        safely(lambda: setattr(frame, "height", a["size"][1]))
    if "at" in a:
        safely(lambda: setattr(frame, "location_absolute", a["at"]))
    if "name" in a:
        names[frame] = a["name"]


def node_apply(node, a, framed, code_frame, names):
    """`code_frame`: the address of the frame the code puts the node in, where a line that says
    nothing of its frame keeps it."""
    parent = a.get("parent", code_frame)
    frame = None if parent in (None, "none") else framed.get(parent)
    if (frame is not None or parent in (None, "none")) and node.parent != frame:
        node.parent = frame
    if "label" in a:
        node.label = a["label"]
    if "custom_color" in a:
        node.use_custom_color = True
    if "color" in a:
        safely(lambda: setattr(node, "color", a["color"][:3]))
    if "collapsed" in a:
        node.hide = True
    if "mute" in a:
        node.mute = True
    if "width" in a:
        safely(lambda: setattr(node, "width", a["width"]))
    if "height" in a:
        safely(lambda: setattr(node, "height", a["height"]))
    if "at" in a:
        safely(lambda: setattr(node, "location_absolute", a["at"]))
    if a.get("options") == "off":
        node.show_options = False
    # Off when the line says nothing: some nodes are made with their preview shown (Render Layers)
    safely(lambda: setattr(node, "show_preview", "preview" in a))
    safely(lambda: setattr(node, "show_texture", "texture" in a))
    if "warnings" in a:
        safely(lambda: setattr(node, "warning_propagation", a["warnings"]))
    for i, state in enumerate(as_tuple(a.get("panels", ()))):
        if i < len(getattr(node, "panel_states", ())):
            safely(lambda p=node.panel_states[i]: setattr(p, "is_collapsed", state == "closed"))
    for ident in ACTIVE_ROWS:
        if hasattr(node, ident):
            safely(lambda ident=ident: setattr(node, ident, int(a.get(ident, 0))))
    if "name" in a:
        names[node] = a["name"]


def sockets_apply(node, a):
    for side, key, prop in (("inputs", "hide_in", "hide"), ("outputs", "hide_out", "hide"),
                            ("inputs", "expand_in", "show_expanded"), ("outputs", "expand_out", "show_expanded"),
                            ("inputs", "pins", "pin_gizmo"), ("outputs", "pins_out", "pin_gizmo")):
        for k in as_tuple(a.get(key, ())):
            s = find_socket(node, k, side)
            if s is not None:
                safely(lambda s=s: setattr(s, prop, True))


def as_tuple(v):
    return v if isinstance(v, tuple) else (v,)




def wire_apply(tree, line, placed):
    points = []
    for address, ident in bnl.points(line.place):
        node = placed.get(address)
        if node is None:
            return  # an end or a point the code no longer has: the link stays as the code makes it
        points.append((node, bnl.parse_value(ident) if ident else None))
    if len(points) < 2:
        return
    (src_node, src_ident), (dst_node, dst_ident) = points[0], points[-1]
    src = find_socket(src_node, src_ident, "outputs") if src_ident is not None else src_node.outputs[0]
    dst = find_socket(dst_node, dst_ident, "inputs") if dst_ident is not None else dst_node.inputs[0]
    if src is None or dst is None:
        return
    muted = set(as_tuple(line.attrs.get("muted", ())))
    # The link the code made into that input, from the same output of any Group Input when the
    # source is one: it goes, the wire takes its place, in its place among a multi-input's links
    # (tree.links: a socket's links wait for the tree's update)
    order = sorted((l for l in tree.links if l.to_socket == dst), key=lambda l: -l.multi_input_sort_id)
    replaced = next((l for l in order if same_source(l, src)), None)
    # A reroute's sockets are made again when it is linked: each is looked up after
    prev = src
    for i, (n, _) in enumerate(points[1:-1]):
        if not any(l.to_socket == n.inputs[0] for l in tree.links):
            mute(tree.links.new(prev, n.inputs[0]), i in muted)
        prev = n.outputs[0]
    last = len(points) - 2
    if dst.is_multi_input and replaced is not None:
        froms = [None if l == replaced else l.from_socket for l in order]
        for l in order:
            tree.links.remove(l)
        # Blender joins the top link first and gives each new one the next id: the last made on top
        for f in reversed(froms):
            made = tree.links.new(f or prev, dst)
            if f is None:
                mute(made, last in muted)
        return
    if replaced is not None:
        tree.links.remove(replaced)
    mute(tree.links.new(prev, dst), last in muted)


def mute(link, muted):
    # Blender gives None for a link it does not make (into a socket that takes none)
    if link is not None and muted:
        link.is_muted = True


def same_source(link, src):
    if link.from_socket == src:
        return True
    return (link.from_node.bl_idname == "NodeGroupInput" and src.node.bl_idname == "NodeGroupInput"
            and link.from_socket.identifier == src.identifier)


def rename(names):
    """Give each node its name, through a free one first: two nodes may swap theirs."""
    for i, (node, _name) in enumerate(names.items()):
        if node.name != _name:
            node.name = f".bnl {i}"
    for node, name in names.items():
        if node.name != name:
            node.name = name
