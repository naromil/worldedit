---
name: minecraft-interior-design
description: "Use when furnishing a Minecraft build's interior."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, interior, building, furniture, worldedit]
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, interior, building, furniture, worldedit]
    related_skills: [minecraft-schematic-builder]
---

# Designing a Minecraft interior

## When to Use

- The player points at a building they already put up and asks you to fit out the
  inside — one room, one storey, or the whole thing.
- Furniture, lighting, storage or a function (kitchen, study, bedchamber, entry hall)
  has to go into a shell whose walls, floors and staircase you must not change.
- The deliverable is a design the player will apply in game, not a new structure.

This is the **design** pass: what goes where. Encoding the result as `.schem`/`.nbt`, the
paste-anchor maths, the WorldEdit validation ladder and the overlay-vs-copy rule live in
the `minecraft-schematic-builder` skill — read that one for how to write and hand over the
file. Read this one before you draw a single block.

## 1. Measure the shell before you draw

Read the building out of the save; do not ask the player for its dimensions and do not
infer them from a screenshot. Region files are read-only, so copy the `.mca` files aside
first if the game is running. Per storey, establish:

- the outer **and interior** box — walls are frequently two blocks thick, so the room is
  much smaller than the silhouette; connected-component analysis over the building's own
  materials finds the true extent, where a bounding box of "anything nearby" does not;
- the floor level, and whether the floor is a full block or a `*_slab` (a `type=top` slab
  leaves the cell above it free — that one fact drives all the level arithmetic below);
- walking level, ceiling level, and the headroom between them;
- every stair, ladder and shaft bay, and whether the shaft is open to the sky (which
  decides whether it needs its own light);
- the existing furniture **and its cells** — you design around them, not through them;
- the existing light fixtures, per level. Lanterns hanging under a storey slab occupy the
  slab's cells one level below it; read them so a new lamp does not land on one;
- the **floor map** — which cells actually have a floor under them — and the **hook map** —
  which cells have a solid ceiling above with every cell beneath it clear. Derive both per
  storey. A clear patch of air is not a supportable patch: above a multi-storey atrium the
  storeys are bands of floor and lengths of open shaft, so a scan for "is this cell free"
  finds room for desks that have nothing to stand on and shelves with nothing to hang from.
- load the box **one column wider than the room on every closed side**, so the building's
  own walls land inside the dict you test against. A box cut exactly at the room's inner
  face holds no fabric at all, and every test of the form "is this cell against a wall /
  under a solid ceiling" then answers no on every cell without ever erroring — a whole run
  of piers silently not placed.

Take the design frame from the interior box with the box's **minimum** corner as the
origin. **The coordinate the player names is a locator inside the build, not the pasting
corner** — search outward from it, then hand back the corner you actually anchored to as
an explicit world triple.

A space quoted in grid units — QC, bays, chunk sections — is a count **per axis, in the
order the player names the axes**: "3 QC in x, 2 in z, 3 in y" gives an `8N+1` extent along
each axis independently (25 x 17 x 25 here), and the three numbers are not re-orderable. Snap
the box to the building's own grid and read the counts back to the player in their own axis
order before drawing: a bounding box of the surrounding build will not tell you which way the
deep axis runs, and a box built to the wrong shape is a full redo.

### Which cells need furniture, and what each one is for

A whole building, not one room, is the usual ask. Enumerate the cells first, with a purpose for
each, and get the list confirmed before drawing anything.

- **A cell needs a fit-out when its free interior holds no *fitting*** — no furniture, no
  machinery, no planting. Structure is not a fitting: walls, glass, floors, stairs, railings,
  girders, catwalks, tracks, roads, mass concrete or stone, `snow`, and the shell's own chiseled
  corners all leave a cell empty. A stricter "not one block inside" test misses exactly the cells
  the player means, because the shell decoration is what their unfurnished rooms carry.
- **A marker block is not a fitting.** An elevator call (`*_pressure_plate`), a sign or a button
  in an otherwise empty cell drops that cell out of a "has furniture" test without a sound.
  Classify fittings by item class and print what the filter excluded, so a misread is visible.
- **Never match fittings by loose substring**: `press` hits `heavy_weighted_pressure_plate`, so
  the marker cell reads as furnished. Match distinct item keywords or mod namespaces.
- **Extend to the whole building before designing.** The needs-a-fit-out set runs about two and a
  half times the bare set: the building's other cells hold a deck, a platform, a paved floor or
  one marker block. Delimit the building as *its plan columns x its storeys* — keep the cells
  matching its own material family, count how many storeys each plan column matches, and keep the
  columns matching most of them. A street crossing the box matches one or two storeys; the
  building's own columns match nearly all.
- **A paved floor is only a street outside a building.** Deciding by floor material alone
  ("paving family ⇒ street") drops the cells of any building whose own floor *is* paving: the
  state building's floor is `stone_crushed`, so twelve of its own bays read as street and were
  skipped. Inside a building's box, a paved cell with a wall on any side is a room; keep the
  street verdict for paved cells open on three or four sides, and for cells outside every box.
- **A room the player names may have no wall at all.** A forecourt, a platform apron, a loading
  yard is open on every side, so a filter keyed on walled sides — or on a class derived from them —
  drops its cells and the pass draws nothing there: one city's gas station came out with three
  blocks across four bays. Keep the named rooms' cell counts in the brief and check each one appears
  in the design set; when it does not, add an **explicit exception** for those cells by coordinate
  rather than loosening the class filter, which would start furnishing real streets.
- **A purpose is the player's intent, not data.** The neighbourhood tells you what the *building*
  does (the garden, rail yard or factory beside it), never what the room is for. Read the world's
  own place markers first — Xaero's `waypoints.txt` names every complex — then offer purposes as
  guesses with a stated confidence and ask for confirmation instead of designing on one: a state
  building reads like a gallery, a lab building like a lift bank.
- **Label every cell's class and keep the classes apart**: *room* (walled 3-4 sides), *bay of a
  hall* (2), *passage* (1), *hall floor* (0), plus circulation — streets, rail beds, stair
  flights, elevator landings. Furnishing a landing or a street is wasted work, and a passage is
  decorated at the wall only, never in the walkway.
- **Report shape that works**: one markdown file per pass, and per building the purpose, the
  extent (cells x/z, walk levels), a *plan by level* giving one function per storey, then one row
  per cell — stable handle (`b<bay>.r<row> @<walk>`), world x/z, floor/ceiling, the four walls
  with their door widths, what is inside now, and the class — plus one PNG check map per walk
  level with the cells highlighted. Deliver the identification, then wait for the check before
  drawing furniture. Reports live with the other build docs under `~/Tools/worldedit/builds/`.

### After the check: draw, do not re-identify

The player answers a report with corrections — *this* building is the state building, *that*
floor's stone-path cells are a gas station, leave the lava bay empty. Fold the corrections into
the quarter notes, then **draw**: the next thing wanted is the furniture, and a second
identification round is wasted work ("just design directly … design first"). Small misreadings
surface once the design is in front of them, which costs less than another survey.

Run the pass in this order, and keep the two reports separate:

1. print the ordered cell list per building per storey (a `--dry` mode) — the plan tables are
   authored *against* that order, and the order shifts whenever the cell filter changes;
2. one plan table per building: one recipe per cell of that storey, in `(row, bay)` order;
3. draw, check (§5), then auto-repair;
4. report the fit-out per cell — purpose, coordinates, every piece placed — and render one preview
   map per walk level plus a zoom of a single floor with walls at walking height, floor and
   furniture colour-coded by class. A whole-city overlay at one pixel per block is too
   low-contrast to judge; zoom to a building and scale it up.

Recipe vocabulary, plan-table construction, the draw-time guards and the repair loop:
`references/fitout-design-pass.md`.

The quarters of the player's Othplein city — names, material families, extents and their own
stated purposes: `references/othplein-quarters.md`.

## 2. Level arithmetic — a block at the walking level is a table

When the floor is a slab at walking level − 1:

| cell | reads as |
| --- | --- |
| walking − 1 | the floor |
| walking | a seat, or a table/counter whose top is one above |
| walking + 1 | what stands on the table — a candle, a basket, a potted plant |
| walking + 2 … ceiling − 1 | headroom |

Furniture written one level low vanishes into the floor; one level high floats and the
player reports it as floating. Derive walking, table and tabletop level from the saved
floor once and hold them in named constants; never re-derive them inline.

Seats are `*_stairs` at the walking level with the **backrest away from the table**, so a
seat along a table's long side faces the table. A hanging lantern wants a `chain` in the
cell under its anchor and the lantern with `hanging=true` under the chain.

**The 7x7 void is the generator's contract; a finished room may be 6 wide.** A hand-built wall
often stands in the cell's *own* local 0 or local 7 column, which leaves the usable interior at
local 1..6, and the wall lamp lives **in that wall column** at local y 7, centred on the face —
not out in the void. Probe both boundary columns of every side before placing: assuming local 7
is free puts counters inside the builder's wall, and assuming the lamp goes at local 1 hangs it a
block off the wall.

## 3. Hang new light the way the building hangs its own

Read the existing fixture idiom out of the save and copy its cell pattern — the same
hanging lantern under the same slab, the same sconce on the same kind of pier. A room lit
in a new idiom reads as a different room. Check each new fixture cell against the existing
ones first: landing on a light is both a buried lamp and a schematic collision.

Measure the idiom by offset, not by eye: group every furniture-class block in the box by its
cell (`x // 8`, `z // 8`) and print the most common **local** offsets per id. On the above-ground
Othplein city that gives the whole house idiom in one run — `amendments:wall_lantern` at
`(0|7, 7, 4)` and `(4, 7, 0|7)`: in the wall column, top layer, centred on the face; `lantern` at
`(0|7, 6, 0|7)`: corners under the ceiling; a counter's cloth at *walk + 1* in a row one column
in from a wall, running local 1..6; stools at `(2|6, ·, 2|4)` with the table between them; a
`bookshelf` column stacked in the cell centre `(4, 2..5, 4)`; `*_wall_sign` in the wall column at
walk + 1, centred; carpet on the centre line `(4, walk, ·)`; chests and barrels in the corners.
Copy those offsets and new furniture is indistinguishable from the builder's own.

Offsets are only half the idiom — a **mounted** fixture also needs a mount, and the mount is
measured, not chosen. Count what the world's own instances of that fixture actually touch: one
city's 1,767 wall lanterns all sit in the wall column at local y7 *and* every one has a solid block
beside it along the wall (only 511 also have one below) — the lamp hangs off the wall's own top
course. Place the lamp only where such a neighbour exists; where the wall has no block at that
height, place **no** lamp instead of a floating one, and audit the unsupported-fixture count to zero
after the run.

## 4. Know a mod block's shape before you place it

Validate every block id and state against the pack's real registry, and check the render
bounds of anything that must lie flat or stand on something — a legal state that renders
half a block out of its cell will clip a wall or hang in the air. The procedure, and which
mod-block categories are safe, is in `references/block-and-model-data.md`.

**Write the state complete, never a bare id.** A bare id matches no variant key —
`minecraft:smooth_stone_slab` has variants only under `type=…,waterlogged=…` — so the resolver finds
no geometry and the paste palette carries an entry the game may read differently; 466 of one
fit-out's 1,466 cells were bare. Complete each state from the pack's own `blockstates/<block>.json`
(variant keys, or the union of the `when` properties when the file is `multipart`), aim `facing`
from the cell — a piece in the cell's wall plane looks into the room — and finish by resolving every
state through the pack's own stack with zero unresolved. The completion recipe is in
`references/fitout-design-pass.md`.

## 5. Prove it before you hand it over

These checks catch the defects the player would otherwise find:

- **Support, as connectivity rather than per-cell.** A placed cell is anchored when the cell
  above or below it holds the building's own block (or one of yours); then require every
  placed cell to be 6-connected to an anchor through placed cells. This is the formulation
  that survives your own hangers — a shelf row held up by three chains, and a chain hung
  under a shelf, are both legal — where a per-cell "something in the cell below" test rejects
  them outright. Read one level below and one above the room box so the floor and the roof
  both count. What the player reports as "floating" is the orphan island this catches.
- **Assert against the maps, not against emptiness.** Test each element against the floor map
  or the hook map from §1 before drawing it, never against "is this cell free": hanging
  stock in a bay whose ceiling is open (an atrium, a stairwell, a glazed bay) has nothing to
  hang from, and a desk on a storey whose floor is only a bridge hangs over the void.
- **Passages.** Keep an explicit list of the cells you must walk through — every doorway at
  the walking level, plus the cells just inside and outside it — and fail if any furniture
  lands on one. This is the only thing between a good plan and a sealed room.
- **Walkability.** Flood-fill the free cells outward from the doorway at the walking level
  and require every part of the room to be reached. **Key the model by storey, not by
  column**: a `{(x, z): level}` dict filled with `setdefault` silently collapses every
  storey onto whichever level was tested first, so the upper-floor check quietly re-tests
  the ground floor and reports OK. Use `{storey: {(x, z): level}}`.
- **Narrow aisles.** Diff the walkable components before and after furniture, per storey,
  and print the cells of any piece that was cut off. A bay only three cells deep with a
  desk along each long wall has exactly one aisle: two seats in the same column plus any
  solid block in the next column seals the far end, and the 1-wide look of it reads as
 fine until the check names the island. Stagger the seats, or move the cases onto the walls.
 - **A building has its own nooks; do not chase them.** A free cell whose only free neighbour
 is one bay cell is a reveal inside the building's own pier or wall rhythm, not floor —
 columns three blocks thick have them every so often along a hall. Furniture set against
 that wall seals it, and the diff reports the same lost areas on every run however you
 rearrange. Accept a cut-off piece of one or two cells, print it as a note, and fail only
 on pieces of three or more, which are real rooms. Reshaping a good design to keep a
 one-cell groove reachable is work thrown away.
- **Journal every write, and fail on a duplicate.** Thread a counter through the drawing pass
  and refuse any cell drawn twice. Element loops overlap — a desk's flower pot landed exactly
  where an atrium chain descended — and the later write silently wins, so the element is
  simply absent from the file. No other assertion sees a dropped block.
- **Count what you drew, per building per storey.** Compare the pieces in the design file against
  the cells that were to be furnished. A room whose cells never entered the design set draws
  nothing, and no picture shows a room that was never drawn — one city's gas station had three
  blocks because its four wall-less bays had been filtered out before the drawing pass. Read the
  count out of the file; do not eyeball the render.
- **Check support as you draw, not afterwards.** Let the single draw primitive refuse a block
  whose cell below (world or design) is empty, and exempt only the mounted things — lamps,
  sconces, wall signs, carpet. Floating furniture then cannot be created, instead of being found
  later by a sweep and tracked back to a recipe.
- **Compare palette ids with the state stripped.** A palette map built from stateless ids never
  matches a stated block: `oak_stairs[facing=south,…]` is not `oak_stairs`, and a strict
  membership test silently refuses the write — every stated block in the design (all of the
  seats) vanished with no error and no report line. Compare `bid.split("[")[0]`, keep the state
  in the payload, and print every refusal with its id so a whole class cannot disappear quietly.
- **Carpets, thin plants and bottom slabs do not block a walk.** Counting them as obstacles makes
  your own runner split the room, and the walkability test then reports a sealed pocket that is
  not there. Treat `*_carpet`, `*_slab` and short plants as passable in the flood fill, and seed
  the fill from **every open side as well as every doorway column** — a cell with no wall on three
  sides has no doorway to seed from, and the check passes vacuously.
- **Repair what the aisle check finds.** Once a room is drawn, flood-fill from its openings and
  while anything is sealed off, delete the solid piece touching the pocket and re-check; a few
  removals beat re-designing the room. Delete the **whole column** — body and whatever stood on
  it — because dropping a counter's body leaves its top slab unsupported, which the support check
  then flags as a new defect. Report the removals as auto-repair, not as a clean pass.

## 6. Match the building, not the theme in the abstract

"Rustic and ancient" is a direction, not a palette. Take the real blocks from the shell —
the scan prints a block census — and let the mods that are actually installed supply the
soft furniture. Then keep it legible:

- one repeated use per room beats a set of different furniture;
- keep clearances: nothing within a couple of cells of a doorway, a stair bay or a light
  fixture;
- keep semantic roles in the build palette (`"barrel"`, `"cab"`, `"seat"`) so the room can
  be re-skinned without touching the geometry.

## 7. Handover

Report the paste corner as an explicit world coordinate, say which application the file
expects (a sparse overlay must not be applied with a plain `//paste`), and list what you
deliberately left alone because the building already had it.

If you copy the generating pipeline next to the artifacts so a later session can rebuild them, make
the copies' paths **self-relative** first — they no longer sit in the scratch directory they were
written in, and one that still reads a prunable path silently stops reproducing — then re-run them
from the copy against the shipped design file. A snapshot that regenerates an older design is worse
than no snapshot.
