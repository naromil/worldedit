# Terrain import and world snapshots

Part of the `minecraft-schematic-builder` skill: reading ground out of the save into a design, and
snapshotting a world box into a `.schem` to render a picture of it.

## Designing on the existing terrain (terrain import)

A schematic cannot "attach" to ground it is pasted on, so the ground is **read out of the
save and written into the file**: the paste then reproduces the hillside and the design is
fitted to the heights the scan returned. `builds/terrain_fit_demo.py` is the worked example.

- **Pick the site with `vision.py terrain`**, not from coordinates alone: a 250x250 heightmap
  render shows water, cliffs and tree cover in one look, and the probe that follows can then
  demand a window with a given fall (`3..6` blocks across a 21x21 site reads as a buildable
  slope; a 28-block range is a cliff or a built district).
- **Surface = topmost non-`air` block per column** from `worldscan.read_box`, skipping
  `water`/`ice`/`snow`. Every filter on block names must split off the property string first —
  the surface id is `minecraft:grass_block[snowy=false]`, so `== "minecraft:grass_block"`
  silently rejects the whole map and leaves only windows of bare stone.
- **Carry the surface plus ~3 blocks of subsoil, not the whole column.** Down to `y_min` is a
  third of the file in stone that the game already has; three blocks under the surface block
  is what stops the turf reading as a floating crust.
- **Force `volume=(min, max)`** so the file covers exactly the site box. `save()` writes every
  cell the model does not hold as air, so a plain `//paste` also clears whatever grew in the
  box since the design was drawn — no explicit air needed.
- **Excavate with `carve()` (pop), never `set(..., "air")`.** `check_build.py`'s decode step
  drops air, so explicitly stored air is reported `lost=N` and the gate FAILs on a file that is
  in fact correct (98 cells in the first attempt). Popping the cells produces identical
  `BlockData` and an empty diff.
- **Floor plane = the ground under the house's centre + 1**, and report both numbers: the
  uphill side is a cut of `max_surface - F + 1`, the downhill side a plinth of `F - min_surface`.
  A floor on the site's *highest* ground is a 6-block retaining wall; a floor on the mean gives
  a house half-buried on the uphill face, so the centre line is the readable compromise.
- **Paths follow the terrain by construction**: place the paving *at each column's own surface
  height*, and add a stair block where the drop to the next column is more than one. A path
  drawn at one y is a floating carpet on a slope.
- **Anchor in absolute world coordinates**: feed world coords in as the design space and set
  `origin_at` to a standable path/floor cell, so the handover is one `/tp @s x y z` line, then
  `//schem load` + `//paste`. Report `Offset` and the `/tp` line, not a relative instruction.
- In the render, expect `unsupported` to be large (here 483): the lowest terrain slice has
  nothing under it inside the volume, and plants sit on their own surface block. That is the
  slice's edge, not a broken design.

## Snapshotting a region of the world (a picture of what is already there)

The same import answers "show me this part of my world": `builds/worldsnap.py <name> x0 x1 z0 z1 y0 y1`
reads a world box, writes `config/worldedit/schematics/<name>.schem`, and `vision.py build --schem`
renders a picture of it. Read-only over the save; a 61x121x61 box (96,288 blocks, 440 states) reads
in under a second, and a box crossing region borders is safe because never-written neighbour
regions return `None`.

- **Save with `origin_at=(x0, y0, z0)`** so `Offset` is 0 and the printed span is the box's own
  size; the handover is `/tp @s x0 y0 z0` + `//schem load` + `//paste`. A plain `//paste`
  reproduces the snapshot (air included, so it clears the box first); `//paste -a` adds only the
  non-air blocks on top.
- **Prove the file, don't trust the writer**: `verify.decode()` it, drop `minecraft:air`, and
  require the non-air count to equal what `read_box` returned (30023/30023, 100938/100938,
  62427/62427 across three snapshots). A mismatch is palette or varint trouble, and it is the
  only check there is — `check_build.py` does not apply to world data, and the CLI's 1.19 registry
  cannot load the modded states anyway.
- **Quote the render's own approximation counts in the handover.** A natural landscape comes back
  `unrenderable=0 unresolved=0`; a Create/tech build reports thousands of `unrenderable`
  (framed glass, machines, casings drawn as stand-ins) and a handful of `unresolved`. Saying
  "0 missing" for terrain and "1,409 stand-ins" for the city is the difference between a picture
  and a claim that the picture is exact.
- `unsupported` in the thousands is normal for a snapshot, not a defect: the box's lowest terrain
  slice has nothing under it inside the volume, and every plant sits on its own surface block.
- A red-brown cut face flecked with pale specks is **granite + diorite**, not a texture bug —
  check the census before suspecting the renderer.
- Keep heightmap boxes squarish: `vision.py terrain` draws its legend block over the lower part
  of a wide, short map, so a 161x151-cell render hides the south of the area. Render two squarer
  boxes when the whole extent matters.
