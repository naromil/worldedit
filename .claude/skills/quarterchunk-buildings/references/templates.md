# qckit — QC building and road templates

`~/Tools/worldedit/quarterchunk/qckit/` turns a QC build into **layout + choices** instead of
block-by-block placement: a character map of cells, the blocks chosen for each road character,
one template + the blocks chosen (+ a few keywords) per building character.

**There are no preset palettes and no default blocks.** The template is the geometry and the
house style; every block is chosen for this build, role by role (roles: the comment block at
the top of `qckit/styles.py`). A role the template reaches without a block raises `KeyError`;
an optional role (`row`, `sill`, `door`, `plinth`; for roads `joint`, `over`, `post`,
`medallion`, `centre`) is left out only by setting it to `None`. Unset `wall_upper`/`party`
repeat `wall`, `quoin`/`beam` repeat `frame`, `deck` repeats `floor`, `flight` repeats a
stairs `coping`. The earlier stone-brick/deepslate palettes, the dark-prismarine `kerb_lane`
and the `qckit_demo`/`qckit_sample` districts were removed on 2026-10-30 (the user found
them not beautiful) — do not recreate them as a starting point.

```python
import os, sys; sys.path.insert(0, os.path.expanduser("~/Tools/worldedit/quarterchunk"))
from qckit import Plan
STREET = dict(floor={1: ..., 2: ..., 3: ..., 4: ...},   # lane 1 at a building face, 4 on the axis
              joint={1: ...}, over=None, post=None, medallion=..., centre=...)
HALL = dict(frame=..., floor=..., wall=..., glass=..., row=..., coping=..., roof=...,
            roof_slab=..., roof_full=..., sill=..., capital=..., light=..., hang=...,
            door=..., parapet=..., plinth=None, bed=..., plant=...)
p = Plan("name", origin=(x0, floor_y, z0))   # world corner of cell (0,0); Othplein: x0,z0 %8==0, floor_y %8==6
p.map("""
    #########
    #AA#BB#C#
    #########
""")
p.road("#", blocks=STREET)
p.building("A", "hall", blocks=HALL, storeys=2, roof="flat")
p.building("B", "house", blocks=dict(HALL, glass="..."), storeys=3)
p.build().report()      # checks; then p.save()  /  QC_RENDER=1 -> p.render_twin()
```

## What a QC building is made of (QCSimple + Othplein, as the template places it)

| QC component | template |
|---|---|
| framework | `frame` on every vertical edge (axis y), `beam` on horizontal edges at storey planes |
| floor | `floor` 7x7 at every storey plane |
| outer wall | exterior faces 1 thick **on the plane**, glazed by a facade pattern |
| inner wall / gate | `party` on the shared plane; gate = 3x3 passage at floor level |
| inner column | `capital` plus at y1 and y7 round an open-hall crossing |
| row | `row` one outside every storey plane of an exposed face (stairs go `half=top`): **a cornice at every floor level is compulsory** (QC Style Rules), so every template has `row=True` (`warehouse` too since 2026-12-06; the ten older builds that use it pass `row=False` so they regenerate as rendered) — **and at the roof plane too**: the roof lays it on the eave's outer ring at Y, so every lowest eave block (Y+1) stands on it; falls back to `coping` when a style has `row=None` |
| column | piers `normal`: the corner posts in the wall plane only; `dense` / `2x2`: outward quoin at convex corners, stops under the coping; `thick`: QCSimple's column, see below |
| wall | `plinth` ring under the lowest floor (only `qc_raw`) |

Plus the review rules: wall light at walk+6 centred on each walled face (centre light in open
bays), coping in the wall plane and roof eave one block proud, door on a road face, one stair
flight per storey change per connected group (7 steps along a wall + an 8th set into the floor
plane, so no jump), sills under windows.

Templates (`building.TEMPLATES`): `house` `shop` `hall` `office` `warehouse` `tower` `academy`
`qc_raw`. Any field is a keyword: `partition` open/rooms/walls, `facade[_ground|_top]`
blind/punched/tall/band/curtain/shopfront/clerestory, `roof` hip/gable/gambrel/mansard/flat/garden/none
(`roof_axis` x/z for a gable's ridge, default the longer side; `roof_steep` steep steps for
gambrel/mansard, default 2), `piers`,
`doors` one/every/[(cx,cz,side)], `door_width` 1/3, `lights`, `stairs`, `row`, `sills`,
`plinth`, `roof_rise`, `party={(cx,cz[,storey],side): "open"|"wall"|"gate"}`.

### Facade pieces (`qckit/facades.py`) — the outer wall designed in depth

A piece writes one exterior face of one unit: the wall plane (d = 0) and up to two layers of
relief outside it (d = 1, 2). Face coordinates `a` 1..7 along the face (4 = centre), `y` 1..7
up the storey; the corner posts (a 0/8) and storey planes (y 0/8) stay the framework's.

| piece | what it is | reads best on |
|---|---|---|
| `framed` | 3x3 window, sill, hood mould, accent jambs — or open shutters if `shutter` is set | houses, any storey |
| `arched` | round-headed window: in-plane stair shoulders, keystone, jambs, sill | upper storeys, halls |
| `twin` | two 2x4 lights and an accent mullion under one hood | manors, towers, Venetian bifora |
| `lancet` | three lights, the middle one tallest, each capped | chapels, towers |
| `oculus` | a round (cross) window in a diamond of accent | top storeys, end bays, clock faces, moon windows |
| `bay` | an oriel one out: glazed, accent cheeks and apron, a little stair roof | upper storeys (ground on a road → `framed`) |
| `balcony` | French window onto a balcony two deep, `rail` railing, corbels | upper storeys (ground → `french`) |
| `french` | French window under a hood | any |
| `timber` | close-studded half-timbering: centre post, mid rail, studs, two windows | cottages, upper storeys (accent = a dark log, wall = a pale infill) |
| `arcade` | a wide round-arched glazed opening to the floor | ground storeys, markets, quays |
| `mullioned` | curtain glass on an accent cross | offices, glass towers |
| `pilastered` | `framed` between two full-height relief pilasters | civic, manors |
| `louvred` | a clerestory band with slats, accent band, hood | works, warehouses |
| `diaper` | blind wall in a diamond lattice of accent | blind faces, forges, obelisks |
| `portal` | (pass, `portal=True`) jambs, transom, lintel, canopy round a door; round head and keystone on a 3-wide archway | every door |

Keywords: `facade` / `facade_ground` / `facade_top` take a piece or an old mask name, or a
**list** = a rhythm mirrored about the run's middle (`["A", "B"]` over five units: A B A B A);
`facade_end` (the end units of a run of >= 3), `facade_blind` (faces against a taller
neighbour, default `blind`), `facade_at={(cx, cz, storey[, side]): piece}` (one unit: the
civic centre's clock-face oculus), `portal=True`.

Template pieces (#150, `building.TEMPLATE_PIECES`): what each template adds so one of it is
never one facade all over. house: framed ground, bay ends; hall: arcade ground, arched ends;
office: pilastered ground, mullioned ends; warehouse: framed ground, louvred ends; tower:
arched ground, twin ends; academy: arcade ground, bay ends; chapel: arched ground; loft:
french ground; shop: framed ends; townhouse: pilastered ends; villa and cottage: bay ends;
workshop: louvred ends; library: pilastered ends; qc_raw: none (blind on purpose). A building
that sets `facade` gets none of them; `pieces=False` (Plan or building) turns them off.

Roles (chosen per build; unset ones repeat a chosen role): `accent` (default quoin), `trim`
(stairs; default row / coping), `shutter` (trapdoor; unset = none), `rail` (needed by
`balcony`), `balcony` (slab; default sill), `wall_mix` / `wall_upper_mix`
(`{block: share}`, deterministic weathering of `wall` / a different `wall_upper`).

- **Relief is dropped per element, whole**: a sill, a hood, a pair of shutters, a pilaster
  pair, a bay, a balcony. Over a road, relief below y 4 is the road's airspace, so a
  ground floor on a street keeps its hood (y 5) and loses its sill (y 1) and shutters. One
  group per piece used to take the hood down with the sill — every street-front hood and
  door canopy vanished; the probe's door tiles showed it.
- **Give the dressings contrast.** Accent in the wall's own colour vanishes at Shorts scale;
  a near-black accent on a pale wall (cherry bark on terracotta) is heavy — keep the dark
  ones to grids that are mostly plaster (`timber`), use a mid tone for `oculus` / `diaper`.
- **Timber on timber does not read**: dark-oak framing on stripped-spruce infill looked like
  panelling; packed mud / terracotta / calcite infill makes it timbering.
- A full light block (sea lantern, glowstone) on a piece face is set into plain wall at
  walk+5 or walk+6, never into glass or an accent; wall lanterns hang inside as before.
- Piece templates: `townhouse`, `villa`, `chapel`, `manor`, `cottage`, `workshop`,
  `library`, `loft` (geometry + pieces only; blocks are still chosen per build). The old
  templates and mask facades (`blind punched tall band curtain shopfront clerestory`) are
  unchanged, so older builds regenerate identically.
- The four Shorts batch-2 quarters are the worked examples: foundry (industrial: andesite
  dressings on deepslate, arcade/arched/louvred casting hall, nether-brick diaper forge,
  timber-and-oriel terrace), cherry gardens (shoji `timber`, moon-window `oculus`), canal
  harbour (Venetian arcades, balconies, bifora, mossy warehouse), civic centre (arcaded
  pilastered quartz hall, `facade_at` clock face, mullioned towers, diapered obelisk).

### Spans: units over a road (bridges, gatehouses, sky bridges)

`span={(cx, cz): (lo, hi)}` on `p.building(...)` gives the building units on storeys
`lo..hi-1` (lo >= 1) of cells that are **not its own** on the map — a road or an empty cell.
The road below stays the road's (`b.cols` is the building's ground only; `b.allcols` has every
cell), the span stands on the frames of the cells either side, and only thick columns that reach
the ground displace paving. A span may land on **another** building's face: that face sees the
span as a neighbour wall (`_Ctx.spanned`) instead of drawing windows into it. Give a span a
neighbour of its own building on every storey it has, or nothing reaches it. Worked examples:
a gatehouse over a courtyard gate (`qc_sandstone_bazaar`, `qc_cherry_gardens`), gantries across
a two-cell yard (`qc_deepslate_foundry`), a two-storey market bridge over a canal
(`qc_canal_harbour`), a 7-cell, 57-block sky bridge between towers (`qc_civic_centre`).

- `qcsplit` counts the road cell under a low span (lo = 1) as an enclosed unit, so in a film
  it is built with its building rather than as a road step.
- Stairs: a storey gets a flight for every group above it that would otherwise be unreached (a
  ring with four corner towers needs four). A unit with rooms on all four sides still has no
  wall to climb: give it one with `party={(cx, cz, storey, side): "wall"}` (the ziggurat, the
  pagoda).
- `vision` draws water with no faces; render a canal's twin with water swapped for a solid
  block (`qc_canal_harbour.build()`, blue ice) and check the water in the plan view.

### Bigger rooms: floorless units and hollow cells (T60; in Shorts from batch 7, T61)

Two options on `p.building(...)` make a room taller or wider than one unit:

- `floorless={(cx, cz): (lo, hi)}` (or `[(cx, cz, storey), ...]`): units on storeys `lo..hi-1`
  (lo >= 1) have **no floor on their lower plane**, so each joins the unit below into one room
  of 2+ storeys. The framework stays (posts, the beam ring at the open plane, capitals), so each
  is still a unit and `qcsplit` finds it by its frame. Nobody walks on a floorless storey:
  stairs neither start nor land there, and the floors round it get a `rail` (a role like any
  other: choose it, or None for no rail).
- `hollow={(cx, cz): (lo, hi)}` (or `{(cx, cz): lo}` up to the cell's top, or `[(cx, cz)]` for
  the whole cell): those storeys of the building's own cell have **no unit at all**: no post,
  no beam, no floor between them, so no pillar stands inside a big room. The room is the ring
  of units round it, so every side of a hollow storey must be a unit or another hollow one
  (refused otherwise: the hollow would have a wall with no framework). It gets a floor on its
  lowest plane (unless units stand under it) and a ceiling on its top plane (unless units stand
  over it), both laid over the joints, and a hanging light under the ceiling. The roof covers
  it like a unit. Ring units open onto it (no party wall), and their floors get the rail.
- A floorless unit over a hollow is a lantern on the room: its posts stand on the beam ring
  round the opening. `builds/trial_bigrooms.py`: a 5x5 star hall with a hollow 3x3 (three
  storeys) and a two-storey lantern, and a reading hall with a three-storey floorless nave.
- `hollow_top="roof"` (T61, user #92: "allow roof to be placed above empty cell, so bigger rooms
  can be directly exposed to a roof or just a single layer of ceiling at top"): a hollow's top
  storey (nothing built over it) gets no ceiling of its own. Under a pitched roof the room opens
  straight up into the roof (its slopes and ridge are the room's top; the ring's beams frame the
  opening, the ring units keep their own ceilings) and the light hangs on a chain from the roof
  to where a ceiling light would hang. Under a flat or garden roof the deck is the room's one
  ceiling, laid over the joints too. With no roof the ceiling stays. Default "ceiling" (today's
  look); per cell: `{(cx, cz): "roof"}`. Use it where the roof's inside is worth seeing (a nave
  under a gable, a dome-like hip over a star hall); keep "ceiling" for a hall under a terrace.
- In a Short (review #93), a hollow's floor and ceiling are their own steps, "Star hall · floor"
  and "Star hall · ceiling", one per plane cell, right after the ring units round it (and, for
  the floor, under it), in every order: `qcsemantic.plan_owners` reads `Building.room_plane`
  and passes them to `qcsplit.split(rooms=...)`. Before this the ground floor of a hollow read
  as a road cell (and could be prelaid). A one-storey hollow's floor and ceiling share one step
  ("floor and ceiling").

`finish=callable(Building)` on `p.building(...)` runs after the template has placed the
building and before the plan merges it: the place for piece-by-piece touches that belong to
one build, not to a template (write through `b.put` / `b.b`; `b.pier` holds what each pier
block overwrote, so restore from it when you take one away).

### The thick column (`piers="thick"`)

QCSimple's column (`UnitBlockConverter` 1.3/1.4), in the `quoin` block: at **every** exposed
vertical edge, 2 blocks out along each axis whose two cells beyond are not the building's,
so a straight facade gets a 2-deep pilaster at every bay joint, and a convex corner gets the
L of 2 + 2 + 1 (the diagonal). Runs go y0..7 at the ground, s8+1..s8+7 on upper storeys,
and through the storey plane where the same column continues.

- **It stands on the road, and the road gives way**: the planner keeps thick-column blocks over
  road cells, and the road writes nothing in those plan columns (paving, joint lamps, hedge),
  so street rows narrow to 5 at a column joint, or **3 where buildings on both sides
  have a joint on the same plane** (`qc_brickworks`: 268 rows at 7, 48 at 5, 30 at 3).
  The 7-wide check still measures the road's area, and the report prints how many road columns
  went to columns. A lamp lost under a column is acceptable (the user's call, not strict).
- **An upper-storey column block outside the building must stand on the same column one storey
  down.** A setback corner (a 3-storey bay beside a 2-storey one) would otherwise hang its
  diagonal over the street, and the road, told to give way there, left a hole in the paving.
  `thick_piers()` drops those blocks. Check: no road column without a y0 block, and no thick
  run outside `b.cols` starting above y0 with air under it.
- **The template's columns start and stop square; soften the ends per building with the
  `column_base` / `column_cap` roles** (#161, 2026-12-11: was a `soften()` hook copied into each
  build file). `blocks={..., "column_cap": ..., "column_base": ...}`, or `finish=soften(cap=,
  base=)` from `qckit`, which Plan.building turns into the same two roles (so plan files and
  QCCore carry them). A custom `finish` can still call `soften(...)(b)` first. For other end
  shapes, `b.thick_runs` = `(x, z, y0, y1, kind, (ox, oz), depth)` bottom-up
  (`kind` `arm`/`diag`, `depth` 1-2, `(ox, oz)` outward). The roles give: a **plinth course** (2 blocks at street level,
  1 on a terrace/lower roof) in a stone that fits the wall, and a **stepped cap**, where the
  outer layer (depth 2 and the diagonal) drops its top block and the one under becomes a stair
  sloping outward (back to the wall; the diagonal an outer-corner stair), so the column weathers
  back to the 1-deep layer running up under the eave. Choose the cap/base blocks per
  building, like every other block.

Blocks: `blocks={...}`, chosen per build (above). What the user's world actually uses, level
by level, is surveyed in `references/conventions.md` — information for the choice, not a
palette to copy.

## What a QC road is made of (Othplein y126, re-read 2026-10-30)

The street there is 7 wide and reads, edge to edge,
`smooth_stone+hedge | glowstone tiles+glass-pane parapet | stone squares x3 | … mirrored`,
with `smooth_stone` + lantern posts in lane 1 and `smooth_stone` joints in lane 2 **every 8
blocks on z%8==0** (the transverse planes), and a stone-waves 3x3 with a glowstone centre at
the crossing. The other side of the same street is a grass + lavender bed with obsidian-pillar
posts. That is a record of what the world does, not a road to reuse: choose each lane's blocks
for the build.

The template addresses a road by **lane** = Chebyshev distance to the nearest non-road column
(1 at a building face, 4 on the axis), so profiles turn bends, wrap corner posts and meet at
tees with no hand-placed returns — the y126 crossing's L-shaped parapet corners fall out of it.
Road roles: `floor[lane]` (lanes 1-4 required), `joint[lane]` (on transverse planes), `over[lane]` (y1, continuous),
`post[lane]` (a column on the joint), `medallion`, `centre`.

The world's crossing also carries a 5x5 fountain; on a 9x9 QC crossing it would close the
3-wide body, so the templates keep crossings flush.

### Street decor (`qckit/decor.py`, `p.decor(...)`; round 4, user-confirmed 2026-11-17: give every new build script a `p.decor`)

The user: custom decorations "for each unit so it looks less repetitive and less templated
overall but still based on qc units", and "most custom decorations will be on the ground level
(on the road and around the buildings)". `p.decor(blocks=DECOR, density=0.6, yards="~")`
before `build()` dresses the road's own columns at y>=1, never a building cell, a door's
approach (`openings`) or the street's middle lanes:

- **frontage** — every ground unit's face onto a road gets 0-2 props in lanes 1-2 (lane 2 when
  lane 1 holds the road's `over` hedge/fence), chosen by the building's character (home:
  planters, bench, woodpile; trade: market stalls, crates; works: crates, woodpiles, lamps;
  civic: benches, planters, lamps), potted plants beside a door, and never the same prop twice
  running along one building (enforced per street line since 2026-12-07: a frontage never
  takes a kind its neighbour on the same side has; door pots excepted. Builds made before
  pass `variety="order"`, the older rule that only made repeats less likely, so their blocks
  stay identical; new builds leave the default). Owned by the building (`Plan.owner`), so qcsplit's shell and
  qcsemantic put them in that unit's step of a Short.
- **edges** — a street's side on the map's outer edge is a frontage too, facing in.
- **yards** — cells of `yards=` characters or with grass/moss/podzol in the middle lane: a
  tree (half the time), scattered flowers and bushes.
- **nodes** — a bend/tee/cross of a paved street may get a 3x3 fountain or a tree on its
  medallion, leaving 2 lanes each side (the flush-crossing rule above is relaxed only when
  the build chooses a `basin` or `trunk`/`crown`).

Roles (none default; a prop with a role unset is never placed; a list is a seeded choice):
`pot`, `planter` (bed soil) + `flower`, `seat` (stairs), `goods` (barrel, hay_block…), `logs`,
`bush` (leaves), `post` (fence) + `lamp`, `awning`, `trunk` + `crown`, `basin`. `weights=
{char: {kind: w}}` retunes a building, `kinds=[...]` limits the kinds. `report()` prints
`decor: N blocks, {kind: count}`. Review wrappers for the round live in `out/shorts/_loop/r4/`.

## What the planner does for you, and checks

- Outward decoration (cornice, sill, eave, outward pier) is dropped where it would land on a
  road below y4 or on a neighbour building; an outward pier over a road is dropped whole —
  only the pier's own blocks: the cornice / eave it stood in front of comes back (it used
  to take the whole column, leaving cornices short of the corner and roof eaves open at
  every corner of a `dense`/`2x2` building).
- Every thick column ends in the White Palace's crown, under any roof (`crown()`, run after
  the roof so a hip flows round it; roles `crown` = head block, default quoin, and `finial`,
  an optional light, unset = none): 2-out + diagonal flush
  with the roof cornice, 1-out to Y+1 with the finial on it, wall-plane axis to Y+2. Crowned
  runs are listed in `b.crowned` as (x, z, y1) so `column_cap` (and any `finish=` cap) leaves them alone.
  The hip starts 2 out (`skirt(F, T, 2)`, `blocked(..., reach=2)`) and rises one per row
  (`Y + d`); the roof cornice stays on the 1-out ring. Under a hip the crown is lifted two
  levels (`lift`), one above the slope everywhere, so the roof meets its sides; it clears the notch
  above each corner diagonal head and the three eave blocks in front of the corner. A hip cell
  lower on two perpendicular sides is an outer-corner stair only when the inner diagonal is
  higher; otherwise it is where two ridges meet (an L's top) and gets the slab.
- The roof-level cornice (hip, flat/garden and none) uses the same ring as the eave, so it stops where the eave stops (taller unit, neighbour) and never hangs alone; concave corners get an upside-down inner-corner stair. Check: every roof block outside the walls has a `half=top` cornice under it.
- Rows turn convex corners with an upside-down outer-corner stair on the diagonal; flat-roof
  parapets close inside corners of an L; a hip eave never stands against a taller unit's wall
  (it was a lone slab stub). Scan for stair runs that end in air to catch a regression.
- Road furniture is cleared 3 wide x 3 deep in front of every door.
- A shared plane between two buildings: the first building keeps it; faces against a taller
  neighbour are blind; hip roofs stop at taller neighbours.
- Pitched roofs share one routine (`pitched()`): hip and mansard measure the slope from the
  nearest edge in any direction, gable and gambrel only across the ridge, with a gable wall
  (role `gable`, default `wall_upper`) on each *open* end. A gable end against a taller
  neighbour gets no gable wall (the plane is the neighbour's), and the overhang past an end
  wall is pruned where the skirt lost its inner column, so it never floats. Gambrel/mansard
  rise 2 per step for `roof_steep` steps (stair over `roof_full`); give a gambrel a large
  `roof_steep` (4-5) and `roof_rise` (12-14) or the steep part stays inside the overhang.
  One ridge per roof region: an L-shaped region gets a single axis, so keep gabled
  buildings rectangular per height. Tests: `quarterchunk/tests/test_roofs.py`.
- A face over the building's own lower roof keeps its storey rows (a tower over a nave):
  the roof is laid after and flows round them.
- Panes / bars / fences / walls get their connections spelled out; bare slabs, axis blocks,
  leaves and lanterns get complete states (the renderer reports 0 unresolved).
- Thick columns (`piers="thick"`) are the exception to "outward pier over a road is dropped":
  they are kept, and the road leaves their plan columns out (see the thick column above).
- Outward decoration standing in another building's column yields only up to that
  building's own height: above it (a tower's cornices and thick columns above a lower hall,
  a sky bridge's wall above an obelisk) it is kept and stands on the neighbour's roof. A
  roof stops at another building's span as at a taller neighbour (`blocked()`).
- Checks (`report()` fails on any): every straight road row 7 wide; no road block off the road
  or on a building column; every door opens onto a floor with feet + head free; every unit
  reachable from a door through gates/open sides and flights; no bare ids. A 2x2 of road cells
  is reported as a plaza (its middle post is paved).

## Verified / not verified

- The (removed) demo district passed `report()`, decode and .nbt round-trips, `verify_suite.py`,
  `verify_golden.py` 7254/7254 and 0 unresolved render states; after the palettes went, all 8
  templates were rebuilt from a per-build block set with `report()` clean except the expected
  `qc_raw` (no flights, so a 2-storey `qc_raw` has an unreachable upper unit).
- The CLI twin rung of `check_build.py` cannot run on a whole district: it needs one spare
  1.19 block per modded state and the pool has 16 (a district easily carries 30+). Validate a smaller
  piece through it, or rely on the decode rung and say so.
- Not in game yet. `amendments:wall_lantern` draws as a stand-in offline; Rechiseled ids are
  swapped in the render twin (`plan.RENDER_SUB`) — declare both in a handover.
- Furniture is not a template: script it on top of the generated shell (interior-design skill).
