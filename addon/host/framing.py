"""Frames around statements: the blocks a graph's body is written in, and the notes."""

from ..lang import ast
from ..blender.ir import ZONE_OUTPUTS


class Framer:
    """Writes a body's statements into the blocks of their frames. `holders` gets what holds the
    comments of each statement (see comments.write); `warn(message)` reports a split frame. A frame
    is opened once for the whole graph: zone bodies and the graph's body share `opened`."""

    def __init__(self, tree, index, holders, warn):
        self.tree = tree
        self.index = index
        self.holders = holders
        self.warn = warn
        self.opened = set()  # frames written as blocks so far
        self.block_frame = {}  # id of a block written for a frame -> that frame's name
        self.note_frame = {}  # id of a block written for a note -> that frame's name

    def framed(self, statements, base=(), notes=True):
        """[(node, statement)] in order -> the body, with frames as blocks around their statements.

        A repeat body is framed inside the frames `base` of its statement; notes go in the graph's body.
        """
        body = []
        stack = [(None, body)]
        # Shared with the repeat bodies, framed first: a frame opened there is no note
        opened = self.opened
        blocks = {}
        for node, stmt in statements:
            if node is not None:
                # A zone's return goes with its output node, which its statement holds too
                zone_return = isinstance(stmt, ast.Return) and node.bl_idname in ZONE_OUTPUTS
                self.holders[id(stmt)] = (node, "return_" if zone_return else "")
            path = frame_path(node) if node is not None else []
            path = path[len(base):] if [f.name for f in path[:len(base)]] == [f.name for f in base] else []
            names = [f.name for f in path]
            while len(stack) > 1 and stack[-1][0].name not in names:
                stack.pop()
            for f in path[len(stack) - 1:]:
                block = self.frame(f)
                # Which blocks go on with an earlier one is decided in text order, see continuations
                self.block_frame[id(block)] = f.name
                opened.add(f.name)
                blocks.setdefault(f.name, block)
                stack[-1][1].append(block)
                stack.append((f, block.body))
            stack[-1][1].append(stmt)

        if not notes:
            return body
        # Frames around no exported node are notes, written where their parent is
        frames = sorted((n for n in self.tree.nodes if n.bl_idname == "NodeFrame"), key=lambda n: self.index[n.name])

        def note(f):
            block = blocks[f.name] = self.frame(f)
            self.note_frame[id(block)] = f.name
            block.body = [note(c) for c in frames if frame_name(c) == f.name and c.name not in opened]
            return block

        for f in frames:
            if f.name in blocks or f.name in opened:
                continue
            parent = frame_name(f)
            # A note in a frame of a repeat body is not written
            if parent is None or parent in blocks:
                where = body if parent is None else blocks[parent].body
                # Before the return, which nothing may follow
                at = len(where) - 1 if where and holds_return(where[-1]) else len(where)
                where.insert(at, note(f))
        return body

    def continuations(self, body):
        """Write `"Title" .. {` for each block that goes on with a frame already written.

        The bodies of zones are framed before the statements around them, so this is decided
        once the graph's body is whole, in the order the checker reads it: a block goes on
        with the last frame of its title under the same parent frame, zone bodies included.
        """
        last = {}  # (parent instance, title) -> (frame name, instance)
        seen, split = set(), set()

        def walk(statements, parent):
            for s in statements:
                if isinstance(s, ast.Assign) and isinstance(s.value, ast.BODIES):
                    walk(s.value.body, parent)
                    continue
                name = self.block_frame.get(id(s)) if isinstance(s, ast.Frame) else None
                if name is None:
                    continue  # a statement, or a note: no node of the text lands in it
                instance = id(s)
                known = last.get((parent, s.label))
                if known is not None and known[0] == name:
                    s.continued, s.color = True, None
                    instance = known[1]
                elif name in seen and name not in split:
                    split.add(name)
                    f = self.tree.nodes[name]
                    self.warn(f"frame '{f.label or f.name}' is split: its nodes depend on "
                              "nodes of another frame that depend on them")
                seen.add(name)
                if s.body:
                    last[(parent, s.label)] = (name, instance)
                walk(s.body, instance)

        walk(body, None)

    def frame_comments(self, body):
        """The comments of each frame go with the first block written for it."""
        seen = set()

        def walk(statements):
            for s in statements:
                if isinstance(s, ast.Assign) and isinstance(s.value, ast.BODIES):
                    walk(s.value.body)
                elif isinstance(s, ast.Frame):
                    name = self.block_frame.get(id(s), self.note_frame.get(id(s)))
                    if name is not None and name not in seen and not s.continued:
                        seen.add(name)
                        self.holders[id(s)] = (self.tree.nodes[name], "")
                    walk(s.body)

        walk(body)

    def frame(self, f):
        label = f.label or None
        color = tuple(f.color) if f.use_custom_color else None
        return ast.Frame(label, color, [], 0, 0)



def frame_name(node):
    parent = node.parent
    return parent.name if parent is not None and parent.bl_idname == "NodeFrame" else None


def frame_path(node):
    """The frames around a node, outermost first."""
    path = []
    parent = node.parent
    while parent is not None and parent.bl_idname == "NodeFrame":
        path.insert(0, parent)
        parent = parent.parent
    return path


def shared(a, b):
    n = 0
    while n < len(a) and n < len(b) and a[n].name == b[n].name:
        n += 1
    return n


def holds_return(s):
    return isinstance(s, ast.Return) or isinstance(s, ast.Frame) and any(holds_return(i) for i in s.body)
