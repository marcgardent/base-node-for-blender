import math

from nodebpy import TreeBuilder
from nodebpy import geometry as g

with TreeBuilder("tuple tiles") as tree:
    count = tree.inputs.integer("count", 14, min_value=2)
    phase = tree.inputs.float("phase", 0.0, min_value=0.0, max_value=1.0)
    geometry = tree.outputs.geometry("Geometry")

    math_1 = g.Math.truncated_modulo(
        g.Math.truncated_modulo(g.Index(), count).o.value
        + (g.Index().o.index / count).floor(),
        4.0,
    )
    position = g.Position().o.position
    vector_math = g.CombineXYZ(x=position.x, y=position.y).o.vector.length()
    index_switch = g.IndexSwitch.color(
        math_1,
        (
            (1.0, 0.3, 0.04, 1.0),
            (0.02, 0.5, 0.75, 1.0),
            (1.0, 0.72, 0.06, 1.0),
            (0.75, 0.06, 0.24, 1.0),
        ),
    )
    (
        g.Grid(vertices_x=count, vertices_y=count, size_x=3.9, size_y=3.9)
        >> g.StoreNamedAttribute.point.color(
            name="tint",
            value=(vector_math * 0.42 - 0.1)
            .clamp()
            .mix.color(index_switch, (0.04, 0.05, 0.08, 1.0)),
        )
        >> g.SetPosition(
            offset=g.CombineXYZ(z=(phase * math.tau - vector_math * 2.6).sin() * 0.12)
        )
        >> g.InstanceOnPoints(
            instance=g.Cube(),
            scale=(vector_math < 1.15).switch.vector(
                (0.24, 0.24, 0.08), (0.2, 0.2, 0.5)
            ),
        )
        >> g.RealizeInstances()
        >> g.SetMaterial(material=None)
        >> geometry
    )
