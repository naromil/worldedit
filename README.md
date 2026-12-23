# worldedit — one tree for the Minecraft build toolchain

Author Minecraft builds as Python, write them as WorldEdit `.schem`, validate them
with WorldEdit's own parser, and optionally export a vanilla-structure `.nbt` for
Create's schematicannon and Litematica.

## Layout

| path | what it is |
| --- | --- |
| `schemgen.py` | `Build` class + writers: `save()` → Sponge v2 `.schem`, `save_structure()` / `structure_nbt()` → vanilla `.nbt` |
| `verify.py` | independent readers, no WorldEdit code: `decode()` for `.schem`, `decode_structure()` for `.nbt` |
| `verify_suite.py` | the full pre-flight — run this before handing a file over |
| `schem2nbt.py` | `.schem` → `.nbt` converter, self-verifying |
| `check_build.py` | per-build gate: block-by-block diff + WorldEdit CLI load of a twin |
| `cli_check.py` | loads schematics with the WorldEdit CLI |
| `preview.py` | ASCII level preview of a schematic |
| `worldscan.py` | read-only Anvil region scanner (measure a room from a save) |
| `vision/` | offline block-state renderer + pre-flight PNG/verdict view — see below |
| `quarterchunk/` | the Quarterchunk toolchain: `qckit/` (the current QC rules: building templates, facades, roads, decor, layout planner, seam probe), `qcmodel.py` (the legacy QCSimple unit rules, verified against QCSimple's golden baseline) + the surveyors `qcsurvey.py` / `qcanalyse.py` / `cityscan.py` — see its own `README.md` |
| `blender/` | `qcfilm.py`: Cycles beauty render + one-QC-at-a-time construction film of a QC build; `qcshorts.py`: portrait YouTube Shorts cut; `qcsemantic.py`: what each unit is and the builder's order; `qcsfx.py`: the synthesized sound library, one voice per material; `qcterrain.py`: the stepped land around a flat site; `qcsplit.py`: a finished build cut back into its units, in build order; `qcshapes.py`: the puzzle order (`--order shapes`, default from batch 7); `qctown.py` + `town.json` / `votes.json`: the shared town and the vote card; `review_sheet.py`: a batch's review sheet (skill: `qc-build-film`) |
| `builds/` | one script per build, e.g. `library_above_and_beyond.py` |
| `cli/` | the gradle project that builds the WorldEdit CLI |
| `bin/wecli` | the wrapper to invoke — see below |
| `run/` | the CLI's single workdir (its own `worldedit/` cache + `logs/`) |

## Setup

Python 3 with `numpy`, `Pillow` and `scipy`; Blender for `blender/`; Java and gradle for the WorldEdit CLI
(see [Rebuilding the CLI](#rebuilding-the-cli)). No game files are included: `vision/` and `blender/`
read block models and textures from your own Minecraft install.

Tell the tools which game folder to use, the one that holds `config/`, `saves/` and `schematics/`:

```sh
mkdir -p ~/.config/worldedit
echo '/path/to/instance/minecraft' > ~/.config/worldedit/minecraft   # or set $WORLDEDIT_MINECRAFT
```

Without it they use `~/.minecraft`. The older scripts in `builds/` were written for one world and keep
its paths; `vision/acceptance.py` does too.

## The wecli wrapper

WorldEdit CLI resolves its data directory against the **current working
directory**: launched from anywhere else it silently recreates a ~2 MB
`worldedit/` cache plus `logs/` in that directory. That is where the old
`~/worldedit`, `~/Tools/mc-build/worldedit` and `~/logs` came from.

Always invoke it through `bin/wecli`, which pins the CWD to `run/`:

```sh
bin/wecli -f /path/to/file.schem
```

The scripts in this tree use the wrapper too, so no cache is ever scattered.

## Workflow

```sh
# from the repo root

# 1. author the build (roles in Build(palette={...}), ground at y=0, origin (0,0,0))
python3 builds/my_build.py                 # writes into the game's worldedit/schematics

# 2. pre-flight: encoder, CLI load, decode round-trip, paste anchoring, .nbt export
python3 verify_suite.py                    # must print ALL CHECKS PASS

# 3. (optional) export a .nbt for Create / Litematica, straight into the game
python3 schem2nbt.py /path/to/game/config/worldedit/schematics/my_build.schem
```

or from inside a build script:

```python
name = "my_build"
schemgen.save(b, name, origin_at=(0, 0, 0))          # → worldedit/schematics/
schemgen.save_structure(b, name, origin_at=(0, 0, 0))  # → schematics/, for Create
```

In game: `//schem load my_build` + `//paste` (WorldEdit), or pick the `.nbt` up
with Create's Schematicannon / Litematica's schematic browser.

## The .nbt export in one line

Vanilla structure template: gzip'd NBT, root tag name `''`, keys `DataVersion`,
`size` (List&lt;Int&gt; x,y,z), `palette` (List of `{Name, Properties}`), `blocks`
(List of `{pos, state}`) and an empty `entities` list. `schem2nbt.py` parses
WorldEdit's `minecraft:oak_stairs[facing=east]` state strings into
`{Name: ..., Properties: {...}}` and writes the file sparse by default (air
omitted, exactly like the game's own saves) — `--air` writes the full box instead.

It is verified two ways:

- every conversion is read back with `verify.decode_structure()` and compared
  against the source `.schem` position by position;
- it was checked against ground truth: converting `ab_library.schem` reproduces
  the game's **own** `schematics/ab_library.nbt` of the same build exactly —
  all 425 blocks and block states identical at a 1-column region offset.

Block-entity payloads (chest inventories, sign text) are not carried, because the
`.schem` does not hold them either and the `Build` model does not describe them;
the game fills in defaults on paste.

## vision/ — offline pre-flight render

`vision/` renders what a design will look like — from the
instance's real resource stack (vanilla jar → mod jars → enabled resource
packs, in-game precedence) — before spending an in-game paste. Read-only over
the game tree; its only writes are `vision/out/`.

```sh
cd vision

# the site: shaded heightmap of a save box (siting + cut/fill planning)
python3 vision.py terrain \
  '/path/to/instance/minecraft/saves/<world>/region' \
  -200 60 240 400 --out out/terrain.png

# a design: .schem / .nbt / build script
python3 vision.py build --schem .../config/worldedit/schematics/ab_library_gallery.schem \
  --paint material --yaw NE --ss 2 --out out/gallery.png

# verdict paint + machine-readable sidecar (collide/unsupported/unresolved/mirror)
python3 vision.py build --schem ... \
  --site '<region>' -119 119 313 --paint verdict --json out/render.json

# single level (the level below ghosts), orientation arrows, supersampling
python3 vision.py build --schem ... --only 9 --arrows --yaw plan --px-per-block 20
```

Paint modes: `material` (what the game will draw), `verdict` (collide red /
unsupported orange / unresolved purple / mirror yellow), `state` (colour per
state id, for asymmetry spotting). Every unresolvable id is reported in
`render.json` with a reason, never drawn as a plausible-looking block — a bad
id is WorldEdit's `Unknown block` chat line, seen offline.

Acceptance harness (`python3 check_vision.py`): A1 render ≡ ASCII, A2 collide ==
build `self_check()`, A3 stair/lectern facing semantics, A4 cullface, A5
zero-unresolved coverage on the shipped palettes, A6 no silent failure.

Known limits (declared, not hidden): no lighting simulation, no CTM/connected
textures, fixed plains-biome tint on grass/leaves/water (P2), block entities
(chests, lectern contents) draw as a placeholder box. Where the tool and the
game disagree, the game wins.

## Rebuilding the CLI

```sh
cd cli && gradle installDist
```

The build downloads WorldEdit (GPL-3.0) from its own Maven repository; it is not included here.

## How this was made

AI agents wrote the code: first Hermes Agent, later mostly Claude Code, with some work by omp. I decided
what to build and judged the results. The building system comes from
[QCSimple](https://github.com/naromil/qcsimple), an editor I wrote; `qcmodel.py` is a port of
its rules.

Some decisions that were mine: templates fix the style but never the blocks; every floor level needs a
cornice; joints are checked close up, because district-wide pictures hid real defects; and the films
build in puzzle-like shapes, because the earlier ones were boring in the middle
([my essay on it](docs/directions/the-narrative-of-building-order.md)). Rendering bugs I
spotted in pictures became automatic tests.

## Licence

[MIT](LICENSE).
