---
name: minecraft-schematic-builder
description: "Use when building Minecraft structures as .schem files."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, worldedit, schematic, building, nbt]
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, worldedit, schematic, building, nbt]
    related_skills: [minecraft-modpack-server]
---

# Minecraft building via WorldEdit schematics

## When to Use

- The user asks you to build, design, or place anything in Minecraft (house, farm,
  factory shell, redstone layout, decoration, terraforming).
- A WorldEdit `.schem`/`.litematic`/structure file needs creating, inspecting, or fixing.
- A build must be handed to a player who will paste it in game rather than placed
  block by block.
- The user wants a **picture of an existing part of their world** (a district, a mountain, a
  shoreline) and has no screenshot: snapshot the region into a `.schem` and render it offline
  (see "Snapshotting a region of the world").

Author a build in Python, write it as a Sponge v2 `.schem` into the WorldEdit
schematics folder, validate it with WorldEdit's own parser, then the player runs
`//schem load <name>` + `//paste`. No manual block placing, no in-game bot.

## Toolchain (already installed)

Everything lives in the single tree `~/Tools/worldedit/` so it survives scratch-cache pruning.

- `~/Tools/worldedit/schemgen.py` — `Build` class (`set/fill/carve/box/hollow/walls/pillar/cylinder/sphere/gable_roof`,
  role palette via `Build(palette={...})`), `save(build, name, mc_version=..., origin_at=...)` for `.schem`,
  `save_structure(...)` / `structure_nbt(...)` for vanilla `.nbt`, `normalize()`, `pasted_world()`.
- `~/Tools/worldedit/verify.py` — independent stdlib NBT reader: `decode()` (Sponge `.schem`),
  `decode_structure()` (vanilla `.nbt`), `summarize()`.
- `~/Tools/worldedit/verify_suite.py` — the full pre-flight (run this before handing a file over).
- `~/Tools/worldedit/schem2nbt.py` — `.schem` → `.nbt` converter for Create / Litematica; self-verifying.
- `~/Tools/worldedit/cli_check.py` — loads schematics with the WorldEdit CLI.
- **Skill-local helpers**, in this skill's own `scripts/`: `resolve_probe.py` — which block
  states the offline renderer can actually draw, run before designing in a palette;
  `contact_sheet.py` — crop, pad and label a set of `vision.py` renders into one review sheet.
- `~/Tools/worldedit/builds/` — one script per build. Run everything with the tree as the CWD.
- `~/Tools/worldedit/bin/wecli` — **the wrapper to call**, around WorldEdit CLI 7.2.15
  (`cli/build/install/wecli/bin/wecli`, a gradle `application` project on
  `com.sk89q.worldedit:worldedit-cli:7.2.15`, repo `https://maven.enginehub.org/repo/`);
  usage `wecli -f <file.schem> [-s script.txt]`. Rebuild with `gradle installDist` in
  `~/Tools/worldedit/cli`. **Never call the binary directly** — the CLI resolves its data dir
  against the CWD and recreates a 2 MB `worldedit/` cache plus `logs/` wherever it is launched
  from (that is what the old `~/worldedit`, `~/Tools/mc-build/worldedit` and `~/logs` were).
  The wrapper pins the CWD to `~/Tools/worldedit/run/`. The scripts here use it too.
- Game folders in the instance: `minecraft/config/worldedit/schematics/` for `.schem` (shared by
  every world, so a file loaded in the test world is also available in survival), and
  `minecraft/schematics/` for `.nbt` — the folder Create's schematicannon reads and Litematica's
  default schematic directory. `schemgen.DEFAULT_STRUCTURE_DIR` is derived from
  `DEFAULT_SCHEMATIC_DIR` so the two cannot drift. **`schematic-save-dir` in
  `config/worldedit/worldedit.properties` decides which folder is live** (it resolves relative to
  `config/worldedit/`, so the nested one); the instance-root `schematics/` is the `.nbt` library,
  not a WorldEdit output dir, and `schematics/uploaded/<user>/` holds byte-identical copies the
  upload plugin makes of the files beside it — md5-verify and keep the parent when deduplicating.
  Pruning/deletion rules for both trees: `minecraft-build-workspace-hygiene`.

## Paste anchoring — measured, not assumed

WorldEdit 7.2.15 paste rule, pinned by two in-game measurements:

```
world = paste_position + (design_point - build_min) + Offset
```

so the block at

```
Offset = build_min - origin_at
```

is the one that lands at the player's feet. `schemgen.save(..., origin_at=...)` does this
for you; `origin_at=(0,0,0)` with a build drawn around the origin (negative coords fine)
means "the pad/floor centre is exactly where I stand".

**Anchor on a cell the player can stand in, not on the box's own corner.** In a room whose
box corner lies on a wall line — which is the normal case for a grid-snapped space, since
the corner is the wall's centre line — that corner is solid stone and no player can ever
stand there, so anchoring to it guarantees the first paste is misaligned. Set `origin_at`
to the design cell of the room's **inner** floor corner at the walking level (design
`(2, 1, 2)` for a three-thick wall) and the handover becomes "stand in the NW inner corner,
paste, done" — `schemgen.pasted_world(build, ORIGIN, ANCHOR_WORLD, (2,1,2))` returns the
anchor cell, which is the assertion worth running before shipping. Keep reporting the
region's own NW corner as well: the `.nbt` has no offset field, so Create's cannon and
Litematica place by that corner and the two anchors legitimately differ.

The sign here is not guessable — the first version wrote `origin_at - build_min` and a 5x5 pad
pasted with its north-west corner at `paste+(2,0,2)` instead of centred on the player. When a
position looks wrong, ask the player for the observed coordinates of two identifiable blocks
and re-derive the rule with `verify_suite.py`'s model checks before editing geometry.

**A design already in absolute world coordinates needs no local frame at all.** Feed the world
coords straight in as the build's design space and set `origin_at` to a standable cell's *world*
coordinate; `Offset = region_min - anchor` then makes `//paste` standing on that cell reproduce every
block on its designed coordinate — one `/tp` + load + paste per building, nothing to nudge. Pick the
anchor as an interior cell centre on the 8-grid (`8i+3`) that is air at feet *and* head and solid
below, in the world scan, and not one of the design's own cells. Report it as a `/tp @s x y z` line;
that is the whole handover. A region box around a building inevitably contains street, sky and the
neighbours, so say `//paste -a` in the same breath — a plain `//paste` clears the box.

## Building an interior inside an existing room

Measure the room from the save instead of asking — `worldscan.py` reads Anvil
regions read-only:

```
python3 worldscan.py <region_dir> <center_x> <center_z> <y_min> <y_max> [radius]
```

It prints the block-type census, the free-space bounding box per level (flood fill,
so window bays/walls show up as leaks) and per-level slices. Copy the `.mca` files
somewhere else first if the game is running.

`read_box(region_dir, x0, x1, z0, z1, y0, y1)` is the importable half: it returns
`({(x,y,z): "minecraft:name[key=val]"}, Counter(name))` and is the probe every build
script in `builds/` starts with. Region files that exist but were never written
(0 bytes / a truncated 4 KiB header, which is most of a fresh world's `region/`) used
to raise `IndexError` from `chunk_nbt`; they now return `None` like an absent one, so
scanning a box whose extent is unknown is safe. Other dimensions are separate trees —
the Nether and End in `DIM-1/region`, `DIM1/region`, modded ones under
`dimensions/<ns>/<path>/region/` — so point the scan at the dimension being built in.

Rules that saved a rebuild on the Above and Beyond hall:

- **Copy the room's own blocks inside your region verbatim out of the save** and
  include them, so a plain `//paste` reproduces them instead of erasing them. The
  other likely mistake is the reverse: a schematic whose region is smaller than the
  room (bounds only cover painted cells) — pass `volume=(min, max)` to `save()` so
  the file covers the whole room box, aisles included.
- **Flood-fill the floor for walkability** before shipping (see `reachable()` in
  `builds/library_above_and_beyond.py`). A bookcase row spanning the room's full
  depth walled off the window aisle: present in the plan, unreachable in game.
- **Chains have no collision in game, so they cannot block a passage.** Model the
  walk level as standable = feet and head cells free and the cell below solid, and
  count only *solid* blocks as obstacles — a model that treats your own chains as
  blockers reports dams that do not exist.
- **Compare partitions, not component counts.** A walkable area can come out still
  one piece *numerically* while its cells have been re-cut into different pieces;
  equal counts prove nothing. The test: for each area the building lets the player
  walk, its cells that remain standable must still form **one** piece — report it
  as `storey dy 1: a desk or chair dams a walkable area — 247 floor cells now in
  2 unreachable pieces`. Run it per storey, and prove the check is not vacuous by
  feeding it the layout that already failed.
- **A desk across a bay is a dam waiting to happen**: five cells of a seven-wide
  bay plus a chair either side, and the pocket behind it is walled off unless that
  bay has a second way round. Pick floor furniture only from spots a walkability
  search has proved keep every area connected — never from the bay centre alone —
  and keep the storey's through-rows empty.
- **Where the floor is a narrow bridge, hang the furniture instead.** The upper
  storeys of an atrium have floor in one band only, so a standing desk anywhere in
  it dams the corridor. A tabletop on chains with its feet two blocks above the
  walk level (feet `dy`, head `dy+1`, tabletop `dy+2`) leaves the floor untouched
  and cannot block anything — and reads better in a build whose whole idea is that
  things float.
- Alignment comes from the room's own rhythm: wall pillars, sill bands, existing
  light fixtures. Reuse its materials (this hall is sandstone/cut_sandstone floor,
  red_sandstone walls, `redstone_lamp` on `redstone_block`).
- Keep anything the room already has clear: bridge decks, railings, columns, above
  the deck. Assert it (`self_check()`), don't eyeball it.
- Directional blocks: `lectern` and `chiseled_bookshelf` `facing` = the side the
  front opens toward *for the reader/placer*; stairs `facing` = direction of ascent
  (so a chair's backrest is opposite the table). Verify from the game's own
  `assets/minecraft/blockstates/*.json`, not from intuition.

## Extending an existing interior as a Create overlay — leave air, don't copy

When the player says the build will be applied with Create's schematicannon (or
that "the mod can resolve conflicts"), the rule inverts: **do not copy the room's
own blocks in**. Draw only the new furniture and leave every cell the room
already occupies as air; the cannon places blocks on top instead of replacing
them. This is also what makes a plain WorldEdit paste wrong here — spell out
`//paste -a` (or "use the cannon") when handing the file over.

- Do the exclusion **inside `build()`**, not in `main()`. `check_build.py` re-runs
  `mod.build()` through `save_schematic()` to write the shipped file, so a skip
  applied only in `main()` is silently reverted: the gate passes, and the file on
  disk regains the collisions it was supposed to leave alone. Keep a
  `build_design()` (pure drawing) plus `build()` (drawing minus existing) split if
  you still want to report what got skipped.
- Verify the shipped artifact, not the model: read the `.nbt` back with
  `verify.decode_structure()` and intersect its positions with `worldscan.read_box()`
  of the same box — expect **0** collisions.
- Keep the ceiling/light band of the room below clear. In this hall the level
  under the new gallery floor (world y 126) holds the library's standing lanterns
  on the bookcase cornices and the bridge deck, so new floor beams have to step
  around those cells (a beam row landing on a lantern both buries the light and
  collides); pick beam rows from the room's own bay rhythm instead.
- A new floor slab belongs at the level that leaves the existing light fixtures
  just under it: y 127 here, so the library's lanterns at y 126 stay lit into the
  room and the kerbs at y 127 read as the gallery's curb. A slab at y 126 buries
  those lanterns inside the ceiling and darkens the room below.
- A new floor does not have to be a full slab. Covering a tall hall flattens the
  room below, and the player notices: pierce the new deck into light wells that
  leave the room's height and light intact. Two rules make the result safe and
  walkable: keep an **unbroken one-wide lip** along any edge the player already
  crosses (here the bridge kerbs), so stepping over that edge always lands on
  floor rather than into a hole; and add cross-walks on the room's own bay
  rhythm to tie the lip back to the furniture side. Put the wells between the
  furniture and the lip, and check the wells do not undercut anything — a
  bookcase island one column off the well edge stays supported only if the well
  stops short of it.
- The player sees furniture errors the model cannot: **plant blocks must stand on
  something** (a pot in mid-air, or a pot with no plant, is the classic tell).
  `potted_*` is the whole pot+plant block; a bare `minecraft:flower_pot` is an
  empty pot, so never place one. Assert both in `self_check()`: for every placed
  block the cell below must hold one of your blocks or one of the room's own
  (read one level above the room box too, so a chain can hang from the roof),
  and chains/hanging lanterns must have support *above*. This catches exactly
  what a player reports as "floating".
- Be conservative about what "the stairs" means: a stair-shaped chair (the
  room's own `seat()` idiom, `*_stairs` with a `facing`) is furniture, but a
  flight of stairs is a feature — if the player says there is no need for stairs,
  drop the flight, keep the chairs, and say so when handing over.
- **The chair rule, confirmed against the hall's own furniture**: a stair seat's
  `facing` is the side its *backrest* is on, i.e. the side away from the desk. The
  library's seats read `facing=east` at x -113 with the desk at x -115..-114, so
  facing points away from the table. Get this inverted and every chair in the room
  faces the wrong way — check one existing seat pair in the save before writing the
  seat helper, and reuse the same helper for every seat in the build.
- **A water source must be walled in at its own level**, not just have a floor:
  a source in a 1-wide trough flows out sideways and floods the room below. Build
  troughs with rims on all four sides at the source's own y, and assert it — for
  each water block, every horizontal neighbour must be one of your blocks or the
  room's own. Water is fine mid-build: the schematic carries `minecraft:water[level=0]`.
- **The design origin has to be the box's minimum corner.** The tooling maps
  `design = world - (X0,Y0,Z0)` and every box/collision test is `0 <= i < size`, so
  if you set the origin to a mid-room anchor and write furniture in the *other*
  build's frame, every block reads as "outside the room box" — the whole design
  fails at once. Fix the origin, then shift the literals (here by -15 in z).
- A room sized in **quarterchunk units (QC)** — 9x9x9 outer, 7x7x7 interior — reads
  as N bays by M rows with one-thick dividers and shared corner piers; measure the
  piers and the divider row and you get the grid, then the count of *open* cells
  (minus any stairwell) is the number of spaces the player quoted. The full rule
  set — the nine components, the wall/gate flags, the 13-block footprint — and
  `~/Tools/worldedit/quarterchunk/qcmodel.py`, a port of those rules that is verified against
  QCSimple's golden baseline, live in the `quarterchunk-buildings` skill.
- **Measure a wall's openings at the walking level only.** A tall hall's south wall
  can be solid at floor level while its arches start one block up, so a profile read
  at y2 invents doorways nobody can walk through and misses the real passage. Read
  y-1 (floor), y0 (feet), then up: `worldscan.read_box` of the wall column per level.
  Two consequences: count only walk-throughs when deciding what to keep clear, and a
  side arcade that opens over a stairwell has *no floor inside it* — it is a window,
  not a passage, so it must not be in the "keep clear" list (it would fail its own
  check).
- **When the player says a room "feels noisy" or asks for symmetry, take the axis from
  the building, not from taste.** Here the wall openings were already symmetric about
  design x 11 — two door pairs plus the centre — so mirroring one motif about that axis
  is what reads as orderly. Draw the west motif, draw its mirror at `2*axis - x`, and
  give the mirror its own detail cell (a `flip` flag on the motif helper) when the
  lantern/seat sits on one of a 2-wide table's cells; without that the two halves come
  out subtly different. Then keep the count low and the clearance high: no furniture
  within three cells of any arcade, and one repeated use per bay beats a set of
  different furniture.
- Measure the whole structure before designing, and say so in the handover: this
  hall's south room, undercroft, roof terrace, pool court and north loggia were
  already furnished, so the only bare interior was the hall's upper level.

## Designing on the existing terrain (terrain import)

A schematic cannot "attach" to ground it is pasted on, so the ground is **read out of the
save and written into the file**: the paste then reproduces the hillside and the design is
fitted to the heights the scan returned. `builds/terrain_fit_demo.py` is the worked example.

- **Pick the site with `vision.py terrain`**, not from coordinates alone: a 250x250 heightmap
  render shows water, cliffs and tree cover in one look, and the probe that follows can then
  demand a window with a given fall (`3..6` blocks across a 21x21 site reads as a buildable
  slope; a 28-block range is a cliff or a built district).
- **Surface = topmost non-`air` block per column** from `worldscan.read_box`, skipping
  `water`/`ice`/`snow`. Every filter on block names must split off the property string first —
  the surface id is `minecraft:grass_block[snowy=false]`, so `== "minecraft:grass_block"`
  silently rejects the whole map and leaves only windows of bare stone.
- **Carry the surface plus ~3 blocks of subsoil, not the whole column.** Down to `y_min` is a
  third of the file in stone that the game already has; three blocks under the surface block
  is what stops the turf reading as a floating crust.
- **Force `volume=(min, max)`** so the file covers exactly the site box. `save()` writes every
  cell the model does not hold as air, so a plain `//paste` also clears whatever grew in the
  box since the design was drawn — no explicit air needed.
- **Excavate with `carve()` (pop), never `set(..., "air")`.** `check_build.py`'s decode step
  drops air, so explicitly stored air is reported `lost=N` and the gate FAILs on a file that is
  in fact correct (98 cells in the first attempt). Popping the cells produces identical
  `BlockData` and an empty diff.
- **Floor plane = the ground under the house's centre + 1**, and report both numbers: the
  uphill side is a cut of `max_surface - F + 1`, the downhill side a plinth of `F - min_surface`.
  A floor on the site's *highest* ground is a 6-block retaining wall; a floor on the mean gives
  a house half-buried on the uphill face, so the centre line is the readable compromise.
- **Paths follow the terrain by construction**: place the paving *at each column's own surface
  height*, and add a stair block where the drop to the next column is more than one. A path
  drawn at one y is a floating carpet on a slope.
- **Anchor in absolute world coordinates**: feed world coords in as the design space and set
  `origin_at` to a standable path/floor cell, so the handover is one `/tp @s x y z` line, then
  `//schem load` + `//paste`. Report `Offset` and the `/tp` line, not a relative instruction.
- In the render, expect `unsupported` to be large (here 483): the lowest terrain slice has
  nothing under it inside the volume, and plants sit on their own surface block. That is the
  slice's edge, not a broken design.

## Snapshotting a region of the world (a picture of what is already there)

The same import answers "show me this part of my world": `builds/worldsnap.py <name> x0 x1 z0 z1 y0 y1`
reads a world box, writes `config/worldedit/schematics/<name>.schem`, and `vision.py build --schem`
renders a picture of it. Read-only over the save; a 61x121x61 box (96,288 blocks, 440 states) reads
in under a second, and a box crossing region borders is safe because never-written neighbour
regions return `None`.

- **Save with `origin_at=(x0, y0, z0)`** so `Offset` is 0 and the printed span is the box's own
  size; the handover is `/tp @s x0 y0 z0` + `//schem load` + `//paste`. A plain `//paste`
  reproduces the snapshot (air included, so it clears the box first); `//paste -a` adds only the
  non-air blocks on top.
- **Prove the file, don't trust the writer**: `verify.decode()` it, drop `minecraft:air`, and
  require the non-air count to equal what `read_box` returned (30023/30023, 100938/100938,
  62427/62427 across three snapshots). A mismatch is palette or varint trouble, and it is the
  only check there is — `check_build.py` does not apply to world data, and the CLI's 1.19 registry
  cannot load the modded states anyway.
- **Quote the render's own approximation counts in the handover.** A natural landscape comes back
  `unrenderable=0 unresolved=0`; a Create/tech build reports thousands of `unrenderable`
  (framed glass, machines, casings drawn as stand-ins) and a handful of `unresolved`. Saying
  "0 missing" for terrain and "1,409 stand-ins" for the city is the difference between a picture
  and a claim that the picture is exact.
- `unsupported` in the thousands is normal for a snapshot, not a defect: the box's lowest terrain
  slice has nothing under it inside the volume, and every plant sits on its own surface block.
- A red-brown cut face flecked with pale specks is **granite + diorite**, not a texture bug —
  check the census before suspecting the renderer.
- Keep heightmap boxes squarish: `vision.py terrain` draws its legend block over the lower part
  of a wide, short map, so a 161x151-cell render hides the south of the area. Render two squarer
  boxes when the whole extent matters.

## Validating a build — `check_build.py <module> [--swap <block-prefix>] ...`

1. decodes the saved file with the independent reader and diffs every block
2. writes a structurally identical twin and requires WorldEdit 7.2.15 to print
   `Loaded` for it with no exception
3. proves the twin differs from the real file only in the swapped block names:
   same dims/Offset, same palette order, identical `BlockData` bytes

`--swap` is needed for anything the CLI's registry lacks: **the WorldEdit CLI ships
block data only up to 1.19 (`data/3105.json`, even in 7.3.0), so a 1.20.1 file is
never loadable directly**. Give each not-in-1.19 variant (e.g. every
`chiseled_bookshelf[...]` state) its own unused 1.19 block as the twin replacement
so the palette size and order are preserved, and save the twin with
`mc_version="1.19"` (`DataVersion 3105`) — otherwise the CLI dies in
`FileRegistries.loadDataFiles` with a NullPointerException. Modded blocks
(`rechiseled:`, `quark:`, `create:`) need swapping too; they are only valid because
they were copied verbatim out of the room.

`preview.py <file.schem> [y] [--plan]` prints levels as ASCII with a category legend
for eyeballing the layout before pasting.

- **A module that returns a plain block dict is not a `Build`.** `schemgen.save` wants
  `.bounds()`, so wrap it (`for (x, y, z), s in blocks.items(): build.set(x, y, z, s)`) and then
  prove the file: `verify.decode(path)` it, drop `minecraft:air`, shift the drawn map by the
  same `min` the writer normalised to, and require the two dicts to be equal. That round-trip is
  the cheapest proof the palette survived, and it is the only check available when the world's
  blocks are 1.20.1-only and the CLI cannot load the file at all.

## Visual pre-flight — `~/Tools/worldedit/vision/` (offline render)

The class-level rules for a render that has to match the game — multipart conditions, rotation
senses, occlusion, the model data a simple resolver silently drops, and what a render is allowed
to declare as an approximation — live in the `minecraft-render-fidelity` skill. This section is
the tool and the commands.

The paste is the last check, not the first. Before spending one in-game, render the
design offline and look at it — `vision/` resolves every block state through the
instance's real resource stack (vanilla jar → mod jars → the enabled resource packs
in `options.txt` order) and draws an orthographic PNG plus a machine-readable
`render.json` of per-cell verdicts. Read-only over the game tree; writes only to
`vision/out/`.

```sh
cd ~/Tools/worldedit/vision
python3 vision.py build --schem '<game>/config/worldedit/schematics/ab_library_gallery.schem' \
  --paint material --yaw NE --ss 2 --out out/gallery.png          # what the game will draw
python3 vision.py build --schem '<same>' \
  --site '<game>/saves/<world>/region' -119 119 313 \
  --paint verdict --json out/render.json                        # collide/unsupported/mirror
python3 vision.py terrain '<game>/saves/<world>/region' -200 60 240 400   # shaded heightmap
```

- **Use `--paint verdict` (the mode that pays)**: collide = the hall has something in
  that cell (what `self_check()` calls *skipped*, count-equal — disagreements between
  the two are bugs, investigate); unsupported = nothing below and not a hanging id;
  unresolved = a bad id the game would refuse (`Unknown block`), reported with its
  state string, never drawn; mirror = counterpart across a declared axis differs or
  is missing.
- `--arrows` paints a red arrow over every cell whose state carries
  `facing`/`axis`/`hinge`/`rotation` — the cheap way to spot the inverted chair rule
  (a seat's backrest on the `facing` side) that caused the gallery's seating bug.
- `--only y=N` + `--yaw plan` shows one storey with the level below ghosted;
  `--ss 2` supersamples for hairline panes and chains.
- **Probe every id you mean to design in before drawing anything** — `scripts/resolve_probe.py`
  prints `ok` / `NOGEOM` / `UNRESOLVED` with the resolver's own reason for each state. Two
  classes bite, and both render as a labelled stand-in rather than failing the build: (a) an
  **added model loader** — Rechiseled's `*_connecting` paving, which is this pack's dominant
  street paving, is a `fusion:connecting` model and resolves with no geometry at all; (b) a
  **bare id for a multipart block** — `minecraft:stone_brick_wall`,
  `createdeco:andesite_catwalk_railing` and the pack's `amendments:wall_lantern` have no
  geometry until they carry their `up`/`east`/`north`/`south`/`west` props, so give a wall
  those props or use `minecraft:lantern` where a wall lamp is wanted. An id the world really
  contains can still miss offline (`minecraft:pearlescent_froglight` → "no variant matches
  state"): swap in the sibling the same palette uses (`sea_lantern`).
- **Keep the real ids in the artifact; substitute for the render only.** Put the stand-ins in a
  `SUB` dict applied inside `build()` behind an env flag (`QC_RENDER=1`), print them in the
  handover as a declared deviation, and never design in the substitute — the `.schem` is what
  gets pasted, so a palette chosen for the renderer's convenience ships the wrong blocks.
- **Do not dress a flat design in context geometry.** Two building faces either side of a road
  cell (a "street canyon") hid the entire road in the SE isometric, and the walls also read as
  the design in the picture. Render the cell alone, and let the caption say what surrounds it.
- **`--pitch` and `--px-per-block` fight.** The frame is the design's declared volume x
  `--px-per-block`, so raising the pitch widens the projection past the frame and crops the
  design at its edges. Keep the default pitch, or drop `--px-per-block` when you raise it.
- **The caption is half the PNG.** The drawing occupies `meta.map_w` x `meta.map_h` at the
  top-left (or above the caption when the map is portrait); every contact sheet crops to that.
  Compose review sheets with `scripts/contact_sheet.py` — tiles cropped, padded and labelled
  there, because the render's own caption cannot be turned off and mislabels are worse than no
  labels. That helper reads the `.json` sidecar, so pass `--json` on any render destined for a
  sheet; without one, the drawing ends at the first fully-empty pixel column past x≈150 (the
  caption's text fills every column to its right) — crop there and the tile is clean.
- **Price a render before starting it.** One yaw per invocation at `--ss 1` and `--px-per-block
  4..6` is the working setting: cost grows with pixels *and* with distinct states, so `--yaw all`
  (four frames) at `ss 2` on a 61x121x61 / 440-state box overruns a 3-minute call, while one yaw
  of the same box is ~105 s at ss 1 and ppb 4, and a 41x106x41 box ~40 s at ppb 6. Shrink the box
  rather than the quality, and run long renders with a generous timeout instead of retrying smaller.
- The harness `python3 check_vision.py` runs the PRD acceptance tests (render ≡
  ASCII, collide == assertion, facing semantics, cullface, zero unresolved on the
  shipped palettes). Run it after touching assets.py/raster.py.
- Declared limits (they appear in `render.json`, not as lies): block entities draw
  as a placeholder box, no CTM/connected textures, fixed plains tint on
  grass/leaves/water, element-level `rotation` and per-face `uv`/`uvlock` not applied.
  Keep that list complete — an unapplied model feature the render does not name is the
  same defect as a wrong face label. Where the render and the game disagree, the game
  wins.
- **Occlusion is the renderer's most fragile rule — assert it against the game's own
  rule, not against pixel counts.** The game hides a face only when the neighbour can
  occlude *and* its shape is a full face in that direction (`Block.shouldRenderFace`).
  Two bugs of this class passed a suite that counted pixels, silhouettes and cull
  totals, and were found by the player's eye, not the harness: (a) culling against
  cells the view does not draw — `--slice y=N`, `--only y=N` and the free camera's
  behind-the-eye skip filter the *drawing* list while the culling set came from the
  whole scene, so every face a cut exposed got hidden and you saw the background
  through the block (a 2-high column clipped to one block painted 301 px where the same
  column with that block deleted painted 449); (b) culling against any occupied cell
  rather than an occluding one, so glass, potted plants and banners each ate their
  neighbour's face (406/348/440 px against 449 alone). The cheap catch for (b) is a
  **monotonicity test**: adding a see-through or inset block must never *reduce* the
  the painted area. Any check that only counts what was drawn cannot see either bug.
  - **The variant `x`/`y` rotations have a sense, and it is not guessable.** Both matrices in
    this renderer were written with the sign reversed, so every rotated model drew mirrored
    while its faces kept the names the angle asked for — a picture that looks entirely
    plausible. Anchor each on the game's own files instead: `oak_stairs` asks `y: 90` for
    `facing=south` and its base model's tall half sits at `x 8..16`, so `y: 90` must carry
    east→south; a rod's `facing` is the direction it *points*, so `end_rod`'s 4x4x1 mount
    plate (the element carrying `cullface: down`) lands at the far end and `lightning_rod`'s
    4x4x4 tip at the near one; `oak_button[face=wall]`'s body must end against its wall.
    Apply x first, then y. **Test at 90°, never only 0°/180°**: a rotation check built from
    `facing=east`/`west` is mathematically blind to a sign error, which is exactly how one of
    these bugs survived every round of its own harness.
  - **Model data a simple renderer quietly drops, and the symptom**: element-level `rotation`
    (vanilla `chain` rotates both crossed planes 45° about Y — so a chain is an **X**, and
    drawing them axis-aligned gives a **+**) and per-face `uv`/`uvlock` (they decide which way
    round the rod rects come out on coplanar zero-thickness planes). Both leave the *shape*
    right and the look wrong, so no pixel or count check catches them: grep a model's JSON for
    `"rotation"` / `"uv"` before claiming it is drawn faithfully.
  - **Measuring a fix's blast radius**: resolve every *distinct* state in the design **and** in
    a world box around it, once per commit, and diff stable numeric digests, counting in code.
    Three traps produced a wrong report here: reading the frozen room snapshot instead of the
    design module (wrong scope, 23 states instead of 31), a digest formatted with `%.2f` where
    `-0.00` vs `0.00` reads as a change (signed-zero dust makes a fix look like it moves blocks
    it does not), and `diff | grep -c` over those digests as the tally. Always quote the
    denominator with the count.
  - **In a machine-readable sidecar, one word must mean one quantity.** A count printed as
    `counts.get(kind, 0)` cannot be told from a measured zero when the key is simply absent —
    store every key the summary prints, zero included — and a drawing counter reusing a
    resolution kind's name (`meta.faceless` for cells drawn with no geometry beside
    `counts.faceless` for a kind) makes both unreadable. Names that read as kinds are reserved
    for kinds.
- **The review views** (all in `vision.py`): `--paint diff` (match / differs / missing /
  extra against the world), `--compare world|design|diff|all` (side-by-side panels, one
  camera and one scale, rectangles declared in `meta.panels`), and
  `--eye x,y,z --look x,y,z [--fov]` (free perspective camera for looking *inside*; the
  frame is fixed at the design's declared volume x `--px-per-block`, so framing is the
  eye distance's job — stand at player eye height, 1.6 above the floor, or the view
  reads as a flat cutaway — and `--yaw`/`--levels` are refused with a reason). The
  numbers printed inside a PNG are caption-sized and get misread by eye *and* by vision
  models: `render.json` is the record, the caption is decoration.
- **What the interior camera is for, and its four limits.** It is a real perspective camera —
  faces culled against the eye, painter-sorted by eye distance, perspective-correct UVs — and it
  answers what no isometric view can: sightlines down an aisle, whether a room reads as enclosed,
  how furniture sits against a wall. Before trusting an interior frame: the frame is the design's
  silhouette at `--px-per-block` while `--fov` only sets its angular height, so you cannot compose
  the shot and a wide fov lets the near floor eat half the picture; an eye three blocks above the
  floor reads as a doll's-house slice, so compute the height (floor level + 1.6); an eye that lands
  inside a solid cell is detected and *declared in the caption* but the frame is unusable — re-aim
  rather than debug it; and the caption takes a large share of an interior frame (there is no
  caption-off), so take the numbers from `render.json`.
- **Rechiseled blocks render as slivers, not surfaces, and that is not the loader's fault alone.**
  Every variant — the `*_connecting` family *and* the plain ones (`stone_small_bricks`,
  `stone_tiles`, `cobblestone_brick_paving`) — is drawn through the mod's own model layer:
  `*_connecting` reports `no model geometry … custom model loader 'fusion:model'`, and the plain
  ones resolve `ok` but draw as a slab-like bar per block, so at 1:1 a whole floor of them comes
  out as venetian blinds. That is most of Othplein's road surface. Design in the real ids and
  substitute **vanilla** blocks for the picture only (`qcroads.SUB` behind `QC_RENDER=1`: paving →
  `polished_andesite`, kerb → `stone_bricks`, accents → `cobblestone`, glowstone tiles →
  `glowstone`), chosen for *contrast between courses* rather than likeness, since the road's whole
  read is carriageway vs kerb vs pier at three textures. Say in the handover which were stand-ins.
  - The same trap for **Create's track**: `create:track[shape=xo]` resolves `ok` but its model is
    built from element-level rotations the renderer does not apply — two straight rails come out
    as a scatter of ties. Substitute `minecraft:rail[shape=east_west,waterlogged=false]` for the
    picture and keep the real id in the file.
  - Blocks that resolve to no geometry for a **different** reason, all found the same way: a bare
    `minecraft:stone_brick_wall` / `oak_fence` needs its connection properties
    (`[up=true,east=low,north=low,south=low,west=low,waterlogged=false]`);
    `createdeco:andesite_catwalk_railing` needs the east/west pair it spans (all-false = nothing);
    `amendments:wall_lantern` has no model at all offline (use `minecraft:lantern` in a render-only
    frontage); and `minecraft:pearlescent_froglight` comes back **unresolved** — "no variant matches
    state" — even though the world contains it, so draw a kerb light as `sea_lantern`.
  - A **lintel or beam is reported `unsupported`** by the per-column check (12 cells for a 9-wide
    beam carried on three pillars). That is the model's rule, not a mistake: say so instead of
    rebuilding a real lintel into stilts.
- A model that genuinely omits a face must be *named* in `render.json` and the caption,
  never filled with invented geometry — but check `multipart` before blaming a block
  entity. Vanilla `chiseled_bookshelf` looks like a five-face box with an open front and is
  *not* drawn by a block entity: its blockstate is 52 `multipart` parts, one per slot,
  conditioned `{"AND": [{facing}, {slot_N_occupied}]}` and textured
  `chiseled_bookshelf_occupied` / `_empty`. A loader that evaluates plain property maps and
  lists but not the `AND` key resolves the shelf to its base model alone — front missing, an
  occupied shelf pixel-identical to an empty one, and the plausible-sounding excuse ("a
  block entity draws it there") false. What a paste genuinely cannot carry is the shelf's
  *inventory* — the block entity — so `slot_N_occupied` returns false in the world and every
  shelf shows up as a state mismatch in a design-vs-world diff. Same trap for every
  `multipart` blockstate: fences, walls, panes, gates, redstone. And a JSON `true` in a
  `when` map means the property *is* true — only `""` is the wildcard — so treating `true`
  as "any value" applies parts that should not apply (a Quark framed pane with `west=false`
  grew a west arm) and, when it returns early, silently ignores the rest of the condition.

## Workflow

1. Write the build as a Python script next to `schemgen.py`; use semantic roles
   in `Build(palette={...})` so a build can be re-skinned without touching geometry.
2. `schemgen.save(build, name)` → default directory is the game's
   `config/worldedit/schematics/`. Design **ground at y=0 with (0,0,0) as the point
   that should land at the player's feet**; negative coords are fine — `save()`
   normalises to a non-negative region and stores the Offset that anchors it.
   `save()` prints the size, the offset and the span relative to the paste position.
3. Run `python3 verify_suite.py`: it must print `ALL CHECKS PASS`.
4. Tell the player: `//schem load <name>` then `//paste` (add `//rotate 90`, `//flip`,
   `//move`, or `//paste -a` to keep existing blocks). Cheats must be on: in a
   single-player world either enable them at creation or Esc → Open to LAN →
   Allow Cheats ON (a source-level `level.dat` edit is lost when a running world saves).
5. Expect the player to dry-run it in a test world and `//move` before pasting in a
   survival world — do not assume the first paste is the final placement.
6. **Optional: export `.nbt` for survival (Create / Litematica).** After the `.schem` exists,
   `python3 schem2nbt.py <file.schem> [--air] [--out DIR]` writes a vanilla structure template
   into the instance's `schematics/` — the folder Create's schematicannon reads and Litematica
   loads. Or call `schemgen.save_structure(build, name, origin_at=...)` next to `save()` to emit
   both formats in one go. Nothing needs re-authoring for this step: it is a format change only,
   and   `--air` is the one choice to make (see the `.nbt` section below).
7. **When the ask is a review pass** ("build ten and I will rate them"), treat it as a design
   catalogue, not ten sizes of one thing: vary one axis per candidate, save each as its own
   `.schem` so the rated winner is directly pasteable, and render each candidate twice —
   `--yaw plan` and `--yaw SE` — into one labelled sheet per view (`scripts/contact_sheet.py`).
   Report the render's declared substitutions next to the sheet, and expect a round of revisions
   from the rating before anything is pasted into a world.

## Sponge v2 .schem format facts (verified against WorldEdit 7.2.15 bytecode)

- gzip'd NBT, root compound named `Schematic`.
- `Version` Int 2, `DataVersion` Int (`1.20.1` = 3465, `1.19` = 3105, `1.20.1` target for C&B),
  `Width`/`Height`/`Length` **Short**, `Offset` **IntArray of exactly 3** ints,
  `PaletteMax` Int (must equal palette size), `Palette` compound `state -> index`,
  `BlockData` ByteArray indexed **y → z → x** (y fastest).
- `BlockData` in v2 is a **varint** stream (7-bit groups, LSB first, continuation bit),
  not bit-packed (that is v3). Every cell must be emitted — short data throws.
- `Metadata` is optional but `WEOffsetX/Y/Z` inside it must be **Int** tags if present;
  as strings WorldEdit throws "WEOffsetX tag is not of tag type IntTag" and the paste never happens.
- Include `minecraft:air` in the palette (index 0) so pastes clear the volume; tell the
  player about `//paste -a` when that is not wanted.

## Vanilla structure .nbt facts (verified against the game's own files)

Create's schematicannon reads **`.nbt` only**, and Litematica loads vanilla structure files too
(converting internally), so one `.nbt` covers survival on both. Verified against four files the
game itself wrote (`schematics/ab_library.nbt`, `room.nbt`, `tmp_dinner_room.nbt`, and the vanilla
generated `kubejs/data/cabin/structures/log_cabin.nbt`):

- gzip'd NBT, root tag name `''`, keys `DataVersion`, `size`, `palette`, `blocks`, `entities`.
- `size` is a **List of Int** in x, y, z order — not the Shorts the Sponge format uses.
- `palette` is a List of Compound `{Name: String, Properties: {k: String}}`, and `Properties` is
  **omitted entirely** when the block has no properties. WorldEdit's one-string states
  (`minecraft:oak_stairs[facing=east,half=bottom]`) must be split apart — `schemgen.split_state()`
  does it.
- `blocks` is a List of `{pos: List&lt;Int&gt;[x,y,z], state: Int}`, plus an optional `nbt` compound for
  block-entity data.
- **There is no offset field.** The paste-anchoring model above applies to `.schem` only; a `.nbt`
  is a bare region whose (0,0,0) corner is its origin, and Create/Litematica decide placement.
- An empty list must declare element type **0**, not 10 — all four reference files write
  `entities` as elem_type 0, len 0. `schemgen.t_list_compound` handles this.
- **Sparse by default, and that is what the game does**: the game's own saves list only non-air
  blocks (425 of them for the library, zero air entries), so the schematicannon places blocks on
  top of existing terrain instead of clearing the volume. `schem2nbt.py --air` writes the full box
  when the paste *should* clear. `schemgen.save_structure(..., include_air=True)` does the same.
- Block-entity payloads (chest inventories, sign text) are not carried: the `.schem` does not hold
  them and the `Build` model cannot express them. The game fills in defaults on paste, so this is
  only a loss if the build's value was inside a container.

**Ground truth for this converter**: converting `ab_library.schem` reproduces the game's own
`ab_library.nbt` of the same build exactly — all 425 blocks and every block state identical, at a
1-column region offset (the in-game save selection was 21 wide, the schematic region 23). When
changing the exporter, re-run that comparison; a mismatch in *content* means the writer regressed,
while a region-margin difference is the player's selection, not a bug.

## Pitfalls

- **A design list exported by a script can carry BARE ids** (`chest`, `oak_stairs`, `moss_carpet`)
  while the module that drew it added `minecraft:` on the way in: 1,048 of Othplein's 1,501
  `design.json` rows were bare, and written straight into a palette they make WorldEdit print
  `Unknown block chest` and place **air**. Namespace at load time (`if ":" not in head`) and
  assert it on the *decoded* file. A CLI twin that swaps "every state without a namespace" hides
  exactly the entries that were broken — the tell is that the twin wants a spare 1.19 block per
  distinct state (60 here, when the tally said only ~17 ids were modded). Count the states you are
  about to swap and compare that number with the build's own modded-id list.
- The WorldEdit **CLI can only read data versions it ships registries for (≤ 3105)**,
  Validate the encoder with a `mc_version="1.19"` twin of the build and prove the
  1.20.1 file is byte-identical apart from the DataVersion int (that is what
  `verify_suite.py` does). Never "fix" a failure by shipping the file at 3105.
- **Journal every write.** `Build.set` overwrites in silence, so a later element
  can erase an earlier one — a desk's flower pot clobbered by an atrium chain drawn
  afterwards passed a collision check that only ever consulted the *room's* blocks.
  Draw through a wrapper that counts writes per cell and fail the self-check on any
  cell drawn twice.
- `ClipboardFormats.findByFile` returns null for a path that does not exist →
  "Unknown file provided!". Pass the real absolute path.
- Its metadata reader is not the only strictness: `PaletteMax` mismatch and a
  `BlockData` length that is not W*H*L both throw before any blocks load.
- Do not write into a world's region files while the game is running; writing a
  `.schem` into `config/worldedit/schematics/` is safe at any time, but WorldEdit
  caches its schematic list — a newly saved file needs `//schem load` (it re-scans)
  and worlds needing cheats must be reopened via Open to LAN.
- Keep the toolchain and the CLI under `~/Tools/worldedit/` (never in the scratch dir) so cache
  pruning cannot break the validator mid-task. That tree is deliberately self-contained: one
  directory holds the Python toolchain, the gradle CLI project and the CLI's runtime dir.
- Reach the CLI through `~/Tools/worldedit/bin/wecli`, not the binary under `cli/build/install/`:
  the binary recreates a 2 MB data cache and `logs/` in whatever directory it is launched from.
- Editing a `.schem` by hand will not update an already-exported `.nbt` — the two are separate
  files and the export is a one-way conversion. Re-run `schem2nbt.py` after any geometry change.
- **Block-entity blocks (chests, barrels, signs) do not render in a schematic _preview_ at all**, while a paste places them correctly. Create's cannon hologram, Litematica's ghost and WorldEdit's `/preview` all draw them as nothing. When a player says "I didn't see the chests", ask whether they mean the preview or the placed result before touching block ids or states, and hand them one absolute world coordinate to `/tp` to so they can check the real thing. Two round-trips were spent re-authoring a chest bank that was correct from the start.
- A palette entry the pack cannot resolve is replaced with air **and WorldEdit prints `Unknown block <id>` in chat** — so an unresolvable block never fails silently, and that chat line is the cheapest thing to ask for. Modded ids in particular are generated rather than authored: EveryCompat ids read `everycomp:<module>/<wood-mod>/<wood>_<block>` (`q` = Quark, `af` = another_furniture), the module can be switched off in the pack's own `config/everycomp-entries.toml`, and one wrong namespace character is enough to make the block air. Have the player confirm the id in EMI/JEI before it goes in a build.
- Files written to the instance's schematics folder are visible in every world of that
  instance — no need to copy them per world.
- Confidence ladder actually used here: independent decode round-trip < WorldEdit CLI
  "Loaded" < the player's in-game `//schem load` + `//paste`. Only the last one proves
  the game accepts the file; all three passed for this generator on 1.20.1 (DataVersion 3465).
