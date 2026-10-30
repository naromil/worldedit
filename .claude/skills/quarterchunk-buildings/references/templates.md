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
import sys; sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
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
| row | `row` one outside every intermediate storey plane (stairs go `half=top`) |
| column | piers `dense` / `2x2`: outward quoin at convex corners, stops under the coping |
| wall | `plinth` ring under the lowest floor (only `qc_raw`) |

Plus the review rules: wall light at walk+6 centred on each walled face (centre light in open
bays), coping in the wall plane and roof eave one block proud, door on a road face, one stair
flight per storey change per connected group (7 steps along a wall + an 8th set into the floor
plane, so no jump), sills under windows.

Templates (`building.TEMPLATES`): `house` `shop` `hall` `office` `warehouse` `tower` `academy`
`qc_raw`. Any field is a keyword: `partition` open/rooms/walls, `facade[_ground|_top]`
blind/punched/tall/band/curtain/shopfront/clerestory, `roof` hip/flat/garden/none, `piers`,
`doors` one/every/[(cx,cz,side)], `door_width` 1/3, `lights`, `stairs`, `row`, `sills`,
`plinth`, `roof_rise`, `party={(cx,cz[,storey],side): "open"|"wall"|"gate"}`.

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

## What the planner does for you, and checks

- Outward decoration (cornice, sill, eave, outward pier) is dropped where it would land on a
  road below y4 or on a neighbour building; an outward pier over a road is dropped whole —
  only the pier's own blocks: the cornice / eave it stood in front of comes back (it used
  to take the whole column, leaving cornices short of the corner and roof eaves open at
  every corner of a `dense`/`2x2` building).
- Rows turn convex corners with an upside-down outer-corner stair on the diagonal; flat-roof
  parapets close inside corners of an L; a hip eave never stands against a taller unit's wall
  (it was a lone slab stub). Scan for stair runs that end in air to catch a regression.
- Road furniture is cleared 3 wide x 3 deep in front of every door.
- A shared plane between two buildings: the first building keeps it; faces against a taller
  neighbour are blind; hip roofs stop at taller neighbours.
- Panes / bars / fences / walls get their connections spelled out; bare slabs, axis blocks,
  leaves and lanterns get complete states (the renderer reports 0 unresolved).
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
