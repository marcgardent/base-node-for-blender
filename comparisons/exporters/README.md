# Base Node `.bn` vs node-tree exporters

Two `.bn` files from the Base Node repository were built in Blender with the Base Node add-on. The tree they make was then exported with four other add-ons and one Python library, each through its own code and its default settings.

- Blender 5.3.0, Base Node 1.1.0
- Tree Clipper 0.1.12 (https://github.com/Algebraic-UG/tree_clipper, commit 4fd80ec): plain JSON, indent 4, sub-trees included, and its compressed string
- Node Runner 1.4.1 (https://github.com/Noah4ever/node_runner, commit 50205f3): JSON, AI JSON, XML and hash, all nodes selected
- Code2node 1.0.0 (https://github.com/Zoophish/code2node, commit c6ff1cd): `.nodes`, not verbose, one file holding every tree
- NodeToPython 4.3.0 (https://github.com/BrendanParmer/NodeToPython, commit 8515dd0): the Python script that rebuilds the tree, default settings (its Add-on mode, without the operator that wraps the script)
- nodebpy 530.0.3 (https://github.com/BradyAJohnston/nodebpy, from PyPI): `nodebpy.export.to_python()`, default settings, formatted by ruff 0.17.6. Unlike the others, nodebpy is also a library to write trees by hand: see [`../authoring/`](../authoring/)

[`reply-to-review.md`](reply-to-review.md) is the answer to the review of Base Node on extensions.blender.org that these files support.

## `tuple_tiles/`

[`tuple_tiles.bn`](tuple_tiles/tuple_tiles.bn) (https://github.com/marcgardent/base-node-for-blender/blob/main/examples/tuple_tiles.bn) builds 1 tree of 33 nodes and 39 links.

| File | Lines | Characters |
|---|---|---|
| `tuple_tiles.bn` | 28 | 1,408 |
| `tuple_tiles.nodebpy.py` | 47 | 1,513 |
| `tuple_tiles.code2node.nodes` | 242 | 5,937 |
| `tuple_tiles.nodetopython.py` | 667 | 24,177 |
| `tuple_tiles.noderunner.ai.json` | 640 | 11,225 |
| `tuple_tiles.noderunner.json` | 1,705 | 38,662 |
| `tuple_tiles.noderunner.xml` | 1,706 | 69,777 |
| `tuple_tiles.treeclipper.json` | 4,730 | 282,672 |
| `tuple_tiles.noderunner.hash.txt` | 1 | 2,183 |
| `tuple_tiles.treeclipper.txt` | 1 | 6,281 |

`tuple_tiles.from_nodes.bn` is the same tree read back as `.bn` by Base Node: the round trip. Its `SetMaterial()` has no material because the material `TupleTiles` was not in the test file.

## `erosion/`

[`erosion.bn`](erosion/erosion.bn) (https://github.com/marcgardent/base-node-for-blender/blob/main/examples/erosion.bn) builds 5 node groups that call each other: 282 nodes and 507 links, with a Repeat zone.

| File | Lines | Characters |
|---|---|---|
| `erosion.bn` | 162 | 7,879 |
| `erosion.nodebpy.py` | 376 | 14,688 |
| `erosion.code2node.nodes` | 4,411 | 105,516 |
| `erosion.nodetopython.py` | 6,450 | 219,782 |
| `erosion.treeclipper.json` | 40,589 | 2,400,139 |
| `erosion.noderunner.ai.json` | 57,094 | 2,232,771 |
| `erosion.noderunner.json` | 57,562 | 2,130,691 |
| `erosion.noderunner.xml` | 57,563 | 3,178,475 |
| `erosion.noderunner.hash.txt` | 1 | 14,116 |
| `erosion.treeclipper.txt` | 1 | 37,321 |

nodebpy writes each of the 4 inner groups as a Python class.

Node Runner writes a group's whole tree again inside every node that calls it, 43 copies here (nested calls included).

## Run it again

Clone the four add-ons and install nodebpy next to [`export.py`](export.py) (the commands are at its top), install Base Node in Blender (https://blender.basenode.ludopant.com/), then:

```bash
blender -b --python export.py -- /path/to/tuple_tiles.bn /path/to/output
```

`export.py` enables Base Node by its id as installed from https://blender.basenode.ludopant.com/extensions/index.json (`bl_ext.basenode_ludopant_com.base_node`). Change that line if your repository has another name.
