"""tuple_tiles.bn written by hand with geonodes (https://github.com/al1brn/geonodes)."""
from geonodes import *


@modifier("tuple tiles")
def tuple_tiles():
    count = Integer(14, "count", 2)
    phase = Float(0.0, "phase", 0.0, 1.0)

    p = nd.position
    # A checker of cells, by the index of each point of the Grid
    cell = Float(nd.index).modulo(count) + gnmath.floor(nd.index / count)
    r = Vector((p.x, p.y, 0.0)).length()
    # Four colours: a Color Index Switch
    tint = Color.IndexSwitch(
        (1.0, 0.3, 0.04, 1.0),
        (0.02, 0.5, 0.75, 1.0),
        (1.0, 0.72, 0.06, 1.0),
        (0.75, 0.06, 0.24, 1.0),
        index=cell.modulo(4.0),
    )
    # Darker towards the rim: a Color Mix
    shade = Color.Mix(tint, (0.04, 0.05, 0.08, 1.0), factor=(r * 0.42 - 0.1).clamp())
    # Tall in the middle, flat around: a Vector Switch
    size = Vector.Switch(r < 1.15, (0.24, 0.24, 0.08), (0.2, 0.2, 0.5))
    lift = gnmath.sin(phase * 6.283185 - r * 2.6) * 0.12

    grid = Mesh.Grid(size_x=3.9, size_y=3.9, vertices_x=count, vertices_y=count)
    grid.points.store_named_attribute("tint", shade)
    grid.offset = (0.0, 0.0, lift)
    tiles = grid.instance_on_points(instance=Mesh.Cube(), scale=size).realize()
    tiles.set_material(None)
    tiles.out()


tuple_tiles.build()
