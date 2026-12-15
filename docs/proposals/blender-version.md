# Proposal: a `.bn` says which Blender wrote it

Status: accepted, 2026-12-15. The directive is the language's, `// @written blender@4.5` (decision 1);
a text without it and the migration follow the recommended answers (decisions 2 and 3).

## The problem

A value a text leaves out is today the default of the Blender that **builds** the text. Blender
changes some defaults between versions, so the same text builds another tree in another Blender:

```bn
shader graph glow() -> Shader {
  return Emission(color: Blackbody())   // 1500 K in Blender 4.5, 6500 K in 5.2 and 5.3
}
```

[blender.md, What the Text Does Not Carry](../../spec/blender.md#what-the-text-does-not-carry) says
so: "a default that differs between two versions of Blender is out of the promise".

A `.blend` does not have this problem: it records the version that saved it, and a newer Blender
opens it with the meaning it had. A `.bn` should do the same.

## The proposal

### 1. The directive

The head of a text says what wrote it, with `@written`, a directive of the language: the tool and its
version, `host@version`. A text of Blender says `blender@` and the version, major and minor:

```bn
// @written blender@4.5
// @target blender

shader graph glow() -> Shader {
  return Emission(color: Blackbody())   // 1500 K, in every Blender
}
```

- **A value left out is the default of that version**, whatever Blender builds the text: a call
  that does not write an input or a setting has the value a new node of that version holds.
  The same as a `.blend` opened in a newer Blender.
- `@written` is a directive of the language, for every host
  ([reference, 1.1](https://github.com/marcgardent/base-node-language/blob/main/spec/reference.md#11-file-head)):
  the core reads and checks `host@version` (an identifier, `@`, a version without spaces) into
  `Header.written`, in Python and in Rust, and leaves the version's meaning to the host. Blade would
  write `// @written blade@0.105.0`. Every text read before reads as before.
- Blender's version is `major.minor`: `blender@4.5`, `blender@5.3`. No patch (Blender does not change a
  default in a patch release, and a text exported by 5.3.0 and by 5.3.1 stays the same), no `-lts` (it
  is a fact, not a promise). `blender@4.5.17`, `blender@4.5-lts` and `blender@latest` are errors at the
  version, which say what to write (`'blender@4.5'`).
- Any `major.minor` reads. Building a text of a version this release of Base Node has no catalog
  of, in another Blender, is an error that names the catalogs (`@written blender@5.0: no catalog of
  Blender 5.0's defaults in this version of Base Node (catalogs: 4.5, 5.2, 5.3)`). In that very
  Blender it builds: the defaults are the running ones.
- A text another tool wrote (`// @written blade@0.105.0`) has the defaults of the Blender that builds
  it, as a text that says nothing; Tree → Text writes Blender's line in its place.

### 2. Not `@target`

They answer two questions:

| | `@written` | `@target` |
|---|---|---|
| Says | Which Blender wrote the text | Where the text promises to build |
| Decides | What a value left out means | What the text may use |
| Written by | Tree → Text, always | The author, optional |
| Example | `@written blender@4.5` | `@target blender` (4.5, 5.2 and 5.3) |

A text written in 4.5 that promises `blender` builds in 5.3 with 4.5's defaults.

### 3. A text without `@written`

It means what it means today: a value left out is the default of the Blender that builds it.
Nothing that reads today changes, and a text written by hand is not refused.

Tree → Text always writes the directive, so a text that comes out of Blender always carries it.

### 4. Tree → Text and Text → Tree

- **The checker** reads the text with the settings of its version: a Switch nothing types is a
  Geometry one in 4.5, a Float one since 5.0, so `Switch(switch: c)` of a 4.5 text returns a Geometry
  in 5.3 too. A setting the checker infers from the values (`Switch(switch: c, false_: 1.0, true_: 2.0)`)
  stays the text's.
- **Text → Tree.** The builder sets each value the text leaves out to the default of the version
  `@written` names, when the new node of the running Blender holds another. Settings first, then
  the inputs (a setting changes the sockets: Switch's `input_type`), each input by its key when the
  value fits the socket, so a socket that is not the catalog's is left alone. An enum value the
  running Blender no longer has (Sky Texture's `NISHITA`) is left to Blender, as it does when it opens
  an older .blend.
- **Tree → Text.** The reader writes `// @written blender@<running version>`, after the `// @target` lines,
  and leaves out the values
  equal to the running Blender's defaults, as today. A `@written` the tree kept from the text it was
  built from is replaced, as Blender saves an old `.blend` in its own version.
- So a 4.5 text opened in 5.3 and written back is a 5.3 text: `Blackbody(temperature: 1500.0)`,
  `// @written blender@5.3`. The tree, and what it renders, did not change.

### 5. Changing the version: `base-node migrate`

The same thing without Blender, on the command line (`base-node`, the Python one):

```text
base-node migrate --blender 5.3 glow.bn
```

- Each value the text leaves out whose default differs between the version it names and the new
  one is written, with the old default: `Blackbody()` becomes `Blackbody(temperature: 1500.0)`,
  `SkyTexture()` becomes `SkyTexture[sky_type: NISHITA, altitude: 0.0]()`.
- The directive is rewritten (`// @written blender@5.3`), added when the text had none: `--from 4.5` then
  says which version the text was written for.
- Nothing written is removed or changed: the diff is the values that move and the head line.
- `--check` fails without writing when the text would change (for a CI).
- Both versions need a catalog, else it is the error above.

### 6. The defaults, by version

Each version of Blender gets [`targets/defaults/blender-<x.y>.json`](../../targets/defaults/): for each
kind of tree and each node, the value of each of its settings and inputs as a new node holds them.
`make backend` writes them from the backend file (`targets/backends/blender-<x.y>.json`, which
already has them, but is not shipped with the add-on), and a test checks they agree. They are apart
from the catalogs, which the Rust crate embeds for the web: it needs no defaults.

Between the three catalogs of this release, the defaults that differ:

| Tree | Node | Value | 4.5 | 5.2 | 5.3 |
|---|---|---|---|---|---|
| geometry, shader | Blackbody | `temperature` | 1500.0 | 6500.0 | 6500.0 |
| geometry, shader | Mix | `factor` | 0.5 | 1.0 | 1.0 |
| geometry | Switch | `input_type` | GEOMETRY | FLOAT | FLOAT |
| geometry | IndexSwitch | `data_type` | GEOMETRY | FLOAT | FLOAT |
| shader | PrincipledBSDF | `subsurface_scale` | 0.05 | 0.005 | 0.005 |
| shader | SubsurfaceScattering | `scale` | 0.05 | 0.005 | 0.005 |
| shader | SkyTexture | `sky_type`, `altitude` | NISHITA, 0.0 | MULTIPLE_SCATTERING, 100.0 | MULTIPLE_SCATTERING, 100.0 |
| compositor | BokehBlur | `size` | 1.0 | 0.0 | 0.0 |
| compositor | ConvertColorspace | `from_color_space`, `to_color_space` | Linear Rec.709 | scene_linear | scene_linear |
| compositor | CryptomatteLegacy | `crypto_00` to `crypto_02` | (0, 0, 0, 1) | (0.8, 0.8, 0.8, 1) | (0.8, 0.8, 0.8, 1) |
| compositor | Switch | `input_type`, `false_`, `true_` | — | FLOAT, 0.0 | RGBA, (0.8, 0.8, 0.8, 1) |

### 7. What changes where

| Repository | Change |
|---|---|
| base-node-language | `@written host@version` in the reference (1.1), `Header.written` (`Written`: `host`, `version`) read and checked in Python and in Rust, `conformance/written-cases.json` read by both |
| base-node-for-blender, spec | `blender.md` 1.1 (the directive), What the Text Does Not Carry (the promise now holds across versions for a text that says its version), `targets.md` (`defaults` in a catalog); the CLI's `migrate` |
| Python | `Header.blender`, the version `@written blender@<x.y>` says, checked in `header()`; `written.py`: the defaults by version, the checker's schema, `pin` for the builder, `migrate` |
| Rust | `Header.written` and `Header.blender`, checked in `header()`, message for message |
| Add-on | The builder applies the defaults of `@written blender@<x.y>`; Tree → Text writes it; the `.bnl` carries it as the `.bn` does |
| Conformance | `conformance/blender-version.json`: heads (valid, refused, with their messages), read by the Python and the Rust tests, and migrations (text in, text out), read by the Python tests, which also build each text before and after and compare the nodes |
| Tests in Blender | A 4.5 text built in 5.3 holds 4.5's values (Blackbody, Mix, Sky Texture); a tree written back says `@written blender@5.3` and builds the same tree; headless |

## Decisions

Marc decided on 2026-12-15:

1. **Where the directive lives.** One directive of the language for every host, `// @written
   blender@4.5`, read and checked by the core. (The other option was `@blender 4.5`, a directive of
   this library only.)
2. **A text without `@written`.** The defaults of the Blender that builds it, as before.
3. **Migration.** Both: writing back in a newer Blender, and `base-node migrate`.
