import bpy
import mathutils
import os
import typing



def neighbour_1_node_group(node_tree_names: dict[typing.Callable, str]):
    """Initialize neighbour node group"""
    neighbour_1 = bpy.data.node_groups.new(type='GeometryNodeTree', name="neighbour")

    neighbour_1.color_tag = 'NONE'
    neighbour_1.description = ""
    neighbour_1.default_group_node_width = 140
    neighbour_1.show_modifier_manage_panel = True

    # neighbour_1 interface

    # Socket Float
    float_socket = neighbour_1.interface.new_socket(name="Float", in_out='OUTPUT', socket_type='NodeSocketFloat')
    float_socket.default_value = 0.0
    float_socket.min_value = -3.4028234663852886e+38
    float_socket.max_value = 3.4028234663852886e+38
    float_socket.subtype = 'NONE'
    float_socket.attribute_domain = 'POINT'
    float_socket.default_input = 'VALUE'
    float_socket.structure_type = 'AUTO'

    # Socket grid
    grid_socket = neighbour_1.interface.new_socket(name="grid", in_out='INPUT', socket_type='NodeSocketGeometry')
    grid_socket.attribute_domain = 'POINT'
    grid_socket.default_input = 'VALUE'
    grid_socket.structure_type = 'AUTO'

    # Socket v
    v_socket = neighbour_1.interface.new_socket(name="v", in_out='INPUT', socket_type='NodeSocketFloat')
    v_socket.default_value = 0.0
    v_socket.min_value = -3.4028234663852886e+38
    v_socket.max_value = 3.4028234663852886e+38
    v_socket.subtype = 'NONE'
    v_socket.attribute_domain = 'POINT'
    v_socket.default_input = 'VALUE'
    v_socket.structure_type = 'AUTO'

    # Socket di
    di_socket = neighbour_1.interface.new_socket(name="di", in_out='INPUT', socket_type='NodeSocketInt')
    di_socket.default_value = 0
    di_socket.min_value = -2147483648
    di_socket.max_value = 2147483647
    di_socket.subtype = 'NONE'
    di_socket.attribute_domain = 'POINT'
    di_socket.default_input = 'VALUE'
    di_socket.structure_type = 'AUTO'

    # Socket dj
    dj_socket = neighbour_1.interface.new_socket(name="dj", in_out='INPUT', socket_type='NodeSocketInt')
    dj_socket.default_value = 0
    dj_socket.min_value = -2147483648
    dj_socket.max_value = 2147483647
    dj_socket.subtype = 'NONE'
    dj_socket.attribute_domain = 'POINT'
    dj_socket.default_input = 'VALUE'
    dj_socket.structure_type = 'AUTO'

    # Socket n
    n_socket = neighbour_1.interface.new_socket(name="n", in_out='INPUT', socket_type='NodeSocketInt')
    n_socket.default_value = 0
    n_socket.min_value = -2147483648
    n_socket.max_value = 2147483647
    n_socket.subtype = 'NONE'
    n_socket.attribute_domain = 'POINT'
    n_socket.default_input = 'VALUE'
    n_socket.structure_type = 'AUTO'

    # Socket edge
    edge_socket = neighbour_1.interface.new_socket(name="edge", in_out='INPUT', socket_type='NodeSocketFloat')
    edge_socket.default_value = 0.0
    edge_socket.min_value = -3.4028234663852886e+38
    edge_socket.max_value = 3.4028234663852886e+38
    edge_socket.subtype = 'NONE'
    edge_socket.attribute_domain = 'POINT'
    edge_socket.default_input = 'VALUE'
    edge_socket.structure_type = 'AUTO'

    # Initialize neighbour_1 nodes

    # Node Group Input
    group_input = neighbour_1.nodes.new("NodeGroupInput")
    group_input.name = "Group Input"
    group_input.show_options = True

    # Node Group Output
    group_output = neighbour_1.nodes.new("NodeGroupOutput")
    group_output.name = "Group Output"
    group_output.show_options = True
    group_output.is_active_output = True

    # Node Index
    index = neighbour_1.nodes.new("GeometryNodeInputIndex")
    index.name = "Index"
    index.show_options = True

    # Node Math
    math = neighbour_1.nodes.new("ShaderNodeMath")
    math.name = "Math"
    math.show_options = True
    math.operation = 'DIVIDE'
    math.use_clamp = False

    # Node Math.001
    math_001 = neighbour_1.nodes.new("ShaderNodeMath")
    math_001.name = "Math.001"
    math_001.show_options = True
    math_001.operation = 'FLOOR'
    math_001.use_clamp = False

    # Node i
    i_1 = neighbour_1.nodes.new("ShaderNodeMath")
    i_1.name = "i"
    i_1.show_options = True
    i_1.operation = 'ADD'
    i_1.use_clamp = False

    # Node Index.001
    index_001 = neighbour_1.nodes.new("GeometryNodeInputIndex")
    index_001.name = "Index.001"
    index_001.show_options = True

    # Node Math.002
    math_002 = neighbour_1.nodes.new("ShaderNodeMath")
    math_002.name = "Math.002"
    math_002.show_options = True
    math_002.operation = 'MODULO'
    math_002.use_clamp = False

    # Node j
    j = neighbour_1.nodes.new("ShaderNodeMath")
    j.name = "j"
    j.show_options = True
    j.operation = 'ADD'
    j.use_clamp = False

    # Node Compare
    compare = neighbour_1.nodes.new("FunctionNodeCompare")
    compare.name = "Compare"
    compare.show_options = True
    compare.data_type = 'FLOAT'
    compare.mode = 'ELEMENT'
    compare.operation = 'GREATER_EQUAL'
    # B
    compare.inputs[1].default_value = 0.0

    # Node Compare.001
    compare_001 = neighbour_1.nodes.new("FunctionNodeCompare")
    compare_001.name = "Compare.001"
    compare_001.show_options = True
    compare_001.data_type = 'FLOAT'
    compare_001.mode = 'ELEMENT'
    compare_001.operation = 'LESS_THAN'

    # Node Boolean Math
    boolean_math = neighbour_1.nodes.new("FunctionNodeBooleanMath")
    boolean_math.name = "Boolean Math"
    boolean_math.show_options = True
    boolean_math.operation = 'AND'

    # Node Compare.002
    compare_002 = neighbour_1.nodes.new("FunctionNodeCompare")
    compare_002.name = "Compare.002"
    compare_002.show_options = True
    compare_002.data_type = 'FLOAT'
    compare_002.mode = 'ELEMENT'
    compare_002.operation = 'GREATER_EQUAL'
    # B
    compare_002.inputs[1].default_value = 0.0

    # Node Boolean Math.001
    boolean_math_001 = neighbour_1.nodes.new("FunctionNodeBooleanMath")
    boolean_math_001.name = "Boolean Math.001"
    boolean_math_001.show_options = True
    boolean_math_001.operation = 'AND'

    # Node Compare.003
    compare_003 = neighbour_1.nodes.new("FunctionNodeCompare")
    compare_003.name = "Compare.003"
    compare_003.show_options = True
    compare_003.data_type = 'FLOAT'
    compare_003.mode = 'ELEMENT'
    compare_003.operation = 'LESS_THAN'

    # Node inside
    inside = neighbour_1.nodes.new("FunctionNodeBooleanMath")
    inside.name = "inside"
    inside.show_options = True
    inside.operation = 'AND'

    # Node Math.003
    math_003 = neighbour_1.nodes.new("ShaderNodeMath")
    math_003.name = "Math.003"
    math_003.show_options = True
    math_003.operation = 'MULTIPLY'
    math_003.use_clamp = False

    # Node Math.004
    math_004 = neighbour_1.nodes.new("ShaderNodeMath")
    math_004.name = "Math.004"
    math_004.show_options = True
    math_004.operation = 'ADD'
    math_004.use_clamp = False

    # Node Sample Index
    sample_index = neighbour_1.nodes.new("GeometryNodeSampleIndex")
    sample_index.name = "Sample Index"
    sample_index.show_options = True
    sample_index.clamp = False
    sample_index.data_type = 'FLOAT'
    sample_index.domain = 'POINT'

    # Node Switch
    switch = neighbour_1.nodes.new("GeometryNodeSwitch")
    switch.name = "Switch"
    switch.show_options = True
    switch.input_type = 'FLOAT'

    # Set locations
    neighbour_1.nodes["Group Input"].location = (-138.5, -215.6750030517578)
    neighbour_1.nodes["Group Output"].location = (1709.0, -444.67498779296875)
    neighbour_1.nodes["Index"].location = (-138.5, 72.32499694824219)
    neighbour_1.nodes["Math"].location = (101.5, 105.32499694824219)
    neighbour_1.nodes["Math.001"].location = (291.5, 138.3249969482422)
    neighbour_1.nodes["i"].location = (481.5, 113.82499694824219)
    neighbour_1.nodes["Index.001"].location = (291.5, -121.17500305175781)
    neighbour_1.nodes["Math.002"].location = (481.5, -103.17500305175781)
    neighbour_1.nodes["j"].location = (709.0, -163.6750030517578)
    neighbour_1.nodes["Compare"].location = (709.0, 228.8249969482422)
    neighbour_1.nodes["Compare.001"].location = (709.0, 48.82500076293945)
    neighbour_1.nodes["Boolean Math"].location = (911.5, 193.8249969482422)
    neighbour_1.nodes["Compare.002"].location = (911.5, -13.175000190734863)
    neighbour_1.nodes["Boolean Math.001"].location = (1101.5, 128.8249969482422)
    neighbour_1.nodes["Compare.003"].location = (911.5, -183.1750030517578)
    neighbour_1.nodes["inside"].location = (1316.5, 66.32499694824219)
    neighbour_1.nodes["Math.003"].location = (709.0, -448.17498779296875)
    neighbour_1.nodes["Math.004"].location = (911.5, -415.17498779296875)
    neighbour_1.nodes["Sample Index"].location = (1101.5, -388.67498779296875)
    neighbour_1.nodes["Switch"].location = (1519.0, -455.67498779296875)

    # Set dimensions
    neighbour_1.nodes["Group Input"].width  = 140.0
    neighbour_1.nodes["Group Input"].height = 100.0

    neighbour_1.nodes["Group Output"].width  = 140.0
    neighbour_1.nodes["Group Output"].height = 100.0

    neighbour_1.nodes["Index"].width  = 140.0
    neighbour_1.nodes["Index"].height = 100.0

    neighbour_1.nodes["Math"].width  = 140.0
    neighbour_1.nodes["Math"].height = 100.0

    neighbour_1.nodes["Math.001"].width  = 140.0
    neighbour_1.nodes["Math.001"].height = 100.0

    neighbour_1.nodes["i"].width  = 140.0
    neighbour_1.nodes["i"].height = 100.0

    neighbour_1.nodes["Index.001"].width  = 140.0
    neighbour_1.nodes["Index.001"].height = 100.0

    neighbour_1.nodes["Math.002"].width  = 140.0
    neighbour_1.nodes["Math.002"].height = 100.0

    neighbour_1.nodes["j"].width  = 140.0
    neighbour_1.nodes["j"].height = 100.0

    neighbour_1.nodes["Compare"].width  = 140.0
    neighbour_1.nodes["Compare"].height = 100.0

    neighbour_1.nodes["Compare.001"].width  = 140.0
    neighbour_1.nodes["Compare.001"].height = 100.0

    neighbour_1.nodes["Boolean Math"].width  = 140.0
    neighbour_1.nodes["Boolean Math"].height = 100.0

    neighbour_1.nodes["Compare.002"].width  = 140.0
    neighbour_1.nodes["Compare.002"].height = 100.0

    neighbour_1.nodes["Boolean Math.001"].width  = 140.0
    neighbour_1.nodes["Boolean Math.001"].height = 100.0

    neighbour_1.nodes["Compare.003"].width  = 140.0
    neighbour_1.nodes["Compare.003"].height = 100.0

    neighbour_1.nodes["inside"].width  = 140.0
    neighbour_1.nodes["inside"].height = 100.0

    neighbour_1.nodes["Math.003"].width  = 140.0
    neighbour_1.nodes["Math.003"].height = 100.0

    neighbour_1.nodes["Math.004"].width  = 140.0
    neighbour_1.nodes["Math.004"].height = 100.0

    neighbour_1.nodes["Sample Index"].width  = 140.0
    neighbour_1.nodes["Sample Index"].height = 100.0

    neighbour_1.nodes["Switch"].width  = 140.0
    neighbour_1.nodes["Switch"].height = 100.0


    # Initialize neighbour_1 links

    # index.Index -> math.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Index"].outputs[0],
        neighbour_1.nodes["Math"].inputs[0]
    )
    # group_input.n -> math.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[4],
        neighbour_1.nodes["Math"].inputs[1]
    )
    # math.Value -> math_001.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Math"].outputs[0],
        neighbour_1.nodes["Math.001"].inputs[0]
    )
    # math_001.Value -> i_1.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Math.001"].outputs[0],
        neighbour_1.nodes["i"].inputs[0]
    )
    # group_input.di -> i_1.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[2],
        neighbour_1.nodes["i"].inputs[1]
    )
    # index_001.Index -> math_002.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Index.001"].outputs[0],
        neighbour_1.nodes["Math.002"].inputs[0]
    )
    # group_input.n -> math_002.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[4],
        neighbour_1.nodes["Math.002"].inputs[1]
    )
    # math_002.Value -> j.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Math.002"].outputs[0],
        neighbour_1.nodes["j"].inputs[0]
    )
    # group_input.dj -> j.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[3],
        neighbour_1.nodes["j"].inputs[1]
    )
    # i_1.Value -> compare.A
    neighbour_1.links.new(
        neighbour_1.nodes["i"].outputs[0],
        neighbour_1.nodes["Compare"].inputs[0]
    )
    # i_1.Value -> compare_001.A
    neighbour_1.links.new(
        neighbour_1.nodes["i"].outputs[0],
        neighbour_1.nodes["Compare.001"].inputs[0]
    )
    # group_input.n -> compare_001.B
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[4],
        neighbour_1.nodes["Compare.001"].inputs[1]
    )
    # compare.Result -> boolean_math.Boolean
    neighbour_1.links.new(
        neighbour_1.nodes["Compare"].outputs[0],
        neighbour_1.nodes["Boolean Math"].inputs[0]
    )
    # compare_001.Result -> boolean_math.Boolean
    neighbour_1.links.new(
        neighbour_1.nodes["Compare.001"].outputs[0],
        neighbour_1.nodes["Boolean Math"].inputs[1]
    )
    # j.Value -> compare_002.A
    neighbour_1.links.new(
        neighbour_1.nodes["j"].outputs[0],
        neighbour_1.nodes["Compare.002"].inputs[0]
    )
    # boolean_math.Boolean -> boolean_math_001.Boolean
    neighbour_1.links.new(
        neighbour_1.nodes["Boolean Math"].outputs[0],
        neighbour_1.nodes["Boolean Math.001"].inputs[0]
    )
    # compare_002.Result -> boolean_math_001.Boolean
    neighbour_1.links.new(
        neighbour_1.nodes["Compare.002"].outputs[0],
        neighbour_1.nodes["Boolean Math.001"].inputs[1]
    )
    # j.Value -> compare_003.A
    neighbour_1.links.new(
        neighbour_1.nodes["j"].outputs[0],
        neighbour_1.nodes["Compare.003"].inputs[0]
    )
    # group_input.n -> compare_003.B
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[4],
        neighbour_1.nodes["Compare.003"].inputs[1]
    )
    # boolean_math_001.Boolean -> inside.Boolean
    neighbour_1.links.new(
        neighbour_1.nodes["Boolean Math.001"].outputs[0],
        neighbour_1.nodes["inside"].inputs[0]
    )
    # compare_003.Result -> inside.Boolean
    neighbour_1.links.new(
        neighbour_1.nodes["Compare.003"].outputs[0],
        neighbour_1.nodes["inside"].inputs[1]
    )
    # i_1.Value -> math_003.Value
    neighbour_1.links.new(
        neighbour_1.nodes["i"].outputs[0],
        neighbour_1.nodes["Math.003"].inputs[0]
    )
    # group_input.n -> math_003.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[4],
        neighbour_1.nodes["Math.003"].inputs[1]
    )
    # math_003.Value -> math_004.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Math.003"].outputs[0],
        neighbour_1.nodes["Math.004"].inputs[0]
    )
    # j.Value -> math_004.Value
    neighbour_1.links.new(
        neighbour_1.nodes["j"].outputs[0],
        neighbour_1.nodes["Math.004"].inputs[1]
    )
    # group_input.grid -> sample_index.Geometry
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[0],
        neighbour_1.nodes["Sample Index"].inputs[0]
    )
    # group_input.v -> sample_index.Value
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[1],
        neighbour_1.nodes["Sample Index"].inputs[1]
    )
    # math_004.Value -> sample_index.Index
    neighbour_1.links.new(
        neighbour_1.nodes["Math.004"].outputs[0],
        neighbour_1.nodes["Sample Index"].inputs[2]
    )
    # inside.Boolean -> switch.Switch
    neighbour_1.links.new(
        neighbour_1.nodes["inside"].outputs[0],
        neighbour_1.nodes["Switch"].inputs[0]
    )
    # group_input.edge -> switch.False
    neighbour_1.links.new(
        neighbour_1.nodes["Group Input"].outputs[5],
        neighbour_1.nodes["Switch"].inputs[1]
    )
    # sample_index.Value -> switch.True
    neighbour_1.links.new(
        neighbour_1.nodes["Sample Index"].outputs[0],
        neighbour_1.nodes["Switch"].inputs[2]
    )
    # switch.Output -> group_output.Float
    neighbour_1.links.new(
        neighbour_1.nodes["Switch"].outputs[0],
        neighbour_1.nodes["Group Output"].inputs[0]
    )

    return neighbour_1


def pipes_1_node_group(node_tree_names: dict[typing.Callable, str]):
    """Initialize pipes node group"""
    pipes_1 = bpy.data.node_groups.new(type='GeometryNodeTree', name="pipes")

    pipes_1.color_tag = 'NONE'
    pipes_1.description = ""
    pipes_1.default_group_node_width = 140
    pipes_1.show_modifier_manage_panel = True

    # pipes_1 interface

    # Socket in_
    in__socket = pipes_1.interface.new_socket(name="in_", in_out='OUTPUT', socket_type='NodeSocketFloat')
    in__socket.default_value = 0.0
    in__socket.min_value = -3.4028234663852886e+38
    in__socket.max_value = 3.4028234663852886e+38
    in__socket.subtype = 'NONE'
    in__socket.attribute_domain = 'POINT'
    in__socket.default_input = 'VALUE'
    in__socket.structure_type = 'AUTO'

    # Socket out
    out_socket = pipes_1.interface.new_socket(name="out", in_out='OUTPUT', socket_type='NodeSocketFloat')
    out_socket.default_value = 0.0
    out_socket.min_value = -3.4028234663852886e+38
    out_socket.max_value = 3.4028234663852886e+38
    out_socket.subtype = 'NONE'
    out_socket.attribute_domain = 'POINT'
    out_socket.default_input = 'VALUE'
    out_socket.structure_type = 'AUTO'

    # Socket x
    x_socket = pipes_1.interface.new_socket(name="x", in_out='OUTPUT', socket_type='NodeSocketFloat')
    x_socket.default_value = 0.0
    x_socket.min_value = -3.4028234663852886e+38
    x_socket.max_value = 3.4028234663852886e+38
    x_socket.subtype = 'NONE'
    x_socket.attribute_domain = 'POINT'
    x_socket.default_input = 'VALUE'
    x_socket.structure_type = 'AUTO'

    # Socket y
    y_socket = pipes_1.interface.new_socket(name="y", in_out='OUTPUT', socket_type='NodeSocketFloat')
    y_socket.default_value = 0.0
    y_socket.min_value = -3.4028234663852886e+38
    y_socket.max_value = 3.4028234663852886e+38
    y_socket.subtype = 'NONE'
    y_socket.attribute_domain = 'POINT'
    y_socket.default_input = 'VALUE'
    y_socket.structure_type = 'AUTO'

    # Socket grid
    grid_socket = pipes_1.interface.new_socket(name="grid", in_out='INPUT', socket_type='NodeSocketGeometry')
    grid_socket.attribute_domain = 'POINT'
    grid_socket.default_input = 'VALUE'
    grid_socket.structure_type = 'AUTO'

    # Socket n
    n_socket = pipes_1.interface.new_socket(name="n", in_out='INPUT', socket_type='NodeSocketInt')
    n_socket.default_value = 0
    n_socket.min_value = -2147483648
    n_socket.max_value = 2147483647
    n_socket.subtype = 'NONE'
    n_socket.attribute_domain = 'POINT'
    n_socket.default_input = 'VALUE'
    n_socket.structure_type = 'AUTO'

    # Socket scale
    scale_socket = pipes_1.interface.new_socket(name="scale", in_out='INPUT', socket_type='NodeSocketFloat')
    scale_socket.default_value = 0.0
    scale_socket.min_value = -3.4028234663852886e+38
    scale_socket.max_value = 3.4028234663852886e+38
    scale_socket.subtype = 'NONE'
    scale_socket.attribute_domain = 'POINT'
    scale_socket.default_input = 'VALUE'
    scale_socket.structure_type = 'AUTO'

    # Initialize pipes_1 nodes

    # Node Group Input
    group_input = pipes_1.nodes.new("NodeGroupInput")
    group_input.name = "Group Input"
    group_input.show_options = True

    # Node Group Output
    group_output = pipes_1.nodes.new("NodeGroupOutput")
    group_output.name = "Group Output"
    group_output.show_options = True
    group_output.is_active_output = True

    # Node Named Attribute
    named_attribute = pipes_1.nodes.new("GeometryNodeInputNamedAttribute")
    named_attribute.name = "Named Attribute"
    named_attribute.show_options = True
    named_attribute.data_type = 'FLOAT_COLOR'
    # Name
    named_attribute.inputs[0].default_value = "flux"

    # Node a
    a = pipes_1.nodes.new("FunctionNodeSeparateColor")
    a.name = "a"
    a.show_options = True
    a.mode = 'RGB'

    # Node Named Attribute.001
    named_attribute_001 = pipes_1.nodes.new("GeometryNodeInputNamedAttribute")
    named_attribute_001.name = "Named Attribute.001"
    named_attribute_001.show_options = True
    named_attribute_001.data_type = 'FLOAT_COLOR'
    # Name
    named_attribute_001.inputs[0].default_value = "diagonal flux"

    # Node d
    d = pipes_1.nodes.new("FunctionNodeSeparateColor")
    d.name = "d"
    d.show_options = True
    d.mode = 'RGB'

    # Node Math
    math = pipes_1.nodes.new("ShaderNodeMath")
    math.name = "Math"
    math.show_options = True
    math.operation = 'MULTIPLY'
    math.use_clamp = False

    # Node w
    w = pipes_1.nodes.new("GeometryNodeGroup")
    w.name = "w"
    w.show_options = True
    w.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    w.inputs[2].default_value = -1
    # Socket_4
    w.inputs[3].default_value = 0
    # Socket_6
    w.inputs[5].default_value = 0.0

    # Node Math.001
    math_001 = pipes_1.nodes.new("ShaderNodeMath")
    math_001.name = "Math.001"
    math_001.show_options = True
    math_001.operation = 'MULTIPLY'
    math_001.use_clamp = False

    # Node e
    e = pipes_1.nodes.new("GeometryNodeGroup")
    e.name = "e"
    e.show_options = True
    e.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    e.inputs[2].default_value = 1
    # Socket_4
    e.inputs[3].default_value = 0
    # Socket_6
    e.inputs[5].default_value = 0.0

    # Node Math.002
    math_002 = pipes_1.nodes.new("ShaderNodeMath")
    math_002.name = "Math.002"
    math_002.show_options = True
    math_002.operation = 'MULTIPLY'
    math_002.use_clamp = False

    # Node s
    s = pipes_1.nodes.new("GeometryNodeGroup")
    s.name = "s"
    s.show_options = True
    s.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    s.inputs[2].default_value = 0
    # Socket_4
    s.inputs[3].default_value = -1
    # Socket_6
    s.inputs[5].default_value = 0.0

    # Node Math.003
    math_003 = pipes_1.nodes.new("ShaderNodeMath")
    math_003.name = "Math.003"
    math_003.show_options = True
    math_003.operation = 'MULTIPLY'
    math_003.use_clamp = False

    # Node north
    north = pipes_1.nodes.new("GeometryNodeGroup")
    north.name = "north"
    north.show_options = True
    north.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    north.inputs[2].default_value = 0
    # Socket_4
    north.inputs[3].default_value = 1
    # Socket_6
    north.inputs[5].default_value = 0.0

    # Node Math.004
    math_004 = pipes_1.nodes.new("ShaderNodeMath")
    math_004.name = "Math.004"
    math_004.show_options = True
    math_004.operation = 'MULTIPLY'
    math_004.use_clamp = False

    # Node sw
    sw = pipes_1.nodes.new("GeometryNodeGroup")
    sw.name = "sw"
    sw.show_options = True
    sw.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    sw.inputs[2].default_value = -1
    # Socket_4
    sw.inputs[3].default_value = -1
    # Socket_6
    sw.inputs[5].default_value = 0.0

    # Node Math.005
    math_005 = pipes_1.nodes.new("ShaderNodeMath")
    math_005.name = "Math.005"
    math_005.show_options = True
    math_005.operation = 'MULTIPLY'
    math_005.use_clamp = False

    # Node ne
    ne = pipes_1.nodes.new("GeometryNodeGroup")
    ne.name = "ne"
    ne.show_options = True
    ne.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    ne.inputs[2].default_value = 1
    # Socket_4
    ne.inputs[3].default_value = 1
    # Socket_6
    ne.inputs[5].default_value = 0.0

    # Node Math.006
    math_006 = pipes_1.nodes.new("ShaderNodeMath")
    math_006.name = "Math.006"
    math_006.show_options = True
    math_006.operation = 'MULTIPLY'
    math_006.use_clamp = False

    # Node se
    se = pipes_1.nodes.new("GeometryNodeGroup")
    se.name = "se"
    se.show_options = True
    se.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    se.inputs[2].default_value = 1
    # Socket_4
    se.inputs[3].default_value = -1
    # Socket_6
    se.inputs[5].default_value = 0.0

    # Node Math.007
    math_007 = pipes_1.nodes.new("ShaderNodeMath")
    math_007.name = "Math.007"
    math_007.show_options = True
    math_007.operation = 'MULTIPLY'
    math_007.use_clamp = False

    # Node nw
    nw = pipes_1.nodes.new("GeometryNodeGroup")
    nw.name = "nw"
    nw.show_options = True
    nw.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    nw.inputs[2].default_value = -1
    # Socket_4
    nw.inputs[3].default_value = 1
    # Socket_6
    nw.inputs[5].default_value = 0.0

    # Node Math.008
    math_008 = pipes_1.nodes.new("ShaderNodeMath")
    math_008.name = "Math.008"
    math_008.show_options = True
    math_008.operation = 'SUBTRACT'
    math_008.use_clamp = False

    # Node Math.009
    math_009 = pipes_1.nodes.new("ShaderNodeMath")
    math_009.name = "Math.009"
    math_009.show_options = True
    math_009.operation = 'ADD'
    math_009.use_clamp = False

    # Node Math.010
    math_010 = pipes_1.nodes.new("ShaderNodeMath")
    math_010.name = "Math.010"
    math_010.show_options = True
    math_010.operation = 'ADD'
    math_010.use_clamp = False

    # Node Math.011
    math_011 = pipes_1.nodes.new("ShaderNodeMath")
    math_011.name = "Math.011"
    math_011.show_options = True
    math_011.operation = 'SUBTRACT'
    math_011.use_clamp = False

    # Node Math.012
    math_012 = pipes_1.nodes.new("ShaderNodeMath")
    math_012.name = "Math.012"
    math_012.show_options = True
    math_012.operation = 'SUBTRACT'
    math_012.use_clamp = False

    # Node ox
    ox = pipes_1.nodes.new("ShaderNodeMath")
    ox.name = "ox"
    ox.show_options = True
    ox.operation = 'MULTIPLY'
    ox.use_clamp = False

    # Node Math.013
    math_013 = pipes_1.nodes.new("ShaderNodeMath")
    math_013.name = "Math.013"
    math_013.show_options = True
    math_013.operation = 'SUBTRACT'
    math_013.use_clamp = False

    # Node Math.014
    math_014 = pipes_1.nodes.new("ShaderNodeMath")
    math_014.name = "Math.014"
    math_014.show_options = True
    math_014.operation = 'ADD'
    math_014.use_clamp = False

    # Node Math.015
    math_015 = pipes_1.nodes.new("ShaderNodeMath")
    math_015.name = "Math.015"
    math_015.show_options = True
    math_015.operation = 'ADD'
    math_015.use_clamp = False

    # Node Math.016
    math_016 = pipes_1.nodes.new("ShaderNodeMath")
    math_016.name = "Math.016"
    math_016.show_options = True
    math_016.operation = 'SUBTRACT'
    math_016.use_clamp = False

    # Node Math.017
    math_017 = pipes_1.nodes.new("ShaderNodeMath")
    math_017.name = "Math.017"
    math_017.show_options = True
    math_017.operation = 'SUBTRACT'
    math_017.use_clamp = False

    # Node oy
    oy = pipes_1.nodes.new("ShaderNodeMath")
    oy.name = "oy"
    oy.show_options = True
    oy.operation = 'MULTIPLY'
    oy.use_clamp = False

    # Node Math.018
    math_018 = pipes_1.nodes.new("ShaderNodeMath")
    math_018.name = "Math.018"
    math_018.show_options = True
    math_018.operation = 'ADD'
    math_018.use_clamp = False

    # Node Math.019
    math_019 = pipes_1.nodes.new("ShaderNodeMath")
    math_019.name = "Math.019"
    math_019.show_options = True
    math_019.operation = 'ADD'
    math_019.use_clamp = False

    # Node Math.020
    math_020 = pipes_1.nodes.new("ShaderNodeMath")
    math_020.name = "Math.020"
    math_020.show_options = True
    math_020.operation = 'ADD'
    math_020.use_clamp = False

    # Node Math.021
    math_021 = pipes_1.nodes.new("ShaderNodeMath")
    math_021.name = "Math.021"
    math_021.show_options = True
    math_021.operation = 'ADD'
    math_021.use_clamp = False

    # Node Math.022
    math_022 = pipes_1.nodes.new("ShaderNodeMath")
    math_022.name = "Math.022"
    math_022.show_options = True
    math_022.operation = 'ADD'
    math_022.use_clamp = False

    # Node Math.023
    math_023 = pipes_1.nodes.new("ShaderNodeMath")
    math_023.name = "Math.023"
    math_023.show_options = True
    math_023.operation = 'ADD'
    math_023.use_clamp = False

    # Node Math.024
    math_024 = pipes_1.nodes.new("ShaderNodeMath")
    math_024.name = "Math.024"
    math_024.show_options = True
    math_024.operation = 'ADD'
    math_024.use_clamp = False

    # Node Math.025
    math_025 = pipes_1.nodes.new("ShaderNodeMath")
    math_025.name = "Math.025"
    math_025.show_options = True
    math_025.operation = 'ADD'
    math_025.use_clamp = False

    # Node Math.026
    math_026 = pipes_1.nodes.new("ShaderNodeMath")
    math_026.name = "Math.026"
    math_026.show_options = True
    math_026.operation = 'ADD'
    math_026.use_clamp = False

    # Node Math.027
    math_027 = pipes_1.nodes.new("ShaderNodeMath")
    math_027.name = "Math.027"
    math_027.show_options = True
    math_027.operation = 'ADD'
    math_027.use_clamp = False

    # Node Math.028
    math_028 = pipes_1.nodes.new("ShaderNodeMath")
    math_028.name = "Math.028"
    math_028.show_options = True
    math_028.operation = 'ADD'
    math_028.use_clamp = False

    # Node Math.029
    math_029 = pipes_1.nodes.new("ShaderNodeMath")
    math_029.name = "Math.029"
    math_029.show_options = True
    math_029.operation = 'ADD'
    math_029.use_clamp = False

    # Node Math.030
    math_030 = pipes_1.nodes.new("ShaderNodeMath")
    math_030.name = "Math.030"
    math_030.show_options = True
    math_030.operation = 'ADD'
    math_030.use_clamp = False

    # Node Math.031
    math_031 = pipes_1.nodes.new("ShaderNodeMath")
    math_031.name = "Math.031"
    math_031.show_options = True
    math_031.operation = 'ADD'
    math_031.use_clamp = False

    # Node Math.032
    math_032 = pipes_1.nodes.new("ShaderNodeMath")
    math_032.name = "Math.032"
    math_032.show_options = True
    math_032.operation = 'MULTIPLY'
    math_032.use_clamp = False

    # Node Math.033
    math_033 = pipes_1.nodes.new("ShaderNodeMath")
    math_033.name = "Math.033"
    math_033.show_options = True
    math_033.operation = 'ADD'
    math_033.use_clamp = False

    # Node Math.034
    math_034 = pipes_1.nodes.new("ShaderNodeMath")
    math_034.name = "Math.034"
    math_034.show_options = True
    math_034.operation = 'ADD'
    math_034.use_clamp = False

    # Node Math.035
    math_035 = pipes_1.nodes.new("ShaderNodeMath")
    math_035.name = "Math.035"
    math_035.show_options = True
    math_035.operation = 'SUBTRACT'
    math_035.use_clamp = False

    # Node Math.036
    math_036 = pipes_1.nodes.new("ShaderNodeMath")
    math_036.name = "Math.036"
    math_036.show_options = True
    math_036.operation = 'SUBTRACT'
    math_036.use_clamp = False

    # Node Math.037
    math_037 = pipes_1.nodes.new("ShaderNodeMath")
    math_037.name = "Math.037"
    math_037.show_options = True
    math_037.operation = 'SUBTRACT'
    math_037.use_clamp = False

    # Node Math.038
    math_038 = pipes_1.nodes.new("ShaderNodeMath")
    math_038.name = "Math.038"
    math_038.show_options = True
    math_038.operation = 'ADD'
    math_038.use_clamp = False

    # Node Math.039
    math_039 = pipes_1.nodes.new("ShaderNodeMath")
    math_039.name = "Math.039"
    math_039.show_options = True
    math_039.operation = 'ADD'
    math_039.use_clamp = False

    # Node Math.040
    math_040 = pipes_1.nodes.new("ShaderNodeMath")
    math_040.name = "Math.040"
    math_040.show_options = True
    math_040.operation = 'ADD'
    math_040.use_clamp = False

    # Node Math.041
    math_041 = pipes_1.nodes.new("ShaderNodeMath")
    math_041.name = "Math.041"
    math_041.show_options = True
    math_041.operation = 'SUBTRACT'
    math_041.use_clamp = False

    # Node Math.042
    math_042 = pipes_1.nodes.new("ShaderNodeMath")
    math_042.name = "Math.042"
    math_042.show_options = True
    math_042.operation = 'SUBTRACT'
    math_042.use_clamp = False

    # Node Math.043
    math_043 = pipes_1.nodes.new("ShaderNodeMath")
    math_043.name = "Math.043"
    math_043.show_options = True
    math_043.operation = 'SUBTRACT'
    math_043.use_clamp = False

    # Node Math.044
    math_044 = pipes_1.nodes.new("ShaderNodeMath")
    math_044.name = "Math.044"
    math_044.show_options = True
    math_044.operation = 'ADD'
    math_044.use_clamp = False

    # Set locations
    pipes_1.nodes["Group Input"].location = (-239.13934326171875, -681.327880859375)
    pipes_1.nodes["Group Output"].location = (2498.360595703125, 113.17213439941406)
    pipes_1.nodes["Named Attribute"].location = (-429.13934326171875, 153.17213439941406)
    pipes_1.nodes["a"].location = (-239.13934326171875, 252.17213439941406)
    pipes_1.nodes["Named Attribute.001"].location = (-239.13934326171875, -2659.827880859375)
    pipes_1.nodes["d"].location = (50.86065673828125, -2560.827880859375)
    pipes_1.nodes["Math"].location = (50.86065673828125, 61.1721305847168)
    pipes_1.nodes["w"].location = (340.86065673828125, 123.67213439941406)
    pipes_1.nodes["Math.001"].location = (50.86065673828125, 219.17213439941406)
    pipes_1.nodes["e"].location = (340.86065673828125, 373.672119140625)
    pipes_1.nodes["Math.002"].location = (50.86065673828125, -422.327880859375)
    pipes_1.nodes["s"].location = (340.86065673828125, -677.827880859375)
    pipes_1.nodes["Math.003"].location = (50.86065673828125, -96.82786560058594)
    pipes_1.nodes["north"].location = (340.86065673828125, -126.32786560058594)
    pipes_1.nodes["Math.004"].location = (340.86065673828125, -1480.827880859375)
    pipes_1.nodes["sw"].location = (630.8606567382812, -1425.827880859375)
    pipes_1.nodes["Math.005"].location = (340.86065673828125, -1109.827880859375)
    pipes_1.nodes["ne"].location = (1500.860595703125, -1109.827880859375)
    pipes_1.nodes["Math.006"].location = (340.86065673828125, -2509.827880859375)
    pipes_1.nodes["se"].location = (920.8606567382812, -2294.327880859375)
    pipes_1.nodes["Math.007"].location = (340.86065673828125, -1706.327880859375)
    pipes_1.nodes["nw"].location = (920.8606567382812, -1651.327880859375)
    pipes_1.nodes["Math.008"].location = (50.86065673828125, 893.672119140625)
    pipes_1.nodes["Math.009"].location = (340.86065673828125, 768.672119140625)
    pipes_1.nodes["Math.010"].location = (630.8606567382812, -163.82786560058594)
    pipes_1.nodes["Math.011"].location = (920.8606567382812, -553.827880859375)
    pipes_1.nodes["Math.012"].location = (1210.860595703125, -2038.327880859375)
    pipes_1.nodes["ox"].location = (1500.860595703125, -2005.327880859375)
    pipes_1.nodes["Math.013"].location = (50.86065673828125, 498.672119140625)
    pipes_1.nodes["Math.014"].location = (340.86065673828125, 531.672119140625)
    pipes_1.nodes["Math.015"].location = (630.8606567382812, -321.827880859375)
    pipes_1.nodes["Math.016"].location = (920.8606567382812, -1051.327880859375)
    pipes_1.nodes["Math.017"].location = (1210.860595703125, -2196.327880859375)
    pipes_1.nodes["oy"].location = (1500.860595703125, -2295.327880859375)
    pipes_1.nodes["Math.018"].location = (630.8606567382812, 262.172119140625)
    pipes_1.nodes["Math.019"].location = (920.8606567382812, 79.17213439941406)
    pipes_1.nodes["Math.020"].location = (1210.860595703125, 1097.172119140625)
    pipes_1.nodes["Math.021"].location = (1500.860595703125, -163.82786560058594)
    pipes_1.nodes["Math.022"].location = (1740.860595703125, -1168.827880859375)
    pipes_1.nodes["Math.023"].location = (2005.860595703125, -1135.827880859375)
    pipes_1.nodes["Math.024"].location = (2270.860595703125, -9.827868461608887)
    pipes_1.nodes["Math.025"].location = (50.86065673828125, 735.672119140625)
    pipes_1.nodes["Math.026"].location = (340.86065673828125, 1350.672119140625)
    pipes_1.nodes["Math.027"].location = (630.8606567382812, 420.172119140625)
    pipes_1.nodes["Math.028"].location = (920.8606567382812, -236.82786560058594)
    pipes_1.nodes["Math.029"].location = (1210.860595703125, -1130.327880859375)
    pipes_1.nodes["Math.030"].location = (1500.860595703125, -1777.327880859375)
    pipes_1.nodes["Math.031"].location = (1740.860595703125, -1744.327880859375)
    pipes_1.nodes["Math.032"].location = (2005.860595703125, -1711.327880859375)
    pipes_1.nodes["Math.033"].location = (920.8606567382812, -78.82786560058594)
    pipes_1.nodes["Math.034"].location = (1210.860595703125, -45.8278694152832)
    pipes_1.nodes["Math.035"].location = (1500.860595703125, 953.672119140625)
    pipes_1.nodes["Math.036"].location = (1740.860595703125, 986.672119140625)
    pipes_1.nodes["Math.037"].location = (2005.860595703125, 482.672119140625)
    pipes_1.nodes["Math.038"].location = (2270.860595703125, -461.827880859375)
    pipes_1.nodes["Math.039"].location = (920.8606567382812, -394.827880859375)
    pipes_1.nodes["Math.040"].location = (1210.860595703125, -972.327880859375)
    pipes_1.nodes["Math.041"].location = (1500.860595703125, 416.672119140625)
    pipes_1.nodes["Math.042"].location = (1740.860595703125, 449.672119140625)
    pipes_1.nodes["Math.043"].location = (2005.860595703125, 719.672119140625)
    pipes_1.nodes["Math.044"].location = (2270.860595703125, 752.672119140625)

    # Set dimensions
    pipes_1.nodes["Group Input"].width  = 140.0
    pipes_1.nodes["Group Input"].height = 100.0

    pipes_1.nodes["Group Output"].width  = 140.0
    pipes_1.nodes["Group Output"].height = 100.0

    pipes_1.nodes["Named Attribute"].width  = 140.0
    pipes_1.nodes["Named Attribute"].height = 100.0

    pipes_1.nodes["a"].width  = 140.0
    pipes_1.nodes["a"].height = 100.0

    pipes_1.nodes["Named Attribute.001"].width  = 140.0
    pipes_1.nodes["Named Attribute.001"].height = 100.0

    pipes_1.nodes["d"].width  = 140.0
    pipes_1.nodes["d"].height = 100.0

    pipes_1.nodes["Math"].width  = 140.0
    pipes_1.nodes["Math"].height = 100.0

    pipes_1.nodes["w"].width  = 140.0
    pipes_1.nodes["w"].height = 100.0

    pipes_1.nodes["Math.001"].width  = 140.0
    pipes_1.nodes["Math.001"].height = 100.0

    pipes_1.nodes["e"].width  = 140.0
    pipes_1.nodes["e"].height = 100.0

    pipes_1.nodes["Math.002"].width  = 140.0
    pipes_1.nodes["Math.002"].height = 100.0

    pipes_1.nodes["s"].width  = 140.0
    pipes_1.nodes["s"].height = 100.0

    pipes_1.nodes["Math.003"].width  = 140.0
    pipes_1.nodes["Math.003"].height = 100.0

    pipes_1.nodes["north"].width  = 140.0
    pipes_1.nodes["north"].height = 100.0

    pipes_1.nodes["Math.004"].width  = 140.0
    pipes_1.nodes["Math.004"].height = 100.0

    pipes_1.nodes["sw"].width  = 140.0
    pipes_1.nodes["sw"].height = 100.0

    pipes_1.nodes["Math.005"].width  = 140.0
    pipes_1.nodes["Math.005"].height = 100.0

    pipes_1.nodes["ne"].width  = 140.0
    pipes_1.nodes["ne"].height = 100.0

    pipes_1.nodes["Math.006"].width  = 140.0
    pipes_1.nodes["Math.006"].height = 100.0

    pipes_1.nodes["se"].width  = 140.0
    pipes_1.nodes["se"].height = 100.0

    pipes_1.nodes["Math.007"].width  = 140.0
    pipes_1.nodes["Math.007"].height = 100.0

    pipes_1.nodes["nw"].width  = 140.0
    pipes_1.nodes["nw"].height = 100.0

    pipes_1.nodes["Math.008"].width  = 140.0
    pipes_1.nodes["Math.008"].height = 100.0

    pipes_1.nodes["Math.009"].width  = 140.0
    pipes_1.nodes["Math.009"].height = 100.0

    pipes_1.nodes["Math.010"].width  = 140.0
    pipes_1.nodes["Math.010"].height = 100.0

    pipes_1.nodes["Math.011"].width  = 140.0
    pipes_1.nodes["Math.011"].height = 100.0

    pipes_1.nodes["Math.012"].width  = 140.0
    pipes_1.nodes["Math.012"].height = 100.0

    pipes_1.nodes["ox"].width  = 140.0
    pipes_1.nodes["ox"].height = 100.0

    pipes_1.nodes["Math.013"].width  = 140.0
    pipes_1.nodes["Math.013"].height = 100.0

    pipes_1.nodes["Math.014"].width  = 140.0
    pipes_1.nodes["Math.014"].height = 100.0

    pipes_1.nodes["Math.015"].width  = 140.0
    pipes_1.nodes["Math.015"].height = 100.0

    pipes_1.nodes["Math.016"].width  = 140.0
    pipes_1.nodes["Math.016"].height = 100.0

    pipes_1.nodes["Math.017"].width  = 140.0
    pipes_1.nodes["Math.017"].height = 100.0

    pipes_1.nodes["oy"].width  = 140.0
    pipes_1.nodes["oy"].height = 100.0

    pipes_1.nodes["Math.018"].width  = 140.0
    pipes_1.nodes["Math.018"].height = 100.0

    pipes_1.nodes["Math.019"].width  = 140.0
    pipes_1.nodes["Math.019"].height = 100.0

    pipes_1.nodes["Math.020"].width  = 140.0
    pipes_1.nodes["Math.020"].height = 100.0

    pipes_1.nodes["Math.021"].width  = 140.0
    pipes_1.nodes["Math.021"].height = 100.0

    pipes_1.nodes["Math.022"].width  = 140.0
    pipes_1.nodes["Math.022"].height = 100.0

    pipes_1.nodes["Math.023"].width  = 140.0
    pipes_1.nodes["Math.023"].height = 100.0

    pipes_1.nodes["Math.024"].width  = 140.0
    pipes_1.nodes["Math.024"].height = 100.0

    pipes_1.nodes["Math.025"].width  = 140.0
    pipes_1.nodes["Math.025"].height = 100.0

    pipes_1.nodes["Math.026"].width  = 140.0
    pipes_1.nodes["Math.026"].height = 100.0

    pipes_1.nodes["Math.027"].width  = 140.0
    pipes_1.nodes["Math.027"].height = 100.0

    pipes_1.nodes["Math.028"].width  = 140.0
    pipes_1.nodes["Math.028"].height = 100.0

    pipes_1.nodes["Math.029"].width  = 140.0
    pipes_1.nodes["Math.029"].height = 100.0

    pipes_1.nodes["Math.030"].width  = 140.0
    pipes_1.nodes["Math.030"].height = 100.0

    pipes_1.nodes["Math.031"].width  = 140.0
    pipes_1.nodes["Math.031"].height = 100.0

    pipes_1.nodes["Math.032"].width  = 140.0
    pipes_1.nodes["Math.032"].height = 100.0

    pipes_1.nodes["Math.033"].width  = 140.0
    pipes_1.nodes["Math.033"].height = 100.0

    pipes_1.nodes["Math.034"].width  = 140.0
    pipes_1.nodes["Math.034"].height = 100.0

    pipes_1.nodes["Math.035"].width  = 140.0
    pipes_1.nodes["Math.035"].height = 100.0

    pipes_1.nodes["Math.036"].width  = 140.0
    pipes_1.nodes["Math.036"].height = 100.0

    pipes_1.nodes["Math.037"].width  = 140.0
    pipes_1.nodes["Math.037"].height = 100.0

    pipes_1.nodes["Math.038"].width  = 140.0
    pipes_1.nodes["Math.038"].height = 100.0

    pipes_1.nodes["Math.039"].width  = 140.0
    pipes_1.nodes["Math.039"].height = 100.0

    pipes_1.nodes["Math.040"].width  = 140.0
    pipes_1.nodes["Math.040"].height = 100.0

    pipes_1.nodes["Math.041"].width  = 140.0
    pipes_1.nodes["Math.041"].height = 100.0

    pipes_1.nodes["Math.042"].width  = 140.0
    pipes_1.nodes["Math.042"].height = 100.0

    pipes_1.nodes["Math.043"].width  = 140.0
    pipes_1.nodes["Math.043"].height = 100.0

    pipes_1.nodes["Math.044"].width  = 140.0
    pipes_1.nodes["Math.044"].height = 100.0


    # Initialize pipes_1 links

    # named_attribute.Attribute -> a.Color
    pipes_1.links.new(
        pipes_1.nodes["Named Attribute"].outputs[0],
        pipes_1.nodes["a"].inputs[0]
    )
    # named_attribute_001.Attribute -> d.Color
    pipes_1.links.new(
        pipes_1.nodes["Named Attribute.001"].outputs[0],
        pipes_1.nodes["d"].inputs[0]
    )
    # a.Green -> math.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[1],
        pipes_1.nodes["Math"].inputs[0]
    )
    # group_input.scale -> math.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math"].inputs[1]
    )
    # group_input.grid -> w.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["w"].inputs[0]
    )
    # math.Value -> w.v
    pipes_1.links.new(
        pipes_1.nodes["Math"].outputs[0],
        pipes_1.nodes["w"].inputs[1]
    )
    # group_input.n -> w.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["w"].inputs[4]
    )
    # a.Red -> math_001.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[0],
        pipes_1.nodes["Math.001"].inputs[0]
    )
    # group_input.scale -> math_001.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.001"].inputs[1]
    )
    # group_input.grid -> e.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["e"].inputs[0]
    )
    # math_001.Value -> e.v
    pipes_1.links.new(
        pipes_1.nodes["Math.001"].outputs[0],
        pipes_1.nodes["e"].inputs[1]
    )
    # group_input.n -> e.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["e"].inputs[4]
    )
    # a.Alpha -> math_002.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[3],
        pipes_1.nodes["Math.002"].inputs[0]
    )
    # group_input.scale -> math_002.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.002"].inputs[1]
    )
    # group_input.grid -> s.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["s"].inputs[0]
    )
    # math_002.Value -> s.v
    pipes_1.links.new(
        pipes_1.nodes["Math.002"].outputs[0],
        pipes_1.nodes["s"].inputs[1]
    )
    # group_input.n -> s.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["s"].inputs[4]
    )
    # a.Blue -> math_003.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[2],
        pipes_1.nodes["Math.003"].inputs[0]
    )
    # group_input.scale -> math_003.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.003"].inputs[1]
    )
    # group_input.grid -> north.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["north"].inputs[0]
    )
    # math_003.Value -> north.v
    pipes_1.links.new(
        pipes_1.nodes["Math.003"].outputs[0],
        pipes_1.nodes["north"].inputs[1]
    )
    # group_input.n -> north.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["north"].inputs[4]
    )
    # d.Green -> math_004.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[1],
        pipes_1.nodes["Math.004"].inputs[0]
    )
    # group_input.scale -> math_004.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.004"].inputs[1]
    )
    # group_input.grid -> sw.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["sw"].inputs[0]
    )
    # math_004.Value -> sw.v
    pipes_1.links.new(
        pipes_1.nodes["Math.004"].outputs[0],
        pipes_1.nodes["sw"].inputs[1]
    )
    # group_input.n -> sw.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["sw"].inputs[4]
    )
    # d.Red -> math_005.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[0],
        pipes_1.nodes["Math.005"].inputs[0]
    )
    # group_input.scale -> math_005.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.005"].inputs[1]
    )
    # group_input.grid -> ne.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["ne"].inputs[0]
    )
    # math_005.Value -> ne.v
    pipes_1.links.new(
        pipes_1.nodes["Math.005"].outputs[0],
        pipes_1.nodes["ne"].inputs[1]
    )
    # group_input.n -> ne.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["ne"].inputs[4]
    )
    # d.Alpha -> math_006.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[3],
        pipes_1.nodes["Math.006"].inputs[0]
    )
    # group_input.scale -> math_006.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.006"].inputs[1]
    )
    # group_input.grid -> se.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["se"].inputs[0]
    )
    # math_006.Value -> se.v
    pipes_1.links.new(
        pipes_1.nodes["Math.006"].outputs[0],
        pipes_1.nodes["se"].inputs[1]
    )
    # group_input.n -> se.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["se"].inputs[4]
    )
    # d.Blue -> math_007.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[2],
        pipes_1.nodes["Math.007"].inputs[0]
    )
    # group_input.scale -> math_007.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.007"].inputs[1]
    )
    # group_input.grid -> nw.grid
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[0],
        pipes_1.nodes["nw"].inputs[0]
    )
    # math_007.Value -> nw.v
    pipes_1.links.new(
        pipes_1.nodes["Math.007"].outputs[0],
        pipes_1.nodes["nw"].inputs[1]
    )
    # group_input.n -> nw.n
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[1],
        pipes_1.nodes["nw"].inputs[4]
    )
    # a.Green -> math_008.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[1],
        pipes_1.nodes["Math.008"].inputs[0]
    )
    # a.Red -> math_008.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[0],
        pipes_1.nodes["Math.008"].inputs[1]
    )
    # math_008.Value -> math_009.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.008"].outputs[0],
        pipes_1.nodes["Math.009"].inputs[0]
    )
    # d.Green -> math_009.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[1],
        pipes_1.nodes["Math.009"].inputs[1]
    )
    # math_009.Value -> math_010.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.009"].outputs[0],
        pipes_1.nodes["Math.010"].inputs[0]
    )
    # d.Blue -> math_010.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[2],
        pipes_1.nodes["Math.010"].inputs[1]
    )
    # math_010.Value -> math_011.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.010"].outputs[0],
        pipes_1.nodes["Math.011"].inputs[0]
    )
    # d.Red -> math_011.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[0],
        pipes_1.nodes["Math.011"].inputs[1]
    )
    # math_011.Value -> math_012.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.011"].outputs[0],
        pipes_1.nodes["Math.012"].inputs[0]
    )
    # d.Alpha -> math_012.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[3],
        pipes_1.nodes["Math.012"].inputs[1]
    )
    # math_012.Value -> ox.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.012"].outputs[0],
        pipes_1.nodes["ox"].inputs[0]
    )
    # group_input.scale -> ox.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["ox"].inputs[1]
    )
    # a.Alpha -> math_013.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[3],
        pipes_1.nodes["Math.013"].inputs[0]
    )
    # a.Blue -> math_013.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[2],
        pipes_1.nodes["Math.013"].inputs[1]
    )
    # math_013.Value -> math_014.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.013"].outputs[0],
        pipes_1.nodes["Math.014"].inputs[0]
    )
    # d.Green -> math_014.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[1],
        pipes_1.nodes["Math.014"].inputs[1]
    )
    # math_014.Value -> math_015.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.014"].outputs[0],
        pipes_1.nodes["Math.015"].inputs[0]
    )
    # d.Alpha -> math_015.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[3],
        pipes_1.nodes["Math.015"].inputs[1]
    )
    # math_015.Value -> math_016.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.015"].outputs[0],
        pipes_1.nodes["Math.016"].inputs[0]
    )
    # d.Red -> math_016.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[0],
        pipes_1.nodes["Math.016"].inputs[1]
    )
    # math_016.Value -> math_017.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.016"].outputs[0],
        pipes_1.nodes["Math.017"].inputs[0]
    )
    # d.Blue -> math_017.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[2],
        pipes_1.nodes["Math.017"].inputs[1]
    )
    # math_017.Value -> oy.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.017"].outputs[0],
        pipes_1.nodes["oy"].inputs[0]
    )
    # group_input.scale -> oy.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["oy"].inputs[1]
    )
    # w.Float -> math_018.Value
    pipes_1.links.new(
        pipes_1.nodes["w"].outputs[0],
        pipes_1.nodes["Math.018"].inputs[0]
    )
    # e.Float -> math_018.Value
    pipes_1.links.new(
        pipes_1.nodes["e"].outputs[0],
        pipes_1.nodes["Math.018"].inputs[1]
    )
    # math_018.Value -> math_019.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.018"].outputs[0],
        pipes_1.nodes["Math.019"].inputs[0]
    )
    # s.Float -> math_019.Value
    pipes_1.links.new(
        pipes_1.nodes["s"].outputs[0],
        pipes_1.nodes["Math.019"].inputs[1]
    )
    # math_019.Value -> math_020.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.019"].outputs[0],
        pipes_1.nodes["Math.020"].inputs[0]
    )
    # north.Float -> math_020.Value
    pipes_1.links.new(
        pipes_1.nodes["north"].outputs[0],
        pipes_1.nodes["Math.020"].inputs[1]
    )
    # math_020.Value -> math_021.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.020"].outputs[0],
        pipes_1.nodes["Math.021"].inputs[0]
    )
    # sw.Float -> math_021.Value
    pipes_1.links.new(
        pipes_1.nodes["sw"].outputs[0],
        pipes_1.nodes["Math.021"].inputs[1]
    )
    # math_021.Value -> math_022.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.021"].outputs[0],
        pipes_1.nodes["Math.022"].inputs[0]
    )
    # ne.Float -> math_022.Value
    pipes_1.links.new(
        pipes_1.nodes["ne"].outputs[0],
        pipes_1.nodes["Math.022"].inputs[1]
    )
    # math_022.Value -> math_023.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.022"].outputs[0],
        pipes_1.nodes["Math.023"].inputs[0]
    )
    # se.Float -> math_023.Value
    pipes_1.links.new(
        pipes_1.nodes["se"].outputs[0],
        pipes_1.nodes["Math.023"].inputs[1]
    )
    # math_023.Value -> math_024.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.023"].outputs[0],
        pipes_1.nodes["Math.024"].inputs[0]
    )
    # nw.Float -> math_024.Value
    pipes_1.links.new(
        pipes_1.nodes["nw"].outputs[0],
        pipes_1.nodes["Math.024"].inputs[1]
    )
    # a.Red -> math_025.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[0],
        pipes_1.nodes["Math.025"].inputs[0]
    )
    # a.Green -> math_025.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[1],
        pipes_1.nodes["Math.025"].inputs[1]
    )
    # math_025.Value -> math_026.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.025"].outputs[0],
        pipes_1.nodes["Math.026"].inputs[0]
    )
    # a.Blue -> math_026.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[2],
        pipes_1.nodes["Math.026"].inputs[1]
    )
    # math_026.Value -> math_027.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.026"].outputs[0],
        pipes_1.nodes["Math.027"].inputs[0]
    )
    # a.Alpha -> math_027.Value
    pipes_1.links.new(
        pipes_1.nodes["a"].outputs[3],
        pipes_1.nodes["Math.027"].inputs[1]
    )
    # math_027.Value -> math_028.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.027"].outputs[0],
        pipes_1.nodes["Math.028"].inputs[0]
    )
    # d.Red -> math_028.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[0],
        pipes_1.nodes["Math.028"].inputs[1]
    )
    # math_028.Value -> math_029.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.028"].outputs[0],
        pipes_1.nodes["Math.029"].inputs[0]
    )
    # d.Green -> math_029.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[1],
        pipes_1.nodes["Math.029"].inputs[1]
    )
    # math_029.Value -> math_030.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.029"].outputs[0],
        pipes_1.nodes["Math.030"].inputs[0]
    )
    # d.Blue -> math_030.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[2],
        pipes_1.nodes["Math.030"].inputs[1]
    )
    # math_030.Value -> math_031.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.030"].outputs[0],
        pipes_1.nodes["Math.031"].inputs[0]
    )
    # d.Alpha -> math_031.Value
    pipes_1.links.new(
        pipes_1.nodes["d"].outputs[3],
        pipes_1.nodes["Math.031"].inputs[1]
    )
    # math_031.Value -> math_032.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.031"].outputs[0],
        pipes_1.nodes["Math.032"].inputs[0]
    )
    # group_input.scale -> math_032.Value
    pipes_1.links.new(
        pipes_1.nodes["Group Input"].outputs[2],
        pipes_1.nodes["Math.032"].inputs[1]
    )
    # w.Float -> math_033.Value
    pipes_1.links.new(
        pipes_1.nodes["w"].outputs[0],
        pipes_1.nodes["Math.033"].inputs[0]
    )
    # sw.Float -> math_033.Value
    pipes_1.links.new(
        pipes_1.nodes["sw"].outputs[0],
        pipes_1.nodes["Math.033"].inputs[1]
    )
    # math_033.Value -> math_034.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.033"].outputs[0],
        pipes_1.nodes["Math.034"].inputs[0]
    )
    # nw.Float -> math_034.Value
    pipes_1.links.new(
        pipes_1.nodes["nw"].outputs[0],
        pipes_1.nodes["Math.034"].inputs[1]
    )
    # math_034.Value -> math_035.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.034"].outputs[0],
        pipes_1.nodes["Math.035"].inputs[0]
    )
    # e.Float -> math_035.Value
    pipes_1.links.new(
        pipes_1.nodes["e"].outputs[0],
        pipes_1.nodes["Math.035"].inputs[1]
    )
    # math_035.Value -> math_036.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.035"].outputs[0],
        pipes_1.nodes["Math.036"].inputs[0]
    )
    # ne.Float -> math_036.Value
    pipes_1.links.new(
        pipes_1.nodes["ne"].outputs[0],
        pipes_1.nodes["Math.036"].inputs[1]
    )
    # math_036.Value -> math_037.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.036"].outputs[0],
        pipes_1.nodes["Math.037"].inputs[0]
    )
    # se.Float -> math_037.Value
    pipes_1.links.new(
        pipes_1.nodes["se"].outputs[0],
        pipes_1.nodes["Math.037"].inputs[1]
    )
    # math_037.Value -> math_038.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.037"].outputs[0],
        pipes_1.nodes["Math.038"].inputs[0]
    )
    # ox.Value -> math_038.Value
    pipes_1.links.new(
        pipes_1.nodes["ox"].outputs[0],
        pipes_1.nodes["Math.038"].inputs[1]
    )
    # s.Float -> math_039.Value
    pipes_1.links.new(
        pipes_1.nodes["s"].outputs[0],
        pipes_1.nodes["Math.039"].inputs[0]
    )
    # sw.Float -> math_039.Value
    pipes_1.links.new(
        pipes_1.nodes["sw"].outputs[0],
        pipes_1.nodes["Math.039"].inputs[1]
    )
    # math_039.Value -> math_040.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.039"].outputs[0],
        pipes_1.nodes["Math.040"].inputs[0]
    )
    # se.Float -> math_040.Value
    pipes_1.links.new(
        pipes_1.nodes["se"].outputs[0],
        pipes_1.nodes["Math.040"].inputs[1]
    )
    # math_040.Value -> math_041.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.040"].outputs[0],
        pipes_1.nodes["Math.041"].inputs[0]
    )
    # north.Float -> math_041.Value
    pipes_1.links.new(
        pipes_1.nodes["north"].outputs[0],
        pipes_1.nodes["Math.041"].inputs[1]
    )
    # math_041.Value -> math_042.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.041"].outputs[0],
        pipes_1.nodes["Math.042"].inputs[0]
    )
    # ne.Float -> math_042.Value
    pipes_1.links.new(
        pipes_1.nodes["ne"].outputs[0],
        pipes_1.nodes["Math.042"].inputs[1]
    )
    # math_042.Value -> math_043.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.042"].outputs[0],
        pipes_1.nodes["Math.043"].inputs[0]
    )
    # nw.Float -> math_043.Value
    pipes_1.links.new(
        pipes_1.nodes["nw"].outputs[0],
        pipes_1.nodes["Math.043"].inputs[1]
    )
    # math_043.Value -> math_044.Value
    pipes_1.links.new(
        pipes_1.nodes["Math.043"].outputs[0],
        pipes_1.nodes["Math.044"].inputs[0]
    )
    # oy.Value -> math_044.Value
    pipes_1.links.new(
        pipes_1.nodes["oy"].outputs[0],
        pipes_1.nodes["Math.044"].inputs[1]
    )
    # math_024.Value -> group_output.in_
    pipes_1.links.new(
        pipes_1.nodes["Math.024"].outputs[0],
        pipes_1.nodes["Group Output"].inputs[0]
    )
    # math_032.Value -> group_output.out
    pipes_1.links.new(
        pipes_1.nodes["Math.032"].outputs[0],
        pipes_1.nodes["Group Output"].inputs[1]
    )
    # math_038.Value -> group_output.x
    pipes_1.links.new(
        pipes_1.nodes["Math.038"].outputs[0],
        pipes_1.nodes["Group Output"].inputs[2]
    )
    # math_044.Value -> group_output.y
    pipes_1.links.new(
        pipes_1.nodes["Math.044"].outputs[0],
        pipes_1.nodes["Group Output"].inputs[3]
    )

    return pipes_1


def slide_1_node_group(node_tree_names: dict[typing.Callable, str]):
    """Initialize slide node group"""
    slide_1 = bpy.data.node_groups.new(type='GeometryNodeTree', name="slide")

    slide_1.color_tag = 'NONE'
    slide_1.description = ""
    slide_1.default_group_node_width = 140
    slide_1.show_modifier_manage_panel = True

    # slide_1 interface

    # Socket Float
    float_socket = slide_1.interface.new_socket(name="Float", in_out='OUTPUT', socket_type='NodeSocketFloat')
    float_socket.default_value = 0.0
    float_socket.min_value = -3.4028234663852886e+38
    float_socket.max_value = 3.4028234663852886e+38
    float_socket.subtype = 'NONE'
    float_socket.attribute_domain = 'POINT'
    float_socket.default_input = 'VALUE'
    float_socket.structure_type = 'AUTO'

    # Socket grid
    grid_socket = slide_1.interface.new_socket(name="grid", in_out='INPUT', socket_type='NodeSocketGeometry')
    grid_socket.attribute_domain = 'POINT'
    grid_socket.default_input = 'VALUE'
    grid_socket.structure_type = 'AUTO'

    # Socket di
    di_socket = slide_1.interface.new_socket(name="di", in_out='INPUT', socket_type='NodeSocketInt')
    di_socket.default_value = 0
    di_socket.min_value = -2147483648
    di_socket.max_value = 2147483647
    di_socket.subtype = 'NONE'
    di_socket.attribute_domain = 'POINT'
    di_socket.default_input = 'VALUE'
    di_socket.structure_type = 'AUTO'

    # Socket dj
    dj_socket = slide_1.interface.new_socket(name="dj", in_out='INPUT', socket_type='NodeSocketInt')
    dj_socket.default_value = 0
    dj_socket.min_value = -2147483648
    dj_socket.max_value = 2147483647
    dj_socket.subtype = 'NONE'
    dj_socket.attribute_domain = 'POINT'
    dj_socket.default_input = 'VALUE'
    dj_socket.structure_type = 'AUTO'

    # Socket n
    n_socket = slide_1.interface.new_socket(name="n", in_out='INPUT', socket_type='NodeSocketInt')
    n_socket.default_value = 0
    n_socket.min_value = -2147483648
    n_socket.max_value = 2147483647
    n_socket.subtype = 'NONE'
    n_socket.attribute_domain = 'POINT'
    n_socket.default_input = 'VALUE'
    n_socket.structure_type = 'AUTO'

    # Socket talus
    talus_socket = slide_1.interface.new_socket(name="talus", in_out='INPUT', socket_type='NodeSocketFloat')
    talus_socket.default_value = 0.0
    talus_socket.min_value = -3.4028234663852886e+38
    talus_socket.max_value = 3.4028234663852886e+38
    talus_socket.subtype = 'NONE'
    talus_socket.attribute_domain = 'POINT'
    talus_socket.default_input = 'VALUE'
    talus_socket.structure_type = 'AUTO'

    # Initialize slide_1 nodes

    # Node Group Input
    group_input = slide_1.nodes.new("NodeGroupInput")
    group_input.name = "Group Input"
    group_input.show_options = True

    # Node Group Output
    group_output = slide_1.nodes.new("NodeGroupOutput")
    group_output.name = "Group Output"
    group_output.show_options = True
    group_output.is_active_output = True

    # Node Position
    position = slide_1.nodes.new("GeometryNodeInputPosition")
    position.name = "Position"
    position.show_options = True

    # Node z
    z = slide_1.nodes.new("ShaderNodeSeparateXYZ")
    z.name = "z"
    z.show_options = True

    # Node other
    other = slide_1.nodes.new("GeometryNodeGroup")
    other.name = "other"
    other.show_options = True
    other.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]

    # Node Combine XYZ
    combine_xyz = slide_1.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz.name = "Combine XYZ"
    combine_xyz.show_options = True
    # Z
    combine_xyz.inputs[2].default_value = 0.0

    # Node Vector Math
    vector_math = slide_1.nodes.new("ShaderNodeVectorMath")
    vector_math.name = "Vector Math"
    vector_math.show_options = True
    vector_math.operation = 'LENGTH'

    # Node drop
    drop = slide_1.nodes.new("ShaderNodeMath")
    drop.name = "drop"
    drop.show_options = True
    drop.operation = 'MULTIPLY'
    drop.use_clamp = False

    # Node Math
    math = slide_1.nodes.new("ShaderNodeMath")
    math.name = "Math"
    math.show_options = True
    math.operation = 'SUBTRACT'
    math.use_clamp = False

    # Node Math.001
    math_001 = slide_1.nodes.new("ShaderNodeMath")
    math_001.name = "Math.001"
    math_001.show_options = True
    math_001.operation = 'SUBTRACT'
    math_001.use_clamp = False

    # Node Math.002
    math_002 = slide_1.nodes.new("ShaderNodeMath")
    math_002.name = "Math.002"
    math_002.show_options = True
    math_002.operation = 'MAXIMUM'
    math_002.use_clamp = False
    # Value_001
    math_002.inputs[1].default_value = 0.0

    # Node Math.003
    math_003 = slide_1.nodes.new("ShaderNodeMath")
    math_003.name = "Math.003"
    math_003.show_options = True
    math_003.operation = 'SUBTRACT'
    math_003.use_clamp = False

    # Node Math.004
    math_004 = slide_1.nodes.new("ShaderNodeMath")
    math_004.name = "Math.004"
    math_004.show_options = True
    math_004.operation = 'SUBTRACT'
    math_004.use_clamp = False

    # Node Math.005
    math_005 = slide_1.nodes.new("ShaderNodeMath")
    math_005.name = "Math.005"
    math_005.show_options = True
    math_005.operation = 'MAXIMUM'
    math_005.use_clamp = False
    # Value_001
    math_005.inputs[1].default_value = 0.0

    # Node Math.006
    math_006 = slide_1.nodes.new("ShaderNodeMath")
    math_006.name = "Math.006"
    math_006.show_options = True
    math_006.operation = 'SUBTRACT'
    math_006.use_clamp = False

    # Set locations
    slide_1.nodes["Group Input"].location = (-21.83333396911621, -53.33333206176758)
    slide_1.nodes["Group Output"].location = (1408.1666259765625, 48.66666793823242)
    slide_1.nodes["Position"].location = (-21.83333396911621, -375.3333435058594)
    slide_1.nodes["z"].location = (168.1666717529297, -298.3333435058594)
    slide_1.nodes["other"].location = (383.1666564941406, -48.33333206176758)
    slide_1.nodes["Combine XYZ"].location = (168.1666717529297, 54.66666793823242)
    slide_1.nodes["Vector Math"].location = (383.1666564941406, 87.66666412353516)
    slide_1.nodes["drop"].location = (610.6666870117188, 76.66666412353516)
    slide_1.nodes["Math"].location = (610.6666870117188, -81.33333587646484)
    slide_1.nodes["Math.001"].location = (825.6666870117188, 107.66666412353516)
    slide_1.nodes["Math.002"].location = (1015.6666870117188, 140.6666717529297)
    slide_1.nodes["Math.003"].location = (610.6666870117188, -309.3333435058594)
    slide_1.nodes["Math.004"].location = (825.6666870117188, -276.3333435058594)
    slide_1.nodes["Math.005"].location = (1015.6666870117188, -243.3333282470703)
    slide_1.nodes["Math.006"].location = (1218.1666259765625, 37.66666793823242)

    # Set dimensions
    slide_1.nodes["Group Input"].width  = 140.0
    slide_1.nodes["Group Input"].height = 100.0

    slide_1.nodes["Group Output"].width  = 140.0
    slide_1.nodes["Group Output"].height = 100.0

    slide_1.nodes["Position"].width  = 140.0
    slide_1.nodes["Position"].height = 100.0

    slide_1.nodes["z"].width  = 140.0
    slide_1.nodes["z"].height = 100.0

    slide_1.nodes["other"].width  = 140.0
    slide_1.nodes["other"].height = 100.0

    slide_1.nodes["Combine XYZ"].width  = 140.0
    slide_1.nodes["Combine XYZ"].height = 100.0

    slide_1.nodes["Vector Math"].width  = 140.0
    slide_1.nodes["Vector Math"].height = 100.0

    slide_1.nodes["drop"].width  = 140.0
    slide_1.nodes["drop"].height = 100.0

    slide_1.nodes["Math"].width  = 140.0
    slide_1.nodes["Math"].height = 100.0

    slide_1.nodes["Math.001"].width  = 140.0
    slide_1.nodes["Math.001"].height = 100.0

    slide_1.nodes["Math.002"].width  = 140.0
    slide_1.nodes["Math.002"].height = 100.0

    slide_1.nodes["Math.003"].width  = 140.0
    slide_1.nodes["Math.003"].height = 100.0

    slide_1.nodes["Math.004"].width  = 140.0
    slide_1.nodes["Math.004"].height = 100.0

    slide_1.nodes["Math.005"].width  = 140.0
    slide_1.nodes["Math.005"].height = 100.0

    slide_1.nodes["Math.006"].width  = 140.0
    slide_1.nodes["Math.006"].height = 100.0


    # Initialize slide_1 links

    # position.Position -> z.Vector
    slide_1.links.new(
        slide_1.nodes["Position"].outputs[0],
        slide_1.nodes["z"].inputs[0]
    )
    # group_input.grid -> other.grid
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[0],
        slide_1.nodes["other"].inputs[0]
    )
    # z.Z -> other.v
    slide_1.links.new(
        slide_1.nodes["z"].outputs[2],
        slide_1.nodes["other"].inputs[1]
    )
    # group_input.di -> other.di
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[1],
        slide_1.nodes["other"].inputs[2]
    )
    # group_input.dj -> other.dj
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[2],
        slide_1.nodes["other"].inputs[3]
    )
    # group_input.n -> other.n
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[3],
        slide_1.nodes["other"].inputs[4]
    )
    # z.Z -> other.edge
    slide_1.links.new(
        slide_1.nodes["z"].outputs[2],
        slide_1.nodes["other"].inputs[5]
    )
    # group_input.di -> combine_xyz.X
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[1],
        slide_1.nodes["Combine XYZ"].inputs[0]
    )
    # group_input.dj -> combine_xyz.Y
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[2],
        slide_1.nodes["Combine XYZ"].inputs[1]
    )
    # combine_xyz.Vector -> vector_math.Vector
    slide_1.links.new(
        slide_1.nodes["Combine XYZ"].outputs[0],
        slide_1.nodes["Vector Math"].inputs[0]
    )
    # group_input.talus -> drop.Value
    slide_1.links.new(
        slide_1.nodes["Group Input"].outputs[4],
        slide_1.nodes["drop"].inputs[0]
    )
    # vector_math.Value -> drop.Value
    slide_1.links.new(
        slide_1.nodes["Vector Math"].outputs[1],
        slide_1.nodes["drop"].inputs[1]
    )
    # other.Float -> math.Value
    slide_1.links.new(
        slide_1.nodes["other"].outputs[0],
        slide_1.nodes["Math"].inputs[0]
    )
    # z.Z -> math.Value
    slide_1.links.new(
        slide_1.nodes["z"].outputs[2],
        slide_1.nodes["Math"].inputs[1]
    )
    # math.Value -> math_001.Value
    slide_1.links.new(
        slide_1.nodes["Math"].outputs[0],
        slide_1.nodes["Math.001"].inputs[0]
    )
    # drop.Value -> math_001.Value
    slide_1.links.new(
        slide_1.nodes["drop"].outputs[0],
        slide_1.nodes["Math.001"].inputs[1]
    )
    # math_001.Value -> math_002.Value
    slide_1.links.new(
        slide_1.nodes["Math.001"].outputs[0],
        slide_1.nodes["Math.002"].inputs[0]
    )
    # z.Z -> math_003.Value
    slide_1.links.new(
        slide_1.nodes["z"].outputs[2],
        slide_1.nodes["Math.003"].inputs[0]
    )
    # other.Float -> math_003.Value
    slide_1.links.new(
        slide_1.nodes["other"].outputs[0],
        slide_1.nodes["Math.003"].inputs[1]
    )
    # math_003.Value -> math_004.Value
    slide_1.links.new(
        slide_1.nodes["Math.003"].outputs[0],
        slide_1.nodes["Math.004"].inputs[0]
    )
    # drop.Value -> math_004.Value
    slide_1.links.new(
        slide_1.nodes["drop"].outputs[0],
        slide_1.nodes["Math.004"].inputs[1]
    )
    # math_004.Value -> math_005.Value
    slide_1.links.new(
        slide_1.nodes["Math.004"].outputs[0],
        slide_1.nodes["Math.005"].inputs[0]
    )
    # math_002.Value -> math_006.Value
    slide_1.links.new(
        slide_1.nodes["Math.002"].outputs[0],
        slide_1.nodes["Math.006"].inputs[0]
    )
    # math_005.Value -> math_006.Value
    slide_1.links.new(
        slide_1.nodes["Math.005"].outputs[0],
        slide_1.nodes["Math.006"].inputs[1]
    )
    # math_006.Value -> group_output.Float
    slide_1.links.new(
        slide_1.nodes["Math.006"].outputs[0],
        slide_1.nodes["Group Output"].inputs[0]
    )

    return slide_1


def erode_1_node_group(node_tree_names: dict[typing.Callable, str]):
    """Initialize erode node group"""
    erode_1 = bpy.data.node_groups.new(type='GeometryNodeTree', name="erode")

    erode_1.color_tag = 'NONE'
    erode_1.description = "Erodes a square Grid: rain, flow through pipes, sediment"
    erode_1.default_group_node_width = 140
    erode_1.show_modifier_manage_panel = True

    # erode_1 interface

    # Socket Geometry
    geometry_socket = erode_1.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    geometry_socket.attribute_domain = 'POINT'
    geometry_socket.default_input = 'VALUE'
    geometry_socket.structure_type = 'AUTO'

    # Socket terrain
    terrain_socket = erode_1.interface.new_socket(name="terrain", in_out='INPUT', socket_type='NodeSocketGeometry')
    terrain_socket.attribute_domain = 'POINT'
    terrain_socket.default_input = 'VALUE'
    terrain_socket.structure_type = 'AUTO'

    # Socket iterations
    iterations_socket = erode_1.interface.new_socket(name="iterations", in_out='INPUT', socket_type='NodeSocketInt')
    iterations_socket.default_value = 50
    iterations_socket.min_value = 0
    iterations_socket.max_value = 2147483647
    iterations_socket.subtype = 'NONE'
    iterations_socket.attribute_domain = 'POINT'
    iterations_socket.default_input = 'VALUE'
    iterations_socket.structure_type = 'AUTO'

    # Socket rain
    rain_socket = erode_1.interface.new_socket(name="rain", in_out='INPUT', socket_type='NodeSocketFloat')
    rain_socket.default_value = 0.009999999776482582
    rain_socket.min_value = 0.0
    rain_socket.max_value = 3.4028234663852886e+38
    rain_socket.subtype = 'NONE'
    rain_socket.attribute_domain = 'POINT'
    rain_socket.default_input = 'VALUE'
    rain_socket.structure_type = 'AUTO'

    # Socket evaporation
    evaporation_socket = erode_1.interface.new_socket(name="evaporation", in_out='INPUT', socket_type='NodeSocketFloat')
    evaporation_socket.default_value = 0.5
    evaporation_socket.min_value = 0.0
    evaporation_socket.max_value = 3.4028234663852886e+38
    evaporation_socket.subtype = 'NONE'
    evaporation_socket.attribute_domain = 'POINT'
    evaporation_socket.default_input = 'VALUE'
    evaporation_socket.structure_type = 'AUTO'

    # Socket capacity
    capacity_socket = erode_1.interface.new_socket(name="capacity", in_out='INPUT', socket_type='NodeSocketFloat')
    capacity_socket.default_value = 10.0
    capacity_socket.min_value = 0.0
    capacity_socket.max_value = 3.4028234663852886e+38
    capacity_socket.subtype = 'NONE'
    capacity_socket.attribute_domain = 'POINT'
    capacity_socket.default_input = 'VALUE'
    capacity_socket.structure_type = 'AUTO'

    # Socket erosion
    erosion_socket = erode_1.interface.new_socket(name="erosion", in_out='INPUT', socket_type='NodeSocketFloat')
    erosion_socket.default_value = 0.019999999552965164
    erosion_socket.min_value = 0.0
    erosion_socket.max_value = 1.0
    erosion_socket.subtype = 'NONE'
    erosion_socket.attribute_domain = 'POINT'
    erosion_socket.default_input = 'VALUE'
    erosion_socket.structure_type = 'AUTO'

    # Socket deposition
    deposition_socket = erode_1.interface.new_socket(name="deposition", in_out='INPUT', socket_type='NodeSocketFloat')
    deposition_socket.default_value = 0.019999999552965164
    deposition_socket.min_value = 0.0
    deposition_socket.max_value = 1.0
    deposition_socket.subtype = 'NONE'
    deposition_socket.attribute_domain = 'POINT'
    deposition_socket.default_input = 'VALUE'
    deposition_socket.structure_type = 'AUTO'

    # Socket courant
    courant_socket = erode_1.interface.new_socket(name="courant", in_out='INPUT', socket_type='NodeSocketFloat')
    courant_socket.default_value = 0.25
    courant_socket.min_value = 0.0
    courant_socket.max_value = 0.6000000238418579
    courant_socket.subtype = 'NONE'
    courant_socket.attribute_domain = 'POINT'
    courant_socket.default_input = 'VALUE'
    courant_socket.structure_type = 'AUTO'

    # Panel Thermal
    thermal_panel = erode_1.interface.new_panel("Thermal")
    # Socket slope
    slope_socket = erode_1.interface.new_socket(name="slope", in_out='INPUT', socket_type='NodeSocketFloat', parent = thermal_panel)
    slope_socket.default_value = 1.0
    slope_socket.min_value = 0.0
    slope_socket.max_value = 3.4028234663852886e+38
    slope_socket.subtype = 'NONE'
    slope_socket.attribute_domain = 'POINT'
    slope_socket.default_input = 'VALUE'
    slope_socket.structure_type = 'AUTO'

    # Socket thermal
    thermal_socket = erode_1.interface.new_socket(name="thermal", in_out='INPUT', socket_type='NodeSocketFloat', parent = thermal_panel)
    thermal_socket.default_value = 0.05000000074505806
    thermal_socket.min_value = 0.0
    thermal_socket.max_value = 0.10000000149011612
    thermal_socket.subtype = 'NONE'
    thermal_socket.attribute_domain = 'POINT'
    thermal_socket.default_input = 'VALUE'
    thermal_socket.structure_type = 'AUTO'


    # Initialize erode_1 nodes

    # Node Flow
    flow = erode_1.nodes.new("NodeFrame")
    flow.label = "Flow"
    flow.name = "Flow"
    flow.use_custom_color = True
    flow.color = (0.0, 0.501960813999176, 0.501960813999176)
    flow.show_options = True
    flow.label_size = 20
    flow.shrink = True

    # Node Water, sediment and velocity
    water__sediment_and_velocity = erode_1.nodes.new("NodeFrame")
    water__sediment_and_velocity.label = "Water, sediment and velocity"
    water__sediment_and_velocity.name = "Water, sediment and velocity"
    water__sediment_and_velocity.use_custom_color = True
    water__sediment_and_velocity.color = (0.22745098173618317, 0.48235294222831726, 0.8352941274642944)
    water__sediment_and_velocity.show_options = True
    water__sediment_and_velocity.label_size = 20
    water__sediment_and_velocity.shrink = True

    # Node Erosion and deposition
    erosion_and_deposition = erode_1.nodes.new("NodeFrame")
    erosion_and_deposition.label = "Erosion and deposition"
    erosion_and_deposition.name = "Erosion and deposition"
    erosion_and_deposition.use_custom_color = True
    erosion_and_deposition.color = (0.8039215803146362, 0.5215686559677124, 0.24705882370471954)
    erosion_and_deposition.show_options = True
    erosion_and_deposition.label_size = 20
    erosion_and_deposition.shrink = True

    # Node Thermal erosion
    thermal_erosion = erode_1.nodes.new("NodeFrame")
    thermal_erosion.label = "Thermal erosion"
    thermal_erosion.name = "Thermal erosion"
    thermal_erosion.use_custom_color = True
    thermal_erosion.color = (0.43921568989753723, 0.501960813999176, 0.5647059082984924)
    thermal_erosion.show_options = True
    thermal_erosion.label_size = 20
    thermal_erosion.shrink = True

    # Node Group Input
    group_input = erode_1.nodes.new("NodeGroupInput")
    group_input.name = "Group Input"
    group_input.show_options = True

    # Node Group Output
    group_output = erode_1.nodes.new("NodeGroupOutput")
    group_output.name = "Group Output"
    group_output.show_options = True
    group_output.is_active_output = True

    # Node Domain Size
    domain_size = erode_1.nodes.new("GeometryNodeAttributeDomainSize")
    domain_size.name = "Domain Size"
    domain_size.show_options = True
    domain_size.component = 'MESH'

    # Node Math
    math = erode_1.nodes.new("ShaderNodeMath")
    math.name = "Math"
    math.show_options = True
    math.operation = 'SQRT'
    math.use_clamp = False

    # Node Math.001
    math_001 = erode_1.nodes.new("ShaderNodeMath")
    math_001.name = "Math.001"
    math_001.show_options = True
    math_001.operation = 'ADD'
    math_001.use_clamp = False
    # Value_001
    math_001.inputs[1].default_value = 0.5

    # Node n
    n = erode_1.nodes.new("ShaderNodeMath")
    n.name = "n"
    n.show_options = True
    n.operation = 'FLOOR'
    n.use_clamp = False

    # Node box
    box = erode_1.nodes.new("GeometryNodeBoundBox")
    box.name = "box"
    box.show_options = True
    # Use Radius
    box.inputs[1].default_value = True

    # Node Separate XYZ
    separate_xyz = erode_1.nodes.new("ShaderNodeSeparateXYZ")
    separate_xyz.name = "Separate XYZ"
    separate_xyz.show_options = True

    # Node Separate XYZ.001
    separate_xyz_001 = erode_1.nodes.new("ShaderNodeSeparateXYZ")
    separate_xyz_001.name = "Separate XYZ.001"
    separate_xyz_001.show_options = True

    # Node Math.002
    math_002 = erode_1.nodes.new("ShaderNodeMath")
    math_002.name = "Math.002"
    math_002.show_options = True
    math_002.operation = 'SUBTRACT'
    math_002.use_clamp = False

    # Node Math.003
    math_003 = erode_1.nodes.new("ShaderNodeMath")
    math_003.name = "Math.003"
    math_003.show_options = True
    math_003.operation = 'SUBTRACT'
    math_003.use_clamp = False
    # Value_001
    math_003.inputs[1].default_value = 1.0

    # Node l
    l = erode_1.nodes.new("ShaderNodeMath")
    l.name = "l"
    l.show_options = True
    l.operation = 'DIVIDE'
    l.use_clamp = False

    # Node Math.004
    math_004 = erode_1.nodes.new("ShaderNodeMath")
    math_004.name = "Math.004"
    math_004.show_options = True
    math_004.operation = 'DIVIDE'
    math_004.use_clamp = False
    # Value_001
    math_004.inputs[1].default_value = 9.8100004196167

    # Node Math.005
    math_005 = erode_1.nodes.new("ShaderNodeMath")
    math_005.name = "Math.005"
    math_005.show_options = True
    math_005.operation = 'SQRT'
    math_005.use_clamp = False

    # Node dt
    dt = erode_1.nodes.new("ShaderNodeMath")
    dt.name = "dt"
    dt.show_options = True
    dt.operation = 'MULTIPLY'
    dt.use_clamp = False

    # Node Repeat Input
    repeat_input = erode_1.nodes.new("GeometryNodeRepeatInput")
    repeat_input.name = "Repeat Input"
    repeat_input.show_options = True
    # Node out
    out = erode_1.nodes.new("GeometryNodeRepeatOutput")
    out.name = "out"
    out.show_options = True
    out.active_index = 0
    out.inspection_index = 0
    out.repeat_items.clear()
    # Create item "ground"
    out.repeat_items.new('GEOMETRY', "ground")

    # Node water
    water = erode_1.nodes.new("GeometryNodeInputNamedAttribute")
    water.name = "water"
    water.show_options = True
    water.data_type = 'FLOAT'
    # Name
    water.inputs[0].default_value = "water"

    # Node sediment
    sediment = erode_1.nodes.new("GeometryNodeInputNamedAttribute")
    sediment.name = "sediment"
    sediment.show_options = True
    sediment.data_type = 'FLOAT'
    # Name
    sediment.inputs[0].default_value = "sediment"

    # Node Named Attribute
    named_attribute = erode_1.nodes.new("GeometryNodeInputNamedAttribute")
    named_attribute.name = "Named Attribute"
    named_attribute.show_options = True
    named_attribute.data_type = 'FLOAT_COLOR'
    # Name
    named_attribute.inputs[0].default_value = "flux"

    # Node a
    a = erode_1.nodes.new("FunctionNodeSeparateColor")
    a.name = "a"
    a.show_options = True
    a.mode = 'RGB'

    # Node Named Attribute.001
    named_attribute_001 = erode_1.nodes.new("GeometryNodeInputNamedAttribute")
    named_attribute_001.name = "Named Attribute.001"
    named_attribute_001.show_options = True
    named_attribute_001.data_type = 'FLOAT_COLOR'
    # Name
    named_attribute_001.inputs[0].default_value = "diagonal flux"

    # Node d
    d = erode_1.nodes.new("FunctionNodeSeparateColor")
    d.name = "d"
    d.show_options = True
    d.mode = 'RGB'

    # Node Math.006
    math_006 = erode_1.nodes.new("ShaderNodeMath")
    math_006.name = "Math.006"
    math_006.show_options = True
    math_006.operation = 'MULTIPLY'
    math_006.use_clamp = False

    # Node Math.007
    math_007 = erode_1.nodes.new("ShaderNodeMath")
    math_007.name = "Math.007"
    math_007.show_options = True
    math_007.operation = 'ADD'
    math_007.use_clamp = False

    # Node wet
    wet = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    wet.name = "wet"
    wet.show_options = True
    wet.data_type = 'FLOAT'
    wet.domain = 'POINT'
    # Selection
    wet.inputs[1].default_value = True
    # Name
    wet.inputs[2].default_value = "water"

    # Node Position
    position = erode_1.nodes.new("GeometryNodeInputPosition")
    position.name = "Position"
    position.show_options = True

    # Node Separate XYZ.002
    separate_xyz_002 = erode_1.nodes.new("ShaderNodeSeparateXYZ")
    separate_xyz_002.name = "Separate XYZ.002"
    separate_xyz_002.show_options = True

    # Node surface
    surface = erode_1.nodes.new("ShaderNodeMath")
    surface.name = "surface"
    surface.show_options = True
    surface.operation = 'ADD'
    surface.use_clamp = False

    # Node Math.008
    math_008 = erode_1.nodes.new("ShaderNodeMath")
    math_008.name = "Math.008"
    math_008.show_options = True
    math_008.operation = 'MULTIPLY'
    math_008.use_clamp = False
    # Value_001
    math_008.inputs[1].default_value = 9.8100004196167

    # Node side
    side = erode_1.nodes.new("ShaderNodeMath")
    side.name = "side"
    side.show_options = True
    side.operation = 'MULTIPLY'
    side.use_clamp = False

    # Node Math.009
    math_009 = erode_1.nodes.new("ShaderNodeMath")
    math_009.name = "Math.009"
    math_009.show_options = True
    math_009.operation = 'SQRT'
    math_009.use_clamp = False
    # Value
    math_009.inputs[0].default_value = 2.0

    # Node diagonal
    diagonal = erode_1.nodes.new("ShaderNodeMath")
    diagonal.name = "diagonal"
    diagonal.show_options = True
    diagonal.operation = 'DIVIDE'
    diagonal.use_clamp = False

    # Node Group
    group = erode_1.nodes.new("GeometryNodeGroup")
    group.name = "Group"
    group.show_options = True
    group.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group.inputs[2].default_value = -1
    # Socket_4
    group.inputs[3].default_value = 0

    # Node Math.010
    math_010 = erode_1.nodes.new("ShaderNodeMath")
    math_010.name = "Math.010"
    math_010.show_options = True
    math_010.operation = 'SUBTRACT'
    math_010.use_clamp = False

    # Node Math.011
    math_011 = erode_1.nodes.new("ShaderNodeMath")
    math_011.name = "Math.011"
    math_011.show_options = True
    math_011.operation = 'MULTIPLY'
    math_011.use_clamp = False

    # Node Math.012
    math_012 = erode_1.nodes.new("ShaderNodeMath")
    math_012.name = "Math.012"
    math_012.show_options = True
    math_012.operation = 'ADD'
    math_012.use_clamp = False

    # Node fl
    fl = erode_1.nodes.new("ShaderNodeMath")
    fl.name = "fl"
    fl.show_options = True
    fl.operation = 'MAXIMUM'
    fl.use_clamp = False
    # Value_001
    fl.inputs[1].default_value = 0.0

    # Node Group.001
    group_001 = erode_1.nodes.new("GeometryNodeGroup")
    group_001.name = "Group.001"
    group_001.show_options = True
    group_001.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_001.inputs[2].default_value = 1
    # Socket_4
    group_001.inputs[3].default_value = 0

    # Node Math.013
    math_013 = erode_1.nodes.new("ShaderNodeMath")
    math_013.name = "Math.013"
    math_013.show_options = True
    math_013.operation = 'SUBTRACT'
    math_013.use_clamp = False

    # Node Math.014
    math_014 = erode_1.nodes.new("ShaderNodeMath")
    math_014.name = "Math.014"
    math_014.show_options = True
    math_014.operation = 'MULTIPLY'
    math_014.use_clamp = False

    # Node Math.015
    math_015 = erode_1.nodes.new("ShaderNodeMath")
    math_015.name = "Math.015"
    math_015.show_options = True
    math_015.operation = 'ADD'
    math_015.use_clamp = False

    # Node fr
    fr = erode_1.nodes.new("ShaderNodeMath")
    fr.name = "fr"
    fr.show_options = True
    fr.operation = 'MAXIMUM'
    fr.use_clamp = False
    # Value_001
    fr.inputs[1].default_value = 0.0

    # Node Group.002
    group_002 = erode_1.nodes.new("GeometryNodeGroup")
    group_002.name = "Group.002"
    group_002.show_options = True
    group_002.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_002.inputs[2].default_value = 0
    # Socket_4
    group_002.inputs[3].default_value = -1

    # Node Math.016
    math_016 = erode_1.nodes.new("ShaderNodeMath")
    math_016.name = "Math.016"
    math_016.show_options = True
    math_016.operation = 'SUBTRACT'
    math_016.use_clamp = False

    # Node Math.017
    math_017 = erode_1.nodes.new("ShaderNodeMath")
    math_017.name = "Math.017"
    math_017.show_options = True
    math_017.operation = 'MULTIPLY'
    math_017.use_clamp = False

    # Node Math.018
    math_018 = erode_1.nodes.new("ShaderNodeMath")
    math_018.name = "Math.018"
    math_018.show_options = True
    math_018.operation = 'ADD'
    math_018.use_clamp = False

    # Node fd
    fd = erode_1.nodes.new("ShaderNodeMath")
    fd.name = "fd"
    fd.show_options = True
    fd.operation = 'MAXIMUM'
    fd.use_clamp = False
    # Value_001
    fd.inputs[1].default_value = 0.0

    # Node Group.003
    group_003 = erode_1.nodes.new("GeometryNodeGroup")
    group_003.name = "Group.003"
    group_003.show_options = True
    group_003.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_003.inputs[2].default_value = 0
    # Socket_4
    group_003.inputs[3].default_value = 1

    # Node Math.019
    math_019 = erode_1.nodes.new("ShaderNodeMath")
    math_019.name = "Math.019"
    math_019.show_options = True
    math_019.operation = 'SUBTRACT'
    math_019.use_clamp = False

    # Node Math.020
    math_020 = erode_1.nodes.new("ShaderNodeMath")
    math_020.name = "Math.020"
    math_020.show_options = True
    math_020.operation = 'MULTIPLY'
    math_020.use_clamp = False

    # Node Math.021
    math_021 = erode_1.nodes.new("ShaderNodeMath")
    math_021.name = "Math.021"
    math_021.show_options = True
    math_021.operation = 'ADD'
    math_021.use_clamp = False

    # Node fu
    fu = erode_1.nodes.new("ShaderNodeMath")
    fu.name = "fu"
    fu.show_options = True
    fu.operation = 'MAXIMUM'
    fu.use_clamp = False
    # Value_001
    fu.inputs[1].default_value = 0.0

    # Node Group.004
    group_004 = erode_1.nodes.new("GeometryNodeGroup")
    group_004.name = "Group.004"
    group_004.show_options = True
    group_004.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_004.inputs[2].default_value = -1
    # Socket_4
    group_004.inputs[3].default_value = -1

    # Node Math.022
    math_022 = erode_1.nodes.new("ShaderNodeMath")
    math_022.name = "Math.022"
    math_022.show_options = True
    math_022.operation = 'SUBTRACT'
    math_022.use_clamp = False

    # Node Math.023
    math_023 = erode_1.nodes.new("ShaderNodeMath")
    math_023.name = "Math.023"
    math_023.show_options = True
    math_023.operation = 'MULTIPLY'
    math_023.use_clamp = False

    # Node Math.024
    math_024 = erode_1.nodes.new("ShaderNodeMath")
    math_024.name = "Math.024"
    math_024.show_options = True
    math_024.operation = 'ADD'
    math_024.use_clamp = False

    # Node fdl
    fdl = erode_1.nodes.new("ShaderNodeMath")
    fdl.name = "fdl"
    fdl.show_options = True
    fdl.operation = 'MAXIMUM'
    fdl.use_clamp = False
    # Value_001
    fdl.inputs[1].default_value = 0.0

    # Node Group.005
    group_005 = erode_1.nodes.new("GeometryNodeGroup")
    group_005.name = "Group.005"
    group_005.show_options = True
    group_005.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_005.inputs[2].default_value = 1
    # Socket_4
    group_005.inputs[3].default_value = 1

    # Node Math.025
    math_025 = erode_1.nodes.new("ShaderNodeMath")
    math_025.name = "Math.025"
    math_025.show_options = True
    math_025.operation = 'SUBTRACT'
    math_025.use_clamp = False

    # Node Math.026
    math_026 = erode_1.nodes.new("ShaderNodeMath")
    math_026.name = "Math.026"
    math_026.show_options = True
    math_026.operation = 'MULTIPLY'
    math_026.use_clamp = False

    # Node Math.027
    math_027 = erode_1.nodes.new("ShaderNodeMath")
    math_027.name = "Math.027"
    math_027.show_options = True
    math_027.operation = 'ADD'
    math_027.use_clamp = False

    # Node fur
    fur = erode_1.nodes.new("ShaderNodeMath")
    fur.name = "fur"
    fur.show_options = True
    fur.operation = 'MAXIMUM'
    fur.use_clamp = False
    # Value_001
    fur.inputs[1].default_value = 0.0

    # Node Group.006
    group_006 = erode_1.nodes.new("GeometryNodeGroup")
    group_006.name = "Group.006"
    group_006.show_options = True
    group_006.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_006.inputs[2].default_value = 1
    # Socket_4
    group_006.inputs[3].default_value = -1

    # Node Math.028
    math_028 = erode_1.nodes.new("ShaderNodeMath")
    math_028.name = "Math.028"
    math_028.show_options = True
    math_028.operation = 'SUBTRACT'
    math_028.use_clamp = False

    # Node Math.029
    math_029 = erode_1.nodes.new("ShaderNodeMath")
    math_029.name = "Math.029"
    math_029.show_options = True
    math_029.operation = 'MULTIPLY'
    math_029.use_clamp = False

    # Node Math.030
    math_030 = erode_1.nodes.new("ShaderNodeMath")
    math_030.name = "Math.030"
    math_030.show_options = True
    math_030.operation = 'ADD'
    math_030.use_clamp = False

    # Node fdr
    fdr = erode_1.nodes.new("ShaderNodeMath")
    fdr.name = "fdr"
    fdr.show_options = True
    fdr.operation = 'MAXIMUM'
    fdr.use_clamp = False
    # Value_001
    fdr.inputs[1].default_value = 0.0

    # Node Group.007
    group_007 = erode_1.nodes.new("GeometryNodeGroup")
    group_007.name = "Group.007"
    group_007.show_options = True
    group_007.node_tree = bpy.data.node_groups[node_tree_names[neighbour_1_node_group]]
    # Socket_3
    group_007.inputs[2].default_value = -1
    # Socket_4
    group_007.inputs[3].default_value = 1

    # Node Math.031
    math_031 = erode_1.nodes.new("ShaderNodeMath")
    math_031.name = "Math.031"
    math_031.show_options = True
    math_031.operation = 'SUBTRACT'
    math_031.use_clamp = False

    # Node Math.032
    math_032 = erode_1.nodes.new("ShaderNodeMath")
    math_032.name = "Math.032"
    math_032.show_options = True
    math_032.operation = 'MULTIPLY'
    math_032.use_clamp = False

    # Node Math.033
    math_033 = erode_1.nodes.new("ShaderNodeMath")
    math_033.name = "Math.033"
    math_033.show_options = True
    math_033.operation = 'ADD'
    math_033.use_clamp = False

    # Node ful
    ful = erode_1.nodes.new("ShaderNodeMath")
    ful.name = "ful"
    ful.show_options = True
    ful.operation = 'MAXIMUM'
    ful.use_clamp = False
    # Value_001
    ful.inputs[1].default_value = 0.0

    # Node Math.034
    math_034 = erode_1.nodes.new("ShaderNodeMath")
    math_034.name = "Math.034"
    math_034.show_options = True
    math_034.operation = 'MULTIPLY'
    math_034.use_clamp = False

    # Node Math.035
    math_035 = erode_1.nodes.new("ShaderNodeMath")
    math_035.name = "Math.035"
    math_035.show_options = True
    math_035.operation = 'MULTIPLY'
    math_035.use_clamp = False

    # Node Math.036
    math_036 = erode_1.nodes.new("ShaderNodeMath")
    math_036.name = "Math.036"
    math_036.show_options = True
    math_036.operation = 'ADD'
    math_036.use_clamp = False

    # Node Math.037
    math_037 = erode_1.nodes.new("ShaderNodeMath")
    math_037.name = "Math.037"
    math_037.show_options = True
    math_037.operation = 'ADD'
    math_037.use_clamp = False

    # Node Math.038
    math_038 = erode_1.nodes.new("ShaderNodeMath")
    math_038.name = "Math.038"
    math_038.show_options = True
    math_038.operation = 'ADD'
    math_038.use_clamp = False

    # Node Math.039
    math_039 = erode_1.nodes.new("ShaderNodeMath")
    math_039.name = "Math.039"
    math_039.show_options = True
    math_039.operation = 'ADD'
    math_039.use_clamp = False

    # Node Math.040
    math_040 = erode_1.nodes.new("ShaderNodeMath")
    math_040.name = "Math.040"
    math_040.show_options = True
    math_040.operation = 'ADD'
    math_040.use_clamp = False

    # Node Math.041
    math_041 = erode_1.nodes.new("ShaderNodeMath")
    math_041.name = "Math.041"
    math_041.show_options = True
    math_041.operation = 'ADD'
    math_041.use_clamp = False

    # Node Math.042
    math_042 = erode_1.nodes.new("ShaderNodeMath")
    math_042.name = "Math.042"
    math_042.show_options = True
    math_042.operation = 'ADD'
    math_042.use_clamp = False

    # Node Math.043
    math_043 = erode_1.nodes.new("ShaderNodeMath")
    math_043.name = "Math.043"
    math_043.show_options = True
    math_043.operation = 'MULTIPLY'
    math_043.use_clamp = False

    # Node Math.044
    math_044 = erode_1.nodes.new("ShaderNodeMath")
    math_044.name = "Math.044"
    math_044.show_options = True
    math_044.operation = 'ADD'
    math_044.use_clamp = False
    # Value_001
    math_044.inputs[1].default_value = 9.999999974752427e-07

    # Node Math.045
    math_045 = erode_1.nodes.new("ShaderNodeMath")
    math_045.name = "Math.045"
    math_045.show_options = True
    math_045.operation = 'DIVIDE'
    math_045.use_clamp = False

    # Node k
    k = erode_1.nodes.new("ShaderNodeMath")
    k.name = "k"
    k.show_options = True
    k.operation = 'MINIMUM'
    k.use_clamp = False
    # Value_001
    k.inputs[1].default_value = 1.0

    # Node Math.046
    math_046 = erode_1.nodes.new("ShaderNodeMath")
    math_046.name = "Math.046"
    math_046.show_options = True
    math_046.operation = 'MULTIPLY'
    math_046.use_clamp = False

    # Node Math.047
    math_047 = erode_1.nodes.new("ShaderNodeMath")
    math_047.name = "Math.047"
    math_047.show_options = True
    math_047.operation = 'MULTIPLY'
    math_047.use_clamp = False

    # Node Math.048
    math_048 = erode_1.nodes.new("ShaderNodeMath")
    math_048.name = "Math.048"
    math_048.show_options = True
    math_048.operation = 'MULTIPLY'
    math_048.use_clamp = False

    # Node Math.049
    math_049 = erode_1.nodes.new("ShaderNodeMath")
    math_049.name = "Math.049"
    math_049.show_options = True
    math_049.operation = 'MULTIPLY'
    math_049.use_clamp = False

    # Node Combine Color
    combine_color = erode_1.nodes.new("FunctionNodeCombineColor")
    combine_color.name = "Combine Color"
    combine_color.show_options = True
    combine_color.mode = 'RGB'

    # Node Math.050
    math_050 = erode_1.nodes.new("ShaderNodeMath")
    math_050.name = "Math.050"
    math_050.show_options = True
    math_050.operation = 'MULTIPLY'
    math_050.use_clamp = False

    # Node Math.051
    math_051 = erode_1.nodes.new("ShaderNodeMath")
    math_051.name = "Math.051"
    math_051.show_options = True
    math_051.operation = 'MULTIPLY'
    math_051.use_clamp = False

    # Node Math.052
    math_052 = erode_1.nodes.new("ShaderNodeMath")
    math_052.name = "Math.052"
    math_052.show_options = True
    math_052.operation = 'MULTIPLY'
    math_052.use_clamp = False

    # Node Math.053
    math_053 = erode_1.nodes.new("ShaderNodeMath")
    math_053.name = "Math.053"
    math_053.show_options = True
    math_053.operation = 'MULTIPLY'
    math_053.use_clamp = False

    # Node Combine Color.001
    combine_color_001 = erode_1.nodes.new("FunctionNodeCombineColor")
    combine_color_001.name = "Combine Color.001"
    combine_color_001.show_options = True
    combine_color_001.mode = 'RGB'

    # Node c
    c = erode_1.nodes.new("GeometryNodeCaptureAttribute")
    c.name = "c"
    c.show_options = True
    c.active_index = 1
    c.capture_items.clear()
    c.capture_items.new('FLOAT', "sides")
    c.capture_items["sides"].data_type = 'FLOAT_COLOR'
    c.capture_items.new('FLOAT', "diagonals")
    c.capture_items["diagonals"].data_type = 'FLOAT_COLOR'
    c.domain = 'POINT'
    # Selection
    c.inputs[1].default_value = True

    # Node Store Named Attribute
    store_named_attribute = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    store_named_attribute.name = "Store Named Attribute"
    store_named_attribute.show_options = True
    store_named_attribute.data_type = 'FLOAT_COLOR'
    store_named_attribute.domain = 'POINT'
    # Selection
    store_named_attribute.inputs[1].default_value = True
    # Name
    store_named_attribute.inputs[2].default_value = "flux"

    # Node flowing
    flowing = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    flowing.name = "flowing"
    flowing.show_options = True
    flowing.data_type = 'FLOAT_COLOR'
    flowing.domain = 'POINT'
    # Selection
    flowing.inputs[1].default_value = True
    # Name
    flowing.inputs[2].default_value = "diagonal flux"

    # Node flow
    flow_1 = erode_1.nodes.new("GeometryNodeGroup")
    flow_1.name = "flow"
    flow_1.show_options = True
    flow_1.node_tree = bpy.data.node_groups[node_tree_names[pipes_1_node_group]]
    # Socket_6
    flow_1.inputs[2].default_value = 1.0

    # Node Math.054
    math_054 = erode_1.nodes.new("ShaderNodeMath")
    math_054.name = "Math.054"
    math_054.show_options = True
    math_054.operation = 'SUBTRACT'
    math_054.use_clamp = False

    # Node Math.055
    math_055 = erode_1.nodes.new("ShaderNodeMath")
    math_055.name = "Math.055"
    math_055.show_options = True
    math_055.operation = 'MULTIPLY'
    math_055.use_clamp = False

    # Node Math.056
    math_056 = erode_1.nodes.new("ShaderNodeMath")
    math_056.name = "Math.056"
    math_056.show_options = True
    math_056.operation = 'MULTIPLY'
    math_056.use_clamp = False

    # Node Math.057
    math_057 = erode_1.nodes.new("ShaderNodeMath")
    math_057.name = "Math.057"
    math_057.show_options = True
    math_057.operation = 'DIVIDE'
    math_057.use_clamp = False

    # Node Math.058
    math_058 = erode_1.nodes.new("ShaderNodeMath")
    math_058.name = "Math.058"
    math_058.show_options = True
    math_058.operation = 'ADD'
    math_058.use_clamp = False

    # Node depth
    depth = erode_1.nodes.new("ShaderNodeMath")
    depth.name = "depth"
    depth.show_options = True
    depth.operation = 'MAXIMUM'
    depth.use_clamp = False
    # Value_001
    depth.inputs[1].default_value = 0.0

    # Node Math.059
    math_059 = erode_1.nodes.new("ShaderNodeMath")
    math_059.name = "Math.059"
    math_059.show_options = True
    math_059.operation = 'MULTIPLY'
    math_059.use_clamp = False

    # Node Math.060
    math_060 = erode_1.nodes.new("ShaderNodeMath")
    math_060.name = "Math.060"
    math_060.show_options = True
    math_060.operation = 'MULTIPLY'
    math_060.use_clamp = False

    # Node Math.061
    math_061 = erode_1.nodes.new("ShaderNodeMath")
    math_061.name = "Math.061"
    math_061.show_options = True
    math_061.operation = 'MULTIPLY'
    math_061.use_clamp = False

    # Node Math.062
    math_062 = erode_1.nodes.new("ShaderNodeMath")
    math_062.name = "Math.062"
    math_062.show_options = True
    math_062.operation = 'MAXIMUM'
    math_062.use_clamp = False
    # Value_001
    math_062.inputs[1].default_value = 9.999999717180685e-10

    # Node Math.063
    math_063 = erode_1.nodes.new("ShaderNodeMath")
    math_063.name = "Math.063"
    math_063.show_options = True
    math_063.operation = 'DIVIDE'
    math_063.use_clamp = False

    # Node carried
    carried = erode_1.nodes.new("GeometryNodeGroup")
    carried.name = "carried"
    carried.show_options = True
    carried.node_tree = bpy.data.node_groups[node_tree_names[pipes_1_node_group]]

    # Node Math.064
    math_064 = erode_1.nodes.new("ShaderNodeMath")
    math_064.name = "Math.064"
    math_064.show_options = True
    math_064.operation = 'ADD'
    math_064.use_clamp = False

    # Node Math.065
    math_065 = erode_1.nodes.new("ShaderNodeMath")
    math_065.name = "Math.065"
    math_065.show_options = True
    math_065.operation = 'MULTIPLY'
    math_065.use_clamp = False
    # Value_001
    math_065.inputs[1].default_value = 0.5

    # Node mean
    mean = erode_1.nodes.new("ShaderNodeMath")
    mean.name = "mean"
    mean.show_options = True
    mean.operation = 'MAXIMUM'
    mean.use_clamp = False
    # Value_001
    mean.inputs[1].default_value = 0.0010000000474974513

    # Node Math.066
    math_066 = erode_1.nodes.new("ShaderNodeMath")
    math_066.name = "Math.066"
    math_066.show_options = True
    math_066.operation = 'ADD'
    math_066.use_clamp = False

    # Node Math.067
    math_067 = erode_1.nodes.new("ShaderNodeMath")
    math_067.name = "Math.067"
    math_067.show_options = True
    math_067.operation = 'SUBTRACT'
    math_067.use_clamp = False

    # Node Store Named Attribute.001
    store_named_attribute_001 = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    store_named_attribute_001.name = "Store Named Attribute.001"
    store_named_attribute_001.show_options = True
    store_named_attribute_001.data_type = 'FLOAT'
    store_named_attribute_001.domain = 'POINT'
    # Selection
    store_named_attribute_001.inputs[1].default_value = True
    # Name
    store_named_attribute_001.inputs[2].default_value = "sediment"

    # Node Combine XYZ
    combine_xyz = erode_1.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz.name = "Combine XYZ"
    combine_xyz.show_options = True
    # Z
    combine_xyz.inputs[2].default_value = 0.0

    # Node Vector Math
    vector_math = erode_1.nodes.new("ShaderNodeVectorMath")
    vector_math.name = "Vector Math"
    vector_math.show_options = True
    vector_math.operation = 'LENGTH'

    # Node Math.068
    math_068 = erode_1.nodes.new("ShaderNodeMath")
    math_068.name = "Math.068"
    math_068.show_options = True
    math_068.operation = 'MULTIPLY'
    math_068.use_clamp = False
    # Value_001
    math_068.inputs[1].default_value = 0.5

    # Node Math.069
    math_069 = erode_1.nodes.new("ShaderNodeMath")
    math_069.name = "Math.069"
    math_069.show_options = True
    math_069.operation = 'MULTIPLY'
    math_069.use_clamp = False

    # Node Math.070
    math_070 = erode_1.nodes.new("ShaderNodeMath")
    math_070.name = "Math.070"
    math_070.show_options = True
    math_070.operation = 'DIVIDE'
    math_070.use_clamp = False

    # Node Store Named Attribute.002
    store_named_attribute_002 = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    store_named_attribute_002.name = "Store Named Attribute.002"
    store_named_attribute_002.show_options = True
    store_named_attribute_002.data_type = 'FLOAT'
    store_named_attribute_002.domain = 'POINT'
    # Selection
    store_named_attribute_002.inputs[1].default_value = True
    # Name
    store_named_attribute_002.inputs[2].default_value = "speed"

    # Node moving
    moving = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    moving.name = "moving"
    moving.show_options = True
    moving.data_type = 'FLOAT'
    moving.domain = 'POINT'
    # Selection
    moving.inputs[1].default_value = True
    # Name
    moving.inputs[2].default_value = "water"

    # Node Normal
    normal = erode_1.nodes.new("GeometryNodeInputNormal")
    normal.name = "Normal"
    normal.show_options = True
    normal.legacy_corner_normals = False

    # Node Separate XYZ.003
    separate_xyz_003 = erode_1.nodes.new("ShaderNodeSeparateXYZ")
    separate_xyz_003.name = "Separate XYZ.003"
    separate_xyz_003.show_options = True

    # Node Normal.001
    normal_001 = erode_1.nodes.new("GeometryNodeInputNormal")
    normal_001.name = "Normal.001"
    normal_001.show_options = True
    normal_001.legacy_corner_normals = False

    # Node Separate XYZ.004
    separate_xyz_004 = erode_1.nodes.new("ShaderNodeSeparateXYZ")
    separate_xyz_004.name = "Separate XYZ.004"
    separate_xyz_004.show_options = True

    # Node Math.071
    math_071 = erode_1.nodes.new("ShaderNodeMath")
    math_071.name = "Math.071"
    math_071.show_options = True
    math_071.operation = 'MULTIPLY'
    math_071.use_clamp = False

    # Node Math.072
    math_072 = erode_1.nodes.new("ShaderNodeMath")
    math_072.name = "Math.072"
    math_072.show_options = True
    math_072.operation = 'SUBTRACT'
    math_072.use_clamp = False
    # Value
    math_072.inputs[0].default_value = 1.0

    # Node Math.073
    math_073 = erode_1.nodes.new("ShaderNodeMath")
    math_073.name = "Math.073"
    math_073.show_options = True
    math_073.operation = 'SQRT'
    math_073.use_clamp = False

    # Node tilt
    tilt = erode_1.nodes.new("ShaderNodeMath")
    tilt.name = "tilt"
    tilt.show_options = True
    tilt.operation = 'MAXIMUM'
    tilt.use_clamp = False
    # Value_001
    tilt.inputs[1].default_value = 0.05000000074505806

    # Node Math.074
    math_074 = erode_1.nodes.new("ShaderNodeMath")
    math_074.name = "Math.074"
    math_074.show_options = True
    math_074.operation = 'MULTIPLY'
    math_074.use_clamp = False

    # Node Named Attribute.002
    named_attribute_002 = erode_1.nodes.new("GeometryNodeInputNamedAttribute")
    named_attribute_002.name = "Named Attribute.002"
    named_attribute_002.show_options = True
    named_attribute_002.data_type = 'FLOAT'
    # Name
    named_attribute_002.inputs[0].default_value = "speed"

    # Node Math.075
    math_075 = erode_1.nodes.new("ShaderNodeMath")
    math_075.name = "Math.075"
    math_075.show_options = True
    math_075.operation = 'MULTIPLY'
    math_075.use_clamp = False

    # Node carry
    carry = erode_1.nodes.new("ShaderNodeMath")
    carry.name = "carry"
    carry.show_options = True
    carry.operation = 'MULTIPLY'
    carry.use_clamp = False

    # Node Compare
    compare = erode_1.nodes.new("FunctionNodeCompare")
    compare.name = "Compare"
    compare.show_options = True
    compare.data_type = 'FLOAT'
    compare.mode = 'ELEMENT'
    compare.operation = 'GREATER_THAN'

    # Node Switch
    switch = erode_1.nodes.new("GeometryNodeSwitch")
    switch.name = "Switch"
    switch.show_options = True
    switch.input_type = 'FLOAT'

    # Node Math.076
    math_076 = erode_1.nodes.new("ShaderNodeMath")
    math_076.name = "Math.076"
    math_076.show_options = True
    math_076.operation = 'SUBTRACT'
    math_076.use_clamp = False

    # Node taken
    taken = erode_1.nodes.new("ShaderNodeMath")
    taken.name = "taken"
    taken.show_options = True
    taken.operation = 'MULTIPLY'
    taken.use_clamp = False

    # Node e
    e = erode_1.nodes.new("GeometryNodeCaptureAttribute")
    e.name = "e"
    e.show_options = True
    e.active_index = 0
    e.capture_items.clear()
    e.capture_items.new('FLOAT', "taken")
    e.capture_items["taken"].data_type = 'FLOAT'
    e.domain = 'POINT'
    # Selection
    e.inputs[1].default_value = True

    # Node Math.077
    math_077 = erode_1.nodes.new("ShaderNodeMath")
    math_077.name = "Math.077"
    math_077.show_options = True
    math_077.operation = 'MULTIPLY'
    math_077.use_clamp = False
    # Value_001
    math_077.inputs[1].default_value = -1.0

    # Node Combine XYZ.001
    combine_xyz_001 = erode_1.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz_001.name = "Combine XYZ.001"
    combine_xyz_001.show_options = True
    # X
    combine_xyz_001.inputs[0].default_value = 0.0
    # Y
    combine_xyz_001.inputs[1].default_value = 0.0

    # Node Set Position
    set_position = erode_1.nodes.new("GeometryNodeSetPosition")
    set_position.name = "Set Position"
    set_position.show_options = True
    # Selection
    set_position.inputs[1].default_value = True
    # Position
    set_position.inputs[2].default_value = (0.0, 0.0, 0.0)

    # Node Math.078
    math_078 = erode_1.nodes.new("ShaderNodeMath")
    math_078.name = "Math.078"
    math_078.show_options = True
    math_078.operation = 'ADD'
    math_078.use_clamp = False

    # Node Store Named Attribute.003
    store_named_attribute_003 = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    store_named_attribute_003.name = "Store Named Attribute.003"
    store_named_attribute_003.show_options = True
    store_named_attribute_003.data_type = 'FLOAT'
    store_named_attribute_003.domain = 'POINT'
    # Selection
    store_named_attribute_003.inputs[1].default_value = True
    # Name
    store_named_attribute_003.inputs[2].default_value = "sediment"

    # Node Math.079
    math_079 = erode_1.nodes.new("ShaderNodeMath")
    math_079.name = "Math.079"
    math_079.show_options = True
    math_079.operation = 'MULTIPLY'
    math_079.use_clamp = False

    # Node Math.080
    math_080 = erode_1.nodes.new("ShaderNodeMath")
    math_080.name = "Math.080"
    math_080.show_options = True
    math_080.operation = 'SUBTRACT'
    math_080.use_clamp = False
    # Value
    math_080.inputs[0].default_value = 1.0

    # Node Math.081
    math_081 = erode_1.nodes.new("ShaderNodeMath")
    math_081.name = "Math.081"
    math_081.show_options = True
    math_081.operation = 'MULTIPLY'
    math_081.use_clamp = False

    # Node settled
    settled = erode_1.nodes.new("GeometryNodeStoreNamedAttribute")
    settled.name = "settled"
    settled.show_options = True
    settled.data_type = 'FLOAT'
    settled.domain = 'POINT'
    # Selection
    settled.inputs[1].default_value = True
    # Name
    settled.inputs[2].default_value = "water"

    # Node t
    t = erode_1.nodes.new("ShaderNodeMath")
    t.name = "t"
    t.show_options = True
    t.operation = 'MULTIPLY'
    t.use_clamp = False

    # Node Group.008
    group_008 = erode_1.nodes.new("GeometryNodeGroup")
    group_008.name = "Group.008"
    group_008.show_options = True
    group_008.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_008.inputs[1].default_value = -1
    # Socket_3
    group_008.inputs[2].default_value = 0

    # Node Group.009
    group_009 = erode_1.nodes.new("GeometryNodeGroup")
    group_009.name = "Group.009"
    group_009.show_options = True
    group_009.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_009.inputs[1].default_value = 1
    # Socket_3
    group_009.inputs[2].default_value = 0

    # Node Math.082
    math_082 = erode_1.nodes.new("ShaderNodeMath")
    math_082.name = "Math.082"
    math_082.show_options = True
    math_082.operation = 'ADD'
    math_082.use_clamp = False

    # Node Group.010
    group_010 = erode_1.nodes.new("GeometryNodeGroup")
    group_010.name = "Group.010"
    group_010.show_options = True
    group_010.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_010.inputs[1].default_value = 0
    # Socket_3
    group_010.inputs[2].default_value = -1

    # Node Math.083
    math_083 = erode_1.nodes.new("ShaderNodeMath")
    math_083.name = "Math.083"
    math_083.show_options = True
    math_083.operation = 'ADD'
    math_083.use_clamp = False

    # Node Group.011
    group_011 = erode_1.nodes.new("GeometryNodeGroup")
    group_011.name = "Group.011"
    group_011.show_options = True
    group_011.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_011.inputs[1].default_value = 0
    # Socket_3
    group_011.inputs[2].default_value = 1

    # Node Math.084
    math_084 = erode_1.nodes.new("ShaderNodeMath")
    math_084.name = "Math.084"
    math_084.show_options = True
    math_084.operation = 'ADD'
    math_084.use_clamp = False

    # Node Group.012
    group_012 = erode_1.nodes.new("GeometryNodeGroup")
    group_012.name = "Group.012"
    group_012.show_options = True
    group_012.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_012.inputs[1].default_value = -1
    # Socket_3
    group_012.inputs[2].default_value = -1

    # Node Math.085
    math_085 = erode_1.nodes.new("ShaderNodeMath")
    math_085.name = "Math.085"
    math_085.show_options = True
    math_085.operation = 'ADD'
    math_085.use_clamp = False

    # Node Group.013
    group_013 = erode_1.nodes.new("GeometryNodeGroup")
    group_013.name = "Group.013"
    group_013.show_options = True
    group_013.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_013.inputs[1].default_value = 1
    # Socket_3
    group_013.inputs[2].default_value = 1

    # Node Math.086
    math_086 = erode_1.nodes.new("ShaderNodeMath")
    math_086.name = "Math.086"
    math_086.show_options = True
    math_086.operation = 'ADD'
    math_086.use_clamp = False

    # Node Group.014
    group_014 = erode_1.nodes.new("GeometryNodeGroup")
    group_014.name = "Group.014"
    group_014.show_options = True
    group_014.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_014.inputs[1].default_value = 1
    # Socket_3
    group_014.inputs[2].default_value = -1

    # Node Math.087
    math_087 = erode_1.nodes.new("ShaderNodeMath")
    math_087.name = "Math.087"
    math_087.show_options = True
    math_087.operation = 'ADD'
    math_087.use_clamp = False

    # Node Group.015
    group_015 = erode_1.nodes.new("GeometryNodeGroup")
    group_015.name = "Group.015"
    group_015.show_options = True
    group_015.node_tree = bpy.data.node_groups[node_tree_names[slide_1_node_group]]
    # Socket_2
    group_015.inputs[1].default_value = -1
    # Socket_3
    group_015.inputs[2].default_value = 1

    # Node fall
    fall = erode_1.nodes.new("ShaderNodeMath")
    fall.name = "fall"
    fall.show_options = True
    fall.operation = 'ADD'
    fall.use_clamp = False

    # Node Math.088
    math_088 = erode_1.nodes.new("ShaderNodeMath")
    math_088.name = "Math.088"
    math_088.show_options = True
    math_088.operation = 'MULTIPLY'
    math_088.use_clamp = False

    # Node Combine XYZ.002
    combine_xyz_002 = erode_1.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz_002.name = "Combine XYZ.002"
    combine_xyz_002.show_options = True
    # X
    combine_xyz_002.inputs[0].default_value = 0.0
    # Y
    combine_xyz_002.inputs[1].default_value = 0.0

    # Node slid
    slid = erode_1.nodes.new("GeometryNodeSetPosition")
    slid.name = "slid"
    slid.show_options = True
    # Selection
    slid.inputs[1].default_value = True
    # Position
    slid.inputs[2].default_value = (0.0, 0.0, 0.0)

    # Process zone input Repeat Input
    repeat_input.pair_with_output(out)



    # Set parents
    erode_1.nodes["Position"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Separate XYZ.002"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["surface"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.008"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["side"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.009"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["diagonal"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.010"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.011"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.012"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fl"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.001"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.013"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.014"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.015"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fr"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.002"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.016"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.017"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.018"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fd"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.003"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.019"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.020"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.021"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fu"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.004"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.022"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.023"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.024"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fdl"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.005"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.025"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.026"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.027"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fur"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.006"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.028"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.029"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.030"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["fdr"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Group.007"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.031"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.032"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.033"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["ful"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.034"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.035"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.036"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.037"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.038"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.039"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.040"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.041"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.042"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.043"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.044"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.045"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["k"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.046"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.047"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.048"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.049"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Combine Color"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.050"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.051"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.052"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Math.053"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Combine Color.001"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["c"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["Store Named Attribute"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["flowing"].parent = erode_1.nodes["Flow"]
    erode_1.nodes["flow"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.054"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.055"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.056"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.057"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.058"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["depth"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.059"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.060"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.061"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.062"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.063"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["carried"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.064"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.065"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["mean"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.066"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.067"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Store Named Attribute.001"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Combine XYZ"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Vector Math"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.068"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.069"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Math.070"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Store Named Attribute.002"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["moving"].parent = erode_1.nodes["Water, sediment and velocity"]
    erode_1.nodes["Normal"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Separate XYZ.003"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Normal.001"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Separate XYZ.004"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.071"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.072"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.073"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["tilt"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.074"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Named Attribute.002"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.075"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["carry"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Compare"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Switch"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.076"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["taken"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["e"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.077"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Combine XYZ.001"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Set Position"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.078"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Store Named Attribute.003"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.079"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.080"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["Math.081"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["settled"].parent = erode_1.nodes["Erosion and deposition"]
    erode_1.nodes["t"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.008"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.009"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.082"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.010"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.083"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.011"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.084"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.012"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.085"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.013"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.086"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.014"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.087"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Group.015"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["fall"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Math.088"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["Combine XYZ.002"].parent = erode_1.nodes["Thermal erosion"]
    erode_1.nodes["slid"].parent = erode_1.nodes["Thermal erosion"]

    # Set locations
    erode_1.nodes["Flow"].location = (0.0, 0.0)
    erode_1.nodes["Water, sediment and velocity"].location = (0.0, 0.0)
    erode_1.nodes["Erosion and deposition"].location = (0.0, 0.0)
    erode_1.nodes["Thermal erosion"].location = (0.0, 0.0)
    erode_1.nodes["Group Input"].location = (-3236.158935546875, -3520.52001953125)
    erode_1.nodes["Group Output"].location = (14069.8408203125, -3076.52001953125)
    erode_1.nodes["Domain Size"].location = (-2946.158935546875, -1551.415771484375)
    erode_1.nodes["Math"].location = (-2756.158935546875, -1518.415771484375)
    erode_1.nodes["Math.001"].location = (-2566.158935546875, -1485.415771484375)
    erode_1.nodes["n"].location = (-2363.658935546875, -1452.415771484375)
    erode_1.nodes["box"].location = (-2566.158935546875, -1127.415771484375)
    erode_1.nodes["Separate XYZ"].location = (-2363.658935546875, -1094.415771484375)
    erode_1.nodes["Separate XYZ.001"].location = (-2363.658935546875, -1273.415771484375)
    erode_1.nodes["Math.002"].location = (-2148.658935546875, -1061.415771484375)
    erode_1.nodes["Math.003"].location = (-2148.658935546875, -1419.415771484375)
    erode_1.nodes["l"].location = (-1946.1588134765625, -1028.415771484375)
    erode_1.nodes["Math.004"].location = (-1743.6588134765625, -995.4158325195312)
    erode_1.nodes["Math.005"].location = (-1553.6588134765625, -962.4158325195312)
    erode_1.nodes["dt"].location = (-1351.1588134765625, -907.4158325195312)
    erode_1.nodes["Repeat Input"].location = (-2946.158935546875, -699.4158325195312)
    erode_1.nodes["out"].location = (13879.8408203125, -3087.52001953125)
    erode_1.nodes["water"].location = (-1136.1588134765625, -2569.353271484375)
    erode_1.nodes["sediment"].location = (2165.841064453125, -3224.77001953125)
    erode_1.nodes["Named Attribute"].location = (-921.1588134765625, -586.4158325195312)
    erode_1.nodes["a"].location = (-721.1588134765625, -487.4158020019531)
    erode_1.nodes["Named Attribute.001"].location = (-921.1588134765625, -3231.64501953125)
    erode_1.nodes["d"].location = (-721.1588134765625, -3132.64501953125)
    erode_1.nodes["Math.006"].location = (-1136.1588134765625, -852.4158325195312)
    erode_1.nodes["Math.007"].location = (-921.1588134765625, -797.4158325195312)
    erode_1.nodes["wet"].location = (-731.1588134765625, -688.4158325195312)
    erode_1.nodes["Position"].location = (-389.1588134765625, -2047.77001953125)
    erode_1.nodes["Separate XYZ.002"].location = (-199.15882873535156, -1970.77001953125)
    erode_1.nodes["surface"].location = (-9.15882396697998, -1981.77001953125)
    erode_1.nodes["Math.008"].location = (280.8411865234375, -847.2699584960938)
    erode_1.nodes["side"].location = (570.8411865234375, -814.2699584960938)
    erode_1.nodes["Math.009"].location = (1025.8411865234375, -2244.77001953125)
    erode_1.nodes["diagonal"].location = (1215.8411865234375, -2238.27001953125)
    erode_1.nodes["Group"].location = (280.8411865234375, -472.2699890136719)
    erode_1.nodes["Math.010"].location = (570.8411865234375, -417.2699890136719)
    erode_1.nodes["Math.011"].location = (835.8411865234375, -362.2699890136719)
    erode_1.nodes["Math.012"].location = (1025.8411865234375, -307.2699890136719)
    erode_1.nodes["fl"].location = (1215.8411865234375, -274.2699890136719)
    erode_1.nodes["Group.001"].location = (280.8411865234375, -1027.27001953125)
    erode_1.nodes["Math.013"].location = (570.8411865234375, -972.2699584960938)
    erode_1.nodes["Math.014"].location = (835.8411865234375, -724.2699584960938)
    erode_1.nodes["Math.015"].location = (1025.8411865234375, -669.2699584960938)
    erode_1.nodes["fr"].location = (1215.8411865234375, -636.2699584960938)
    erode_1.nodes["Group.002"].location = (280.8411865234375, -1277.27001953125)
    erode_1.nodes["Math.016"].location = (570.8411865234375, -1434.27001953125)
    erode_1.nodes["Math.017"].location = (835.8411865234375, -1148.27001953125)
    erode_1.nodes["Math.018"].location = (1215.8411865234375, -1093.27001953125)
    erode_1.nodes["fd"].location = (1468.3411865234375, -1060.27001953125)
    erode_1.nodes["Group.003"].location = (280.8411865234375, -222.2699737548828)
    erode_1.nodes["Math.019"].location = (570.8411865234375, -167.2699737548828)
    erode_1.nodes["Math.020"].location = (835.8411865234375, -112.26997375488281)
    erode_1.nodes["Math.021"].location = (1468.3411865234375, -777.7699584960938)
    erode_1.nodes["fu"].location = (1695.8411865234375, -1003.2699584960938)
    erode_1.nodes["Group.004"].location = (280.8411865234375, -1940.27001953125)
    erode_1.nodes["Math.022"].location = (570.8411865234375, -1866.27001953125)
    erode_1.nodes["Math.023"].location = (1468.3411865234375, -1778.77001953125)
    erode_1.nodes["Math.024"].location = (1695.8411865234375, -1723.77001953125)
    erode_1.nodes["fdl"].location = (1898.3411865234375, -1690.77001953125)
    erode_1.nodes["Group.005"].location = (280.8411865234375, -2477.27001953125)
    erode_1.nodes["Math.025"].location = (570.8411865234375, -2422.27001953125)
    erode_1.nodes["Math.026"].location = (1468.3411865234375, -2300.77001953125)
    erode_1.nodes["Math.027"].location = (1898.3411865234375, -2245.77001953125)
    erode_1.nodes["fur"].location = (2113.341064453125, -2212.77001953125)
    erode_1.nodes["Group.006"].location = (280.8411865234375, -2190.27001953125)
    erode_1.nodes["Math.028"].location = (570.8411865234375, -2135.27001953125)
    erode_1.nodes["Math.029"].location = (1468.3411865234375, -2109.77001953125)
    erode_1.nodes["Math.030"].location = (2113.341064453125, -2054.77001953125)
    erode_1.nodes["fdr"].location = (2340.841064453125, -2179.77001953125)
    erode_1.nodes["Group.007"].location = (280.8411865234375, -2727.27001953125)
    erode_1.nodes["Math.031"].location = (570.8411865234375, -2672.27001953125)
    erode_1.nodes["Math.032"].location = (1468.3411865234375, -2617.27001953125)
    erode_1.nodes["Math.033"].location = (2340.841064453125, -2562.27001953125)
    erode_1.nodes["ful"].location = (2555.841064453125, -2529.27001953125)
    erode_1.nodes["Math.034"].location = (2973.341064453125, -1734.77001953125)
    erode_1.nodes["Math.035"].location = (3163.341064453125, -1701.77001953125)
    erode_1.nodes["Math.036"].location = (1468.3411865234375, -1579.77001953125)
    erode_1.nodes["Math.037"].location = (1695.8411865234375, -1456.77001953125)
    erode_1.nodes["Math.038"].location = (1898.3411865234375, -1423.77001953125)
    erode_1.nodes["Math.039"].location = (2113.341064453125, -1458.77001953125)
    erode_1.nodes["Math.040"].location = (2340.841064453125, -1539.27001953125)
    erode_1.nodes["Math.041"].location = (2555.841064453125, -1506.27001953125)
    erode_1.nodes["Math.042"].location = (2783.341064453125, -1925.77001953125)
    erode_1.nodes["Math.043"].location = (2973.341064453125, -1892.77001953125)
    erode_1.nodes["Math.044"].location = (3163.341064453125, -1859.77001953125)
    erode_1.nodes["Math.045"].location = (3353.341064453125, -1736.77001953125)
    erode_1.nodes["k"].location = (3543.341064453125, -1703.77001953125)
    erode_1.nodes["Math.046"].location = (3833.341064453125, -241.2699737548828)
    erode_1.nodes["Math.047"].location = (3833.341064453125, -540.2699584960938)
    erode_1.nodes["Math.048"].location = (3833.341064453125, -812.2699584960938)
    erode_1.nodes["Math.049"].location = (3833.341064453125, -1569.77001953125)
    erode_1.nodes["Combine Color"].location = (4085.841064453125, -417.2699890136719)
    erode_1.nodes["Math.050"].location = (3833.341064453125, -1829.77001953125)
    erode_1.nodes["Math.051"].location = (3833.341064453125, -2718.77001953125)
    erode_1.nodes["Math.052"].location = (3833.341064453125, -2876.77001953125)
    erode_1.nodes["Math.053"].location = (3833.341064453125, -3034.77001953125)
    erode_1.nodes["Combine Color.001"].location = (4085.841064453125, -2729.27001953125)
    erode_1.nodes["c"].location = (4300.84130859375, -1394.77001953125)
    erode_1.nodes["Store Named Attribute"].location = (4490.84130859375, -1333.77001953125)
    erode_1.nodes["flowing"].location = (4700.84130859375, -1339.77001953125)
    erode_1.nodes["flow"].location = (5074.84130859375, -2835.27001953125)
    erode_1.nodes["Math.054"].location = (5264.84130859375, -2723.77001953125)
    erode_1.nodes["Math.055"].location = (5454.84130859375, -2668.77001953125)
    erode_1.nodes["Math.056"].location = (5454.84130859375, -2826.77001953125)
    erode_1.nodes["Math.057"].location = (5644.84130859375, -2703.77001953125)
    erode_1.nodes["Math.058"].location = (5834.84130859375, -2648.77001953125)
    erode_1.nodes["depth"].location = (6024.84130859375, -2615.77001953125)
    erode_1.nodes["Math.059"].location = (6024.84130859375, -2390.77001953125)
    erode_1.nodes["Math.060"].location = (5644.84130859375, -2298.77001953125)
    erode_1.nodes["Math.061"].location = (5834.84130859375, -2265.77001953125)
    erode_1.nodes["Math.062"].location = (6024.84130859375, -2232.77001953125)
    erode_1.nodes["Math.063"].location = (6214.84130859375, -2267.77001953125)
    erode_1.nodes["carried"].location = (6404.84130859375, -2124.77001953125)
    erode_1.nodes["Math.064"].location = (6214.84130859375, -2504.77001953125)
    erode_1.nodes["Math.065"].location = (6404.84130859375, -2471.77001953125)
    erode_1.nodes["mean"].location = (6607.34130859375, -2438.77001953125)
    erode_1.nodes["Math.066"].location = (6607.34130859375, -2059.27001953125)
    erode_1.nodes["Math.067"].location = (6797.34130859375, -2064.27001953125)
    erode_1.nodes["Store Named Attribute.001"].location = (6987.34130859375, -1965.27001953125)
    erode_1.nodes["Combine XYZ"].location = (5264.84130859375, -2924.77001953125)
    erode_1.nodes["Vector Math"].location = (6607.34130859375, -2596.77001953125)
    erode_1.nodes["Math.068"].location = (6797.34130859375, -2563.77001953125)
    erode_1.nodes["Math.069"].location = (6797.34130859375, -2383.77001953125)
    erode_1.nodes["Math.070"].location = (6997.34130859375, -2429.77001953125)
    erode_1.nodes["Store Named Attribute.002"].location = (7222.34130859375, -2128.77001953125)
    erode_1.nodes["moving"].location = (7444.84130859375, -2182.77001953125)
    erode_1.nodes["Normal"].location = (7818.84130859375, -3261.52001953125)
    erode_1.nodes["Separate XYZ.003"].location = (8008.84130859375, -3184.52001953125)
    erode_1.nodes["Normal.001"].location = (7818.84130859375, -3440.52001953125)
    erode_1.nodes["Separate XYZ.004"].location = (8008.84130859375, -3363.52001953125)
    erode_1.nodes["Math.071"].location = (8198.8408203125, -3274.02001953125)
    erode_1.nodes["Math.072"].location = (8388.8408203125, -3219.02001953125)
    erode_1.nodes["Math.073"].location = (8578.8408203125, -3186.02001953125)
    erode_1.nodes["tilt"].location = (8768.8408203125, -3153.02001953125)
    erode_1.nodes["Math.074"].location = (8958.8408203125, -3098.02001953125)
    erode_1.nodes["Named Attribute.002"].location = (8958.8408203125, -3256.02001953125)
    erode_1.nodes["Math.075"].location = (9148.8408203125, -3160.52001953125)
    erode_1.nodes["carry"].location = (9338.8408203125, -3127.52001953125)
    erode_1.nodes["Compare"].location = (9528.8408203125, -2993.02001953125)
    erode_1.nodes["Switch"].location = (9718.8408203125, -2960.02001953125)
    erode_1.nodes["Math.076"].location = (9718.8408203125, -3141.02001953125)
    erode_1.nodes["taken"].location = (9908.8408203125, -3039.52001953125)
    erode_1.nodes["e"].location = (10098.8408203125, -2896.52001953125)
    erode_1.nodes["Math.077"].location = (10288.8408203125, -2937.52001953125)
    erode_1.nodes["Combine XYZ.001"].location = (10478.8408203125, -2860.52001953125)
    erode_1.nodes["Set Position"].location = (10668.8408203125, -2764.52001953125)
    erode_1.nodes["Math.078"].location = (10668.8408203125, -2980.52001953125)
    erode_1.nodes["Store Named Attribute.003"].location = (10858.8408203125, -2775.52001953125)
    erode_1.nodes["Math.079"].location = (10478.8408203125, -3194.52001953125)
    erode_1.nodes["Math.080"].location = (10668.8408203125, -3139.52001953125)
    erode_1.nodes["Math.081"].location = (10868.8408203125, -3084.52001953125)
    erode_1.nodes["settled"].location = (11081.3408203125, -2811.52001953125)
    erode_1.nodes["t"].location = (11455.3408203125, -3552.52001953125)
    erode_1.nodes["Group.008"].location = (11670.3408203125, -3098.02001953125)
    erode_1.nodes["Group.009"].location = (11670.3408203125, -3325.02001953125)
    erode_1.nodes["Math.082"].location = (11872.8408203125, -3167.52001953125)
    erode_1.nodes["Group.010"].location = (11872.8408203125, -3399.52001953125)
    erode_1.nodes["Math.083"].location = (12075.3408203125, -3202.52001953125)
    erode_1.nodes["Group.011"].location = (12075.3408203125, -3474.02001953125)
    erode_1.nodes["Math.084"].location = (12277.8408203125, -3219.02001953125)
    erode_1.nodes["Group.012"].location = (12277.8408203125, -3548.52001953125)
    erode_1.nodes["Math.085"].location = (12480.3408203125, -3246.52001953125)
    erode_1.nodes["Group.013"].location = (12480.3408203125, -3623.02001953125)
    erode_1.nodes["Math.086"].location = (12682.8408203125, -3281.52001953125)
    erode_1.nodes["Group.014"].location = (12682.8408203125, -3697.52001953125)
    erode_1.nodes["Math.087"].location = (12885.3408203125, -3316.52001953125)
    erode_1.nodes["Group.015"].location = (12885.3408203125, -3772.02001953125)
    erode_1.nodes["fall"].location = (13087.8408203125, -3351.52001953125)
    erode_1.nodes["Math.088"].location = (13277.8408203125, -3318.52001953125)
    erode_1.nodes["Combine XYZ.002"].location = (13467.8408203125, -3241.52001953125)
    erode_1.nodes["slid"].location = (13657.8408203125, -3142.52001953125)

    # Set dimensions
    erode_1.nodes["Flow"].width  = 160.0
    erode_1.nodes["Flow"].height = 100.0

    erode_1.nodes["Water, sediment and velocity"].width  = 160.0
    erode_1.nodes["Water, sediment and velocity"].height = 100.0

    erode_1.nodes["Erosion and deposition"].width  = 160.0
    erode_1.nodes["Erosion and deposition"].height = 100.0

    erode_1.nodes["Thermal erosion"].width  = 160.0
    erode_1.nodes["Thermal erosion"].height = 100.0

    erode_1.nodes["Group Input"].width  = 140.0
    erode_1.nodes["Group Input"].height = 100.0

    erode_1.nodes["Group Output"].width  = 140.0
    erode_1.nodes["Group Output"].height = 100.0

    erode_1.nodes["Domain Size"].width  = 140.0
    erode_1.nodes["Domain Size"].height = 100.0

    erode_1.nodes["Math"].width  = 140.0
    erode_1.nodes["Math"].height = 100.0

    erode_1.nodes["Math.001"].width  = 140.0
    erode_1.nodes["Math.001"].height = 100.0

    erode_1.nodes["n"].width  = 140.0
    erode_1.nodes["n"].height = 100.0

    erode_1.nodes["box"].width  = 140.0
    erode_1.nodes["box"].height = 100.0

    erode_1.nodes["Separate XYZ"].width  = 140.0
    erode_1.nodes["Separate XYZ"].height = 100.0

    erode_1.nodes["Separate XYZ.001"].width  = 140.0
    erode_1.nodes["Separate XYZ.001"].height = 100.0

    erode_1.nodes["Math.002"].width  = 140.0
    erode_1.nodes["Math.002"].height = 100.0

    erode_1.nodes["Math.003"].width  = 140.0
    erode_1.nodes["Math.003"].height = 100.0

    erode_1.nodes["l"].width  = 140.0
    erode_1.nodes["l"].height = 100.0

    erode_1.nodes["Math.004"].width  = 140.0
    erode_1.nodes["Math.004"].height = 100.0

    erode_1.nodes["Math.005"].width  = 140.0
    erode_1.nodes["Math.005"].height = 100.0

    erode_1.nodes["dt"].width  = 140.0
    erode_1.nodes["dt"].height = 100.0

    erode_1.nodes["Repeat Input"].width  = 140.0
    erode_1.nodes["Repeat Input"].height = 100.0

    erode_1.nodes["out"].width  = 140.0
    erode_1.nodes["out"].height = 100.0

    erode_1.nodes["water"].width  = 140.0
    erode_1.nodes["water"].height = 100.0

    erode_1.nodes["sediment"].width  = 140.0
    erode_1.nodes["sediment"].height = 100.0

    erode_1.nodes["Named Attribute"].width  = 140.0
    erode_1.nodes["Named Attribute"].height = 100.0

    erode_1.nodes["a"].width  = 140.0
    erode_1.nodes["a"].height = 100.0

    erode_1.nodes["Named Attribute.001"].width  = 140.0
    erode_1.nodes["Named Attribute.001"].height = 100.0

    erode_1.nodes["d"].width  = 140.0
    erode_1.nodes["d"].height = 100.0

    erode_1.nodes["Math.006"].width  = 140.0
    erode_1.nodes["Math.006"].height = 100.0

    erode_1.nodes["Math.007"].width  = 140.0
    erode_1.nodes["Math.007"].height = 100.0

    erode_1.nodes["wet"].width  = 160.0
    erode_1.nodes["wet"].height = 100.0

    erode_1.nodes["Position"].width  = 140.0
    erode_1.nodes["Position"].height = 100.0

    erode_1.nodes["Separate XYZ.002"].width  = 140.0
    erode_1.nodes["Separate XYZ.002"].height = 100.0

    erode_1.nodes["surface"].width  = 140.0
    erode_1.nodes["surface"].height = 100.0

    erode_1.nodes["Math.008"].width  = 140.0
    erode_1.nodes["Math.008"].height = 100.0

    erode_1.nodes["side"].width  = 140.0
    erode_1.nodes["side"].height = 100.0

    erode_1.nodes["Math.009"].width  = 140.0
    erode_1.nodes["Math.009"].height = 100.0

    erode_1.nodes["diagonal"].width  = 140.0
    erode_1.nodes["diagonal"].height = 100.0

    erode_1.nodes["Group"].width  = 140.0
    erode_1.nodes["Group"].height = 100.0

    erode_1.nodes["Math.010"].width  = 140.0
    erode_1.nodes["Math.010"].height = 100.0

    erode_1.nodes["Math.011"].width  = 140.0
    erode_1.nodes["Math.011"].height = 100.0

    erode_1.nodes["Math.012"].width  = 140.0
    erode_1.nodes["Math.012"].height = 100.0

    erode_1.nodes["fl"].width  = 140.0
    erode_1.nodes["fl"].height = 100.0

    erode_1.nodes["Group.001"].width  = 140.0
    erode_1.nodes["Group.001"].height = 100.0

    erode_1.nodes["Math.013"].width  = 140.0
    erode_1.nodes["Math.013"].height = 100.0

    erode_1.nodes["Math.014"].width  = 140.0
    erode_1.nodes["Math.014"].height = 100.0

    erode_1.nodes["Math.015"].width  = 140.0
    erode_1.nodes["Math.015"].height = 100.0

    erode_1.nodes["fr"].width  = 140.0
    erode_1.nodes["fr"].height = 100.0

    erode_1.nodes["Group.002"].width  = 140.0
    erode_1.nodes["Group.002"].height = 100.0

    erode_1.nodes["Math.016"].width  = 140.0
    erode_1.nodes["Math.016"].height = 100.0

    erode_1.nodes["Math.017"].width  = 140.0
    erode_1.nodes["Math.017"].height = 100.0

    erode_1.nodes["Math.018"].width  = 140.0
    erode_1.nodes["Math.018"].height = 100.0

    erode_1.nodes["fd"].width  = 140.0
    erode_1.nodes["fd"].height = 100.0

    erode_1.nodes["Group.003"].width  = 140.0
    erode_1.nodes["Group.003"].height = 100.0

    erode_1.nodes["Math.019"].width  = 140.0
    erode_1.nodes["Math.019"].height = 100.0

    erode_1.nodes["Math.020"].width  = 140.0
    erode_1.nodes["Math.020"].height = 100.0

    erode_1.nodes["Math.021"].width  = 140.0
    erode_1.nodes["Math.021"].height = 100.0

    erode_1.nodes["fu"].width  = 140.0
    erode_1.nodes["fu"].height = 100.0

    erode_1.nodes["Group.004"].width  = 140.0
    erode_1.nodes["Group.004"].height = 100.0

    erode_1.nodes["Math.022"].width  = 140.0
    erode_1.nodes["Math.022"].height = 100.0

    erode_1.nodes["Math.023"].width  = 140.0
    erode_1.nodes["Math.023"].height = 100.0

    erode_1.nodes["Math.024"].width  = 140.0
    erode_1.nodes["Math.024"].height = 100.0

    erode_1.nodes["fdl"].width  = 140.0
    erode_1.nodes["fdl"].height = 100.0

    erode_1.nodes["Group.005"].width  = 140.0
    erode_1.nodes["Group.005"].height = 100.0

    erode_1.nodes["Math.025"].width  = 140.0
    erode_1.nodes["Math.025"].height = 100.0

    erode_1.nodes["Math.026"].width  = 140.0
    erode_1.nodes["Math.026"].height = 100.0

    erode_1.nodes["Math.027"].width  = 140.0
    erode_1.nodes["Math.027"].height = 100.0

    erode_1.nodes["fur"].width  = 140.0
    erode_1.nodes["fur"].height = 100.0

    erode_1.nodes["Group.006"].width  = 140.0
    erode_1.nodes["Group.006"].height = 100.0

    erode_1.nodes["Math.028"].width  = 140.0
    erode_1.nodes["Math.028"].height = 100.0

    erode_1.nodes["Math.029"].width  = 140.0
    erode_1.nodes["Math.029"].height = 100.0

    erode_1.nodes["Math.030"].width  = 140.0
    erode_1.nodes["Math.030"].height = 100.0

    erode_1.nodes["fdr"].width  = 140.0
    erode_1.nodes["fdr"].height = 100.0

    erode_1.nodes["Group.007"].width  = 140.0
    erode_1.nodes["Group.007"].height = 100.0

    erode_1.nodes["Math.031"].width  = 140.0
    erode_1.nodes["Math.031"].height = 100.0

    erode_1.nodes["Math.032"].width  = 140.0
    erode_1.nodes["Math.032"].height = 100.0

    erode_1.nodes["Math.033"].width  = 140.0
    erode_1.nodes["Math.033"].height = 100.0

    erode_1.nodes["ful"].width  = 140.0
    erode_1.nodes["ful"].height = 100.0

    erode_1.nodes["Math.034"].width  = 140.0
    erode_1.nodes["Math.034"].height = 100.0

    erode_1.nodes["Math.035"].width  = 140.0
    erode_1.nodes["Math.035"].height = 100.0

    erode_1.nodes["Math.036"].width  = 140.0
    erode_1.nodes["Math.036"].height = 100.0

    erode_1.nodes["Math.037"].width  = 140.0
    erode_1.nodes["Math.037"].height = 100.0

    erode_1.nodes["Math.038"].width  = 140.0
    erode_1.nodes["Math.038"].height = 100.0

    erode_1.nodes["Math.039"].width  = 140.0
    erode_1.nodes["Math.039"].height = 100.0

    erode_1.nodes["Math.040"].width  = 140.0
    erode_1.nodes["Math.040"].height = 100.0

    erode_1.nodes["Math.041"].width  = 140.0
    erode_1.nodes["Math.041"].height = 100.0

    erode_1.nodes["Math.042"].width  = 140.0
    erode_1.nodes["Math.042"].height = 100.0

    erode_1.nodes["Math.043"].width  = 140.0
    erode_1.nodes["Math.043"].height = 100.0

    erode_1.nodes["Math.044"].width  = 140.0
    erode_1.nodes["Math.044"].height = 100.0

    erode_1.nodes["Math.045"].width  = 140.0
    erode_1.nodes["Math.045"].height = 100.0

    erode_1.nodes["k"].width  = 140.0
    erode_1.nodes["k"].height = 100.0

    erode_1.nodes["Math.046"].width  = 140.0
    erode_1.nodes["Math.046"].height = 100.0

    erode_1.nodes["Math.047"].width  = 140.0
    erode_1.nodes["Math.047"].height = 100.0

    erode_1.nodes["Math.048"].width  = 140.0
    erode_1.nodes["Math.048"].height = 100.0

    erode_1.nodes["Math.049"].width  = 140.0
    erode_1.nodes["Math.049"].height = 100.0

    erode_1.nodes["Combine Color"].width  = 140.0
    erode_1.nodes["Combine Color"].height = 100.0

    erode_1.nodes["Math.050"].width  = 140.0
    erode_1.nodes["Math.050"].height = 100.0

    erode_1.nodes["Math.051"].width  = 140.0
    erode_1.nodes["Math.051"].height = 100.0

    erode_1.nodes["Math.052"].width  = 140.0
    erode_1.nodes["Math.052"].height = 100.0

    erode_1.nodes["Math.053"].width  = 140.0
    erode_1.nodes["Math.053"].height = 100.0

    erode_1.nodes["Combine Color.001"].width  = 140.0
    erode_1.nodes["Combine Color.001"].height = 100.0

    erode_1.nodes["c"].width  = 140.0
    erode_1.nodes["c"].height = 100.0

    erode_1.nodes["Store Named Attribute"].width  = 160.0
    erode_1.nodes["Store Named Attribute"].height = 100.0

    erode_1.nodes["flowing"].width  = 160.0
    erode_1.nodes["flowing"].height = 100.0

    erode_1.nodes["flow"].width  = 140.0
    erode_1.nodes["flow"].height = 100.0

    erode_1.nodes["Math.054"].width  = 140.0
    erode_1.nodes["Math.054"].height = 100.0

    erode_1.nodes["Math.055"].width  = 140.0
    erode_1.nodes["Math.055"].height = 100.0

    erode_1.nodes["Math.056"].width  = 140.0
    erode_1.nodes["Math.056"].height = 100.0

    erode_1.nodes["Math.057"].width  = 140.0
    erode_1.nodes["Math.057"].height = 100.0

    erode_1.nodes["Math.058"].width  = 140.0
    erode_1.nodes["Math.058"].height = 100.0

    erode_1.nodes["depth"].width  = 140.0
    erode_1.nodes["depth"].height = 100.0

    erode_1.nodes["Math.059"].width  = 140.0
    erode_1.nodes["Math.059"].height = 100.0

    erode_1.nodes["Math.060"].width  = 140.0
    erode_1.nodes["Math.060"].height = 100.0

    erode_1.nodes["Math.061"].width  = 140.0
    erode_1.nodes["Math.061"].height = 100.0

    erode_1.nodes["Math.062"].width  = 140.0
    erode_1.nodes["Math.062"].height = 100.0

    erode_1.nodes["Math.063"].width  = 140.0
    erode_1.nodes["Math.063"].height = 100.0

    erode_1.nodes["carried"].width  = 140.0
    erode_1.nodes["carried"].height = 100.0

    erode_1.nodes["Math.064"].width  = 140.0
    erode_1.nodes["Math.064"].height = 100.0

    erode_1.nodes["Math.065"].width  = 140.0
    erode_1.nodes["Math.065"].height = 100.0

    erode_1.nodes["mean"].width  = 140.0
    erode_1.nodes["mean"].height = 100.0

    erode_1.nodes["Math.066"].width  = 140.0
    erode_1.nodes["Math.066"].height = 100.0

    erode_1.nodes["Math.067"].width  = 140.0
    erode_1.nodes["Math.067"].height = 100.0

    erode_1.nodes["Store Named Attribute.001"].width  = 160.0
    erode_1.nodes["Store Named Attribute.001"].height = 100.0

    erode_1.nodes["Combine XYZ"].width  = 140.0
    erode_1.nodes["Combine XYZ"].height = 100.0

    erode_1.nodes["Vector Math"].width  = 140.0
    erode_1.nodes["Vector Math"].height = 100.0

    erode_1.nodes["Math.068"].width  = 140.0
    erode_1.nodes["Math.068"].height = 100.0

    erode_1.nodes["Math.069"].width  = 140.0
    erode_1.nodes["Math.069"].height = 100.0

    erode_1.nodes["Math.070"].width  = 140.0
    erode_1.nodes["Math.070"].height = 100.0

    erode_1.nodes["Store Named Attribute.002"].width  = 160.0
    erode_1.nodes["Store Named Attribute.002"].height = 100.0

    erode_1.nodes["moving"].width  = 160.0
    erode_1.nodes["moving"].height = 100.0

    erode_1.nodes["Normal"].width  = 140.0
    erode_1.nodes["Normal"].height = 100.0

    erode_1.nodes["Separate XYZ.003"].width  = 140.0
    erode_1.nodes["Separate XYZ.003"].height = 100.0

    erode_1.nodes["Normal.001"].width  = 140.0
    erode_1.nodes["Normal.001"].height = 100.0

    erode_1.nodes["Separate XYZ.004"].width  = 140.0
    erode_1.nodes["Separate XYZ.004"].height = 100.0

    erode_1.nodes["Math.071"].width  = 140.0
    erode_1.nodes["Math.071"].height = 100.0

    erode_1.nodes["Math.072"].width  = 140.0
    erode_1.nodes["Math.072"].height = 100.0

    erode_1.nodes["Math.073"].width  = 140.0
    erode_1.nodes["Math.073"].height = 100.0

    erode_1.nodes["tilt"].width  = 140.0
    erode_1.nodes["tilt"].height = 100.0

    erode_1.nodes["Math.074"].width  = 140.0
    erode_1.nodes["Math.074"].height = 100.0

    erode_1.nodes["Named Attribute.002"].width  = 140.0
    erode_1.nodes["Named Attribute.002"].height = 100.0

    erode_1.nodes["Math.075"].width  = 140.0
    erode_1.nodes["Math.075"].height = 100.0

    erode_1.nodes["carry"].width  = 140.0
    erode_1.nodes["carry"].height = 100.0

    erode_1.nodes["Compare"].width  = 140.0
    erode_1.nodes["Compare"].height = 100.0

    erode_1.nodes["Switch"].width  = 140.0
    erode_1.nodes["Switch"].height = 100.0

    erode_1.nodes["Math.076"].width  = 140.0
    erode_1.nodes["Math.076"].height = 100.0

    erode_1.nodes["taken"].width  = 140.0
    erode_1.nodes["taken"].height = 100.0

    erode_1.nodes["e"].width  = 140.0
    erode_1.nodes["e"].height = 100.0

    erode_1.nodes["Math.077"].width  = 140.0
    erode_1.nodes["Math.077"].height = 100.0

    erode_1.nodes["Combine XYZ.001"].width  = 140.0
    erode_1.nodes["Combine XYZ.001"].height = 100.0

    erode_1.nodes["Set Position"].width  = 140.0
    erode_1.nodes["Set Position"].height = 100.0

    erode_1.nodes["Math.078"].width  = 140.0
    erode_1.nodes["Math.078"].height = 100.0

    erode_1.nodes["Store Named Attribute.003"].width  = 160.0
    erode_1.nodes["Store Named Attribute.003"].height = 100.0

    erode_1.nodes["Math.079"].width  = 140.0
    erode_1.nodes["Math.079"].height = 100.0

    erode_1.nodes["Math.080"].width  = 140.0
    erode_1.nodes["Math.080"].height = 100.0

    erode_1.nodes["Math.081"].width  = 140.0
    erode_1.nodes["Math.081"].height = 100.0

    erode_1.nodes["settled"].width  = 160.0
    erode_1.nodes["settled"].height = 100.0

    erode_1.nodes["t"].width  = 140.0
    erode_1.nodes["t"].height = 100.0

    erode_1.nodes["Group.008"].width  = 140.0
    erode_1.nodes["Group.008"].height = 100.0

    erode_1.nodes["Group.009"].width  = 140.0
    erode_1.nodes["Group.009"].height = 100.0

    erode_1.nodes["Math.082"].width  = 140.0
    erode_1.nodes["Math.082"].height = 100.0

    erode_1.nodes["Group.010"].width  = 140.0
    erode_1.nodes["Group.010"].height = 100.0

    erode_1.nodes["Math.083"].width  = 140.0
    erode_1.nodes["Math.083"].height = 100.0

    erode_1.nodes["Group.011"].width  = 140.0
    erode_1.nodes["Group.011"].height = 100.0

    erode_1.nodes["Math.084"].width  = 140.0
    erode_1.nodes["Math.084"].height = 100.0

    erode_1.nodes["Group.012"].width  = 140.0
    erode_1.nodes["Group.012"].height = 100.0

    erode_1.nodes["Math.085"].width  = 140.0
    erode_1.nodes["Math.085"].height = 100.0

    erode_1.nodes["Group.013"].width  = 140.0
    erode_1.nodes["Group.013"].height = 100.0

    erode_1.nodes["Math.086"].width  = 140.0
    erode_1.nodes["Math.086"].height = 100.0

    erode_1.nodes["Group.014"].width  = 140.0
    erode_1.nodes["Group.014"].height = 100.0

    erode_1.nodes["Math.087"].width  = 140.0
    erode_1.nodes["Math.087"].height = 100.0

    erode_1.nodes["Group.015"].width  = 140.0
    erode_1.nodes["Group.015"].height = 100.0

    erode_1.nodes["fall"].width  = 140.0
    erode_1.nodes["fall"].height = 100.0

    erode_1.nodes["Math.088"].width  = 140.0
    erode_1.nodes["Math.088"].height = 100.0

    erode_1.nodes["Combine XYZ.002"].width  = 140.0
    erode_1.nodes["Combine XYZ.002"].height = 100.0

    erode_1.nodes["slid"].width  = 140.0
    erode_1.nodes["slid"].height = 100.0


    # Initialize erode_1 links

    # group_input.terrain -> domain_size.Geometry
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[0],
        erode_1.nodes["Domain Size"].inputs[0]
    )
    # domain_size.Point Count -> math.Value
    erode_1.links.new(
        erode_1.nodes["Domain Size"].outputs[0],
        erode_1.nodes["Math"].inputs[0]
    )
    # math.Value -> math_001.Value
    erode_1.links.new(
        erode_1.nodes["Math"].outputs[0],
        erode_1.nodes["Math.001"].inputs[0]
    )
    # math_001.Value -> n.Value
    erode_1.links.new(
        erode_1.nodes["Math.001"].outputs[0],
        erode_1.nodes["n"].inputs[0]
    )
    # group_input.terrain -> box.Geometry
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[0],
        erode_1.nodes["box"].inputs[0]
    )
    # box.Max -> separate_xyz.Vector
    erode_1.links.new(
        erode_1.nodes["box"].outputs[2],
        erode_1.nodes["Separate XYZ"].inputs[0]
    )
    # box.Min -> separate_xyz_001.Vector
    erode_1.links.new(
        erode_1.nodes["box"].outputs[1],
        erode_1.nodes["Separate XYZ.001"].inputs[0]
    )
    # separate_xyz.X -> math_002.Value
    erode_1.links.new(
        erode_1.nodes["Separate XYZ"].outputs[0],
        erode_1.nodes["Math.002"].inputs[0]
    )
    # separate_xyz_001.X -> math_002.Value
    erode_1.links.new(
        erode_1.nodes["Separate XYZ.001"].outputs[0],
        erode_1.nodes["Math.002"].inputs[1]
    )
    # n.Value -> math_003.Value
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Math.003"].inputs[0]
    )
    # math_002.Value -> l.Value
    erode_1.links.new(
        erode_1.nodes["Math.002"].outputs[0],
        erode_1.nodes["l"].inputs[0]
    )
    # math_003.Value -> l.Value
    erode_1.links.new(
        erode_1.nodes["Math.003"].outputs[0],
        erode_1.nodes["l"].inputs[1]
    )
    # l.Value -> math_004.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.004"].inputs[0]
    )
    # math_004.Value -> math_005.Value
    erode_1.links.new(
        erode_1.nodes["Math.004"].outputs[0],
        erode_1.nodes["Math.005"].inputs[0]
    )
    # group_input.courant -> dt.Value
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[7],
        erode_1.nodes["dt"].inputs[0]
    )
    # math_005.Value -> dt.Value
    erode_1.links.new(
        erode_1.nodes["Math.005"].outputs[0],
        erode_1.nodes["dt"].inputs[1]
    )
    # group_input.iterations -> repeat_input.Iterations
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[1],
        erode_1.nodes["Repeat Input"].inputs[0]
    )
    # group_input.terrain -> repeat_input.ground
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[0],
        erode_1.nodes["Repeat Input"].inputs[1]
    )
    # slid.Geometry -> out.ground
    erode_1.links.new(
        erode_1.nodes["slid"].outputs[0],
        erode_1.nodes["out"].inputs[0]
    )
    # named_attribute.Attribute -> a.Color
    erode_1.links.new(
        erode_1.nodes["Named Attribute"].outputs[0],
        erode_1.nodes["a"].inputs[0]
    )
    # named_attribute_001.Attribute -> d.Color
    erode_1.links.new(
        erode_1.nodes["Named Attribute.001"].outputs[0],
        erode_1.nodes["d"].inputs[0]
    )
    # group_input.rain -> math_006.Value
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[2],
        erode_1.nodes["Math.006"].inputs[0]
    )
    # dt.Value -> math_006.Value
    erode_1.links.new(
        erode_1.nodes["dt"].outputs[0],
        erode_1.nodes["Math.006"].inputs[1]
    )
    # water.Attribute -> math_007.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["Math.007"].inputs[0]
    )
    # math_006.Value -> math_007.Value
    erode_1.links.new(
        erode_1.nodes["Math.006"].outputs[0],
        erode_1.nodes["Math.007"].inputs[1]
    )
    # repeat_input.ground -> wet.Geometry
    erode_1.links.new(
        erode_1.nodes["Repeat Input"].outputs[1],
        erode_1.nodes["wet"].inputs[0]
    )
    # math_007.Value -> wet.Value
    erode_1.links.new(
        erode_1.nodes["Math.007"].outputs[0],
        erode_1.nodes["wet"].inputs[3]
    )
    # position.Position -> separate_xyz_002.Vector
    erode_1.links.new(
        erode_1.nodes["Position"].outputs[0],
        erode_1.nodes["Separate XYZ.002"].inputs[0]
    )
    # separate_xyz_002.Z -> surface.Value
    erode_1.links.new(
        erode_1.nodes["Separate XYZ.002"].outputs[2],
        erode_1.nodes["surface"].inputs[0]
    )
    # water.Attribute -> surface.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["surface"].inputs[1]
    )
    # dt.Value -> math_008.Value
    erode_1.links.new(
        erode_1.nodes["dt"].outputs[0],
        erode_1.nodes["Math.008"].inputs[0]
    )
    # math_008.Value -> side.Value
    erode_1.links.new(
        erode_1.nodes["Math.008"].outputs[0],
        erode_1.nodes["side"].inputs[0]
    )
    # l.Value -> side.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["side"].inputs[1]
    )
    # side.Value -> diagonal.Value
    erode_1.links.new(
        erode_1.nodes["side"].outputs[0],
        erode_1.nodes["diagonal"].inputs[0]
    )
    # math_009.Value -> diagonal.Value
    erode_1.links.new(
        erode_1.nodes["Math.009"].outputs[0],
        erode_1.nodes["diagonal"].inputs[1]
    )
    # wet.Geometry -> group.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group"].inputs[0]
    )
    # surface.Value -> group.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group"].inputs[1]
    )
    # n.Value -> group.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group"].inputs[4]
    )
    # surface.Value -> group.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group"].inputs[5]
    )
    # surface.Value -> math_010.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.010"].inputs[0]
    )
    # group.Float -> math_010.Value
    erode_1.links.new(
        erode_1.nodes["Group"].outputs[0],
        erode_1.nodes["Math.010"].inputs[1]
    )
    # side.Value -> math_011.Value
    erode_1.links.new(
        erode_1.nodes["side"].outputs[0],
        erode_1.nodes["Math.011"].inputs[0]
    )
    # math_010.Value -> math_011.Value
    erode_1.links.new(
        erode_1.nodes["Math.010"].outputs[0],
        erode_1.nodes["Math.011"].inputs[1]
    )
    # a.Red -> math_012.Value
    erode_1.links.new(
        erode_1.nodes["a"].outputs[0],
        erode_1.nodes["Math.012"].inputs[0]
    )
    # math_011.Value -> math_012.Value
    erode_1.links.new(
        erode_1.nodes["Math.011"].outputs[0],
        erode_1.nodes["Math.012"].inputs[1]
    )
    # math_012.Value -> fl.Value
    erode_1.links.new(
        erode_1.nodes["Math.012"].outputs[0],
        erode_1.nodes["fl"].inputs[0]
    )
    # wet.Geometry -> group_001.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.001"].inputs[0]
    )
    # surface.Value -> group_001.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.001"].inputs[1]
    )
    # n.Value -> group_001.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.001"].inputs[4]
    )
    # surface.Value -> group_001.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.001"].inputs[5]
    )
    # surface.Value -> math_013.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.013"].inputs[0]
    )
    # group_001.Float -> math_013.Value
    erode_1.links.new(
        erode_1.nodes["Group.001"].outputs[0],
        erode_1.nodes["Math.013"].inputs[1]
    )
    # side.Value -> math_014.Value
    erode_1.links.new(
        erode_1.nodes["side"].outputs[0],
        erode_1.nodes["Math.014"].inputs[0]
    )
    # math_013.Value -> math_014.Value
    erode_1.links.new(
        erode_1.nodes["Math.013"].outputs[0],
        erode_1.nodes["Math.014"].inputs[1]
    )
    # a.Green -> math_015.Value
    erode_1.links.new(
        erode_1.nodes["a"].outputs[1],
        erode_1.nodes["Math.015"].inputs[0]
    )
    # math_014.Value -> math_015.Value
    erode_1.links.new(
        erode_1.nodes["Math.014"].outputs[0],
        erode_1.nodes["Math.015"].inputs[1]
    )
    # math_015.Value -> fr.Value
    erode_1.links.new(
        erode_1.nodes["Math.015"].outputs[0],
        erode_1.nodes["fr"].inputs[0]
    )
    # wet.Geometry -> group_002.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.002"].inputs[0]
    )
    # surface.Value -> group_002.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.002"].inputs[1]
    )
    # n.Value -> group_002.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.002"].inputs[4]
    )
    # surface.Value -> group_002.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.002"].inputs[5]
    )
    # surface.Value -> math_016.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.016"].inputs[0]
    )
    # group_002.Float -> math_016.Value
    erode_1.links.new(
        erode_1.nodes["Group.002"].outputs[0],
        erode_1.nodes["Math.016"].inputs[1]
    )
    # side.Value -> math_017.Value
    erode_1.links.new(
        erode_1.nodes["side"].outputs[0],
        erode_1.nodes["Math.017"].inputs[0]
    )
    # math_016.Value -> math_017.Value
    erode_1.links.new(
        erode_1.nodes["Math.016"].outputs[0],
        erode_1.nodes["Math.017"].inputs[1]
    )
    # a.Blue -> math_018.Value
    erode_1.links.new(
        erode_1.nodes["a"].outputs[2],
        erode_1.nodes["Math.018"].inputs[0]
    )
    # math_017.Value -> math_018.Value
    erode_1.links.new(
        erode_1.nodes["Math.017"].outputs[0],
        erode_1.nodes["Math.018"].inputs[1]
    )
    # math_018.Value -> fd.Value
    erode_1.links.new(
        erode_1.nodes["Math.018"].outputs[0],
        erode_1.nodes["fd"].inputs[0]
    )
    # wet.Geometry -> group_003.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.003"].inputs[0]
    )
    # surface.Value -> group_003.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.003"].inputs[1]
    )
    # n.Value -> group_003.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.003"].inputs[4]
    )
    # surface.Value -> group_003.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.003"].inputs[5]
    )
    # surface.Value -> math_019.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.019"].inputs[0]
    )
    # group_003.Float -> math_019.Value
    erode_1.links.new(
        erode_1.nodes["Group.003"].outputs[0],
        erode_1.nodes["Math.019"].inputs[1]
    )
    # side.Value -> math_020.Value
    erode_1.links.new(
        erode_1.nodes["side"].outputs[0],
        erode_1.nodes["Math.020"].inputs[0]
    )
    # math_019.Value -> math_020.Value
    erode_1.links.new(
        erode_1.nodes["Math.019"].outputs[0],
        erode_1.nodes["Math.020"].inputs[1]
    )
    # a.Alpha -> math_021.Value
    erode_1.links.new(
        erode_1.nodes["a"].outputs[3],
        erode_1.nodes["Math.021"].inputs[0]
    )
    # math_020.Value -> math_021.Value
    erode_1.links.new(
        erode_1.nodes["Math.020"].outputs[0],
        erode_1.nodes["Math.021"].inputs[1]
    )
    # math_021.Value -> fu.Value
    erode_1.links.new(
        erode_1.nodes["Math.021"].outputs[0],
        erode_1.nodes["fu"].inputs[0]
    )
    # wet.Geometry -> group_004.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.004"].inputs[0]
    )
    # surface.Value -> group_004.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.004"].inputs[1]
    )
    # n.Value -> group_004.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.004"].inputs[4]
    )
    # surface.Value -> group_004.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.004"].inputs[5]
    )
    # surface.Value -> math_022.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.022"].inputs[0]
    )
    # group_004.Float -> math_022.Value
    erode_1.links.new(
        erode_1.nodes["Group.004"].outputs[0],
        erode_1.nodes["Math.022"].inputs[1]
    )
    # diagonal.Value -> math_023.Value
    erode_1.links.new(
        erode_1.nodes["diagonal"].outputs[0],
        erode_1.nodes["Math.023"].inputs[0]
    )
    # math_022.Value -> math_023.Value
    erode_1.links.new(
        erode_1.nodes["Math.022"].outputs[0],
        erode_1.nodes["Math.023"].inputs[1]
    )
    # d.Red -> math_024.Value
    erode_1.links.new(
        erode_1.nodes["d"].outputs[0],
        erode_1.nodes["Math.024"].inputs[0]
    )
    # math_023.Value -> math_024.Value
    erode_1.links.new(
        erode_1.nodes["Math.023"].outputs[0],
        erode_1.nodes["Math.024"].inputs[1]
    )
    # math_024.Value -> fdl.Value
    erode_1.links.new(
        erode_1.nodes["Math.024"].outputs[0],
        erode_1.nodes["fdl"].inputs[0]
    )
    # wet.Geometry -> group_005.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.005"].inputs[0]
    )
    # surface.Value -> group_005.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.005"].inputs[1]
    )
    # n.Value -> group_005.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.005"].inputs[4]
    )
    # surface.Value -> group_005.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.005"].inputs[5]
    )
    # surface.Value -> math_025.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.025"].inputs[0]
    )
    # group_005.Float -> math_025.Value
    erode_1.links.new(
        erode_1.nodes["Group.005"].outputs[0],
        erode_1.nodes["Math.025"].inputs[1]
    )
    # diagonal.Value -> math_026.Value
    erode_1.links.new(
        erode_1.nodes["diagonal"].outputs[0],
        erode_1.nodes["Math.026"].inputs[0]
    )
    # math_025.Value -> math_026.Value
    erode_1.links.new(
        erode_1.nodes["Math.025"].outputs[0],
        erode_1.nodes["Math.026"].inputs[1]
    )
    # d.Green -> math_027.Value
    erode_1.links.new(
        erode_1.nodes["d"].outputs[1],
        erode_1.nodes["Math.027"].inputs[0]
    )
    # math_026.Value -> math_027.Value
    erode_1.links.new(
        erode_1.nodes["Math.026"].outputs[0],
        erode_1.nodes["Math.027"].inputs[1]
    )
    # math_027.Value -> fur.Value
    erode_1.links.new(
        erode_1.nodes["Math.027"].outputs[0],
        erode_1.nodes["fur"].inputs[0]
    )
    # wet.Geometry -> group_006.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.006"].inputs[0]
    )
    # surface.Value -> group_006.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.006"].inputs[1]
    )
    # n.Value -> group_006.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.006"].inputs[4]
    )
    # surface.Value -> group_006.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.006"].inputs[5]
    )
    # surface.Value -> math_028.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.028"].inputs[0]
    )
    # group_006.Float -> math_028.Value
    erode_1.links.new(
        erode_1.nodes["Group.006"].outputs[0],
        erode_1.nodes["Math.028"].inputs[1]
    )
    # diagonal.Value -> math_029.Value
    erode_1.links.new(
        erode_1.nodes["diagonal"].outputs[0],
        erode_1.nodes["Math.029"].inputs[0]
    )
    # math_028.Value -> math_029.Value
    erode_1.links.new(
        erode_1.nodes["Math.028"].outputs[0],
        erode_1.nodes["Math.029"].inputs[1]
    )
    # d.Blue -> math_030.Value
    erode_1.links.new(
        erode_1.nodes["d"].outputs[2],
        erode_1.nodes["Math.030"].inputs[0]
    )
    # math_029.Value -> math_030.Value
    erode_1.links.new(
        erode_1.nodes["Math.029"].outputs[0],
        erode_1.nodes["Math.030"].inputs[1]
    )
    # math_030.Value -> fdr.Value
    erode_1.links.new(
        erode_1.nodes["Math.030"].outputs[0],
        erode_1.nodes["fdr"].inputs[0]
    )
    # wet.Geometry -> group_007.grid
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["Group.007"].inputs[0]
    )
    # surface.Value -> group_007.v
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.007"].inputs[1]
    )
    # n.Value -> group_007.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.007"].inputs[4]
    )
    # surface.Value -> group_007.edge
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Group.007"].inputs[5]
    )
    # surface.Value -> math_031.Value
    erode_1.links.new(
        erode_1.nodes["surface"].outputs[0],
        erode_1.nodes["Math.031"].inputs[0]
    )
    # group_007.Float -> math_031.Value
    erode_1.links.new(
        erode_1.nodes["Group.007"].outputs[0],
        erode_1.nodes["Math.031"].inputs[1]
    )
    # diagonal.Value -> math_032.Value
    erode_1.links.new(
        erode_1.nodes["diagonal"].outputs[0],
        erode_1.nodes["Math.032"].inputs[0]
    )
    # math_031.Value -> math_032.Value
    erode_1.links.new(
        erode_1.nodes["Math.031"].outputs[0],
        erode_1.nodes["Math.032"].inputs[1]
    )
    # d.Alpha -> math_033.Value
    erode_1.links.new(
        erode_1.nodes["d"].outputs[3],
        erode_1.nodes["Math.033"].inputs[0]
    )
    # math_032.Value -> math_033.Value
    erode_1.links.new(
        erode_1.nodes["Math.032"].outputs[0],
        erode_1.nodes["Math.033"].inputs[1]
    )
    # math_033.Value -> ful.Value
    erode_1.links.new(
        erode_1.nodes["Math.033"].outputs[0],
        erode_1.nodes["ful"].inputs[0]
    )
    # water.Attribute -> math_034.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["Math.034"].inputs[0]
    )
    # l.Value -> math_034.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.034"].inputs[1]
    )
    # math_034.Value -> math_035.Value
    erode_1.links.new(
        erode_1.nodes["Math.034"].outputs[0],
        erode_1.nodes["Math.035"].inputs[0]
    )
    # l.Value -> math_035.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.035"].inputs[1]
    )
    # fl.Value -> math_036.Value
    erode_1.links.new(
        erode_1.nodes["fl"].outputs[0],
        erode_1.nodes["Math.036"].inputs[0]
    )
    # fr.Value -> math_036.Value
    erode_1.links.new(
        erode_1.nodes["fr"].outputs[0],
        erode_1.nodes["Math.036"].inputs[1]
    )
    # math_036.Value -> math_037.Value
    erode_1.links.new(
        erode_1.nodes["Math.036"].outputs[0],
        erode_1.nodes["Math.037"].inputs[0]
    )
    # fd.Value -> math_037.Value
    erode_1.links.new(
        erode_1.nodes["fd"].outputs[0],
        erode_1.nodes["Math.037"].inputs[1]
    )
    # math_037.Value -> math_038.Value
    erode_1.links.new(
        erode_1.nodes["Math.037"].outputs[0],
        erode_1.nodes["Math.038"].inputs[0]
    )
    # fu.Value -> math_038.Value
    erode_1.links.new(
        erode_1.nodes["fu"].outputs[0],
        erode_1.nodes["Math.038"].inputs[1]
    )
    # math_038.Value -> math_039.Value
    erode_1.links.new(
        erode_1.nodes["Math.038"].outputs[0],
        erode_1.nodes["Math.039"].inputs[0]
    )
    # fdl.Value -> math_039.Value
    erode_1.links.new(
        erode_1.nodes["fdl"].outputs[0],
        erode_1.nodes["Math.039"].inputs[1]
    )
    # math_039.Value -> math_040.Value
    erode_1.links.new(
        erode_1.nodes["Math.039"].outputs[0],
        erode_1.nodes["Math.040"].inputs[0]
    )
    # fur.Value -> math_040.Value
    erode_1.links.new(
        erode_1.nodes["fur"].outputs[0],
        erode_1.nodes["Math.040"].inputs[1]
    )
    # math_040.Value -> math_041.Value
    erode_1.links.new(
        erode_1.nodes["Math.040"].outputs[0],
        erode_1.nodes["Math.041"].inputs[0]
    )
    # fdr.Value -> math_041.Value
    erode_1.links.new(
        erode_1.nodes["fdr"].outputs[0],
        erode_1.nodes["Math.041"].inputs[1]
    )
    # math_041.Value -> math_042.Value
    erode_1.links.new(
        erode_1.nodes["Math.041"].outputs[0],
        erode_1.nodes["Math.042"].inputs[0]
    )
    # ful.Value -> math_042.Value
    erode_1.links.new(
        erode_1.nodes["ful"].outputs[0],
        erode_1.nodes["Math.042"].inputs[1]
    )
    # math_042.Value -> math_043.Value
    erode_1.links.new(
        erode_1.nodes["Math.042"].outputs[0],
        erode_1.nodes["Math.043"].inputs[0]
    )
    # dt.Value -> math_043.Value
    erode_1.links.new(
        erode_1.nodes["dt"].outputs[0],
        erode_1.nodes["Math.043"].inputs[1]
    )
    # math_043.Value -> math_044.Value
    erode_1.links.new(
        erode_1.nodes["Math.043"].outputs[0],
        erode_1.nodes["Math.044"].inputs[0]
    )
    # math_035.Value -> math_045.Value
    erode_1.links.new(
        erode_1.nodes["Math.035"].outputs[0],
        erode_1.nodes["Math.045"].inputs[0]
    )
    # math_044.Value -> math_045.Value
    erode_1.links.new(
        erode_1.nodes["Math.044"].outputs[0],
        erode_1.nodes["Math.045"].inputs[1]
    )
    # math_045.Value -> k.Value
    erode_1.links.new(
        erode_1.nodes["Math.045"].outputs[0],
        erode_1.nodes["k"].inputs[0]
    )
    # fl.Value -> math_046.Value
    erode_1.links.new(
        erode_1.nodes["fl"].outputs[0],
        erode_1.nodes["Math.046"].inputs[0]
    )
    # k.Value -> math_046.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.046"].inputs[1]
    )
    # fr.Value -> math_047.Value
    erode_1.links.new(
        erode_1.nodes["fr"].outputs[0],
        erode_1.nodes["Math.047"].inputs[0]
    )
    # k.Value -> math_047.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.047"].inputs[1]
    )
    # fd.Value -> math_048.Value
    erode_1.links.new(
        erode_1.nodes["fd"].outputs[0],
        erode_1.nodes["Math.048"].inputs[0]
    )
    # k.Value -> math_048.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.048"].inputs[1]
    )
    # fu.Value -> math_049.Value
    erode_1.links.new(
        erode_1.nodes["fu"].outputs[0],
        erode_1.nodes["Math.049"].inputs[0]
    )
    # k.Value -> math_049.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.049"].inputs[1]
    )
    # math_046.Value -> combine_color.Red
    erode_1.links.new(
        erode_1.nodes["Math.046"].outputs[0],
        erode_1.nodes["Combine Color"].inputs[0]
    )
    # math_047.Value -> combine_color.Green
    erode_1.links.new(
        erode_1.nodes["Math.047"].outputs[0],
        erode_1.nodes["Combine Color"].inputs[1]
    )
    # math_048.Value -> combine_color.Blue
    erode_1.links.new(
        erode_1.nodes["Math.048"].outputs[0],
        erode_1.nodes["Combine Color"].inputs[2]
    )
    # math_049.Value -> combine_color.Alpha
    erode_1.links.new(
        erode_1.nodes["Math.049"].outputs[0],
        erode_1.nodes["Combine Color"].inputs[3]
    )
    # fdl.Value -> math_050.Value
    erode_1.links.new(
        erode_1.nodes["fdl"].outputs[0],
        erode_1.nodes["Math.050"].inputs[0]
    )
    # k.Value -> math_050.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.050"].inputs[1]
    )
    # fur.Value -> math_051.Value
    erode_1.links.new(
        erode_1.nodes["fur"].outputs[0],
        erode_1.nodes["Math.051"].inputs[0]
    )
    # k.Value -> math_051.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.051"].inputs[1]
    )
    # fdr.Value -> math_052.Value
    erode_1.links.new(
        erode_1.nodes["fdr"].outputs[0],
        erode_1.nodes["Math.052"].inputs[0]
    )
    # k.Value -> math_052.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.052"].inputs[1]
    )
    # ful.Value -> math_053.Value
    erode_1.links.new(
        erode_1.nodes["ful"].outputs[0],
        erode_1.nodes["Math.053"].inputs[0]
    )
    # k.Value -> math_053.Value
    erode_1.links.new(
        erode_1.nodes["k"].outputs[0],
        erode_1.nodes["Math.053"].inputs[1]
    )
    # math_050.Value -> combine_color_001.Red
    erode_1.links.new(
        erode_1.nodes["Math.050"].outputs[0],
        erode_1.nodes["Combine Color.001"].inputs[0]
    )
    # math_051.Value -> combine_color_001.Green
    erode_1.links.new(
        erode_1.nodes["Math.051"].outputs[0],
        erode_1.nodes["Combine Color.001"].inputs[1]
    )
    # math_052.Value -> combine_color_001.Blue
    erode_1.links.new(
        erode_1.nodes["Math.052"].outputs[0],
        erode_1.nodes["Combine Color.001"].inputs[2]
    )
    # math_053.Value -> combine_color_001.Alpha
    erode_1.links.new(
        erode_1.nodes["Math.053"].outputs[0],
        erode_1.nodes["Combine Color.001"].inputs[3]
    )
    # wet.Geometry -> c.Geometry
    erode_1.links.new(
        erode_1.nodes["wet"].outputs[0],
        erode_1.nodes["c"].inputs[0]
    )
    # combine_color.Color -> c.sides
    erode_1.links.new(
        erode_1.nodes["Combine Color"].outputs[0],
        erode_1.nodes["c"].inputs[2]
    )
    # combine_color_001.Color -> c.diagonals
    erode_1.links.new(
        erode_1.nodes["Combine Color.001"].outputs[0],
        erode_1.nodes["c"].inputs[3]
    )
    # c.Geometry -> store_named_attribute.Geometry
    erode_1.links.new(
        erode_1.nodes["c"].outputs[0],
        erode_1.nodes["Store Named Attribute"].inputs[0]
    )
    # c.sides -> store_named_attribute.Value
    erode_1.links.new(
        erode_1.nodes["c"].outputs[2],
        erode_1.nodes["Store Named Attribute"].inputs[3]
    )
    # store_named_attribute.Geometry -> flowing.Geometry
    erode_1.links.new(
        erode_1.nodes["Store Named Attribute"].outputs[0],
        erode_1.nodes["flowing"].inputs[0]
    )
    # c.diagonals -> flowing.Value
    erode_1.links.new(
        erode_1.nodes["c"].outputs[3],
        erode_1.nodes["flowing"].inputs[3]
    )
    # flowing.Geometry -> flow_1.grid
    erode_1.links.new(
        erode_1.nodes["flowing"].outputs[0],
        erode_1.nodes["flow"].inputs[0]
    )
    # n.Value -> flow_1.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["flow"].inputs[1]
    )
    # flow_1.in_ -> math_054.Value
    erode_1.links.new(
        erode_1.nodes["flow"].outputs[0],
        erode_1.nodes["Math.054"].inputs[0]
    )
    # flow_1.out -> math_054.Value
    erode_1.links.new(
        erode_1.nodes["flow"].outputs[1],
        erode_1.nodes["Math.054"].inputs[1]
    )
    # dt.Value -> math_055.Value
    erode_1.links.new(
        erode_1.nodes["dt"].outputs[0],
        erode_1.nodes["Math.055"].inputs[0]
    )
    # math_054.Value -> math_055.Value
    erode_1.links.new(
        erode_1.nodes["Math.054"].outputs[0],
        erode_1.nodes["Math.055"].inputs[1]
    )
    # l.Value -> math_056.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.056"].inputs[0]
    )
    # l.Value -> math_056.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.056"].inputs[1]
    )
    # math_055.Value -> math_057.Value
    erode_1.links.new(
        erode_1.nodes["Math.055"].outputs[0],
        erode_1.nodes["Math.057"].inputs[0]
    )
    # math_056.Value -> math_057.Value
    erode_1.links.new(
        erode_1.nodes["Math.056"].outputs[0],
        erode_1.nodes["Math.057"].inputs[1]
    )
    # water.Attribute -> math_058.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["Math.058"].inputs[0]
    )
    # math_057.Value -> math_058.Value
    erode_1.links.new(
        erode_1.nodes["Math.057"].outputs[0],
        erode_1.nodes["Math.058"].inputs[1]
    )
    # math_058.Value -> depth.Value
    erode_1.links.new(
        erode_1.nodes["Math.058"].outputs[0],
        erode_1.nodes["depth"].inputs[0]
    )
    # sediment.Attribute -> math_059.Value
    erode_1.links.new(
        erode_1.nodes["sediment"].outputs[0],
        erode_1.nodes["Math.059"].inputs[0]
    )
    # dt.Value -> math_059.Value
    erode_1.links.new(
        erode_1.nodes["dt"].outputs[0],
        erode_1.nodes["Math.059"].inputs[1]
    )
    # water.Attribute -> math_060.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["Math.060"].inputs[0]
    )
    # l.Value -> math_060.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.060"].inputs[1]
    )
    # math_060.Value -> math_061.Value
    erode_1.links.new(
        erode_1.nodes["Math.060"].outputs[0],
        erode_1.nodes["Math.061"].inputs[0]
    )
    # l.Value -> math_061.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.061"].inputs[1]
    )
    # math_061.Value -> math_062.Value
    erode_1.links.new(
        erode_1.nodes["Math.061"].outputs[0],
        erode_1.nodes["Math.062"].inputs[0]
    )
    # math_059.Value -> math_063.Value
    erode_1.links.new(
        erode_1.nodes["Math.059"].outputs[0],
        erode_1.nodes["Math.063"].inputs[0]
    )
    # math_062.Value -> math_063.Value
    erode_1.links.new(
        erode_1.nodes["Math.062"].outputs[0],
        erode_1.nodes["Math.063"].inputs[1]
    )
    # flowing.Geometry -> carried.grid
    erode_1.links.new(
        erode_1.nodes["flowing"].outputs[0],
        erode_1.nodes["carried"].inputs[0]
    )
    # n.Value -> carried.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["carried"].inputs[1]
    )
    # math_063.Value -> carried.scale
    erode_1.links.new(
        erode_1.nodes["Math.063"].outputs[0],
        erode_1.nodes["carried"].inputs[2]
    )
    # water.Attribute -> math_064.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["Math.064"].inputs[0]
    )
    # depth.Value -> math_064.Value
    erode_1.links.new(
        erode_1.nodes["depth"].outputs[0],
        erode_1.nodes["Math.064"].inputs[1]
    )
    # math_064.Value -> math_065.Value
    erode_1.links.new(
        erode_1.nodes["Math.064"].outputs[0],
        erode_1.nodes["Math.065"].inputs[0]
    )
    # math_065.Value -> mean.Value
    erode_1.links.new(
        erode_1.nodes["Math.065"].outputs[0],
        erode_1.nodes["mean"].inputs[0]
    )
    # sediment.Attribute -> math_066.Value
    erode_1.links.new(
        erode_1.nodes["sediment"].outputs[0],
        erode_1.nodes["Math.066"].inputs[0]
    )
    # carried.in_ -> math_066.Value
    erode_1.links.new(
        erode_1.nodes["carried"].outputs[0],
        erode_1.nodes["Math.066"].inputs[1]
    )
    # math_066.Value -> math_067.Value
    erode_1.links.new(
        erode_1.nodes["Math.066"].outputs[0],
        erode_1.nodes["Math.067"].inputs[0]
    )
    # carried.out -> math_067.Value
    erode_1.links.new(
        erode_1.nodes["carried"].outputs[1],
        erode_1.nodes["Math.067"].inputs[1]
    )
    # flowing.Geometry -> store_named_attribute_001.Geometry
    erode_1.links.new(
        erode_1.nodes["flowing"].outputs[0],
        erode_1.nodes["Store Named Attribute.001"].inputs[0]
    )
    # math_067.Value -> store_named_attribute_001.Value
    erode_1.links.new(
        erode_1.nodes["Math.067"].outputs[0],
        erode_1.nodes["Store Named Attribute.001"].inputs[3]
    )
    # flow_1.x -> combine_xyz.X
    erode_1.links.new(
        erode_1.nodes["flow"].outputs[2],
        erode_1.nodes["Combine XYZ"].inputs[0]
    )
    # flow_1.y -> combine_xyz.Y
    erode_1.links.new(
        erode_1.nodes["flow"].outputs[3],
        erode_1.nodes["Combine XYZ"].inputs[1]
    )
    # combine_xyz.Vector -> vector_math.Vector
    erode_1.links.new(
        erode_1.nodes["Combine XYZ"].outputs[0],
        erode_1.nodes["Vector Math"].inputs[0]
    )
    # vector_math.Value -> math_068.Value
    erode_1.links.new(
        erode_1.nodes["Vector Math"].outputs[1],
        erode_1.nodes["Math.068"].inputs[0]
    )
    # l.Value -> math_069.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["Math.069"].inputs[0]
    )
    # mean.Value -> math_069.Value
    erode_1.links.new(
        erode_1.nodes["mean"].outputs[0],
        erode_1.nodes["Math.069"].inputs[1]
    )
    # math_068.Value -> math_070.Value
    erode_1.links.new(
        erode_1.nodes["Math.068"].outputs[0],
        erode_1.nodes["Math.070"].inputs[0]
    )
    # math_069.Value -> math_070.Value
    erode_1.links.new(
        erode_1.nodes["Math.069"].outputs[0],
        erode_1.nodes["Math.070"].inputs[1]
    )
    # store_named_attribute_001.Geometry -> store_named_attribute_002.Geometry
    erode_1.links.new(
        erode_1.nodes["Store Named Attribute.001"].outputs[0],
        erode_1.nodes["Store Named Attribute.002"].inputs[0]
    )
    # math_070.Value -> store_named_attribute_002.Value
    erode_1.links.new(
        erode_1.nodes["Math.070"].outputs[0],
        erode_1.nodes["Store Named Attribute.002"].inputs[3]
    )
    # store_named_attribute_002.Geometry -> moving.Geometry
    erode_1.links.new(
        erode_1.nodes["Store Named Attribute.002"].outputs[0],
        erode_1.nodes["moving"].inputs[0]
    )
    # depth.Value -> moving.Value
    erode_1.links.new(
        erode_1.nodes["depth"].outputs[0],
        erode_1.nodes["moving"].inputs[3]
    )
    # normal.Normal -> separate_xyz_003.Vector
    erode_1.links.new(
        erode_1.nodes["Normal"].outputs[0],
        erode_1.nodes["Separate XYZ.003"].inputs[0]
    )
    # normal_001.Normal -> separate_xyz_004.Vector
    erode_1.links.new(
        erode_1.nodes["Normal.001"].outputs[0],
        erode_1.nodes["Separate XYZ.004"].inputs[0]
    )
    # separate_xyz_003.Z -> math_071.Value
    erode_1.links.new(
        erode_1.nodes["Separate XYZ.003"].outputs[2],
        erode_1.nodes["Math.071"].inputs[0]
    )
    # separate_xyz_004.Z -> math_071.Value
    erode_1.links.new(
        erode_1.nodes["Separate XYZ.004"].outputs[2],
        erode_1.nodes["Math.071"].inputs[1]
    )
    # math_071.Value -> math_072.Value
    erode_1.links.new(
        erode_1.nodes["Math.071"].outputs[0],
        erode_1.nodes["Math.072"].inputs[1]
    )
    # math_072.Value -> math_073.Value
    erode_1.links.new(
        erode_1.nodes["Math.072"].outputs[0],
        erode_1.nodes["Math.073"].inputs[0]
    )
    # math_073.Value -> tilt.Value
    erode_1.links.new(
        erode_1.nodes["Math.073"].outputs[0],
        erode_1.nodes["tilt"].inputs[0]
    )
    # group_input.capacity -> math_074.Value
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[4],
        erode_1.nodes["Math.074"].inputs[0]
    )
    # tilt.Value -> math_074.Value
    erode_1.links.new(
        erode_1.nodes["tilt"].outputs[0],
        erode_1.nodes["Math.074"].inputs[1]
    )
    # math_074.Value -> math_075.Value
    erode_1.links.new(
        erode_1.nodes["Math.074"].outputs[0],
        erode_1.nodes["Math.075"].inputs[0]
    )
    # named_attribute_002.Attribute -> math_075.Value
    erode_1.links.new(
        erode_1.nodes["Named Attribute.002"].outputs[0],
        erode_1.nodes["Math.075"].inputs[1]
    )
    # math_075.Value -> carry.Value
    erode_1.links.new(
        erode_1.nodes["Math.075"].outputs[0],
        erode_1.nodes["carry"].inputs[0]
    )
    # water.Attribute -> carry.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["carry"].inputs[1]
    )
    # carry.Value -> compare.A
    erode_1.links.new(
        erode_1.nodes["carry"].outputs[0],
        erode_1.nodes["Compare"].inputs[0]
    )
    # sediment.Attribute -> compare.B
    erode_1.links.new(
        erode_1.nodes["sediment"].outputs[0],
        erode_1.nodes["Compare"].inputs[1]
    )
    # compare.Result -> switch.Switch
    erode_1.links.new(
        erode_1.nodes["Compare"].outputs[0],
        erode_1.nodes["Switch"].inputs[0]
    )
    # group_input.deposition -> switch.False
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[6],
        erode_1.nodes["Switch"].inputs[1]
    )
    # group_input.erosion -> switch.True
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[5],
        erode_1.nodes["Switch"].inputs[2]
    )
    # carry.Value -> math_076.Value
    erode_1.links.new(
        erode_1.nodes["carry"].outputs[0],
        erode_1.nodes["Math.076"].inputs[0]
    )
    # sediment.Attribute -> math_076.Value
    erode_1.links.new(
        erode_1.nodes["sediment"].outputs[0],
        erode_1.nodes["Math.076"].inputs[1]
    )
    # switch.Output -> taken.Value
    erode_1.links.new(
        erode_1.nodes["Switch"].outputs[0],
        erode_1.nodes["taken"].inputs[0]
    )
    # math_076.Value -> taken.Value
    erode_1.links.new(
        erode_1.nodes["Math.076"].outputs[0],
        erode_1.nodes["taken"].inputs[1]
    )
    # moving.Geometry -> e.Geometry
    erode_1.links.new(
        erode_1.nodes["moving"].outputs[0],
        erode_1.nodes["e"].inputs[0]
    )
    # taken.Value -> e.taken
    erode_1.links.new(
        erode_1.nodes["taken"].outputs[0],
        erode_1.nodes["e"].inputs[2]
    )
    # e.taken -> math_077.Value
    erode_1.links.new(
        erode_1.nodes["e"].outputs[2],
        erode_1.nodes["Math.077"].inputs[0]
    )
    # math_077.Value -> combine_xyz_001.Z
    erode_1.links.new(
        erode_1.nodes["Math.077"].outputs[0],
        erode_1.nodes["Combine XYZ.001"].inputs[2]
    )
    # e.Geometry -> set_position.Geometry
    erode_1.links.new(
        erode_1.nodes["e"].outputs[0],
        erode_1.nodes["Set Position"].inputs[0]
    )
    # combine_xyz_001.Vector -> set_position.Offset
    erode_1.links.new(
        erode_1.nodes["Combine XYZ.001"].outputs[0],
        erode_1.nodes["Set Position"].inputs[3]
    )
    # sediment.Attribute -> math_078.Value
    erode_1.links.new(
        erode_1.nodes["sediment"].outputs[0],
        erode_1.nodes["Math.078"].inputs[0]
    )
    # e.taken -> math_078.Value
    erode_1.links.new(
        erode_1.nodes["e"].outputs[2],
        erode_1.nodes["Math.078"].inputs[1]
    )
    # set_position.Geometry -> store_named_attribute_003.Geometry
    erode_1.links.new(
        erode_1.nodes["Set Position"].outputs[0],
        erode_1.nodes["Store Named Attribute.003"].inputs[0]
    )
    # math_078.Value -> store_named_attribute_003.Value
    erode_1.links.new(
        erode_1.nodes["Math.078"].outputs[0],
        erode_1.nodes["Store Named Attribute.003"].inputs[3]
    )
    # group_input.evaporation -> math_079.Value
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[3],
        erode_1.nodes["Math.079"].inputs[0]
    )
    # dt.Value -> math_079.Value
    erode_1.links.new(
        erode_1.nodes["dt"].outputs[0],
        erode_1.nodes["Math.079"].inputs[1]
    )
    # math_079.Value -> math_080.Value
    erode_1.links.new(
        erode_1.nodes["Math.079"].outputs[0],
        erode_1.nodes["Math.080"].inputs[1]
    )
    # water.Attribute -> math_081.Value
    erode_1.links.new(
        erode_1.nodes["water"].outputs[0],
        erode_1.nodes["Math.081"].inputs[0]
    )
    # math_080.Value -> math_081.Value
    erode_1.links.new(
        erode_1.nodes["Math.080"].outputs[0],
        erode_1.nodes["Math.081"].inputs[1]
    )
    # store_named_attribute_003.Geometry -> settled.Geometry
    erode_1.links.new(
        erode_1.nodes["Store Named Attribute.003"].outputs[0],
        erode_1.nodes["settled"].inputs[0]
    )
    # math_081.Value -> settled.Value
    erode_1.links.new(
        erode_1.nodes["Math.081"].outputs[0],
        erode_1.nodes["settled"].inputs[3]
    )
    # group_input.slope -> t.Value
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[8],
        erode_1.nodes["t"].inputs[0]
    )
    # l.Value -> t.Value
    erode_1.links.new(
        erode_1.nodes["l"].outputs[0],
        erode_1.nodes["t"].inputs[1]
    )
    # settled.Geometry -> group_008.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.008"].inputs[0]
    )
    # n.Value -> group_008.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.008"].inputs[3]
    )
    # t.Value -> group_008.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.008"].inputs[4]
    )
    # settled.Geometry -> group_009.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.009"].inputs[0]
    )
    # n.Value -> group_009.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.009"].inputs[3]
    )
    # t.Value -> group_009.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.009"].inputs[4]
    )
    # group_008.Float -> math_082.Value
    erode_1.links.new(
        erode_1.nodes["Group.008"].outputs[0],
        erode_1.nodes["Math.082"].inputs[0]
    )
    # group_009.Float -> math_082.Value
    erode_1.links.new(
        erode_1.nodes["Group.009"].outputs[0],
        erode_1.nodes["Math.082"].inputs[1]
    )
    # settled.Geometry -> group_010.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.010"].inputs[0]
    )
    # n.Value -> group_010.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.010"].inputs[3]
    )
    # t.Value -> group_010.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.010"].inputs[4]
    )
    # math_082.Value -> math_083.Value
    erode_1.links.new(
        erode_1.nodes["Math.082"].outputs[0],
        erode_1.nodes["Math.083"].inputs[0]
    )
    # group_010.Float -> math_083.Value
    erode_1.links.new(
        erode_1.nodes["Group.010"].outputs[0],
        erode_1.nodes["Math.083"].inputs[1]
    )
    # settled.Geometry -> group_011.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.011"].inputs[0]
    )
    # n.Value -> group_011.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.011"].inputs[3]
    )
    # t.Value -> group_011.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.011"].inputs[4]
    )
    # math_083.Value -> math_084.Value
    erode_1.links.new(
        erode_1.nodes["Math.083"].outputs[0],
        erode_1.nodes["Math.084"].inputs[0]
    )
    # group_011.Float -> math_084.Value
    erode_1.links.new(
        erode_1.nodes["Group.011"].outputs[0],
        erode_1.nodes["Math.084"].inputs[1]
    )
    # settled.Geometry -> group_012.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.012"].inputs[0]
    )
    # n.Value -> group_012.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.012"].inputs[3]
    )
    # t.Value -> group_012.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.012"].inputs[4]
    )
    # math_084.Value -> math_085.Value
    erode_1.links.new(
        erode_1.nodes["Math.084"].outputs[0],
        erode_1.nodes["Math.085"].inputs[0]
    )
    # group_012.Float -> math_085.Value
    erode_1.links.new(
        erode_1.nodes["Group.012"].outputs[0],
        erode_1.nodes["Math.085"].inputs[1]
    )
    # settled.Geometry -> group_013.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.013"].inputs[0]
    )
    # n.Value -> group_013.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.013"].inputs[3]
    )
    # t.Value -> group_013.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.013"].inputs[4]
    )
    # math_085.Value -> math_086.Value
    erode_1.links.new(
        erode_1.nodes["Math.085"].outputs[0],
        erode_1.nodes["Math.086"].inputs[0]
    )
    # group_013.Float -> math_086.Value
    erode_1.links.new(
        erode_1.nodes["Group.013"].outputs[0],
        erode_1.nodes["Math.086"].inputs[1]
    )
    # settled.Geometry -> group_014.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.014"].inputs[0]
    )
    # n.Value -> group_014.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.014"].inputs[3]
    )
    # t.Value -> group_014.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.014"].inputs[4]
    )
    # math_086.Value -> math_087.Value
    erode_1.links.new(
        erode_1.nodes["Math.086"].outputs[0],
        erode_1.nodes["Math.087"].inputs[0]
    )
    # group_014.Float -> math_087.Value
    erode_1.links.new(
        erode_1.nodes["Group.014"].outputs[0],
        erode_1.nodes["Math.087"].inputs[1]
    )
    # settled.Geometry -> group_015.grid
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["Group.015"].inputs[0]
    )
    # n.Value -> group_015.n
    erode_1.links.new(
        erode_1.nodes["n"].outputs[0],
        erode_1.nodes["Group.015"].inputs[3]
    )
    # t.Value -> group_015.talus
    erode_1.links.new(
        erode_1.nodes["t"].outputs[0],
        erode_1.nodes["Group.015"].inputs[4]
    )
    # math_087.Value -> fall.Value
    erode_1.links.new(
        erode_1.nodes["Math.087"].outputs[0],
        erode_1.nodes["fall"].inputs[0]
    )
    # group_015.Float -> fall.Value
    erode_1.links.new(
        erode_1.nodes["Group.015"].outputs[0],
        erode_1.nodes["fall"].inputs[1]
    )
    # fall.Value -> math_088.Value
    erode_1.links.new(
        erode_1.nodes["fall"].outputs[0],
        erode_1.nodes["Math.088"].inputs[0]
    )
    # group_input.thermal -> math_088.Value
    erode_1.links.new(
        erode_1.nodes["Group Input"].outputs[9],
        erode_1.nodes["Math.088"].inputs[1]
    )
    # math_088.Value -> combine_xyz_002.Z
    erode_1.links.new(
        erode_1.nodes["Math.088"].outputs[0],
        erode_1.nodes["Combine XYZ.002"].inputs[2]
    )
    # settled.Geometry -> slid.Geometry
    erode_1.links.new(
        erode_1.nodes["settled"].outputs[0],
        erode_1.nodes["slid"].inputs[0]
    )
    # combine_xyz_002.Vector -> slid.Offset
    erode_1.links.new(
        erode_1.nodes["Combine XYZ.002"].outputs[0],
        erode_1.nodes["slid"].inputs[3]
    )
    # out.ground -> group_output.Geometry
    erode_1.links.new(
        erode_1.nodes["out"].outputs[0],
        erode_1.nodes["Group Output"].inputs[0]
    )

    return erode_1


def eroded_hills_2_node_group(node_tree_names: dict[typing.Callable, str]):
    """Initialize eroded hills node group"""
    eroded_hills_2 = bpy.data.node_groups.new(type='GeometryNodeTree', name="eroded hills")

    eroded_hills_2.color_tag = 'NONE'
    eroded_hills_2.description = "A noise terrain on a Grid, eroded"
    eroded_hills_2.default_group_node_width = 140
    eroded_hills_2.show_modifier_manage_panel = True

    # eroded_hills_2 interface

    # Socket Geometry
    geometry_socket = eroded_hills_2.interface.new_socket(name="Geometry", in_out='OUTPUT', socket_type='NodeSocketGeometry')
    geometry_socket.attribute_domain = 'POINT'
    geometry_socket.default_input = 'VALUE'
    geometry_socket.structure_type = 'AUTO'

    # Socket size
    size_socket = eroded_hills_2.interface.new_socket(name="size", in_out='INPUT', socket_type='NodeSocketFloat')
    size_socket.default_value = 4.0
    size_socket.min_value = 0.10000000149011612
    size_socket.max_value = 3.4028234663852886e+38
    size_socket.subtype = 'NONE'
    size_socket.attribute_domain = 'POINT'
    size_socket.default_input = 'VALUE'
    size_socket.structure_type = 'AUTO'

    # Socket resolution
    resolution_socket = eroded_hills_2.interface.new_socket(name="resolution", in_out='INPUT', socket_type='NodeSocketInt')
    resolution_socket.default_value = 128
    resolution_socket.min_value = 2
    resolution_socket.max_value = 2147483647
    resolution_socket.subtype = 'NONE'
    resolution_socket.attribute_domain = 'POINT'
    resolution_socket.default_input = 'VALUE'
    resolution_socket.structure_type = 'AUTO'

    # Socket height
    height_socket = eroded_hills_2.interface.new_socket(name="height", in_out='INPUT', socket_type='NodeSocketFloat')
    height_socket.default_value = 1.2000000476837158
    height_socket.min_value = 0.0
    height_socket.max_value = 3.4028234663852886e+38
    height_socket.subtype = 'NONE'
    height_socket.attribute_domain = 'POINT'
    height_socket.default_input = 'VALUE'
    height_socket.structure_type = 'AUTO'

    # Socket iterations
    iterations_socket = eroded_hills_2.interface.new_socket(name="iterations", in_out='INPUT', socket_type='NodeSocketInt')
    iterations_socket.default_value = 50
    iterations_socket.min_value = 0
    iterations_socket.max_value = 2147483647
    iterations_socket.subtype = 'NONE'
    iterations_socket.attribute_domain = 'POINT'
    iterations_socket.default_input = 'VALUE'
    iterations_socket.structure_type = 'AUTO'

    # Initialize eroded_hills_2 nodes

    # Node Group Input
    group_input = eroded_hills_2.nodes.new("NodeGroupInput")
    group_input.name = "Group Input"
    group_input.show_options = True

    # Node Group Output
    group_output = eroded_hills_2.nodes.new("NodeGroupOutput")
    group_output.name = "Group Output"
    group_output.show_options = True
    group_output.is_active_output = True

    # Node Position
    position = eroded_hills_2.nodes.new("GeometryNodeInputPosition")
    position.name = "Position"
    position.show_options = True

    # Node hills
    hills = eroded_hills_2.nodes.new("ShaderNodeTexNoise")
    hills.name = "hills"
    hills.show_options = True
    hills.noise_dimensions = '3D'
    hills.noise_type = 'FBM'
    hills.normalize = True
    # Scale
    hills.inputs[2].default_value = 0.6000000238418579
    # Detail
    hills.inputs[3].default_value = 6.0
    # Roughness
    hills.inputs[4].default_value = 0.550000011920929
    # Lacunarity
    hills.inputs[5].default_value = 2.0
    # Distortion
    hills.inputs[8].default_value = 0.0

    # Node Grid
    grid = eroded_hills_2.nodes.new("GeometryNodeMeshGrid")
    grid.name = "Grid"
    grid.show_options = True

    # Node Math
    math = eroded_hills_2.nodes.new("ShaderNodeMath")
    math.name = "Math"
    math.show_options = True
    math.operation = 'SUBTRACT'
    math.use_clamp = False
    # Value_001
    math.inputs[1].default_value = 0.5

    # Node Math.001
    math_001 = eroded_hills_2.nodes.new("ShaderNodeMath")
    math_001.name = "Math.001"
    math_001.show_options = True
    math_001.operation = 'MULTIPLY'
    math_001.use_clamp = False

    # Node Math.002
    math_002 = eroded_hills_2.nodes.new("ShaderNodeMath")
    math_002.name = "Math.002"
    math_002.show_options = True
    math_002.operation = 'MULTIPLY'
    math_002.use_clamp = False
    # Value_001
    math_002.inputs[1].default_value = 2.0

    # Node Combine XYZ
    combine_xyz = eroded_hills_2.nodes.new("ShaderNodeCombineXYZ")
    combine_xyz.name = "Combine XYZ"
    combine_xyz.show_options = True
    # X
    combine_xyz.inputs[0].default_value = 0.0
    # Y
    combine_xyz.inputs[1].default_value = 0.0

    # Node Set Position
    set_position = eroded_hills_2.nodes.new("GeometryNodeSetPosition")
    set_position.name = "Set Position"
    set_position.show_options = True
    # Selection
    set_position.inputs[1].default_value = True
    # Position
    set_position.inputs[2].default_value = (0.0, 0.0, 0.0)

    # Node Group
    group = eroded_hills_2.nodes.new("GeometryNodeGroup")
    group.name = "Group"
    group.show_options = True
    group.node_tree = bpy.data.node_groups[node_tree_names[erode_1_node_group]]
    group.panel_states[0].is_collapsed = False
    # Socket_4
    group.inputs[2].default_value = 0.009999999776482582
    # Socket_5
    group.inputs[3].default_value = 0.5
    # Socket_6
    group.inputs[4].default_value = 10.0
    # Socket_7
    group.inputs[5].default_value = 0.019999999552965164
    # Socket_8
    group.inputs[6].default_value = 0.019999999552965164
    # Socket_9
    group.inputs[7].default_value = 0.25
    # Socket_10
    group.inputs[8].default_value = 1.0
    # Socket_11
    group.inputs[9].default_value = 0.05000000074505806

    # Node Set Shade Smooth
    set_shade_smooth = eroded_hills_2.nodes.new("GeometryNodeSetShadeSmooth")
    set_shade_smooth.name = "Set Shade Smooth"
    set_shade_smooth.show_options = True
    set_shade_smooth.domain = 'FACE'
    # Selection
    set_shade_smooth.inputs[1].default_value = True
    # Shade Smooth
    set_shade_smooth.inputs[2].default_value = True

    # Set locations
    eroded_hills_2.nodes["Group Input"].location = (346.875, 12.958333015441895)
    eroded_hills_2.nodes["Group Output"].location = (1701.875, 122.95833587646484)
    eroded_hills_2.nodes["Position"].location = (-53.125, -275.0416564941406)
    eroded_hills_2.nodes["hills"].location = (136.875, -220.0416717529297)
    eroded_hills_2.nodes["Grid"].location = (549.375, 104.45833587646484)
    eroded_hills_2.nodes["Math"].location = (346.875, -187.0416717529297)
    eroded_hills_2.nodes["Math.001"].location = (549.375, -121.54166412353516)
    eroded_hills_2.nodes["Math.002"].location = (739.375, -88.54166412353516)
    eroded_hills_2.nodes["Combine XYZ"].location = (929.375, -11.541666984558105)
    eroded_hills_2.nodes["Set Position"].location = (1119.375, 112.45833587646484)
    eroded_hills_2.nodes["Group"].location = (1321.875, 78.95833587646484)
    eroded_hills_2.nodes["Set Shade Smooth"].location = (1511.875, 111.95833587646484)

    # Set dimensions
    eroded_hills_2.nodes["Group Input"].width  = 140.0
    eroded_hills_2.nodes["Group Input"].height = 100.0

    eroded_hills_2.nodes["Group Output"].width  = 140.0
    eroded_hills_2.nodes["Group Output"].height = 100.0

    eroded_hills_2.nodes["Position"].width  = 140.0
    eroded_hills_2.nodes["Position"].height = 100.0

    eroded_hills_2.nodes["hills"].width  = 160.0
    eroded_hills_2.nodes["hills"].height = 100.0

    eroded_hills_2.nodes["Grid"].width  = 140.0
    eroded_hills_2.nodes["Grid"].height = 100.0

    eroded_hills_2.nodes["Math"].width  = 140.0
    eroded_hills_2.nodes["Math"].height = 100.0

    eroded_hills_2.nodes["Math.001"].width  = 140.0
    eroded_hills_2.nodes["Math.001"].height = 100.0

    eroded_hills_2.nodes["Math.002"].width  = 140.0
    eroded_hills_2.nodes["Math.002"].height = 100.0

    eroded_hills_2.nodes["Combine XYZ"].width  = 140.0
    eroded_hills_2.nodes["Combine XYZ"].height = 100.0

    eroded_hills_2.nodes["Set Position"].width  = 140.0
    eroded_hills_2.nodes["Set Position"].height = 100.0

    eroded_hills_2.nodes["Group"].width  = 140.0
    eroded_hills_2.nodes["Group"].height = 100.0

    eroded_hills_2.nodes["Set Shade Smooth"].width  = 140.0
    eroded_hills_2.nodes["Set Shade Smooth"].height = 100.0


    # Initialize eroded_hills_2 links

    # position.Position -> hills.Vector
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Position"].outputs[0],
        eroded_hills_2.nodes["hills"].inputs[0]
    )
    # group_input.size -> grid.Size X
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group Input"].outputs[0],
        eroded_hills_2.nodes["Grid"].inputs[0]
    )
    # group_input.size -> grid.Size Y
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group Input"].outputs[0],
        eroded_hills_2.nodes["Grid"].inputs[1]
    )
    # group_input.resolution -> grid.Vertices X
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group Input"].outputs[1],
        eroded_hills_2.nodes["Grid"].inputs[2]
    )
    # group_input.resolution -> grid.Vertices Y
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group Input"].outputs[1],
        eroded_hills_2.nodes["Grid"].inputs[3]
    )
    # hills.Factor -> math.Value
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["hills"].outputs[0],
        eroded_hills_2.nodes["Math"].inputs[0]
    )
    # math.Value -> math_001.Value
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Math"].outputs[0],
        eroded_hills_2.nodes["Math.001"].inputs[0]
    )
    # group_input.height -> math_001.Value
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group Input"].outputs[2],
        eroded_hills_2.nodes["Math.001"].inputs[1]
    )
    # math_001.Value -> math_002.Value
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Math.001"].outputs[0],
        eroded_hills_2.nodes["Math.002"].inputs[0]
    )
    # math_002.Value -> combine_xyz.Z
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Math.002"].outputs[0],
        eroded_hills_2.nodes["Combine XYZ"].inputs[2]
    )
    # grid.Mesh -> set_position.Geometry
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Grid"].outputs[0],
        eroded_hills_2.nodes["Set Position"].inputs[0]
    )
    # combine_xyz.Vector -> set_position.Offset
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Combine XYZ"].outputs[0],
        eroded_hills_2.nodes["Set Position"].inputs[3]
    )
    # set_position.Geometry -> group.terrain
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Set Position"].outputs[0],
        eroded_hills_2.nodes["Group"].inputs[0]
    )
    # group_input.iterations -> group.iterations
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group Input"].outputs[3],
        eroded_hills_2.nodes["Group"].inputs[1]
    )
    # group.Geometry -> set_shade_smooth.Mesh
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Group"].outputs[0],
        eroded_hills_2.nodes["Set Shade Smooth"].inputs[0]
    )
    # set_shade_smooth.Mesh -> group_output.Geometry
    eroded_hills_2.links.new(
        eroded_hills_2.nodes["Set Shade Smooth"].outputs[0],
        eroded_hills_2.nodes["Group Output"].inputs[0]
    )

    return eroded_hills_2
