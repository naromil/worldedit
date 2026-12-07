# A QC road system — the 7-wide negative space, its tiles, and a demo district

> **Status (2026-12-06).** This is the road kit of 2026-10-26, before `qckit`. Its *geometry*
> still holds and `qckit/road.py` keeps it: the road is the 7-wide negative space, the plane and
> the corner posts are the buildings', lights stand on the transverse cell plane, and the floor
> runs across the shared plane (contract 1, 2, 4, 5, 6 below). Three things are superseded; follow
> `qckit` (`.claude/skills/quarterchunk-buildings/references/templates.md`) for them:
> - **The blocks in the tables are this kit's choice, not defaults.** There are no default blocks,
>   only a default style (user, 2026-10-30); the dark-prismarine edge course is the `kerb_lane`
>   look that was removed that day. `qckit` roads choose every lane's block per build.
> - **"One block tall, nothing stands on it"** was relaxed: `qckit`'s `over` / `post` lanes and the
>   street decor the user confirmed on 2026-11-17 (props on the road and round the buildings) stand
>   inside the 7, outside the door approaches and the middle lanes.
> - **A row is not always 7:** a thick column (2026-10-31) stands on the road, which gives way to
>   5, or 3 where both sides have a joint on the same plane.

**A QC road is the negative space between buildings, and it is 7 blocks wide — that is all of
it.** A QC cell is 9 wide on an 8 pitch and its boundary plane is one block thick; that plane
belongs to the *buildings* (their walls stand on it), so the road is what they leave: the cell's
7-wide interior. Everything the road owns — paving, edge course, lights, any railing — fits
inside those 7, and a road piece writes nothing outside them. Not a kerb on the plane, not a
pier on the plane, not even air: the 1 + 1 blocks outside the road are the buildings'.

The measured world agrees with that model: an interior street there is "9 wide, kerb ring on the
cell edge lines, 7-wide carriageway", and an outside road is "the negative space the buildings
leave — 7 wide when both neighbours stop at the shared plane".

Tools: `builds/qcroads_system.py` (geometry + contract checks + the demo district),
`builds/save_qcroads_system.py` (write + decode-compare + `.nbt` + render twins),
`builds/qcroads_system_map.py` (plan diagrams drawn from the `.schem`), and the pictures
`qcs_pieces.png`, `qcs_network.png`, `qcs_contact_sheet.png`.

## 1. The grammar, role by role

A road is a QC cell with the wall components switched off, and with the boundary plane left to
the building. A piece is **one block tall**: the road is a surface, so nothing stands on it and
nothing can narrow it.

| QC role | what it is on a road | block |
|---|---|---|
| floor | the carriageway paving | `rechiseled:stone_path_connecting` |
| row | the **edge course**, a floor band in the outer lane — *not* a raised kerb (a raised kerb lives on the plane, which is the building's) | `minecraft:dark_prismarine` |
| light | an inlay in the edge course on the **transverse cell plane**, in the road's outer lane | `minecraft:sea_lantern` |
| inlay | the 3x3 medallion at a bend or a meeting | `rechiseled:stone_squares_connecting` |
| column | **nothing** — the pier on the plane is the building's | — |
| wall / gate / outer wall / inner wall / inner column | **off** | — |

Lights are fabric, never furniture and never a width cost, and they stand **on the same axis as
the QC wall perpendicular to the road** — the transverse cell plane — in the road's outer lane,
both ends, both sides. That is the player's own rule, it fixes the pitch at exactly 8 blocks, and
it is why a crossing carries **eight** lights, two per quadrant (the measured crossing does).
A light mid-face, which is where this kit started, is off-axis: it lights the middle of a wall
that is parallel to the road instead of the joint where the next cell begins. Measured standing
lamps on the paving across nine levels: **0**.

The light in the middle of a junction medallion is the player's "good but optional": it is on by
default and `road_cell(arms, centre_light=False)` drops it.

## 2. The contract

Asserted block by block for all 11 tiles (`check_piece`) and for the whole district
(`check_district`):

1. **It is 7 wide.** The road is the cell's interior plus the mouth of every arm it passes
   through; the outer 1+1 of the 9-wide cell are the buildings' plane and the road never touches
   them. A tile's file is exactly its road and nothing else — no kerb, no pier, no air padding
   (the street is 7x1x9, 63 blocks, 0 % air). The district file necessarily covers its own box,
   so the nine sites are air in it.
2. **The four cell corners are the buildings'** corner posts. A road piece leaves all four empty.
3. **One block tall.** Anything standing on the road would narrow it, so nothing stands on it.
4. **The floor crosses the shared plane** along the direction of travel, and both neighbours
   write that plane identically, so a run is unbroken and still 7 wide.
5. **Every road block is owned by a road cell that may write it.** In the district this is
   checked position by position: a block that no road cell's own area covers — i.e. one sitting
   on a building's plane — is an error.
6. **A junction keeps the arms' floor and nothing else.** No kerb, no pier: the arms' edge
   courses run in and stop, the lights sit on the four mouth planes (eight of them), and the 3x3
   medallion marks the crossing — with its centre light if you want it.

Because (1) and (4) hold for every piece, **any piece tiles against any other on an arm side in
any rotation**, and because the block ownership is exact, a district is just the masks placed on
the 8-grid — no fudging, no overlaps to clean up.

## 3. The tiles

Every rotation is baked, so nothing has to be rotated in game. A street is 7 wide and 9 long:
the 9 is its own cell, both mouths included, which is what makes a run continuous.

| file | arms | road blocks | note |
|---|---|---|---|
| `qcs_street_ns` / `qcs_street_ew` | N,S / E,W | 63 | the base: edge course both sides, a light on each mouth plane, both sides |
| `qcs_corner_ne` / `_es` / `_sw` / `_wn` | two adjacent | 63 | an L; the edge course follows the two building faces round the bend |
| `qcs_tee_nes` / `_esw` / `_swn` / `_wne` | three | 70 | one building face; the other three arms are floor |
| `qcs_cross` | four | 77 | no building face at all: floor plus medallion |
| `qcs_district` | — | 1533 | the 6x6 demo |

**There is no avenue tile and no wider piece.** Two cells with the plane between them dropped
would be a 15-wide street; a QC road is 7, at most, always.

Written to `config/worldedit/schematics/` as `.schem` and to `schematics/` as sparse `.nbt`
(Create's cannon / Litematica). Both folders are shared by every world of the instance.

## 4. The demo district

A ring of streets with two middle streets cutting through it, so all four families are exercised
and every arm ends at another arm — no road opens into a building site or off the edge. Masks are
per cell (`NESW` = open sides; `.` = building site, left empty):

```
        x=0    1     2     3     4     5
z=0     ES    EW    EWS   EW    EW    WS      ring: north side + the N-S street head
z=1     NS    .     NS    .     .     NS
z=2     NES   EW    NESW  EW    EW    NSW     middle E-W street; tees at both walls
z=3     NS    .     NS    .     .     NS
z=4     NS    .     NS    .     .     NS
z=5     NE    EW    NEW   EW    EW    NW      ring: south side + the N-S street foot
```

27 road cells, **1533 road blocks, 7 wide at every row of every street, one connected network.**
The nine building sites are left empty; the diagram fills them so the negative space reads as
what it is. Every street is 7 blocks *wall face to wall face* — the two blocks of building plane
either side of it are not part of the road.

## 5. What was verified, and what it returned

| check | result |
|---|---|
| golden baseline (`verify_golden.py`, `qcmodel`) | PASS 7254/7254 — the rules port is intact |
| contract + symmetry, 11 tiles | OK, 0 violations |
| width per row across every straight cell (tiles **and** district) | exactly 7, every row |
| district block ownership (no block on a building plane or a corner post) | OK |
| building sites empty (no road block inside any site's 9x9) | OK |
| district tiling (arm↔arm, no clash, one connected network) | OK — 27 cells, 1533 blocks |
| decode round-trip of every file (`verify.decode`) | identical, 12/12 |
| `.nbt` decode (`verify.decode_structure`) | block counts match, 12/12 |
| offline render | `resolution: clean`, 0 unresolved / 0 unrenderable / 0 collide / 0 unsupported |

## 6. Handover

The files hold only the road, so nothing to clear and nothing to overwrite. The anchor is the
**centre of the cell at walk level** (design `(4,1,4)`, carried by the `.schem` Offset):

```
//schem load qcs_street_ns     stand on the paving at the middle of the cell, then //paste
//schem load qcs_district      /tp to the middle of the district's NW cell, then //paste
```

`-a` is harmless but no longer needed: there is no air in the file, so a plain `//paste` writes
the road and leaves the buildings' planes alone. The `.nbt` has no offset field, so Create's
cannon and Litematica place it by its own north-west corner — the corner of the 7-wide strip,
not the cell centre; the `.schem` Offset is what puts the cell centre under your feet. Build the buildings afterwards; their walls go
on the plane strip either side of the road, and the road needs no adapting when they do.

**Re-skinning a level.** The geometry is the system; the palette is the level's theme. Keep the
four roles — paving, edge course, light, medallion — and swap in the family measured for that
level: the transport level answers with `architects_palette:sheet_metal_block` and catwalk edges,
the spaceport with `white_concrete` and `gray_concrete`, the industrial base with `smooth_stone`
and `create:andesite_bars`. The asphalt lane and the rail street are different *cross-sections*,
not re-skins: there a guard rail **is** the edge, and it still has to stand inside the 7.

## 7. Declared limits

- **The render substitutes three ids.** Rechiseled draws every variant through its own model
  layer, which the offline renderer cannot evaluate (the paving comes out as a slab sliver per
  block). The pictures use `polished_andesite` for the paving, `stone_bricks` for the edge course
  and `polished_diorite` for the medallion, chosen for contrast between courses, not likeness.
  The `.schem`/`.nbt` files carry the real ids.
- **A railing is not in the kit yet.** It belongs to the road and must stand inside the 7 (the
  outer lane costs one walkable block), which is the same rule the lights obey. Ask for a railed
  variant and it is a one-parameter change; nothing here assumes a kerb to hang it on.
- **No kerb, no pier, no pillar.** All three live on the plane and are the buildings'. If a
  street should read as having a raised edge, that edge is the building's plinth, drawn by the
  building.
- **A diagram of a `.schem` must put the decoded blocks back in design space.** `verify.decode`
  returns region-local coordinates, so a drawing layer that mixes them with design coordinates
  (the 9-wide cell outline, the site fill) lands one block off — which reads as the building
  overlapping the road. `region_min = Offset + anchor`; the map script asserts that no site rect
  contains a road block, so the bug cannot come back silently.
- Not built here: buildings, plazas, bridges, the asphalt/rail cross-sections, and any terrain.
  The road is a 1-block surface; a vertical face of the system (a junction over a drop, a street
  that meets a stair) is out of scope.
