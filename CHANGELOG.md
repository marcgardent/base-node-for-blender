# Changelog

What changed for a user of Base Node for Blender, by version: the add-on, the libraries
`base-node-blender` in Python and in Rust, `<bn-view>`, the targets, the standard library, the corpus
and the site. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); the
versions follow [Semantic Versioning](https://semver.org/) as [`spec/blender.md`](spec/blender.md#versions)
says. What changed in the language and its core is in the
[changelog of base-node-language](https://github.com/marcgardent/base-node-language/blob/main/CHANGELOG.md).
Versions below 1.0.0 are pre-releases: the text format can change between them.

## [Unreleased]

### Add-on

- Changed: each error and warning of the add-on and of the libraries has a `code`
  ([reference, 9](https://github.com/marcgardent/base-node-language/blob/main/spec/reference.md#9-errors)):
  those of the core, those of the directives (`@mesh`, `@offer`…), `blender.check`,
  `blender.input-by-name`, `blender.build`, `blender.lint` and `blender.missing-datablock`. The add-on
  tells them apart by their code, no longer by their message.
- Fixed: a warning of a template said for some of its types only stays a warning.
- Changed: the core is that of 2.0.0, not yet published. **Breaking** for a user of the Python or
  Rust library who calls it: `Syntax` and `ReadOptions`, as the core's changelog says.
- Added: `// @written blender@4.5`, the version of Blender a text was written with
  ([spec/blender.md, 1.1](spec/blender.md#11-file-head)), through `@written`, a directive of the
  language (base-node-language's reference, 1.1). A value the text leaves out is the
  default of that version, whatever Blender builds it, as a .blend keeps its meaning in a newer
  Blender: a `Blackbody()` of a 4.5 text is 1500 K in Blender 5.3 too. Tree → Text writes the
  version of the Blender at hand, and the values that differ from its defaults: a 4.5 text written
  back from 5.3 says `// @written blender@5.3` and `Blackbody(temperature: 1500.0)`. A text that says
  no version, or that another tool wrote, means the defaults of the Blender that builds it, as before.

- Changed: Tree → Text and *Format* write looks and frames as the annotations of the language 1.4
  ([reference, 4.1](https://github.com/marcgardent/base-node-language/blob/main/spec/reference.md#41-annotations-)):
  `p = Position() @look hide`, `h = p.z * 0.1 @frame title: "Height", color: teal`, and
  `{ … } @frame title: "Noise"` around several statements. A frame that holds a comment keeps its
  braces around it. The forms before (`@ hide`, `"Noise" #teal { … }`) read as ever.
- Added: `.bnl`, the whole graph and its canvas in one text (spec/bnl.md of base-node-language).
  *Copy as .bnl* puts a tree on the clipboard with where each node, frame and reroute is; Paste and
  *File > Import* lay the trees out as it says, and a `.bnl` next to a `.bn` or a `.bny` lays out
  the trees of that file. When the `.bn` changed since its `.bnl` was written, the layout is carried
  over node by node, as a diff does: a statement renamed, inlined or split keeps its nodes' places.
- Added: *Copy as .bny*, the tree in Base Node's Pythonic spelling; Paste and *File > Import* read
  `.bny` too.
- Added: Tree → Text writes back the records, enums, `with` and `match` a text built
  ([spec/blender.md, 3.5](spec/blender.md#35-records-and-enums)). A group keeps the types its text
  saw and those of its inputs and outputs (`base_node_records`, by socket identifier, so a socket
  renamed in Blender keeps its type); the tree's Bundles, Separate Bundles, Store Bundle Items, Int
  inputs, Combine Bundles and Index Switches read back as `Timer(left: 0.5)`, `timer.left`,
  `timer with (left: …)`, `easing: Easing = Easing.Smooth` and `match`. The module tick written with
  records (core/conformance/tick.bn) reads back with every type and every `with` and `match` it
  writes, and that text builds the same trees.

### Libraries

- Added: `Header.blender`, the version `// @written blender@<x.y>` says (`Header.written`, the
  core's, keeps what any tool wrote), checked in Python and in Rust with the same messages
  (`@written 'blender@4.5.17': the version of Blender that wrote the text, major and minor:
  'blender@4.5'`), and the checker reads a text with the settings of that version: a Switch nothing types is
  a Geometry one in a 4.5 text. `targets/defaults/blender-<x.y>.json` holds what a new node holds in
  each version, written by `make backend` from what Blender reports.
- Added: `base-node migrate --blender 5.3 <files>`, which says a text in another version without
  Blender: each value it leaves out whose default differs is written with the value of its version,
  and its `// @written` is rewritten (`--from` for a text that says none, `--check` for a CI).
  Cases in `conformance/blender-version.json`.

- Changed: the core needed is base-node 1.4.0 (`.bny`, `record`, `enum`, `with` and `match`;
  `// @written`; the annotations `@look` and `@frame`, which the formatter writes).
- Added (Python): records, enums, `with` and `match` are built in Blender trees (`records.lower`,
  [spec/blender.md, 3.5](spec/blender.md#35-records-and-enums)): a record is a Bundle (Combine
  Bundle, one Separate Bundle per name for its fields, Store Bundle Item for `with`), a plain enum an
  Int, an enum with fields a Bundle holding its case, a table `Geometry(record: Enemy)` the points of a
  geometry and its named attributes, `match` an Index Switch. A module's types come with any use of
  it. Blender 5.2 and 5.3; Blender 4.5, which has no Bundle, refuses records with that reason.
- Added (Rust): records, enums, `with` and `match` are lowered as the Python library lowers them
  (`records::Lowering`): the same nodes, the same errors at the same places. A check against a
  target reads a text lowered, as Python's does: what a text with records needs is the nodes it
  builds (a `with` a Store Bundle Item, which Blender 4.5 has not; a record built and read a
  Combine and a Separate Bundle, which it has). `stdlib::lowered` lowers a text with the records
  and the graphs of the stdlib modules it uses. The cases of `conformance/records/` (the module
  tick among them) are lowered and checked by both libraries, which give the same texts, errors
  and issues (`tools/records_cases.py` writes them from Python).
- Added (Python): `bnl`, the `.bnl` format, and `bnl_carry.carry`, the layout of an old code moved
  to a new one.
- Added (Python): `lift.lift`, the other way round from `records.lower`: a text read from a tree,
  with its records and enums written back from what `records.interface` kept of its graphs.

### `<bn-view>`

- Changed: a text with records, enums, `with` and `match` is drawn as the add-on builds it: Bundles,
  Combine and Separate Bundles, Store Bundle Items, Index Switches, Named Attributes, where a `with`
  and a `match` were one node each. A call of a stdlib module's graph builds the record inputs it
  leaves out, as in Blender.

### Standard library

- Added: the module `tick`, pure per-tick helpers for Simulation zones (secondary motion, an
  emitter, an effect after a delay) and for interactive logic such as a game: `press`, `rising`,
  `falling` and `toggle` for the edges of a button; `timer`, `cooldown` and `pulse`; `approach`,
  `damp` and `spring`, the same at any frame rate, with their vector forms; `ease` and `tween`;
  `advance`, `random float` and `chance`, seeded by the tick so that a session replays;
  `circles overlap`, `boxes overlap` and `wrap position`. It is written with records and an enum:
  what a graph remembers from tick to tick is one record (`Button`, `Timer`, `Spring`…), taken and
  given back whole, for the caller to keep in its state (the items of a Simulation zone). It uses
  arithmetic, comparisons and Random Value only, and a Blender test checks its values. Records are
  Bundles, so the whole module needs Blender 5.2 or 5.3; Blender 4.5 LTS builds `approach`,
  `damp`, their vector forms and `ease` (`stdlib/4.5/tick.bn`).

### Corpus

- Changed: 435 texts of `corpus/v1` write their looks and frames as the formatter of the core 1.4.0
  does; the trees they stand for are the same. The baselines of the libraries hash the new texts.

## [1.1.0] - 2026-11-29

### Blender 4.5 LTS

- Added: Blender 4.5 LTS, promised beside 5.2 LTS and 5.3. `blender` is now Blender 4.5 LTS, 5.2 LTS
  and 5.3; `blender@4.5-lts` is the catalog of Blender 4.5.17 LTS (`targets/blender/4.5.json`), and
  the CI runs Blender 4.5.17 too. The add-on needs Blender 4.5 or later (`blender_version_min`).
- Added: the standard library by version of Blender. A module is an interface; `stdlib/4.5/<module>.bn`
  is its implementation for Blender 4.5, with the interface of `stdlib/<module>.bn`: `math`,
  `fillet2d`, `merge`, `grade`, `mask2d`, `qc`, `stmap`. A `use` finds the implementation of the
  Blender that builds the text, in the add-on and in a check against a target, Python and Rust alike;
  a test compares each graph of an implementation with the module's.
- Changed: what Blender 4.5 cannot have is left out of its implementation and said in its head:
  `grade::saturation`, `stmap::stmap apply`, `stmap::reformat stmap` and `stmap::reformat` (an input
  of type `Menu`, which its compositor has not). `toon` needs Blender 5.3, as before.
- Fixed: the catalog of a compositor tree of Blender 4.5 is its compositor's nodes alone: Python adds
  a shader Math or a Noise Texture to such a tree, which the compositor of 4.5 does not run, and the
  compositor's own Math, Map Range, Mix and Value now have their names.
- Fixed: a top-level compositor graph no longer reserves a material named like it.
- Added: the gltf rules of Blender 4.5's exporter, `targets/blender/4.5/gltf.json`: a variant may have
  a file of its own in one version, `targets/blender/<x.y>/<variant>.json`, of what that version
  changes (fields that replace, table entries added, and `drop` for those it has not). Blender 4.5's exporter has
  no iridescence and no dispersion, computes no node of constants, multiplies with a Mix only of
  factor 1 (0.5 when the call does not give it in 4.5, 1.0 in Blender 5), reads no value of a group's
  input nothing links (a literal given to a graph, a parameter's default, the parameters of a
  material), and of two Principled BSDF the first. Three fields of a target say so: `defaults`,
  `group_values` and `once_first`; `conformance/gltf-cases.json` says what 4.5 exports otherwise
  under `blender."4.5"`, and `test_gltf_export` checks each version's rules against its exporter.
- Changed: `blender gltf` is now what Blender 4.5's exporter reads too: a material whose parameters
  have defaults, or a `Mix[MULTIPLY]` with no factor, fits `blender@5.2-lts gltf, blender@5.3 gltf`
  and not `blender gltf`.

### Blender add-on

- Fixed: a literal given to an input whose default is a field taken from the context is the value
  used: `ExtrudeMesh(offset: (0.0, 0.0, 0.1))` extrudes by 0.1 up, no longer by 1 along the normals,
  and so do SetPosition's `position`, Random Value's `id` and a group's
  `p: Vector = Position()`. Blender ignores the value of such an input, which it hides; the literal now
  feeds it from an input node of its own (Value, Vector, Integer…), which Tree → Text reads back as
  the literal, in place. Tree → Text no longer writes the value such an input holds unlinked, which
  Blender does not read (`offset: (0.0, 0.0, 1.0)` on three groups of Tessera, whose baseline and
  corpus texts change so).
- Fixed: so is a literal given to an input that a shader or a compositor tree takes from the context
  while nothing is linked to it: `NoiseTexture(vector: (5.0, 3.0, 1.0))` is the noise at that point,
  no longer at the texture coordinates (in a material) or the image's (in the compositor), and so
  are the vector of the other textures and a BSDF's `normal` or `tangent`. Such an input is told by
  the structure the same node infers for it in a geometry tree, a field (a texture's vector, not a
  Vector Rotate's); a node a geometry tree does not have takes from the context every input whose
  value it hides in a shader tree (a BSDF's normal, an Image Texture's vector), none in a compositor
  tree, which reads the color of an unlinked image. The literal feeds it from an input node of its
  own, which Tree → Text reads back as the literal, in place.
- Fixed: a graph named like a graph of a module that a used module uses no longer replaces it, nor
  crashes the build (`'Geometry' is not in list`): with `use planar2d`, which uses `math`, a graph
  `square` of the text is the text's own, and math's `square` is built into the group
  `square (math)`. Two modules that each use a graph of the same name each call their own, and a
  graph called by its module's name only (`base::sq` beside `use base (un)`) is built too.
- Fixed: a module's graph is called by its name quoted after the module, as the language says:
  `fillet2d::"fillet polygon"(…)` calls the graph `fillet polygon`, as `fillet2d::fillet_polygon(…)`
  does; it was an unknown node.

### Standard library

- Added: module `toon` (Blender 5.3, EEVEE), toon shading lit light by light with the lighting
  nodes of Blender 5.3: a hard band per light, a shadow tinted instead of black, a rim light that
  keeps the light's colour. A light tunes its own style with the custom properties `toon_threshold`,
  `toon_intensity` and `toon_rim`, read by the Attribute node in Light mode; a light without them
  takes the values the graph is given.
- Fixed: module `fillet2d`. `fillet polygon` draws each corner as an arc of `segments` segments, on
  a poly curve as on a Bézier one; it ran FilletCurve in its Bézier mode, which ignores the count and
  cuts the corners of a poly curve straight. `chamfer polygon` cuts straight on a Bézier curve too,
  and its cut starts `distance` from the corner along each side; `distance` was the radius of a
  fillet (0.346 from the corner of a triangle for 0.2). `fillet bezier handles` rounds only the points
  where the curve turns by more than `threshold_angle`, which it did not read.
- Fixed: module `planar2d`. `planar faces` welds open curves end to end within `tolerance` before it
  fills them: three lines meeting end to end are a triangle, not nothing. `planar split intersections`
  puts a point where two segments cross or touch and cuts the curves there; it only subdivided them,
  and `subdivisions` now subdivides the pieces. `shape builder pick` picks the even-odd regions, the
  faces joined by an edge; it picked mesh islands, so regions that touch at a point went together.
  `contour outer boundary` returns the outline of the shapes as closed curves, without their holes,
  moved `offset` outwards in the plane; it returned their faces, raised by `offset`.

### Asset Browser

- Added: the standard library as a remote asset library, one by version of Blender,
  `https://blender.basenode.ludopant.com/assets/5.2/` and `…/assets/5.3/`. Each group is an asset
  in the catalog *Base Node/<module>/<section>*, with a thumbnail: what it makes when it makes a
  picture (a geometry, a shaping curve, a signed distance field, an image of the compositor, the
  toon material), else a card of its sockets. The same `.blend` opens on every group laid out in
  its editor, Geometry Nodes, Shader and Compositor, in a frame by module and section.
- Added: Blender 5.3 finds that library in the repository of the add-on: the extension
  *Base Node Standard Library* (`base_node_stdlib`, `type = "asset-library"`) is in
  `extensions/index.json`. Blender 5.2, which has no extension of that type, leaves it out and adds
  the library by hand in *Preferences > File Paths > Asset Libraries*.
- Added: `make assets`, which writes them with each Blender of `BLENDERS`.
- Added: the library for Blender 4.5 LTS, `site/assets/4.5/base-node-stdlib.blend`, built from the
  implementations of Blender 4.5 (`stdlib/4.5/`). Blender 4.5 has no remote asset library: the file
  is downloaded and its folder added in *Preferences > File Paths > Asset Libraries*, and
  `make assets` writes no index of it. Its compositor groups are laid out in the scene's own
  compositing tree, Blender 4.5 having no compositing group.

### Site

- Added: Blender 4.5 LTS on the home page and the Install page (`start/`): its steps, the `.blend`
  to download, and the add-on from the repository in Blender 4.5 and later.
- Fixed: `examples/tutorials/page.py` writes and checks the pages `site/tutorials/` has, no longer
  those of the packs' tutorials, whose pages are in the private studio: `--check` passes on a clean
  checkout and writing leaves it clean. Naming tutorials (`page.py toon_lights`) writes theirs alone,
  a new one's first page too; `python/tests/test_tutorial_pages.py` fails when a page is not up to date.
- Fixed: the tutorial Cut plate extrudes its layers by a vector literal, `offset: (0.0, 0.0, 1.0)`
  scaled by `top - bottom`, and no longer says that such a literal is not taken.
- Added: the tutorial Toon lights (`examples/tutorials/toon_lights/`, `site/tutorials/toon-lights.html`),
  five steps from one band per light to the module `toon`, rendered by its `render.py` with EEVEE in
  Blender 5.3, which checks that step 5 renders step 4 to the pixel.
- Added: six tutorials built on the language and the free standard library alone, each rendered
  and round-tripped by its `render.py`: Shaping motion (`math`, a first tutorial), 2D metaballs
  (`sdf2d`, `math`), Sci-fi HUD (`sdf2d`, `patterns2d`, `curves2d`, `math`), Cut plate (`fillet2d`,
  `planar2d`), Check and grade a shot (`qc`, `grade`, `merge`, `mask2d`, `stmap`, in the compositor)
  and Write your own module (a module written and installed as the standard library's are).

## [1.0.0] - 2026-11-23

### Repository

- Changed: 1.0.0, the first stable version, the same as 1.0.0-rc.10, on the core 1.0.0. It promises
  Blender 5.2 LTS and the latest Blender, 5.3, as [`spec/blender.md`](spec/blender.md#versions)
  says. The corpus `corpus/v1` is frozen: a later version that does not read it is a breaking change.

### Site

- Added: `make compare` writes the State of the Art page, `sitemap.xml` and `robots.txt` from
  `site/compare/tools.toml` and `site/site.toml` (`tools/compare_page.py`, until now in the private
  studio); `python/tests/test_compare_page.py` fails when they are not up to date.

## [1.0.0-rc.10] - 2026-11-23

### Blender add-on

- Fixed: an unknown name given to an input is underlined where it is written, no longer on the
  input's name: `IcoSphere(radius: size)` underlines `size`, not `radius`.
- Added: the cursor on an error, or just past it, shows its message in a box under the line, as the
  suggestions are shown.
- Fixed: every new tree of a text is laid out as Arrange Nodes does, the second graph of a text as
  the first; before, only a tree with comments was.
- Fixed: a build keeps the selection of the nodes and selects nothing in a new tree. Every node came
  selected, so Arrange Nodes and Copy Selected took the whole tree.
- Changed: Paste .bn arranges the trees it builds, a group rebuilt in place too.
- Fixed: Nodes ↔ Text from the Shader Editor and back stays in the Shader Editor; it landed in
  Geometry Nodes.
- Changed: every `|>` is drawn ▷, wherever it is, a pipe just typed too; only the one the cursor is
  in, or the selection covers, shows its two characters. Before, the whole line of the cursor did,
  and so the line a failed build put the cursor on.
- Fixed: completion offers the outputs of a node written with its settings in brackets:
  `sites = DistributePointsOnFaces[POISSON](…)` then `sites.` offers `points`, `normal`, `rotation`.

### Site and documents

- Changed: the mini moon tutorial is illustrated by its phases, animated.

## [1.0.0-rc.9] - 2026-11-23

### Blender add-on

- Changed, a text needs an edit: a setting by position goes to the one enum setting of the node
  that holds its value, whatever their order, no longer to the first in Blender's order, which
  another version of Blender may change. A value two settings hold is named:
  `AlignEulerToVector[axis: X, pivot_axis: Z]`, where `AlignEulerToVector[X, pivot_axis: Z]` is
  refused (`AlignEulerToVector: X is a value of axis and of pivot_axis; name it,
  AlignEulerToVector[axis: X]`); so are `X`, `Y`, `Z` of Align Rotation to Vector, Axes to Rotation
  and Wave Texture, the spaces of Vector Transform and the color spaces of Convert Colorspace. A
  template's type by position goes to the one setting that has a value for it, else is named. Tree →
  Text already named them: the texts it wrote, the corpus among them, are the same. Completion offers
  by position only the values that go so; `setting_of` (Python and Rust) answers none for such a value.

## [1.0.0-rc.8] - 2026-11-23

### Repository

- Changed: Base Node for Blender is a repository of its own,
  https://github.com/marcgardent/base-node-for-blender, with a version of its own. It needs one
  version of the core of the language, `base-node`
  ([base-node-language](https://github.com/marcgardent/base-node-language)), its git submodule
  `core/`: `git clone --recurse-submodules`, or `make core` in a clone. 1.0.0-rc.8 needs the core
  1.0.0-rc.8.
- Changed: the site is https://blender.basenode.ludopant.com/, and so is the extension repository:
  https://blender.basenode.ludopant.com/extensions/index.json, to add in Blender (*Preferences >
  Get Extensions > Repositories*) in place of https://basenode.ludopant.com/extensions/index.json.
  https://basenode.ludopant.com/ is the site of the language.
- Changed: install from GitHub with
  `git+https://github.com/marcgardent/base-node-for-blender.git#subdirectory=python` (Python) and
  `git = "https://github.com/marcgardent/base-node-for-blender.git"` (Rust).
- Added: this changelog, with the changes of Base Node for Blender since 0.8.0.

### Libraries

- Added: the distribution `base-node-blender`, which depends on `base-node` of the version it needs,
  and adds `check`, `fmt --names` and `docs` to `base-node` through an entry point of the group
  `base_node.cli`; from a checkout, `python -m base_node_blender.cli` is that `base-node`. Its crates
  are one workspace whose one path outside it is the core's crate.
- Changed: `base_node_blender.__version__` and `STDLIB_VERSION` (Rust: `base_node_blender::VERSION`
  and `STDLIB_VERSION`) are this library's version; the core's is `base_node.__version__`.
  `base_node_blender.manifest` reads the manifest of the standard library.
- Added: a library of another destination makes its targets known to Blender's library:
  `base_node_blender.targets.add_targets(folder)` or an entry point of the group
  `base_node_blender.targets` in Python, `base_node_blender::targets::add_targets(files, bridges)` in
  Rust. The target format keeps its translators and bridges, tested with a target of the tests,
  `conformance/targets/pixels.json`.
- Changed: `base-node docs` reads the language's pages from the checkout of the core (`--core`,
  default: the one `base_node` is imported from); the reference has a page `blender.html`.
- Removed: the target `blade` (Blade's Pixel Nodes), its translator from `blender`, its bridge
  `blender_interop` and its backend tag of `<bn-view>`: they live in Blade's own sources.

### Blender add-on

- Changed: the add-on embeds the core as before; `make addon-lang` links its modules into
  `addon/lang/`, no longer in git, and the zip holds the same files.
- Changed: its website is https://blender.basenode.ludopant.com/.

### Site and documents

- Changed: the grass of the tutorial `forest_edge` is made of stalks (`stalk`, `Stalks`).
- Changed: the corpus READMEs name the version that read the libraries, 1.0.0-rc.8; the texts are the same.

## [1.0.0-rc.7] - 2026-11-22

### Tests

- Fixed: the corpus test is skipped on Python 3.10, which reads no TOML.

## [1.0.0-rc.6] - 2026-11-22

### Blender add-on

- Fixed: Tree → Text writes an enum value, a menu's item or a material that is no bare name as a
  string: `inf`, `nan`, `true` were written bare and read back as a number or a boolean, `_` as no
  value. An enum value named like a name that holds a value in the text is a string too
  (`AlignEulerToVector["X"](…)` beside an input `X`), which the parser refused bare. The editor's
  suggestions quote such a value, its escapes written, and take a word of any script.

## [1.0.0-rc.5] - 2026-11-22

### Blender add-on

- Changed, a text needs an edit: the checker refuses a value by position where the canonical form
  names the input, at the value, with the name to write: `Math: input 1 is 'Value'; write it by name,
  Math[ADD](Value: a, …)`. The texts of the standard library, the examples, the conformance cases and
  the tests give their inputs by name.
- Added: *Format* writes the inputs of the text's nodes by name, as Blender's sockets go, and *Name
  Inputs* (the text's context menu, and the button beside such an error in the sidebar) those of the
  call under the cursor, the rest of the text as it is. In a node's parentheses the suggestions are
  its inputs, `name: `, and the values only where one may go by position.
- Fixed: Tree → Text writes a value unless it is, bit for bit, the one it leaves out: a float within
  1e-6 of a default was dropped (`0.79999995` read back `0.8`, `5e-07` read back `0.0`), `-0.0` became
  `0.0`, a bound of ±3.40282e38 became the largest float, a ramp or a curve within 1e-5 of a new node's
  was left out. A value past the largest float32 is infinity, no longer an export error.
- Fixed: a flag-set setting (`mode` of Handle Type Selection and Set Handle Type) is written and built:
  `{LEFT}` read back `{LEFT, RIGHT}`.
- Fixed: the value of a Group Output's input nothing feeds is written when a new output holds another
  (Material Library VX's Ceramic: a colour of alpha 0 read back with alpha 1).
- Fixed: an unconnected Math of two numbers (`0.5 × -1`) stays a Math, where it was read `-0.5`, a Value
  node; a second Separate XYZ of one vector stays a call, where `v.x` merged it into the first.
- Fixed: a tree with no Group Output node reads with no return, and builds without one.
- Fixed: a group a module built and edited in the file since is written as a graph of the text: the
  `use` rebuilt it from the module, the edit lost. A `use` is written while the group reads as the
  module's graph built afresh.

### Tools

- Added: `base-node fmt --names` writes the inputs by name without Blender, from the sockets of the
  Blender the text promises (`@target blender@5.2-lts`), else of the newest; `make names FILES=…`
  runs it. The backends `targets/backends/blender-<x.y>.json` list, for each node, the sockets each
  setting makes, alone or with another, and Blender's identifier of a socket where it is not its key:
  `base_node_blender.backend.BackendSchema` reads them, and the checker runs without Blender on every
  text of `corpus/v1`.
- Added: the library tests compare each tree with the tree built back on Blender's data
  (`tests/tree_compare.py`) and fail on any difference but those the reference lists in "What the
  text does not carry". The corpus and the baselines are written again: strings with escapes, the
  values no longer dropped, the flag sets.

## [1.0.0-rc.4] - 2026-11-22

### Corpus

- Added: `corpus/v1/`, the node groups of the 17 third-party libraries of the tests read as `.bn` text
  by Blender 5.3, each folder under its library's license: a later version of the language must read them.

### Blender add-on

- Changed, every text needs an edit: the checker reads a node's settings from its brackets only. A
  setting by position is an enum value, which goes to the first enum setting of the node, in
  Blender's order, that holds it (`Compare[INT, EQUAL]`, `AlignEulerToVector[X, pivot_axis: Z]`);
  a template's type by position goes to the first setting that has a value for it
  (`NamedAttribute[T](name: n)`, `Switch[T](…)`). An argument in parentheses is always an input:
  `Math(a, b, operation: ADD)` is refused as any unknown input (`Math has no input 'operation'`),
  where rc.3 guessed a setting from the kind of value. The domain of a For Each zone is its setting,
  `foreach[FACE](geometry, item: f) -> { … }`; so are ramps and curves
  (`ColorRamp[color_ramp: Ramp(…)](factor: f)`), datablocks (`Object[object: "Thing"]()`), `_` and
  the values of the input nodes no literal makes (`Rotation[rotation_euler: (0.1, 0.0, 0.0)]()`).
  Errors: an unknown setting, a value no enum setting of the node holds, a setting given twice, a
  value of the wrong kind, settings on a graph, a group, a function, `repeat` or `simulate`.
- Changed: Tree → Text writes the settings in brackets, those by position first: an enum value by
  position when no other enum setting of that node holds it, else by name.
- Fixed: the Normal node of a shader or a compositor tree keeps its vector, which it holds on its
  output: `Normal[normal: (0.0, 0.7071, 0.7071)]()`. rc.3 read it back as `Normal()`, at (0, 0, 1).
- Changed: a datablock the file does not have no longer stops the build: the input or the setting
  stays empty and a warning says `missing datablock: Font "Title"`, once per datablock.
- Removed: the messages that told of a former spelling or name: a node's name of before
  (`it is now written Grid`), a zone with no arrow or `closure(…)` (`repeat takes a body after
  '->'`), a target's name of before (`'gltf' is now 'blender gltf'`). An unknown name is unknown,
  with the names it looks like. Removed too: rc.3's warning on a font of the file named
  `Bfont Regular`.
- Targets: a rule reads a setting from the brackets, by name or by position, and a translator
  renames the settings given by name; the catalogs `targets/blender/<x.y>.json` list each node's
  enum settings (`enums`) for that. The web viewer draws a node's settings from its brackets.
- Completion offers a node's settings inside its brackets (its enum values, then the names of its
  settings) and its inputs inside its parentheses; the editor colors a call and its enum values.

## [1.0.0-rc.3] - 2026-11-22

### Blender add-on

- Changed, a text of 1.0.0-rc.2 may need an edit: a datablock's input node is a call, linked or
  not, holding a datablock or none: `o = Object(object: "Thing")`,
  `ObjectInfo(object: Object(object: "Thing"))`, `Font(font: _)`. A named string is a String node,
  whatever reads it: rc.2 made `o = "Thing"` an Object node when an Object input read it first, a
  type the text did not show, and read the same node as `Object(object: "Thing")` once it fed
  nothing or held nothing.
- Changed: a named string given to a datablock input is an error that says what to write, the name
  in place or the input node: `font: "Bfont Regular", or name a Font node: t = Font(font: "Bfont
  Regular")`. Before rc.2 the input took its value and the String node stayed, linked to nothing. A
  Sound, which has no input node, comes from a graph input or its name in place.
- Added: a font of the file named `Bfont Regular` that is not Blender's own reads with a warning: the
  text names Blender's own so, and builds it back so.

## [1.0.0-rc.2] - 2026-11-22

### Blender add-on

- Fixed: Blender's own font reads as `"Bfont Regular"` whatever the file names it. A library
  appended in a session that had loaded the font brings its copy as `Bfont Regular.001`, which a
  String to Curves then wrote as `font: "Bfont Regular.001"`: the text depended on what the
  session had done before (T3D GN Presets, 2 groups, on the CI).
- Fixed: a String to Curves without a font, and a Font node without one, read as `font: _`;
  they were written as the built-in font, or as `Font(font: "None")`, which did not build.
- Fixed: a named string that a datablock input reads first, `title = "Bfont Regular"` then
  `StringToCurves(font: title)`, is a Font node named `title` (Object, Collection, Material and
  Image alike); it was a String node linked to nothing, and the name was lost. A Font, Object,
  Collection, Material or Image node made in Blender reads to such a constant.
- Fixed: a Rotation node, a 4D Vector node and an Integer Vector node keep their value:
  `Rotation(rotation_euler: (0.1, 0.0, 0.0))`, `Vector(vector: (1.0, 2.0, 3.0, 4.0))`,
  `IntegerVector(vector: (1, 2, 3))`. They were written without it (`Rotation()`) and built at zero.
- Fixed: a Menu node builds with the item it picks (`Menu(value: B)`), set once it is linked.

## [1.0.0-rc.1] - 2026-11-22

### Targets

- Changed, a text needs an edit: one target `blender`, named by the version of Blender, in place
  of `blender-geometry`, `blender-shader`, `blender-compositor` and `blender-gp`: `blender`,
  `blender@5.3`, `blender@5.2-lts`. `gltf` is a variant of it, `blender gltf`, beside two
  experimental ones, `blender eevee` and `blender cycles`. `blender@lts` and `blender@latest` are
  aliases for a command line. The names of before are unknown targets; the message says what to write.
- Changed: a variant of `blender` is tried by the inference only for a text that holds a shader.
- Added: the catalog of Blender 5.2 LTS. `blender` is now Blender 5.2 LTS and Blender 5.3: a text
  that says `blender` fits both, `blender@5.2-lts` and `blender@lts` name the LTS.
  [`spec/targets.md`](spec/targets.md#what-blender-53-has-that-blender-52-lts-has-not) lists what
  5.3 has that 5.2 has not; a text that uses it says `// @target blender@5.3`.

### Standard library

- Changed: the modules are written as a tree reads back to them now: 205 Switch calls are
  ternaries, and Mix Shader's inputs are `a` and `b`.
- Changed: `planar2d`, shape builder pick: each seed picks the region it is in, or the nearest
  within `pick_radius`; the regions no seed picks are deleted, the picked ones stay in place. It
  read the first seed only and moved the picked region away.
- Fixed: `stmap`, canvas: an odd size is no longer rounded up to an even one (65 × 33 gave
  66 × 34), which lost the first column and row of what was built on it.

### Tools

- Fixed: `<bn-view>` no longer leaves a node over a frame in a graph of many frames.
- Added: `make test-promised BLENDERS="…"` runs the Blender tests and the third-party libraries
  with each promised version of Blender; the CI runs Blender 5.2.4 LTS and 5.3.0.

### Blender extension

- Changed: the extension holds the targets of Blender only.
- Added: the warnings of a text (a deprecated graph called) are listed under its errors and
  underlined, without blocking the tree.

### Site and documents

- Changed: the repository is named `base-node-language`; its site and the extension repository are
  at `basenode.ludopant.com`, hosted and sponsored by Ludopant. The old addresses redirect, and
  keep serving the extension index.
- Added: the tutorial "SRT subtitles": a Geometry Nodes group that reads a SubRip file (`.srt`)
  and draws the cue of the scene's time (`make srt-check` builds it in Blender).
- Changed: every tutorial text names each input, as a tree reads back.
- Changed: the home page is about the open source project; what developers read (examples with
  their code, targets, the web component, Python and Rust) is on a page of its own.
- Added: a State of the Art page on node graphs as text, a sitemap and `robots.txt`.
- Added: this changelog.

## [0.13.0] - 2026-11-19

### Standard library

- Changed: the standard library is split. Eleven modules stay open source: `curves2d`, `fillet2d`,
  `grade`, `mask2d`, `math`, `merge`, `patterns2d`, `planar2d`, `qc`, `sdf2d`, `stmap`. Eleven
  modules of 0.12.0 leave it and are sold by the author as packs: `deform2d`, `hachures2d`,
  `ink2d`, `generators`, `mesh_effects`, `mesh_maps`, `grain`, `keying`, `light`, `passes`,
  `vr360`.
- Changed: each module says its manifest entry in the head of its `.bn`; `stdlib/manifest.json`
  no longer lists the modules.

### Tools

- Changed: `<bn-view>` shows the graphs of a text as tabs and its comments in the graph; its code
  scrolls only once clicked; a page chooses the tab and the view it opens on.

## [0.12.0] - 2026-11-17

### Standard library

- Added: compositor modules after Nuke: `merge`, `passes`, `grade`, `keying`, `light`, `stmap`,
  `vr360`, `mask2d`, `grain`, `qc`.
- Added: smart materials: `mesh_maps` (curvature, ambient occlusion, thickness, position, island
  and sky maps computed in Geometry Nodes), `generators` (masks from those maps), `mesh_effects`
  (chipped edges, dents, rivets, stitches, rust streaks, drips, dust).

### Blender extension

- Added: a `.bn` file dropped onto Blender offers, from the directives at its head, to install it
  as a module, import its groups, add its example, or make a mesh with its modifier.
- Added: Copy as .bn and Paste .bn: nodes copied as text, text pasted as nodes.
- Changed: the suggestions are found as Blender's Add menu search finds nodes.
- Fixed: the order of the links into a multi-input socket; a zone state with no name gives an
  error, not a crash; the size of a 2D Vector output is kept.

### Tools

- Added: `<bn-view>` shows a `.bn` text in the browser, its code and its node graph; `<bn-file>`
  shows it as a card to download.
- Added: `base-node docs` writes the reference pages of the site from the repository.

### Site and documents

- Added: a Tutorials section: Lunar ground and Mini moon.
- Added: examples written in Base Node: hydraulic erosion, Gray-Scott reaction-diffusion,
  differential growth of a closed curve.

## [0.11.0] - 2026-11-15

### Blender extension

- Added: errors are underlined while the text is typed and listed in the sidebar.
- Added: errors suggest the likely fix: `did you mean sin?`.
- Changed: building a large text is about 25 % faster.

### Tools

- Added: 567 node groups of 8 third-party libraries are read, rebuilt and evaluated in the CI.

## [0.10.0] - 2026-11-14

### Blender extension

- Added: the tree follows its text while it is typed, half a second after the last key once the
  text is valid ("Apply while typing", on by default).
- Added: the pipe `|>` shows as ▷, except on the lines being edited ("Show |> as ▷").
- Added: Arrange Nodes: links left to right, in line with their sockets, frames kept together.
- Changed: the keys follow Blender's: Alt+Z switches between a tree and its text (was Ctrl+`),
  Alt+P applies a text to its tree (was Ctrl+Enter), Ctrl+Space opens the suggestions,
  Ctrl+Shift+A formats a text and arranges the nodes. The panels show each shortcut.
- Changed: the suggestions open by themselves only when turned on.

## [0.9.0] - 2026-11-14

### Blender extension

- Added: inside a call, the prototype shows under the line, the input being written lit.
- Changed: the suggestions are coloured by kind, the call's inputs first.

## [0.8.2] - 2026-11-13

### Tools

- Added: the 17 Geometry Nodes assets of Cartesian Caramel's Everyday Nodes (CC0) are read, built
  back and evaluated by the tests.

## [0.8.1] - 2026-11-13

### Blender extension

- Changed: the extension is named "Base Node" and declares the files permission.
- Added: the standard library is bundled: `use math` works with no setup. The Module Folder of the
  preferences still comes first.

## [0.8.0] - 2026-11-13

### Blender extension

- Changed: the node tree is the only data in Blender. Ctrl+` switches a Node Editor to the tree's
  `.bn` text and back; Ctrl+Enter applies the text without leaving it. The persistent text beside
  a tree, and the sync between text and nodes, are removed.
- Added: File > Import > Base Node (.bn) builds the graphs of one or more files.
- Added: `use name` also finds `name.bn` beside the imported file and in the Module Folder of the
  preferences.

### Standard library

- Added: `planar2d`, `fillet2d`, `hachures2d`, `deform2d`.
