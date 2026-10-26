# The White Palace — Create: Above & Beyond, Minecraft 1.20.1

A recurring build, done one section at a time. Knowing the palace's own grid and idiom
turns "measure everything from scratch" into "read the nearest cell and snap to it".

Tooling lives in `~/Tools/worldedit/`: `worldscan.read_box(region_dir, xmin, xmax, zmin,
zmax, ymin, ymax) -> ({world (x,y,z): state}, Counter)` reads the save read-only, and
`schemgen.Build/save/save_structure` writes the two files. One script per section in
`builds/` (`wp_throne_room.py`, `white_palace_studies.py`, `wp_chancery.py`), each carrying
its own measured geometry, kit, self-check, text plan and anchor report. Region file:
`saves/Above and Beyond/region/r.-1.0.mca` — copy it aside first if the game is running.

## The grid

- **QC pitch 8, offset 4.** Cell interiors are **7 x 7, centred on x ≡ 4 and z ≡ 4
  (mod 8)**; the wall and divider lines are the cells where x ≡ 0 or z ≡ 0 (mod 8). Cell
  (i, j) interior = x 4+8i‑3 … 4+8i+3, z 4+8j‑3 … 4+8j+3.
- A section quoted as **N x M x K QC** is 8N+1 by 8M+1 blocks in x/z, and K seven-block
  floor-to-ceiling bands in y. The palace sets walking level on dy 1 and dy 9 above a floor
  slab on dy 0, ceiling dy 8 and 16 (world y −56 → −40 for the storey pair).
- **A "1x3x1 cell" room is 5 x 21 usable cells, not 7 x 23.** The palace's own jacaranda
  log-and-fence screens occupy the cells at dx C±3 through the full height of every room,
  and only open out to 7 wide on the wall rows (z ≡ 4 mod 8) — those are two wall openings
  punched through each room, not extra floor. Draw the body as dx C‑2 … C+2.
- Each room opens south through a **3-wide doorway** in the wall band z ≡ 0 (mod 8), and the
  palace lights it as described below. Read the free-run widths at the walking level per
  z row rather than trusting the nominal cell size; that is what finds the screens, the
  doorways and the 7-wide openings.

## The light is already there — do not add any of your own

Sea lanterns sit **inside the walls at walk+5**: at (x ≡ 0 mod 8, z ≡ 4 mod 8) and
(x ≡ 4 mod 8, z ≡ 0 mod 8) — on the room centre line in the z-walls and on the x-wall lines.
Every room already has its own. **Add no light of your own, and no sea lanterns in a
passage** — the player's rule, after a section that decorated them with pier-and-lantern
stations: *"place other decorations than sea lantern in the passages."* The passage needs
decoration, not illumination:

- **benches**: `minecraft:quartz_stairs` on a ledge, back to the wall, facing the walkway
  (`facing=south` on the north ledge, `facing=north` on the south ledge);
- **pedestals**: `minecraft:quartz_pillar[axis=y]` carrying `biomesoplenty:potted_white_lavender`
  or a `minecraft:white_candle[candles=1,lit=true,waterlogged=false]`;
- alternate the two along the ledges on the palace's own half-cell rhythm (`dx ≡ 2` and
  `dx ≡ 6` mod 8), so the 3-deep walkway between them stays clear, no station lands in a
  doorway column, and none touches the stairwell.

The palace's other light idiom is a `chiseled_quartz_block` pedestal with
`biomesoplenty:potted_white_lavender` on top (the throne room has five); it reads as entrance
furniture rather than as a lamp.

## Vocabulary

Shell: `smooth_quartz`, `quartz_pillar`, `quartz_bricks`, `quartz_block`,
`chiseled_quartz_block`, `obsidian`, `quartz_stairs`, `quartz_slab`, `white_stained_glass_pane`.
Jacaranda: `stripped_jacaranda_log`, `jacaranda_fence`, `jacaranda_slab/stairs`. The pack
ships Another Furniture (its `white_sofa`, `white_stool`, `white_curtain`, `white_lamp`) and
EveryCompat generates the jacaranda AF/FD/Q variants — see `block-and-model-data.md` for
their states. Palace furniture also uses
`everycomp:q/biomesoplenty/jacaranda_chest`,
`projectred_illumination:white_inverted_illumar_lamp[lit=true]` (the desk lamp) and
`biomesoplenty:potted_white_lavender` on a chiseled-quartz pedestal.

## The neighbours, so a new section reads as its own room type

- **West of the chancery (x ≤ −136): the storage wing** — its rooms are stacked with
  jacaranda chests at the walking level and at walking+1, two tiers, on the walls.
- **South of the chancery (z ≥ 296): the throne room** — carpet runner, pendants on chains,
  planter pedestals; 5 x 4 x 2 QC.
- **The studies wing** sits east of x −184 / z 304, south of the floating library.

## The chancery — the chancellor's section, north of the throne room

x −136…−88, z 264…296, y −56…−40 = 6 x 4 x 2 QC, its south edge the throne room's north
wall. Script `builds/wp_chancery.py`, 448 blocks, both files verified cell-for-cell.

- **twelve rooms, six to a storey**: body dx C‑2…C+2 x dz 2…22 for C = 4 12 20 28 36 44, the
  six columns of the space. Three furniture runs per room (dz 2…6, 10…14, 18…22) because the
  palace's own screens and their 7-wide openings at dz 8 / dz 16 cut it into three bays.
- **the doorway the palace leaves is 3 wide and 4 tall**: open at dz 24 (world z 288 against
  the room's own wall band dz 23…25), a `chiseled_quartz_block` lintel at walk+4 and a sea
  lantern above it at walk+5, on both storeys. Hang a door in it: `minecraft:quartz_bricks`
  jambs at C±1 through the four cells, a chiseled keystone over the door, and
  `biomesoplenty:jacaranda_door[facing=north,half=lower|upper,hinge=left,open=false,powered=false]`
  in the middle two cells. Leave dz 23 and dz 25 clear so it opens both ways.
- **a room is a chamber, not a stack**: white bed (head to the north wall, chest of drawers
  at its foot), chest and pedestal planter, a jacaranda desk under `create:white_table_cloth`
  with a lectern and chair on the east wall, a filing cabinet and strongbox on the west, a
  cabinet + drawer wardrobe and a `white_sofa` by the door. **No book cases and no illumar
  lamps** — the player's rule: *"do not overuse bookshelves and illumar lamp except for
  libraries."* The palace's in-wall lanterns light the rooms; a chancery is not a library.
- **the two ledges of each passage** (dz 26 and dz 30) take the bench/pedestal stations above;
  the walkway dz 27…29 stays clear; the stairwell dx 31…40 x dz 25…31 is never built in.
- the table cloth sits **on the walking level + 1** over the desktop, because an AF tabletop
  renders only at y 13…16 of its own cell.

## Deliverable convention

The schematic is a **sparse overlay**: copy nothing the palace already has, so a WorldEdit
paste must be `//paste -a` and the .nbt must be saved with air omitted (Create's
schematicannon and Litematica both then leave existing blocks alone). Anchor the .schem at a
cell a player can stand in at a walking level — never the box corner, which sits inside a
wall — and report the design corner as an explicit world triple plus one check block
("the pier at design (2,9,26) lands at world (−134,−47,290)").

## The emperor's abode and the throne room's connecting ambulatory (measured)

South of the throne room's body the palace repeats its rhythm in **z**, not x:

- Wall lines at x −128 / −120 / −104 / −96 and at **z 336 / 344 / 352**. Four bays:
  **B x −126..−122** (5 wide), **C x −118..−106** (13 wide — the throne's own axis),
  **D x −102..−98** (5 wide), then the great chamber x −126..−98 south of the cross-wall
  z 343..345, which the palace pierces with its own 7-wide door at x −104..−98.
- The north range is crossed by the palace's own **open arch row z 339..341** — the
  through-route of the whole range. Keep it clear and furnish the rows either side.
- **The bays are not bare.** The palace has already fitted them with rings of four
  `quartz_stairs` seats facing outward around a colonnade pier: at (x −112, z 335..337) in
  bay C, and around the three great-chamber piers x −120 / −112 / −104 in the band
  z 351..353. Furnish **symmetric about** a ring; never sit a table where a seat already is.
- Reserve free cells: the pier columns carry 1-wide reveals at z 336 whose only free
  neighbour is a single bay cell (x −121 and −105 among them). They are the one-cell
  nooks the walkability diff will name — not defects.
- **Ambulatory** = the north-south passage in the easternmost bay: walk x −94..−90, ledges
  −94 and −90, wall lines −95 and −89, running z 297..361 (and on north through the
  palace's wall at z 296 into the north wing). It is the only way from the throne room
  into the abode (the throne room's east door at z 307..309), opening west into the abode
  at z 336, z 339..341 and z 347..349; the palace pinches it to three wide at
  z 311..313, 319..321 and 327..329. Decorate it with the passage idiom at z 310 / 318 /
  326 / 334 / 342 / 350 / 358 and white lavender between the piers.

### The abode's four rooms — the owner's own zoning (get this right first)

The abode is 4 x 4 QC: bays B (x −126..−122, one QC), C (x −118..−106, two QC, on the
throne's axis), D (x −102..−98, one QC), and the great hall south of the cross-wall.
The player divides it like this, and furniture placed against that zoning — not against a
plan of your own — is what reads right:

| area | extent | what it is |
| --- | --- | --- |
| **closet** | bay B, z 330..342 (1 x 2 QC) | the wardrobe: presses down the west wall, linen press and robe chest across the aisle, the stool he dresses at |
| **bedroom** | bay C, z 330..342 (2 x 2 QC) | the bedchamber: bed on the pier axis under curtains, bedside tables lit, reading wall + writing desk, chaise, carpet at the foot |
| **entrance** | bay D, z 330..350 (1 x 3 QC — 5 x 21 usable, and it runs through the cross-wall's own door) | where the ambulatory lands: console with a `service_bell`, runner, two seats, pedestals in the vestibule |
| **the rest** | the great hall, z 346..358 | the board with a chair at every place, the palace's three seat rings, the lounging half south |

### Two rules the player has already corrected once

- **Do not overuse the sea lantern.** The palace lights its own storeys; the pier idiom's
  lantern belongs only on piers that stand at a **doorway** (two here, not fourteen).
  A lantern every eight blocks is a pier repeated, not light.
- **Name every area and its function before placing a block.** Furniture that is merely
  plausible — a bed in the bay that is the wardrobe, seats scattered in a hall — reads as
  casual, and the abode is meant to be the emperor's own apartments.
