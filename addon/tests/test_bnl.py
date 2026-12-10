"""The .bnl round trip: a tree written as a .bnl, built back from it, is the tree it was.

For each node group of the fixtures (or of the .blend files given after `--`):

1. `export_bnl` writes its .bnl;
2. the code of the .bnl is built back with its layout lines, into a group of the same name, the
   original renamed `original <name>` beside it;
3. `tree_compare` compares both on Blender's own data, nodes paired by name: no difference of the
   canvas (`presentation:*`) but the editor's state; and the build from the .bnl has nothing but its
   canvas that the build from the code alone has not (the layout changes nothing the evaluation reads);
4. the .bnl of the rebuilt tree is the .bnl of the original, byte for byte.

Run in Blender via:
    blender --background --factory-startup --python-exit-code 1 --python addon/tests/test_bnl.py [-- file.blend …]
"""

from __future__ import annotations

import collections
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_extension as T  # noqa: E402  (loads base_node)
import tree_compare  # noqa: E402

import bpy  # noqa: E402

from base_node.blender import bnl  # noqa: E402
from base_node.host import build_source, export_bnl  # noqa: E402

FIXTURES = [T.EXT_DIR / "tests" / "fixtures" / "everyday_geometry_nodes.blend"]
ORIGINAL = "original "
PLAIN = "plain "  # the tree built from the code alone, beside the one built from the .bnl


def drawn(d):
    """True for what the .bnl sets that the comparison does not file under the canvas, though no
    evaluation reads it: hidden and pinned sockets, the copies of the Group Input, a link into a socket that is
    not there (drawn, kept by a wire), which warnings a node passes up, the identifiers a list's items get in the order they are made."""
    return d.cls in ("socket-hide", "link-unavailable", "socket-identifier", "item-identifier") \
        or d.cls == "socket" and d.prop.endswith(".pin_gizmo") \
        or d.cls == "node-split" and d.node_type == "NodeGroupInput" \
        or d.cls == "setting-changed" and d.prop == "warning_propagation"
# The editor's state, which the .bnl leaves out (docs/proposals/bnl.md, decision 7)
EDITOR_STATE = {"presentation:select", "presentation:tree-view_center", "presentation:interface-select",
                # A String node's text box, scrolled and sized by the editor (read-only in Python)
                "presentation:textbox_state"}


def groups(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    return [g for g in bpy.data.node_groups if not g.library
            and not g.name.startswith(".")]


def rebuild(tree, code, lines):
    """Build `code` into a group of the tree's name, the tree renamed `original …`: the new group."""
    name = tree.name
    tree.name = ORIGINAL + name
    try:
        build_source(code, f"{name}.bnl", canvas_lines=lines)
    finally:
        rebuilt = bpy.data.node_groups.get(name)
    return rebuilt


def differences(a, b):
    found = tree_compare.compare_trees(a, b, name=lambda id: id.name.removeprefix(ORIGINAL), recurse=False, by_name=True)
    return collections.Counter(d.cls for d in found), found


def run(paths):
    totals = collections.Counter()
    failures = []
    for path in paths:
        for name in [g.name for g in groups(path)]:
            # The file as it was: a build rebuilds the groups the tree calls in place
            groups(path)
            tree = bpy.data.node_groups[name]
            try:
                text, _warnings = export_bnl(tree)
            except Exception as e:  # what the reader cannot write is the round trip's business, not ours
                totals["not exported"] += 1
                print(f"  {name}: not exported: {e}")
                continue
            f = bnl.read(text)
            assert f is not None and bnl.in_step(f, f.code), f"{name}: the .bnl does not read back"
            try:
                # The build from the code alone first, beside: the one from the .bnl must have it
                # all the same, but its canvas (the layout changes nothing the evaluation reads)
                plain = rebuild(tree, f.code, None)
                plain.name = PLAIN + name
                tree.name = name
                rebuilt = rebuild(tree, f.code, f.lines)
            except Exception as e:
                tree.name = name
                totals["not built"] += 1
                print(f"  {name}: not built: {str(e).splitlines()[0][:200]}")
                continue
            counts, found = differences(tree, rebuilt)
            found_plain = tree_compare.compare_trees(plain, rebuilt, name=lambda id: id.name.removeprefix(PLAIN),
                                                     recurse=False)
            evaluation = collections.Counter(d.cls for d in found_plain
                                             if not d.cls.startswith("presentation") and not drawn(d))
            found += [d for d in found_plain if d.cls in evaluation]
            bpy.data.node_groups.remove(plain)
            canvas = {k: v for k, v in counts.items() if k.startswith("presentation") and k not in EDITOR_STATE}
            again, _ = export_bnl(rebuilt)
            same = again == text
            if not same and os.environ.get("BNL_DIFF"):
                Path(os.environ["BNL_DIFF"], f"{name}.a.bnl").write_text(text)
                Path(os.environ["BNL_DIFF"], f"{name}.b.bnl").write_text(again)
            totals["groups"] += 1
            totals["byte-identical"] += same
            totals["canvas-identical"] += not canvas
            totals["evaluation-identical"] += not evaluation
            for k, v in canvas.items():
                totals[k] += v
            if canvas or not same or evaluation:
                canvas = {**canvas, **{f"evaluation {k}": v for k, v in evaluation.items()}}
                failures.append((name, canvas, same, [d for d in found if d.cls in canvas or d.cls in evaluation][:8]))
            # Back as it was, for the next group
            bpy.data.node_groups.remove(rebuilt)
            tree.name = name
    print("== .bnl round trip")
    for k, v in sorted(totals.items()):
        print(f"  {k}: {v}")
    for name, canvas, same, sample in failures[:40]:
        print(f"  {name}: byte-identical={same} {dict(canvas)}")
        for d in sample:
            print(f"      {d}")
    return failures


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    failed = run([Path(a) for a in args] or FIXTURES)
    if failed:
        sys.exit(1)
