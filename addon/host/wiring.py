"""The links of a tree as the reader follows them: who feeds whom, what an output reaches, which
nodes a zone's body holds."""

SKIP = {"NodeFrame", "NodeReroute"}


def resolve_links(tree, warn):
    """{node name: {input identifier: [(source node, source socket)]}}, reroutes followed."""
    incoming = {}
    for link in tree.links:
        if link.is_muted or link.to_node.bl_idname in SKIP or link.to_socket.is_unavailable:
            continue
        if not link.is_valid:
            warn(f"invalid link to '{link.to_node.name}' ignored")
            continue
        src = source(link)
        if src is None:
            continue
        per = incoming.setdefault(link.to_node.name, {})
        per.setdefault(link.to_socket.identifier, []).append((link.multi_input_sort_id, src))
    # In the order Blender joins them: the highest multi_input_sort_id (the top link) first
    for per in incoming.values():
        for ident, links in per.items():
            per[ident] = [src for _order, src in sorted(links, key=lambda x: -x[0])]
    return incoming


def source(link, depth=0):
    node, sock = link.from_node, link.from_socket
    while node.bl_idname == "NodeReroute":
        links = [l for l in node.inputs[0].links if not l.is_muted]
        if not links or depth > 1000:
            return None
        node, sock = links[0].from_node, links[0].from_socket
        depth += 1
    if node.bl_idname in SKIP:
        return None
    return node, sock


class Wiring:
    """`incoming` = {node name: {input identifier: [(source node, source socket)]}} (resolve_links);
    `pairs` = {zone output name: its input node}: a zone's output reaches its input even when no
    link joins them."""

    def __init__(self, tree, incoming, pairs):
        self.tree = tree
        self.incoming = incoming
        self.pairs = pairs

    def reach(self, starts):
        reached = []
        stack = [n for n in starts if n is not None]
        seen = set()
        while stack:
            n = stack.pop()
            if n.name in seen:
                continue
            seen.add(n.name)
            reached.append(n)
            for links in self.incoming.get(n.name, {}).values():
                stack.extend(src for src, _sock in links)
            if n.name in self.pairs:
                stack.append(self.pairs[n.name])
        return reached

    def dead_roots(self, live):
        """The nodes that reach no output and that no other such node uses, in tree order.

        A viewer, a gizmo, a warning act by being there: each is written as a statement
        that nothing reads, and what feeds it inline or by name as anywhere else.
        """
        names = {n.name for n in live}
        dead = [n for n in self.tree.nodes if n.name not in names and n.bl_idname not in SKIP
                and n.bl_idname not in ("NodeGroupInput", "NodeGroupOutput")]
        used = {src.name for n in dead for links in self.incoming.get(n.name, {}).values() for src, _s in links}
        # A zone's input belongs to its output's statement
        used |= {self.pairs[n.name].name for n in dead if n.name in self.pairs}
        return [n for n in dead if n.name not in used]

    def zones(self, reached):
        """{node name: name of the Repeat output whose body holds it}, the innermost zone.

        A node is in a zone when it depends on the zone's input and the zone's output
        depends on it, as Blender decides.
        """
        depends = {}

        def on(n, rin):
            k = (n.name, rin.name)
            if k not in depends:
                depends[k] = False  # a cycle is no dependency
                depends[k] = any(src == rin or on(src, rin)
                                 for links in self.incoming.get(n.name, {}).values() for src, _s in links)
            return depends[k]

        members = {}
        names = {n.name for n in reached}
        for rout, rin in self.pairs.items():
            if rout not in names:
                continue
            inside, stack, seen = set(), [self.tree.nodes[rout]], set()
            while stack:
                n = stack.pop()
                for links in self.incoming.get(n.name, {}).values():
                    for src, _s in links:
                        if src.name in seen or src == rin:
                            continue
                        seen.add(src.name)
                        if on(src, rin):
                            inside.add(src.name)
                            stack.append(src)
            members[rout] = inside
        # A node whose output goes nowhere is in the zone whose input it depends on, short of
        # its output: Blender keeps it there
        used = {src.name for ins in self.incoming.values() for links in ins.values() for src, _s in links}
        ends = {name for name, rin in self.pairs.items()}
        within = {}

        def short_of(n, rin, rout):
            k = (n.name, rin.name)
            if k not in within:
                within[k] = False
                within[k] = any(src == rin or (src.name != rout and short_of(src, rin, rout))
                                for links in self.incoming.get(n.name, {}).values() for src, _s in links)
            return within[k]

        for n in reached:
            if n.name in used or n.name in ends or any(n.name in m for m in members.values()) \
                    or n in self.pairs.values():
                continue
            for rout, rin in self.pairs.items():
                if rout in names and short_of(n, rin, rout):
                    members[rout].add(n.name)
        zone_of = {}
        for rout, inside in sorted(members.items(), key=lambda kv: len(kv[1])):
            for name in inside:
                zone_of.setdefault(name, rout)
        # The input sits where its output sits
        for rout, rin in self.pairs.items():
            if rout in zone_of:
                zone_of[rin.name] = zone_of[rout]
        return zone_of
