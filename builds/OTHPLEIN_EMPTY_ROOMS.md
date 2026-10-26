# Othplein, above ground — the empty QC cells and rooms

Every QC cell in the above-ground city that has a floor, a ceiling and **nothing inside it**: **143 cells**, in 21 stacks (groups that share a footprint and material family). Read out of `saves/Above and Beyond` (`r.-1.0.mca`), levels walk y63 … y119.

**Naming.** Cells are named by *relative position inside their own stack* (bay = counting from the west, row = counting from the north) plus the *block* they are built from, then the world walk level — e.g. `Prismarine Station, bay 2.3 @y95 (prismarine floor, prismarine brick wall)`. World coordinates of the cell's north-west floor corner are in the table, so you can `/tp` there.

**How a cell was measured** (read-only, from a copy of the region in `~/.hermes/cache/scratch/othplein/`):

- the floor plane is local y0, the free interior local y1..7, the ceiling local y8; walk level = local y1;
- a *built* floor/ceiling = at least 40 of the 81 blocks at that plane are not terrain;
- a *walled* side = the 7x3 block band at the walking level (local y1..3) is mostly filled; a *door N-wide* is the free run through it; *open* = the whole 7-wide band is free (a bay of a hall, or a street cell);
- *empty* = not one block in the 7x7x7 interior.

Below, the table also lists what is behind every walled side, because that is what the room's purpose has to be guessed from.


### Empty cells per level

| walk level | empty cells | stacks they are in |
|---|---|---|
| y63 | 13 | §2, §3, §5, §6 |
| y71 | 11 | §2, §3, §5, §6 |
| y79 | 30 | §1, §2, §3, §4, §5, §6, §10, §12 |
| y87 | 23 | §1, §2, §4, §5, §6, §7, §10 |
| y95 | 16 | §1, §2, §4, §5, §10 |
| y103 | 23 | §1, §2, §4, §5, §9, §10, §14 |
| y111 | 16 | §1, §2, §5, §8, §10, §11, §13 |
| y119 | 11 | §1, §2, §5, §10 |
| **total** | **143** | |


### My reading of the 143, before any design

- **Indoor rooms to fit out (86 cells)** — §3 warehouse (15), §4 Prismarine Station (16), §5 west loggia (20), §6 garden block (26), §7 station annex (3), §8 pool-side row (3), §11 pool-side bay (1), §12 lava-feature room (1), §13 industrial bay (1).
- **Open-air but worth furnishing (6 cells)** — §9 academy roof terrace.
- **Circulation, landings and street (51 cells)** — §1 central paving stack (30), §2 lift landings (14), §10 south-west street column (6), §14 lava walkway bay (1). These are the ones I would leave alone or give street/landing furniture only (a bench, a sign, a planter, a kerb lamp).
- **Enclosure, for reference:** of the 143, **7 are walled on all four sides and 9 on three**, 66 on two, and 61 on one or none — the ones with two walls have the other two sides fully open, which in this city's house style means the cell is a bay of a larger hall rather than a separate room (the partitions are simply omitted — normal here, per your own conventions). Anything fully open on three or four sides is a hall floor, not a room.

### What I did *not* count as an empty room

- cells with any furniture in them (the fitted-out rooms) — 395 distinct interior motifs were found among the furnished cells;
- cells holding only the house shell decoration (`chiseled_stone_bricks` corners, `*_stairs` cornices, oak-trapdoor shutters, wall lamps) and nothing else — those are finished empty rooms by the builder's own hand;
- stair bays (a cell whose interior is one flight — e.g. 39 `stone_brick_stairs` at x -112, z 320, walk 63/71);
- cells without a built floor or without a ceiling (open-air cells — the roof level y127 terraces, and every uncovered street cell);
- the underground White Palace (floors y%8==0, y -56..-8): different complex, out of scope for "above ground".

### The calls I need you to confirm

1. **Bay or room?** A cell walled on two sides with the other two fully open is a bay of a hall in this style. Do you want each bay furnished as its own room (the academy repeats one desk motif per bay), or each *hall* designed as one space?
2. **Are §1 (30 paving cells) rooms in your book?** I read them as the city's central gallery/concourse over the rail yard and left them as circulation. If you want them fitted out, they become the biggest single piece of work here.
3. **Lift landings (§2, 14 cells) and the south-west street column (§10, 6)** — circulation in my reading. Fit-out (a per-floor lobby) or leave?
4. **Individual purposes.** My guesses are group level; several of these cells may already have a purpose in your head (e.g. the station's rooms, the warehouse's). Correct me per stack and I will design against the corrections.

### Reachability check

Per storey, poured through the walking-level openings: **every one of the 143 sits in a component that also contains fitted-out rooms**, so none is a sealed or unreachable pocket. Two cells (station bays at x -144, walk 87) are in a 5-cell component with no street cell of its own — they are entered from the station's own stair, not off a road.

### Check maps

One PNG per walk level, the 143 cells highlighted on the QC lattice and labelled with the section number and the bay.row handle, so you can see at a glance where they are:

`/home/naromil/Tools/worldedit/builds/othplein_checkmaps/checkmap_y63.png` … `checkmap_y119.png` (y63, y71, y79, y87, y95, y103, y111, y119; north at the top, x running right).

---


## 1. Central paving stack (stone-crushed floors, stone-small-brick walls)

**Where:** middle of the city, immediately north of the rail yard: x -120..-96, z 288..304 — 3 bays x 2 rows, six storeys (walk 79, 87, 95, 103, 111, 119). East of the factory hall, north of the station throat.

**Cells:** 30 — walk levels y79, y87, y95, y103, y111, y119 · floor blocks {'stone_crushed_connecting': 30} · paving-floor cells 30/30 · walled on 4/3/2/1/0 sides: 0/0/18/12/0

**What is there now:** 30 cells whose floor and ceiling are the city's accent paving (`rechiseled:stone_crushed_connecting`) and whose walls are `stone_small_bricks`. Sides are mostly open: 18 of the 30 cells are walled on two sides and 12 on one, none on three or four; nothing inside any of them. At walk 95 the same footprint is the smooth-stone platform slab, and the rail tracks run through the cells around it; at walk 103 the row north of it is a pillared street with a `car:sign_post`; at walk 119 the row north of it is an AE2 room (`ae2:cable_bus`).

**Purpose guess:** **Circulation, not rooms** — the city's central covered gallery/concourse over the rail yard: platform bays at walk 95, and the open galleries above and below it (the walk-79 level has diagonal-paving platforms in the cells to the north, i.e. balcony decks). If you want them filled, they read as: station concourse and market gallery (stalls, kiosks, notice boards, benches, planters) rather than enclosed rooms.

**Confidence:** medium-high that these are gallery/street cells; low on any single use


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @79 | 79 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | empty | N:furnished mango_leaves,grass_block W:furnished sheet_metal_block,seared_bricks |
| 2.1 @79 | 79 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | stone_small_bricks wall, 3-wide door · open · open · open | empty | N:furnished grass_block,water |
| 3.1 @79 | 79 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | empty | N:furnished mango_leaves,grass_block E:furnished chiseled_stone_bricks |
| 1.2 @79 | 79 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | empty | S:furnished chiseled_stone_bricks W:furnished yellow_blossom_leaves,chiseled_stone_bricks |
| 2.2 @79 | 79 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · stone_small_bricks wall, 3-wide door · open | empty | S:furnished oak_leaves,chiseled_stone_bricks |
| 1.1 @87 | 87 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | empty | N:furnished mango_leaves,chiseled_stone_bricks W:furnished sheet_metal_block,industrial_iron_block |
| 2.1 @87 | 87 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | stone_small_bricks wall, 3-wide door · open · open · open | empty | N:furnished sheet_metal_block,chiseled_stone_bricks |
| 3.1 @87 | 87 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | empty | N:furnished mango_leaves,chiseled_stone_bricks E:furnished chiseled_stone_bricks |
| 1.2 @87 | 87 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | empty | S:furnished chiseled_stone_bricks,oak_leaves W:furnished chiseled_stone_bricks,andesite_support |
| 2.2 @87 | 87 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | empty | S:furnished chiseled_stone_bricks,sheet_metal_block |
| 1.1 @95 | 95 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | empty | N:furnished chiseled_stone_bricks W:furnished chiseled_stone_bricks,snow |
| 2.1 @95 | 95 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | empty | N:furnished chiseled_stone_bricks |
| 3.1 @95 | 95 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | empty | N:furnished chiseled_stone_bricks E:furnished chiseled_stone_bricks |
| 1.2 @95 | 95 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | empty | S:furnished chiseled_stone_bricks W:furnished chiseled_stone_bricks,snow |
| 2.2 @95 | 95 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | empty | S:furnished chiseled_stone_bricks |
| 1.1 @103 | 103 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | empty | N:furnished chiseled_stone_bricks,cobblestone_pillar_connecting W:furnished chiseled_stone_bricks |
| 2.1 @103 | 103 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | empty | N:furnished chiseled_stone_bricks,cobblestone_pillar_connecting |
| 3.1 @103 | 103 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | empty | N:furnished chiseled_stone_bricks,sign_post E:furnished chiseled_stone_bricks |
| 1.2 @103 | 103 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | empty | S:furnished chiseled_stone_bricks W:furnished chiseled_stone_bricks,cobblestone_pillar_connecting |
| 2.2 @103 | 103 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | empty | S:furnished chiseled_stone_bricks |
| 1.1 @111 | 111 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · stone_small_bricks wall, 3-wide door | empty | N:furnished chiseled_stone_bricks,af/quark/blossom_bench W:furnished chiseled_stone_bricks |
| 2.1 @111 | 111 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | empty | N:furnished chiseled_stone_bricks,rope_buntings |
| 3.1 @111 | 111 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | empty | N:furnished maple_log,maple_planks E:furnished sheet_metal_block,chiseled_stone_bricks |
| 1.2 @111 | 111 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · stone_small_bricks wall, 3-wide door · wall stone_small_bricks | empty | S:furnished oak_leaves,chiseled_stone_bricks W:furnished chiseled_stone_bricks |
| 2.2 @111 | 111 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · stone_small_bricks wall, 3-wide door · open | empty | S:furnished chiseled_stone_bricks,chiseled_sandstone |
| 1.1 @119 | 119 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · stone_small_bricks wall, 3-wide door | empty | N:furnished chiseled_stone_bricks,cable_bus W:furnished chiseled_stone_bricks |
| 2.1 @119 | 119 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | empty | N:furnished chiseled_stone_bricks,cable_bus |
| 3.1 @119 | 119 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | empty | N:furnished maple_log,maple_planks E:furnished chiseled_stone_bricks |
| 1.2 @119 | 119 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | empty | S:furnished chiseled_stone_bricks,chiseled_red_sandstone W:furnished chiseled_stone_bricks,statue |
| 2.2 @119 | 119 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | empty | S:furnished chiseled_stone_bricks,chiseled_red_sandstone |


## 2. White-concrete lift lobby stack

**Where:** north-centre, x -120..-104, z 264..272 — 2 bays x 1 row, at walk 63, 71, 79, 87, 95, 111 (and 103 = G10, 119 = G17). Directly under the `Elevator of Factory` waypoint (-130, 127, 268); the asphalt road with guard rails runs along its south side at walk 103.

**Cells:** 14 — walk levels y63, y71, y79, y87, y95, y103, y111, y119 · floor blocks {'white_concrete': 12, 'stone_path_connecting': 2} · paving-floor cells 2/14 · walled on 4/3/2/1/0 sides: 0/0/1/13/0

**What is there now:** 14 cells of `white_concrete` (floor, ceiling, walls) with `gray_concrete` neighbours. East of every one of them, at every level, is the same white/gray concrete cell carrying `create:metal_girder` x7 + `createdeco:andesite_catwalk` and `_catwalk_stairs` — a girder-and-catwalk shaft. The cells west/north of the stack are `white_concrete`/`gray_concrete` rooms behind 28 `create:framed_glass_pane` at every level.

**Purpose guess:** **Lift/stair landings, one per storey** — the lobby cells of the elevator and the catwalk shaft. That is why they are empty: they are circulation. Suggested treatment (if you want them to read as rooms): a per-floor lobby — bench, planter or `flower_pot`, a floor sign, a notice board, and the building's own wall lantern at walk+6; nothing that blocks the shaft opening.

**Confidence:** high


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @63 | 63 | -120, 264 | white_concrete / white_concrete | open · open · wall gray_concrete · gray_concrete wall, 3-wide door | empty | S:furnished grass_block,snow W:furnished gray_concrete,oak_leaves |
| 2.1 @63 | 63 | -112, 264 | white_concrete / white_concrete | open · open · wall gray_concrete · open | empty | S:furnished grass_block,snow |
| 1.1 @71 | 71 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:furnished birch_leaves |
| 2.1 @71 | 71 | -112, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:furnished birch_leaves |
| 1.1 @79 | 79 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:bare gray_concrete |
| 2.1 @79 | 79 | -112, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:furnished gray_concrete |
| 1.1 @87 | 87 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:bare gray_concrete |
| 2.1 @87 | 87 | -112, 264 | white_concrete / white_concrete | open · open · white_concrete wall, 3-wide door · open | empty | S:bare gray_concrete |
| 1.1 @95 | 95 | -120, 264 | white_concrete / stone_path_connecting | open · open · wall white_concrete · open | empty | S:bare gray_concrete |
| 2.1 @95 | 95 | -112, 264 | white_concrete / stone_path_connecting | open · open · wall white_concrete · open | empty | S:bare gray_concrete |
| 1.1 @103 | 103 | -120, 264 | stone_path_connecting / white_concrete | open · open · wall gray_concrete · open | empty | S:furnished asphalt_slope_flat_lower,asphalt |
| 2.1 @103 | 103 | -112, 264 | stone_path_connecting / white_concrete | open · open · wall gray_concrete · open | empty | S:paved |
| 1.1 @111 | 111 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:paved |
| 1.1 @119 | 119 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | empty | S:bare gray_concrete |


## 3. Spruce-and-deepslate warehouse block (spruce-plank floors, deepslate walls)

**Where:** north-west corner of the city, x -192..-168, z 288..312 — 3 bays x 3 rows, walk 63, 71, 79. West of it runs the west street; north of it the birch garden.

**Cells:** 15 — walk levels y63, y71, y79 · floor blocks {'spruce_planks': 15} · walled on 4/3/2/1/0 sides: 3/0/12/0/0

**What is there now:** 15 cells with `spruce_planks` floors and ceilings and `deepslate_bricks` walls (36 wall faces). Same footprint otherwise: three paved ground-floor cells (`cobblestone_brick_paving` + `stone_small_bricks` + `stone_tiles` with stone brick kerbs/stairs) at walk 63, a `deepslate_bricks` x52 solid at walk 63/79, `spruce_log` x28 stacked in one cell at walk 71 (a log pile), `deepslate_bricks` x26 masses in four cells at walk 71, `sheet_metal_block` x7-15 machinery cells at walk 71/79/87, and to the north-east a `create:nixie_tube` x8 machine room.

**Purpose guess:** **A workshop/warehouse**: the log pile and the paved ground floor say storage and handling; the machines next door say it is fed by the machinery hall. The empty cells read as store rooms, a loading bay, the foreman's office, staff rooms and a workshop floor — the kind of building whose rooms want shelves, crates, barrels, workbenches and a hoist, not soft furniture.

**Confidence:** medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 2.1 @63 | 63 | -184, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door · open | empty | N:furnished deepslate_bricks S:furnished deepslate_bricks |
| 3.1 @63 | 63 | -176, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · open · open | empty | N:furnished deepslate_bricks E:furnished deepslate_bricks,chiseled_deepslate |
| 3.2 @63 | 63 | -176, 296 | spruce_planks / spruce_planks | open · deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door | empty | E:furnished deepslate_bricks,nixie_tube W:furnished deepslate_bricks |
| 2.3 @63 | 63 | -184, 304 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door · open | empty | N:furnished deepslate_bricks S:furnished deepslate_bricks |
| 3.3 @63 | 63 | -176, 304 | spruce_planks / spruce_planks | open · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · open | empty | E:furnished deepslate_bricks,chiseled_deepslate S:furnished deepslate_bricks |
| 1.1 @71 | 71 | -192, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door | empty | N:furnished deepslate_bricks,sheet_metal_block E:furnished deepslate_bricks S:furnished deepslate_bricks W:furnished cobblestone_brick_paving,deepslate_bricks |
| 3.1 @71 | 71 | -176, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door | empty | N:furnished deepslate_bricks,birch_leaves E:furnished deepslate_bricks S:furnished deepslate_bricks W:furnished deepslate_bricks |
| 3.3 @71 | 71 | -176, 304 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door | empty | N:furnished deepslate_bricks E:furnished deepslate_bricks S:furnished spruce_leaves,deepslate_bricks W:furnished deepslate_bricks |
| 1.1 @79 | 79 | -192, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · open · open · deepslate_bricks wall, 3-wide door | empty | N:furnished deepslate_bricks,sheet_metal_block W:furnished cobblestone_brick_paving,deepslate_bricks |
| 2.1 @79 | 79 | -184, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door · open | empty | N:furnished deepslate_bricks S:furnished deepslate_bricks |
| 3.1 @79 | 79 | -176, 288 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · open · open | empty | N:furnished deepslate_bricks E:furnished deepslate_bricks |
| 1.2 @79 | 79 | -192, 296 | spruce_planks / spruce_planks | open · deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door | empty | E:furnished deepslate_bricks W:furnished cobblestone_brick_paving,stone_small_bricks |
| 3.2 @79 | 79 | -176, 296 | spruce_planks / spruce_planks | open · deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door | empty | E:furnished deepslate_bricks W:furnished deepslate_bricks |
| 2.3 @79 | 79 | -184, 304 | spruce_planks / spruce_planks | deepslate_bricks wall, 3-wide door · open · deepslate_bricks wall, 3-wide door · open | empty | N:furnished deepslate_bricks S:furnished deepslate_bricks |
| 3.3 @79 | 79 | -176, 304 | spruce_planks / spruce_planks | open · deepslate_bricks wall, 3-wide door · deepslate_bricks wall, 3-wide door · open | empty | E:furnished deepslate_bricks S:furnished deepslate_bricks |


## 4. Prismarine Station block (prismarine floors and walls)

**Where:** west-centre, x -144..-128, z 312..336 — 2 bays x 3 rows, walk 79, 87, 95, 103. The `Prismarine Station` waypoint at (-136, 95, 315) sits inside this footprint, on the rail level.

**Cells:** 16 — walk levels y79, y87, y95, y103 · floor blocks {'prismarine': 16} · walled on 4/3/2/1/0 sides: 2/1/6/7/0

**What is there now:** 16 cells with `prismarine` floors and `prismarine_bricks` walls. Same footprint otherwise: a pool cell at walk 79 (water 11 + `prismarine_bricks` + `chiseled_sandstone` + 17 `create:framed_glass_trapdoor`), tiled prismarine bays at walk 79, `smooth_stone` + 56 `create:framed_glass_pane` glass hall to the east at walk 87, `end_stone` + `sandstone_slab` bays at walk 95 beside the platforms, a sandstone bench room (`sandstone` x14 + pressure plate + dark oak window x32) at walk 95/103, and below at walk 111 the rocky cobblestone/obsidian/cave-vine cave room.

**Purpose guess:** **The station's own rooms**, 1:1 with a real station: walk 79 = booking hall / ticket office and waiting rooms around the pool court; walk 87 = the glass concourse gallery with the station offices and a left-luggage room; walk 95 = the platform-level rooms (waiting room, staff room, bench room with the pressure plate); walk 103 = the upper concourse/footbridge deck. This is the group I am most confident about.

**Confidence:** high that this is the station; medium on the individual rooms


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @79 | 79 | -144, 312 | prismarine / prismarine | wall prismarine_bricks · prismarine_bricks + 1-wide slot · prismarine_bricks + 1-wide slot · wall prismarine_bricks | empty | N:furnished prismarine_bricks,chiseled_sandstone E:furnished prismarine_bricks S:furnished prismarine_bricks W:furnished prismarine_bricks,chiseled_sandstone |
| 1.3 @79 | 79 | -144, 328 | prismarine / stone_bricks | prismarine_bricks + 1-wide slot · prismarine_bricks + 1-wide slot · wall prismarine_bricks · wall prismarine_bricks | empty | N:furnished prismarine_bricks E:furnished prismarine_bricks S:furnished prismarine_bricks,chiseled_sandstone W:furnished prismarine_bricks,chiseled_sandstone |
| 1.1 @87 | 87 | -144, 312 | prismarine / prismarine | wall prismarine_bricks · open · open · wall prismarine_bricks | empty | N:furnished sheet_metal_block W:bare dark_prismarine |
| 2.1 @87 | 87 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · dark_prismarine wall, 3-wide door · wall prismarine_bricks · open | empty | N:furnished sheet_metal_block E:bare stone_bricks S:bare prismarine_brick_stairs |
| 1.1 @95 | 95 | -144, 312 | prismarine / prismarine | wall prismarine_bricks · dark_prismarine wall, 4-wide door · open · wall prismarine_bricks | empty | N:furnished end_stone,chiseled_sandstone E:bare prismarine W:bare dark_prismarine |
| 2.1 @95 | 95 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · wall prismarine_bricks · open · dark_prismarine wall, 4-wide door | empty | N:furnished end_stone,chiseled_sandstone E:bare smooth_stone W:bare prismarine |
| 1.2 @95 | 95 | -144, 320 | prismarine / prismarine | open · open · open · wall prismarine_bricks | empty | W:bare dark_prismarine |
| 2.2 @95 | 95 | -136, 320 | prismarine / prismarine | open · wall prismarine_bricks · open · open | empty | E:bare smooth_stone |
| 1.3 @95 | 95 | -144, 328 | prismarine / prismarine | open · open · open · wall prismarine_bricks | empty | W:bare dark_prismarine |
| 2.3 @95 | 95 | -136, 328 | prismarine / prismarine | open · wall prismarine_bricks · prismarine_bricks wall, 3-wide door · open | empty | E:bare smooth_stone S:furnished sandstone,heavy_weighted_pressure_plate |
| 1.1 @103 | 103 | -144, 312 | prismarine / prismarine | dark_prismarine wall, 5-wide door · open · open · wall prismarine_bricks | empty | W:bare dark_prismarine |
| 2.1 @103 | 103 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · wall prismarine_bricks · open · open | empty | N:paved E:paved |
| 1.2 @103 | 103 | -144, 320 | prismarine / prismarine | open · open · open · wall prismarine_bricks | empty | W:bare dark_prismarine |
| 2.2 @103 | 103 | -136, 320 | prismarine / prismarine | open · wall prismarine_bricks · open · open | empty | E:paved |
| 1.3 @103 | 103 | -144, 328 | prismarine / prismarine | open · open · prismarine_bricks wall, 5-wide door · wall prismarine_bricks | empty | W:bare dark_prismarine |
| 2.3 @103 | 103 | -136, 328 | prismarine / prismarine | open · wall prismarine_bricks · prismarine_bricks wall, 3-wide door · open | empty | E:paved S:furnished sandstone,heavy_weighted_pressure_plate |


## 5. West-edge deepslate loggia (deepslate floors, columnar bays)

**Where:** the city's south-west edge, x -192..-176, z 344..360 — 2 bays x 2 rows, all eight storeys (walk 63 … 119), immediately inside the west street (x -200..-192) and beside the city's big west staircase.

**Cells:** 20 — walk levels y63, y71, y79, y87, y95, y103, y111, y119 · floor blocks {'deepslate_bricks': 20} · walled on 4/3/2/1/0 sides: 0/0/8/10/2

**What is there now:** 20 cells, `deepslate_bricks` floor and ceiling, on every storey. The same footprint's other levels are columnar bays: `rechiseled:cobbled_deepslate_pillar_connecting` x14 per cell (walk 79…103), a paved `cobblestone_brick_paving` + `stone_tiles` room at walk 63 with a `stone_pressure_plate`, a snowy `stone_waves` floor at walk 71. North of the stack the same at walk 63/71/110/119 holds columns with pressure plates; the cell column x -200..-192 on every storey is a paved street cell (`cobblestone_brick_paving`, kerbs, `stone_small_bricks`).

**Purpose guess:** **The loggia/colonnade stack along the west street** — one open bay per storey facing the street, behind the column rhythm. Reads as the west street's shops/offices/workshops if you want rooms (they are the only deepslate cells with a street frontage), or as a vertical circulation core if the staircase next door already serves the levels.

**Confidence:** medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 2.1 @63 | 63 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting,stone_pressure_plate E:furnished cobbled_deepslate_pillar_connecting |
| 2.2 @63 | 63 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished dark_oak_leaves,cobbled_deepslate_pillar_connecting |
| 2.1 @71 | 71 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | empty | N:furnished blue_blossom_leaves,cobbled_deepslate_pillar_connecting E:furnished obsidian,deepslate_bricks |
| 2.2 @71 | 71 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished obsidian,deepslate_bricks |
| 1.1 @79 | 79 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks + 1-wide slot · wall deepslate_bricks · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting,blue_blossom_leaves E:furnished cobbled_deepslate_pillar_connecting |
| 1.2 @79 | 79 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished cobbled_deepslate_pillar_connecting |
| 1.1 @87 | 87 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks + 1-wide slot · wall deepslate_bricks · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting E:furnished cobbled_deepslate_pillar_connecting |
| 1.2 @87 | 87 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished cobbled_deepslate_pillar_connecting |
| 1.1 @95 | 95 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks + 1-wide slot · wall deepslate_bricks · open · open | empty | N:furnished vine,cobbled_deepslate_pillar_connecting E:furnished cobbled_deepslate_pillar_connecting |
| 1.2 @95 | 95 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished cobbled_deepslate_pillar_connecting |
| 1.1 @103 | 103 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks + 1-wide slot · wall deepslate_bricks · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting,chiseled_tuff_bricks E:furnished cobbled_deepslate_pillar_connecting |
| 1.2 @103 | 103 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished cobbled_deepslate_pillar_connecting |
| 1.1 @111 | 111 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks + 1-wide slot · open · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting |
| 2.1 @111 | 111 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting,stone_pressure_plate E:furnished cobbled_deepslate_pillar_connecting |
| 1.2 @111 | 111 | -192, 352 | deepslate_bricks / deepslate_bricks | open · open · open · open | empty | — |
| 2.2 @111 | 111 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished cobbled_deepslate_pillar_connecting |
| 1.1 @119 | 119 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks + 1-wide slot · open · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting |
| 2.1 @119 | 119 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | empty | N:furnished cobbled_deepslate_pillar_connecting,stone_pressure_plate E:furnished cobbled_deepslate_pillar_connecting |
| 1.2 @119 | 119 | -192, 352 | deepslate_bricks / deepslate_bricks | open · open · open · open | empty | — |
| 2.2 @119 | 119 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | empty | E:furnished cobbled_deepslate_pillar_connecting |


## 6. Granite-and-diorite garden block (stone-brick floors, granite/diorite piers)

**Where:** centre-south of the city, x -128..-96, z 312..360 — 4 bays x 6 rows, four storeys (walk 63, 71, 79, 87). South of the rail yard, under the academy's south wing; its ground floor opens straight onto grass, ponds and orchards.

**Cells:** 26 — walk levels y63, y71, y79, y87 · floor blocks {'stone_bricks': 26} · walled on 4/3/2/1/0 sides: 2/5/12/5/2

**What is there now:** 26 cells with `stone_bricks` floors/ceilings and `polished_granite` and `polished_diorite` piers (30 granite, 19 diorite wall faces). Same footprint otherwise holds: a garden with oak and orange trees, two ponds (water + lily pads), grass lawns, a berry patch (`sweet_berry_bush`) at walk 79, a stair bay (walk 63/71 at x -112, z 320 = 39 `stone_brick_stairs`), and at walk 71 the row north is the mossy stone-wave terrace. One cell (bay 4, row 5, walk 79) sits against the lava feature (`lava` x 252 behind `create:industrial_iron_window`).

**Purpose guess:** The garden district's **indoor rooms around the lawns and ponds**: ground floor (walk 63) = garden pavilions / gates to the terrace and the pond decks; walk 71 and 79 = the garden rooms proper — plant/orangerie room, tea room, gardener's store, seed store, potting room, tool shed; the cell against the lava at walk 79 = a forge/boiler room or its viewing room. It is the block where the house style is most 'building', so it is the best candidate for furnished rooms.

**Confidence:** medium (that these are garden-district rooms); individual uses are guesses


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 4.1 @63 | 63 | -104, 312 | stone_bricks / stone_bricks | wall polished_granite · wall polished_granite · open · open | empty | N:furnished oak_leaves,smooth_stone E:furnished smooth_stone,oak_leaves |
| 4.2 @63 | 63 | -104, 320 | stone_bricks / stone_bricks | open · wall polished_granite · open · open | empty | E:furnished smooth_stone,oak_leaves |
| 3.3 @63 | 63 | -112, 328 | stone_bricks / stone_bricks | open · open · wall polished_granite · wall polished_granite | empty | S:furnished grass_block,grass W:furnished oak_leaves,grass_block |
| 4.3 @63 | 63 | -104, 328 | stone_bricks / stone_bricks | open · wall polished_granite · wall polished_granite · open | empty | E:furnished smooth_stone,oak_leaves S:furnished oak_leaves,dirt |
| 4.1 @71 | 71 | -104, 312 | stone_bricks / stone_bricks | wall polished_granite · wall polished_granite · open · open | empty | N:furnished chiseled_stone_bricks E:bare smooth_stone |
| 4.2 @71 | 71 | -104, 320 | stone_bricks / stone_bricks | open · wall polished_granite · open · open | empty | E:bare smooth_stone |
| 3.3 @71 | 71 | -112, 328 | stone_bricks / stone_bricks | open · open · wall polished_granite · wall polished_granite | empty | S:furnished oak_leaves,oak_planks W:bare smooth_stone |
| 4.3 @71 | 71 | -104, 328 | stone_bricks / stone_bricks | open · polished_granite wall, 3-wide door · polished_granite wall, 3-wide door · open | empty | E:furnished oak_leaves S:furnished oak_leaves |
| 1.1 @79 | 79 | -128, 312 | stone_bricks / stone_bricks | wall polished_granite · open · wall polished_granite · wall prismarine_bricks | empty | N:furnished yellow_blossom_leaves,smooth_stone S:furnished oak_leaves W:furnished prismarine_bricks |
| 2.1 @79 | 79 | -120, 312 | stone_bricks / stone_bricks | wall polished_granite · polished_granite wall, 3-wide door · wall polished_granite · open | empty | N:furnished chiseled_stone_bricks E:bare stone_bricks S:bare framed_glass |
| 3.1 @79 | 79 | -112, 312 | stone_bricks / smooth_stone | smooth_stone wall, 3-wide door · polished_granite wall, 3-wide door · smooth_stone wall, 5-wide door · polished_granite wall, 3-wide door | empty | N:furnished oak_leaves,chiseled_stone_bricks E:bare stone_bricks W:bare stone_bricks |
| 4.1 @79 | 79 | -104, 312 | stone_bricks / stone_bricks | wall polished_granite · wall polished_granite · wall polished_granite · polished_granite wall, 3-wide door | empty | N:furnished chiseled_stone_bricks E:bare smooth_stone S:bare stone_bricks W:bare stone_bricks |
| 3.3 @79 | 79 | -112, 328 | stone_bricks / stone_bricks | polished_granite wall, 3-wide door · polished_granite wall, 3-wide door · polished_granite wall, 3-wide door · polished_granite wall, 3-wide door | empty | N:bare stone_bricks E:bare stone_bricks S:bare stone_bricks W:bare framed_glass |
| 3.4 @79 | 79 | -112, 336 | stone_bricks / stone_bricks | polished_granite wall, 3-wide door · open · open · open | empty | N:bare stone_bricks |
| 4.4 @79 | 79 | -104, 336 | stone_bricks / stone_bricks | wall polished_diorite · wall polished_diorite · open · open | empty | N:bare stone_bricks E:bare smooth_stone |
| 3.5 @79 | 79 | -112, 344 | stone_bricks / stone_bricks | open · open · open · wall polished_diorite | empty | W:furnished sweet_berry_bush,vine |
| 4.5 @79 | 79 | -104, 344 | stone_bricks / stone_bricks | open · wall polished_diorite · wall polished_diorite · open | empty | E:bare smooth_stone S:bare smooth_stone |
| 3.6 @79 | 79 | -112, 352 | stone_bricks / stone_bricks | open · wall polished_diorite · polished_diorite wall, 3-wide door · wall polished_diorite | empty | E:bare smooth_stone S:paved W:furnished sweet_berry_bush,vine |
| 2.1 @87 | 87 | -120, 312 | stone_bricks / smooth_stone | wall andesite_bars · andesite_bars wall, 3-wide door · wall andesite_bars · open | empty | N:furnished chiseled_stone_bricks,oak_leaves E:furnished oak_leaves S:bare smooth_stone |
| 4.1 @87 | 87 | -104, 312 | stone_bricks / smooth_stone | wall andesite_bars · andesite_bars wall, 3-wide door · andesite_bars wall, 3-wide door · andesite_bars wall, 3-wide door | empty | N:furnished chiseled_stone_bricks,oak_leaves E:furnished oak_leaves S:furnished oak_leaves W:furnished oak_leaves |
| 3.3 @87 | 87 | -112, 328 | stone_bricks / smooth_stone | andesite_bars wall, 3-wide door · wall smooth_stone · polished_diorite wall, 3-wide door · smooth_stone wall, 6-wide door | empty | N:furnished oak_leaves E:furnished oak_leaves S:bare stone_bricks |
| 2.4 @87 | 87 | -120, 336 | stone_bricks / smooth_stone | wall polished_diorite · open · wall polished_diorite · wall polished_diorite | empty | N:bare stone_bricks S:bare smooth_stone W:bare smooth_stone |
| 3.4 @87 | 87 | -112, 336 | stone_bricks / smooth_stone | polished_diorite wall, 3-wide door · open · open · open | empty | N:bare stone_bricks |
| 4.4 @87 | 87 | -104, 336 | stone_bricks / smooth_stone | wall polished_diorite · wall polished_diorite · open · open | empty | N:furnished oak_leaves E:bare smooth_stone |
| 3.5 @87 | 87 | -112, 344 | stone_bricks / smooth_stone | open · open · polished_diorite wall, 3-wide door · wall polished_diorite | empty | S:bare stone_bricks W:bare smooth_stone |
| 4.5 @87 | 87 | -104, 344 | stone_bricks / smooth_stone | open · wall polished_diorite · wall polished_diorite · open | empty | E:bare smooth_stone S:bare smooth_stone |


## 7. Station annex row (stone-brick floors, prismarine/stone piers)

**Where:** west-centre, x -144..-120, z 328..336 — 3 bays x 1 row, walk 87. Between the Prismarine Station's south side and the glass hall.

**Cells:** 3 — walk levels y87 · floor blocks {'stone_bricks': 3} · walled on 4/3/2/1/0 sides: 0/1/1/1/0

**What is there now:** 3 cells with `stone_bricks` floors and prismarine/stone walls, no interior. North of them at walk 87 are the station's prismarine bays; east and west of them at walk 87 are glass halls (`smooth_stone` x28 behind 56 `create:framed_glass_pane`); south-east is the sandstone-window bench room.

**Purpose guess:** **The station's back rooms**: offices, telegraphers'/dispatchers' room, left luggage, cleaning store, crew room — or the glass hall's gallery bays if the glass hall is the one that needs the space.

**Confidence:** medium-low


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @87 | 87 | -144, 328 | stone_bricks / prismarine | prismarine_bricks wall, 3-wide door · dark_prismarine wall, 6-wide door · smooth_stone wall, 3-wide door · stone_bricks wall, 3-wide door | empty | N:bare prismarine S:furnished smooth_stone W:furnished smooth_stone |
| 2.1 @87 | 87 | -136, 328 | stone_bricks / prismarine | wall dark_prismarine · dark_prismarine wall, 6-wide door · ? wall, 3-wide door · dark_prismarine wall, 6-wide door | empty | N:bare prismarine_brick_stairs S:furnished sandstone,heavy_weighted_pressure_plate |
| 3.1 @87 | 87 | -128, 328 | stone_bricks / smooth_stone | dark_prismarine wall, 3-wide door · smooth_stone wall, 6-wide door · wall smooth_stone · dark_prismarine wall, 6-wide door | empty | N:bare smooth_stone S:bare smooth_stone |


## 8. Pool-side sandstone row

**Where:** south-centre, x -128..-120, z 344..368 — 1 bay x 3 rows, walk 111. West of the academy's south wing, on the line of the indoor pools.

**Cells:** 3 — walk levels y111 · floor blocks {'sandstone': 3} · walled on 4/3/2/1/0 sides: 0/1/2/0/0

**What is there now:** 3 cells of `sandstone` with sandstone walls. East of them, the row of cells at walk 111 holds water x33/x32 with `chiseled_sandstone` and `createdeco:brass_facade` (a pool with brass trim), and north-east the academy's classroom/window rooms; above them at walk 119 are `sandstone` rooms carrying `oak_wall_sign`s and a `create:andesite_table_cloth`.

**Purpose guess:** **The pool court's rooms**: changing rooms, a bath attendant's room, a tea kiosk, towel store — the cells sit on the pool line with glazing onto it. The walk-119 rooms above with wall signs and a table cloth read as the court's café/signage.

**Confidence:** medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @111 | 111 | -128, 344 | sandstone / sandstone | wall sandstone · wall sandstone · sandstone_wall wall, 5-wide door · sandstone wall, 3-wide door | empty | N:furnished oak_leaves,chiseled_sandstone E:furnished water,chiseled_sandstone W:furnished chiseled_sandstone,oak_leaves |
| 1.2 @111 | 111 | -128, 352 | sandstone / sandstone | sandstone_wall wall, 5-wide door · wall sandstone · sandstone_wall wall, 5-wide door · wall sandstone | empty | E:furnished water,chiseled_sandstone W:furnished oak_leaves,chiseled_sandstone |
| 1.3 @111 | 111 | -128, 360 | sandstone / sandstone | sandstone_wall wall, 5-wide door · sandstone_wall wall, 6-wide door · cobblestone_brick_paving + 1-wide slot · sandstone wall, 2-wide door | empty | S:furnished stone_small_bricks,stone_tiles W:furnished oak_leaves,chiseled_sandstone |


## 9. Academy roof terrace (stone-path paving, guard rails)

**Where:** centre-south, x -120..-104, z 320..344 — 2 bays x 3 rows, one level only, walk 103. On top of the block whose walk-111 storey is the academy's classroom floor.

**Cells:** 6 — walk levels y103 · floor blocks {'stone_path_connecting': 6} · paving-floor cells 6/6 · walled on 4/3/2/1/0 sides: 0/0/0/0/6

**What is there now:** 6 cells of `rechiseled:stone_path_connecting` with `car:guard_rail` x7 on the outer edges and `createdeco:andesite_catwalk_railing` to the west. Above them at walk 111 are the academy rooms: `sandstone_stairs` x34 desks with a `lectern`, a `dark_oak_planks` + `sandstone` room, and desk bays; below at walk 95 the rail level runs past.

**Purpose guess:** **An open roof terrace over the academy**, looking over the rail yard and the station: rooftop garden / outdoor teaching terrace / café deck — planters, benches, an awning (wool), a couple of `lectern`s if it belongs to the academy. Not an enclosed room, so any design has to work in the open air and in rain.

**Confidence:** medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @103 | 103 | -120, 320 | stone_path_connecting / sandstone | sandstone_stairs wall, 6-wide door · open · open · open | empty | — |
| 2.1 @103 | 103 | -112, 320 | stone_path_connecting / sandstone | andesite_catwalk_railing wall, 5-wide door · open · open · open | empty | — |
| 1.2 @103 | 103 | -120, 328 | stone_path_connecting / sandstone | open · open · open · open | empty | — |
| 2.2 @103 | 103 | -112, 328 | stone_path_connecting / sandstone | open · open · open · open | empty | — |
| 1.3 @103 | 103 | -120, 336 | stone_path_connecting / sandstone | open · open · wall stone_brick_wall · open | empty | S:furnished sandstone,snow |
| 2.3 @103 | 103 | -112, 336 | stone_path_connecting / sandstone | open · open · wall stone_brick_wall · open | empty | S:furnished sandstone,snow |


## 10. South-west corner street column (stone-path floors, six storeys)

**Where:** the city's south-west corner, x -192..-184, z 360..368 — a single cell column, walk 79 (G11), 87 (G12), 95 (G13), 103 (G14), 111 (G15), 119 (G16).

**Cells:** 6 — walk levels y79, y87, y95, y103, y111, y119 · floor blocks {'stone_path_connecting': 6} · paving-floor cells 6/6 · walled on 4/3/2/1/0 sides: 0/0/4/2/0

**What is there now:** one paving cell per storey, `rechiseled:stone_path_connecting`, against the street cell column x -200..-192 (paved, kerbed) on one side and the deepslate block on the other; the neighbouring cells at each level are pillar bays or paved bays.

**Purpose guess:** **Street/corner cells, not rooms** — the south-west end of the city's street grid and the corner stair/landing. Best left as circulation, or given street furniture (sign post, bench, kerb planters) rather than a room fit-out.

**Confidence:** medium-high


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @79 | 79 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks wall, 2-wide door · cobblestone_brick_paving + 1-wide slot · open | empty | E:furnished cobbled_deepslate_pillar_connecting S:furnished stone_small_bricks,stone_tiles |
| 1.1 @87 | 87 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks wall, 2-wide door · cobblestone_brick_paving + 1-wide slot · open | empty | E:furnished cobbled_deepslate_pillar_connecting S:furnished stone_small_bricks,stone_tiles |
| 1.1 @95 | 95 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks wall, 2-wide door · cobblestone_brick_paving + 1-wide slot · open | empty | E:furnished cobbled_deepslate_pillar_connecting S:furnished stone_small_bricks,stone_tiles |
| 1.1 @103 | 103 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks wall, 2-wide door · cobblestone_brick_paving + 1-wide slot · open | empty | E:furnished cobbled_deepslate_pillar_connecting S:furnished stone_small_bricks,stone_tiles |
| 1.1 @111 | 111 | -192, 360 | stone_path_connecting / stone_path_connecting | open · open · cobblestone_brick_paving + 1-wide slot · open | empty | S:furnished stone_small_bricks,stone_tiles |
| 1.1 @119 | 119 | -192, 360 | stone_path_connecting / stone_path_connecting | open · open · cobblestone_brick_paving + 1-wide slot · open | empty | S:furnished stone_small_bricks,stone_tiles |


## 11. Pool-side single bay (sandstone), walk 111

**Where:** south-centre, x -112..-104, z 360..368, walk 111.

**Cells:** 1 — walk levels y111 · floor blocks {'sandstone': 1} · walled on 4/3/2/1/0 sides: 0/0/1/0/0

**What is there now:** one `sandstone` cell with sandstone walls; west of it the water pool (`water` x38 + brass facade at x -112..-104, z 352..360), south of it a paved corner cell, above it at walk 119 a `sandstone` room with an `oak_wall_sign`.

**Purpose guess:** **A single pool-side pavilion bay** — a changing room / tea kiosk / pool store on the water's edge. Small: one bay, so one function only.

**Confidence:** medium-low


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @111 | 111 | -112, 360 | sandstone / sandstone | wall sandstone · sandstone_wall wall, 6-wide door · cobblestone_brick_paving + 1-wide slot · sandstone_wall wall, 6-wide door | empty | N:furnished water,brass_facade S:furnished stone_small_bricks,stone_tiles |


## 12. Lava-feature room (stone floor, industrial glazing), walk 79

**Where:** centre-south, x -104..-96, z 352..360, walk 79.

**Cells:** 1 — walk levels y79 · floor blocks {'smooth_stone': 1} · walled on 4/3/2/1/0 sides: 0/1/0/0/0

**What is there now:** one cell with a stone floor and mixed stone/diorite walls, nothing inside. East of it is the lava feature — `lava` x252 + `polished_andesite` x63, seen through `create:industrial_iron_window` x14 — and below it at walk 71 a `create:framed_glass` floor room with oak leaves.

**Purpose guess:** **The room at the lava feature's window**: a forge/foundry room, a boiler room, or its viewing room — the industrial iron windows and the heat argue for iron, cauldrons, an anvil and Create machinery rather than furniture.

**Confidence:** medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @79 | 79 | -104, 352 | smooth_stone / smooth_stone | wall polished_diorite · stone_brick_wall wall, 3-wide door · smooth_stone wall, 5-wide door · wall polished_diorite | empty | N:bare stone_bricks E:furnished lava,polished_andesite W:bare stone_bricks |


## 13. Industrial platform bay (sheet metal), walk 111

**Where:** east-south edge, x -96..-88, z 360..368, walk 111.

**Cells:** 1 — walk levels y111 · floor blocks {'sheet_metal_block': 1} · walled on 4/3/2/1/0 sides: 0/0/1/0/0

**What is there now:** one cell with a metal floor and stone/sandstone walls, nothing inside. West of it a `sheet_metal_block` room, north of it a `chiseled_sandstone` + oak leaf bay, below it at walk 103 an `industrial_iron_block` + `thermal:obsidian_glass` room.

**Purpose guess:** **A machine-room bay in the industrial block** — control room, workshop, or utility room; the neighbours are all metal and obsidian glass, so keep the same palette (sheet metal, girders, obsidian glass, Create parts).

**Confidence:** low-medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @111 | 111 | -96, 360 | sheet_metal_block / sandstone | sandstone_wall wall, 5-wide door · sandstone wall, 2-wide door · cobblestone_brick_paving + 1-wide slot · sandstone_wall wall, 6-wide door | empty | E:furnished chiseled_sandstone,oak_leaves S:furnished stone_small_bricks,stone_tiles |


## 14. Lava-feature walkway bay (plating), walk 103

**Where:** east-south edge, x -88..-80, z 352..360, walk 103.

**Cells:** 1 — walk levels y103 · floor blocks {'plating_block': 1} · walled on 4/3/2/1/0 sides: 0/0/0/1/0

**What is there now:** one cell with a `plating_block` floor, nothing inside; below it at walk 95 the same column is the lava feature (`lava` x120 + `polished_andesite`, industrial iron windows) and above at walk 111 a `sheet_metal_block` + oak leaf room; the cells around are paved with kerbs.

**Purpose guess:** **A walkway/balcony bay on the plating platform above the lava** — an overlook deck (railing, benches, a map board) or an industrial staging bay.

**Confidence:** medium


| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking height: N · E · S · W | inside | neighbours that are walled off |
|---|---|---|---|---|---|---|
| 1.1 @103 | 103 | -88, 352 | plating_block / sheet_metal_block | open · cobblestone_brick_paving + 1-wide slot · open · open | empty | E:furnished stone_tiles,stone_small_bricks |
