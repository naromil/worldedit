# Cape Haven — completed town plan

Companion to `cape_haven_plan.py` in this folder. That script is the source of
truth: it reads the world read-only, builds the plan below, and writes
`cape_haven_town.schem` (WorldEdit) and `cape_haven_town.nbt` (vanilla structure /
Create cannon / Litematica).

```bash
cd ~/Tools/worldedit && python3 builds/cape_haven_plan.py
```

---

## 1. The lattice and the two terraces

Everything you had already laid down sits on one grid, so the town keeps it:

* **cells** — 8 blocks, origins at `x % 8 == 0`, `z % 8 == 0`
* **a building is one full cell** — the 9×9 QC space you described, sharing its
  boundary planes with its neighbours
* **a street is one cell** — kerbs on the cell's local `+1` and `+7` planes,
  leaving a **5-wide carriageway**. That is exactly the `chiseled_stone_bricks`
  you drew: `x = 8k+1` and `x = 8k+7` (or the same in z).

The island has two natural terraces exactly **one QC storey (8 blocks) apart**, and
that is the spine of the plan:

| | ground | floor slab | you walk at | who is here |
|---|---|---|---|---|
| **lower town** | y62 | **y63** | y64 | the flat: market, quays |
| **upper town** | y70 | **y71** | y72 | the rim: streets, houses |

Both floor planes are `y % 8 == 7` — same lattice residue, one storey apart. Your
`y71` line-work is the upper town's floor plane; the existing plaza's paving at
`y63` is the same system one storey down. Nothing needs re-aligning.

## 2. The plan

```
  ·  plot      S  street      □  market square      Q  quay
  capital = upper town (floor y71)      lower case = lower town (floor y63)

          624  632  640  648  656  664  672  680  688  696  704  712  720  728  736  744  752  760
cz 4024     .    .    .    .    .    .    s    □    □    s    □    □    s    .    .    .    .    .
cz 4032     .    .    .    .    .    .    s    s    s    s    s    s    s    .    .    .    .    .
cz 4040     ·    ·    ·    S    ·    ·    s    □    □    s    □    □    s    .    .    .    .    .
cz 4048     S    S    S    S    S    S    s    s    s    s    s    s    s    S    S    S    .    .
cz 4056     ·    ·    ·    S    ·    ·    s    □    □    s    □    □    s    □    ·    S    .    .
cz 4064     S    S    S    S    S    S    s    s    s    s    S    S    S    S    S    S    S    S
cz 4072     ·    ·    ·    S    ·    ·    s    ·    ·    s    ·    ·    S    ·    ·    S    ·    ·
cz 4080     .    .    .    .    .    .    s    s    s    s    S    S    S    S    S    S    S    S
cz 4088     .    .    .    .    .    .    q    q    q    q    ·    ·    S    ·    ·    S    ·    ·
cz 4096     .    .    .    .    .    .    q    q    q    q    .    .    .    ·    ·    S    ·    ·
cz 4104     .    .    .    .    .    .    .    .    .    .    .    .    .    ·    ·    S    ·    ·
cz 4112     .    .    .    .    .    .    .    .    .    .    .    .    .    ·    ·    S    .    .
```

### Districts

| district | tier | cells (origins, inclusive) | cells |
|---|---|---|---|
| **Market Flat** | lower y63 | cx 672..720 × cz 4024..4056 | 35 |
| **Quayside** | lower y63 | cx 672..696 × cz 4064..4096 | 20 |
| **South Ridge** | upper y71 | cx 704..744 × cz 4064..4088 | 12 |
| **Eastgate** | upper y71 | cx 728..744 × cz 4048..4112 | 27 |
| **Eastgate Quay** | upper y71 | cx 752..760 × cz 4064..4104 | 12 |
| **Westgate** | upper y71 | cx 624..664 × cz 4040..4072 | 30 |

**Deliberately left as nature** — exactly as you asked:

* the **northern headland**, cz 3988..4024 — the north stone capes, plus the rail
  turnaround already up there. Not graded, not paved.
* the **southern islet**, cz 4128..4167 — kept wild. It lies below y70 across most
  of its area; grading it would have meant ~22 000 blocks of fill, which is not
  "changing the terrain a little".

### Streets

Your grid, completed to its own pitch and carried across whichever tier each street
lands on:

* **north–south** street cells at `cx = 648, 672, 696, 720, 744` (3-cell pitch — all
  five were already in your line-work)
* **east–west** street cells at `cz = 4032, 4048, 4064, 4080` (2-cell pitch)
* plus the **quay road** along `cz 4088` and `cz 4096`, cx 672..696

Carriageway `minecraft:stone_bricks` — matching the paving you already used in the
plaza (1 796 blocks of it) — with `minecraft:stone_brick_wall` kerbs at `floor+1`,
which is the same block and height as the plaza's existing kerb at y64. Crossroads
are left open, with no kerbs across the junction.

### Stairs

The two terraces are one storey apart, so every crossing is a **7-step, 5-wide
flight cut into the upper terrace**, descending `y71 → y64` onto the lower paving
at `y63`. Each flight is cut 5 blocks wide, 7 deep, through the full fill, and the
cell's own kerb is interrupted where a flight passes it.

| at cell | edge | lands on |
|---|---|---|
| (664, 4048) | E | Westgate → Market Flat, E/W street cz4048 |
| (664, 4064) | E | Westgate → Market Flat, E/W street cz4064 |
| (704, 4064) | W | South Ridge → Quayside, N/S street cx696 |
| (704, 4080) | W | South Ridge → Quayside, N/S street cx696 |
| (720, 4064) | N | South Ridge → Market Flat, N/S street cx720 |
| (728, 4048) | W | Eastgate → Market Flat, N/S street cx720 |

One flight per street cell, and only where the landing is a street or quay — a
stair never drops into a building plot. If a cell touches more than one lower
street the busiest edge wins.

### Harbour (south)

* **Quay edge** — the flat's south row, cx 672..696 at cz 4096. Paved at y63.
* **Quay wall** — at `z = 4104`, `minecraft:stone_bricks` from y56 to y63, capped
  with a `stone_brick_wall` parapet at y64. It is written *after* the dredge, so the
  basin cannot swallow it.
* **Inner basin** — cx 664..696 × cz 4104..4136, dredged/filled to a uniform
  **berth depth: gravel at y58, water above**. The shallow shelf you mentioned is
  what gets evened out; the deep ground south-west of it is left alone as the
  **fairway and anchorage** (it is 12–21 blocks deep, plenty for anything).
* **Two finger piers**, 5 wide, from the quay at `z = 4105` out to `z = 4135`, decks
  at y63, oak-log piles every 8 blocks down to the basin floor, kerb-capped edges.

### Terrain shaping

Local cuts and fills only, inside the districts. Nothing outside them is touched.

| district | blocks cut | blocks filled |
|---|---|---|
| Market Flat | 1 493 | 43 |
| Quayside | 2 564 | 2 180 |
| South Ridge | 0 | 448 |
| Eastgate | 0 | 1 677 |
| Eastgate Quay | 0 | 1 750 |
| Westgate | 278 | 2 135 |
| **total** | **4 335** | **8 233** |

The cuts are the terrace tops that stick above the grade; the fills are the ragged
natural steps and the shallow shelf at the quay, levelled to a clean edge.

## 3. Pasting it

```
//schem load cape_haven_town
//paste
```

The schematic's design point is **(624, 51, 4024)** — its `min` corner lands exactly
at the position you paste at, so paste it there. Size 144 × 25 × 112, 29 582 blocks,
95 % air.

The `.nbt` is in `minecraft/schematics/` for the Create Schematicannon or Litematica.
**The schematic contains no buildings** — only the terrain grade, paving, kerbs,
stairs, quay and piers, so your own QC buildings drop straight onto the plots.

## 4. Where the buildings go

Plots fall out of the map above: every `·` cell is one 9×9 QC building space,
street-fronted. **40 plots total:**

| district | plots | streets | square | quay |
|---|---|---|---|---|
| Westgate | 15 | 15 | – | – |
| Eastgate | 11 | 15 | 1 | – |
| Eastgate Quay | 8 | 4 | – | – |
| South Ridge | 4 | 8 | – | – |
| Quayside | 2 | 10 | – | 8 |
| Market Flat | 0 | 23 | 12 | – |
| **total** | **40** | 75 | 13 | 8 |

* **Westgate** — 15 plots behind the two flights: the residential quarter.
* **Eastgate + Eastgate Quay** — 19 plots on the east rim, fronting the cx744 street
  and the east quay row.
* **Quayside** — 2 plots between the quay and the market, the warehouse row.
* **South Ridge** — 4 plots on the shelf above the harbour, looking south over it.
* **Market Flat** — no plots; it is the market square itself, crossed by two
  streets, with your existing plaza as its north half.


## 5. Known judgement calls

Things I decided, that you may want to overrule:

1. **The existing plaza is one 48×48 market square** (6×6 cells), and the streets
   cross it. If you would rather the square be whole, delete the street cells at
   `cx696` and `cz4048/4064` inside it.
2. **North headland and southern islet untouched.** If you want town there, say so
   and I will extend a district — the islet in particular would be a fine lookout.
3. **East–west pitch is 2 cells, north–south is 3.** That is what your line-work
   used, so blocks are 16 wide and 8 deep: terraced pairs facing their street. If
   you want square 2×2 blocks (16 × 16), move the E/W streets to an every-third
   cell pitch (`4032, 4056, 4080`) and the plan regenerates.
4. **One flight per tier crossing**, as described above.
