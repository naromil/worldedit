# Cape Haven — the QC town

Source: `builds/cape_haven_qc_town.py` (reads the save read-only, writes nine `.schem`).
Supersedes the earlier non-QC `cape_haven.py` town and the terrain-only `cape_haven_plan.py`:
this one builds on what the player has since laid down in the world.

```sh
python3 builds/cape_haven_qc_town.py                 # self-checks + all nine .schem + decode
QC_RENDER=1 python3 builds/cape_haven_qc_town.py     # whole-town render twin -> vision/out/
CAPE_QC=<name> python3 check_build.py builds/cape_haven_qc_town.py \
    --swap create: --swap amendments: --swap biomesoplenty: --swap thermal: \
    --swap supplementaries: --swap quark:
```

## What was already there (measured, not assumed)

* Lattice `x % 8 == 0`, `z % 8 == 0`; two graded terraces, ground y62 / y70, floor planes
  **y63 / y71** — one storey apart, both `y % 8 == 7`.
* **QC road cells**: slab carriageway, `chiseled_stone_bricks` kerbs at local 1 and 7.
  The wood marks the district — **birch** west and centre, **oak** south, **dark oak** along
  the rail. Stair cells join the tiers; the birch avenue at z4048 carries an oak-fence railing
  on both kerbs.
* **Building footprints in `smooth_stone`** on the floor plane: a ring per building and a line
  on each plane where one unit is walled off from the next. Several footprints step across both
  tiers at the southern lip (y63 units under y71 units), and a `smooth_stone` outline at **y87**
  marks the east quarter's roof plane.
* The rail viaduct (deck y94) with 3x3 smooth-stone piers on several plot corners; the AE2 base,
  nether portal and plaza — none of them inside any building box.

## The nine complexes

| file `cape_haven_qc_…` | tier | units | what |
|---|---|---|---|
| `westgate_house` | y71 | 1 cell × 2 storeys | house, birch frame, deepslate hip |
| `westgate_hall` | y71 | 3×3 × 2 + 2-storey tower on the centre | town hall: open hall with inner columns, glazed upper storey, clock tower |
| `westgate_terrace` | y71 | 3 cells × 2 | three houses on party walls |
| `market_row` | y71 | 3 cells × 2 | three shops, shopfronts north onto the plaza road |
| `south_inn` | y71 | L of 3 × 2 | three dwellings (inn), oak half-timber |
| `east_quarter` | y63 + y71 | tower 3 storeys, 4 houses × 2, 2×2 hall × 2 | smooth stone + dark oak; flat roof gardens on the y87 marker plane |
| `east_store_north` | y63 | 2×2 × 2 | warehouse by the rail, clerestory glazing |
| `east_store_south` | y63 | 2×2 × 2 | warehouse by the rail |
| `harbour` | y63 + y71 | quay hall 6×1, 2 lower units, 2×3 hall + 5 houses × 2 | quay hall with an arcade onto the jetty piles; its roof is a terrace at the upper-town level that the upper units open onto |

Every unit is a QC unit: log framework on all 12 edges (axis along the edge), 7×7 floor at
every storey plane, walls 1 thick on the boundary plane, party walls where the player drew a
divider (3×3 gate where a dwelling has no road door of its own), open bays with framework
pillar + `chiseled_stone_bricks` capitals where they did not, `amendments:wall_lantern` at
walk+6 centred on each walled face (a hanging lantern in bays with fewer than two walls),
`create:framed_glass` glazing in the plane, `stone_brick_stairs` coping and cornice.
Doors open onto the road cell beside them; a 7-step flight inside connects each storey.

### Thick column and cornice (2026-10-31, the lesson from `qc_brickworks`)

Every building wears QCSimple's thick column — 2 out from each exposed face at every vertical
edge, bay joints included, plus the corner diagonal — with a stone-brick row (`half=top`) one
out at every storey plane and a continuous cornice at the roof plane. Hip eaves start **two
out** and rise one per row. Each column top is the White Palace's stepped head: the 2-out layer
and the diagonal flush with the cornice, the 1-out layer one higher, the wall-plane axis one
higher again, the whole head lifted two under a hip so the roof meets its sides. Columns that
end under a storey (the east tower's south face under the y71 houses) step back with a stair
cap instead; every column starts on a plinth course (2 at street level, 1 on a roof/terrace).

| district | column | crown (head) | plinth | cap stair |
|---|---|---|---|---|
| west (birch) | `deepslate_bricks` | `polished_deepslate` | `cobbled_deepslate` | `deepslate_brick_stairs` |
| central (oak) | `polished_andesite` | `chiseled_stone_bricks` | `mossy_stone_bricks` | `polished_andesite_stairs` |
| east (dark oak) | `polished_basalt` | `polished_blackstone` | `blackstone` | `polished_blackstone_stairs` |
| harbour | `polished_diorite` | `calcite` | `mossy_cobblestone` | `polished_diorite_stairs` |

Why: each column contrasts the wall it stands on (the pier must read as a pier); the west's
dark stone picks up its deepslate roof, the east's basalt is never mistaken for the viaduct's
smooth-stone piers, the harbour's pale diorite reads sea-washed. The town hall alone carries a
`lantern` finial on each 1-out head (landmark). The row/cornice is `stone_brick_stairs` town-wide,
matching the coping.

**The road gives way** (as in qckit): 191 road blocks in the save are replaced by column feet —
93 `chiseled_stone_bricks` kerbs, 69 slabs of paving, 20 `smooth_stone` marker blocks and
9 `oak_fence` railing posts; no glowstone joint light is lost. A street narrows to 5 at a
joint, 3 where both sides have one. Columns are left out where they would hang over a drop,
stand in the harbour water, or hit a viaduct pier, a stair flight or another complex
(e.g. the quay's water-side corners). Where an upper-tier road block itself overhangs the lip,
a column stands on it as the road does (market_row, x695 z4081).

Roofs under the viaduct are capped one block of air below it (truncated hips); the town-hall
tower is not under the rail and goes to y109.

## Pasting — one per complex, plain `//paste`

Each box is *closed*: every cell the building does not own is copied from the finished town
(the save + the other eight complexes), so a **plain `//paste`** clears grass out of the rooms
and leaves roads, kerbs, piers and neighbours exactly as they are, in any order. No box
contains a block-entity block (checked). Stand on the anchor, then load and paste:

| complex | `/tp @s` |
|---|---|
| westgate_house | 636 72 4054 |
| westgate_hall | 673 72 4068 |
| westgate_terrace | 660 72 4087 |
| market_row | 700 72 4071 |
| south_inn | 708 72 4087 |
| east_quarter | 727 72 4084 |
| east_store_north | 751 64 4044 |
| east_store_south | 751 64 4060 |
| harbour | 732 72 4121 |

```
//schem load cape_haven_qc_<name>
//paste
```

## Changes outside the footprints (declared)

* An **oak fence gate** replaces one railing fence in front of the westgate house door
  (636, 72, 4055) — the avenue is railed and the house only fronts it.
* The quay hall's north face is left open (3×3) where the existing stair flight from the oak
  road lands through that plane; the flight itself is kept block for block.
* The y87 outline over the road column x728 (z4040–4072) is left as drawn — not built over.

## Judgement calls to overrule

1. Party wall vs open hall is read straight off the marker lines; unmarked multi-cell
   footprints became halls.
2. Storeys: 2 everywhere on the upper tier, 3 for the east tower (its roof meets the y87
   plane), 1 for the quay hall (its roof is the upper tier's terrace).
3. Interiors are finished empty shells (floor, light, stair, doors) — fit-out is a separate pass.

## Merged into three files

`builds/cape_haven_qc_merged.py` writes the same town as three plain-`//paste` files
(`cape_haven_qc_merged_<group>`, `.schem` + full-box `.nbt`). Each box is the union of its
members' boxes, filled from the finished town, so ground between the buildings is rewritten too.
Grouping is the smallest total volume with no block entity or rail track (y95) in any box; no
two-file grouping exists. Build from a copy of `region/` taken before the town is pasted.

| group | complexes | `/tp @s` | `.nbt` corner | size |
|---|---|---|---|---|
| `westgate` | hall, house | 673 72 4068 | 630 64 4054 | 45 × 47 × 29 |
| `midtown` | market row, terrace, inn | 700 72 4071 | 654 62 4070 | 69 × 33 × 37 |
| `east_harbour` | harbour, east quarter, both stores | 732 72 4121 | 719 50 4030 | 52 × 42 × 100 |
