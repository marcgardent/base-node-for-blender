"""What an argument left out gives: an Integer Random Value from nodebpy and from geonodes.

    blender -b --python build.py -- defaults.py
"""
import bpy
from nodebpy import geometry as g
import geonodes as gn


def show(label, tree):
    node = next(n for n in tree.nodes if n.bl_idname == "FunctionNodeRandomValue")
    values = {s.name: s.default_value for s in node.inputs if s.enabled and hasattr(s, "default_value")}
    print(f"{label}: data_type={node.data_type} {values}")


fresh = bpy.data.node_groups.new("Blender", "GeometryNodeTree").nodes.new("FunctionNodeRandomValue")
fresh.data_type = "INT"
show("Blender, new node set to Integer", fresh.id_data)

with g.tree("nodebpy constructor") as tree:
    g.RandomValue(data_type="INT")
show('nodebpy g.RandomValue(data_type="INT")', tree.tree)

with g.tree("nodebpy factory") as tree:
    g.RandomValue.integer()
show("nodebpy g.RandomValue.integer()", tree.tree)

with gn.GeoNodes("geonodes"):
    gn.Integer.Random()
show("geonodes Integer.Random()", bpy.data.node_groups["geonodes"])
