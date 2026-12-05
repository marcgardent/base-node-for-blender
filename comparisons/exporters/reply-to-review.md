Hello,

Thanks for asking. Here are the points one by one, with a concrete comparison at the end.

**1. What do you mean by IDE? How is this add-on an IDE?**

IDE stands for Integrated Development Environment: one place that brings together everything you need to write code in a language. That's what the add-on does for `.bn`, inside Blender:

- **Editing**: in the Node Editor, Alt+Z shows the edited tree as `.bn` code in the same area, with syntax highlighting, completion of nodes, sockets and library functions (Ctrl+Space), and a formatter.
- **Running**: the tree is rebuilt live as you type, as soon as the code is valid, so you see the result in the viewport while you write.
- **Diagnostics**: errors are underlined, with their message under the cursor and a suggestion when one is close, and the code is checked against a target (Cycles, EEVEE, glTF export).
- **Libraries**: the standard library and your own modules are found by `use`, and completion offers their functions.

A JSON export has none of this, because nobody is expected to write JSON there.

**2. "Reversible solution is in all JSON based formats."**

You're right that a JSON export round-trips: nodes → JSON → nodes. The difference is what sits in the middle. With Base Node it's code a person writes and reads: nodes → `.bn` → nodes, and `.bn` → nodes → `.bn`. Comments are kept, and code you didn't change leaves the tree and its layout as they were. This is tested on 889 node groups from 16 libraries (Molecular Nodes, Bioxel Nodes, Blender's own Essentials assets…), on Blender 4.5, 5.2 and 5.3: https://github.com/marcgardent/base-node-for-blender/blob/main/addon/tests/libraries/README.md

**3. Why is JSON not a human-readable/editable language?**

JSON is an exchange format. It's readable as data, and it's very good for storing and sharing a tree. But it isn't made for writing algorithms, math formulas or processing pipelines. Base Node is a DSL (domain-specific language) made for exactly that: expressions with operators, named variables, function calls, `|>` pipelines, typed parameters with ranges, comments, and imports.

Take this line of `examples/tuple_tiles.bn`:

```bn
lift = sin(phase * 6.283185 - r * 2.6) * 0.12
```

In Blender, that formula is 5 Math nodes and 7 links. I built the file in Blender 5.3 and exported the tree with each add-on, run as it is. Here are those 5 nodes in Node Runner's "AI JSON", its most compact and readable format:

```json
"Math.006": {"type": "ShaderNodeMath", "location": [663, -339], "settings": {"operation": "MULTIPLY"}, "inputs": {"Value": 6.283185005187988}},
"Math.007": {"type": "ShaderNodeMath", "location": [663, -497], "settings": {"operation": "MULTIPLY"}, "inputs": {"Value": 2.5999999046325684}},
"Math.008": {"type": "ShaderNodeMath", "location": [853, -374], "settings": {"operation": "SUBTRACT"}},
"Math.009": {"type": "ShaderNodeMath", "location": [1043, -341], "settings": {"operation": "SINE"}},
"lift":     {"type": "ShaderNodeMath", "location": [1245, -308], "settings": {"operation": "MULTIPLY"}, "inputs": {"Value": 0.11999999731779099}},
...
["Group Input.phase", "Math.006.Value"],
["r.Value", "Math.007.Value"],
["Math.006.Value", "Math.008.Value"],
["Math.007.Value", "Math.008.Value 1"],
["Math.008.Value", "Math.009.Value"],
["Math.009.Value", "lift.Value"],
["lift.Value", "Combine XYZ.001.Z"]
```

To read the formula back, you have to follow the links by hand. To add `+ 0.05` at the end, you type 7 characters in `.bn`. In JSON, you add a node with a unique name, an operation, a location and a value, then rewire one link and add another. JSON also has no comments, so the reasoning behind a setup has nowhere to go. Nobody writes that wiring by hand, and that's the job `.bn` is for.

The whole file, `tuple_tiles.bn`, 28 lines, exported by each add-on:

| Format | Lines | Characters |
|---|---|---|
| `.bn` (Base Node) | 28 | 1,408 |
| Code2node `.nodes` | 242 | 5,937 |
| Node Runner AI JSON | 640 | 11,225 |
| Node Runner JSON | 1,705 | 38,662 |
| Node Runner XML | 1,706 | 69,777 |
| Tree Clipper JSON | 4,730 | 282,672 |
| Node Runner hash / Tree Clipper string | 1 | 2,183 / 6,281 |

A second, larger case: `examples/erosion.bn`, hydraulic erosion after Mei, Decaudin & Hu (2007), 162 lines. It has a Repeat zone, five graphs that call each other, and formulas like this one:

```bn
k = min(water * l * l / ((fl + fr + fd + fu + fdl + fur + fdr + ful) * dt + 1e-06), 1.0)
```

Built in Blender, it is 5 node groups, 282 nodes and 507 links. Exported:

| Format | Lines | Characters |
|---|---|---|
| `.bn` (Base Node) | 162 | 7,879 |
| Code2node `.nodes` (the 5 trees) | 4,411 | 105,516 |
| Tree Clipper JSON | 40,589 | 2,400,139 |
| Node Runner AI JSON | 57,094 | 2,232,771 |
| Node Runner JSON | 57,562 | 2,130,691 |
| Node Runner XML | 57,563 | 3,178,475 |

Node Runner writes a group's whole tree again inside every node that calls it (43 copies here, nested calls included), hence its size. The `.bn` is the file the erosion was actually written in: https://github.com/marcgardent/base-node-for-blender/blob/main/examples/erosion.bn

**4. What standard libraries do you mean?**

Think of it as an extended version of Blender's Essentials assets. It does two things: it gives a stable interface for each Blender version, and it ships the implementation, i.e. ready-made node groups for common tasks. The add-on bundles it as eleven versioned `.bn` modules: `math`, `sdf2d`, `curves2d`, `patterns2d`, `planar2d`, `fillet2d` for Geometry Nodes, and `mask2d`, `merge`, `grade`, `stmap`, `qc` for the compositor. A file uses one the way a program imports a library: `use math (bump)`, then calls `bump(…)` like any node.

The library is ported to Blender 4.5 LTS, 5.2 LTS and 5.3, and its interface is guaranteed from one Blender version to the next: same group names, same inputs and outputs, same defaults. Where Blender's nodes differ (4.5 says `fac` where 5.x says `factor`, and its compositor has no Vector Math), the module has its own implementation for that version, and the tests check that its interface matches. So the same `.bn` code builds on all three versions without a change. This is part of the add-on's promise, tested by the CI at each release: https://github.com/marcgardent/base-node-for-blender/blob/main/spec/blender.md#the-standard-library-by-version-of-blender

A JSON export can't do this: it copies the groups it uses into each file, as they were built in the Blender that exported them.

Note that the add-on has moved on since I submitted it. The version in the review queue is 1.0.0, which needs Blender 5.2. Blender 4.5 LTS support came with 1.1.0 (2026-11-29), available from https://blender.basenode.ludopant.com/.

**To be fair to the two JSON add-ons I looked at:**

- **Tree Clipper** stores a complete, faithful copy of a tree: every property of every node and socket, the interface, sub-trees and compositor scene settings, for all tree types, with backward compatibility across Blender versions and a reusable core on PyPI. That's what it's built for: storage, versioning and sharing. The flip side is size: 4,730 lines for the 28 lines of `tuple_tiles.bn`. It isn't meant to be written by hand.
- **Node Runner** is built for sharing: a compact hash for comments and chats, plus JSON, AI JSON and XML, for all tree types, with a website to share trees. Its AI JSON, shown above, is the most readable of these formats. It's still the graph's wiring (node names, socket names, links), not a formula.

Both are good at what they do: move a tree from one place to another. Base Node does something else: it gives you a language to write the tree in.

The closest project I know of is **Code2node** (https://github.com/Zoophish/code2node, GPL, not on this site as far as I can tell). It's text-first too: it round-trips nodes and `.nodes` files, has imports, `expr` blocks that turn a formula into Math nodes, a validator CLI and VS Code highlighting. Its syntax stays close to the graph, though: one block per node, with its Blender type id, position and sockets addressed by index, "similar to JSON", as its README says. Here is one of the five nodes of the `lift` line, as Code2node exports it:

```
node "Math.008" [ShaderNodeMath] @(853, -374) {
  operation = "SUBTRACT"
  inputs {
    (0: "Value") -> "Math.006"(0: "Value"),
    (1: "Value") -> "Math.007"(0: "Value"),
  }
}
```

Its `expr` blocks only exist when you write them: a tree exported from Blender comes back as one block per node. It works through file import and export, without live editing in Blender, and it has no standard library. So the two projects can live side by side. If the category is closed, I'd just ask that it's closed for the right reason: Base Node isn't a node exporter.

All the files, the exports of each add-on in every format they offer, and the script that made them are here, so anyone can check or run it again: https://github.com/marcgardent/base-node-for-blender/tree/main/comparisons/exporters.

Thanks again for your time.

Marc
