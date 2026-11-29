"""Where the return of a shader or compositor graph goes beyond its group.

A shader graph is a shader node group. When no other graph of the text calls it and its
first output is a Shader, it is also a material of the same name: the material's tree is
the group's node, its outputs linked to the Material Output by name (Surface, Volume,
Displacement, Thickness; the first Shader output goes to Surface when none is named so).
The group's inputs are the material's settings, as a modifier's are a geometry group's:
they stay as set when the text is built again.

A compositor graph is a compositor node group: in Blender 5, its Group Output is the
Composite, and its first Color input receives the render. When no other graph calls it,
its first output is a Color and the scene has no compositor effect yet, it becomes the
scene's compositor: an effect of its name. A scene that already has one keeps it as it is.
Blender 4.5 composites with the scene's own tree (scene.node_tree, while scene.use_nodes): there the
group is a Group node of that tree, between the Render Layers and the Composite.

A `shader(material: true)` graph is not a group but a material's own tree, its return
the Material Output's inputs: none of this applies to it.
"""

import bpy

from ..blender.schema import is_material

# On a material the builder made: the shader group it shows
MATERIAL_GROUP = "base_node_group"

MATERIAL_OUTPUT = "ShaderNodeOutputMaterial"
MATERIAL_SOCKETS = ("Surface", "Volume", "Displacement", "Thickness")


def offered(g, called):
    """True when the graph's return also feeds a material or the scene's Composite."""
    if g.module is not None or g.name in called or not g.outputs or is_material(g.settings):
        return False
    return (g.kind, g.outputs[0][1]) in (("shader", "Shader"), ("compositor", "Color"))


def offer(tree, g, called):
    """Give the graph's return the place Blender reads it from. Returns the material, the
    scene, or None when nothing was offered."""
    if not offered(g, called):
        return None
    if g.kind == "shader":
        return material(tree)
    return compositor(bpy.context.scene, tree)


def new_material(name):
    """A new material that has its node tree: one of Blender 4.5 has none until it uses nodes."""
    return uses_nodes(bpy.data.materials.new(name))


def uses_nodes(mat):
    """The material, given its node tree if it had none (Blender 4.5, use_nodes off)."""
    if mat.node_tree is None:
        mat.use_nodes = True
    return mat


# Blender 4.5: the scene composites with a tree of its own, not with a node group
OWN_TREE = not {"compositing_node_group", "compositor_effects"} & set(bpy.types.Scene.bl_rna.properties.keys())


def scene_compositors(scene):
    """The compositing groups of a scene: its stack of effects since Blender 5.3, its one group in 5.2,
    the groups its own tree runs in 4.5 (that tree while it uses nodes)."""
    effects = getattr(scene, "compositor_effects", None)
    if effects is not None:
        return [e.node_group for e in effects]
    if not OWN_TREE:
        return [scene.compositing_node_group] if scene.compositing_node_group is not None else []
    if not scene.use_nodes or scene.node_tree is None:
        return []
    return [n.node_tree for n in scene.node_tree.nodes if n.bl_idname == "CompositorNodeGroup" and n.node_tree]


def add_compositor(scene, tree):
    """Make the group a compositor of the scene, after those it has: an effect since Blender 5.3, the
    one group in 5.2; in 4.5 a Group node of the scene's tree, fed the render by its first Color
    input, that feeds the Composite (the one before it, when there is one, feeds the group)."""
    effects = getattr(scene, "compositor_effects", None)
    if effects is not None:
        effects.new(name=tree.name).node_group = tree
        return
    if not OWN_TREE:
        scene.compositing_node_group = tree
        return
    if not scene.use_nodes:
        scene.use_nodes = True
        scene.node_tree.nodes.clear()
    nodes, links = scene.node_tree.nodes, scene.node_tree.links
    out = next((n for n in nodes if n.bl_idname == "CompositorNodeComposite"), None) \
        or nodes.new("CompositorNodeComposite")
    source = out.inputs[0].links[0].from_socket if out.inputs[0].is_linked else None
    if source is None:
        layers = next((n for n in nodes if n.bl_idname == "CompositorNodeRLayers"), None) \
            or nodes.new("CompositorNodeRLayers")
        layers.location = (-400.0, 0.0)
        source = layers.outputs["Image"]
    group = nodes.new("CompositorNodeGroup")
    group.node_tree = tree
    group.location = (out.location.x, out.location.y)
    out.location.x += 250.0
    image = next((s for s in group.inputs if s.type == "RGBA"), None)
    if image is not None:
        links.new(source, image)
    shown = next((s for s in group.outputs if s.type != "CUSTOM"), None)
    if shown is not None:
        links.new(shown, out.inputs[0])


def remove_compositors(scene, keep=()):
    """Take the scene's compositing groups out, those of `keep` aside."""
    effects = getattr(scene, "compositor_effects", None)
    if effects is not None:
        for e in list(effects):
            if e.node_group not in keep:
                effects.remove(e)
        return
    if not OWN_TREE:
        if scene.compositing_node_group not in keep:
            scene.compositing_node_group = None
        return
    if scene.node_tree is None:
        return
    nodes = scene.node_tree.nodes
    for n in [n for n in nodes if n.bl_idname == "CompositorNodeGroup" and n.node_tree not in keep]:
        # The node before it feeds what it fed
        before = next((s.links[0].from_socket for s in n.inputs if s.is_linked), None)
        after = [link.to_socket for s in n.outputs for link in s.links]
        nodes.remove(n)
        for to in after if before is not None else ():
            scene.node_tree.links.new(before, to)
    if not scene_compositors(scene):
        scene.use_nodes = False


def compositor(scene, tree):
    """Make the group the scene's compositor when the scene has none yet. Returns the scene, or None.
    A scene of Blender 4.5 that composites with nodes of its own has one."""
    if scene is None:
        return None
    if scene_compositors(scene) or OWN_TREE and scene.use_nodes:
        return None
    add_compositor(scene, tree)
    return scene


def owner(tree):
    """The material whose own tree this is, else None: a group, a world's or a light's tree."""
    if tree is None or not tree.is_embedded_data:
        return None
    return next((m for m in bpy.data.materials if m.node_tree == tree), None)


def tree_ref(tree):
    """("MATERIAL", its name) for a material's own tree, else ("GROUP", the group's name): how a
    tree is found again later, a material's tree having the name every material's has."""
    mat = owner(tree)
    return ("MATERIAL", mat.name) if mat is not None else ("GROUP", tree.name)


def find_tree(ref):
    """The tree of a tree_ref, or None when it is gone."""
    kind, name = ref
    if kind == "MATERIAL":
        mat = bpy.data.materials.get(name)
        return mat.node_tree if mat is not None else None
    return bpy.data.node_groups.get(name)


def is_material_of(mat, tree):
    return mat is not None and mat.get(MATERIAL_GROUP) == tree


def reserve(tree):
    """The material of a shader group, made empty when there is none yet, so that the graphs
    of the text can set it before the group is built. None for a material of that name the
    builder did not make, left as it is."""
    mat = bpy.data.materials.get(tree.name)
    if mat is not None and (mat.library is not None or not is_material_of(mat, tree)):
        return None
    if mat is None:
        mat = new_material(tree.name)
        mat[MATERIAL_GROUP] = tree
        mat.node_tree.nodes.clear()
    return mat


def material(tree):
    """The material of a shader group: made, or brought up to date when the builder made it.
    A material of that name the builder did not make is left as it is: None."""
    mat = reserve(tree)
    if mat is None:
        return None
    uses_nodes(mat)
    # The group's node is made once the group has its inputs: it takes their defaults
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    group = next((n for n in nodes if n.bl_idname == "ShaderNodeGroup" and n.node_tree == tree), None)
    if group is None:
        group = nodes.new("ShaderNodeGroup")
        group.node_tree = tree
        group.location = (-200.0, 0.0)
    out = next((n for n in nodes if n.bl_idname == MATERIAL_OUTPUT and n.is_active_output), None) \
        or next((n for n in nodes if n.bl_idname == MATERIAL_OUTPUT), None)
    if out is None:
        out = nodes.new(MATERIAL_OUTPUT)
        out.location = (100.0, 0.0)
    for src, dst in material_links(group, out):
        for old in list(dst.links):
            links.remove(old)
        links.new(src, dst)
    return mat


def material_links(group, out):
    """[(group output, Material Output input)]: by name, else the first Shader to Surface."""
    outputs = [s for s in group.outputs if s.type != "CUSTOM"]
    targets = {s.name.lower(): s for s in out.inputs if s.name in MATERIAL_SOCKETS}
    named = {}
    for s in outputs:
        # Two outputs of one name: the first feeds the Material Output
        named.setdefault(s.name.lower(), s)
    pairs = [(s, targets[k]) for k, s in named.items() if k in targets]
    if not pairs:
        shader = next((s for s in outputs if s.type == "SHADER"), None)
        if shader is not None:
            pairs = [(shader, targets["surface"])]
    return pairs
