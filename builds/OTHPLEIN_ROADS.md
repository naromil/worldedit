# Othplein roads — what the city says a road is, and ten cells built from it

Read out of `saves/Above and Beyond` (region `r.-1.0.mca`) with the `quarterchunk/`
surveyors, then built as ten candidate 9x9x9 cells in `builds/qcroads.py` (now
`builds/qcroads_interior.py`; `section_ext.py` and the renders named below are no longer in
the repo. The current road rules are qckit's `road.py`).
This is the road companion to `OTHPLEIN_DESIGN.md` (buildings) and
`OTHPLEIN_EMPTY_ROOMS.md` (interiors).

## 1. The measurements

Surveyed: the 9 above-ground storeys of the Othplein column (floors y 62, 70, 78, 86, 94,
102, 110, 118, 126; 18 x 17 cells each), 0.6 M blocks. Street cells = a cell whose floor
plane is >= 40/81 paving blocks and which is walled on at most two sides (a walled-on-
three cell is a room with a paved floor).

**Paving actually in the street floors** (blocks, all nine levels):

| | | |
|---|---|---|
| `rechiseled:stone_path_connecting` 6915 | `smooth_stone` 3916 | `rechiseled:stone_crushed_connecting` 2967 |
| `white_concrete` 2480 | `rechiseled:stone_squares_connecting` 1233 | `gray_concrete` 977 |
| `prismarine` 974 | `dark_prismarine` 954 | `rechiseled:stone_small_bricks` 760 |
| `stone_bricks` 672 | `architects_palette:sheet_metal_block` 588 | `grass_block` 490 |
| `rechiseled:glowstone_small_tiles_connecting` 430 | `createdeco:industrial_iron_catwalk` 273 | `rechiseled:stone_waves_connecting` 169 |

**The kerb ring** (the outermost course of the cell, by level of that course):

* at the floor: `stone_path` 2689, `smooth_stone` 1671, **`dark_prismarine` 878**,
  `stone_crushed` 844, `white_concrete` 726, `stone_small_bricks` 760,
  `pearlescent_froglight` 204, `glowstone_small_tiles` 430 — the last two are
  *lights set into the kerb ring*, not lamps standing on it;
* one block up (the raised course): `stone_small_bricks` 774, `smooth_stone` 772,
  `cobblestone_brick_paving` 388, `create:andesite_bars` 355, `stone_brick_wall` 210,
  glass panes 455 — kerb course, walk surface, railings.

**Light.** In street cells the light blocks sit at local `y 0` (in the kerb / gutter,
~600 blocks) and at `y 6-7` inside the wall plane (glowstone, sea lantern, ochre
froglight, local `(0,6,4)`, `(8,6,4)`, `(4,6,0)`), i.e. **walk+5 to walk+6, centred on
the wall face**. Standing lamps on the paving: **0**, measured across all nine levels.

**Cross-sections, measured block by block.** Three distinct live types:

1. **the kerb line is 7 kerb + 1 pier, repeating every 8.** On the 15-wide two-cell
   crushed-stone street at floor y 102 the long edge reads, along x:
   `smooth_stone` x1, `stone_small_bricks` x7, `smooth_stone` x1, `stone_small_bricks` x7…
   The pier is the cell-boundary block; the kerb course is the cell's own 7. One block
   outside it, a `stone_brick_stairs` (bullnose) steps down to the building apron.
2. **a narrow lane is 4-6 blocks of paving between wave-bordered edges** — `stone_path`
   3-4 wide inside `stone_waves_connecting` borders, with `wall_lantern` up at y-1 in the
   wall plane and no kerb at all.
3. **a civic plaza is a concrete field with a concrete border**: `white_concrete` 13 wide
   inside `gray_concrete` 2 wide, with `pearlescent_froglight` set into the border and
   `sea_lantern` in the wall plane at walk+6.
4. **asphalt runs with guard rails**: `car:asphalt` 3 wide with `car:guard_rail` on both
   edges at walk level (floor y 102, x -116..-107, z 275..281) — the rail *is* the edge,
   there is no kerb course beside it.
5. **rail streets are their own type**: `architects_palette:sheet_metal_block` floor with
   `create:track[shape=xo]` at walk level, `createdeco:industrial_iron_catwalk` edges and
   `createdeco:andesite_catwalk_railing` — a street that is also a rail bed.

## 2. The grammar that follows (what a QC road cell *is*)

1. A road is a **cell on the same 8-block lattice** — 9x9x9, floor `y0`, walk `y1`,
   the storey above is its ceiling. It has **no walls and no ceiling of its own**.
2. **Carriageway = the cell's 7-wide free interior.** The cell-edge *lines* carry the
   kerb. Nothing decorative grows outward: the road's outward planes belong to the
   buildings.
3. **Kerb = a 1-high course on the two long edge lines**, 7 blocks per cell, with the
   **cell-corner block as a contrasting pier**. That pier is the road's "column"; the
   kerb course is its "row"; the paving is its "floor". Same decomposition as a building,
   with the wall components switched off.
4. **Lights are fabric, never furniture**: set into the kerb/gutter course at floor
   level, or into the wall plane at walk+5/+6. No lamp posts, no standing lanterns.
5. **One gutter/edge accent line inside the kerb** (`dark_prismarine`, `stone_waves`) is
   what gives a flat paving a direction; the paving family itself is the level's theme.
6. **The street must continue across the cell boundary in both directions** — paving,
   kerb and gutter all run to the plane, so two cells side by side read as one street.
   A cell that is "closed" at its own ends is a plaza, not a street.
7. **Wide = two cells sharing the plane with their kerbs dropped**, not a wider cell.
8. **Thresholds belong to the building** (its apron and step), the road keeps its kerb
   unbroken except at a junction or a dropped-kerb crossing.
9. **A junction cell keeps only the four corner piers**; the arms' gutters run in and
   stop at the crossing. No kerb course crosses a carriageway.
10. **Materials come from the level's theme**, not from taste: paving family + one accent
    + one light block, 6-10 ids.


## 2b. CORRECTION — an outside road is not a cell (floor 126)

The first pass read the street cells of the built storeys and built ten *interior* road
cells: 9 wide, kerb ring on the cell edge lines, 7-wide carriageway. That is what a corridor
inside a building mass looks like. An outside road — the negative space the buildings leave —
is a different object, and the top level (floor y 126, the only one open to the sky) is where
the network can be read:

* Roads run **on the lattice**, and the usable width is what the neighbours leave: **7 wide**
  when the buildings stop at the shared plane, **5** when each concedes one block, **3** when
  each concedes two. Measured at floor 126 over the 52 paved, open cell centres: **3 wide in
  16-18 cases, 7 wide in 6, 5 wide in 2-3**, and the paving is
  `rechiseled:stone_squares_connecting` in 39 of 52, then `dark_oak_planks`, `white_concrete`,
  `stone_crushed_connecting`.
* **What is beside the paving decides the design** (every paved walkable block, three blocks
  out): most often it is **air at the floor and `quark:framed_glass_pane` one block up**
  (73/70/42/40 cases) — a glazed parapet over a drop; then a `create:andesite_encased_shaft`
  service post at the edge (45/28/23); then `rechiseled:glowstone_small_tiles_connecting` and
  `pearlescent_froglight` **set into the paving edge** (28+).
* A **3-wide road has no room for any edge course of its own** — no kerb, no gutter, no lamp
  post. The light goes into the paving, the rail goes on the drop side, and everything else at
  the edge belongs to the building. That is the concession, and it is the whole design.
* The measured panes sit one block *outside* the paving, over the drop, i.e. they float; in the
  built designs here the parapet stands on the paving's own outer row instead, which costs one
  walkable block per side.

**Symmetry.** A road cell mirrors onto itself about both axes unless the *space* it is given
is itself asymmetric — a wall on one side and a drop on the other, or a pier that squeezes one
side. Three of the ten are asymmetric for exactly that reason (`x7_wall_and_drop`, `x3_jog`,
`x3_balustrade`); the other seven are checked in code as identical under `(x,z) → (8-x,8-z)`.

**Lights align to the walls that are perpendicular to the road.** The perpendicular walls stand
on the cell planes, so the lights stand on the cell planes too: `x=0` and `x=8`, in the road's
outer lane, both ends and both sides. That also makes the run symmetrical and puts the light
pitch at exactly 8 blocks. Rail **joints** may recur at half that interval (`x=0, 4, 8`) with no
light in the odd one, so joint detail can be dense while lights stay sparse.

**On a 3-wide road, lamps must not eat a lane.** Two lamps in the outer lanes leave one block
to walk, which is useless. Three ways out, all in the set:

* **centre axis at floor level** — a light set into the middle lane on the planes (`x3_plain`,
  `x3_jog`). Costs no width at all; it is a floor detail rather than a post.
* **one block outboard** — the lamp stands on its own kerb stone *outside* the carriageway, so
  the three lanes stay open (`x3_cross`: eight of them, two per quadrant).
* **on the rail joint** — where the road already gives up a row to a parapet, the lamp rides the
  joint and costs nothing extra (`x3_balustrade`).

What is *not* allowed is a pair of posts in the outer lanes of a 3-wide road.

At a crossing of two 3-wide walkways the two light lines meet as eight lights, two per quadrant:

```
. . @ # # # @ . .        @ = one lamp: kerb stone y0, plinth y1, lantern y2
. . . # # # . . .        # = carriageway paving
@ . . # # # . . @        . = not road
# # # # # # # # #
# # # # # # # # #
# # # # # # # # #
@ . . # # # . . @
. . . # # # . . .
. . @ # # # @ . .
```

**Street lighting and rail joints — the house rule, and the measurement.** One light per
**eight blocks** (i.e. one per cell), and one rail **joint** per eight blocks too, so the joint
carries the light. A light stands **one block up on a solid block**: with the road floor at
y0 the plinth is y1 and the lantern y2. It goes in the **two outermost lanes** of the road;
floor-level lights exist but are the exception. Measured on floor 126 as
`minecraft:lantern` on `smooth_stone` at floor+2 (the most common street light by far), then
`amendments:wall_lantern` hung on `quark:framed_glass_pane` at floor+2 (the parapet carries
lights), then `soul_torch` on `polished_cut_limestone` at floor+3 and `torchmaster:megatorch`
on `stone_brick_wall` at floor+4.

So the exterior set (`builds/qcroads_ext.py`) is ten cells at 7 / 5 / 3 wide:

| # | cell | width | what the road does with what is left |
|---|---|---|---|
| 1 | `x7_parapet` | 7 | glass parapet both edges over the drop; the rail joint is the lamp, one per cell a side |
| 2 | `x7_wall` | 7 | walls hard against both edges; a plinth-and-lantern stands in each outer lane |
| 3 | `x7_building_edge` | 7 | wall north, parapet south with the lamp on the joint, drain down the middle |
| 4 | `x5_walk` | 5 | a 1-block raised walk course each side; the lamp stands on the walk |
| 5 | `x5_gutter` | 5 | gutter each side, kerb piers at the cell ends, lamp in each outer lane |
| 6 | `x5_verge` | 5 | planted verge each side; the lamp replaces a plant, one per cell |
| 7 | `x3_plain` | 3 | paving only — the floor-level light, the documented exception |
| 8 | `x3_jog` | 3 | jogs out to 4 where the pier stops; the lamp goes in the widened lane |
| 9 | `x3_balustrade` | 3 | wall north, parapet south with the lamp on its joint |
| 10 | `x3_cross` | 3 | two 3-wide walkways crossing; rails and one lamp on the quadrant edges |

Drawings: `qcroads_x_iso.png` (ten frames, the near flank cut away so the road shows),
`qcroads_x_overview.png`, and `vision/out/qcroads_x/sections_sheet.png` — the sections are
drawn block-accurate from the design (`builds/section_ext.py`) and are the drawing to read
for width, because a plan view of a street is a plan view of the buildings standing on it.

Schematics: `qcroad_x01…x10_*.schem` (road only — the flanks are context, never saved).
The first pass is kept as the interior set: `qcroads_interior.py`, `qcroad_i01…i10_*.schem`.

## 3. The ten INTERIOR cells (first pass)

| # | name | cross-section (north to south) | the idea being rated |
|---|---|---|---|
| 1 | `path_street` | kerb / gutter / 5 paving / gutter / kerb | the house default — nothing but kerb, pier and light |
| 2 | `sidewalk_street` | kerb / raised walk / 5 drive / raised walk / kerb | a walk behind the kerb, dropped kerb mid-bay for crossings |
| 3 | `median_avenue` | kerb / gutter / 2 / **median** / 2 / gutter / kerb | a slab-capped median carrying the street's lights |
| 4 | `plaza` | concrete field, concrete border, 3x3 inlay | the civic surface: flat, no kerb, light in the border |
| 5 | `junction` | — | a crossing: four corner piers, four gutter returns, medallion |
| 6 | `bridge` | rails / 7 deck / rails | a deck cell over a void: edge girders, bar rails, posts |
| 7 | `rail_street` | catwalk / sheet bed + 2 tracks / catwalk | the street that is also a rail bed |
| 8 | `asphalt_lane` | rail / 7 asphalt + centre line / rail | the vehicle lane, rails *as* the edge |
| 9 | `colonnade` | pillar line / 7 paving / pillar line, lintel at y7 | the arcaded street, lit from the lintel |
| 10 | `garden_boulevard` | kerb / walk / grass+hedge+flowers / walk / kerb | the planted street (garden level's own language) |

Written as schematics, all ten verified by decoding the file back and comparing every
block with the drawn design: `config/worldedit/schematics/qcroad_01…10_*.schem`
(`//schem load <name>` then `//paste -a`).

## 4. What the pictures are, and are not

* `builds/qcroads_persp.png` — ten isometric (SE) renders, no buildings around.
* `builds/qcroads_plan.png` — the same ten as plan views.
* `vision/out/qcroads/p1..p10.png` / `f1..f10.png` — the individual frames at full size.

Two declared deviations in the **renders only** (the `.schem` files carry the real ids):

* **Rechiseled blocks do not render as surfaces offline.** Every variant — the
  `*_connecting` family *and* the plain ones — is drawn through the mod's own model layer,
  which the offline renderer cannot evaluate: at 1:1 the six paving candidates all come out
  as a slab-like sliver per block (venetian blinds), not a floor. So the pictures substitute
  vanilla blocks of the same role, and the substitution is chosen for contrast, not likeness:
  carriageway `stone_path_connecting` → `polished_andesite`, kerb `stone_small_bricks` →
  `stone_bricks`, median/plaza `stone_squares_connecting` → `stone_bricks`, accents
  `stone_waves`/`cobblestone_brick_paving` → `cobblestone`, `glowstone_small_tiles` → `glowstone`
  (`qcroads.SUB`). The `.schem` files carry the real ids.
* **Create's track cannot be drawn either**: its model is built from element-level rotations
  the renderer declares it does not apply, so `create:track[shape=xo]` comes out as a scatter
  of ties. The pictures use `minecraft:rail[shape=east_west]`; the schematic lays the real
  track.
* `pearlescent_froglight` does not resolve offline at all, so kerb lights are drawn as
  `sea_lantern` — the other light the same kerb rings use in the world.

Nothing has been pasted into the world yet; there is no site to conflict with, and the
choice of which of the ten is worth a paste is the point of this pass.
