# Running a whole-building fit-out as a script

Depth for the design pass of `minecraft-interior-design` §1 — the shape that produced Othplein's
fit-out: 1,501 blocks across 233 cells in eight buildings, every check green — the counts after the
offline render review (block states completed, floating lamps re-placed, the gas forecourt added).

## 1. Read the world once

```python
from qcsurvey import read_box, short
BL = read_box(scratch, X0, X1, Z0, Z1, Y0, Y1)   # {(x, y, z): "id[state=…]"}
WORLD = {p: short(v) for p, v in BL.items()}      # stateless ids, for comparison
PALETTE = set(WORLD.values())                     # proof of what the pack actually has
```

`read_box` returns only non-air blocks, so `WORLD.get(p) is None` means "air here" — the test
used for every placement and every probe. Derive per cell, from `WORLD`, never from an earlier
report: which sides are walled (`plane_solid(side)` = how many of that side's 8 boundary columns
are solid through local y1..y3; walled at >= 2), which columns of a side are doorways (air through
y1..y3), and which interior columns are standable.

## 2. Family kits

One dict per building, every id drawn from `PALETTE`: `counter`, `top`, `table`, `seat`, `stool`,
`shelf`, `cabinet`, `chest`, `barrel`, `crate`, `drawers`, `lamp`, `carpet`, `plant`, `pot`,
`bars`, `bed`, `sign`, plus that building's machines and its own workshop fittings. Seed the
shared small fittings (`crafting_table`, `cutting_board`, `basket`, `controller`, `hopper`,
`lectern`) into every kit with `setdefault`, so a recipe can never ask for a key a kit lacks —
that `KeyError` costs a run and reads as a design bug.

## 3. Recipe vocabulary

Each recipe takes a room handle (cell + kit) exposing `walls`, `reach` (standable columns joined
to an opening), `reserved` (doorway columns + the centre cross), and `line(side, dist, key)` /
`seat_line` / `counter(side, dist)` / `lamps` / `runner` / `mid(lx, lz, key)`.

| recipe | needs | places |
| --- | --- | --- |
| `counter` | 1 wall | counter row + queue seats; free-standing counter row when wallless |
| `office` | 1 wall | counter + 2 seats + cabinet/shelf on the next wall |
| `board` | – | central table block, top row, seats on all four sides |
| `desks` | – | two four-seat desk clusters (the academy motif) |
| `lib` | – | shelf columns in the centre + reading counters at the walls |
| `store` | – | barrel/chest/crate/drawers along the walls; crate corners when wallless |
| `machine` / `lab` | – | depot + press, tank, basin, nixie, gauge at the walls |
| `cell` / `brig` | 1 wall | bunks + a bars partition + a chest |
| `bunk` | 2 walls | bed rows + drawer run |
| `arm` | 2 walls | bars/rack rows + a weapon chest + a counter |
| `canteen` | – | two tables with seats each + a serving counter |
| `wait` | – | facing seat rows + a shelf; facing rows in the middle when wallless |
| `garden` | – | planter rows (counter + pot on top) + a bench + moss |
| `watch` | 1 wall | fence rail + a seat + a chest |
| `planter` | – | pot corners + a bench (terraces, roofs) |
| `workshop` | – | crafting table, cutting board, crate rows |
| `strong` | 3 walls | drawer walls + a barred inner cage |
| `pumps` | – | depot + tank islands, kiosk counter, barrels (gas station) |
| `lift` | – | runner + a corner pot + wall lamp only: the landing stays clear |
| `passage` | – | one lamp + runner, nothing in the walkway |

The whole-building lesson: **every recipe needs a wallless fallback**, because a QC building's
open bays and hall floors pass the filter with zero walls, and a recipe that only walks `walls`
silently places nothing.

## 4. Plan tables

`PLANS[(building, walk)]` = one recipe per furnishable cell of that storey, in `(k, i)` order —
the order the dry-run prints. Author them only after a dry run, and keep the list length equal to
the dry-run count; the cell filter (classes, wall counts, storeys) decides that count, so a table
authored from an earlier filter maps recipes onto the wrong cells.

## 5. Complete the block states before anything reads the file

A generated design must write **complete states**, not bare ids. A bare id matches no variant key:
`minecraft:smooth_stone_slab` has variants only under `type=…,waterlogged=…`, so the palette entry
resolves to nothing and the game picks a default the design never chose. In one 1,466-cell fit-out
466 cells were bare and 415 came back unresolved.

Complete each state from the pack's own blockstate file (`assets/<ns>/blockstates/<block>.json`, read
through the renderer's asset stack so pack overrides apply):

- `variants` form — the property names are the variant keys, e.g. `type=bottom,waterlogged=false`;
- `multipart` form — the file has no `variants` at all; the names are the union of the `when`
  conditions (`facing`, `flower_amount`, `slot_N_occupied`, `attachment`, …);
- fill every name the file needs — `type=bottom`, `waterlogged=false`, `hanging=false`, `open=false`,
  `axis=y`, `half=bottom`, `shape=straight`, `bottom=true`, `top=false`, `shape=plain`,
  `horizontal=single`, `double_face=floor`, `attachment=wall` — but **prefer a value the file itself
  lists**, and never overwrite a property the design set on purpose (a seat's `facing` is the seat
  looking at its counter, and a second completion pass must leave it alone);
- **aim the geometric ones from the cell**: a piece standing in the cell's own wall plane (local x or
  z at 0/7) faces *into* the room — local x0 → east, x7 → west, z0 → south, z7 → north;
- a lantern in the ceiling layer takes `hanging=true`, so it hangs from the slab above.

Then prove it: resolve every state through the pack's own stack and require zero unresolved. That is
the same resolver the renderer uses and the same file the paste palette carries, so one check covers
both, and it is the check that catches a whole class of block that a substring-comparison guard let
through.

## 6. Draw-time guards

One primitive, and every recipe goes through it:

```python
def put(cell, lx, ly, lz, bid):                  # local -> world
    if bid.split("[")[0] not in PALETTE and bid.split("[")[0] not in VANILLA_OK:
        SUBST[bid.split("[")[0]] += 1; return False      # never invent an id
    pos = cell.w(lx, ly, lz)
    if pos in PLACED or WORLD.get(pos) is not None:
        return False                                       # never overwrite the builder
    if ly >= 1 and not mounted(bid):                       # mounted: lamp, sconce, sign, carpet
        below = (pos[0], pos[1] - 1, pos[2])
        if PLACED.get(below) is None and WORLD.get(below) is None:
            return False                                   # a hole in the floor: leave it honest
    PLACED[pos] = bid; return True
```

Reserve, per room: the doorway columns one column in, and the **centre cross** (`lx == 4` or
`lz == 4`) — that cross is what keeps every open side enterable and gives the runner its line.
Let recipes place only in `reach`: the columns joined to an opening, which is also the mechanism
that keeps furniture out of a pocket the building's own geometry walled off.

Mounted ids — lamps, sconces, signs, carpet — are exempt from that support check, so their mount
must be verified separately, and the invariant comes from the world's own instances of the fixture,
not from taste. Measured across one city's 1,767 wall lanterns: every one sits in the wall column at
local y7 **and** every one has a solid block beside it along the wall (only 511 also have one
below) — the lamp hangs off the wall's own top course. A first pass that put them at local y6 with
nothing beside them left 71 of 84 floating, which no other check saw. So: search the face for a
column where such a neighbour exists, place there, and where the wall has no block at that height
**place no lamp** rather than a floating one. Audit it after the run — count the placed fixtures
with neither a block below nor a neighbour beside them, and require zero.

## 7. Checks, then repair

- **support** — every placed block has a world or design block below it (mounted ids exempt);
- **doorways** — no placed block in a doorway column at walking height;
- **walkability** — flood-fill each room's standable columns from its openings; carpets, thin
  plants and bottom slabs are passable; seed from open sides as well as doorway columns;
- **repair** — while a room's free columns are cut off, delete the solid block touching the
  pocket, whole column at a time, and re-check; report the count as auto-repair.

- **counts, per building per storey** — count the drawn pieces out of `design.json` and compare
  with the cells that were to be furnished. A room whose cells never entered the design set draws
  nothing, and no picture shows a room that was never drawn: one city's gas station came out with
  three blocks because its four wall-less forecourt bays had been filtered out as street. Query the
  file for the count; do not eyeball the render.

Distinguish a defect from the building's own rhythm: a pocket of one or two cells that the
*existing* geometry sealed is a note, not a failure — compare the reach with and without your
blocks and fail only on what your furniture lost.

## 8. Report and previews

- `design.json` — `[{x, y, z, block}]`, sorted: the paste-ready artifact.
- `plan.json` — `"i,j,k" -> (building, recipe)`: lets the report name each room's purpose.
- `FITOUT.md` — per building, per walk level, one line per cell: purpose, coordinates, walls, and
  every piece with a count.
- one preview PNG per walk level (the built city faint, new furniture coloured by class), plus a
  `zoom.py` render of one floor at ~16 px/block: walls at walking height, floor, ceiling beams,
  furniture by class. Check it with vision before handing over — it is what catches furniture
  reading as clutter, and it is the image the player can check fastest.
