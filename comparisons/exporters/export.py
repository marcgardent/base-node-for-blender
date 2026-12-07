"""Build a .bn file with the Base Node add-on, then export the tree with Tree Clipper,
Node Runner, Code2node, NodeToPython and nodebpy, each through its own code.

    blender -b --python export.py -- /path/to/file.bn /path/to/output_dir
"""
import bpy, sys, addon_utils, traceback
# Clones of the three add-ons, next to this script:
#   git clone https://github.com/Algebraic-UG/tree_clipper.git
#   git clone https://github.com/Noah4ever/node_runner.git
#   git clone https://github.com/Zoophish/code2node.git
#   git clone https://github.com/BrendanParmer/NodeToPython.git
# and nodebpy with ruff (it formats its output with ruff when ruff is there):
#   pip install --target nodebpy_lib --python-version 3.13 --only-binary=:all: nodebpy==530.0.3 ruff
import os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "tree_clipper/packages/tree_clipper/src"), HERE, os.path.join(HERE, "code2node"), os.path.join(HERE, "nodebpy_lib")]
src, outdir = sys.argv[sys.argv.index("--")+1:]
addon_utils.enable("bl_ext.basenode_ludopant_com.base_node", default_set=True)
before = set(bpy.data.node_groups.keys())
bpy.ops.base_node.import_bn(filepath=src)
new = [t for t in bpy.data.node_groups if t.name not in before]
users = {n.node_tree.name for t in new for n in t.nodes if getattr(n, "node_tree", None)}
root = [t for t in new if t.name not in users][-1]
base = src.rsplit("/",1)[1][:-3]
try:
    from tree_clipper.export_nodes import ExportIntermediate, ExportParameters
    from tree_clipper.specific_handlers import BUILT_IN_EXPORTER
    x = ExportIntermediate(ExportParameters(is_material=False, name=root.name, specific_handlers=BUILT_IN_EXPORTER, export_sub_trees=True, debug_prints=False, write_from_roots=False))
    while x.step(): pass
    open(f"{outdir}/{base}.treeclipper.json","w").write(x.export_to_str(compress=False, json_indent=4))
    open(f"{outdir}/{base}.treeclipper.txt","w").write(x.export_to_str(compress=True, json_indent=4))
except Exception: traceback.print_exc()
try:
    from node_runner.serialize import serialize_node_tree
    from node_runner.operators import _build_export_string
    from node_runner.encoding import FORMAT_JSON, FORMAT_AI_JSON, FORMAT_XML, FORMAT_HASH
    data = serialize_node_tree(root, selected_node_names=[n.name for n in root.nodes])
    for fmt, ext in [(FORMAT_JSON,"noderunner.json"),(FORMAT_AI_JSON,"noderunner.ai.json"),(FORMAT_XML,"noderunner.xml"),(FORMAT_HASH,"noderunner.hash.txt")]:
        open(f"{outdir}/{base}.{ext}","w").write(_build_export_string(data, root.name, fmt))
except Exception: traceback.print_exc()
try:
    from code2node import core, format
    open(f"{outdir}/{base}.code2node.nodes","w").write("\n".join(format.serialise(core.tree_to_ir(t, verbose=False)) for t in new))
except Exception: traceback.print_exc()
try:
    # NodeToPython writes its script to the clipboard (empty in background mode) or as an
    # add-on: export the add-on, keep its module without the operator that wraps the script
    import tempfile, zipfile, re
    bpy.context.preferences.extensions.repos.new(name="NodeToPython", module="ntp_repo", custom_directory=os.path.join(HERE, "NodeToPython"), source='USER')
    bpy.ops.preferences.addon_enable(module="bl_ext.ntp_repo.NodeToPython")
    scene = bpy.context.scene
    scene.ntp_geometry_node_group_slots.add().node_tree = root
    tmp = tempfile.mkdtemp()
    scene.ntp_options.mode = 'ADDON'
    scene.ntp_options.dir_path = tmp
    scene.ntp_options.name = base + "_ntp"
    bpy.ops.ntp.export()
    with zipfile.ZipFile(os.path.join(tmp, base + "_ntp.zip")) as z:
        name = next(n for n in z.namelist() if n.endswith(".py") and not n.endswith("__init__.py"))
        code = z.read(name).decode()
    open(f"{outdir}/{base}.nodetopython.py", "w").write(code[:code.index("\nclass ")].rstrip() + "\n")
except Exception: traceback.print_exc()
try:
    from nodebpy.export import to_python
    open(f"{outdir}/{base}.nodebpy.py", "w").write(to_python(root))
except Exception: traceback.print_exc()
print("DONE", root.name)
