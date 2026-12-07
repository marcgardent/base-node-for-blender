# Other projects that put node trees in text

Base Node is not the only project that writes Blender node trees as text. This page lists the others we know of, and what each one does. Search engines index GitHub poorly, so the list was also built from GitHub's own search (repositories and topics) and from extensions.blender.org. Stars and last commits are as of 2026-12-07. If you know of a project that is missing, open an issue.

The projects fall into three groups:
- **Authoring libraries:** you write Python that builds a tree when it runs.
- **Exporters:** they save a tree to a file (JSON or a Python script) and rebuild it later. That file is written by the tool, not by a person.
- **Languages:** you write the tree as text, and a reader turns that text into a tree.

## Authoring libraries

| Project | Tree → text | Install | License | Stars, last commit |
|---|---|---|---|---|
| [nodebpy](https://github.com/BradyAJohnston/nodebpy) | Yes, as nodebpy code | PyPI; bundled in Molecular Nodes; [Arborist](https://github.com/BradyAJohnston/arborist) add-on from GitHub | GPL-3.0 | 144, 2026-12-04 |
| [geonodes](https://github.com/al1brn/geonodes) | No | Folder copied into `scripts/modules` | None given | 163, 2026-12-01 |
| [Geometry Script](https://github.com/carson-katri/geometry-script) | No | Extension from its own GitHub repository (nightly) | GPL-3.0 | 398, 2026-10-13 |

All three run Python to build the tree. nodebpy goes furthest: it also reads any tree back as nodebpy code, and Molecular Nodes, which is on extensions.blender.org, ships it and uses it at run time. [`authoring/`](authoring/) compares nodebpy and geonodes with `.bn` on one tree.

## Exporters

| Project | Format | On extensions.blender.org | License | Stars, last commit |
|---|---|---|---|---|
| [Tree Clipper](https://github.com/Algebraic-UG/tree_clipper) | JSON, and a compressed string | Yes | GPL-3.0 | 39, 2026-09-16 |
| [NodeToPython](https://github.com/BrendanParmer/NodeToPython) | Python script or add-on that rebuilds the tree | Yes | GPL-3.0 | 366, 2026-11-16 |
| [Node Runner](https://github.com/Noah4ever/node_runner) | JSON, AI JSON, XML, hash | No | GPL-3.0 | 15, 2026-05-08 |
| [Code2node](https://github.com/Zoophish/code2node) | Its own `.nodes` syntax, which it also offers for writing trees by hand | No | GPL-3.0 | 0, 2026-08-29 |
| [Copy/Paste Nodes](https://extensions.blender.org/add-ons/copy-paste-nodes/) | JSON on the clipboard | Yes | | |
| [NodeSync](https://extensions.blender.org/add-ons/nodesync/) | Files for Git version control | Yes | | |
| [GN Toolkit](https://extensions.blender.org/add-ons/gn-toolkit/) | Version control "with semantics" | Yes | | |
| [GN2JSON](https://github.com/oobma/GN2JSON) | JSON (Geometry Nodes modifiers) | No | AGPL-3.0 | 0, 2025-11-27 |
| [NodeKit](https://github.com/j10er/NodeKit) | JSON; no longer developed, to be merged into Tree Clipper | No | GPL-3.0 | 8, 2025-12-04 |
| [Aurora's Node Manager](https://github.com/BhookOuyang/Aurora-s-Node-Manager) | JSON | No | GPL-3.0 | 0, 2026-10-07 |
| [NodeTree Source](https://github.com/Korchy/blender_nodetree_source) | Python script (materials) | No | GPL-3.0 | 19, 2024-05-25 |
| [NodeDump](https://github.com/phuang1024/NodeDump) | Python data | No | GPL-3.0 | 1, 2023-02-22 |

[`exporters/`](exporters/) compares the output of Tree Clipper, Node Runner, Code2node, NodeToPython and nodebpy on two trees. Copy/Paste Nodes, NodeSync and GN Toolkit were found on extensions.blender.org and have not been tested yet.

## Not in the list

These turn up in a search but do something else:
- **Other node systems:** [Sverchok](https://github.com/nortikin/sverchok) is its own node system, not Blender's node trees.
- **Viewers:** [NodeExporter](https://extensions.blender.org/add-ons/node-exporter/) exports a tree as an HTML page to look at.
- **Code generators for another target:** some tools write Blender nodes as code for another engine, for example three.js.
