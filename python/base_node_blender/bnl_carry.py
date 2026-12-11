"""Carry the layout of a .bnl over to the code of its .bn, once that code was edited.

A .bnl holds a copy of the code its layout was written for. When the .bn beside it has another code
(edited by hand, by a merge, by a tool that does not know .bnl), the .bn wins: its layout lines are
moved from the old code's addresses to the new code's, matching the two syntax trees node by node,
as a diff does, rather than by address alone (spec/bnl.md of base-node-language, "In step or not"):

- a statement renamed, with the same expression, keeps its lines under its new name;
- a node moved to another argument, a statement split or joined: the node is found by what it
  calls and what feeds it, and its lines follow;
- a node of the new code with no match gets no line: the host places it;
- a node of the old code that is gone takes its lines with it.

Nothing here reads a host: the lines are moved as text, their attributes untouched.
"""

from __future__ import annotations

import dataclasses
import hashlib
import re

from . import bnl
from ._core import ast, parse

__all__ = ["carry"]


def carry(old_code, new_code, lines):
    """The layout lines written for `old_code`, moved to the addresses of `new_code`; those that name
    what the new code no longer has are dropped. When either code does not parse, the lines are
    given back as they are, to be applied by address."""
    old, new = _trees(old_code), _trees(new_code)
    if old is None or new is None:
        return list(lines)
    moves = _Moves(old, new)
    out = []
    for line in lines:
        moved = moves.line(line)
        if moved is not None:
            out.append(moved)
    return out


# The two codes


def _trees(code):
    """{graph place: _Tree} of a code, None when it does not parse."""
    try:
        file = parse(code)
    except Exception:  # a code that does not parse: nothing to match it with
        return None
    return {bnl.graph_place(g.name): _Tree(g) for g in file.graphs}


IGNORED_FIELDS = {"line", "col", "end"}


class _Tree:
    """The nodes of one graph's code: by address, each with its kind, what feeds it, and two
    fingerprints of what it computes (one with its literals, one without)."""

    def __init__(self, graph):
        self.owners = bnl.owners(graph)  # address -> expression
        self.kids = {}     # id of an expression -> ids of the expressions that feed it
        self.strict = {}   # id -> fingerprint, its literals included
        self.loose = {}    # id -> fingerprint, its literals left out
        self._busy = set()
        self._body(graph.body, {})
        self.nodes = {a: e for a, e in self.owners.items() if _head(e) is not None}
        self.place_of = {id(e): a for a, e in self.nodes.items()}
        feeds = {}
        for i, kids in self.kids.items():
            for k in kids:
                feeds.setdefault(k, []).append(i)
        # address -> the addresses of what feeds its node and of what it feeds
        self.neighbours = {a: {self.place_of[i] for i in [*self.kids.get(id(e), []), *feeds.get(id(e), [])]
                               if i in self.place_of} for a, e in self.nodes.items()}

    def _body(self, body, outer):
        env = dict(outer)
        statements = list(_statements(body))
        for s in statements:
            if isinstance(s, ast.Assign):
                env[s.name] = s.value
        for s in statements:
            if isinstance(s, ast.Assign):
                self._print(s.value, env)
            elif isinstance(s, ast.Return) and s.value is not None:
                for value in _returned(s.value):
                    self._print(value, env)
        return env

    def _print(self, e, env):
        """(strict, loose) fingerprints of `e`, a name being what it is bound to."""
        if isinstance(e, ast.Ref):
            bound = env.get(e.name)
            if bound is None or id(bound) in self._busy:
                return ("ref", e.name), ("ref", e.name)
            return self._print(bound, env)
        if isinstance(e, (ast.Number, ast.String, ast.Bool)):
            return ("lit", e.value), ("lit",)
        if id(e) in self.strict:
            return self.strict[id(e)], self.loose[id(e)]
        self._busy.add(id(e))
        parts, kids = [], []
        for word, child in _children(e):
            strict, loose = self._print(child, env)
            parts.append((word, strict, loose))
            fed = _fed_by(child, env)
            if fed is not None:
                kids.append(id(fed))
        for body in _bodies(e):
            inner = self._body(body, env)
            for s in _statements(body):
                if isinstance(s, ast.Return) and s.value is not None:
                    for value in _returned(s.value):
                        strict, loose = self._print(value, inner)
                        parts.append(("return", strict, loose))
        self._busy.discard(id(e))
        head = (_head(e), _settings(e))
        self.strict[id(e)] = _digest(head, [(w, s) for w, s, _ in parts])
        self.loose[id(e)] = _digest(head, [(w, l) for w, _, l in parts])
        self.kids[id(e)] = kids
        if isinstance(e, ast.Pipe) and isinstance(e.call, ast.Member):
            self._access(e.call, e)
        return self.strict[id(e)], self.loose[id(e)]

    def _access(self, member, pipe):
        """An access on a pipe, `a |> F().x`: its node is fed by the pipe's."""
        head = (_head(member), None)
        self.strict[id(member)] = _digest(head, [("target", self.strict[id(pipe)])])
        self.loose[id(member)] = _digest(head, [("target", self.loose[id(pipe)])])
        self.kids[id(member)] = [id(pipe)]


def _statements(body):
    """The statements of a body, those of its frames too."""
    for s in body:
        if isinstance(s, ast.Frame):
            yield from _statements(s.body)
        else:
            yield s


def _returned(value):
    return [f.value for f in value.fields] if isinstance(value, ast.Record) else [value]


def _children(e):
    """(word, expression) of what an expression takes, in the order of its address steps."""
    if isinstance(e, ast.Pipe):
        return [("0", e.left), *_args(_piped(e).args, first=1)]
    if isinstance(e, (ast.Call, ast.BodyCall)):
        return _args(e.args)
    if isinstance(e, ast.Member):
        return [("target", e.target)]
    if isinstance(e, ast.BinOp):
        return [("0", e.left), ("1", e.right)]
    if isinstance(e, (ast.Neg, ast.Not)):
        return [("0", e.value)]
    if isinstance(e, ast.Cond):
        return [("0", e.cond), ("1", e.then), ("2", e.orelse)]
    if isinstance(e, ast.Tuple):
        return [(str(i), item) for i, item in enumerate(e.items)]
    return []


def _args(args, first=0):
    out, i = [], first
    for a in args:
        if a.name is None:
            out.append((str(i), a.value))
            i += 1
        else:
            out.append((a.name, a.value))
    return out


def _piped(pipe):
    """The call a pipe is written around: `a |> F(b)` is `F(a, b)`, `a |> F(b).x` its output `x`."""
    return pipe.call.target if isinstance(pipe.call, ast.Member) else pipe.call


def _bodies(e):
    return [e.body] if isinstance(e, (ast.BodyCall, ast.NamelessGraph)) else []


def _fed_by(child, env):
    """The expression that feeds an input: a name's bound one; None for a literal or a graph input."""
    seen = set()
    while isinstance(child, ast.Ref) and child.name in env and child.name not in seen:
        seen.add(child.name)
        child = env[child.name]
    if isinstance(child, (ast.Ref, ast.Number, ast.String, ast.Bool)):
        return None
    return child


def _head(e):
    """What a node of `e` is (its callee, its operator), None for what makes no node."""
    if isinstance(e, ast.Pipe):
        return _head(_piped(e))
    if isinstance(e, ast.Call):
        return ("call", e.name, _plain(e.type_args))
    if isinstance(e, ast.BodyCall):
        return ("body", e.name)
    if isinstance(e, ast.Member):
        return ("member", e.socket)
    if isinstance(e, ast.BinOp):
        return ("op", e.op)
    if isinstance(e, (ast.Neg, ast.Not, ast.Cond, ast.Tuple, ast.NamelessGraph)):
        return (type(e).__name__,)
    return None


def _settings(e):
    return _plain(getattr(_piped(e) if isinstance(e, ast.Pipe) else e, "settings", None))


def _plain(value):
    """A value of the syntax tree as plain tuples, without the places in the text."""
    if dataclasses.is_dataclass(value):
        return (type(value).__name__, *((f.name, _plain(getattr(value, f.name)))
                                        for f in dataclasses.fields(value) if f.name not in IGNORED_FIELDS))
    if isinstance(value, (list, tuple)):
        return tuple(_plain(v) for v in value)
    return value


def _digest(head, parts):
    return hashlib.sha1(repr((head, parts)).encode("utf-8")).hexdigest()[:20]


# The matching


class _Moves:
    """Old address -> new address, for every node the two codes share, and the graphs themselves."""

    def __init__(self, old, new):
        self.old_nodes = {a for t in old.values() for a in t.nodes}
        self.moved = {}
        for old_place, new_place in _graph_pairs(old, new):
            self.moved[old_place] = new_place
            self.moved.update(_Match(old[old_place], new[new_place]).pairs)

    def line(self, line):
        """The line at its new place, None when what it names is gone."""
        if line.kind == "wire":
            points = []
            for address, socket in bnl.points(line.place):
                moved = self.place(address)
                if moved is None:
                    return None
                points.append(moved if socket is None else f"{moved}({socket})")
            return bnl.Line(line.kind, " -> ".join(points), dict(line.attrs))
        moved = self.place(line.place)
        return None if moved is None else bnl.Line(line.kind, moved, dict(line.attrs))

    def place(self, place):
        """A place moved to the new code: a node's by its match, anything else (a frame, a Group
        Input, a reroute) by the scope it sits in. None for a node the new code does not have."""
        base, copy = _split_copy(place)
        if base in self.old_nodes:
            moved = self.moved.get(base)
            return None if moved is None else moved + copy
        scopes = _scopes(base)
        for i in range(len(scopes), 0, -1):
            prefix = "::".join(scopes[:i])
            if prefix in self.moved:
                return "::".join([self.moved[prefix], *scopes[i:]]) + copy
        return place


def _split_copy(place):
    m = re.search(r"~\d+$", place)
    return (place[:m.start()], m.group()) if m else (place, "")


def _scopes(place):
    """A place split at its `::`, those outside quotes."""
    parts, quoted, start, i = [], False, 0, 0
    while i < len(place):
        c = place[i]
        if quoted and c == "\\":
            i += 1
        elif c == '"':
            quoted = not quoted
        elif not quoted and place.startswith("::", i):
            parts.append(place[start:i])
            start = i + 2
            i += 1
        i += 1
    parts.append(place[start:])
    return parts


def _graph_pairs(old, new):
    """(old graph place, new graph place): by name; one graph left on each side is that one renamed."""
    pairs = [(p, p) for p in old if p in new]
    left_old = [p for p in old if p not in new]
    left_new = [p for p in new if p not in old]
    if len(left_old) == 1 and len(left_new) == 1:
        pairs.append((left_old[0], left_new[0]))
    return pairs


class _Match:
    """The nodes of an old and a new graph paired, most certain first: the same computation, the same
    one but for its literal values, the same kind fed by or feeding paired nodes, the same kind at the
    same address, the one node of its kind left on each side."""

    def __init__(self, old, new):
        self.old, self.new = old, new
        self.pairs = {}  # old address -> new address
        self._back = {}  # new address -> old address
        self._old_free = dict(old.nodes)  # address -> expression, those not paired yet
        self._new_free = dict(new.nodes)
        self._by_fingerprint(old.strict, new.strict)
        self._by_fingerprint(old.loose, new.loose)
        self._by_neighbours()
        self._by_address()
        self._by_kind()

    def _pair(self, old_place, new_place):
        self.pairs[old_place] = new_place
        self._back[new_place] = old_place
        del self._old_free[old_place]
        del self._new_free[new_place]

    def _by_fingerprint(self, old_prints, new_prints):
        """Pair the nodes of one fingerprint, in the order of the text."""
        groups = {}
        for place, e in self._new_free.items():
            groups.setdefault((_head(e), new_prints.get(id(e))), []).append(place)
        for place, e in list(self._old_free.items()):
            key = (_head(e), old_prints.get(id(e)))
            if key[1] is not None and groups.get(key):
                self._pair(place, groups[key].pop(0))

    def _by_neighbours(self):
        """Pair a node with the one of its kind that the most of its paired neighbours border on,
        when no other one does as much; again until nothing more pairs."""
        paired = True
        while paired:
            paired = False
            for new_place, e in list(self._new_free.items()):
                best = self._best_neighbour(new_place, e)
                if best is not None:
                    self._pair(best, new_place)
                    paired = True

    def _best_neighbour(self, new_place, e):
        partners = {self._back[n] for n in self.new.neighbours[new_place] if n in self._back}
        if not partners:
            return None
        scores = {}
        for old_place in {o for p in partners for o in self.old.neighbours[p] if o in self._old_free}:
            if _head(self._old_free[old_place]) == _head(e):
                scores[old_place] = len(partners & self.old.neighbours[old_place])
        if not scores:
            return None
        top = max(scores.values())
        best = [p for p, score in scores.items() if score == top]
        return best[0] if len(best) == 1 else None

    def _by_address(self):
        for place, e in list(self._old_free.items()):
            other = self._new_free.get(place)
            if other is not None and _head(other) == _head(e):
                self._pair(place, place)

    def _by_kind(self):
        kinds_old, kinds_new = {}, {}
        for place, e in self._old_free.items():
            kinds_old.setdefault(_head(e), []).append(place)
        for place, e in self._new_free.items():
            kinds_new.setdefault(_head(e), []).append(place)
        for kind, places in kinds_old.items():
            if len(places) == 1 and len(kinds_new.get(kind, [])) == 1:
                self._pair(places[0], kinds_new[kind][0])
