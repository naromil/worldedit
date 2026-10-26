# The quarters of Othplein — names, materials, purposes

Domain notes for designing inside the player's Othplein city (`saves/Above and Beyond`, instance
`CABIN- Create Above & Beyond In Newer`). Read this before guessing what a building is for: the
purposes are the player's own statements and override anything inferred from the blocks.

**The quarter names come from the elevators.**
`<instance>/minecraft/xaero/minimap/Above and Beyond/dim%0/waypoints.txt` holds
`Elevator of <Name>` waypoints, each one the core of a complex; the name says what the complex is.
Anything not in the table below is unstated — ask, do not design on a guess.

| quarter | waypoint (x, walk y, z) | material family and extent | purpose |
|---|---|---|---|
| **Sovereignty** — state building | -100, 127, 300 (core i-13, k37) | `stone_crushed_connecting` floors, `stone_small_bricks` walls, x -120..-96, z 288..304, walk 79..119; 6 bays x 6 storeys; the elevator bay carries a `heavy_weighted_pressure_plate` on every level | governments, police stations and all state-owned things |
| **Technology** — tech building | -130, 47, 300 (underground; the concrete block sits above it) | white and `gray_concrete`, x -128..-96, z 264..280, walk 63..119; **not clean 7x7 QC rooms** — glass corridors, catwalks and girder platforms | labs and research centres. Its `stone_path` cells at walk 103, with the asphalt apron and guard rails, are a **gas station** |
| **Army** — military building | -176, 63, 340 (core i-22, k42) | deepslate, x -192..-160, z 328..368, walk 63..119; the columnar loggia bays on its west side are its street edge | the military and army building |
| **Culture** | -130, 127, 340 | inside the station/garden boxes (x -144..-128, z 328..352) | unstated — ask |
| **Factory** | -130, 127, 268 (i-17, k33) | the west edge of the concrete block | unstated; reads as part of the tech building |
| **Beauty** | -176, 159, 268 (i-22, k33) | almost no unfitted cells | unstated |
| Prismarine Station | -136, 95, 315 (i-17, k39) | prismarine, x -152..-128, z 312..352, walk 79..111 | the station: booking hall, glass concourse, platform level |
| the academy | sandstone, x -136..-88, z 344..368, walk 111 and 119 | `sandstone_stairs` desks with `lectern`s, one four-seat motif per bay | classrooms and lecture rooms. Its paving at **walk 103 is an undercroft under the academy**, not a roof terrace; the `sheet_metal_block` bay at x -96..-88, z 360..368 belongs to it as a workshop |
| the garden block | `stone_bricks` floors, `polished_granite` / `polished_diorite` piers, x -128..-96, z 312..360 | lawns, ponds, berry patches and orchards around it | the garden district's indoor rooms |
| the warehouse | `spruce_planks` floors, `deepslate_bricks` walls, x -192..-168, z 288..312 | holds a `spruce_log` pile and `sheet_metal_block` machinery | workshop / warehouse |
| the lava feature | `lava` behind `create:industrial_iron_window`, x -104..-80, z 344..368 | one forge room at walk 79 | the lava walkway bay above it stays **empty** by the player's word |

## Whole-building cell counts (measured, for scale)

The fitting-free pass over these buildings gave 389 cells needing a fit-out: 59 rooms, 116 bays
of halls, 97 passages, 68 hall floors, and 49 cells that are genuinely circulation (29 rail, 20
stair) and should be left structural. The bare "not one block inside" pass over the same city
gave only 143 cells — which is why the tighter test alone is not the working definition.

Worked scripts and reports: `~/.hermes/cache/scratch/othplein/` — survey (`final4.py`,
`final5.py`, `buildings3.py`, `palette.py`, `idiom.py`, `roomview.py`) and fit-out (`design.py`,
`design_report.py`, `zoom.py`); reports under `~/Tools/worldedit/builds/`
(`OTHPLEIN_EMPTY_ROOMS.md`, `OTHPLEIN_FITOUT_BRIEF.md`) with per-walk-level check maps in
`~/Tools/worldedit/builds/othplein_checkmaps/`. The generated fit-out — `design.json`,
`plan.json`, `FITOUT.md`, `fitout_y63…y119.png`, `zoom_state_y79.png`, `zoom_station_y79.png` —
is in `~/Tools/worldedit/builds/othplein_design/`; re-running `design.py` there regenerates from
`needfit.json` instead of re-surveying the save, and `zoom.py <walk> <x0> <x1> <z0> <z1>` draws
one floor for a visual check.
