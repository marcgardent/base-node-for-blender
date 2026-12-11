"""The records and enums of a group, kept on it for Tree → Text.

A record is a Bundle socket, an enum an Int: what Blender holds says nothing of the types a text
wrote. The builder keeps beside each group what records.interface says of its graph, the types its
text saw and the type of each input and output that was a record, an enum or a table, as JSON, the
sockets by their identifiers so that a socket renamed in Blender keeps its type; the reader gets it
back by the keys the text gives the sockets, for lift.
"""

import json

from ..blender import parse, records
from . import modules
from .schema import socket_keys

KEPT = "base_node_records"
SIDES = ("INPUT", "OUTPUT")


def keep(tree, g, ids):
    """Keep on `tree` what it cannot say of the records and enums of `g` (an ir.Graph), its sockets by
    their identifiers (`ids`: {(side, key): identifier}); nothing for a graph of a text without any."""
    info = records.interface(getattr(g, "origin", None))
    if info is None:
        tree.pop(KEPT, None)
        return
    kept = {"types": info["types"]}
    for side in SIDES:
        kept[side] = {ids[(side, k)]: v for k, v in info[side].items() if (side, k) in ids}
    tree[KEPT] = json.dumps(kept)


def of(tree):
    """What `keep` kept on a group, its sockets by their keys, with "outputs", the keys of all its
    outputs; None for a group that keeps nothing."""
    try:
        kept = json.loads(tree.get(KEPT, ""))
    except (TypeError, ValueError):
        return None
    if not isinstance(kept, dict):
        return None
    out = {"types": [t for t in kept.get("types", []) if isinstance(t, str)]}
    for side in SIDES:
        keys = socket_keys(tree, side)
        out[side] = {keys[i]: v for i, v in kept.get(side, {}).items() if i in keys and isinstance(v, dict)}
    out["outputs"] = list(socket_keys(tree, "OUTPUT").values())
    return out


def brought(uses):
    """The names of the types the modules of these uses declare, which a use brings: those found."""
    names = set()
    for u in uses:
        try:
            names |= {t.name for t in parse(*modules.load(u.name, u.source)).types}
        except Exception:
            continue  # a module not found brings nothing: the text declares what it needs
    return names
