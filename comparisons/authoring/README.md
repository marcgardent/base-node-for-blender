# Base Node `.bn` vs Python authoring libraries

Some libraries let you write a node tree in Python: you call one function or class for each node, and Blender builds the tree when the script runs. They do the same job as `.bn`, but in Python. This folder sets two of them beside `.bn`, on the same tree, [`tuple_tiles.bn`](../exporters/tuple_tiles/tuple_tiles.bn).

- Blender 5.3.0, Base Node 1.1.0
- nodebpy 530.0.3 (https://github.com/BradyAJohnston/nodebpy, from PyPI)
- geonodes 5.3.0 (https://github.com/al1brn/geonodes, commit 8d5ef64)

## The same tree, three ways

| File | Lines | Characters | Written by |
|---|---|---|---|
| [`tuple_tiles.bn`](../exporters/tuple_tiles/tuple_tiles.bn) | 28 | 1,408 | hand, with its comments |
| [`tuple_tiles.geonodes.py`](tuple_tiles.geonodes.py) | 36 | 1,303 | hand, from the `.bn`, with its comments |
| [`tuple_tiles.nodebpy.py`](../exporters/tuple_tiles/tuple_tiles.nodebpy.py) | 47 | 1,513 | nodebpy's `to_python()`, from the tree the `.bn` builds |

The geonodes script builds 34 nodes and 40 links, where `.bn` builds 33 and 39: geonodes adds a Separate XYZ for `p.y`. [`tuple_tiles.geonodes.from_nodes.bn`](tuple_tiles.geonodes.from_nodes.bn) is that tree read back by Base Node. It is the same as `tuple_tiles.bn` except for that one node, and except for the tree's description, which geonodes sets to `GEONODES`. Base Node writes that description as the graph's docstring. The `.bn` is 28 lines with its comments. Read back from the geonodes tree it is 26, because the comments and the local names (`cell`, `tint`, `size`, `lift`) do not live in the tree that geonodes builds.

nodebpy also reads trees back as Python, so the tree built by `tuple_tiles.bn` can be compared with its exports, in [`../exporters/`](../exporters/). The structure is kept: rebuilt from that code, the tree has the same 33 nodes and 39 links, and exporting it again gives the same code. Its local names are new ones (`math_1`, `vector_math`), and the comments and the tree description are gone.

## What each project is

| | nodebpy | geonodes | Base Node |
|---|---|---|---|
| Form | Python library | Python module | Language with its own text format (`.bn`) and a Blender add-on |
| Tree kinds | Geometry, shader, compositor | Geometry, shader | Geometry, shader, compositor |
| Tree → text | Yes: `to_python()` | No | Yes |
| Text → tree | Runs the script in Blender | Runs the script in Blender | Reads the text, without running code |
| Blender versions | One release per Blender version, CI on 5.2 to 5.4 | One core package per Blender minor version (`core_5_2`, `core_5_3`) | One add-on for 4.5, 5.2 and 5.3 |
| Install | `pip install nodebpy`, or a wheel bundled in an add-on | Copy the folder into `scripts/modules` | Extension repository https://blender.basenode.ludopant.com/ |
| Add-on | [Arborist](https://github.com/BradyAJohnston/arborist): Export to Code, Run, Auto Reload (not on extensions.blender.org) | None ("a python module, not an addon") | The add-on is the editor |
| License | GPL-3.0 | No license file in the repository | MIT or Apache-2.0 |
| Used by | Molecular Nodes: 520.3.0 on extensions.blender.org bundles `nodebpy-520.41.0` and imports it at run time; its node groups are written with nodebpy | | |

Two features of nodebpy that `.bn` lacks:
- **The IDE knows the nodes.** Every node is a typed Python class, so any Python editor completes its sockets and settings and shows their defaults, and Pyright catches a misspelt enum value.
- **The script can generate nodes.** A Python loop or function can create nodes, as nodebpy's own PCA example does. `.bn` has templates and nameless graphs, but no loop that runs while the tree is built.

What only `.bn` does here:
- **A text from anyone can be read safely.** Building a tree from nodebpy or geonodes means running a Python script. A `.bn` text is read, never run, and its reader has limits (spec §7).
- **The text keeps what the tree cannot hold.** Comments and local names survive the round trip.
- **The language works outside Blender.** The core is also in Rust, compiled to wasm.

## Defaults and settings

Defaults: all three leave an unchanged socket or setting unwritten. They differ in what a left-out argument means.
- In `.bn`, it is the value Blender gives a new node.
- In geonodes, a socket argument defaults to `None` and is left alone, so it is Blender's value. A setting argument has a Python default that is written into the node, for example `clamp_factor=True` on Color Mix.
- In nodebpy, a socket argument has a Python default too, and it is written into the socket. The two can differ when a node changes type. [`defaults.py`](defaults.py) builds an Integer Random Value each way:

```
Blender, new node set to Integer: data_type=INT {'Min': 0, 'Max': 100, 'ID': 0, 'Seed': 0}
nodebpy g.RandomValue(data_type="INT"): data_type=INT {'Min': 0, 'Max': 1, 'ID': 0, 'Seed': 0}
nodebpy g.RandomValue.integer(): data_type=INT {'Min': 0, 'Max': 100, 'ID': 0, 'Seed': 0}
geonodes Integer.Random(): data_type=INT {'Min': 0, 'Max': 100, 'ID': 0, 'Seed': 0}
```

nodebpy's export writes this node as `g.RandomValue.integer(max=100)`, where 100 is the default. `.bn` writes `RandomValue[INT]()`.

Settings are what no wire can feed (operation, data type, domain):
- **nodebpy:** keyword-only arguments typed with `Literal`, so a misspelt value is caught with a suggestion. More often they are folded into a factory method named after them (`g.Math.truncated_modulo`, `g.StoreNamedAttribute.face.vector`, `g.DeleteGeometry.only_edges_faces(domain="FACE")`) or into a socket method (`position.face.at(i)` is Evaluate at Index, `factor.mix.color(a, b)` is Mix).
- **geonodes:** a method on the socket class, with the settings as keyword arguments (`Color.Mix(a, b, factor=f, blend_type="MULTIPLY")`, `Integer.Random()`).
- **`.bn`:** in brackets after the node's name, apart from the inputs: `EvaluateAtIndex[FACE, FLOAT_VECTOR](value: p, index: i)`, `StoreNamedAttribute[FLOAT_COLOR](…)`.

## Run it again

Clone geonodes and install nodebpy next to [`build.py`](build.py) (the commands are at its top), install Base Node in Blender (https://blender.basenode.ludopant.com/), then:

```bash
blender -b --python build.py -- tuple_tiles.geonodes.py "tuple tiles"
blender -b --python build.py -- defaults.py
```

`build.py` runs the script from a Blender text block, because geonodes reads its script from there to report errors.
