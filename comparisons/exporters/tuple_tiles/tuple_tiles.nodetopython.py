import bpy
import mathutils
import os
import typing



def tuple_tiles_2_node_group(node_tree_names: dict[typing.Callable, str]):
    """Initialize tuple tiles node group"""
    tuple_tiles_2 = bpy.data.node_groups.new(type='GeometryNodeTree', name="tuple tiles")

    tuple_tiles_2.color_tag = 'NONE'
    tuple_tiles_2.description = "A board of tiles: their colours and sizes are tuples"
    tuple_tiles_2.default_group_node_width = 140
    tuple_tiles_2.show_modifier_manage_panel = True

    # tuple_tiles_2 interface

    # Socket Geometry
    geometry_socket = tuple_tiles_2.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    geometry_socket.attribute_domain = 'POINT'
    geometry_socket.default_input = 'VALUE'
    geometry_socket.structure_type = 'AUTO'

    # Socket count
    count_socket = tuple_tiles_2.interface.new_socket(name="count", in_out='INPUT', socket_type='NodeSocketInt')
    count_socket.default_value = 14
    count_socket.min_value = 2
    count_socket.max_value = 2147483647
    count_socket.subtype = 'NONE'
    count_socket.attribute_domain = 'POINT'
    count_socket.default_input = 'VALUE'
    count_socket.structure_type = 'AUTO'

    # Socket phase
    phase_socket = tuple_tiles_2.interface.new_socket(name="phase", in_out='INPUT', socket_type='NodeSocketFloat')
    phase_socket.default_value = 0.0
    phase_socket.min_value = 0.0
    phase_socket.max_value = 1.0
    phase_socket.subtype = 'NONE'
    phase_socket.attribute_domain = 'POINT'
    phase_socket.default_input = 'VALUE'
    phase_socket.structure_type = 'AUTO'

    # Initialize tuple_tiles_2 nodes

    # Node Group Input
    group_input = tuple_tiles_2.nodes.new("NodeGroupInput")
    group_input.name = "Group Input"
    group_input.show_options = True

    # Node Group Output
    group_output = tuple_tiles_2.nodes.new("NodeGroupOutput")
    group_output.name = "Group Output"
    group_output.show_options = True
    group_output.is_active_output = True

    # Node p
    p = tuple_tiles_2.nodes.new("GeometryNodeInputPosition")
    p.name = "p"
    p.show_options = True

    # Node Index
    index = tuple_tiles_2.nodes.new("GeometryNodeInputIndex")
    index.name = "Index"
    index.show_options = True

    # Node Math
    math = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math.name = "Math"
    math.show_options = True
    math.operation = 'MODULO'
    math.use_clamp = False

    # Node Index.001
    index_001 = tuple_tiles_2.nodes.new("GeometryNodeInputIndex")
    index_001.name = "Index.001"
    index_001.show_options = True

    # Node Math.001
    math_001 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_001.name = "Math.001"
    math_001.show_options = True
    math_001.operation = 'DIVIDE'
    math_001.use_clamp = False

    # Node Math.002
    math_002 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_002.name = "Math.002"
    math_002.show_options = True
    math_002.operation = 'FLOOR'
    math_002.use_clamp = False

    # Node cell
    cell = tuple_tiles_2.nodes.new("ShaderNodeMath")
    cell.name = "cell"
    cell.show_options = True
    cell.operation = 'ADD'
    cell.use_clamp = False

    # Node Separate XYZ
    separate_xyz = tuple_tiles_2.nodes.new("ShaderNodeSeparateXYZ")
    separate_xyz.name = "Separate XYZ"
    separate_xyz.show_options = True

    # Node Combine XYZ
    combine_xyz = tuple_tiles_2.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz.name = "Combine XYZ"
    combine_xyz.show_options = True
    # Z
    combine_xyz.inputs[2].default_value = 0.0

    # Node r
    r = tuple_tiles_2.nodes.new("ShaderNodeVectorMath")
    r.name = "r"
    r.show_options = True
    r.operation = 'LENGTH'

    # Node Math.003
    math_003 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_003.name = "Math.003"
    math_003.show_options = True
    math_003.operation = 'MODULO'
    math_003.use_clamp = False
    # Value_001
    math_003.inputs[1].default_value = 4.0

    # Node tint
    tint = tuple_tiles_2.nodes.new("GeometryNodeIndexSwitch")
    tint.name = "tint"
    tint.show_options = True
    tint.data_type = 'RGBA'
    tint.index_switch_items.clear()
    tint.index_switch_items.new()
    tint.index_switch_items.new()
    tint.index_switch_items.new()
    tint.index_switch_items.new()
    # Item_2
    tint.inputs[1].default_value = (1.0, 0.30000001192092896, 0.03999999910593033, 1.0)
    # Item_3
    tint.inputs[2].default_value = (0.019999999552965164, 0.5, 0.75, 1.0)
    # Item_4
    tint.inputs[3].default_value = (1.0, 0.7200000286102295, 0.05999999865889549, 1.0)
    # Item_5
    tint.inputs[4].default_value = (0.75, 0.05999999865889549, 0.23999999463558197, 1.0)

    # Node Math.004
    math_004 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_004.name = "Math.004"
    math_004.show_options = True
    math_004.operation = 'MULTIPLY'
    math_004.use_clamp = False
    # Value_001
    math_004.inputs[1].default_value = 0.41999998688697815

    # Node Math.005
    math_005 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_005.name = "Math.005"
    math_005.show_options = True
    math_005.operation = 'SUBTRACT'
    math_005.use_clamp = False
    # Value_001
    math_005.inputs[1].default_value = 0.10000000149011612

    # Node Clamp
    clamp = tuple_tiles_2.nodes.new("ShaderNodeClamp")
    clamp.name = "Clamp"
    clamp.show_options = True
    clamp.clamp_type = 'MINMAX'
    # Min
    clamp.inputs[1].default_value = 0.0
    # Max
    clamp.inputs[2].default_value = 1.0

    # Node shade
    shade = tuple_tiles_2.nodes.new("ShaderNodeMix")
    shade.name = "shade"
    shade.show_options = True
    shade.blend_type = 'MIX'
    shade.clamp_factor = True
    shade.clamp_result = False
    shade.data_type = 'RGBA'
    shade.factor_mode = 'UNIFORM'
    # B_Color
    shade.inputs[7].default_value = (0.03999999910593033, 0.05000000074505806, 0.07999999821186066, 1.0)

    # Node Compare
    compare = tuple_tiles_2.nodes.new("FunctionNodeCompare")
    compare.name = "Compare"
    compare.show_options = True
    compare.data_type = 'FLOAT'
    compare.mode = 'ELEMENT'
    compare.operation = 'LESS_THAN'
    # B
    compare.inputs[1].default_value = 1.149999976158142

    # Node size
    size = tuple_tiles_2.nodes.new("GeometryNodeSwitch")
    size.name = "size"
    size.show_options = True
    size.input_type = 'VECTOR'
    # False
    size.inputs[1].default_value = (0.23999999463558197, 0.23999999463558197, 0.07999999821186066)
    # True
    size.inputs[2].default_value = (0.20000000298023224, 0.20000000298023224, 0.5)

    # Node Math.006
    math_006 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_006.name = "Math.006"
    math_006.show_options = True
    math_006.operation = 'MULTIPLY'
    math_006.use_clamp = False
    # Value_001
    math_006.inputs[1].default_value = 6.283185005187988

    # Node Math.007
    math_007 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_007.name = "Math.007"
    math_007.show_options = True
    math_007.operation = 'MULTIPLY'
    math_007.use_clamp = False
    # Value_001
    math_007.inputs[1].default_value = 2.5999999046325684

    # Node Math.008
    math_008 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_008.name = "Math.008"
    math_008.show_options = True
    math_008.operation = 'SUBTRACT'
    math_008.use_clamp = False

    # Node Math.009
    math_009 = tuple_tiles_2.nodes.new("ShaderNodeMath")
    math_009.name = "Math.009"
    math_009.show_options = True
    math_009.operation = 'SINE'
    math_009.use_clamp = False

    # Node lift
    lift = tuple_tiles_2.nodes.new("ShaderNodeMath")
    lift.name = "lift"
    lift.show_options = True
    lift.operation = 'MULTIPLY'
    lift.use_clamp = False
    # Value_001
    lift.inputs[1].default_value = 0.11999999731779099

    # Node Grid
    grid = tuple_tiles_2.nodes.new("GeometryNodeMeshGrid")
    grid.name = "Grid"
    grid.show_options = True
    # Size X
    grid.inputs[0].default_value = 3.9000000953674316
    # Size Y
    grid.inputs[1].default_value = 3.9000000953674316

    # Node Store Named Attribute
    store_named_attribute = tuple_tiles_2.nodes.new("GeometryNodeStoreNamedAttribute")
    store_named_attribute.name = "Store Named Attribute"
    store_named_attribute.show_options = True
    store_named_attribute.data_type = 'FLOAT_COLOR'
    store_named_attribute.domain = 'POINT'
    # Selection
    store_named_attribute.inputs[1].default_value = True
    # Name
    store_named_attribute.inputs[2].default_value = "tint"

    # Node Combine XYZ.001
    combine_xyz_001 = tuple_tiles_2.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz_001.name = "Combine XYZ.001"
    combine_xyz_001.show_options = True
    # X
    combine_xyz_001.inputs[0].default_value = 0.0
    # Y
    combine_xyz_001.inputs[1].default_value = 0.0

    # Node Set Position
    set_position = tuple_tiles_2.nodes.new("GeometryNodeSetPosition")
    set_position.name = "Set Position"
    set_position.show_options = True
    # Selection
    set_position.inputs[1].default_value = True
    # Position
    set_position.inputs[2].default_value = (0.0, 0.0, 0.0)

    # Node Cube
    cube = tuple_tiles_2.nodes.new("GeometryNodeMeshCube")
    cube.name = "Cube"
    cube.show_options = True
    # Size
    cube.inputs[0].default_value = (1.0, 1.0, 1.0)
    # Vertices X
    cube.inputs[1].default_value = 2
    # Vertices Y
    cube.inputs[2].default_value = 2
    # Vertices Z
    cube.inputs[3].default_value = 2

    # Node Instance on Points
    instance_on_points = tuple_tiles_2.nodes.new("GeometryNodeInstanceOnPoints")
    instance_on_points.name = "Instance on Points"
    instance_on_points.show_options = True
    # Selection
    instance_on_points.inputs[1].default_value = True
    # Pick Instance
    instance_on_points.inputs[3].default_value = False
    # Instance Index
    instance_on_points.inputs[4].default_value = 0
    # Rotation
    instance_on_points.inputs[5].default_value = (0.0, 0.0, 0.0)

    # Node Realize Instances
    realize_instances = tuple_tiles_2.nodes.new("GeometryNodeRealizeInstances")
    realize_instances.name = "Realize Instances"
    realize_instances.show_options = True
    realize_instances.realize_to_point_domain = False
    # Selection
    realize_instances.inputs[1].default_value = True
    # Realize All
    realize_instances.inputs[2].default_value = True
    # Depth
    realize_instances.inputs[3].default_value = 0
    # Preserve Normals
    realize_instances.inputs[4].default_value = False

    # Node Set Material
    set_material = tuple_tiles_2.nodes.new("GeometryNodeSetMaterial")
    set_material.name = "Set Material"
    set_material.show_options = True
    # Selection
    set_material.inputs[1].default_value = True

    # Set locations
    tuple_tiles_2.nodes["Group Input"].location = (42.727272033691406, -186.93939208984375)
    tuple_tiles_2.nodes["Group Output"].location = (2455.227294921875, 78.56060791015625)
    tuple_tiles_2.nodes["p"].location = (-147.27272033691406, -810.4393920898438)
    tuple_tiles_2.nodes["Index"].location = (270.2272644042969, 228.06060791015625)
    tuple_tiles_2.nodes["Math"].location = (460.2272644042969, 246.06060791015625)
    tuple_tiles_2.nodes["Index.001"].location = (42.727272033691406, 124.56060791015625)
    tuple_tiles_2.nodes["Math.001"].location = (270.2272644042969, 55.06060791015625)
    tuple_tiles_2.nodes["Math.002"].location = (460.2272644042969, 88.06060791015625)
    tuple_tiles_2.nodes["cell"].location = (662.727294921875, 211.06060791015625)
    tuple_tiles_2.nodes["Separate XYZ"].location = (42.727272033691406, -733.4393920898438)
    tuple_tiles_2.nodes["Combine XYZ"].location = (270.2272644042969, -700.4393920898438)
    tuple_tiles_2.nodes["r"].location = (460.2272644042969, -667.4393920898438)
    tuple_tiles_2.nodes["Math.003"].location = (852.727294921875, 244.06060791015625)
    tuple_tiles_2.nodes["tint"].location = (1042.727294921875, 277.06060791015625)
    tuple_tiles_2.nodes["Math.004"].location = (662.727294921875, -38.93939208984375)
    tuple_tiles_2.nodes["Math.005"].location = (852.727294921875, -5.939393997192383)
    tuple_tiles_2.nodes["Clamp"].location = (1042.727294921875, 27.060606002807617)
    tuple_tiles_2.nodes["shade"].location = (1245.227294921875, 176.06060791015625)
    tuple_tiles_2.nodes["Compare"].location = (1470.227294921875, -667.9393920898438)
    tuple_tiles_2.nodes["size"].location = (1682.727294921875, -634.9393920898438)
    tuple_tiles_2.nodes["Math.006"].location = (662.727294921875, -338.93939208984375)
    tuple_tiles_2.nodes["Math.007"].location = (662.727294921875, -496.93939208984375)
    tuple_tiles_2.nodes["Math.008"].location = (852.727294921875, -373.93939208984375)
    tuple_tiles_2.nodes["Math.009"].location = (1042.727294921875, -340.93939208984375)
    tuple_tiles_2.nodes["lift"].location = (1245.227294921875, -307.93939208984375)
    tuple_tiles_2.nodes["Grid"].location = (270.2272644042969, -153.93939208984375)
    tuple_tiles_2.nodes["Store Named Attribute"].location = (1460.227294921875, 109.56060791015625)
    tuple_tiles_2.nodes["Combine XYZ.001"].location = (1470.227294921875, -230.93939208984375)
    tuple_tiles_2.nodes["Set Position"].location = (1682.727294921875, 73.56060791015625)
    tuple_tiles_2.nodes["Cube"].location = (1682.727294921875, -130.43939208984375)
    tuple_tiles_2.nodes["Instance on Points"].location = (1885.227294921875, 1.5606060028076172)
    tuple_tiles_2.nodes["Realize Instances"].location = (2075.227294921875, 34.56060791015625)
    tuple_tiles_2.nodes["Set Material"].location = (2265.227294921875, 67.56060791015625)

    # Set dimensions
    tuple_tiles_2.nodes["Group Input"].width  = 140.0
    tuple_tiles_2.nodes["Group Input"].height = 100.0

    tuple_tiles_2.nodes["Group Output"].width  = 140.0
    tuple_tiles_2.nodes["Group Output"].height = 100.0

    tuple_tiles_2.nodes["p"].width  = 140.0
    tuple_tiles_2.nodes["p"].height = 100.0

    tuple_tiles_2.nodes["Index"].width  = 140.0
    tuple_tiles_2.nodes["Index"].height = 100.0

    tuple_tiles_2.nodes["Math"].width  = 140.0
    tuple_tiles_2.nodes["Math"].height = 100.0

    tuple_tiles_2.nodes["Index.001"].width  = 140.0
    tuple_tiles_2.nodes["Index.001"].height = 100.0

    tuple_tiles_2.nodes["Math.001"].width  = 140.0
    tuple_tiles_2.nodes["Math.001"].height = 100.0

    tuple_tiles_2.nodes["Math.002"].width  = 140.0
    tuple_tiles_2.nodes["Math.002"].height = 100.0

    tuple_tiles_2.nodes["cell"].width  = 140.0
    tuple_tiles_2.nodes["cell"].height = 100.0

    tuple_tiles_2.nodes["Separate XYZ"].width  = 140.0
    tuple_tiles_2.nodes["Separate XYZ"].height = 100.0

    tuple_tiles_2.nodes["Combine XYZ"].width  = 140.0
    tuple_tiles_2.nodes["Combine XYZ"].height = 100.0

    tuple_tiles_2.nodes["r"].width  = 140.0
    tuple_tiles_2.nodes["r"].height = 100.0

    tuple_tiles_2.nodes["Math.003"].width  = 140.0
    tuple_tiles_2.nodes["Math.003"].height = 100.0

    tuple_tiles_2.nodes["tint"].width  = 140.0
    tuple_tiles_2.nodes["tint"].height = 100.0

    tuple_tiles_2.nodes["Math.004"].width  = 140.0
    tuple_tiles_2.nodes["Math.004"].height = 100.0

    tuple_tiles_2.nodes["Math.005"].width  = 140.0
    tuple_tiles_2.nodes["Math.005"].height = 100.0

    tuple_tiles_2.nodes["Clamp"].width  = 140.0
    tuple_tiles_2.nodes["Clamp"].height = 100.0

    tuple_tiles_2.nodes["shade"].width  = 140.0
    tuple_tiles_2.nodes["shade"].height = 100.0

    tuple_tiles_2.nodes["Compare"].width  = 140.0
    tuple_tiles_2.nodes["Compare"].height = 100.0

    tuple_tiles_2.nodes["size"].width  = 140.0
    tuple_tiles_2.nodes["size"].height = 100.0

    tuple_tiles_2.nodes["Math.006"].width  = 140.0
    tuple_tiles_2.nodes["Math.006"].height = 100.0

    tuple_tiles_2.nodes["Math.007"].width  = 140.0
    tuple_tiles_2.nodes["Math.007"].height = 100.0

    tuple_tiles_2.nodes["Math.008"].width  = 140.0
    tuple_tiles_2.nodes["Math.008"].height = 100.0

    tuple_tiles_2.nodes["Math.009"].width  = 140.0
    tuple_tiles_2.nodes["Math.009"].height = 100.0

    tuple_tiles_2.nodes["lift"].width  = 140.0
    tuple_tiles_2.nodes["lift"].height = 100.0

    tuple_tiles_2.nodes["Grid"].width  = 140.0
    tuple_tiles_2.nodes["Grid"].height = 100.0

    tuple_tiles_2.nodes["Store Named Attribute"].width  = 160.0
    tuple_tiles_2.nodes["Store Named Attribute"].height = 100.0

    tuple_tiles_2.nodes["Combine XYZ.001"].width  = 140.0
    tuple_tiles_2.nodes["Combine XYZ.001"].height = 100.0

    tuple_tiles_2.nodes["Set Position"].width  = 140.0
    tuple_tiles_2.nodes["Set Position"].height = 100.0

    tuple_tiles_2.nodes["Cube"].width  = 140.0
    tuple_tiles_2.nodes["Cube"].height = 100.0

    tuple_tiles_2.nodes["Instance on Points"].width  = 140.0
    tuple_tiles_2.nodes["Instance on Points"].height = 100.0

    tuple_tiles_2.nodes["Realize Instances"].width  = 140.0
    tuple_tiles_2.nodes["Realize Instances"].height = 100.0

    tuple_tiles_2.nodes["Set Material"].width  = 140.0
    tuple_tiles_2.nodes["Set Material"].height = 100.0


    # Initialize tuple_tiles_2 links

    # index.Index -> math.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Index"].outputs[0],
        tuple_tiles_2.nodes["Math"].inputs[0]
    )
    # group_input.count -> math.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Group Input"].outputs[0],
        tuple_tiles_2.nodes["Math"].inputs[1]
    )
    # index_001.Index -> math_001.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Index.001"].outputs[0],
        tuple_tiles_2.nodes["Math.001"].inputs[0]
    )
    # group_input.count -> math_001.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Group Input"].outputs[0],
        tuple_tiles_2.nodes["Math.001"].inputs[1]
    )
    # math_001.Value -> math_002.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.001"].outputs[0],
        tuple_tiles_2.nodes["Math.002"].inputs[0]
    )
    # math.Value -> cell.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math"].outputs[0],
        tuple_tiles_2.nodes["cell"].inputs[0]
    )
    # math_002.Value -> cell.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.002"].outputs[0],
        tuple_tiles_2.nodes["cell"].inputs[1]
    )
    # p.Position -> separate_xyz.Vector
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["p"].outputs[0],
        tuple_tiles_2.nodes["Separate XYZ"].inputs[0]
    )
    # separate_xyz.X -> combine_xyz.X
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Separate XYZ"].outputs[0],
        tuple_tiles_2.nodes["Combine XYZ"].inputs[0]
    )
    # separate_xyz.Y -> combine_xyz.Y
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Separate XYZ"].outputs[1],
        tuple_tiles_2.nodes["Combine XYZ"].inputs[1]
    )
    # combine_xyz.Vector -> r.Vector
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Combine XYZ"].outputs[0],
        tuple_tiles_2.nodes["r"].inputs[0]
    )
    # cell.Value -> math_003.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["cell"].outputs[0],
        tuple_tiles_2.nodes["Math.003"].inputs[0]
    )
    # math_003.Value -> tint.Index
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.003"].outputs[0],
        tuple_tiles_2.nodes["tint"].inputs[0]
    )
    # r.Value -> math_004.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["r"].outputs[1],
        tuple_tiles_2.nodes["Math.004"].inputs[0]
    )
    # math_004.Value -> math_005.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.004"].outputs[0],
        tuple_tiles_2.nodes["Math.005"].inputs[0]
    )
    # math_005.Value -> clamp.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.005"].outputs[0],
        tuple_tiles_2.nodes["Clamp"].inputs[0]
    )
    # clamp.Result -> shade.Factor
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Clamp"].outputs[0],
        tuple_tiles_2.nodes["shade"].inputs[0]
    )
    # tint.Output -> shade.A
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["tint"].outputs[0],
        tuple_tiles_2.nodes["shade"].inputs[6]
    )
    # r.Value -> compare.A
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["r"].outputs[1],
        tuple_tiles_2.nodes["Compare"].inputs[0]
    )
    # compare.Result -> size.Switch
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Compare"].outputs[0],
        tuple_tiles_2.nodes["size"].inputs[0]
    )
    # group_input.phase -> math_006.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Group Input"].outputs[1],
        tuple_tiles_2.nodes["Math.006"].inputs[0]
    )
    # r.Value -> math_007.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["r"].outputs[1],
        tuple_tiles_2.nodes["Math.007"].inputs[0]
    )
    # math_006.Value -> math_008.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.006"].outputs[0],
        tuple_tiles_2.nodes["Math.008"].inputs[0]
    )
    # math_007.Value -> math_008.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.007"].outputs[0],
        tuple_tiles_2.nodes["Math.008"].inputs[1]
    )
    # math_008.Value -> math_009.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.008"].outputs[0],
        tuple_tiles_2.nodes["Math.009"].inputs[0]
    )
    # math_009.Value -> lift.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Math.009"].outputs[0],
        tuple_tiles_2.nodes["lift"].inputs[0]
    )
    # group_input.count -> grid.Vertices X
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Group Input"].outputs[0],
        tuple_tiles_2.nodes["Grid"].inputs[2]
    )
    # group_input.count -> grid.Vertices Y
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Group Input"].outputs[0],
        tuple_tiles_2.nodes["Grid"].inputs[3]
    )
    # grid.Mesh -> store_named_attribute.Geometry
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Grid"].outputs[0],
        tuple_tiles_2.nodes["Store Named Attribute"].inputs[0]
    )
    # shade.Result -> store_named_attribute.Value
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["shade"].outputs[2],
        tuple_tiles_2.nodes["Store Named Attribute"].inputs[3]
    )
    # lift.Value -> combine_xyz_001.Z
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["lift"].outputs[0],
        tuple_tiles_2.nodes["Combine XYZ.001"].inputs[2]
    )
    # store_named_attribute.Geometry -> set_position.Geometry
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Store Named Attribute"].outputs[0],
        tuple_tiles_2.nodes["Set Position"].inputs[0]
    )
    # combine_xyz_001.Vector -> set_position.Offset
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Combine XYZ.001"].outputs[0],
        tuple_tiles_2.nodes["Set Position"].inputs[3]
    )
    # set_position.Geometry -> instance_on_points.Points
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Set Position"].outputs[0],
        tuple_tiles_2.nodes["Instance on Points"].inputs[0]
    )
    # cube.Mesh -> instance_on_points.Instance
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Cube"].outputs[0],
        tuple_tiles_2.nodes["Instance on Points"].inputs[2]
    )
    # size.Output -> instance_on_points.Scale
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["size"].outputs[0],
        tuple_tiles_2.nodes["Instance on Points"].inputs[6]
    )
    # instance_on_points.Instances -> realize_instances.Geometry
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Instance on Points"].outputs[0],
        tuple_tiles_2.nodes["Realize Instances"].inputs[0]
    )
    # realize_instances.Geometry -> set_material.Geometry
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Realize Instances"].outputs[0],
        tuple_tiles_2.nodes["Set Material"].inputs[0]
    )
    # set_material.Geometry -> group_output.Geometry
    tuple_tiles_2.links.new(
        tuple_tiles_2.nodes["Set Material"].outputs[0],
        tuple_tiles_2.nodes["Group Output"].inputs[0]
    )

    return tuple_tiles_2
