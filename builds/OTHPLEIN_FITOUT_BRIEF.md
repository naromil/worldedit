# Othplein above ground — fit-out brief, building by building

Second pass, after your corrections. Two changes from the first identification:

- the scan is now **the whole building**, not just the cells with nothing in them: a cell counts as needing a fit-out when it holds no *fitting* (no furniture, no machinery cluster, no planting). Structure is not a fitting: walls, floors, glass, stairs, railings, girders, catwalks, tracks, roads and concrete/stone mass leave a cell empty.

- **passages and open bays are included**: a cell walled on two sides is a bay of a hall, walled on one side it is a passage, walled on none it is hall floor. Streets, rail beds and stair flights are listed too, but marked as circulation so you can see I did not mistake them for rooms.

Classes: **room** = walls on 3-4 sides · **bay of a hall** = 2 sides · **passage** = 1 side · **hall floor** = none · **street/platform**, **rail**, **stair** = circulation.


## State building — Elevator of Sovereignty

**Purpose (yours):** per your note: governments, police stations, all state-owned things

**Extent:** cells x -120..-96, z 288..304, walk levels y79, y87, y95, y103, y111, y119 — 36 cells in the building, 0 already fitted, **36 needing a fit-out**: bay of a hall 24, passage 12

**Plan by level**

- *walk 79* — **Ground floor — police station.** Reception desk and duty office in the two bays that face the street, two holding cells with barred fronts and a bed each, an evidence store with a chiseled-brick shelf wall; the elevator bay keeps only its call plate and a sign.
- *walk 87* — **Government offices.** Ministry reception and waiting benches, a clerks' room of desks with lecterns, a records office of filing shelves; doors off the elevator lobby.
- *walk 95* — **State railway administration** (this is the transport level): stationmaster's office, timetabling room with a map wall, staff canteen benches, a lost-property store.
- *walk 103* — **Treasury and tax office.** Pay counters with brass trim, a strongroom behind iron bars, archive of ledgers on shelves, a queue hall with rope barriers.
- *walk 111* — **Justice floor.** Courtroom — judge's bench on a raised brick dais, dock, public gallery of seats — plus a notary office and a small cells' waiting room.
- *walk 119* — **Council chamber / state museum.** Assembly hall with a horseshoe of seats around a central table, state archive cabinets on the walls, and the ceiling light well.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b1.r1 @79 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | — | bay of a hall |
| b2.r1 @79 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | stone_small_bricks door 3 · open · open · open | — | passage |
| b3.r1 @79 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | — | bay of a hall |
| b1.r2 @79 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | — | bay of a hall |
| b2.r2 @79 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · stone_small_bricks door 3 · open | — | passage |
| b3.r2 @79 | -104, 296 | stone_crushed_connecting / stone_crushed_connecting | open · wall stone_small_bricks · wall stone_small_bricks · open | heavy_weighted_pressure_plate×1 | bay of a hall |
| b1.r1 @87 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | — | bay of a hall |
| b2.r1 @87 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | stone_small_bricks door 3 · open · open · open | — | passage |
| b3.r1 @87 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | — | bay of a hall |
| b1.r2 @87 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | — | bay of a hall |
| b2.r2 @87 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | — | passage |
| b3.r2 @87 | -104, 296 | stone_crushed_connecting / stone_crushed_connecting | open · wall stone_small_bricks · wall stone_small_bricks · open | heavy_weighted_pressure_plate×1 | bay of a hall |
| b1.r1 @95 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | — | bay of a hall |
| b2.r1 @95 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | — | passage |
| b3.r1 @95 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | — | bay of a hall |
| b1.r2 @95 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | — | bay of a hall |
| b2.r2 @95 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | — | passage |
| b3.r2 @95 | -104, 296 | stone_crushed_connecting / stone_crushed_connecting | open · wall stone_small_bricks · wall stone_small_bricks · open | heavy_weighted_pressure_plate×1 | bay of a hall |
| b1.r1 @103 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · wall stone_small_bricks | — | bay of a hall |
| b2.r1 @103 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | — | passage |
| b3.r1 @103 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | — | bay of a hall |
| b1.r2 @103 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | — | bay of a hall |
| b2.r2 @103 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | — | passage |
| b3.r2 @103 | -104, 296 | stone_crushed_connecting / stone_crushed_connecting | open · wall stone_small_bricks · wall stone_small_bricks · open | heavy_weighted_pressure_plate×1 | bay of a hall |
| b1.r1 @111 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · stone_small_bricks door 3 | — | bay of a hall |
| b2.r1 @111 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | — | passage |
| b3.r1 @111 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | — | bay of a hall |
| b1.r2 @111 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · stone_small_bricks door 3 · wall stone_small_bricks | — | bay of a hall |
| b2.r2 @111 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · stone_small_bricks door 3 · open | — | passage |
| b3.r2 @111 | -104, 296 | stone_crushed_connecting / stone_crushed_connecting | open · wall stone_small_bricks · wall stone_small_bricks · open | heavy_weighted_pressure_plate×1 | bay of a hall |
| b1.r1 @119 | -120, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · stone_small_bricks door 3 | — | bay of a hall |
| b2.r1 @119 | -112, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · open · open · open | — | passage |
| b3.r1 @119 | -104, 288 | stone_crushed_connecting / stone_crushed_connecting | wall stone_small_bricks · wall stone_small_bricks · open · open | — | bay of a hall |
| b1.r2 @119 | -120, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · wall stone_small_bricks | — | bay of a hall |
| b2.r2 @119 | -112, 296 | stone_crushed_connecting / stone_crushed_connecting | open · open · wall stone_small_bricks · open | — | passage |
| b3.r2 @119 | -104, 296 | stone_crushed_connecting / stone_crushed_connecting | open · wall stone_small_bricks · wall stone_small_bricks · open | heavy_weighted_pressure_plate×1 | bay of a hall |


## Tech building — white concrete

**Purpose (yours):** per your note: labs and research centres; the stone_path floor cells are a gas station

**Extent:** cells x -128..-96, z 264..280, walk levels y63, y71, y79, y87, y95, y103, y111, y119 — 30 cells in the building, 11 already fitted, **19 needing a fit-out**: passage 17, bay of a hall 2

**Plan by level**

- *walk 63* — **Prototype workshop** — workbenches, a mechanical press, crates of parts.
- *walk 71* — **Chemistry lab** — basins, tanks, a fume bench, bottle racks.
- *walk 79* — **Physics / optics lab** — benches with gauges, a coil table, glass display cases.
- *walk 87* — **Computing hall** — a row of terminals on desks, cable runs in the ceiling, a server rack wall.
- *walk 95* — **Research offices and library** — desks, bookcases, a reading table.
- *walk 103* — **Gas station** — the stone-path cells: two pump islands on a plinth, a canopy on girders with a light under it, a kiosk with a counter, a service bay with a press and an oil tank.
- *walk 111* — **Roof plant** — antenna mast, vents, water tank behind railings.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b2.r1 @63 | -120, 264 | white_concrete / white_concrete | open · open · wall gray_concrete · gray_concrete door 3 | — | bay of a hall |
| b3.r1 @63 | -112, 264 | white_concrete / white_concrete | open · open · wall gray_concrete · open | — | passage |
| b2.r1 @71 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b3.r1 @71 | -112, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b2.r1 @79 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b3.r1 @79 | -112, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b2.r1 @87 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b3.r1 @87 | -112, 264 | white_concrete / white_concrete | open · open · white_concrete door 3 · open | — | passage |
| b2.r1 @95 | -120, 264 | white_concrete / stone_path_connecting | open · open · wall white_concrete · open | — | passage |
| b3.r1 @95 | -112, 264 | white_concrete / stone_path_connecting | open · open · wall white_concrete · open | — | passage |
| b2.r1 @103 | -120, 264 | stone_path_connecting / white_concrete | open · open · wall gray_concrete · open | — | passage |
| b3.r1 @103 | -112, 264 | stone_path_connecting / white_concrete | open · open · wall gray_concrete · open | — | passage |
| b1.r2 @103 | -128, 272 | stone_path_connecting / stone_path_connecting | gray_concrete door 5 · gray_concrete door 1 · cobblestone_pillar_connecting door 3 · open | guard_rail×26, asphalt×12, asphalt_slope_flat_lower×12, asphalt_slab×9 | passage |
| b2.r2 @103 | -120, 272 | stone_path_connecting / stone_path_connecting | wall gray_concrete · gray_concrete door 2 · open · gray_concrete door 1 | guard_rail×24, asphalt_slope_flat_lower×9, asphalt×6, asphalt_slope_flat_upper×6 | bay of a hall |
| b3.r2 @103 | -112, 272 | stone_path_connecting / stone_path_connecting | wall gray_concrete · open · open · gray_concrete door 2 | guard_rail×2 | passage |
| b2.r1 @111 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b3.r1 @111 | -112, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | andesite_catwalk_railing×1 | passage |
| b2.r1 @119 | -120, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | — | passage |
| b3.r1 @119 | -112, 264 | white_concrete / white_concrete | open · open · wall white_concrete · open | andesite_catwalk_railing×1 | passage |


## Military / army building — deepslate

**Purpose (yours):** per your note: the military and army building (Elevator of Army at x-176, z336)

**Extent:** cells x -192..-152, z 328..368, walk levels y63, y71, y79, y87, y95, y103, y111, y119 — 107 cells in the building, 56 already fitted, **51 needing a fit-out**: bay of a hall 21, passage 19, room 7, hall floor 4

**Plan by level**

- *walk 63* — **Guardhouse and gate** — checkpoint desk, weapon racks, a duty bed, an alarm bell.
- *walk 71* — **Barracks** — stacked bunks along the walls, footlockers, a kit bench.
- *walk 79* — **Armoury** — weapon and armour racks behind a barred counter, anvil and grindstone, a locked store.
- *walk 87* — **Command post** — map tables, radio desks with cables, a plotting board.
- *walk 95* — **Drill hall / depot** (transport level) — an open hall with kit crates, a target range at one end, a vehicle bay.
- *walk 103* — **Motor pool and quartermaster** — parts shelves, fuel drums, sandbags.
- *walk 111* — **Brig and offices** — cells with iron doors, an interview room, an officer's office.
- *walk 119* — **Watch floor** — observation bays with a clear line along the street, a signal lamp, a lookout post.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b2.r3 @63 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | — | bay of a hall |
| b2.r4 @63 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r3 @71 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · open · deepslate_bricks door 3 · stone_brick_wall door 5 | stone_waves_connecting×11, stone_brick_slab×7, stone_brick_wall×6, snow×2 | passage |
| b2.r3 @71 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | — | bay of a hall |
| b1.r4 @71 | -192, 352 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 3 · open · deepslate_bricks door 5 · oak_trapdoor door 6 | stone_waves_connecting×11, stone_brick_slab×7, stone_brick_wall×6, snow×2 | hall floor |
| b2.r4 @71 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r5 @71 | -192, 360 | stone_path_connecting / stone_path_connecting | deepslate_bricks door 5 · deepslate_bricks door 4 · cobblestone_brick_paving door 1 · stone_brick_wall door 5 | stone_waves_connecting×13, stone_brick_slab×9, stone_brick_wall×6, oak_trapdoor×1 | passage |
| b2.r5 @71 | -184, 360 | stone_path_connecting / deepslate_bricks | open · deepslate_bricks door 1 · cobblestone_brick_paving door 1 · deepslate_bricks door 4 | stone_waves_connecting×11, stone_brick_wall×8, stone_brick_slab×8, snow×2 | bay of a hall |
| b4.r1 @79 | -168, 328 | polished_deepslate / stone_bricks | wall andesite_bars · deepslate_brick_wall door 5 · wall deepslate_bricks · wall deepslate_brick_wall | deepslate_brick_wall×9 | bay of a hall |
| b5.r1 @79 | -160, 328 | deepslate_bricks / smooth_stone | deepslate_brick_wall door 5 · deepslate_brick_wall door 6 · wall deepslate_bricks · deepslate_brick_wall door 5 | deepslate_brick_wall×7 | passage |
| b3.r2 @79 | -176, 336 | deepslate_bricks / polished_deepslate | wall deepslate_bricks · polished_deepslate door 4 · deepslate_bricks door 4 · cobbled_deepslate_pillar_connecting door 3 | polished_deepslate×22, cobbled_deepslate_pillar_connecting×21, deepslate_bricks×10, chiseled_deepslate×9 | room |
| b1.r3 @79 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · wall deepslate_bricks · open · open | — | bay of a hall |
| b2.r3 @79 | -184, 344 | deepslate_bricks / polished_deepslate | polished_deepslate door 5 · wall deepslate_bricks · polished_deepslate door 5 · wall deepslate_bricks | cobbled_deepslate_pillar_connecting×14, deepslate_brick_wall×7, deepslate_brick_stairs×5 | bay of a hall |
| b1.r4 @79 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b2.r4 @79 | -184, 352 | deepslate_bricks / polished_deepslate | polished_deepslate door 5 · wall deepslate_bricks · polished_deepslate door 5 · wall deepslate_bricks | cobbled_deepslate_pillar_connecting×14, deepslate_brick_wall×7, deepslate_brick_stairs×5 | bay of a hall |
| b1.r5 @79 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks door 2 · cobblestone_brick_paving door 1 · open | — | bay of a hall |
| b3.r5 @79 | -176, 360 | deepslate_bricks / stone_path_connecting | deepslate_bricks door 4 · polished_deepslate door 4 · cobblestone_brick_paving door 1 · deepslate_bricks door 2 | polished_deepslate×22, chiseled_deepslate×9, deepslate_brick_wall×9, industrial_iron_bars×9 | room |
| b4.r1 @87 | -168, 328 | stone_bricks / tuff_bricks | chiseled_tuff_bricks door 3 · chiseled_tuff_bricks door 3 · chiseled_tuff_bricks door 3 · chiseled_tuff_bricks door 3 | stone_brick_slab×37, smooth_stone×12 | room |
| b1.r2 @87 | -192, 336 | deepslate_tiles / deepslate_tiles | chiseled_tuff_bricks door 5 · polished_deepslate door 3 · deepslate_bricks door 1 · open | andesite_bars×14, cobbled_deepslate_pillar_connecting×14, deepslate_brick_stairs×4 | passage |
| b1.r3 @87 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · wall deepslate_bricks · open · open | — | bay of a hall |
| b1.r4 @87 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r5 @87 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks door 2 · cobblestone_brick_paving door 1 · open | — | bay of a hall |
| b3.r5 @87 | -176, 360 | stone_path_connecting / stone_path_connecting | metal_girder door 4 · metal_girder door 4 · cobblestone_brick_paving door 1 · polished_deepslate door 2 | metal_girder×14, industrial_iron_bars×9, deepslate_brick_stairs×3, chiseled_deepslate×1 | bay of a hall |
| b1.r3 @95 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · wall deepslate_bricks · open · open | — | bay of a hall |
| b1.r4 @95 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r5 @95 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks door 2 · cobblestone_brick_paving door 1 · open | — | bay of a hall |
| b3.r5 @95 | -176, 360 | stone_path_connecting / oak_slab | wall metal_girder · metal_girder door 2 · cobblestone_brick_paving door 1 · metal_girder door 2 | metal_girder×34, andesite_bars×7 | room |
| b5.r5 @95 | -160, 360 | stone_path_connecting / oak_slab | wall oak_log · oak_fence door 2 · cobblestone_brick_paving door 1 · metal_girder door 2 | oak_fence×15, metal_girder×10, oak_slab×8, andesite_bars×7 | room |
| b1.r2 @103 | -192, 336 | deepslate_tiles / deepslate_tiles | chiseled_tuff_bricks door 1 · polished_deepslate door 3 · deepslate_bricks door 1 · open | cobbled_deepslate_pillar_connecting×14, andesite_bars×13, deepslate_brick_stairs×4, chiseled_tuff_bricks×1 | room |
| b1.r3 @103 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · wall deepslate_bricks · open · open | — | bay of a hall |
| b1.r4 @103 | -192, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r5 @103 | -192, 360 | stone_path_connecting / stone_path_connecting | open · deepslate_bricks door 2 · cobblestone_brick_paving door 1 · open | — | bay of a hall |
| b1.r2 @111 | -192, 336 | deepslate_tiles / deepslate_tiles | andesite_bars door 5 · polished_deepslate door 3 · deepslate_bricks door 1 · open | andesite_bars×14, cobbled_deepslate_pillar_connecting×14, deepslate_brick_stairs×4 | passage |
| b4.r2 @111 | -168, 336 | stone_path_connecting / stone_path_connecting | andesite_bars door 3 · oak_stairs door 3 · oak_stairs door 3 · andesite_bars door 3 | stone_brick_wall×28, andesite_bars×8, oak_log×7, cobblestone_wall×2 | hall floor |
| b5.r2 @111 | -160, 336 | stone_path_connecting / stone_path_connecting | open · oak_stairs door 3 · wall oak_planks · oak_stairs door 3 | dark_oak_fence×16, stone_brick_wall×14, andesite_bars×12, dark_oak_slab×8 | passage |
| b1.r3 @111 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · open · open · open | — | passage |
| b2.r3 @111 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | — | bay of a hall |
| b5.r3 @111 | -160, 344 | stripped_oak_log / stripped_oak_log | wall oak_planks · open · wall oak_planks · wall oak_planks | sconce_wall×3 | room |
| b1.r4 @111 | -192, 352 | deepslate_bricks / deepslate_bricks | open · open · open · open | — | hall floor |
| b2.r4 @111 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r5 @111 | -192, 360 | stone_path_connecting / stone_path_connecting | open · open · cobblestone_brick_paving door 1 · open | — | passage |
| b3.r5 @111 | -176, 360 | stone_path_connecting / stone_path_connecting | polished_deepslate door 5 · andesite_bars door 4 · cobblestone_brick_paving door 1 · deepslate_bricks door 2 | cobbled_deepslate_pillar_connecting×7, andesite_bars×7, deepslate_brick_stairs×6 | bay of a hall |
| b5.r5 @111 | -160, 360 | stone_path_connecting / stone_path_connecting | wall oak_planks · oak_stairs door 2 · cobblestone_brick_paving door 1 · oak_stairs door 2 | tall_lavender×42, dark_oak_fence×16, dark_oak_slab×8, andesite_bars×7 | bay of a hall |
| b1.r2 @119 | -192, 336 | deepslate_tiles / stone_squares_connecting | andesite_bars door 5 · polished_deepslate door 3 · deepslate_bricks door 1 · open | andesite_bars×14, cobbled_deepslate_pillar_connecting×14, deepslate_brick_stairs×4 | passage |
| b1.r3 @119 | -192, 344 | deepslate_bricks / deepslate_bricks | deepslate_bricks door 1 · open · open · open | — | passage |
| b2.r3 @119 | -184, 344 | deepslate_bricks / deepslate_bricks | wall deepslate_bricks · wall deepslate_bricks · open · open | — | bay of a hall |
| b1.r4 @119 | -192, 352 | deepslate_bricks / deepslate_bricks | open · open · open · open | — | hall floor |
| b2.r4 @119 | -184, 352 | deepslate_bricks / deepslate_bricks | open · wall deepslate_bricks · open · open | — | passage |
| b1.r5 @119 | -192, 360 | stone_path_connecting / stone_path_connecting | open · open · cobblestone_brick_paving door 1 · open | — | passage |
| b3.r5 @119 | -176, 360 | stone_path_connecting / stone_path_connecting | polished_deepslate door 5 · andesite_bars door 4 · cobblestone_brick_paving door 1 · deepslate_bricks door 2 | cobbled_deepslate_pillar_connecting×7, andesite_bars×7, deepslate_brick_stairs×6 | bay of a hall |
| b5.r5 @119 | -160, 360 | stone_path_connecting / stone_path_connecting | wall oak_planks · oak_stairs door 2 · cobblestone_brick_paving door 1 · oak_stairs door 2 | tall_lavender×42, dark_oak_fence×16, dark_oak_slab×8, andesite_bars×7 | bay of a hall |


## Prismarine Station and its annex

**Purpose (yours):** the station: concourse, waiting rooms, offices, platform level

**Extent:** cells x -152..-120, z 312..360, walk levels y63, y71, y79, y87, y95, y103, y111, y119 — 94 cells in the building, 35 already fitted, **59 needing a fit-out**: passage 18, bay of a hall 14, room 13, hall floor 7, rail 5, stair 2

**Plan by level**

- *walk 79* — **Booking hall** — ticket counter with brass trim, benches around the pool court, timetable boards, a parcels counter.
- *walk 87* — **Concourse gallery** — the glass hall: benches, planters, a news kiosk, refreshment counter, station offices behind glass.
- *walk 95* — **Platform level** — waiting rooms on the platforms, a staff room, a lost-luggage office, seats and lamps along the platform edge.
- *walk 103* — **Upper concourse / footbridge** — stairs railings, signage, a barrow store.
- *walk 111* — **Service level** — baggage handling, a parcels store, staff lockers.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b3.r2 @71 | -136, 320 | prismarine_bricks / prismarine | dark_prismarine door 1 · wall andesite_bars · dark_prismarine door 3 · open | andesite_bars×7 | bay of a hall |
| b3.r3 @71 | -136, 328 | prismarine_bricks / prismarine | dark_prismarine door 3 · wall dark_prismarine · dark_prismarine door 3 · open | andesite_bars×7 | bay of a hall |
| b2.r1 @79 | -144, 312 | prismarine / prismarine | wall prismarine_bricks · prismarine_bricks door 1 · prismarine_bricks door 1 · wall prismarine_bricks | — | room |
| b3.r1 @79 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · wall prismarine_bricks · wall prismarine_bricks · prismarine_bricks door 1 | prismarine_bricks×7 | room |
| b4.r1 @79 | -128, 312 | stone_bricks / stone_bricks | wall polished_granite · open · wall polished_granite · wall prismarine_bricks | — | room |
| b2.r2 @79 | -144, 320 | prismarine / prismarine | prismarine_bricks door 1 · wall prismarine_bricks · prismarine_bricks door 1 · wall prismarine_bricks | prismarine_bricks×14 | room |
| b1.r3 @79 | -152, 328 | deepslate_bricks / smooth_stone | sandstone door 5 · wall prismarine_bricks · wall deepslate_bricks · deepslate_brick_wall door 6 | prismarine_bricks×14, sandstone_wall×12, deepslate_brick_wall×7, prismarine_wall×3 | bay of a hall |
| b2.r3 @79 | -144, 328 | prismarine / stone_bricks | prismarine_bricks door 1 · prismarine_bricks door 1 · wall prismarine_bricks · wall prismarine_bricks | — | room |
| b3.r3 @79 | -136, 328 | prismarine / stone_bricks | wall prismarine_bricks · wall prismarine_bricks · wall prismarine_bricks · prismarine_bricks door 1 | prismarine_bricks×7 | room |
| b1.r4 @79 | -152, 336 | deepslate_bricks / polished_deepslate | wall deepslate_bricks · wall deepslate_bricks · deepslate_bricks door 4 · polished_deepslate door 4 | polished_deepslate×22, chiseled_deepslate×9, deepslate_brick_wall×9, industrial_iron_bars×9 | room |
| b2.r4 @79 | -144, 336 | dark_prismarine / smooth_stone | wall prismarine_bricks · dark_prismarine door 3 · wall ornate_iron_window_pane · wall deepslate_bricks | prismarine_bricks×14, sandstone_wall×12, deepslate_brick_wall×7, prismarine_wall×3 | room |
| b2.r1 @87 | -144, 312 | prismarine / prismarine | wall prismarine_bricks · open · open · wall prismarine_bricks | — | bay of a hall |
| b3.r1 @87 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · dark_prismarine door 3 · wall prismarine_bricks · open | — | room |
| b4.r1 @87 | -128, 312 | stone_bricks / smooth_stone | wall dark_prismarine · open · dark_prismarine door 3 · dark_prismarine door 3 | sandstone_wall×7 | bay of a hall |
| b2.r2 @87 | -144, 320 | prismarine / prismarine | open · wall prismarine_bricks · prismarine_bricks door 3 · wall prismarine_bricks | sandstone_wall×1 | room |
| b3.r2 @87 | -136, 320 | prismarine_brick_stairs / prismarine | wall prismarine_bricks · dark_prismarine door 5 · wall dark_prismarine · wall prismarine_bricks | sandstone_wall×19 | room |
| b4.r2 @87 | -128, 320 | smooth_stone / smooth_stone | dark_prismarine door 3 · open · dark_prismarine door 3 · dark_prismarine door 5 | andesite_bars×14, sandstone_wall×7 | hall floor |
| b2.r3 @87 | -144, 328 | stone_bricks / prismarine | prismarine_bricks door 3 · dark_prismarine door 6 · smooth_stone door 3 · stone_bricks door 3 | — | room |
| b3.r3 @87 | -136, 328 | stone_bricks / prismarine | wall dark_prismarine · dark_prismarine door 6 · ? door 3 · dark_prismarine door 6 | — | bay of a hall |
| b4.r3 @87 | -128, 328 | stone_bricks / smooth_stone | dark_prismarine door 3 · smooth_stone door 6 · wall smooth_stone · dark_prismarine door 6 | — | passage |
| b2.r1 @95 | -144, 312 | prismarine / prismarine | wall prismarine_bricks · dark_prismarine door 4 · open · wall prismarine_bricks | — | bay of a hall |
| b3.r1 @95 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · wall prismarine_bricks · open · dark_prismarine door 4 | — | bay of a hall |
| b4.r1 @95 | -128, 312 | smooth_stone / stone_path_connecting | sandstone_wall door 3 · stone_brick_wall door 4 · sandstone_wall door 2 · wall prismarine_bricks | sandstone_slab×7, stone_brick_wall×6, track×4, fake_track×3 | rail |
| b2.r2 @95 | -144, 320 | prismarine / prismarine | open · open · open · wall prismarine_bricks | — | passage |
| b3.r2 @95 | -136, 320 | prismarine / prismarine | open · wall prismarine_bricks · open · open | — | passage |
| b4.r2 @95 | -128, 320 | smooth_stone / stone_path_connecting | sandstone_wall door 2 · open · sandstone_wall door 2 · wall prismarine_bricks | sandstone_slab×7, track×7, stone_brick_wall×7 | rail |
| b2.r3 @95 | -144, 328 | prismarine / prismarine | open · open · open · wall prismarine_bricks | — | passage |
| b3.r3 @95 | -136, 328 | prismarine / prismarine | open · wall prismarine_bricks · prismarine_bricks door 3 · open | — | bay of a hall |
| b4.r3 @95 | -128, 328 | smooth_stone / stone_path_connecting | sandstone_wall door 2 · open · sandstone_wall door 2 · wall prismarine_bricks | sandstone_slab×7, track×7, stone_brick_wall×7 | rail |
| b2.r4 @95 | -144, 336 | stone_path_connecting / dark_prismarine | open · sandstone_wall door 5 · oak_fence door 3 · sandstone_wall door 1 | ornate_iron_window_pane×70, andesite_bars×16, stone_brick_wall×14, sandstone_slab×7 | passage |
| b4.r4 @95 | -128, 336 | smooth_stone / stone_path_connecting | sandstone_wall door 2 · stone_brick_wall door 4 · stone_brick_wall door 2 · wall dark_oak_window | dark_oak_fence×14, stone_brick_wall×8, track×4, fake_track×3 | rail |
| b2.r5 @95 | -144, 344 | stone_path_connecting / prismarine_bricks | oak_fence door 3 · smooth_stone door 3 · oak_fence door 3 · wall oak_log | oak_fence×15, andesite_bars×13, oak_slab×8, oak_stairs×6 | passage |
| b3.r5 @95 | -136, 344 | stone_path_connecting / stone_path_connecting | open · smooth_stone door 3 · open · smooth_stone door 3 | andesite_bars×14 | hall floor |
| b4.r5 @95 | -128, 344 | smooth_stone / stone_path_connecting | stone_brick_wall door 2 · fake_track door 2 · open · smooth_stone door 3 | andesite_bars×10, stone_brick_wall×5, fake_track×2 | rail |
| b2.r6 @95 | -144, 352 | stone_path_connecting / prismarine_bricks | oak_fence door 3 · open · oak_fence door 3 · wall oak_log | oak_fence×15, andesite_bars×14, oak_slab×8, oak_stairs×6 | passage |
| b2.r1 @103 | -144, 312 | prismarine / prismarine | dark_prismarine door 5 · open · open · wall prismarine_bricks | — | passage |
| b3.r1 @103 | -136, 312 | prismarine / prismarine | wall prismarine_bricks · wall prismarine_bricks · open · open | — | bay of a hall |
| b4.r1 @103 | -128, 312 | stone_path_connecting / sandstone_slab | sandstone_wall door 4 · open · sandstone_wall door 4 · wall prismarine_bricks | sandstone_slab×7, guard_rail×7 | passage |
| b2.r2 @103 | -144, 320 | prismarine / prismarine | open · open · open · wall prismarine_bricks | — | passage |
| b3.r2 @103 | -136, 320 | prismarine / prismarine | open · wall prismarine_bricks · open · open | — | passage |
| b4.r2 @103 | -128, 320 | stone_path_connecting / dark_prismarine | sandstone_wall door 4 · open · sandstone_wall door 4 · wall prismarine_bricks | sandstone_slab×55, guard_rail×7 | passage |
| b2.r3 @103 | -144, 328 | prismarine / prismarine | open · open · prismarine_bricks door 5 · wall prismarine_bricks | — | passage |
| b3.r3 @103 | -136, 328 | prismarine / prismarine | open · wall prismarine_bricks · prismarine_bricks door 3 · open | — | bay of a hall |
| b4.r3 @103 | -128, 328 | stone_path_connecting / dark_prismarine | sandstone_wall door 4 · open · sandstone_wall door 4 · wall prismarine_bricks | sandstone_slab×55, guard_rail×7 | passage |
| b4.r4 @103 | -128, 336 | stone_path_connecting / cut_sandstone | sandstone_wall door 4 · open · wall stone_brick_wall · wall dark_oak_window | dark_oak_fence×14, cobblestone_pillar_connecting×14, stone_brick_stairs×6, guard_rail×6 | passage |
| b3.r5 @103 | -136, 344 | stone_path_connecting / sandstone_slab | wall stone_brick_wall · wall stone_brick_wall · sandstone_stairs door 5 · open | snow×2 | hall floor |
| b4.r5 @103 | -128, 344 | stone_path_connecting / sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone_stairs door 3 · wall stone_brick_wall | snow×4 | hall floor |
| b3.r6 @103 | -136, 352 | stone_path_connecting / glass | sandstone_stairs door 5 · sandstone_stairs door 5 · sandstone_wall door 3 · open | snow×4 | hall floor |
| b4.r6 @103 | -128, 352 | stone_path_connecting / sandstone | sandstone_stairs door 3 · sandstone_stairs door 5 · sandstone_wall door 3 · sandstone_stairs door 5 | snow×8 | hall floor |
| b1.r4 @111 | -152, 336 | stone_path_connecting / stone_path_connecting | dark_prismarine door 6 · oak_stairs door 3 · wall oak_planks · oak_stairs door 3 | dark_oak_fence×16, stone_brick_wall×14, andesite_bars×12, dark_oak_slab×8 | passage |
| b2.r4 @111 | -144, 336 | stone_path_connecting / stone_path_connecting | prismarine_bricks door 3 · dark_prismarine door 6 · oak_stairs door 3 · oak_stairs door 3 | stone_brick_wall×21, andesite_bars×10, oak_log×7, cobblestone_wall×7 | hall floor |
| b1.r5 @111 | -152, 344 | stripped_oak_log / stripped_oak_log | wall oak_planks · wall oak_planks · open · open | sconce_wall×2 | bay of a hall |
| b2.r5 @111 | -144, 344 | stone_path_connecting / stone_path_connecting | oak_stairs door 3 · sandstone_wall door 5 · oak_stairs door 3 · wall oak_planks | dark_oak_fence×16, dark_oak_slab×8, andesite_bars×8, dark_oak_stairs×6 | passage |
| b4.r5 @111 | -128, 344 | sandstone / sandstone | wall sandstone · wall sandstone · sandstone_wall door 5 · sandstone door 3 | — | room |
| b1.r6 @111 | -152, 352 | stripped_oak_log / stripped_oak_log | open · wall oak_planks · wall oak_planks · wall oak_log | oak_stairs×28, oak_fence×18, oak_planks×8, oak_trapdoor×7 | stair |
| b2.r6 @111 | -144, 352 | stone_path_connecting / stone_path_connecting | oak_stairs door 3 · sandstone_stairs door 4 · oak_stairs door 3 · wall oak_planks | dark_oak_fence×16, andesite_bars×14, sandstone_stairs×13, sandstone_wall×11 | stair |
| b4.r6 @111 | -128, 352 | sandstone / sandstone | sandstone_wall door 5 · wall sandstone · sandstone_wall door 5 · wall sandstone | — | bay of a hall |
| b1.r4 @119 | -152, 336 | stone_path_connecting / stone_squares_connecting | wall ? · oak_stairs door 3 · wall oak_planks · oak_stairs door 3 | dark_oak_fence×16, stone_brick_wall×14, andesite_bars×12, dark_oak_slab×8 | bay of a hall |
| b2.r4 @119 | -144, 336 | stone_path_connecting / stone_squares_connecting | oak_fence door 3 · andesite_bars door 3 · oak_stairs door 3 · oak_stairs door 3 | stone_brick_wall×14, andesite_bars×9, oak_log×7 | passage |


## Garden block — granite and diorite piers

**Purpose (yours):** the garden district's indoor rooms

**Extent:** cells x -128..-96, z 312..360, walk levels y63, y71, y79, y87, y95, y103, y111, y119 — 118 cells in the building, 30 already fitted, **88 needing a fit-out**: hall floor 25, bay of a hall 17, passage 13, rail 12, stair 11, room 10

**Plan by level**

- *walk 63* — **Ground floor — garden pavilions**: gates onto the lawns, a gardener's room, a pond deck with lily beds, a bench room.
- *walk 71* — **Orangerie and plant rooms** — raised beds, pots, water taps, a potting bench.
- *walk 79* — **Tea room and garden store** — tables and seats with a view over the berry patch, seed store, tool shed; the cell at the lava window becomes a forge for the garden's ironwork.
- *walk 87* — **Upper garden rooms** — a small library/reading room, a workshop for the gardeners, storage.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b3.r1 @63 | -112, 312 | stone_bricks / stone_bricks | wall polished_granite · open · polished_granite door 1 · polished_granite door 3 | stone_brick_wall×2 | bay of a hall |
| b4.r1 @63 | -104, 312 | stone_bricks / stone_bricks | wall polished_granite · wall polished_granite · open · open | — | bay of a hall |
| b3.r2 @63 | -112, 320 | stone_bricks / stone_bricks | polished_granite door 1 · open · open · wall polished_granite | stone_brick_stairs×39, stone_brick_wall×22 | stair |
| b4.r2 @63 | -104, 320 | stone_bricks / stone_bricks | open · wall polished_granite · open · open | — | passage |
| b3.r3 @63 | -112, 328 | stone_bricks / stone_bricks | open · open · wall polished_granite · wall polished_granite | — | bay of a hall |
| b4.r3 @63 | -104, 328 | stone_bricks / stone_bricks | open · wall polished_granite · wall polished_granite · open | — | bay of a hall |
| b3.r1 @71 | -112, 312 | stone_bricks / stone_bricks | wall polished_granite · open · polished_granite door 1 · polished_granite door 3 | stone_brick_wall×2 | bay of a hall |
| b4.r1 @71 | -104, 312 | stone_bricks / stone_bricks | wall polished_granite · wall polished_granite · open · open | — | bay of a hall |
| b3.r2 @71 | -112, 320 | stone_bricks / stone_bricks | polished_granite door 1 · open · open · wall polished_granite | stone_brick_stairs×39, stone_brick_wall×36 | stair |
| b4.r2 @71 | -104, 320 | stone_bricks / stone_bricks | open · wall polished_granite · open · open | — | passage |
| b3.r3 @71 | -112, 328 | stone_bricks / stone_bricks | open · open · wall polished_granite · wall polished_granite | — | bay of a hall |
| b4.r3 @71 | -104, 328 | stone_bricks / stone_bricks | open · polished_granite door 3 · polished_granite door 3 · open | — | bay of a hall |
| b1.r1 @79 | -128, 312 | stone_bricks / stone_bricks | wall polished_granite · open · wall polished_granite · wall prismarine_bricks | — | room |
| b2.r1 @79 | -120, 312 | stone_bricks / stone_bricks | wall polished_granite · polished_granite door 3 · wall polished_granite · open | — | room |
| b3.r1 @79 | -112, 312 | stone_bricks / smooth_stone | smooth_stone door 3 · polished_granite door 3 · smooth_stone door 5 · polished_granite door 3 | — | room |
| b4.r1 @79 | -104, 312 | stone_bricks / stone_bricks | wall polished_granite · wall polished_granite · wall polished_granite · polished_granite door 3 | — | room |
| b3.r2 @79 | -112, 320 | stone_bricks / smooth_stone | smooth_stone door 5 · smooth_stone door 5 · polished_granite door 3 · smooth_stone door 4 | stone_brick_wall×2 | passage |
| b2.r3 @79 | -120, 328 | framed_glass / stone_bricks | smooth_stone door 6 · polished_granite door 3 · wall polished_diorite · smooth_stone door 3 | stone_brick_stairs×39, stone_brick_wall×22 | stair |
| b3.r3 @79 | -112, 328 | stone_bricks / stone_bricks | polished_granite door 3 · polished_granite door 3 · polished_granite door 3 · polished_granite door 3 | — | room |
| b2.r4 @79 | -120, 336 | stone_bricks / stone_bricks | wall polished_diorite · open · wall polished_diorite · wall polished_diorite | stone_brick_wall×2 | room |
| b3.r4 @79 | -112, 336 | stone_bricks / stone_bricks | polished_granite door 3 · open · open · open | — | passage |
| b4.r4 @79 | -104, 336 | stone_bricks / stone_bricks | wall polished_diorite · wall polished_diorite · open · open | — | bay of a hall |
| b3.r5 @79 | -112, 344 | stone_bricks / stone_bricks | open · open · open · wall polished_diorite | — | passage |
| b4.r5 @79 | -104, 344 | stone_bricks / stone_bricks | open · wall polished_diorite · wall polished_diorite · open | — | bay of a hall |
| b3.r6 @79 | -112, 352 | stone_bricks / stone_bricks | open · wall polished_diorite · polished_diorite door 3 · wall polished_diorite | — | room |
| b4.r6 @79 | -104, 352 | smooth_stone / smooth_stone | wall polished_diorite · stone_brick_wall door 3 · smooth_stone door 5 · wall polished_diorite | — | room |
| b1.r1 @87 | -128, 312 | stone_bricks / smooth_stone | wall dark_prismarine · open · dark_prismarine door 3 · dark_prismarine door 3 | sandstone_wall×7 | bay of a hall |
| b2.r1 @87 | -120, 312 | stone_bricks / smooth_stone | wall andesite_bars · andesite_bars door 3 · wall andesite_bars · open | — | hall floor |
| b4.r1 @87 | -104, 312 | stone_bricks / smooth_stone | wall andesite_bars · andesite_bars door 3 · andesite_bars door 3 · andesite_bars door 3 | — | hall floor |
| b1.r2 @87 | -128, 320 | smooth_stone / smooth_stone | dark_prismarine door 3 · open · dark_prismarine door 3 · dark_prismarine door 5 | andesite_bars×14, sandstone_wall×7 | hall floor |
| b1.r3 @87 | -128, 328 | stone_bricks / smooth_stone | dark_prismarine door 3 · smooth_stone door 6 · wall smooth_stone · dark_prismarine door 6 | — | passage |
| b2.r3 @87 | -120, 328 | stone_bricks / smooth_stone | wall stone_brick_stairs · smooth_stone door 6 · wall polished_diorite · smooth_stone door 6 | stone_brick_wall×2 | bay of a hall |
| b3.r3 @87 | -112, 328 | stone_bricks / smooth_stone | andesite_bars door 3 · wall smooth_stone · polished_diorite door 3 · smooth_stone door 6 | — | bay of a hall |
| b2.r4 @87 | -120, 336 | stone_bricks / smooth_stone | wall polished_diorite · open · wall polished_diorite · wall polished_diorite | — | room |
| b3.r4 @87 | -112, 336 | stone_bricks / smooth_stone | polished_diorite door 3 · open · open · open | — | passage |
| b4.r4 @87 | -104, 336 | stone_bricks / smooth_stone | wall polished_diorite · wall polished_diorite · open · open | — | bay of a hall |
| b3.r5 @87 | -112, 344 | stone_bricks / smooth_stone | open · open · polished_diorite door 3 · wall polished_diorite | — | bay of a hall |
| b4.r5 @87 | -104, 344 | stone_bricks / smooth_stone | open · wall polished_diorite · wall polished_diorite · open | — | bay of a hall |
| b1.r1 @95 | -128, 312 | smooth_stone / stone_path_connecting | sandstone_wall door 3 · stone_brick_wall door 4 · sandstone_wall door 2 · wall prismarine_bricks | sandstone_slab×7, stone_brick_wall×6, track×4, fake_track×3 | rail |
| b2.r1 @95 | -120, 312 | smooth_stone / stone_path_connecting | open · smooth_stone door 3 · stone_brick_stairs door 1 · stone_brick_wall door 4 | stone_brick_stairs×44, stone_brick_wall×32, andesite_catwalk_stairs×6, smooth_stone×3 | stair |
| b3.r1 @95 | -112, 312 | smooth_stone / stone_path_connecting | fake_track door 4 · smooth_stone door 3 · stone_brick_stairs door 1 · smooth_stone door 3 | andesite_catwalk_stairs×12, stone_brick_stairs×10, smooth_stone×6, track×4 | stair |
| b4.r1 @95 | -104, 312 | smooth_stone / stone_path_connecting | fake_track door 4 · smooth_stone door 3 · stone_brick_stairs door 1 · smooth_stone door 3 | andesite_catwalk_stairs×12, stone_brick_stairs×10, smooth_stone×6, track×4 | stair |
| b1.r2 @95 | -128, 320 | smooth_stone / stone_path_connecting | sandstone_wall door 2 · open · sandstone_wall door 2 · wall prismarine_bricks | sandstone_slab×7, track×7, stone_brick_wall×7 | rail |
| b2.r2 @95 | -120, 320 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · wall smooth_stone · stone_brick_stairs door 5 · open | stone_brick_wall×8, stone_brick_stairs×7, smooth_stone×7 | passage |
| b3.r2 @95 | -112, 320 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · wall smooth_stone · stone_brick_stairs door 1 · wall smooth_stone | smooth_stone×14, stone_brick_stairs×14, track×7 | rail |
| b4.r2 @95 | -104, 320 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · wall smooth_stone · stone_brick_stairs door 1 · wall smooth_stone | smooth_stone×14, stone_brick_stairs×14, track×7 | rail |
| b1.r3 @95 | -128, 328 | smooth_stone / stone_path_connecting | sandstone_wall door 2 · open · sandstone_wall door 2 · wall prismarine_bricks | sandstone_slab×7, track×7, stone_brick_wall×7 | rail |
| b2.r3 @95 | -120, 328 | smooth_stone / stone_path_connecting | stone_brick_stairs door 5 · wall smooth_stone · stone_brick_stairs door 5 · open | stone_brick_stairs×7, stone_brick_wall×7, smooth_stone×7 | hall floor |
| b3.r3 @95 | -112, 328 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · wall smooth_stone · stone_brick_stairs door 1 · wall smooth_stone | smooth_stone×14, stone_brick_stairs×14, track×7 | rail |
| b4.r3 @95 | -104, 328 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · wall smooth_stone · stone_brick_stairs door 1 · wall smooth_stone | smooth_stone×14, stone_brick_stairs×14, track×7 | rail |
| b1.r4 @95 | -128, 336 | smooth_stone / stone_path_connecting | sandstone_wall door 2 · stone_brick_wall door 4 · stone_brick_wall door 2 · wall dark_oak_window | dark_oak_fence×14, stone_brick_wall×8, track×4, fake_track×3 | rail |
| b2.r4 @95 | -120, 336 | smooth_stone / stone_path_connecting | stone_brick_stairs door 5 · smooth_stone door 3 · open · stone_brick_wall door 4 | stone_brick_wall×11, stone_brick_stairs×5, smooth_stone×3 | hall floor |
| b3.r4 @95 | -112, 336 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · smooth_stone door 3 · fake_track door 4 · smooth_stone door 3 | stone_brick_stairs×10, smooth_stone×6, track×4, fake_track×3 | rail |
| b4.r4 @95 | -104, 336 | smooth_stone / stone_path_connecting | stone_brick_stairs door 1 · smooth_stone door 3 · fake_track door 4 · smooth_stone door 3 | stone_brick_stairs×10, smooth_stone×6, track×4, fake_track×3 | rail |
| b1.r5 @95 | -128, 344 | smooth_stone / stone_path_connecting | stone_brick_wall door 2 · fake_track door 2 · open · smooth_stone door 3 | andesite_bars×10, stone_brick_wall×5, fake_track×2 | rail |
| b2.r5 @95 | -120, 344 | smooth_stone / stone_path_connecting | open · fake_track door 2 · open · fake_track door 2 | stone_brick_wall×7, fake_track×4, track×4 | rail |
| b1.r1 @103 | -128, 312 | stone_path_connecting / sandstone_slab | sandstone_wall door 4 · open · sandstone_wall door 4 · wall prismarine_bricks | sandstone_slab×7, guard_rail×7 | passage |
| b2.r1 @103 | -120, 312 | stone_path_connecting / sandstone | stone_brick_wall door 1 · andesite_catwalk_railing door 1 · sandstone_stairs door 6 · open | andesite_catwalk_railing×5, stone_brick_wall×2 | hall floor |
| b3.r1 @103 | -112, 312 | stone_path_connecting / sandstone | open · andesite_catwalk_railing door 2 · andesite_catwalk_railing door 5 · andesite_catwalk_railing door 1 | andesite_catwalk_railing×13 | hall floor |
| b4.r1 @103 | -104, 312 | stone_path_connecting / sandstone | sandstone_stairs door 4 · wall andesite_catwalk_railing · sandstone_stairs door 3 · andesite_catwalk_railing door 2 | andesite_catwalk_railing×7, guard_rail×7 | hall floor |
| b1.r2 @103 | -128, 320 | stone_path_connecting / dark_prismarine | sandstone_wall door 4 · open · sandstone_wall door 4 · wall prismarine_bricks | sandstone_slab×55, guard_rail×7 | passage |
| b2.r2 @103 | -120, 320 | stone_path_connecting / sandstone | sandstone_stairs door 6 · open · open · open | — | hall floor |
| b3.r2 @103 | -112, 320 | stone_path_connecting / sandstone | andesite_catwalk_railing door 5 · open · open · open | — | hall floor |
| b4.r2 @103 | -104, 320 | stone_path_connecting / sandstone | sandstone_stairs door 3 · wall andesite_catwalk_railing · sandstone_stairs door 4 · open | guard_rail×7 | hall floor |
| b1.r3 @103 | -128, 328 | stone_path_connecting / dark_prismarine | sandstone_wall door 4 · open · sandstone_wall door 4 · wall prismarine_bricks | sandstone_slab×55, guard_rail×7 | passage |
| b2.r3 @103 | -120, 328 | stone_path_connecting / sandstone | open · open · open · open | — | hall floor |
| b3.r3 @103 | -112, 328 | stone_path_connecting / sandstone | open · open · open · open | — | hall floor |
| b4.r3 @103 | -104, 328 | stone_path_connecting / sandstone | sandstone_stairs door 4 · wall andesite_catwalk_railing · sandstone_stairs door 4 · open | guard_rail×7 | hall floor |
| b1.r4 @103 | -128, 336 | stone_path_connecting / cut_sandstone | sandstone_wall door 4 · open · wall stone_brick_wall · wall dark_oak_window | dark_oak_fence×14, cobblestone_pillar_connecting×14, stone_brick_stairs×6, guard_rail×6 | passage |
| b2.r4 @103 | -120, 336 | stone_path_connecting / sandstone | open · open · wall stone_brick_wall · open | — | hall floor |
| b3.r4 @103 | -112, 336 | stone_path_connecting / sandstone | open · open · wall stone_brick_wall · open | — | hall floor |
| b4.r4 @103 | -104, 336 | stone_path_connecting / sandstone | sandstone_stairs door 4 · wall andesite_catwalk_railing · stone_brick_wall door 1 · open | guard_rail×7 | hall floor |
| b1.r5 @103 | -128, 344 | stone_path_connecting / sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone_stairs door 3 · wall stone_brick_wall | snow×4 | hall floor |
| b2.r5 @103 | -120, 344 | stone_path_connecting / smooth_sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b3.r5 @103 | -112, 344 | stone_path_connecting / smooth_sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b4.r5 @103 | -104, 344 | stone_path_connecting / smooth_sandstone | stone_brick_wall door 1 · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b1.r6 @103 | -128, 352 | stone_path_connecting / sandstone | sandstone_stairs door 3 · sandstone_stairs door 5 · sandstone_wall door 3 · sandstone_stairs door 5 | snow×8 | hall floor |
| b2.r6 @103 | -120, 352 | stone_path_connecting / smooth_sandstone | sandstone door 3 · sandstone door 5 · sandstone_wall door 3 · sandstone_stairs door 5 | sandstone×49, snow×8 | hall floor |
| b3.r6 @103 | -112, 352 | stone_path_connecting / smooth_sandstone | sandstone door 3 · sandstone door 5 · sandstone_wall door 3 · sandstone door 5 | sandstone×49, snow×8 | hall floor |
| b4.r6 @103 | -104, 352 | stone_path_connecting / smooth_sandstone | sandstone door 3 · open · sandstone_wall door 3 · sandstone door 5 | sandstone×49, snow×6 | hall floor |
| b2.r1 @111 | -120, 312 | sandstone / sandstone | wall sandstone · sandstone_wall door 5 · wall sandstone · sandstone door 3 | sandstone_stairs×29 | stair |
| b3.r1 @111 | -112, 312 | sandstone / sandstone | sandstone door 3 · sandstone_wall door 5 · sandstone_wall door 5 · sandstone_wall door 5 | sandstone_stairs×13 | passage |
| b4.r1 @111 | -104, 312 | sandstone / sandstone | wall sandstone · wall sandstone · wall sandstone · sandstone_wall door 5 | sandstone_stairs×30, cut_sandstone×6 | stair |
| b3.r2 @111 | -112, 320 | sandstone / sandstone | sandstone_wall door 5 · sandstone door 3 · sandstone_wall door 5 · sandstone door 3 | sandstone_stairs×24, sandstone_wall×2 | stair |
| b3.r3 @111 | -112, 328 | sandstone / sandstone | sandstone_wall door 5 · sandstone door 3 · sandstone_wall door 5 · sandstone_wall door 5 | sandstone_stairs×16, sandstone_wall×1 | stair |
| b3.r4 @111 | -112, 336 | sandstone / sandstone | sandstone_wall door 5 · sandstone door 3 · wall sandstone · sandstone door 3 | sandstone_stairs×27, sandstone_wall×2 | stair |
| b1.r5 @111 | -128, 344 | sandstone / sandstone | wall sandstone · wall sandstone · sandstone_wall door 5 · sandstone door 3 | — | room |
| b1.r6 @111 | -128, 352 | sandstone / sandstone | sandstone_wall door 5 · wall sandstone · sandstone_wall door 5 · wall sandstone | — | bay of a hall |


## Spruce-and-deepslate warehouse

**Purpose (yours):** workshop / warehouse

**Extent:** cells x -192..-160, z 288..312, walk levels y63, y71, y79, y87, y95, y103, y111, y119 — 75 cells in the building, 33 already fitted, **42 needing a fit-out**: bay of a hall 18, room 9, passage 7, hall floor 5, rail 2, stair 1

**Plan by level**

- *walk 63* — **Loading floor** — crates and barrels on a paved deck, a hoist over the door, a weighing scale.
- *walk 71* — **Log store and workshop** — the spruce-log pile, a saw bench, plank stacks, workbenches.
- *walk 79* — **Warehouse offices** — foreman's office, a records corner, staff lockers.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b2.r1 @63 | -184, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · open · deepslate_bricks door 3 · open | — | bay of a hall |
| b3.r1 @63 | -176, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · deepslate_bricks door 3 · open · open | — | bay of a hall |
| b3.r2 @63 | -176, 296 | spruce_planks / spruce_planks | open · deepslate_bricks door 3 · open · deepslate_bricks door 3 | — | bay of a hall |
| b2.r3 @63 | -184, 304 | spruce_planks / spruce_planks | deepslate_bricks door 3 · open · deepslate_bricks door 3 · open | — | bay of a hall |
| b3.r3 @63 | -176, 304 | spruce_planks / spruce_planks | open · deepslate_bricks door 3 · deepslate_bricks door 3 · open | — | bay of a hall |
| b1.r1 @71 | -192, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 | — | room |
| b3.r1 @71 | -176, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 | — | room |
| b2.r2 @71 | -184, 296 | polished_deepslate / polished_deepslate | wall spruce_log · wall spruce_log · wall spruce_log · wall spruce_log | spruce_log×28 | room |
| b1.r3 @71 | -192, 304 | spruce_planks / spruce_planks | deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 | sheet_metal_block×7 | room |
| b3.r3 @71 | -176, 304 | spruce_planks / spruce_planks | deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 · deepslate_bricks door 3 | — | room |
| b1.r1 @79 | -192, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · open · open · deepslate_bricks door 3 | — | bay of a hall |
| b2.r1 @79 | -184, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · open · deepslate_bricks door 3 · open | — | bay of a hall |
| b3.r1 @79 | -176, 288 | spruce_planks / spruce_planks | deepslate_bricks door 3 · deepslate_bricks door 3 · open · open | — | bay of a hall |
| b1.r2 @79 | -192, 296 | spruce_planks / spruce_planks | open · deepslate_bricks door 3 · open · deepslate_bricks door 3 | — | bay of a hall |
| b3.r2 @79 | -176, 296 | spruce_planks / spruce_planks | open · deepslate_bricks door 3 · open · deepslate_bricks door 3 | — | bay of a hall |
| b1.r3 @79 | -192, 304 | spruce_planks / spruce_planks | open · open · deepslate_bricks door 3 · deepslate_bricks door 3 | sheet_metal_block×7 | bay of a hall |
| b2.r3 @79 | -184, 304 | spruce_planks / spruce_planks | deepslate_bricks door 3 · open · deepslate_bricks door 3 · open | — | bay of a hall |
| b3.r3 @79 | -176, 304 | spruce_planks / spruce_planks | open · deepslate_bricks door 3 · deepslate_bricks door 3 · open | — | bay of a hall |
| b1.r1 @87 | -192, 288 | spruce_planks / smooth_stone | wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles | sheet_metal_block×7 | hall floor |
| b1.r2 @87 | -192, 296 | spruce_planks / smooth_stone | wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles | sheet_metal_block×7 | hall floor |
| b1.r3 @87 | -192, 304 | spruce_planks / smooth_stone | wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles | sheet_metal_block×15, snow×1 | hall floor |
| b2.r3 @87 | -184, 304 | spruce_planks / smooth_stone | wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles | sheet_metal_block×7 | hall floor |
| b3.r3 @87 | -176, 304 | spruce_planks / smooth_stone | wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles · wall deepslate_tiles | sheet_metal_block×7 | hall floor |
| b1.r1 @95 | -192, 288 | smooth_stone / polished_cut_limestone | polished_cut_limestone door 4 · open · polished_cut_limestone door 2 · open | andesite_bars×8, limestone_pillar×7, track×4, fake_track×3 | rail |
| b4.r1 @95 | -168, 288 | industrial_iron_catwalk / cut_limestone | limestone_pillar door 3 · open · limestone_pillar door 3 · open | andesite_bars×14 | passage |
| b1.r2 @95 | -192, 296 | smooth_stone / polished_cut_limestone | polished_cut_limestone door 2 · open · polished_cut_limestone door 4 · open | andesite_bars×8, limestone_pillar×7, track×4, fake_track×3 | rail |
| b4.r2 @95 | -168, 296 | industrial_iron_catwalk / cut_limestone | limestone_pillar door 3 · open · limestone_pillar door 3 · open | andesite_bars×14 | passage |
| b2.r1 @103 | -184, 288 | cut_limestone / cut_limestone | wall cut_limestone_bricks · cut_limestone_bricks door 3 · wall cut_limestone_bricks · cut_limestone_bricks door 5 | iron_bars×15, limestone_pillar×6, cut_limestone_bricks×4 | bay of a hall |
| b3.r1 @103 | -176, 288 | cut_limestone / cut_limestone | wall cut_limestone_bricks · cut_limestone_bricks door 5 · wall cut_limestone_bricks · cut_limestone_bricks door 3 | iron_bars×15, limestone_pillar×6, cut_limestone_bricks×4 | bay of a hall |
| b2.r2 @103 | -184, 296 | cut_limestone / cut_limestone | wall cut_limestone_bricks · cut_limestone_bricks door 3 · wall cut_limestone_bricks · cut_limestone_bricks door 5 | iron_bars×15, limestone_pillar×6, cut_limestone_bricks×4 | bay of a hall |
| b3.r2 @103 | -176, 296 | cut_limestone / cut_limestone | wall cut_limestone_bricks · cut_limestone_bricks door 5 · wall cut_limestone_bricks · cut_limestone_bricks door 3 | iron_bars×15, limestone_pillar×6, cut_limestone_bricks×4 | bay of a hall |
| b1.r3 @103 | -192, 304 | stone_path_connecting / stone_path_connecting | cut_limestone_bricks door 1 · limestone_pillar door 3 · chiseled_tuff_bricks door 1 · open | limestone_pillar×21, cut_limestone_brick_wall×16, andesite_bars×9, chiseled_tuff_bricks×1 | room |
| b2.r3 @103 | -184, 304 | framed_glass / stone_path_connecting | wall cut_limestone_bricks · limestone_pillar door 3 · wall chiseled_tuff_bricks · limestone_pillar door 3 | cut_limestone_brick_wall×24, andesite_bars×7 | room |
| b3.r3 @103 | -176, 304 | framed_glass / stone_path_connecting | wall cut_limestone_bricks · limestone_pillar door 3 · wall chiseled_tuff_bricks · limestone_pillar door 3 | cut_limestone_brick_wall×24, andesite_bars×7 | room |
| b4.r3 @103 | -168, 304 | framed_glass / stone_path_connecting | wall cut_limestone_bricks · limestone_pillar door 3 · wall chiseled_tuff_bricks · limestone_pillar door 3 | cut_limestone_brick_wall×24, andesite_bars×7 | room |
| b1.r3 @111 | -192, 304 | stone_path_connecting / industrial_iron_catwalk | cut_limestone_bricks door 1 · limestone_pillar door 3 · andesite_bars door 5 · open | limestone_pillar×21, cut_limestone_brick_wall×16, andesite_bars×10 | passage |
| b2.r3 @111 | -184, 304 | stone_path_connecting / industrial_iron_catwalk | wall cut_limestone_bricks · limestone_pillar door 3 · open · limestone_pillar door 3 | cut_limestone_brick_wall×24, andesite_bars×7 | passage |
| b3.r3 @111 | -176, 304 | stone_path_connecting / industrial_iron_catwalk | wall cut_limestone_bricks · limestone_pillar door 3 · open · limestone_pillar door 3 | cut_limestone_brick_wall×24, andesite_bars×7 | passage |
| b4.r3 @111 | -168, 304 | stone_path_connecting / stone_path_connecting | limestone_pillar door 3 · andesite_bars door 3 · andesite_bars door 3 · limestone_pillar door 3 | stone_brick_wall×28, andesite_bars×8, limestone_pillar×7 | passage |
| b1.r3 @119 | -192, 304 | industrial_iron_catwalk / industrial_iron_catwalk | cut_limestone_bricks door 1 · limestone_pillar door 1 · andesite_bars door 5 · open | limestone_pillar×21, andesite_bars×16, cut_limestone_brick_wall×16, industrial_iron_catwalk_railing×2 | bay of a hall |
| b2.r3 @119 | -184, 304 | industrial_iron_catwalk / industrial_iron_catwalk | wall cut_limestone_bricks · limestone_pillar door 3 · open · limestone_pillar door 1 | cut_limestone_brick_wall×24, industrial_iron_catwalk_stairs×18, andesite_bars×14 | stair |
| b3.r3 @119 | -176, 304 | industrial_iron_catwalk / industrial_iron_catwalk | wall cut_limestone_bricks · limestone_pillar door 3 · open · limestone_pillar door 3 | cut_limestone_brick_wall×24, andesite_bars×14 | passage |


## Academy — sandstone

**Purpose (yours):** the academy: classrooms, lecture rooms, the pool court and the industrial bay

**Extent:** cells x -136..-80, z 344..368, walk levels y63, y71, y79, y87, y95, y103, y111, y119 — 83 cells in the building, 37 already fitted, **46 needing a fit-out**: room 17, hall floor 13, bay of a hall 9, passage 4, rail 3

**Plan by level**

- *walk 111* — **Classrooms** — the academy's own four-seat desk motif per bay, lecterns, bookcases, a pool court with benches and changing rooms on the water side; the industrial bay becomes the academy's workshop.
- *walk 119* — **Lecture rooms and library** — tiered seating, a long reading table, sign boards, the study rooms on the pool side.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b6.r2 @63 | -96, 352 | lava / lava | wall stone_brick_wall · wall lava · wall lava · wall stone_brick_wall | lava×253, polished_andesite×73, industrial_iron_window×10, glowstone×7 | room |
| b6.r2 @71 | -96, 352 | lava / lava | stone_brick_wall door 3 · wall lava · wall lava · stone_brick_wall door 1 | lava×252, polished_andesite×63, glowstone×14, industrial_iron_window×14 | room |
| b7.r2 @71 | -88, 352 | lava / lava | stone_brick_wall door 1 · cobblestone_brick_paving door 1 · lava door 1 · wall lava | lava×210, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b4.r3 @71 | -112, 360 | stone_path_connecting / stone_path_connecting | open · oak_fence door 2 · cobblestone_brick_paving door 1 · stone_brick_wall door 2 | stone_waves_connecting×11, stone_brick_slab×7, stone_brick_wall×6, oak_fence×2 | passage |
| b6.r3 @71 | -96, 360 | lava / lava | wall lava · lava door 1 · cobblestone_brick_paving door 1 · stone_brick_wall door 1 | lava×210, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b7.r3 @71 | -88, 360 | lava / lava | lava door 1 · cobblestone_brick_paving door 1 · cobblestone_brick_paving door 1 · lava door 1 | lava×175, polished_andesite×63, glowstone×15, oak_trapdoor×2 | room |
| b4.r1 @79 | -112, 344 | stone_bricks / stone_bricks | open · open · open · wall polished_diorite | — | passage |
| b5.r1 @79 | -104, 344 | stone_bricks / stone_bricks | open · wall polished_diorite · wall polished_diorite · open | — | bay of a hall |
| b4.r2 @79 | -112, 352 | stone_bricks / stone_bricks | open · wall polished_diorite · polished_diorite door 3 · wall polished_diorite | — | room |
| b5.r2 @79 | -104, 352 | smooth_stone / smooth_stone | wall polished_diorite · stone_brick_wall door 3 · smooth_stone door 5 · wall polished_diorite | — | room |
| b6.r2 @79 | -96, 352 | lava / lava | stone_brick_wall door 3 · wall lava · wall lava · stone_brick_wall door 3 | lava×252, polished_andesite×63, glowstone×14, industrial_iron_window×14 | room |
| b7.r2 @79 | -88, 352 | lava / lava | stone_brick_wall door 3 · cobblestone_brick_paving door 1 · lava door 1 · wall lava | lava×210, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b4.r3 @79 | -112, 360 | stone_path_connecting / stone_bricks | polished_diorite door 3 · smooth_stone door 3 · cobblestone_brick_paving door 1 · smooth_stone door 3 | andesite_bars×12 | bay of a hall |
| b6.r3 @79 | -96, 360 | lava / lava | wall lava · lava door 1 · cobblestone_brick_paving door 1 · stone_brick_wall door 3 | lava×210, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b4.r1 @87 | -112, 344 | stone_bricks / smooth_stone | open · open · polished_diorite door 3 · wall polished_diorite | — | bay of a hall |
| b5.r1 @87 | -104, 344 | stone_bricks / smooth_stone | open · wall polished_diorite · wall polished_diorite · open | — | bay of a hall |
| b6.r2 @87 | -96, 352 | lava / lava | stone_brick_wall door 3 · wall lava · wall lava · stone_brick_wall door 3 | lava×252, polished_andesite×63, glowstone×14, industrial_iron_window×14 | room |
| b7.r2 @87 | -88, 352 | lava / lava | stone_brick_wall door 3 · cobblestone_brick_paving door 1 · lava door 1 · wall lava | lava×210, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b6.r3 @87 | -96, 360 | lava / lava | wall lava · lava door 1 · cobblestone_brick_paving door 1 · stone_brick_wall door 3 | lava×210, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b1.r1 @95 | -136, 344 | stone_path_connecting / stone_path_connecting | open · smooth_stone door 3 · open · smooth_stone door 3 | andesite_bars×14 | hall floor |
| b2.r1 @95 | -128, 344 | smooth_stone / stone_path_connecting | stone_brick_wall door 2 · fake_track door 2 · open · smooth_stone door 3 | andesite_bars×10, stone_brick_wall×5, fake_track×2 | rail |
| b3.r1 @95 | -120, 344 | smooth_stone / stone_path_connecting | open · fake_track door 2 · open · fake_track door 2 | stone_brick_wall×7, fake_track×4, track×4 | rail |
| b6.r1 @95 | -96, 344 | smooth_stone / polished_basalt | fake_track door 4 · fake_track door 2 · stone_brick_wall door 3 · fake_track door 2 | stone_brick_wall×7, fake_track×5, track×4 | rail |
| b6.r2 @95 | -96, 352 | lava / plating_block | stone_brick_wall door 3 · wall lava · wall lava · stone_brick_wall door 3 | lava×144, polished_andesite×63, glowstone×14, industrial_iron_window×14 | bay of a hall |
| b7.r2 @95 | -88, 352 | lava / plating_block | stone_brick_wall door 3 · cobblestone_brick_paving door 1 · lava door 1 · wall lava | lava×120, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b6.r3 @95 | -96, 360 | lava / obsidian_glass | wall lava · lava door 1 · cobblestone_brick_paving door 1 · stone_brick_wall door 3 | lava×120, polished_andesite×63, glowstone×14, industrial_iron_window×7 | room |
| b1.r1 @103 | -136, 344 | stone_path_connecting / sandstone_slab | wall stone_brick_wall · wall stone_brick_wall · sandstone_stairs door 5 · open | snow×2 | hall floor |
| b2.r1 @103 | -128, 344 | stone_path_connecting / sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone_stairs door 3 · wall stone_brick_wall | snow×4 | hall floor |
| b3.r1 @103 | -120, 344 | stone_path_connecting / smooth_sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b4.r1 @103 | -112, 344 | stone_path_connecting / smooth_sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b5.r1 @103 | -104, 344 | stone_path_connecting / smooth_sandstone | stone_brick_wall door 1 · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b6.r1 @103 | -96, 344 | polished_basalt / sheet_metal_block | ornate_iron_window door 5 · open · stone_brick_wall door 5 · wall stone_brick_wall | iron_plate×34, ornate_iron_window×15, snow×6 | hall floor |
| b1.r2 @103 | -136, 352 | stone_path_connecting / glass | sandstone_stairs door 5 · sandstone_stairs door 5 · sandstone_wall door 3 · open | snow×4 | hall floor |
| b2.r2 @103 | -128, 352 | stone_path_connecting / sandstone | sandstone_stairs door 3 · sandstone_stairs door 5 · sandstone_wall door 3 · sandstone_stairs door 5 | snow×8 | hall floor |
| b3.r2 @103 | -120, 352 | stone_path_connecting / smooth_sandstone | sandstone door 3 · sandstone door 5 · sandstone_wall door 3 · sandstone_stairs door 5 | sandstone×49, snow×8 | hall floor |
| b4.r2 @103 | -112, 352 | stone_path_connecting / smooth_sandstone | sandstone door 3 · sandstone door 5 · sandstone_wall door 3 · sandstone door 5 | sandstone×49, snow×8 | hall floor |
| b5.r2 @103 | -104, 352 | stone_path_connecting / smooth_sandstone | sandstone door 3 · open · sandstone_wall door 3 · sandstone door 5 | sandstone×49, snow×6 | hall floor |
| b6.r2 @103 | -96, 352 | plating_block / sheet_metal_block | stone_brick_wall door 5 · open · stone_brick_wall door 6 · open | chiseled_stone_bricks×7, industrial_iron_block×7, stone_bricks×6, redstone_illuminator×1 | hall floor |
| b7.r2 @103 | -88, 352 | plating_block / sheet_metal_block | open · cobblestone_brick_paving door 1 · open · open | — | passage |
| b6.r3 @103 | -96, 360 | obsidian_glass / sheet_metal_block | stone_brick_wall door 6 · open · cobblestone_brick_paving door 1 · sandstone_wall door 3 | industrial_iron_block×7, stone_brick_wall×6, chiseled_stone_bricks×5, stone_brick_slab×3 | passage |
| b2.r1 @111 | -128, 344 | sandstone / sandstone | wall sandstone · wall sandstone · sandstone_wall door 5 · sandstone door 3 | — | room |
| b2.r2 @111 | -128, 352 | sandstone / sandstone | sandstone_wall door 5 · wall sandstone · sandstone_wall door 5 · wall sandstone | — | bay of a hall |
| b6.r2 @111 | -96, 352 | sheet_metal_block / sandstone | wall sheet_metal_block · wall sandstone · sandstone_wall door 5 · wall sandstone | sheet_metal_block×12 | room |
| b2.r3 @111 | -128, 360 | sandstone / sandstone | sandstone_wall door 5 · sandstone_wall door 6 · cobblestone_brick_paving door 1 · sandstone door 2 | — | bay of a hall |
| b4.r3 @111 | -112, 360 | sandstone / sandstone | wall sandstone · sandstone_wall door 6 · cobblestone_brick_paving door 1 · sandstone_wall door 6 | — | bay of a hall |
| b6.r3 @111 | -96, 360 | sheet_metal_block / sandstone | sandstone_wall door 5 · sandstone door 2 · cobblestone_brick_paving door 1 · sandstone_wall door 6 | — | bay of a hall |


## The space under the academy (paving floors, walk 103)

**Purpose (yours):** per your note: what I called the roof terrace is actually under the academy

**Extent:** cells x -120..-96, z 320..352, walk levels y103 — 12 cells in the building, 0 already fitted, **12 needing a fit-out**: hall floor 12

**Plan by level**

- *walk 103* — **Undercroft below the academy** — store rooms and archives off a spine passage, plant rooms with machinery, a workshop bay; fit it as circulation plus stores rather than as furnished rooms.

| cell (bay.row @walk) | coords x, z | floor / ceiling | walls at walking height N·E·S·W | inside it now | class |
|---|---|---|---|---|---|
| b1.r1 @103 | -120, 320 | stone_path_connecting / sandstone | sandstone_stairs door 6 · open · open · open | — | hall floor |
| b2.r1 @103 | -112, 320 | stone_path_connecting / sandstone | andesite_catwalk_railing door 5 · open · open · open | — | hall floor |
| b3.r1 @103 | -104, 320 | stone_path_connecting / sandstone | sandstone_stairs door 3 · wall andesite_catwalk_railing · sandstone_stairs door 4 · open | guard_rail×7 | hall floor |
| b1.r2 @103 | -120, 328 | stone_path_connecting / sandstone | open · open · open · open | — | hall floor |
| b2.r2 @103 | -112, 328 | stone_path_connecting / sandstone | open · open · open · open | — | hall floor |
| b3.r2 @103 | -104, 328 | stone_path_connecting / sandstone | sandstone_stairs door 4 · wall andesite_catwalk_railing · sandstone_stairs door 4 · open | guard_rail×7 | hall floor |
| b1.r3 @103 | -120, 336 | stone_path_connecting / sandstone | open · open · wall stone_brick_wall · open | — | hall floor |
| b2.r3 @103 | -112, 336 | stone_path_connecting / sandstone | open · open · wall stone_brick_wall · open | — | hall floor |
| b3.r3 @103 | -104, 336 | stone_path_connecting / sandstone | sandstone_stairs door 4 · wall andesite_catwalk_railing · stone_brick_wall door 1 · open | guard_rail×7 | hall floor |
| b1.r4 @103 | -120, 344 | stone_path_connecting / smooth_sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b2.r4 @103 | -112, 344 | stone_path_connecting / smooth_sandstone | wall stone_brick_wall · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
| b3.r4 @103 | -104, 344 | stone_path_connecting / smooth_sandstone | stone_brick_wall door 1 · wall stone_brick_wall · sandstone door 3 · wall stone_brick_wall | sandstone×49, snow×4 | hall floor |
