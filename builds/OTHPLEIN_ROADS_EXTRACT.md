# Othplein — the road system of storeys 7–9, extracted

Read out of `saves/Above and Beyond` on 2026-10-24 with
`builds/othplein_roads_extract.py` (read-only over the save, region `r.-1.0.mca`).

**What "a road" means here** — the `roadscan.py` definition, unchanged: a lattice cell
whose floor plane is **≥ 40 of 81** blocks in the paving family and which is **walled on
at most two** of its four sides. A cell walled on three sides is a room with a paved floor
and stays behind with the buildings.

| storey | floor y | street cells | blocks | distinct states |
|---|---|---|---|---|
| 7 | 110 | 43 | 5,702 | 239 |
| 8 | 118 | 25 | 2,826 | 136 |
| 9 | 126 | 56 | 6,005 | 201 |
| **stacked y110–133** | | **124 cell-storeys** | **14,533** | **386** |

Extent: x −200…−64, z 248…376 (137 x 129 cells, 24 blocks tall for the stack). Only 3–4 %
of that box is built — the rest is air, because the buildings are not in the file.

## Files (instance `config/worldedit/schematics/`)

| file | size | anchor |
|---|---|---|
| `othplein_roads_fl7-9.schem` | 137 x 24 x 129 | `/tp @s -200 110 248` |
| `othplein_roads_fl7_y110.schem` | 137 x 8 x 129 | `/tp @s -200 110 248` |
| `othplein_roads_fl8_y118.schem` | 137 x 8 x 129 | `/tp @s -200 118 248` |
| `othplein_roads_fl9_y126.schem` | 137 x 8 x 129 | `/tp @s -200 126 248` |

`Offset` is 0 on all four, so the handover is one teleport, `//schem load <name>`,
`//paste -a`. **`-a` matters**: the file's volume covers the whole box, so a plain
`//paste` would clear every building that stands in it.

Every file was decoded back with `verify.decode()` and compared block for block with what
was read from the save: **identical, 5,702 / 2,826 / 6,005 / 14,533**. The WorldEdit CLI
cannot load a 1.20.1 file (its registries stop at 1.19) and the pack's blocks are modded,
so the decode round-trip is the strongest check available without an in-game paste.

## Scope decisions

- The whole **9x9 footprint** of a street cell is carried for that storey, local y0..7.
  A street has no ceiling of its own — the storey above is its ceiling — so nothing above
  y7 of a cell belongs to it.
- The **shared boundary plane comes along**. It is one block thick and holds the pier, the
  raised kerb course and, where a building fronts the street, that building's wall face.
  Removing it would shave a block off every street and delete the kerbs, which are the road.
  Nothing of a building's interior or of its 3-deep outward skin is in the files.
- Garden and plaza cells qualify (a plaza is a paved surface with no walls); cells that are
  only partly paved fall out as `b` (built + paved), which is most of a room with a paved floor.

## Render (`~/Tools/worldedit/vision/`)

- `out/oth_roads_stack_se_legible.png` + three `out/oth_roads_plan_fl*_legible.png`,
  composed into `out/oth_roads_fl7-9_sheet.png`.
- **Rechiseled's `*_connecting` family is 4,193 of the 4,304 cells the renderer cannot
  draw** (`fusion:connecting`, no model geometry): that is the road surface itself, and
  drawn as-is the street reads as blank plates. The pictures use a **render-only twin**
  (`builds/othplein_roads_render_twin.py` → `vision/out/*_RENDERONLY.schem`, cropped to the
  blocks' own box) with paving → `polished_andesite` / `stone_bricks` / `andesite` /
  `deepslate_tiles`, glowstone tiles → `glowstone`, `amendments:wall_lantern` → `sea_lantern`,
  obsidian pillars → `polished_blackstone`, red clear glass pane → `red_stained_glass_pane`.
  **The shipped `.schem` files keep the world's own ids.** Twin renders report
  `unrenderable=0`, `unresolved=8` (eight `everycomp:af/quark/blossom_bench`, no blockstate
  in any of the 201 sources), `faceless=130` (water, AE2 cable bus, beds, chests, light blocks).
- The honest as-is renders are kept beside them: `out/oth_roads_stack_se.png`,
  `out/oth_roads_plan_fl{7,8,9}.png` — those are what the extract actually contains.

---

# Revision — the roof level, extracted block by block (y126)

The cell-based reading above is the wrong instrument for floor **y126**. The streets at the
roof level are **7 wide** and **not on the x%8 / z%8 lattice**, and a QC cell is 9 wide, so a
cell map both invents 1-block building slivers along every street and silently drops the
lengths of street that fall between lattice lines. The user's correction on the plan view:
*"it still misses some of the roads … some of the buildings beside the road are included …
the road is only 7 block wide … not perfectly QC-aligned."*

`builds/othplein_roads_y126.py` replaces it with a block-level rule at the floor plane:

- **a road block** = a paving-family block at y126 with **no building standing on it** — at
  most one "mass" block in the six levels above it, where mass means a building block (wall,
  roof) as opposed to road furniture (glass parapet `quark:framed_glass_pane`, bars, fence,
  lantern, trapdoor, slab/stairs, plant, tree trunk/leaves, snow, Create shaft/casing).
  That single change is what picks up the streets a cell map misses: a street under a glass
  parapet, a lamp or an overhanging maple is still a street.
- **the network** = the largest 4-connected component. 5,284 pavement candidates fall into
  123 components; the network is **4,557 blocks (86 %)** in **one** piece spanning
  x −194…−79, z 254…369. The rest are roofed courtyards and stair landings (the biggest is a
  294-block paved court at x −187…−168, z 288…304 that does not touch a street).
- **nothing of a building is written**: no wall planes, no interiors, no outward skin, no
  9x9 footprints. The surface is 13 materials (`stone_squares_connecting` 1,586,
  `stone_path_connecting` 1,123, `glowstone_small_tiles_connecting` 508, `smooth_stone` 429,
  `stone_crushed_connecting` 282, `white_concrete` 255, `pearlescent_froglight` 108,
  `industrial_iron_catwalk` 96, `gray_concrete` 68, `stone_small_bricks` 51, plus three
  `create:` limestone ids).

**File:** `othplein_roads_y126.schem` — 125x1x123 region, 4,557 blocks, Offset 0,
`/tp @s -200 126 250` then `//schem load othplein_roads_y126` + `//paste -a`. Decoded back and
compared with the save: identical.

**Map:** `vision/out/oth_roads_y126_map.png` — the composed plan (title, legend with per-material
counts sampled from the render itself, scale bar, north arrow). Colours are contrast-chosen
vanilla stand-ins for Rechiseled's `*_connecting` paving (no offline geometry), so the courses
separate in plan; the `.schem` keeps the real ids. `vision/out/oth_roads_y126_asworld.png` is
the honest as-is render of the same file (3,515 placeholders — that is what the paving does
offline).

For storeys 7 and 8 the same block-level rule does not transfer directly: those levels have the
storey above as their ceiling, so "nothing built on it" is false everywhere. Use the *walls at
the walking band* test there, or read the street off the 7-wide corridor width.

---

# Revision 2 — the road rebuilt as a kit (y126)

The extraction above still carried the buildings' damage: streets eaten to 2-3 lanes, gaps
where a building sat on the line. The ask became explicit — *"make sure the road body is
3 blocks wide and glowstone at two sides if empty, and one block of leaves outwards … ensure
there are fences and lanterns extracted as well"* — i.e. the world's own cross-section,

    leaves(1) | glowstone(1) | body(3) | glowstone(1) | leaves(1)       = 7 wide

rebuilt as if no building stood on it. `builds/othplein_roads_y126_kit.py`:

1. **streets** — pavement at y126 with no building on it, largest connected component (4,557);
2. **heal** — closing r=3 (a building on the line no longer breaks the corridor) + opening
   r=2 and a 3x3 median (the nibbled edges straighten): 5,426 cells;
3. **centreline** — Zhang-Suen thinning, 982 cells. Do **not** filter the skeleton by
   inscribed radius: a 7-wide corridor's centreline often sits 1-2 blocks off centre, and an
   `edt >= 2` spur filter silently deletes whole streets (425 cells instead of 982, and the
   stamped kit then has islands);
4. **profile** — stamp a 7x7 square on every centreline cell: Chebyshev 0-1 body, 2
   glowstone lane, 3 leaf row, body winning overlaps. A *perpendicular line* per cell instead
   of the square looks tempting but comes out dashed at every bend (the tangent flips between
   axis and diagonal), so the square is the right primitive;
5. **materials** — the world's own: carriageway paving kept, an existing glowstone/froglight
   stays in its lane, an existing leaf row stays; a bridged cell takes the nearest street's
   paving, empty lanes take `rechiseled:glowstone_small_tiles_connecting` /
   `biomesoplenty:yellow_maple_leaves`;
6. **furniture** — fences/railings at walk level and lanterns/torches above, carried where
   they stand in the road (67 fence cells, 34 lights).

**Measured result**, section by section across the plan: the canonical `L G B B B G L` is the
single most common cross-section — **134 of 449 row segments, 124 of 454 column segments** —
with the rest one block wider somewhere (at bends, and where two centrelines run two blocks
apart, which is the junction medallion). Nothing is broken: one connected network.

**File:** `othplein_roads_y126_kit.schem` — 125 x 4 x 123, **7,134 blocks**, 36 states, Offset 0;
`/tp @s -200 126 250` + `//schem load othplein_roads_y126_kit` + `//paste`. Decoded back:
identical.

**Pictures** (`vision/out/`): `oth_roads_kit_map.png` — the diagram, drawn from the .schem
itself at 7 px/block, so legend colours and map colours cannot disagree, with per-material
counts, scale bar and north; `oth_roads_kit_plan.png` and `oth_roads_kit_iso.png` — the
material picture through the renderer (Rechiseled paving/glowstone substituted, declared).
