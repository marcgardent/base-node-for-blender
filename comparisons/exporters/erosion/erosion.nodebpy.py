from bpy.types import GeometryNodeTree
from nodebpy import TreeBuilder
from nodebpy import geometry as g
from nodebpy.builder import CustomGeometryGroup


class Neighbour(CustomGeometryGroup):
    _name = "neighbour"

    def _build_group(self, tree: TreeBuilder[GeometryNodeTree]) -> None:
        grid = tree.inputs.geometry("grid")
        v = tree.inputs.float("v", 0.0)
        di = tree.inputs.integer("di", 0)
        dj = tree.inputs.integer("dj", 0)
        n = tree.inputs.integer("n", 0)
        edge = tree.inputs.float("edge", 0.0)
        float = tree.outputs.float("Float")

        math_1 = (g.Index().o.index / n).floor() + di
        math_2 = g.Math.truncated_modulo(g.Index(), n).o.value + dj
        boolean_math = (
            (math_1 >= 0.0)
            & g.Compare.float.less_than(math_1, n)
            & (math_2 >= 0.0)
            & g.Compare.float.less_than(math_2, n)
        )
        (
            boolean_math.switch.float(
                edge, g.SampleIndex.point.float(grid, v, math_1 * n + math_2)
            )
            >> float
        )


class Pipes(CustomGeometryGroup):
    _name = "pipes"

    def _build_group(self, tree: TreeBuilder[GeometryNodeTree]) -> None:
        grid = tree.inputs.geometry("grid")
        n = tree.inputs.integer("n", 0)
        scale = tree.inputs.float("scale", 0.0)
        in_ = tree.outputs.float("in_")
        out = tree.outputs.float("out")
        x = tree.outputs.float("x")
        y = tree.outputs.float("y")

        attribute = g.NamedAttribute.color("flux").o.attribute
        attribute_1 = g.NamedAttribute.color("diagonal flux").o.attribute
        math_1 = (
            attribute.g
            - attribute.r
            + attribute_1.g
            + attribute_1.b
            - attribute_1.r
            - attribute_1.a
        )
        math_2 = (
            attribute.a
            - attribute.b
            + attribute_1.g
            + attribute_1.a
            - attribute_1.r
            - attribute_1.b
        )
        math_3 = (
            attribute.r
            + attribute.g
            + attribute.b
            + attribute.a
            + attribute_1.r
            + attribute_1.g
            + attribute_1.b
        )
        (math_3 + attribute_1.a) * scale >> out
        neighbour = Neighbour(grid=grid, v=attribute.r * scale, di=1, n=n)
        neighbour_1 = Neighbour(grid=grid, v=attribute_1.r * scale, di=1, dj=1, n=n)
        neighbour_2 = Neighbour(grid=grid, v=attribute.b * scale, dj=1, n=n)
        neighbour_3 = Neighbour(grid=grid, v=attribute_1.b * scale, di=-1, dj=1, n=n)
        neighbour_4 = Neighbour(grid=grid, v=attribute.a * scale, dj=-1, n=n)
        neighbour_5 = Neighbour(grid=grid, v=attribute_1.a * scale, di=1, dj=-1, n=n)
        neighbour_6 = Neighbour(grid=grid, v=attribute_1.g * scale, di=-1, dj=-1, n=n)
        math_4 = (
            neighbour_4.o.float
            + neighbour_6
            + neighbour_5
            - neighbour_2
            - neighbour_1
            - neighbour_3
        )
        math_4 + math_2 * scale >> y
        neighbour_7 = Neighbour(grid=grid, v=attribute.g * scale, di=-1, n=n)
        math_5 = (
            neighbour_7.o.float
            + neighbour
            + neighbour_4
            + neighbour_2
            + neighbour_6
            + neighbour_1
            + neighbour_5
        )
        math_5 + neighbour_3 >> in_
        (
            neighbour_7.o.float
            + neighbour_6
            + neighbour_3
            - neighbour
            - neighbour_1
            - neighbour_5
            + math_1 * scale
            >> x
        )


class Slide(CustomGeometryGroup):
    _name = "slide"

    def _build_group(self, tree: TreeBuilder[GeometryNodeTree]) -> None:
        grid = tree.inputs.geometry("grid")
        di = tree.inputs.integer("di", 0)
        dj = tree.inputs.integer("dj", 0)
        n = tree.inputs.integer("n", 0)
        talus = tree.inputs.float("talus", 0.0)
        float = tree.outputs.float("Float")

        math_1 = talus * g.CombineXYZ(x=di, y=dj).o.vector.length()
        position = g.Position().o.position
        neighbour = Neighbour(
            grid=grid, v=position.z, di=di, dj=dj, n=n, edge=position.z
        )
        (
            (neighbour.o.float - position.z - math_1).max(0.0)
            - (position.z - neighbour - math_1).max(0.0)
            >> float
        )


class Erode(CustomGeometryGroup):
    _name = "erode"
    _tree_properties = {
        "description": "Erodes a square Grid: rain, flow through pipes, sediment"
    }

    def _build_group(self, tree: TreeBuilder[GeometryNodeTree]) -> None:
        terrain = tree.inputs.geometry("terrain")
        iterations = tree.inputs.integer("iterations", 50, min_value=0)
        rain = tree.inputs.float("rain", 0.01, min_value=0.0)
        evaporation = tree.inputs.float("evaporation", 0.5, min_value=0.0)
        capacity = tree.inputs.float("capacity", 10.0, min_value=0.0)
        erosion = tree.inputs.float("erosion", 0.02, min_value=0.0, max_value=1.0)
        deposition = tree.inputs.float("deposition", 0.02, min_value=0.0, max_value=1.0)
        courant = tree.inputs.float("courant", 0.25, min_value=0.0, max_value=0.6)
        with tree.inputs.panel("Thermal"):
            slope = tree.inputs.float("slope", 1.0, min_value=0.0)
            thermal = tree.inputs.float("thermal", 0.05, min_value=0.0, max_value=0.1)
        geometry = tree.outputs.geometry("Geometry")

        repeat_zone = g.RepeatZone(iterations)
        ground = repeat_zone.items.geometry(terrain, "ground")
        attribute = g.NamedAttribute.color("flux").o.attribute
        bounding_box = g.BoundingBox(terrain)
        attribute_1 = g.NamedAttribute.color("diagonal flux").o.attribute
        math_1 = (
            g.Math.square_root(g.DomainSize(terrain).o.point_count).o.value + 0.5
        ).floor()
        math_2 = (bounding_box.o.max.x - bounding_box.o.min.x) / (math_1 - 1.0)
        math_3 = courant * (math_2 / 9.81).sqrt()
        named_attribute = g.NamedAttribute.float("sediment")
        named_attribute_1 = g.NamedAttribute.float("water")
        store_named_attribute = g.StoreNamedAttribute.point.float(
            ground.current,
            name="water",
            value=named_attribute_1.o.attribute + rain * math_3,
        )
        with g.Frame("Flow").props(color="#008080"):
            math_4 = math_3 * 9.81 * math_2
            math_5 = math_4 / g.Math.square_root(2.0)
            math_6 = g.Position().o.position.z + named_attribute_1.o.attribute
            math_7 = math_4 * (
                math_6
                - Neighbour(
                    grid=store_named_attribute, v=math_6, di=-1, n=math_1, edge=math_6
                )
            )
            math_8 = math_4 * (
                math_6
                - Neighbour(
                    grid=store_named_attribute, v=math_6, di=1, n=math_1, edge=math_6
                )
            )
            math_9 = math_4 * (
                math_6
                - Neighbour(
                    grid=store_named_attribute, v=math_6, dj=-1, n=math_1, edge=math_6
                )
            )
            math_10 = math_4 * (
                math_6
                - Neighbour(
                    grid=store_named_attribute, v=math_6, dj=1, n=math_1, edge=math_6
                )
            )
            math_11 = math_6 - Neighbour(
                grid=store_named_attribute,
                v=math_6,
                di=-1,
                dj=-1,
                n=math_1,
                edge=math_6,
            )
            math_12 = math_6 - Neighbour(
                grid=store_named_attribute, v=math_6, di=1, dj=1, n=math_1, edge=math_6
            )
            math_13 = math_6 - Neighbour(
                grid=store_named_attribute, v=math_6, di=1, dj=-1, n=math_1, edge=math_6
            )
            math_14 = math_6 - Neighbour(
                grid=store_named_attribute, v=math_6, di=-1, dj=1, n=math_1, edge=math_6
            )
            math_15 = (attribute.b + math_9).max(0.0)
            math_16 = (attribute_1.r + math_5 * math_11).max(0.0)
            math_17 = (attribute_1.b + math_5 * math_13).max(0.0)
            math_18 = (attribute.r + math_7).max(0.0)
            math_19 = (attribute.g + math_8).max(0.0)
            math_20 = (attribute.a + math_10).max(0.0)
            math_21 = (attribute_1.a + math_5 * math_14).max(0.0)
            math_22 = (attribute_1.g + math_5 * math_12).max(0.0)
            math_23 = (
                math_18
                + math_19
                + math_15
                + math_20
                + math_16
                + math_22
                + math_17
                + math_21
            ) * math_3 + 0.000001
            math_24 = (named_attribute_1.o.attribute * math_2 * math_2 / math_23).min(
                1.0
            )
            combine_color = g.CombineColor(
                red=math_18 * math_24,
                green=math_19 * math_24,
                blue=math_15 * math_24,
                alpha=math_20 * math_24,
            )
            combine_color_1 = g.CombineColor(
                red=math_16 * math_24,
                green=math_22 * math_24,
                blue=math_17 * math_24,
                alpha=math_21 * math_24,
            )
            capture = g.CaptureAttribute.point(geometry=store_named_attribute)
            sides = capture.items.color(combine_color, "sides")
            diagonals = capture.items.color(combine_color_1, "diagonals")
            store_named_attribute_1 = (
                capture.o.geometry
                >> g.StoreNamedAttribute.point.color(name="flux", value=sides.output)
                >> g.StoreNamedAttribute.point.color(
                    name="diagonal flux", value=diagonals.output
                )
            )
        with g.Frame("Water, sediment and velocity").props(color="#3A7BD5"):
            math_25 = (
                named_attribute.o.attribute
                * math_3
                / (named_attribute_1.o.attribute * math_2 * math_2).max(0.000000001)
            )
            pipes = Pipes(grid=store_named_attribute_1, n=math_1, scale=math_25)
            pipes_1 = Pipes(grid=store_named_attribute_1, n=math_1, scale=1.0)
            math_26 = named_attribute_1.o.attribute + math_3 * (
                pipes_1.o.in_ - pipes_1.o.out
            ) / (math_2 * math_2)
            math_27 = math_26.max(0.0)
            math_28 = (
                g.CombineXYZ(x=pipes_1.o.x, y=pipes_1.o.y).o.vector.length()
                * 0.5
                / (
                    math_2
                    * ((named_attribute_1.o.attribute + math_27) * 0.5).max(0.001)
                )
            )
            store_named_attribute_2 = (
                g.StoreNamedAttribute.point.float(
                    store_named_attribute_1,
                    name="sediment",
                    value=named_attribute.o.attribute + pipes.o.in_ - pipes.o.out,
                )
                >> g.StoreNamedAttribute.point.float(name="speed", value=math_28)
                >> g.StoreNamedAttribute.point.float(name="water", value=math_27)
            )
        with g.Frame("Erosion and deposition").props(color="#CD853F"):
            math_29 = (
                capacity
                * (1.0 - g.Normal().o.normal.z * g.Normal().o.normal.z).sqrt().max(0.05)
                * g.NamedAttribute.float("speed").o.attribute
            )
            math_30 = math_29 * named_attribute_1.o.attribute
            math_31 = (math_30 > named_attribute.o.attribute).switch.float(
                deposition, erosion
            ) * (math_30 - named_attribute.o.attribute)
            capture_1 = g.CaptureAttribute.point(geometry=store_named_attribute_2)
            taken = capture_1.items.float(math_31, "taken")
            store_named_attribute_3 = (
                capture_1.o.geometry
                >> g.SetPosition(offset=g.CombineXYZ(z=taken.output * -1.0))
                >> g.StoreNamedAttribute.point.float(
                    name="sediment", value=named_attribute.o.attribute + taken.output
                )
                >> g.StoreNamedAttribute.point.float(
                    name="water",
                    value=named_attribute_1.o.attribute * (1.0 - evaporation * math_3),
                )
            )
        with g.Frame("Thermal erosion").props(color="#708090"):
            math_32 = slope * math_2
            math_33 = Slide(
                grid=store_named_attribute_3, di=-1, n=math_1, talus=math_32
            ).o.float + Slide(
                grid=store_named_attribute_3, di=1, n=math_1, talus=math_32
            )
            math_34 = (
                math_33
                + Slide(grid=store_named_attribute_3, dj=-1, n=math_1, talus=math_32)
                + Slide(grid=store_named_attribute_3, dj=1, n=math_1, talus=math_32)
            )
            math_35 = (
                math_34
                + Slide(
                    grid=store_named_attribute_3, di=-1, dj=-1, n=math_1, talus=math_32
                )
                + Slide(
                    grid=store_named_attribute_3, di=1, dj=1, n=math_1, talus=math_32
                )
            )
            math_36 = (
                math_35
                + Slide(
                    grid=store_named_attribute_3, di=1, dj=-1, n=math_1, talus=math_32
                )
                + Slide(
                    grid=store_named_attribute_3, di=-1, dj=1, n=math_1, talus=math_32
                )
            )
            set_position = g.SetPosition(
                geometry=store_named_attribute_3,
                offset=g.CombineXYZ(z=math_36 * thermal),
            )
        set_position >> ground.next

        ground.result >> geometry


with TreeBuilder("eroded hills") as tree:
    size = tree.inputs.float("size", 4.0, min_value=0.1)
    resolution = tree.inputs.integer("resolution", 128, min_value=2)
    height = tree.inputs.float("height", 1.2, min_value=0.0)
    iterations = tree.inputs.integer("iterations", 50, min_value=0)
    geometry = tree.outputs.geometry("Geometry")

    math_1 = (
        g.NoiseTexture(
            vector=g.Position(), scale=0.6, detail=6.0, roughness=0.55
        ).o.factor
        - 0.5
    )
    set_position = g.SetPosition(
        geometry=g.Grid(
            size_x=size, size_y=size, vertices_x=resolution, vertices_y=resolution
        ),
        offset=g.CombineXYZ(z=math_1 * height * 2.0),
    )
    (
        Erode(terrain=set_position, iterations=iterations)
        >> g.SetShadeSmooth.face()
        >> geometry
    )
