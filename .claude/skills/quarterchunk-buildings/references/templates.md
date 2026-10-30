# qckit — QC building and road templates

`~/Tools/worldedit/quarterchunk/qckit/` turns a QC build into **layout + choices** instead of
block-by-block placement: a character map of cells, one road style per road character, one
template + style (+ a few keywords) per building character. Worked example:
`builds/qckit_demo.py` (all 8 building templates and 2 road styles, 77 cells, 17,483 blocks,
checks OK, decode and .nbt round-trip identical).

```python
import sys; sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qckit import Plan
p = Plan("name", origin=(x0, floor_y, z0))   # world corner of cell (0,0); Othplein: x0,z0 %8==0, floor_y %8==6
p.map("""
    #########
    #AA#BB#C#
    #########
""")
p.road("#", "promenade")                      # or kerb_lane / garden_walk / plaza / catwalk
p.building("A", "hall", "othplein_stone", storeys=2, roof="flat")
p.building("B", "house", "academy", storeys=3, blocks={"glass": "create:framed_glass"})
p.building("C", "tower", "othplein_stone", storeys={(7, 1): 4})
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

Styles (`styles.BUILDING_STYLES`, ids measured in the save 2026-10-30): `qcsimple` (the app's
defaults), `othplein_stone` (y78-86), `othplein_industrial` (y94), `academy` (y118), `palace`.
Override any role with `blocks={...}`.

## What a QC road is made of (Othplein y126, re-read 2026-10-30)

The street there is 7 wide and reads, edge to edge,
`smooth_stone+hedge | glowstone tiles+glass-pane parapet | stone squares x3 | … mirrored`,
with `smooth_stone` + lantern posts in lane 1 and `smooth_stone` joints in lane 2 **every 8
blocks on z%8==0** (the transverse planes), and a stone-waves 3x3 with a glowstone centre at
the crossing. The other side of the same street is a grass + lavender bed with obsidian-pillar
posts. That is `promenade` and `garden_walk`; `kerb_lane` is the interior street of
QCSYSTEM.md; `plaza` and `catwalk` are the concrete and iron-catwalk levels.

The template addresses a road by **lane** = Chebyshev distance to the nearest non-road column
(1 at a building face, 4 on the axis), so profiles turn bends, wrap corner posts and meet at
tees with no hand-placed returns — the y126 crossing's L-shaped parapet corners fall out of it.
Style keys: `floor[lane]`, `joint[lane]` (on transverse planes), `over[lane]` (y1, continuous),
`post[lane]` (a column on the joint), `medallion`, `centre`.

The world's crossing also carries a 5x5 fountain; on a 9x9 QC crossing it would close the
3-wide body, so the templates keep crossings flush.

## What the planner does for you, and checks

- Outward decoration (cornice, sill, eave, outward pier) is dropped where it would land on a
  road below y4 or on a neighbour building; an outward pier over a road is dropped whole.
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

- Demo: `report()` OK, decode 17483/17483, .nbt 17483/17483, `verify_suite.py` ALL PASS,
  `verify_golden.py` 7254/7254, render resolution 0 unresolved, `vision cells --walk`: every
  unreachable pocket is outside (sills, cornice tops, attics under hip roofs).
- The CLI twin rung of `check_build.py` cannot run on a whole district: it needs one spare
  1.19 block per modded state and the pool has 16 (the demo carries 34). Validate a smaller
  piece through it, or rely on the decode rung and say so.
- Not in game yet. `amendments:wall_lantern` draws as a stand-in offline; Rechiseled ids are
  swapped in the render twin (`plan.RENDER_SUB`) — declare both in a handover.
- Furniture is not a template: script it on top of the generated shell (interior-design skill).
