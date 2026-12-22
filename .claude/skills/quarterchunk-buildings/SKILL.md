---
name: quarterchunk-buildings
description: "Use when building Quarterchunk (QC) Unit buildings."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, quarterchunk, qc-unit, building, schematic, create-mod]
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, quarterchunk, qc-unit, building, schematic, create-mod]
    related_skills: [minecraft-schematic-builder, minecraft-interior-design]
---

# Quarterchunk (QC) Unit buildings

Verified QC geometry, the nine components, the wall/gate flags, the in-world constraints, and
the `qcmodel.py` tool — for designing, decorating or generating a QC Unit building in Minecraft
(and for changing QCSimple / QCCore).

A **Quarterchunk (QC) Unit** is the modular room of the user's own building system: a 9x9x9
cell on an 8-block pitch that shares its boundary plane with every neighbour. Their tooling is
`~/Projects/QCSimple` (JavaFX editor, `.nbt` export) and `~/Projects/QCCore` (Fabric 1.20.1
in-world editor, `/qc`). The user intends to have QC buildings built for them — treat these
rules as the contract, not as suggestions.

**Which rules are current (user, 2026-11-17):** "qcsimple is outdated QC rules. the newest QC
guidelines are in ~/Tools/worldedit … many of the old components in qcsimple such as \"column\"
and \"row\" \"inner_column\" don't apply anymore." The current rules are `qckit`'s (see
*Templates first: `qckit`* below, `references/templates.md`; `builds/QCSYSTEM.md` for the road's geometry only, see its status note); QCCore
ports them. The unit geometry below still holds, but the nine components, `qcmodel.py` and its
QCSimple golden check describe the legacy QCSimple unit: use them to read or convert old QCSimple
layouts, not as the standard a new build or a QCCore change is held to.

The **house style** — light placement, window placement, exterior decoration, column thickness,
block diversity and roads, measured out of the user's own Othplein world — is
`references/conventions.md`. The geometry below says what a QC Unit *can* be; that file says what
the user's buildings *are*, and it takes the **above-ground** levels (walk y 63 upward) as the
reference, with the underground White Palace marked wherever it does something heavier of its own.
A build that ignores it looks wrong even when the geometry is right.

## When to Use

- A build in the **Create: Above & Beyond** instance (or any QCCore world) is a QC building.
- The player says a space is "N QC spaces / QC units" or asks for a room measured in them.
- Building, decorating, re-styling or extending a QC building; measuring one before designing.
- Changing QCSimple or QCCore, or converting a QC layout into `.schem`/`.nbt`.

## The unit (geometry verified against QCSimple's golden baseline; still current)

- Cell **9x9x9**, units spaced **8 apart**: an origin is `(8dx + a, 8dy + b, 8dz + c)`, so
  **local 8 of one unit is local 0 of the next** and neighbours *share* the boundary plane.
  A run of N units is `8N + 1` blocks long, not `9N`.
- `boundaryCount` = how many of `x, y, z` sit on `0`/`8`: **3 = corner cube**, **2 = the 12
  edges** of the box, **<=1 = interior**. Components branch on this number.
- Interior void **7x7x7**: local `1..7` in x and z, `1..7` in y. Local `y = 0` is the storey's
  floor plane and local `y = 8` is both the ceiling of that storey and the floor of the one
  above. **Walk level = local y 1** (feet), head at `y 2`; storeys are 8 apart and a storey is
  7 blocks tall.
- Editor/QCCore **layers start at 1**; layer 1 is the player's own cell.
- `north = -z`, `east = +x` (UnitSide). Inside a unit, looking north = decreasing z.

## The nine components (legacy QCSimple) — what QCSimple places

| Role | Where it goes | Direction |
|---|---|---|
| **framework** (1 block id) | the **12 edges** of the box; each corner cube is fattened by **+/-2 blocks along the three edges through it**, plus "transition" cubes one voxel outside the boundary where the diagonal neighbour is missing | sticks out 2 at a free end |
| **floor** (1 id) | the **7x7** at local `y = 0` *and* `y = 8` of every unit | interior only |
| **row** (1 id) | one block outward, on the boundary ring of every floor/ceiling level | 1, outward, exposed sides only |
| **column** (1 id) | the exposed **vertical edges**, an L-shaped quoin of `2 + 2 + 1` blocks (2 along each outward axis, plus the diagonal cube) at `y = 1..7` | 2, outward |
| **wall** (1 id) | one block **below the bottom storey's floor** and **above the top storey's ceiling**, on the ring voxels — the exterior skin of the foundation and the top slab | 1, vertical, exposed only |
| **outer wall** (7x7x1..3 structure) | stamped on **every exposed face**, anchored on the boundary plane; a structure deeper than 1 grows **outward** | outward |
| **inner wall** (7x7x1..3) | the shared plane between two units that **both** flag the wall and no gate | straddles the plane by 1 when 3 deep |
| **gate** (7x7x1..3) | same as an inner wall but with a passage — and it **never overwrites** existing blocks | as inner wall |
| **inner column** (3x7x3) | the crossing point of a **2x2 group of units that share no inner wall and no gate**: a shaft at the crossing plus 3-wide caps at both storey planes | at the crossing |

**Rule of thumb: only the building's skin carries decoration.** An interior unit — all six
faces shared with neighbours — places nothing but the framework edges and the 7x7 floor. Row,
column, wall and outer-wall decoration exist **only on exposed faces**, so leaving the perimeter
plain is what makes a big QC building look cheap.

## The flags, and why a wall goes missing

- Each unit carries a **wall** and a **gate** flag per horizontal side (N/E/S/W).
- A border is drawn only when **both** units flag it: `unit.hasWallS() && south.hasWallN()`.
- Anchors: inner structures are stamped from the **south and east** sides only (north/west
  throws `IllegalArgumentException`); the east stamp is the south pattern rotated 90 deg
  clockwise. A 3-deep structure straddles the border plane by one block (`outShift`).
- Wall and gate flags must agree on **both** sides, and the gate/no-gate case must match the
  component (`acceptsGateSides()`). A gate where a plain wall is wanted (or the reverse) is the
  classic wrong-looking border — check the pair, not one unit.
- Detection when reading a build back: a border counts as a gate when its middle band is empty
  (`hasAnyBlock` over the doorway rectangle).

## In-world rules (QCCore)

- A build is refused unless: creative, non-empty, **<= 4096 units**, every layer key **>= 1**,
  the framework id resolves to a real block, each component's size is valid, and it fits the
  world height. Failure wording is user-visible contract.
- `clearFootprint` runs before placing: the 9x9x9 cell **plus a 2-block shell outside every
  exposed face**, never touching another unit's cell. So the footprint of **one isolated unit
  is 13x13x13** — plan the hole you are filling at 13, not 9.
- Align (`U`) snaps a placed building to a residue per axis, `(8x+a, 8y+b, 8z+c)`, by walking
  the connected units.
- Recorded smoke test: one isolated unit = **13x13x13, 750 blocks, 6 palette entries**. Use it
  as a sanity number for palette/style experiments.

## Templates first: `qckit`

For any new QC building or road network, start from `~/Tools/worldedit/quarterchunk/qckit/`:
draw the layout as a character map, choose the blocks for each road character and a template +
the blocks for each building character, set keywords, `build().report()`, `save()`. It
places the nine components in the house style, keeps roads to the 7-wide contract and runs
the width / ownership / door / reachability checks. Full reference:
`references/templates.md` (with the call shape; there is no stock example district).

**Thick column**: `piers="thick"` reproduces QCSimple's column (2 out at every exposed vertical
edge, bay joints included, + the corner diagonal). The road gives way under it, so street rows
narrow at the joints, and an upper storey's setback never hangs a column over the street. Soften
where columns start and end **per building with the `column_base` / `column_cap` roles** (plinth
course + stepped stair cap; `finish=soften(cap=, base=)` from qckit sets the same roles), not in a
template. Details in `references/templates.md`.

**Design the outer walls, do not just glaze them.** The skin is what the player sees; a
facade is a *piece* designed in depth (`qckit/facades.py`): arched, twin, lancet, oculus,
bay, balcony, timber, arcade, pilastered, louvred, diaper, mullioned, framed, french, plus a
`portal` round each door. Vary it per storey (`facade_ground` / `facade` / `facade_top`),
along a run (a list is a mirrored rhythm: `["bay", "timber", "timber"]`), at the ends
(`facade_end`), on blind faces (`facade_blind`) and per unit (`facade_at`). Pick the pieces
for the building's character and give the dressings (`accent`, `trim`) a block that
contrasts with the wall — a dressing in the wall's own colour disappears. Check the pieces in
close-up with the probe, not only in the district view.
`report()` notes a building whose every face carries one facade (two storeys or a run of
three): vary it, or keep it only when one skin is the point (a glasshouse). Blind walls
(qc_raw) are never noted. Since 2026-12-09 (#150) every template brings its own ground storey
and end bays (`building.TEMPLATE_PIECES`), so a plain building already follows the rule; set
`facade` yourself and the template's pieces step aside (name them too if you want them).
The builds made before pin `Plan(..., pieces=False)`; `builds/trial_template_pieces.py`
shows each template with them.

**No default blocks.** The defaults are the *house style* (where frames, lights, cornices,
sills, doors and road lanes go — `references/conventions.md`), never the block ids. For every
build, choose the most suitable block for each role (building and road) for that build's
function, site and neighbours, and pass the choices with `blocks={...}` — `qckit` has no
preset palettes and raises on a role nobody chose. There are no semi-finished stock buildings
to pick from either: the old stone-brick/deepslate palettes, the dark-prismarine `kerb_lane`
and the `qckit_demo`/`qckit_sample` districts were removed (the user found them not
beautiful) — never rebuild them as a starting point. Say in the handover which block you
picked for each role and why.

## Scale bar for QC Shorts builds (user, 2026-11-22)

"many buildings in this batch 5 aren't big, complicated, and creative enough ... the batch 2 and
batch 3 are generally very good. but batch 5 only the grand library is relatively good."
Measured from the placed `.schem` files:

| | footprint (blocks) | placed blocks | example |
|---|---|---|---|
| batch 2-3 (good) | ~100x63 to 143x103, copper helix 112 tall | 37k-83k, most 45k+ | bazaar, foundry, cathedral close, white citadel, alpine village, arena |
| batch 5 (too small) | 55x55 to 127x47 | 11k-32k | lighthouse 11k, observatory 14k, tram depot 21k, clock tower 22k |

So every Shorts build is a **district or complex, not a lone landmark**: several linked
structures around one idea, at least ~100x63 blocks and ~40k placed blocks, with one signature
move the viewer remembers (the helix, the citadel's walls, the arena ring). When a vote option
names a single object ("a radio tower", "a bell tower", "a granary", "a mill pond"), the object
is the centrepiece and the build may go beyond it to reach the size: the precinct around it (a
broadcast compound, a monastery close, a grain estate with silos, barns and a rail siding), or the
object itself at mega-building scale (user, 2026-11-22: "you can still build more than that to make
sure the same size, and you can make the object itself larger too, like a mega-building clock
tower"), or both. Check the numbers above on the
written `.schem` before calling a candidate done. When choosing the next round's vote options,
pick ideas that can carry that scale and give them district-sized ghost shapes (round 5's
3x3x10 / 5x5x6 ghosts invited lone towers).

**Batch review sheet** (user, 2026-11-28: "render the batch buildings in the same way as batch 2
and batch 3 in out/review, after completing them"). Once a batch's builds are all done, before the
Blender render:

```sh
python3 blender/review_sheet.py --out out/shorts/review/batch<N>.png \
    "qc_<name>=<Title> — <one-line description>" ...      # one arg per build, in batch order
```

One row per build: numbered caption, SE isometric left, 6 px/block plan right (render-only twins,
renders in `vision/out/review/`; ~3 min for 7 builds, CPU). `--no-render` recomposes. Read the
sheet before handing it over.

## Workflow for a build request

Never place blocks one by one. Work in these stages, and say which stage you are in.

1. **Measure the site** (read-only). `qcanalyse.py` on the destination box, with the *right lattice
   for that complex*, gives the cell map, which cell sides are open/walled, and the palette actually
   in use there. A complex's lattice is its own residue per axis; a cell side is a wall when it is
   mostly blocked, a gate when it has a floor-level passage (windows do not count as passages).
2. **Design the components.** Pick the entity type (room, hall, tower, road, plaza, farm, station…)
   and give each of the nine QC roles a block id plus the per-type choices: wall/gate per side,
   door, window, light block, interior motif. Choose each id for this build (no default blocks,
   see above), informed by the palette step 1 found — never invent a family.
   House defaults: interior void **7x7** (local 1..7) with walls **1 thick on the shared boundary
   plane** and all decoration growing outward, a **wall-mounted light at walk+6 centred on each wall
   face**, and a glazed curtain wall of `create:framed_glass[_pane]`. The White Palace's 2-deep
   outer walls / 3-deep partitions (hence its 5x5 interiors) are that building's own style — the
   reference for the house style is the **above-ground** city, y 63 upward.
3. **Design the layout.** A complex is a *cell map*: which cells exist, which are rooms versus road
   versus void, and the wall/gate flags on every shared side — that is exactly QCSimple's layer
   model, so the layout converts straight into `Layout` + `QCUnit` flags.
4. **Generate** with `qcmodel.export(layout, palette)` → sparse block map → `schemgen.py` → `.schem`
   for WorldEdit (`//paste -a`) or the sparse `.nbt` for Create's schematicannon. Furniture, rooms
   and detail are scripted on top of the generated shell, as all of `~/Tools/worldedit/builds/*.py` do.
5. **Refine for the site.** Do not clear what is already there: re-anchor to the site's residue, keep
   existing geometry, and respect the 2-block shell of every exposed face (`//paste -a`).
6. **Probe the seams — every qckit build, before any whole-district render.** `p.probe(n=16)`
   (qckit `probe.py`) finds the joints where pieces of the system meet — party planes between
   two buildings, setbacks, convex/concave roof corners, unit joints along a face (where the
   facade piece changes), eaves, doors, street-junction corners, thick-column feet and crowns,
   span landings — runs the data checks (floating / edge-only fragments, wall-plane and
   roof-plane holes, cornice runs ending in air) and renders cropped close-ups from
   seeded-random cameras on the open side (angles whose sight line is blocked are redrawn).
   Anomalies are probed first. **Read the contact sheet and judge every tile**; re-run with a
   new seed (or `kinds={"joint", "eave"}`, or `at=[(plan_pos, [(dx, dz)], "label")]` aimed at
   a suspect spot) until a run shows nothing new. A district render hides these: the first
   probe runs found a sky bridge missing a whole wall, a hip roof running into a span, and
   ground-floor hoods lost with their sills — none visible at district scale.
   `edge-only` on a hip apex / ridge slab is benign (the roof is a hollow shell); on anything
   else it is usually a diagonal-only block — look at it.

## Tooling

Surveyors of existing builds (read-only; usage and findings in `references/conventions.md`):

```bash
cd ~/Tools/worldedit/quarterchunk
python3 cityscan.py  <region_dir> <x0> <x1> <z0> <z1> <y0> <y1> [--dump f.pickle]  # per-level census
python3 qcsurvey.py  <region_dir> <x0> <x1> <z0> <z1> <y0> <y1> <ax> <ay> <az>       # palette by position class
python3 qcanalyse.py {storeys|layout|edges|lights|windows|skin|roads} <region_dir> <x0> <x1> <z0> <z1> <y0> <y1> <ax> <ay> <az>
```

`~/Tools/worldedit/quarterchunk/qcmodel.py` is an independent Python port of the rules above.

```bash
cd ~/Tools/worldedit/quarterchunk && python3 verify_golden.py
# PASS: 7254 / 7254 blocks identical to QCSimple's golden export baseline
```

Run that **first**: it rebuilds QCSimple's own test fixture and compares block for block with
`~/Projects/QCSimple/src/test/resources/golden/unit-export-baseline.txt`. A failure means the
port drifted, not that the baseline is wrong — QCSimple owns *that* (legacy) contract; qckit owns
the current one.

```python
import os, sys; sys.path.insert(0, os.path.expanduser("~/Tools/worldedit/quarterchunk"))
import qcmodel as Q
lay = Q.Layout()
lay.add(0, 1, 0, Q.QCUnit(walls=("east",), gates=("east",)))   # (dx, layer, dz)
lay.add(1, 1, 0, Q.QCUnit(walls=("west",), gates=("west",)))
blocks = Q.export(lay)        # {(x,y,z): "minecraft:polished_deepslate"} — sparse, no air
```

- `Q.export(lay, palette)` overrides any of the nine roles; a structure role set to `None`
  switches that component off, and a byte map (`[x][y][z]`, `0` = place) replaces a default
  structure.
- Emitting files: hand the block map to `~/Tools/worldedit/schemgen.py` (see the
  `minecraft-schematic-builder` skill). `.schem` goes to the instance's
  `minecraft/config/worldedit/schematics/`, `.nbt` to `minecraft/schematics/`; write the
  sparse (no-air) `.nbt` for Create's schematicannon and say `//paste -a` for WorldEdit.
- **No block states**: components emit a bare id (like `NBTGenerator.convertToBlockTag`), so the
  game's default state applies. `spruce_log` defaults to `axis=y`, which is why the default
  column looks right — but stairs/panes in a custom structure will not orient themselves.
- Measuring an existing building: `worldscan.py` (read-only, from the `minecraft-schematic-builder`
  skill). The grid is on the residue of the unit origins; a QC room is N bays x M rows with
  one-thick dividers and shared corner piers, so measure the piers and dividers to recover the
  grid, and count *open* cells (minus any stairwell) to match the number of spaces the player
  quoted.

## Roads — the negative space

**A QC road is the 7-wide negative space between buildings, and that is all of it.** The cell
is 9 wide on an 8 pitch and its boundary plane is one block thick — **the plane belongs to the
*buildings***: their walls, kerbs, piers, aprons and doorsteps stand on it. So a road piece
contains the cell's 7-wide interior and nothing else, and **everything the road owns — paving,
edge course, lights, railings — fits inside those 7**. Never a kerb on the plane, never a pier on
the plane, not even air: do not emit it. Never 9, and never two cells with the plane between
them dropped (a 15-wide "avenue" is not a QC road; a wider right-of-way is a plaza or a yard).

So when asked to generate roads, emit only the road part, one block tall, and check ownership
per block: every block must lie inside the area of a road cell that may write it, and no block
may sit on a plane or a corner post that faces a building.

The measured kerb line below is therefore the *building's* plinth, not the road's — read it to
know where the building edge goes, not to draw a kerb on a road:

```
smooth_stone x1 (pier, on the cell plane — the building's) | stone_small_bricks x7 | ...
```

repeating every 8 blocks, with a `stone_brick_stairs` bullnose stepping down to the building
apron one block outside the pier. Inside the road, the same nine roles re-purposed:

- **floor** = the carriageway paving;
- **row** = the **edge course**, a floor band in the outer lane — not a raised kerb (that lives on
  the plane);
- **light** = an inlay in that course, flush with the floor;
- **column** = nothing: the pier on the plane is the building's;
- **wall / gate / outer wall / inner wall / inner column** = switched off. Nothing grows outward,
  and there is no ceiling of its own: in a stacked city the storey above is the street's ceiling.

- **Do not survey roads with `qcanalyse.py roads`.** It keeps only cells with no block at all
  in any side plane, and a one-cell-wide street's long sides are shared with buildings, so a
  fully built district reports 1-6 street cells per 18x17 level while most of the negative
  space is streets. Classify by the *floor* instead: a street cell is `>= 40 of 81`
  paving-family blocks at local y0 and walled on at most two sides. `scripts/roadscan.py` does
  exactly that and prints the map.
- **Four live types, with numbers**: `references/conventions.md` (kerb lane, two-cell crushed
  avenue, concrete plaza, asphalt + guard rail, sheet-metal rail street).
- **Lights stand on the axis of the QC wall perpendicular to the road — the transverse cell
  plane — in the road's outer lane, both ends, both sides.** That fixes the pitch at 8 blocks and
  makes a crossing carry **eight** lights, two per quadrant (the measured crossing does). A light
  mid-face lights the middle of a wall *parallel* to the road instead of the joint where the next
  cell begins, and it is the wrong axis. The light is inlaid in the edge course at floor level, so
  it costs no width; measured standing lamps on paving: **0**. The light in the middle of a
  junction medallion is optional ("good, not required").
- **A diagram of a `.schem` has to shift the decoded blocks back into design space.**
  `verify.decode` returns region-local coordinates and `save()` stores `Offset = region_min -
  anchor`, so `region_min = Offset + anchor`. Mixing region-local blocks with design-coordinate
  layers (a 9-wide cell outline, a building-site fill) offsets them by one and reads as the site
  overlapping the road — and it looks like a geometry bug when the geometry is fine. Assert that
  no site rect contains a road block so the drawing cannot drift again.
- **Read a cross-section with runs, not with a plan you cannot see.** Print `short()` names
  along one row or column, one line per y — the kerb, gutter, paving and light columns fall out
  at once, and that is how every number in the conventions file was taken.
- **The ten-design review pass is the user's own process**: "build ten and I will rate them"
  means ten *different ideas* (vary one axis each, not ten palettes), one cell per idea, each
  saved as its own `.schem`, rendered plan + isometric, and composed into one labelled contact
  sheet per view. Say which blocks the render substituted and which ids the schematics carry —
  see the `minecraft-schematic-builder` skill's pre-flight rules for the substitutions.

Worked example of the whole pass: `~/Tools/worldedit/builds/qcroads_interior.py` (ten road
cells; its write-and-compare and sheet helpers are no longer in the repo, see
`builds/save_qcroads_system.py` for the current pattern) and
`builds/OTHPLEIN_ROADS.md` (the measurements, the ten designs, the declared render caveats).

- **A road *system* is not a road *cell*: the pieces must agree where they meet.** Arm side =
  the floor crosses the shared plane as pure paving (both neighbours write it identically); a
  closed side = nothing at all on the plane, because that is the building's wall; the four corner
  posts are the buildings' corners and are always left empty; a junction keeps the arms' floor
  and nothing else. Because of that, **any piece tiles against any other in any rotation**, and a
  whole district is just masks on the 8-grid — verified on 11 rotation-baked tiles plus a 27-cell
  district (1533 road blocks, 7 at every row, one connected network, and a per-block ownership
  check that fails if a road block lands on a building's plane).
- **A street piece is 7 wide and 9 long.** The 9 is its own cell with both mouths included: the
  floor has to cross the plane to reach the next cell, and both cells write that plane the same
  way, so a run is continuous and no gap appears every 8 blocks.
  Artifacts: `builds/qcroads_system.py` (geometry + contract/symmetry/width/ownership checks),
`builds/save_qcroads_system.py` (write + decode-compare + `.nbt` + render twins),
`builds/qcroads_system_map.py` (plan diagrams drawn from the `.schem`), `qcs_pieces.png`,
`qcs_network.png`, `qcs_contact_sheet.png`, `qcs_district.schem` + 11 tiles, notes in
`builds/QCSYSTEM.md`.
- **Never open the road for a light.** A light inlaid in the edge course at floor level is part
  of the road; a light set in a *gap* in the course widens the road at that row — measured on a
  saved district, rows across one street read `7 7 7 9 7` until it was moved into the course.
- **Check the width row by row across each straight cell, not by area.** For a N-S cell every
  `z` row must be exactly 7 road blocks, edge to edge; junctions are exempt because their arms
  are open by design. That per-row check is what catches a gap, and it is the only measurement
  that separates a 7-wide street from a 9-wide one — a gap scan cannot, because a street's
  length is also a gap between edges.
- **Lay the edge course as the lane adjacent to a building face.** "The outer lane of every
  piece, plus the two cells that touch a corner post" gives the L that turns a bend, the run
  along a street and the four accents at a crossing from one rule — no hand-placed returns, and
  it stays right under any rotation.
- **Bake every rotation as its own `.schem`.** `//rotate` moves the paste anchor, and a 9-wide
piece on an 8 pitch has no slack to absorb it.

**Pulling a real road network out of the save** ("extract the roads of storeys 7-9"):
`builds/othplein_roads_extract.py` is the cell-based worked example — classify the cells with
`roadscan.py`'s rule, then copy **only** the blocks whose cell class is `S`, storey-local
y0..7, into a `Build` and `save()` with `origin_at` = the box's own NW corner and
`volume=` the box, so `Offset` is 0 and the handover is one `/tp` + `//paste -a`.

- **On an open-air level, the road is not made of cells — and the user wants its profile
  rebuilt, not copied.** A roof-level Othplein street measures 7 wide and is
  `leaves(1) | glowstone(1) | body(3) | glowstone(1) | leaves(1)`, off the x%8/z%8 lattice.
  Cell classification invents 1-block building slivers along every street and drops the
  lengths between lattice lines; a plain block-level extract then inherits the damage the
  buildings did (lanes eaten to 2, street cut in two) and the user will call it incomplete.
  `builds/othplein_roads_y126_kit.py` is the shape of the answer: pavement mask (no building
  on it) → heal (closing r=3 + opening r=2 + 3x3 median) → Zhang-Suen centreline → **stamp a
  7x7 square of the profile on every centreline cell** (Chebyshev 0-1 body, 2 glowstone, 3
  leaves, body wins overlaps) → world's own materials where it has them, nearest-street
  paving / the road's own glowstone and leaf ids where it does not → carry fences at walk
  level and lanterns above. 7,134 blocks, one connected network, `L G B B B G L` the dominant
  cross-section (134/449 rows, 124/454 columns; the rest one block wider at bends).
- **Do not spur-filter the skeleton by inscribed radius.** A 7-wide corridor's centreline
  often sits 1-2 blocks off centre, so `edt >= 2` deletes whole streets (425 cells instead of
  982) and the stamped kit comes out as islands. Keep the full skeleton.
- **Stamp squares, not perpendicular lines.** A per-cell perpendicular profile looks more
  faithful but goes dashed at every bend (the tangent flips between axis and diagonal); the
  7x7 square stays unbroken and its overlap *is* the junction medallion.
- **Carry the whole 9x9 cell, not the 7-wide interior** in the cell-based version. The shared
  boundary plane is one block thick and holds the pier, the raised kerb course and the
  building's wall face; trimming to local 1..7 shaves a block off every street. A plain
  `//paste` would clear the buildings inside the box — always say `-a`.
- **`verify.decode()` returns region-local coordinates** (`design - min`), so comparing it
  with the drawn map needs that shift, or every file reports a MISMATCH on a correct write.
- **A plan map must not be sampled from a render.** Block textures, top-face shading and
  anything standing on the cell (lantern, leaves) make a sampled swatch dark and wrong (a
  glowstone lane came back dark olive). Draw the diagram from the `.schem` itself — one pixel
  per block, role colours first (glowstone, leaves, fence, lantern) then one grey per paving
  id — so the legend and the map cannot disagree (`builds/othplein_roads_map.py`). Keep the
  render beside it as the material picture, with its stand-ins declared.
- Rendering an extract as-is is honest but unreadable: the `*_connecting` paving is most of the
  undrawable cells. Use the render-only twin (`builds/othplein_roads_render_twin.py`) with
  stand-ins picked for contrast, and crop it to the blocks' own `bounds()` — the frame is the
  volume, so the extract's air margin only shrinks the drawing.

## Inventorying the empty rooms of a built city

To find every unfitted cell in a large QC complex (done for above-ground Othplein: 143 cells,
21 stacks), do not eyeball a render — measure, and expect the *definition* to be the hard part:

- **A cell is a lattice cell with a built floor and a built ceiling**: `>= 40 of the 81` blocks
  at local y0 and at local y8 are non-terrain. This drops terrain, open-air roof terraces and
  every uncovered street cell.
- **Empty = not one block in the free interior (local 1..7).** Do *not* count shell decoration
  as content and do not count furniture when the shell is present: the house shell
  (`chiseled_stone_bricks` corners, `*_stairs` cornices, oak-trapdoor shutters, the wall lamp)
  is what a *finished* empty room looks like, so cells carrying it are the builder's own empty
  rooms, while a truly bare cell is one they never touched.
- **Tell a room from a street by the floor**, not by walls: a floor in the paving family
  (`*_connecting`, `stone_path`, `stone_small_bricks`, `stone_waves`, `asphalt`) is a street,
  a square, a platform or a gallery even when it has a ceiling above it (in a stacked city the
  street's ceiling is the next storey's floor).
- **Measure enclosure in the 7x3 walking-level band (local y1..3) of each side**, not the whole
  7x7 plane: a side is a *wall* when the band is mostly filled, a *door N-wide* when a run of
  N<=4 columns is free, and *open* when all 7 are free. In this style `12 of 21` solids
  (`run 3`) is exactly the standard QC gate, and `0 of 21` (`run 7`) means the cell is a bay of
  a hall — 61 of Othplein's 143 empty cells are open on three or four sides, so most "rooms"
  there are hall bays, not rooms. Say which you are naming; do not silently promote bays.
- **Group the cells into stacks** (a maximal set of empty cells sharing a footprint and a
  material family, joined in plan and across storeys) and name each cell by *bay* (counting
  from the west) *row* (from the north) *plus the block* plus the walk level. Group first:
  a purpose guess needs the whole stack and its neighbours, and per-cell guesses read as noise.
- **Guess the purpose from the neighbours, per level, not from the material**: the same
  `spruce_planks` cell beside a log pile is a store room, beside a garden it is a garden room.
  Say the confidence out loud, and separate *rooms to fit out* from *circulation* (landings at
  an elevator shaft, the loggia bays of a street, the gallery over a rail yard) — a design pass
  that furnishes a landing is wasted work.
- **Reachability is the sanity check**: flood-fill each storey across the free walking-level
  runs; every empty cell should land in a component that also holds fitted rooms. A cell alone
  in its component is a sealed pocket the player cannot get into.

Working scripts and the Othplein worked example: `~/.hermes/cache/scratch/othplein/`
(`inventory.py`, `groups.py`, `tables.py`, `reach.py`); the generated report is
`~/Tools/worldedit/builds/OTHPLEIN_EMPTY_ROOMS.md` with per-level check maps in
`~/Tools/worldedit/builds/othplein_checkmaps/`.

## Pitfalls

- **Order and `put` vs `putIfAbsent` are the output contract.** Per unit, per voxel:
  `framework -> row -> column -> wall -> floor`, then `innerColumn -> innerWall -> gate ->
  outerWall`. Framework edges use put-if-absent (so a later component may not eat them), the
  structures mostly overwrite, and the gate is the one that never overwrites. Re-implementing
  any of this with the wrong verb silently changes the building.
- **The structures overlap each other and the cell.** A north/south outer-wall stamp covers
  local x 1..7 and the west/east ones x -1..1, so every 3-deep stamp crosses the boundary by a
  block; collisions at the corner layers are expected, not errors.
- **A placed build is 2 blocks fatter than its cells on every exposed side** (row/column/wall
  plus the 2-block shell). When counting, cutting or re-anchoring, use 13 for one isolated unit.
- Building corners get the fattest decoration (2-block extensions plus the diagonal quoin) —
  that is the system's look, so do not "clean it up" unless asked. A **diagonal-only quoin is a
  floating block**: give the corner the L (one block along each edge) plus the diagonal, or the
  render shows a detached post and the game has an unsupported block.
- **Render candidate designs at `--yaw SE`, not the default NE.** Doors, porches, balconies and
  entrance stairs are built on the south face; NE looks at north+east and hides all of it.
  Vanilla `minecraft:glass` also draws as a wireframe of block edges in this renderer, so a
  glazed building reads as an empty cage — use `create:framed_glass` where the glazing must
  read as a surface. Water is a fluid and comes back as a faceless stand-in (`faceless` in the
  approximations line, benign when it equals the number of water cells).
- Never re-pin QCSimple's golden baselines to make a change pass; a diff is a behaviour change.
- Working anatomy of an isolated unit (13x13x13, every level as ASCII):
  `references/unit-anatomy.md`.
- **Planning a whole town** on real terrain — decoding a player's marker layer, two-tier
  storey grids, cut/fill grading, street kerbs, terrace stairs and a harbour, plus the
  data checks that catch stair/kerb bugs: `references/town-planning.md`.
