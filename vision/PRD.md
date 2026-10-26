# PRD — `worldedit/vision`: an offline block-state renderer for build pre-flight

Status: draft for review · 2026-10-16 · owner: Hermes · target tree: `~/Tools/worldedit/vision/`

**Goal:** render, offline and from the game's own asset data, what a design will actually
look like and where it disagrees with the site — so that the in-game paste is spent
confirming a build instead of discovering its mistakes.

**Architecture:** a small read-only CLI (`vision.py`) over new modules `assets.py` /
`tex.py` / `raster.py` / `scene.py` / `verdict.py` / `terrain.py`, fed by the existing
readers (`verify`, `schemgen.Build`, `worldscan.read_box`) and resolving every block
through the instance's real resource stack (vanilla jar → mod jars → enabled resource
packs). Output is a PNG plus a machine-readable `render.json` of per-cell verdicts.

---

## 1. Why this exists

Builds in this toolchain are already checked two ways:

- **exactly**, by assertions — box bounds, collisions with the room's own blocks,
  unsupported/plant-on-nothing, walkability pieces, mirror diffs;
- **by eye**, in game, after a paste into the test world — which is the top of the
  confidence ladder and the only thing that proves the game accepts the file.

The remaining gap is a class of error **neither** catches: errors that exist only once
block *states* are resolved through the game's block-model data.

- The same geometry renders differently: a stair seat with `facing` inverted, a pane
  that does not connect, a log that takes the wrong `axis`, a door hinged the wrong way,
  a `chiseled_bookshelf` whose slots read empty. Every collision, support and
  walkability check passes on the wrong version — the gallery build's chair rule was
  inverted once already and no assertion noticed.
- Different geometry renders the same: a `potted_fern` and an empty `flower_pot`, a
  `rechiseled` variant that resolves but draws as the wrong panel, an `everycomp:` id
  whose namespace is one character off.

The in-game paste answers all of these — but only after the user is in the loop. This
tool is the preview I can iterate on **alone**, and it should be checked against that
paste, not against itself.

### Non-goals (what this deliberately is not)

1. **Not the oracle.** A shaded, lit, connected-texture-accurate render is not a
   goal. Where the tool and the game disagree, the game wins; the tool must say so
   rather than guess.
2. **Not a decision-maker for symmetric/exact questions.** Conflicts with the room's
   own blocks and mirror asymmetry are exactly decidable and stay *assertions*.
   The tool may only **display** their already-computed result. If geometry decides it,
   assert it; if the block model decides it, render it.
3. **Not a block-entity or custom-renderer renderer.** Chests, barrels, signs, lecterns,
   banners, and Create's kinetic blocks draw as a labelled placeholder or their base
   cuboid — never as a plausible-looking wrong box.
4. No lighting/atmosphere simulation, no entity/item rendering, no CTM/connected-texture
   emulation, no GUI or window, no editing of `.schem`/`.nbt`/world files.
5. Not a new dependency surface: PIL + numpy are already present; nothing else is
   installed for this (see §3.1).

---

## 2. Goals (each testable)

| id | goal | acceptance |
|---|---|---|
| G1 | **Terrain intuition** — a shaded heightmap + surface-material map of a site straight from the save, for siting a build and planning cut/fill. | `vision terrain` writes a PNG for a box of ≥ 256×256 blocks in under 60 s; water/cliffs distinguishable. |
| G2 | **Build render** — orthographic PNG of a design (in-memory `Build`, `.schem`, `.nbt`, or the save) with the site's existing blocks ghosted. | gallery build renders at 4 yaws; ghosted existing blocks read as background, design as foreground. |
| G3 | **Verdict paint** — the same scene painted by machine verdict instead of material: collides / unsupported / unresolved id / state-inferred (+ mirror-diff highlight). | `--paint verdict` on the gallery build; `render.json` lists every flagged cell with a reason. |
| G4 | **State fidelity** — every cell resolved through the instance's real resource stack, so orientation, shape and connectables are what the game will draw. | §7 A5: zero unresolved cells for the two shipped builds; a bad id is reported, not drawn. |
| G5 | **Orientation annotation** — `--arrows` marks cells whose state carries `facing`/`axis`/`hinge`/`rotation`. | §7 A3 passes on the gallery's seats and lecterns. |
| G6 | **No silent lies** — approximations, unrenderable blocks and unknown ids are declared in the image and in `render.json`. | §7 A6: every skipped cell has a reason string. |

---

## 3. Tools I need

### 3.1 Already installed and verified — no new runtime dependency

| tool | version / evidence | used for |
|---|---|---|
| Python 3.14.7 | `python3 -V` | everything |
| **Pillow 12.3.0** | `python3 -c "import PIL"` → 12.3.0 | PNG decode/encode, texture sampling, supersample downscale |
| **numpy 2.4.3** | `python3 -c "import numpy"` → 2.4.3 | framebuffer, z-key sorting, per-face shading, alpha compositing |
| stdlib `zipfile`, `json`, `gzip`, `struct` | — | reading jars/packs, blockstate + model JSON, NBT payloads |
| `verify.decode()` / `decode_structure()` | `~/Tools/worldedit/verify.py:105,149` | block maps from `.schem` / `.nbt` |
| `schemgen.Build.blocks` | `schemgen.py:181` — `{(x,y,z): "minecraft:state"}` | in-memory designs |
| `worldscan.read_box()` | `worldscan.py:50` — `({(x,y,z): state}, Counter)` | the site's real terrain |
| `preview.py` | ASCII levels, `char()`/`CATS` at `preview.py:18-38` | stays as the low-fidelity oracle for §7 A1 |
| `check_build.py`, `bin/wecli` | unchanged | orthogonal pre-flight, not touched |

### 3.2 Asset sources (paths and counts verified on this machine)

1. **Vanilla client jar** —
   `~/.local/share/PrismLauncher/libraries/com/mojang/minecraft/1.20.1/minecraft-1.20.1-client.jar`
   → 1005 `blockstates/`, 2016 `models/block/`, 977 `textures/block/`.
   (There is **no 1.20.1 asset index** in the Prism store — only `5/16/30.json` — so the
   shared `assets/objects` cache is useless here; read the jar.)
2. **Mod jars** — the instance's `minecraft/mods/`, 195 jars. Sampled
   `create-1.20.1-6.0.5.jar` → 644 blockstates, 2112 block models, 999 block textures.
   These supply the modded ids the builds actually use (`create:`, `rechiseled:`,
   `quark:`, `everycomp:` …).
3. **Resource packs — required, not optional.** `options.txt` enables
   `["vanilla", "mod_resources", "Moonlight Mods Dynamic Assets", "file/CABIN",
   "file/Create Computers 1.2.1 - 1.20.1.zip", "file/Create-Energistics-…zip",
   "file/CABIN - Create Energistics", "file/Created Pretty Pipes1.0 FIXED.zip",
   "file/CreateSophisticatedBackpacks.zip"]`.
   `resourcepacks/CABIN` genuinely overrides textures (`ae2/textures/block/charger.png`,
   `biomesoplenty/textures/block/spanish_moss.png`) — omit the pack stack and the render
   disagrees with the game on exactly the blocks the user looks at most.
4. **The site itself** — `saves/Above and Beyond/region/*.mca` (221 files, many 0-byte;
   `chunk_nbt` now treats those as empty). Same for `DIM-1/`, `DIM1/`,
   `dimensions/<ns>/<path>/region/`.

### 3.3 Components to build

| module | responsibility | key interface |
|---|---|---|
| `assets.py` | pack stack + blockstate/model resolution | `Stack.from_instance(mc_dir, world)`, `Stack.resolve(state) -> Resolved` |
| `tex.py` | texture cache, per-face UV sampling, layering, tint | `Tex.sample(name, uv_rect) -> ndarray RGBA` |
| `raster.py` | orthographic quad rasterizer with depth keys, cullface, alpha | `render(cuboids, camera, size) -> ndarray` |
| `scene.py` | the four inputs + design/site composite | `from_build(Build)`, `from_schem(path)`, `from_nbt(path)`, `from_world(region, box)`, `overlay(design, existing, base)` |
| `verdict.py` | the four verdicts + mirror-diff highlight + JSON sidecar | `verdicts(design, existing, axis=None) -> {(x,y,z): (kind, reason)}` |
| `terrain.py` | heightmap + surface materials + water/cliff | `shade(blocks) -> ndarray`, `materials(blocks) -> ndarray` |
| `vision.py` | CLI | `vision {terrain,build,cells} …` |

Details that must be got right, per component:

**`assets.py`**
- Precedence: vanilla jar (base) → mod jars (`mod_resources`) → packs in `options.txt`
  order; within a namespace, the later source wins.
- Blockstate matching: `variants` are explicit full-state keys
  (`"facing=east,half=bottom,shape=inner_left"`) — exact match on the state dict; a missing
  property in the query means the model is only usable if the key omits it. `multipart`
  needs `when` support (`AND`/`OR`, `state|` prefix, property OR-lists).
- Model chain: follow `parent`, apply `x`/`y` rotation and `uvlock` down the chain, guard
  against cycles; `textures` entries are variables — `#all` → `#texture` → concrete name.
- `elements[]` → cuboids in 1/16 units with `from`/`to`; faces carry `texture`, `uv`,
  `cullface`, `rotation` (0/90/180/270), `tintindex`. No `elements` ⇒ generated from
  blockstate geometry (fences, walls, panes, chains) — a small set of shape families;
  anything else must fall back to "unrenderable, reason: no model geometry".
- Present-but-unsupported loaders (Forge OBJ, Create's custom model loaders) ⇒
  `unrenderable`, never a guessed cuboid.

**`raster.py`**
- Orthographic projection, yaw presets NE/NW/SE/SW + top-down plan; `px_per_block`,
  clip box, `--ss 1|2|4`.
- Paint order: cells sorted by projection depth, cuboids sorted within a cell. Cuboids
  never interpenetrate across cells, so this is exact where a general painter's algorithm
  is not.
- **Face culling via `cullface`** is required, not an optimisation: without it a wall of
  identical blocks shows its interior faces and z-fights.
- Flat per-face shading matching the game's own factors (up 1.0, down 0.5, N/S 0.8,
  E/W 0.6) — this is what makes an offline cuboid render read like the game without any
  lighting model.
- Ghosting: existing-site blocks drawn desaturated with alpha over the background.

**`verdict.py`**
- `collide` = cell in both design and existing (Create resolves it; `//paste -a` keeps it);
  the count must equal the build's own `self_check()` skipped list.
- `unsupported` = no block below and not a chain/hanging/lantern-above case.
- `unresolved` = id or state the stack cannot find — the offline twin of WorldEdit's
  `Unknown block <id>` chat line.
- `inferred` = state the build script authored from a guess rather than read out of the
  site or the game's data (opt-in; the build scripts mark these).
- `mirror` = cells where a declared axis's mirrored counterpart is missing or different —
  computed as an exact set difference and only then drawn.

### 3.4 Explicitly not needed

- No headless Minecraft client / Mineflayer / bot in the game (slower, unscriptable at
  this fidelity, and it would still need the user to drive a world).
- No GPU, no OpenGL, no shader stack, no new pip packages.
- No changes to `schemgen.py`, `verify.py`, the `.schem`/`.nbt` writers, `check_build.py`
  or the WorldEdit CLI + its `bin/wecli` wrapper. `vision/` is read-only over the game
  tree; its only writes are `vision/out/`.

### 3.5 Placement and hygiene

- Everything under `~/Tools/worldedit/vision/` (never the scratch dir — the toolchain
  must survive cache pruning), output to `vision/out/`, PNG paths reported as plain text.
- Add a `vision/` row to `~/Tools/worldedit/README.md` and a section to the
  `minecraft-schematic-builder` skill when this ships.

---

## 4. Requirements

**P0** — R1 terrain PNG from a save box. R2 render `.schem`/`.nbt`/`Build`. R3 resource
stack incl. packs. R4 cullface + flat face shading. R5 ghosted existing blocks in a
composite scene. R6 `render.json` with per-cell verdicts. R7 `--paint verdict`. R8 terrain
and build both usable at a 256-block box without swapping tools.

**P1** — R9 `--arrows` orientation annotation. R10 `--only y=N` single-level view with the
level below ghosted. R11 mirror-diff highlight. R12 `unrenderable`/block-entity
placeholder labels. R13 `--ss` supersampling and `--scale`. R14 **no prompts**: every
parameter defaulted from the artifact (§5.2), the only required argument being the input.
R15 `--levels` contact sheet. R16 `--slice y=N` section view. R17 `--paint state`.

**P2 (defer)** — biome-correct tints (needs `colormap/*.png` + a biome map), CTM
emulation, a diff mode between two `.schem` revisions, animated texture frames.

---

## 5. Features, workflow, interfaces

### 5.1 Feature list

**Views**

| view | flag | what it answers |
|---|---|---|
| terrain | `terrain <region> x0 x1 z0 z1` | where does this hill/water/cliff start; where would I cut or terrace |
| build | `build` (default) | what will this look like when it is pasted |
| plan | `--yaw plan` | top-down footprint of the whole design |
| level | `--only y=N` | just this storey's blocks — did I put the right thing in the right cell |
| section | `--slice y=N` | clip everything above N: see the inside of a room normally hidden by its ceiling |
| level sheet | `--levels` | every level as a numbered tile in **one** PNG, for scanning a vertical |

**Paint modes** `--paint material | verdict | state`
material = real textures (**the default**); verdict = one flat colour per verdict kind —
`collide`, `unsupported`, `already_in_world`, `state_mismatch`, `unresolved`,
`unrenderable` — plus the mirror-diff highlight; state = flat colour per *state string*,
so two blocks that look identical but differ in a property (`facing`, `occupied`,
oxidation) come out in different colours. `already_in_world` and `state_mismatch` were
added during round 1: the first is a cell the world already holds identically, the second
one the world holds with a different state — the live example being the
`chiseled_bookshelf` slot flags, which a paste cannot carry because they belong to a
block entity the `.schem` does not describe.

**Annotations** `--arrows` (facing / axis / hinge / rotation), a labelled stand-in for
every cell whose model has no geometry, a caption strip carrying the file, extent, box,
offset, camera, ss and every approximation the render made, and a legend mirrored in
`meta.legend` so a picture is never read colour-blind.

**Output** one PNG per view plus `render.json`: per-cell entries
`{x, y, z, state, kind, reason}` — the design's cells *and* every model-less cell the
renderer was handed — plus the counts, camera parameters, extent/box/offset, and the
asset-stack provenance (which jar/pack each texture came from).

**Camera and scale** `--yaw NE|NW|SE|SW|plan|all`, **default `NE`** (one predictable
output per run; `--yaw all` writes all four, which is how a symmetry read gets made),
`--pitch`, `--scale`, `--center/--span`, `--ss 1|2|4`, `--px-per-block N`, auto-fit to
the box. **Default scale: at least 16 px/block with `ss >= 2`** (gate A9).

**The camera is two cameras.** The five fixed views above are orthographic and remain the
default; a block must be filled as its *projected quad*, never as that quad's axis-aligned
bounding rectangle, or a block reads as a 2-D icon on a grid (gate A9 — this was a real
defect through rounds 1-2, `raster.py`'s own docstring having asserted the wrong premise).
For looking *inside* the build there is a free perspective camera:

    --eye x,y,z --look x,y,z [--fov DEG]      # world coordinates, floats allowed

`--eye` is the camera position and `--look` the point it aims at, so an interior view is
"stand here, look there". Perspective means a real divide: doubling the distance shrinks
the painted area ~4x. Faces are culled against the **eye**, not against a yaw octant, and
the painter's order sorts by distance to the eye. Both cameras can be combined with
`--slice`/`--only`/`--levels`/`--zoom`.

**Review views.** Two additions that exist for reviewing a build against the world it is
being built in:

- `--paint diff` — four categories, each one legend entry, each drawn **opaque** (this
  view is about comparing, so nothing may be muted by ghosting): `match` (the world holds
  that cell identically), `differs` (the world holds it with a different state),
  `missing` (in the design, not in the world), `extra` (in the world, not in the design).
  The four counts go into `render.json`, and `match + differs + missing` must equal the
  design's cell count. Gate A10 pins 403 / 39 / 58 / 854 for the gallery against the
  frozen room, and 0 / 0 / 500 / 0 with no world offered.
- `--compare world|design|diff|all` — one composite PNG of 2 or 3 panels, `world` first:
  the world as it stands, the design complete, and the diff. **One camera, one scale, one
  caption for all panels**, panel rectangles declared in `meta.panels` ([{x,y,w,h,label}])
  so the alignment is checkable rather than assumed. Gate A12.

**Checks beyond placement** (added 2026-10-26). A picture answers "does it look right";
these answer "does it work", and all three are numbers in `render.json` first:

| flag | section | what it answers |
|---|---|---|
| `--walk [--walk-from x,y,z]` | `walk` | standing spots the entrance cannot reach, pockets you can enter but not leave, covered spots at block light 0 where monsters spawn; `--paint walk` paints each spot's floor. Pockets touching the design are listed first. Approximate: `walk.assumptions` lists every simplification |
| `--against F` | `revision` | this design against an earlier revision (`.schem`, `.nbt`, `M.py`, `git:REV:M.py`): unchanged/changed/added/removed and the findings the edit introduced or cleared; `--paint revision` |
| `--grid N` | `meta.grid` | coordinate labels every N blocks around each orthographic view, world coordinates when there is a site; `pixel_from_design` is the exact design→pixel affine |

The verdict pass also judges a wall mount (wall torch/lantern, ladder, wall sign, button,
lever) by the block it hangs from — the side opposite its `facing`, or `face=floor|ceiling`
— instead of by the block below it.

### 5.2 Workflow — the tool never asks a question

Every parameter is a flag, and its default is **derived from the artifact**, because the
artifacts already know their own geometry and their own site:

| parameter | default source, in order |
|---|---|
| dimensions W, H, L | the `.schem`/`.nbt` own header (`verify.decode` → `dims`); or the build module's `W, H, L` constants |
| design → world mapping | the build module's `X0, Y0, Z0` (+ `ORIGIN`) — the exact mapping `existing_blocks()` already applies |
| region dir + site box | the build module's `REGION_DIR` and box; else `--site`; else the last player position out of `level.dat` |
| walk / ground level | the build module's `FLOOR_Y`, else the terrain heightmap's mode |
| camera | auto-fit the whole box, orthographic, at `NE`; `--yaw all` for the four-yaw read |

Nothing is prompted, so it is scriptable and I can run it without a human in the loop.
The one command that covers the common case points at the build script, which means the
render, the assertion results and the shipped file all come out of a single run:

```sh
cd ~/Tools/worldedit
python3 vision/vision.py build --script builds/library_gallery_above_and_beyond.py
#  → vision/out/library_gallery_above_and_beyond_{ne,nw,se,sw,plan}.png
#    vision/out/library_gallery_above_and_beyond.json
#  prints: dims 23x15x15, offset ..., 4 collisions, 0 unresolved,
#          2 unrenderable (chest, sign), self_check: agrees
```

Variations, all additive flags on the same command:

```sh
# the triage image: paint by verdict instead of material
python3 vision/vision.py build --script builds/library_gallery_above_and_beyond.py --paint verdict

# one storey, with the site's own blocks ghosted behind it
python3 vision/vision.py build --script builds/... --only y=127 --ghost existing

# a bare file with no build script: you supply dims implicitly (its header) and the site
python3 vision/vision.py build --schem "$SCHEM/ab_library_gallery.schem" \
        --site "$REGION" -119 119 313 --yaw NE --arrows

# terrain only
python3 vision/vision.py terrain "$REGION" -256 -1 -64 191 --out vision/out/site.png
```

For a build script the run also **executes that script's own `self_check()`** and prints
its result next to the render's, so the picture and the assertion are guaranteed to be the
same data. Where they disagree, that is a bug in one of them — investigate, don't relax
(the same rule as A2).

### 5.3 "Layer by layer" is four different things — keep them apart

| mode | what it is | use it for |
|---|---|---|
| `--yaw plan` | 2D orthographic footprint, per level or of the whole design | reading a layout like a floor plan |
| `--only y=N` | 3D view of **only** level N's cells, level N-1 ghosted for support context | checking one storey's furniture and its support |
| `--slice y=N` | 3D view with everything above N clipped away | seeing inside a room whose ceiling would hide it |
| `--levels` | one PNG per level, tiled into a numbered contact sheet | scanning a vertical in one look |
| `preview.py` | the existing ASCII level dump | stays: it is the low-fidelity oracle A1 checks the render against |

Plans are stored per level, so `--levels` and `--levels --paint verdict` give the fastest
"where did this go wrong" pass over a whole build.

### 5.4 Interfaces (draft, to be fixed before implementation)

```python
# assets.py
class Stack:
    @classmethod
    def from_instance(cls, mc_dir: str, world: str | None = None) -> "Stack": ...
    def resolve(self, state: str) -> Resolved          # name, props, model | Unresolved(reason)

@dataclass
class Resolved:
    state: str; cuboids: list[Cuboid]; tint_face: dict[int, int]; unsupported: str | None

# scene.py
def from_build(b: schemgen.Build) -> Scene
def from_schem(path: str) -> Scene
def from_nbt(path: str) -> Scene
def from_world(region_dir: str, box) -> Scene
def overlay(design: Scene, existing: Scene, base: tuple[int, int, int]) -> Scene
def to_world(scene: Scene, x0: int, y0: int, z0: int) -> Scene

# verdict.py
def verdicts(design: dict, existing: dict, mirror_axis: int | None = None
             ) -> dict[tuple[int, int, int], tuple[str, str]]     # cell -> (kind, reason)

# vision.py
#   vision terrain <region_dir> <x0> <x1> <z0> <z1> [--y-min N --y-max N] [--out p.png]
#   vision build   (--schem F | --nbt F | --script M.py | --module M:build)
#                  [--site <region_dir> <x0> <y0> <z0>] [--site-snapshot F.json]
#                  [--paint material|verdict|state|diff]
#                  [--compare world|design|diff|all] [--panels?]
#                  [--ghost existing|off] [--edges auto|on|off] [--arrows]
#                  [--only y=N] [--slice y=N] [--levels]
#                  [--yaw NE|NW|SE|SW|plan|all] [--pitch D] [--scale N]
#                  [--eye x,y,z --look x,y,z [--fov DEG]]
#                  [--center x,y,z] [--span N] [--zoom x0,y0,z0,x1,y1,z1]
#                  [--focus x,y,z] [--ss 1|2|4] [--px-per-block N]
#                  [--json out/render.json] [--out out/x.png]
#   vision cells   (same input flags as `build`, no image)
#
# Every flag has a default derived from the artifact (5.2); the only required argument
# is the input itself. Nothing is prompted.
```

---

## 6. Build order

M0 `assets.py` + `tex.py` resolved against the gallery palette (no rasterizer yet: assert
resolution, print the cuboid count per state).
M1 `raster.py` single-block + ladder/stairs orientation sheet → eyeball against the game.
M2 `scene.py` + `vision build --schem` on `ab_library_gallery`.
M3 `verdict.py` (`--paint verdict`, `render.json`) + §7 A2/A5.
M4 `terrain.py` + `vision terrain` on the Above and Beyond site box; then `--arrows`,
`--only y=`, mirror highlight, supersampling.

---

## 7. Acceptance tests (the truth harness)

- **A1 render ≡ ASCII.** For every level, the set of occupied cells in the PNG render
  equals `preview.py`'s ASCII set for the same file. Proves the rasterizer neither drops
  nor invents cells.
- **A2 collisions match the assertion.** `--paint verdict` collision count on
  `ab_library_gallery` equals `len(self_check()[1])` (the skipped list). A disagreement is
  a bug in one of the two — investigate, don't relax.
- **A3 orientation.** The rendered `facing` of the gallery's three stair seats and its
  lecterns matches the game's semantics (a stair seat's backrest is on the `facing` side,
  away from the desk) as measured in the built room.
- **A4 cullface.** A 3×3×3 same-block cube at `--ss 1` shows zero interior faces (no
  z-fighting, no visible sub-faces).
- **A5 coverage.** Unresolved cells = 0 across the palettes of `ab_library` and
  `ab_library_gallery`; a deliberate `everycomp:q/…` typo is reported as unresolved with
  its state string, not drawn.
- **A6 no silent failure.** Every cell the tool could not resolve or draw appears in
  `render.json` with a reason; a run with any unreported skip fails.

- **This drafted list is superseded.** The authoritative tests are `acceptance.py`
  (Hermes-owned, hash-checked against `tests/acceptance.sha256` at startup, so a green
  gate means the tests were not edited). It consults **pixels and JSON only**, never the
  renderer's own reported counts. `python3 acceptance.py` currently enforces:

  | check | what it pins |
  |---|---|
  | A0 | the gate itself is unmodified |
  | A1 | a block paints exactly ppb×ppb px, no overhang |
  | A2 | per level, the painted cell set equals the block set — in pixels |
  | A3 | cullface: `drawn == 3n²` for an n-cube, no interior faces |
  | A4 | `--script`/`--module` takes dims and site from the module's own constants |
  | A5 | a caption exists and every flagged cell carries a reason |
  | A6 | terrain luminance carries elevation **within** the modal material, and that luminance genuinely varies |
  | A7 | verdicts against the frozen room snapshot: 403 `already_in_world`, 39 `state_mismatch` |
  | A8 | every model-less cell the renderer was handed is named, with accurate reason text |
  | A9 | blocks read as volumes at the default scale: ≥16 px/block, ss≥2, and an isolated block's silhouette is an isometric hexagon (top row = one corner), not a filled rectangle |
  | A10 | `--paint diff` partitions design vs world: 403 match / 39 differs / 58 missing / 854 extra against the frozen room, 0/0/500/0 with no world, each category present in the legend *and* in the pixels |
  | A11 | the free camera is real perspective: doubling `--eye` distance shrinks the painted area ~4x, `--fov` changes the image, and the caption names eye/look/fov in world coordinates |
  | A12 | `--compare` writes 2- and 3-panel composites with panels of equal size, adjacent, labelled, all inside one image |

  `check_vision.py` is the renderer author's own harness (10/10) and is deliberately not
  authoritative.

---

## 8. Risks and open questions

| risk | handling |
|---|---|
| Resource-pack CTM / connected textures change what is drawn | Out of scope (non-goal 4); the affected states are listed in `render.json` as `ctm_approximated`. |
| Mod blocks with custom model loaders (Create kinetics, OBJ) | `unrenderable` + placeholder; never a guessed box. |
| Tint (`tintindex` on grass/leaves/water) needs `colormap/*.png` + a biome | P2; until then, samples at a fixed biome (plains) and says so. |
| Painter's algorithm pitfalls on interpenetrating geometry | Structurally impossible across cells here; asserted by A1. |
| Renderer and build assertions drifting apart | A2 pins them to the same numbers; the assertions stay authoritative. |
| Scope creep toward "pretty renderer" | The verdict paint mode is the primary deliverable; material paint is the secondary one. |

**Open questions for the user**

1. ~~Default paint mode~~ — `material`; `verdict` stays one flag away.
2. ~~One CLI or two scripts~~ — one CLI, `terrain` / `build` / `cells`.
3. ~~First target~~ — the library gallery, which had in-game ground truth.
4. ~~Where renders go~~ — `vision/out/`, path handed over as plain text.
5. Still open: whether the stand-in marker for model-less cells should be visually
   louder than today's flat dark slab, and whether `--yaw all` should become the default
   for review renders.
