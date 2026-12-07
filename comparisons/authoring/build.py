"""Build a tree with a Python authoring library, then read it back as .bn with Base Node.

    blender -b --python build.py -- tuple_tiles.geonodes.py "tuple tiles"
    blender -b --python build.py -- defaults.py

geonodes and nodebpy are found next to this script:
    git clone https://github.com/al1brn/geonodes.git         (commit 8d5ef64)
    pip install --target nodebpy_lib --python-version 3.13 --only-binary=:all: nodebpy==530.0.3
"""
import bpy, sys, os, addon_utils, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "nodebpy_lib")]
args = sys.argv[sys.argv.index("--") + 1:]
# geonodes looks its script up in Blender's text blocks to report errors: run it from one
text = bpy.data.texts.load(os.path.join(HERE, args[0]))
exec(compile(text.as_string(), text.name, "exec"), {"__name__": "__main__"})
if len(args) > 1:
    addon_utils.enable("bl_ext.basenode_ludopant_com.base_node", default_set=True)
    reader = importlib.import_module("bl_ext.basenode_ludopant_com.base_node.host.reader")
    tree = bpy.data.node_groups[args[1]]
    print(f"{len(tree.nodes)} nodes, {len(tree.links)} links")
    print(reader.export_tree(tree)[0])
