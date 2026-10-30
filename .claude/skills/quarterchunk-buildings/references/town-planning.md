# Planning a QC town on real terrain

Hard-won rules from completing the Cape Haven town plan (a QC town laid out on an
island with two natural terraces). Source: `~/Tools/worldedit/builds/cape_haven_plan.py`
and `CAPE_HAVEN_TOWN_PLAN.md`.

## Reading a player's marker layer

A player often sketches a plan as a flat layer of marker blocks at the floor plane
before building anything. Decode it before designing anything of your own:

* Extract the marker layer's block palette and group by **which lattice line each
  coordinate falls on**, not by eye. Print a histogram of `x % 8` and `z % 8` per
  block type — the residue tells you the intent instantly.
* Measured example: `smooth_stone` at `x % 8 == 0` / `z % 8 == 0` = **building walls**
  (a full QC cell is the building), and `chiseled_stone_bricks` at `x % 8 == 1` and
  `x % 8 == 7` = **street kerbs**, so the carriageway between them is **5 wide** with
  a 1-block kerb strip either side inside the cell's 7-block free interior.
* Markers are drawn *flat at the floor plane* over any terrain, including over open
  water. Do not read a marker's own y as its terrain level.
* Ask the player what the marker vocabulary means before designing on top of it, and
  ask for the deliverable's shape (plan doc / preview / pasteable schematic). One
  round of questions is far cheaper than a wrong layout.

## Two terraces and the storey grid

Natural terrain rarely lands on the lattice, but it often has terraces. Find the
terrace tops, and check whether they are a whole number of storeys apart:

* Cape Haven's terraces were y62 and y70 — **exactly 8 apart, one QC storey**. With
  paving one block proud of each (the player's existing plaza did this), the floor
  planes are y63 and y71, which share the residue `y % 8 == 7`. Two tiers, one
  system, no re-anchoring — the player's own y71 line-work was the upper town.
* Always express a tier as **floor plane + 1 = walk level**, and check the existing
  build's own convention (here: sidewalk/kerb at floor+1, as `stone_brick_wall`).
  Match the block the existing paving actually uses (`stone_bricks`, not `stone`).
* Levels that do NOT share a residue are legal — that is what a QC "complex" is,
  `(8x+a, 8y+b, 8z+c)` per axis — but prefer a shared residue when you can choose.

## Terrain grading: cut and fill, plot one below the street

Per cell inside a district, grade to that district's **solid plane** (`floor - 1`):

* natural surface above it -> clear `floor+1 .. natural+1` (store **explicit air**;
  WorldEdit `//paste` reproduces it and carves the cut).
* natural surface below it -> fill `natural+1 .. floor-1` with dirt.
* **plot** cells get their surface block one below the street plane; **street /
square / quay** cells get paving *at* the street plane. So a plot lawn sits 1 lower
  than the pavement and a building's own floor slab lands flush with the street.
* Budget the change and report it per district. A district that needs tens of
  thousands of fills is not "a little terrain change" — Cape Haven's southern islet
  needed ~22 000 fill blocks and was dropped back to nature for that reason. Aim for
  a few thousand total, and leave rock capes / islets the player named as nature
  strictly untouched.

## Stairs between terraces — the four traps

A tier change of 8 needs a **7-step flight**: steps at `floor-1 .. floor-7`, landing
on the lower tier's own paving (the 8th riser). Cut it into the **upper** cell.

1. **Direction.** For a flight exiting north (low neighbour at `z-8`), the top step is
   at `z = cz+6` and the bottom at the boundary column `z = cz`, i.e.
   `z = cz + 7 - i` for `i = 1..7` with `y = floor - i`. South: `z = cz + i`.
   West: `x = cx + 7 - i`. East: `x = cx + i`. Getting this backwards produces a
   flight that descends *away* from the drop.
2. **Dig the well.** The step blocks are written into a cell whose fill already goes
   up to `floor-1`, so each column needs `fill(y+1 .. floor, air)` — clearing only
   `y = floor` leaves every step buried in dirt. 5 blocks wide, centred on the cell.
3. **One flight per cell.** Two flights from the same 8x8 cell (e.g. the cell drops on
   both its north and west edges) carve through each other in the middle 5x5. Pick one
   edge — prefer the neighbour that is a street or quay, so the flight lands in the
   street and never in a building plot.
4. **Kerbs cross the well.** A street cell's own kerb runs along the same plane the
   flight passes through. Build the stairs **before** the kerbs, record the well
   columns, and skip any kerb whose column is in the well.

Verify a flight by dumping the topmost solid block per column along the run and
checking it is `floor-1, floor-2, ... floor-7` then the lower paving. A correct one
looks like: `y71 paving, y70, y69, y68, y67, y66, y65, y64, y63 paving`.

## Streets

* One cell per street, kerbs at the cell's local `+1` and `+7`.
* Decide `ns` / `ew` from whether the cell continues to a street neighbour on that
  axis, then: `ns and not ew` -> kerbs at `x+1, x+7`; `ew and not ns` -> kerbs at
  `z+1, z+7`; both -> **a crossroads, leave it open, no kerbs**; neither (an isolated
  paved cell) -> kerbs all round. Testing "is any neighbour a street" instead of
  matching the axis silently places no kerbs on a N-S street.
* Take the pitch from the player's own line-work. Cape Haven's was 3 cells N-S and 2
  cells E-W — blocks 16 wide by 8 deep, terraced pairs. That is legitimate; do not
  "fix" it to a square pitch without asking, but do flag it as a judgement call in
  the plan doc.

## Harbour on sea-level terrain

* Sea level `SL`. Quay deck at the lower tier's floor plane, quay wall dropping from
  the deck to below `SL`, parapet at `deck+1`, written **after** any basin dredge or
  the dredge overwrites it.
* Even out a shelf into a uniform berth (fill the seabed to a plane, water above) and
  leave the genuinely deep water alone as fairway and anchorage — that reuses both
  the "shallow" and "deep" areas a player points at instead of flattening them.
* Finger piers: deck at the quay's plane, oak-log piles every 8 blocks down to the
  basin floor, kerb-capped edges. Run them on the lattice.

## Verify with data, not with a render

Rendering a plan to PNG and asking a vision model whether it looks right produced
unreliable, contradictory readings three times — it hallucinated grid lines and
missed the structure. Cheap checks that actually caught bugs:

* dump the **topmost solid block per column** along a stair run, a kerb row, and the
  quay profile, and read the numbers;
* print the plan back at cell resolution from the plan data structure, so the map in
  the doc and the geometry in the schematic cannot drift apart;
* dump the built palette and compare it with the existing build's palette.

## Filling a marker plan with QC complexes (Cape Haven, `builds/cape_haven_qc_town.py`)

* **Read footprints per lattice edge, not per cell.** Count `smooth_stone` on each 7-block edge
  (end posts excluded) at the floor plane; >= 6 = drawn. A footprint = cells joined by undrawn
  edges; drawn edges *between* footprint cells are party walls, undrawn ones open hall bays.
  Count a rail pier on the edge as drawn. A player's line can sit one block inside the plane
  (z4119 for 4120) when it would otherwise overlap another storey's top plane — accept it.
* **A footprint can step across tiers**: lower-tier cells under upper-tier cells at the lip are
  one stacked complex (y63 unit, its ceiling = the y71 unit's floor). A lower hall's flat roof at
  the upper floor plane makes a terrace the upper units can open onto.
* **Road cells include stair cells** (>= 6 stair blocks in the storey above the plane). Doors need
  a standable cell outside (floor under, feet + head free); a railing fence there becomes a fence
  gate, declared as an outside change.
* **Ship one closed box per complex for a plain `//paste`.** `-a` cannot clear the grass out of a
  room. Copy every non-owned box cell from the *finished town* (save + all other complexes), not
  the raw save, or two overlapping boxes revert each other's walls depending on paste order; assert
  no two complexes claim a cell differently, and refuse to copy block-entity blocks.
* **Existing man-made blocks inside the volume (a stair flight landing through a plane) are kept**,
  never overwritten or cleared; open the face round them instead.
* **Cap roofs per column from what is built overhead** (one air gap under the rail deck), not with
  a global y limit — a tower away from the viaduct can rise freely.
* The render twin must include design blocks above the clip used to hide the rail deck, or a tower
  reads as open-topped.
