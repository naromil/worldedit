# Building into an existing room

Part of the `minecraft-schematic-builder` skill: measuring a room from the save, the rules for a
full interior that reproduces the room, and the inverted rules for a Create overlay that leaves it alone.

## Building an interior inside an existing room

Measure the room from the save instead of asking — `worldscan.py` reads Anvil
regions read-only:

```
python3 worldscan.py <region_dir> <center_x> <center_z> <y_min> <y_max> [radius]
```

It prints the block-type census, the free-space bounding box per level (flood fill,
so window bays/walls show up as leaks) and per-level slices. Copy the `.mca` files
somewhere else first if the game is running.

`read_box(region_dir, x0, x1, z0, z1, y0, y1)` is the importable half: it returns
`({(x,y,z): "minecraft:name[key=val]"}, Counter(name))` and is the probe every build
script in `builds/` starts with. Region files that exist but were never written
(0 bytes / a truncated 4 KiB header, which is most of a fresh world's `region/`) used
to raise `IndexError` from `chunk_nbt`; they now return `None` like an absent one, so
scanning a box whose extent is unknown is safe. Other dimensions are separate trees —
the Nether and End in `DIM-1/region`, `DIM1/region`, modded ones under
`dimensions/<ns>/<path>/region/` — so point the scan at the dimension being built in.

Rules that saved a rebuild on the Above and Beyond hall:

- **Copy the room's own blocks inside your region verbatim out of the save** and
  include them, so a plain `//paste` reproduces them instead of erasing them. The
  other likely mistake is the reverse: a schematic whose region is smaller than the
  room (bounds only cover painted cells) — pass `volume=(min, max)` to `save()` so
  the file covers the whole room box, aisles included.
- **Flood-fill the floor for walkability** before shipping (see `reachable()` in
  `builds/library_above_and_beyond.py`). A bookcase row spanning the room's full
  depth walled off the window aisle: present in the plan, unreachable in game.
- **Chains have no collision in game, so they cannot block a passage.** Model the
  walk level as standable = feet and head cells free and the cell below solid, and
  count only *solid* blocks as obstacles — a model that treats your own chains as
  blockers reports dams that do not exist.
- **Compare partitions, not component counts.** A walkable area can come out still
  one piece *numerically* while its cells have been re-cut into different pieces;
  equal counts prove nothing. The test: for each area the building lets the player
  walk, its cells that remain standable must still form **one** piece — report it
  as `storey dy 1: a desk or chair dams a walkable area — 247 floor cells now in
  2 unreachable pieces`. Run it per storey, and prove the check is not vacuous by
  feeding it the layout that already failed.
- **A desk across a bay is a dam waiting to happen**: five cells of a seven-wide
  bay plus a chair either side, and the pocket behind it is walled off unless that
  bay has a second way round. Pick floor furniture only from spots a walkability
  search has proved keep every area connected — never from the bay centre alone —
  and keep the storey's through-rows empty.
- **Where the floor is a narrow bridge, hang the furniture instead.** The upper
  storeys of an atrium have floor in one band only, so a standing desk anywhere in
  it dams the corridor. A tabletop on chains with its feet two blocks above the
  walk level (feet `dy`, head `dy+1`, tabletop `dy+2`) leaves the floor untouched
  and cannot block anything — and reads better in a build whose whole idea is that
  things float.
- Alignment comes from the room's own rhythm: wall pillars, sill bands, existing
  light fixtures. Reuse its materials (this hall is sandstone/cut_sandstone floor,
  red_sandstone walls, `redstone_lamp` on `redstone_block`).
- Keep anything the room already has clear: bridge decks, railings, columns, above
  the deck. Assert it (`self_check()`), don't eyeball it.
- Directional blocks: `lectern` and `chiseled_bookshelf` `facing` = the side the
  front opens toward *for the reader/placer*; stairs `facing` = direction of ascent
  (so a chair's backrest is opposite the table). Verify from the game's own
  `assets/minecraft/blockstates/*.json`, not from intuition.

## Extending an existing interior as a Create overlay — leave air, don't copy

When the player says the build will be applied with Create's schematicannon (or
that "the mod can resolve conflicts"), the rule inverts: **do not copy the room's
own blocks in**. Draw only the new furniture and leave every cell the room
already occupies as air; the cannon places blocks on top instead of replacing
them. This is also what makes a plain WorldEdit paste wrong here — spell out
`//paste -a` (or "use the cannon") when handing the file over.

- Do the exclusion **inside `build()`**, not in `main()`. `check_build.py` re-runs
  `mod.build()` through `save_schematic()` to write the shipped file, so a skip
  applied only in `main()` is silently reverted: the gate passes, and the file on
  disk regains the collisions it was supposed to leave alone. Keep a
  `build_design()` (pure drawing) plus `build()` (drawing minus existing) split if
  you still want to report what got skipped.
- Verify the shipped artifact, not the model: read the `.nbt` back with
  `verify.decode_structure()` and intersect its positions with `worldscan.read_box()`
  of the same box — expect **0** collisions.
- Keep the ceiling/light band of the room below clear. In this hall the level
  under the new gallery floor (world y 126) holds the library's standing lanterns
  on the bookcase cornices and the bridge deck, so new floor beams have to step
  around those cells (a beam row landing on a lantern both buries the light and
  collides); pick beam rows from the room's own bay rhythm instead.
- A new floor slab belongs at the level that leaves the existing light fixtures
  just under it: y 127 here, so the library's lanterns at y 126 stay lit into the
  room and the kerbs at y 127 read as the gallery's curb. A slab at y 126 buries
  those lanterns inside the ceiling and darkens the room below.
- A new floor does not have to be a full slab. Covering a tall hall flattens the
  room below, and the player notices: pierce the new deck into light wells that
  leave the room's height and light intact. Two rules make the result safe and
  walkable: keep an **unbroken one-wide lip** along any edge the player already
  crosses (here the bridge kerbs), so stepping over that edge always lands on
  floor rather than into a hole; and add cross-walks on the room's own bay
  rhythm to tie the lip back to the furniture side. Put the wells between the
  furniture and the lip, and check the wells do not undercut anything — a
  bookcase island one column off the well edge stays supported only if the well
  stops short of it.
- The player sees furniture errors the model cannot: **plant blocks must stand on
  something** (a pot in mid-air, or a pot with no plant, is the classic tell).
  `potted_*` is the whole pot+plant block; a bare `minecraft:flower_pot` is an
  empty pot, so never place one. Assert both in `self_check()`: for every placed
  block the cell below must hold one of your blocks or one of the room's own
  (read one level above the room box too, so a chain can hang from the roof),
  and chains/hanging lanterns must have support *above*. This catches exactly
  what a player reports as "floating".
- Be conservative about what "the stairs" means: a stair-shaped chair (the
  room's own `seat()` idiom, `*_stairs` with a `facing`) is furniture, but a
  flight of stairs is a feature — if the player says there is no need for stairs,
  drop the flight, keep the chairs, and say so when handing over.
- **The chair rule, confirmed against the hall's own furniture**: a stair seat's
  `facing` is the side its *backrest* is on, i.e. the side away from the desk. The
  library's seats read `facing=east` at x -113 with the desk at x -115..-114, so
  facing points away from the table. Get this inverted and every chair in the room
  faces the wrong way — check one existing seat pair in the save before writing the
  seat helper, and reuse the same helper for every seat in the build.
- **A water source must be walled in at its own level**, not just have a floor:
  a source in a 1-wide trough flows out sideways and floods the room below. Build
  troughs with rims on all four sides at the source's own y, and assert it — for
  each water block, every horizontal neighbour must be one of your blocks or the
  room's own. Water is fine mid-build: the schematic carries `minecraft:water[level=0]`.
- **The design origin has to be the box's minimum corner.** The tooling maps
  `design = world - (X0,Y0,Z0)` and every box/collision test is `0 <= i < size`, so
  if you set the origin to a mid-room anchor and write furniture in the *other*
  build's frame, every block reads as "outside the room box" — the whole design
  fails at once. Fix the origin, then shift the literals (here by -15 in z).
- A room sized in **quarterchunk units (QC)** — 9x9x9 outer, 7x7x7 interior — reads
  as N bays by M rows with one-thick dividers and shared corner piers; measure the
  piers and the divider row and you get the grid, then the count of *open* cells
  (minus any stairwell) is the number of spaces the player quoted. The full rule
  set — the nine components, the wall/gate flags, the 13-block footprint — and
  `~/Tools/worldedit/quarterchunk/qcmodel.py`, a port of those rules that is verified against
  QCSimple's golden baseline, live in the `quarterchunk-buildings` skill.
- **Measure a wall's openings at the walking level only.** A tall hall's south wall
  can be solid at floor level while its arches start one block up, so a profile read
  at y2 invents doorways nobody can walk through and misses the real passage. Read
  y-1 (floor), y0 (feet), then up: `worldscan.read_box` of the wall column per level.
  Two consequences: count only walk-throughs when deciding what to keep clear, and a
  side arcade that opens over a stairwell has *no floor inside it* — it is a window,
  not a passage, so it must not be in the "keep clear" list (it would fail its own
  check).
- **When the player says a room "feels noisy" or asks for symmetry, take the axis from
  the building, not from taste.** Here the wall openings were already symmetric about
  design x 11 — two door pairs plus the centre — so mirroring one motif about that axis
  is what reads as orderly. Draw the west motif, draw its mirror at `2*axis - x`, and
  give the mirror its own detail cell (a `flip` flag on the motif helper) when the
  lantern/seat sits on one of a 2-wide table's cells; without that the two halves come
  out subtly different. Then keep the count low and the clearance high: no furniture
  within three cells of any arcade, and one repeated use per bay beats a set of
  different furniture.
- Measure the whole structure before designing, and say so in the handover: this
  hall's south room, undercroft, roof terrace, pool court and north loggia were
  already furnished, so the only bare interior was the hall's upper level.
