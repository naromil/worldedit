# QC design conventions, measured from the user's world

The geometry in `SKILL.md` says what a QC Unit *can* be. This file says what the user's
own buildings *are* — the house style a generated building has to match. Everything here is
measured from `saves/Above and Beyond` (region `r.-1.0.mca`) with `~/Tools/worldedit/quarterchunk/*.py`;
treat the numbers as the target, not as guesses. Re-measure with the commands at the bottom
before designing.

**Above ground is the reference.** The White Palace (floors `y % 8 == 0`, y -56..-8) is an
underground showpiece with its own heavier interior design; where the two disagree, follow the
**above-ground** levels (floor `y % 8 == 6`, y 62 upward — usable levels start at walk y 63) and
treat the palace's numbers as a palace-only variant. This file marks those places.

## The complex (city) level

- **One x/z lattice for everything: `x % 8 == 0`, `z % 8 == 0`.** Waypoints, piers and cell
  lines of every district and of the White Palace all sit on it.
- **Othplein is a stack of 8-block storeys**, floors at every eighth Y, walk level = floor + 1.
- **Two complexes with different Y residues** in the same column — that is what "complex" means
  and why QCCore can align to `(8x+a, 8y+b, 8z+c)` per axis:
  * the **White Palace**, floors `y % 8 == 0`, y -56..-8 (7 storeys), pale quartz, *underground*;
  * the **upper city**, floors `y % 8 == 6`, y 6..126 (16 storeys), stone/sandstone/industrial,
    *above ground from y 62*.
  A new complex picks its own residue, then keeps it.
- District themes, read off the per-level census (floor y, built blocks, distinct block types):

  | floor y | built | kinds | theme, from the dominant blocks |
  |---|---|---|---|
  | 126 | 9462 | 67 | paving + stone paths + grass — the open-air roof level |
  | 118 | 6861 | 60 | cut sandstone + dark oak — the academy |
  | 110 | 8915 | 68 | sandstone + stone waves |
  | 102 | 11170 | 72 | stone paths + obsidian-bordered + smooth basalt — a monumental level |
  | 94 | 9149 | 63 | smooth stone + sheet metal + rail — transport |
  | 86 | 7947 | 58 | stone bricks + polished deepslate |
  | 78 | 8195 | 65 | deepslate bricks + stone bricks |
  | 70 | 7403 | 72 | stone paths + smooth stone |
  | 62 | 10431 | 72 | grass + stone bricks — the first above-ground level, a garden level |
  | 54 | 5238 | 108 | obsidian + lava + deepslate tiles |
  | 46 | 5157 | 87 | cut diorite + iron plate — machinery |
  | 38 | 6935 | 92 | cut granite bricks + **farmland** — farming |
  | 30 | 5600 | 83 | polished limestone + iron plating — the spaceport |
  | 22 | 9764 | 37 | polished andesite + iron plating |
  | 14 | 8669 | 53 | polished andesite + Create shafts |
  | 6  | 12179 | 39 | polished andesite + Create shafts — the industrial base |

  A level is a *slab of one theme*, built on its cells; the theme changes level by level, not
  cell by cell.

## The cell: 7x7 free interior by default

- **Default: the interior void is local `1..7` = 7x7 in plan, 7 tall** — the QC model's own
  interior void. Walls are **one block thick and sit on the shared boundary plane** (the QC
  `innerWall`/`outerWall` at their default depth 1), and all decoration grows **outward** from
  the plane, so it never eats the interior.
- Measured above ground (cells sampled on floors y 62..126, `qcanalyse slice`): the wall-layer
  histogram's dominant reading is "0 in from 0 / 0 in from 8" (an open side) with "1 in from
  0 / 0 from 8" next (a plain one-block wall on the plane); free width inside local 1..7 is
  **7 free** in the largest bucket on every level (389 / 461 / 351 / 358 on floors 62 / 78 / 94 / 118).
- Above ground, a cell has walls on typically **1-4** of its faces, and **16-34 %** of room cells
  are open on every face — a fully free 7x7x7 void. Cells are often merged into open halls with
  the partitions simply omitted; that is normal, not an error.
- **The 5x5 free interior is the White Palace's own design, not the rule**: there the outer walls
  are 2 deep and the partitions 3 deep straddling the plane, which leaves 5x5. Measured: only
  1-9 cells per above-ground level show a 5x5 free interior, against 40-84 cells with 7x7.
- Storey height stays 8 (7 usable), cells share the boundary plane, and a QC gate is a 3-wide
  passage at floor level. Doors measured 2-3 wide, 3-5 high.

## Light placement

Measured above ground: `amendments:wall_lantern` on floors y 94 and y 110, `lantern` on floor
y 118 — all at **walk+6, one block under the ceiling, centred on the wall** (dy 7, offset 4
along the wall, i.e. the wall's centre line).

- **One wall-mounted light per wall face, at walk+6, centred on that face.** That is "a light
  per cell wall" — roughly one every 5-8 blocks — and it is the rule both above ground and in
  the palace's equivalent (there: `sea_lantern`, a light *set into* the wall plane at walk+5,
  same centred position, 202 of 302 placements in a wall plane).
- **A light set into the ceiling plane at the cell's centre** shows up in the same sections
  (the academy's ceiling row at y 126 carries a light at the cell centre) — the second, brighter
  option for a large room.
- **Corridors and roads are lit from the fabric, never from furniture**: 0 standing lamps on the
  road cells, sea lanterns set into the kerb ring instead, no lamp posts anywhere in the style.
- The light *block* follows the building's family (`amendments:wall_lantern` in the industrial
  city, `lantern` in the sandstone academy, `sea_lantern` in the quartz palace, and
  `rechiseled:glowstone_crushed` where a pale glowstone is wanted) — the *position* is the rule.

## Window placement

- Above ground the wall is largely a **glazed curtain**: `create:framed_glass_pane` and
  `create:framed_glass` dominate (on floor y 94, 5302 of 7175 glass placements are in a wall
  plane, and they fill the whole storey — the dy histogram is roughly flat over dy 1..7, not a
  band). One accent colour family per building (`quark:yellow/blue/green_framed_glass_pane`,
  `thermal:obsidian_glass` for a dark accent), plus `create:framed_glass_door` / `_trapdoor`
  where a door is needed.
- Glass sits **in the wall plane (or in the outward decoration layer just outside it), centred
  on the cell**, never free-standing in the room.
- *Palace variant:* a 3-wide x 2-high `white_stained_glass_pane` window centred in the wall
  plane at walk+1..+2, and `white_stained_glass` set into the floor and ceiling planes as light
  wells (597 in each).
- A wall's only holes are its windows and its door — that is what keeps the walled/opened reading
  of the cell-side map meaningful.

## Exterior decoration and column thickness

Measured outward from the cell on the above-ground city hull (floors y 78 and y 94): the skin at
**+1, +2 and +3 outward** is `create:andesite_bars` (railing) and `create:metal_girder`
(structure), with framed glass in the face and `create:track` at the transport level.

- The skin is the QC decomposition in the level's family: **column/pier = the pillar or girder
  block, sticking 1-2 out with the diagonal quoin** (the QC column rule), **row/cornice = the
  stairs block 1 out at every floor plane**, **rail = bars / fence / wall block**, **wall = the
  cell's wall material**, and the decoration really is **3 layers deep where a face is exposed**
  — do not flatten it to one.
- Corners are the fattest thing on a facade; that is the system's look, do not "clean it up".
- One accent family only. *Palace variant:* `quartz_pillar` piers, `quartz_stairs` cornices,
  `biomesoplenty:jacaranda_fence` rails, `quartz_block/bricks` walls; the academy answers with
  `sandstone_stairs` (2738), `sandstone_wall` (1057), `red_sandstone_stairs` (364) and
  `dark_oak_stairs` (296).

## Block diversity

- **6-10 structural ids, 37-108 distinct ids per district level.** The structural core is: floor,
  ceiling, wall, pillar/girder, cornice/stairs, slab, light, window, accent; everything else is
  furniture, plants, machinery or Create parts.
- Rooms repeat one motif per cell (the academy's same four-seat desk in every bay) and a passage
  is decorated only at the wall, never in the walkway.
- Furniture is a different family from the shell (wood + plants + glass against stone/metal).

## Roads and other QC-like parts

**Two different objects, and the user distinguishes them.** An *interior* road is a cell run:
9 wide, kerb ring on the cell edge lines, 7-wide carriageway — the corridor inside a building
mass. **The 9 is the cell and the kerb ring on its edge lines is the *building's* plinth: a
generated road is the 7-wide part only, one block tall, and never draws that kerb, its pier or
anything else on the plane.** An *outside* road is the **negative space the buildings leave on a
lattice line**, and its width is whatever they concede: **7 wide** when both neighbours stop at
the shared plane, **5** when each gives up one block, **3** when each gives up two. Never design
an outside road at 9.

Measured on floor y 126 (the top level, the only one open to the sky, where the network can be
read), over the 52 paved and open cell centres: **3 wide in 16-18 cases, 7 wide in 6, 5 wide in
2-3**, paving `rechiseled:stone_squares_connecting` in 39 of 52. Beside the paving, three blocks
out, by frequency: **air at floor level with `quark:framed_glass_pane` one block up** (a glazed
parapet over a drop — 73/70/42/40 cases), a `create:andesite_encased_shaft` service post at the
edge, `rechiseled:glowstone_small_tiles_connecting` and `pearlescent_froglight` **set into the
paving edge**. A 3-wide road has no room for a kerb, gutter or lamp post of its own: the light
goes into the paving, the rail on the drop side, everything else at the edge belongs to the
building. That concession *is* the design.

**Symmetry.** A road cell mirrors onto itself about both axes — unless the space it is given is
itself asymmetric (wall one side and a drop the other; a pier that squeezes one side). Check it
in code as equality under `(x,z) -> (8-x, 8-z)`; a pattern keyed on `x % 3` or `(x+z) % 3`
breaks it, so key decorations on `min(x, 8-x)`.

**Lights align to the walls perpendicular to the road**, which stand on the cell planes, so the
lights stand on the cell planes too: **x=0 and x=8, in the outer lane, both ends, both sides**.
That fixes the light pitch at exactly eight blocks and keeps the cell symmetrical. Rail joints
may recur at half that interval (x=0, 4, 8) with no light in the odd one — dense joints, sparse
lights. At a crossing of two 3-wide walkways the two light lines meet as eight lights, two per
quadrant (positions (2,0),(6,0),(2,8),(6,8),(0,2),(8,2),(0,6),(8,6)), each on a kerb stone
because the corners are not carriageway.

**On a 3-wide road, lamps must not eat a lane.** Two posts in the outer lanes leave one block to
walk. Either set the light into the **centre axis at floor level** (no width lost), or stand it
**one block outboard** on its own kerb stone clear of the carriageway (the crossing does this,
eight lamps two per quadrant), or ride the **rail joint** where the road has already given a row
to a parapet. A pair of posts in the outer lanes of a 3-wide road is wrong.

**Street lighting — the measurement.** One light per **eight blocks** — i.e. one per
cell, because a cell is 9 wide on an 8 pitch — and one **rail joint** per eight blocks as well,
so the joint carries the light. A light stands **one block up on a solid block**: floor y0 →
plinth y1 → lantern y2. It belongs in the road's **two outermost lanes**; floor-level lights
exist but are the exception. Measured on floor 126: `minecraft:lantern` on `smooth_stone` at
floor+2 is the most common street light by a wide margin, then `amendments:wall_lantern` hung on
`quark:framed_glass_pane` at floor+2 (the parapet carries lights), then `soul_torch` on
`polished_cut_limestone` at floor+3, `torchmaster:megatorch` on `stone_brick_wall` at floor+4.
A wall-mounted lantern hung at y2 with air in front is *correct* but the renderer flags it
`unsupported`; expect that and do not "fix" it by moving the light.

Ten worked exterior cells at 7/5/3 wide: `builds/qcroads_ext.py` (parapet, wall, wall-and-drop,
walk, gutter, verge, plain, jog, balustrade, cross), sections drawn block-accurate by
`builds/section_ext.py` — **a plan view of a street is a plan view of the buildings on it, so the
section is the drawing to review**, and in a 3/4 render the near flank must be cut away or it
hides the road it stands beside.

What follows is the *interior* grammar, measured on the built storeys:

Measured over the 9 above-ground storeys of the Othplein column (18x17 cells each), counting
only cells whose floor plane is `>= 40/81` paving and which are walled on at most two sides.
Do **not** take these from `qcanalyse.py roads`: it keeps only cells with no block in any side
plane, which finds 1-6 cells per level in a fully built district, because a one-cell street
shares both long sides with buildings.

**The kerb rule, read block by block** (15-wide two-cell crushed-stone street, floor y 102,
along its long edge): `smooth_stone` x1 / `stone_small_bricks` x7, repeating every 8. The
1 block is the **pier on the cell boundary plane**, the 7 are **that cell's own kerb course**,
all one block up (walk level). One block *outside* the pier a `stone_brick_stairs` bullnose
steps down to the building apron. That is the road's QC decomposition: floor = carriageway,
row = kerb course, column = corner pier; walls/gates/outer walls off, no ceiling of its own
(the storey above is the street's ceiling), and the light comes from the fabric.

**Paving in street floors** (blocks, all nine levels): `stone_path_connecting` 6915,
`smooth_stone` 3916, `stone_crushed_connecting` 2967, `white_concrete` 2480,
`stone_squares_connecting` 1233, `gray_concrete` 977, `prismarine` 974, `dark_prismarine` 954,
`stone_small_bricks` 760, `stone_bricks` 672, `sheet_metal_block` 588, `grass_block` 490,
`glowstone_small_tiles_connecting` 430, `industrial_iron_catwalk` 273, `stone_waves_connecting`
169. Paving is a level material: the academy paves in cut sandstone, the spaceport in white/
gray concrete, the garden level in grass.

**The kerb ring**, by course: at the floor `stone_path` 2689, `smooth_stone` 1671,
`dark_prismarine` 878, `stone_crushed` 844, `stone_small_bricks` 760, `white_concrete` 726,
`pearlescent_froglight` 204, `glowstone_small_tiles` 430 — the last two are lights **set into**
the kerb, not lamps on it. One block up: `stone_small_bricks` 774, `smooth_stone` 772,
`cobblestone_brick_paving` 388 (a raised walk), `create:andesite_bars` 355 and
`stone_brick_wall` 210 (guard rails), glass panes 455.

**Five cross-section types are live**, and a new street should pick one instead of inventing:

1. **kerb lane** — kerb course + corner piers on the edge lines, 7-wide paving inside, a dark
   gutter course (`dark_prismarine`) one block in from each kerb.
2. **two-cell avenue** — two road cells whose shared plane keeps no kerb; 15 wide between the
   outer kerbs, kerbs never doubled in the middle. *Measured in the world, but **not a road we
   design**: a QC road is at most 7 wide (user rule). Treat a 15-wide run as an existing fact of
   that avenue and never reproduce it in a new build — a wider right-of-way is a plaza or a yard.*
3. **concrete plaza** — `white_concrete` field with a `gray_concrete` border 2 wide, lights set
   into the border, no kerb course (it is a surface, not a street).
4. **asphalt lane** — `car:asphalt` with `car:guard_rail` at walk level on both edges (floor y
   102, x -116..-107, z 275..281); the rail **is** the edge, there is no kerb beside it.
5. **rail street** — `architects_palette:sheet_metal_block` bed with a
   `create:track[shape=xo]` pair at walk level inside `industrial_iron_catwalk` edges and
   `andesite_catwalk_railing` (transport level, floor y 94).

- **A road carries no walls** (0-2 walled sides in the cell map) and no ceiling of its own.
- **Nothing decorative grows outward from a road cell**: the outward planes belong to the
  buildings, whose aprons, thresholds and 3-deep skins face the street.
- **Lights**: in the kerb/gutter ring at the floor plane, or in the wall plane at walk+5/+6.
  Measured standing lamps on the paving across nine levels: **0** — no lamp posts, anywhere.
- Narrow lanes are the other end of the scale: 4-6 blocks of paving between `stone_waves`
  borders, `wall_lantern` up in the wall plane, no kerb at all.
- **The street must continue across the cell plane** in both directions: paving, kerb course and
gutter all run to the boundary, so two cells side by side read as one street. A cell that closes
its own ends is a plaza, not a street. Wide = two cells sharing the plane with their kerbs
dropped, never a kerb on the shared plane.
- **A junction cell keeps only its four corner piers**, and each arm's gutter runs in and stops at
the crossing — no kerb course ever crosses a carriageway, and no bollard posts stand in the
openings. A 3x3 medallion of the decorative paving with a light at its centre marks the crossing.
- **A road cell is one cell of a run, so there is no "end" to design**: kerbs, gutters and paving
end at the boundary plane, not at a capping block, and nothing is drawn outside the cell.
- Ten worked candidate cells for rating (path street, sidewalk street, median avenue, plaza,
junction, bridge, rail street, asphalt lane, colonnade, garden boulevard):
`~/Tools/worldedit/builds/qcroads_interior.py` (named `qcroads.py` when these notes were
written), notes in `builds/OTHPLEIN_ROADS.md`, schematics as `qcroad_01..10_*.schem`. The sheet
and save helpers (`sheet_qcroads.py`, `save_qcroads.py`) are no longer in the repo;
`builds/save_qcroads_system.py` does the decode-and-compare for the current road system.

## Entity types seen so far (component choices still to catalogue)

Palace (underground): library, study, office, bedroom/bedchamber, bath/washroom, storage, plus its
roof garden at floor y -56 (`smooth_quartz` 5684 + `moss_block` 3484 + `white_lavender` 2577 +
jacaranda slabs/fences, `quartz_block_squares` paving). Garden levels recur above ground too (grass
at y 62 and y 126), so **garden** is an entity type: one slab of moss/grass + a single flowering
plant + the level's stone, railed with the family's furniture, no walls.
City (above ground): spaceport, farm, machinery hall, transport/rail, academy/classrooms, garden,
monumental plaza. Take a new type's components from the census of the level it sits on before
designing it.

## Review rules the user stated (a ten-design pass, applied)

These came from ranking ten single-cell buildings and are house law, not taste:

- **Piers: normal, dense, and the 2x2 exception.** A *normal* pier is the four corner cells
  only, in the wall plane, nothing outside the cell. A *dense* pier is the corner plus one block
  **outward** along each of its two edges — three cells per corner, twelve for the building — and
  no diagonal (the outward diagonal alone was the thing rejected: it reads as a detached post).
  A *2x2* pier is the dense one plus the outward diagonal, so the corner reads as a solid 2x2
  mass; that is the heavy cubic frame, wanted on a building like the sandstone academy whose flat
  roof makes it read cubic overall. Dense and 2x2 grow outside the cell, so they belong on exposed
  faces only, and an extruded corner stops at y7 — under the coping, never through the eave.
  Further piers, if any, sit in the wall plane at the bay lines (`x`/`z` = 2 and 6).
- **The pier must read as a pier.** A corner the same block as the wall is invisible at render
  scale: give it a contrasting block (the academy answers red sandstone against sandstone, the
  forge basalt against blackstone bricks).
- **No designated roof: the column and the cornice converge in a stepped head** (measured on
  the White Palace's top, y -9..-6, x -114..-84, z 262..264, a thick column at every bay
  joint). At the roof plane the cornice runs one out, continuous; the column's 2-out layer and
  corner diagonal stop **flush with it** in a plain head block (`quartz_block` over
  `quartz_pillar`), and the column is solid through the cornice line. The 1-out layer rises
  **one more** (y+1), the axis on the wall plane **one more again** (y+1..y+2, standing in the
  parapet ring), and an `end_rod` finial stands on each 1-out top (y+2). So every joint ends
  as a three-step pyramid; nothing stops square. **This is the normal top of every thick
  column, roof or no roof**: an artistic roof (a hip) coexists with the joint — the head rises
  through the cornice and the eave and the roof flows round it (the user's sketch on the
  brickworks market hall). The finial light is optional. qckit: `crown()`, roles `crown`,
  `finial`.
  Under a hip, the eave starts **two out** at y+1 and **every row rises one** — a continuous
  slope, no flat slab tread between the eave and the roof above it — and **the roof never
  rests on the column**: the whole head stands one above the slope at every layer (2-out +
  diagonal to y+2, 1-out to y+3, axis to y+4), so the roof meets the column's sides.
  Nothing of the eave wraps round the front of a corner column, and the spot above the corner
  diagonal head is never roof — empty, or a decoration (user, on the brickworks tower and
  market hall).
- **Roof one block proud of the coping.** Wall → stair coping *in* the wall plane at y8 → roof
  eave at y9 one block further out. Three separate planes; a roof flush with the cornice reads as
  one thick edge and is marked down. Any roof level (a lighthouse cap included) overhangs the
  level below by exactly one block.
- **Pavement couples the building to the ground.** The ring outside the footprint is built paving
  at floor level, never grass, with a threshold stair at the door and a 3-wide path off it. A
  windowsill slab (or a leaf block) on the outer face is the accepted alternative.
- **The pitched hip is the common roof.** Unique roofs (a floating flat slab, a glasshouse gable)
  are allowed but should stay a minority, and a unique roof used often has to look natural first.
  A flat roof garden is accepted (it was the best-scoring design).
- **Storey height**: use the full 7 when you can. When you cannot, split it **3 + 1 + 3** — two
  half-storeys with the mezzanine floor at y4 — not one oddly short room.
- Element breakdown of the ten: the five "main type" cells scored 80% and were faulted only on
  roof / pillar / pavement; the unique ones scored 60-95%. The cubic sandstone cell (95%) won on
  being cubic: chamfering is for buildings that want to read round, not a default.

## Re-measure before designing (read-only)

```bash
cd ~/Tools/worldedit/quarterchunk
R="…/saves/Above and Beyond/region"
python3 qcanalyse.py storeys "$R" -200 -64 248 376 118 125 0 6 0   # the level's cell map
python3 qcanalyse.py layout  "$R" …                                # walls / doors per cell side
python3 qcanalyse.py slice   "$R" …                                # block-resolution slices + free width
python3 qcanalyse.py section "$R" -116 -100 336 344 116 129 0 6 0  # facade in profile (one section)
python3 qcanalyse.py lights  "$R" …                                # the light rule on site
python3 qcanalyse.py windows "$R" …                                # the window rule on site
python3 qcanalyse.py skin    "$R" …                                # the skin, +1/+2/+3 outward
python3 qcanalyse.py roads   "$R" …                                # paving and kerbs
python3 qcsurvey.py          "$R" …                                # palette by position class
python3 cityscan.py          "$R" … --dump /tmp/level.pickle       # per-level census
```

Limits: the above-ground sample is the 9 levels y 62..126 of the Othplein column (16x16 cells
each), plus two single buildings (the academy, the palace) in detail; the district table is a
per-level census, not a per-building survey; `cityscan.py` filters terrain by block name only, so
a few natural blocks with properties slip into its counts.
