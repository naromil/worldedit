"""Emit OTHPLEIN_EMPTY_ROOMS.md — the identification report.

Method + per-stack prose (mine, hand written) + the measured per-cell table (generated).
"""
from __future__ import annotations

import collections
import json
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

SCRATCH = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
OUT = os.path.expanduser("~/Tools/worldedit/builds/OTHPLEIN_EMPTY_ROOMS.md")
LAT = (0, 6, 0)
blocks = read_box(SCRATCH, -204, -76, 244, 372, 62, 126)

TERRAIN = {"dirt", "grass_block", "water", "farmland", "sand", "gravel", "snow", "stone",
           "andesite", "deepslate", "granite", "diorite", "tuff", "bedrock", "cobblestone",
           "moss_block", "podzol", "mycelium", "clay", "grass", "snow_block"}
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves")
SHELLY = ("_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail", "pane",
          "glass", "chain", "track", "ladder", "carpet", "_slab", "_stairs", "_trapdoor",
          "_door", "_window", "sconce", "shaft", "_sign")
LIGHTY = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp",
          "illuminator", "sea_lantern", "magma", "fire")


def base(n):
    return short(n).split(":")[-1] if n else ""


def at(i, j, k, x, y, z):
    return blocks.get((8 * i + x, 6 + 8 * j + y, 8 * k + z))


def interior(i, j, k):
    c = collections.Counter()
    for x in range(1, 8):
        for y in range(1, 8):
            for z in range(1, 8):
                b = at(i, j, k, x, y, z)
                if b:
                    c[short(b)] += 1
    return c


def floor_mat(i, j, k):
    c = collections.Counter()
    for x in range(9):
        for z in range(9):
            b = at(i, j, k, x, 0, z)
            if b and base(b) not in TERRAIN:
                c[short(b)] += 1
    return c


def role(i, j, k):
    ic = interior(i, j, k)
    if ic:
        fur = [n for n, _v in ic.most_common() if not any(s in base(n) for s in SHELLY + LIGHTY)]
        if fur:
            return "furnished " + ",".join(base(n) for n in fur[:2])
    fm = floor_mat(i, j, k)
    if fm:
        f = base(fm.most_common(1)[0][0])
        return "paved" if any(p in f for p in PAVING) else "bare " + f
    return "none"


def side_txt(sd):
    if not sd or sd["solids"] == 0:
        return "open"
    run, mat = sd["run"], base(sd["mat"]) if sd["mat"] else "?"
    if run >= 7:
        return "open"
    if run == 0:
        return f"wall {mat}"
    if run == 1:
        return f"{mat} + 1-wide slot"
    return f"{mat} wall, {run}-wide door"


# ---------------------------------------------------------------------------
# my reading of each stack: name, where it sits, what it is, the guess.
G = {
 1: dict(
  name="Central paving stack (stone-crushed floors, stone-small-brick walls)",
  where="middle of the city, immediately north of the rail yard: x -120..-96, z 288..304 "
        "— 3 bays x 2 rows, six storeys (walk 79, 87, 95, 103, 111, 119). East of the "
        "factory hall, north of the station throat.",
  is_what="30 cells whose floor and ceiling are the city's accent paving "
          "(`rechiseled:stone_crushed_connecting`) and whose walls are `stone_small_bricks`. "
          "Sides are mostly open: 18 of the 30 cells are walled on two sides and 12 on "
          "one, none on three or four; nothing inside any of them. At walk 95 the same footprint is the "
          "smooth-stone platform slab, and the rail tracks run through the cells around it; "
          "at walk 103 the row north of it is a pillared street with a `car:sign_post`; at "
          "walk 119 the row north of it is an AE2 room (`ae2:cable_bus`).",
  guess="**Circulation, not rooms** — the city's central covered gallery/concourse over the "
        "rail yard: platform bays at walk 95, and the open galleries above and below it "
        "(the walk-79 level has diagonal-paving platforms in the cells to the north, i.e. "
        "balcony decks). If you want them filled, they read as: station concourse and "
        "market gallery (stalls, kiosks, notice boards, benches, planters) rather than "
        "enclosed rooms.",
  conf="medium-high that these are gallery/street cells; low on any single use"),
 2: dict(
  name="Granite-and-diorite garden block (stone-brick floors, granite/diorite piers)",
  where="centre-south of the city, x -128..-96, z 312..360 — 4 bays x 6 rows, four storeys "
        "(walk 63, 71, 79, 87). South of the rail yard, under the academy's south wing; "
        "its ground floor opens straight onto grass, ponds and orchards.",
  is_what="26 cells with `stone_bricks` floors/ceilings and `polished_granite` and "
          "`polished_diorite` piers (30 granite, 19 diorite wall faces). Same footprint "
          "otherwise holds: a garden with oak and orange trees, two ponds (water + lily "
          "pads), grass lawns, a berry patch (`sweet_berry_bush`) at walk 79, a stair bay "
          "(walk 63/71 at x -112, z 320 = 39 `stone_brick_stairs`), and at walk 71 the row "
          "north is the mossy stone-wave terrace. One cell (bay 4, row 5, walk 79) sits "
          "against the lava feature (`lava` x 252 behind `create:industrial_iron_window`).",
  guess="The garden district's **indoor rooms around the lawns and ponds**: ground floor "
        "(walk 63) = garden pavilions / gates to the terrace and the pond decks; walk 71 "
        "and 79 = the garden rooms proper — plant/orangerie room, tea room, gardener's "
        "store, seed store, potting room, tool shed; the cell against the lava at walk 79 "
        "= a forge/boiler room or its viewing room. It is the block where the house style "
        "is most 'building', so it is the best candidate for furnished rooms.",
  conf="medium (that these are garden-district rooms); individual uses are guesses"),
 3: dict(
  name="West-edge deepslate loggia (deepslate floors, columnar bays)",
  where="the city's south-west edge, x -192..-176, z 344..360 — 2 bays x 2 rows, all eight "
        "storeys (walk 63 … 119), immediately inside the west street (x -200..-192) and "
        "beside the city's big west staircase.",
  is_what="20 cells, `deepslate_bricks` floor and ceiling, on every storey. The same "
          "footprint's other levels are columnar bays: `rechiseled:cobbled_deepslate_"
          "pillar_connecting` x14 per cell (walk 79…103), a paved `cobblestone_brick_paving` "
          "+ `stone_tiles` room at walk 63 with a `stone_pressure_plate`, a snowy "
          "`stone_waves` floor at walk 71. North of the stack the same at walk 63/71/110/119 "
          "holds columns with pressure plates; the cell column x -200..-192 on every storey "
          "is a paved street cell (`cobblestone_brick_paving`, kerbs, `stone_small_bricks`).",
  guess="**The loggia/colonnade stack along the west street** — one open bay per storey "
        "facing the street, behind the column rhythm. Reads as the west street's shops/"
        "offices/workshops if you want rooms (they are the only deepslate cells with a "
        "street frontage), or as a vertical circulation core if the staircase next door "
        "already serves the levels.",
  conf="medium"),
 4: dict(
  name="Prismarine Station block (prismarine floors and walls)",
  where="west-centre, x -144..-128, z 312..336 — 2 bays x 3 rows, walk 79, 87, 95, 103. "
        "The `Prismarine Station` waypoint at (-136, 95, 315) sits inside this footprint, "
        "on the rail level.",
  is_what="16 cells with `prismarine` floors and `prismarine_bricks` walls. Same footprint "
          "otherwise: a pool cell at walk 79 (water 11 + `prismarine_bricks` + "
          "`chiseled_sandstone` + 17 `create:framed_glass_trapdoor`), tiled prismarine "
          "bays at walk 79, `smooth_stone` + 56 `create:framed_glass_pane` glass hall to "
          "the east at walk 87, `end_stone` + `sandstone_slab` bays at walk 95 beside the "
          "platforms, a sandstone bench room (`sandstone` x14 + pressure plate + dark oak "
          "window x32) at walk 95/103, and below at walk 111 the rocky "
          "cobblestone/obsidian/cave-vine cave room.",
  guess="**The station's own rooms**, 1:1 with a real station: walk 79 = booking hall / "
        "ticket office and waiting rooms around the pool court; walk 87 = the glass "
        "concourse gallery with the station offices and a left-luggage room; walk 95 = the "
        "platform-level rooms (waiting room, staff room, bench room with the pressure "
        "plate); walk 103 = the upper concourse/footbridge deck. This is the group I am "
        "most confident about.",
  conf="high that this is the station; medium on the individual rooms"),
 5: dict(
  name="Spruce-and-deepslate warehouse block (spruce-plank floors, deepslate walls)",
  where="north-west corner of the city, x -192..-168, z 288..312 — 3 bays x 3 rows, walk 63, "
        "71, 79. West of it runs the west street; north of it the birch garden.",
  is_what="15 cells with `spruce_planks` floors and ceilings and `deepslate_bricks` walls "
          "(36 wall faces). Same footprint otherwise: three paved ground-floor cells "
          "(`cobblestone_brick_paving` + `stone_small_bricks` + `stone_tiles` with stone "
          "brick kerbs/stairs) at walk 63, a `deepslate_bricks` x52 solid at walk 63/79, "
          "`spruce_log` x28 stacked in one cell at walk 71 (a log pile), `deepslate_bricks` "
          "x26 masses in four cells at walk 71, `sheet_metal_block` x7-15 machinery cells at "
          "walk 71/79/87, and to the north-east a `create:nixie_tube` x8 machine room.",
  guess="**A workshop/warehouse**: the log pile and the paved ground floor say storage and "
        "handling; the machines next door say it is fed by the machinery hall. The empty "
        "cells read as store rooms, a loading bay, the foreman's office, staff rooms and a "
        "workshop floor — the kind of building whose rooms want shelves, crates, barrels, "
        "workbenches and a hoist, not soft furniture.",
  conf="medium"),
 6: dict(
  name="White-concrete lift lobby stack",
  where="north-centre, x -120..-104, z 264..272 — 2 bays x 1 row, at walk 63, 71, 79, 87, "
        "95, 111 (and 103 = G10, 119 = G17). Directly under the `Elevator of Factory` "
        "waypoint (-130, 127, 268); the asphalt road with guard rails runs along its south "
        "side at walk 103.",
  is_what="14 cells of `white_concrete` (floor, ceiling, walls) with `gray_concrete` "
          "neighbours. East of every one of them, at every level, is the same white/gray "
          "concrete cell carrying `create:metal_girder` x7 + `createdeco:andesite_catwalk` "
          "and `_catwalk_stairs` — a girder-and-catwalk shaft. The cells west/north of the "
          "stack are `white_concrete`/`gray_concrete` rooms behind 28 "
          "`create:framed_glass_pane` at every level.",
  guess="**Lift/stair landings, one per storey** — the lobby cells of the elevator and the "
        "catwalk shaft. That is why they are empty: they are circulation. Suggested "
        "treatment (if you want them to read as rooms): a per-floor lobby — bench, planter "
        "or `flower_pot`, a floor sign, a notice board, and the building's own wall lantern "
        "at walk+6; nothing that blocks the shaft opening.",
  conf="high"),
 7: dict(
  name="Academy roof terrace (stone-path paving, guard rails)",
  where="centre-south, x -120..-104, z 320..344 — 2 bays x 3 rows, one level only, walk 103. "
        "On top of the block whose walk-111 storey is the academy's classroom floor.",
  is_what="6 cells of `rechiseled:stone_path_connecting` with `car:guard_rail` x7 on the "
          "outer edges and `createdeco:andesite_catwalk_railing` to the west. Above them at "
          "walk 111 are the academy rooms: `sandstone_stairs` x34 desks with a `lectern`, a "
          "`dark_oak_planks` + `sandstone` room, and desk bays; below at walk 95 the rail "
          "level runs past.",
  guess="**An open roof terrace over the academy**, looking over the rail yard and the "
        "station: rooftop garden / outdoor teaching terrace / café deck — planters, "
        "benches, an awning (wool), a couple of `lectern`s if it belongs to the academy. "
        "Not an enclosed room, so any design has to work in the open air and in rain.",
  conf="medium"),
 8: dict(
  name="Station annex row (stone-brick floors, prismarine/stone piers)",
  where="west-centre, x -144..-120, z 328..336 — 3 bays x 1 row, walk 87. Between the "
        "Prismarine Station's south side and the glass hall.",
  is_what="3 cells with `stone_bricks` floors and prismarine/stone walls, no interior. "
          "North of them at walk 87 are the station's prismarine bays; east and west of "
          "them at walk 87 are glass halls (`smooth_stone` x28 behind 56 "
          "`create:framed_glass_pane`); south-east is the sandstone-window bench room.",
  guess="**The station's back rooms**: offices, telegraphers'/dispatchers' room, left "
        "luggage, cleaning store, crew room — or the glass hall's gallery bays if the glass "
        "hall is the one that needs the space.",
  conf="medium-low"),
 9: dict(
  name="Pool-side sandstone row",
  where="south-centre, x -128..-120, z 344..368 — 1 bay x 3 rows, walk 111. West of the "
        "academy's south wing, on the line of the indoor pools.",
  is_what="3 cells of `sandstone` with sandstone walls. East of them, the row of cells at "
          "walk 111 holds water x33/x32 with `chiseled_sandstone` and `createdeco:brass_"
          "facade` (a pool with brass trim), and north-east the academy's classroom/window "
          "rooms; above them at walk 119 are `sandstone` rooms carrying `oak_wall_sign`s "
          "and a `create:andesite_table_cloth`.",
  guess="**The pool court's rooms**: changing rooms, a bath attendant's room, a tea kiosk, "
        "towel store — the cells sit on the pool line with glazing onto it. The walk-119 "
        "rooms above with wall signs and a table cloth read as the court's café/signage.",
  conf="medium"),
 10: dict(
  name="Lift lobby, walk 103 (paved floor bay)",
  where="north-centre, x -120..-104, z 264..272 — 2 bays x 1 row, walk 103 only: the "
        "elevator stack at road level.",
  is_what="2 cells with `rechiseled:stone_path_connecting` floors, `gray_concrete` walls, "
          "nothing inside. West and north of them at walk 103 the road runs "
          "(`car:asphalt`, `_slope_flat_upper/lower`, `car:guard_rail` x24), and the "
          "girder/catwalk shaft cell is east.",
  guess="**The lift lobby at street level** — the road-side landing of the elevator. "
        "Circulation; if furnished, the ground-floor lobby: a bench, a map/sign board, "
        "a lamp, and a planter.",
  conf="high"),
 11: dict(
  name="South-west corner street column (stone-path floors, six storeys)",
  where="the city's south-west corner, x -192..-184, z 360..368 — a single cell column, "
        "walk 79 (G11), 87 (G12), 95 (G13), 103 (G14), 111 (G15), 119 (G16).",
  is_what="one paving cell per storey, `rechiseled:stone_path_connecting`, against the "
          "street cell column x -200..-192 (paved, kerbed) on one side and the deepslate "
          "block on the other; the neighbouring cells at each level are pillar bays or "
          "paved bays.",
  guess="**Street/corner cells, not rooms** — the south-west end of the city's street grid "
        "and the corner stair/landing. Best left as circulation, or given street furniture "
        "(sign post, bench, kerb planters) rather than a room fit-out.",
  conf="medium-high"),
 12: dict(
  name="Pool-side single bay (sandstone), walk 111",
  where="south-centre, x -112..-104, z 360..368, walk 111.",
  is_what="one `sandstone` cell with sandstone walls; west of it the water pool "
          "(`water` x38 + brass facade at x -112..-104, z 352..360), south of it a paved "
          "corner cell, above it at walk 119 a `sandstone` room with an `oak_wall_sign`.",
  guess="**A single pool-side pavilion bay** — a changing room / tea kiosk / pool store on "
        "the water's edge. Small: one bay, so one function only.",
  conf="medium-low"),
 13: dict(
  name="Lava-feature room (stone floor, industrial glazing), walk 79",
  where="centre-south, x -104..-96, z 352..360, walk 79.",
  is_what="one cell with a stone floor and mixed stone/diorite walls, nothing inside. East "
          "of it is the lava feature — `lava` x252 + `polished_andesite` x63, seen through "
          "`create:industrial_iron_window` x14 — and below it at walk 71 a "
          "`create:framed_glass` floor room with oak leaves.",
  guess="**The room at the lava feature's window**: a forge/foundry room, a boiler room, or "
        "its viewing room — the industrial iron windows and the heat argue for iron, "
        "cauldrons, an anvil and Create machinery rather than furniture.",
  conf="medium"),
 14: dict(
  name="Industrial platform bay (sheet metal), walk 111",
  where="east-south edge, x -96..-88, z 360..368, walk 111.",
  is_what="one cell with a metal floor and stone/sandstone walls, nothing inside. West of "
          "it a `sheet_metal_block` room, north of it a `chiseled_sandstone` + oak leaf "
          "bay, below it at walk 103 an `industrial_iron_block` + `thermal:obsidian_glass` "
          "room.",
  guess="**A machine-room bay in the industrial block** — control room, workshop, or "
        "utility room; the neighbours are all metal and obsidian glass, so keep the same "
        "palette (sheet metal, girders, obsidian glass, Create parts).",
  conf="low-medium"),
 15: dict(
  name="Lava-feature walkway bay (plating), walk 103",
  where="east-south edge, x -88..-80, z 352..360, walk 103.",
  is_what="one cell with a `plating_block` floor, nothing inside; below it at walk 95 the "
          "same column is the lava feature (`lava` x120 + `polished_andesite`, industrial "
          "iron windows) and above at walk 111 a `sheet_metal_block` + oak leaf room; the "
          "cells around are paved with kerbs.",
  guess="**A walkway/balcony bay on the plating platform above the lava** — an overlook "
        "deck (railing, benches, a map board) or an industrial staging bay.",
  conf="medium"),
}
ORDER = [(1, [1]), (6, [6, 10, 17]), (5, [5]), (4, [4]), (3, [3]), (2, [2]), (8, [8]),
         (9, [9]), (7, [7]), (11, [11, 12, 13, 14, 15, 16]), (12, [18]), (13, [19]),
         (14, [20]), (15, [21])]


def main():
    groups = json.load(open(os.path.join(SCRATCH, "groups.json")))
    inv = {(r["i"], r["j"], r["k"]): r for r in json.load(open(os.path.join(SCRATCH, "inventory.json")))}
    for r in groups:
        r["sides"] = inv[(r["i"], r["j"], r["k"])]["sides"]
    byg = collections.defaultdict(list)
    for r in groups:
        byg[r["g"]].append(r)

    def tbl(gs):
        out = ["| bay.row @walk | walk | cell origin (x, z) | floor / ceiling | walls at walking "
               "height: N · E · S · W | inside | neighbours that are walled off |",
               "|---|---|---|---|---|---|---|"]
        for r in sorted(gs, key=lambda r: (r["y"], r["k"], r["i"])):
            sd = r["sides"]
            nb = [f"{s}:{role(r['i'] + di, r['j'], r['k'] + dk)}"
                  for s, di, dk in (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0))
                  if sd[s]["solids"] and sd[s]["run"] <= 4]
            out.append(
                f"| {r['bay']}.{r['row']} @{r['walk']} | {r['walk']} | {r['x']}, {r['z']} | "
                f"{base(r['fmat'])} / {base(r['cmat'])} | "
                f"{side_txt(sd['N'])} · {side_txt(sd['E'])} · {side_txt(sd['S'])} · "
                f"{side_txt(sd['W'])} | empty | {' '.join(nb) if nb else '—'} |")
        return "\n".join(out)

    doc = []
    total = sum(len(v) for v in byg.values())
    doc.append("# Othplein, above ground — the empty QC cells and rooms\n")
    doc.append(f"Every QC cell in the above-ground city that has a floor, a ceiling and "
               f"**nothing inside it**: **{total} cells**, in {len(byg)} stacks "
               f"(groups that share a footprint and material family). Read out of "
               f"`saves/Above and Beyond` (`r.-1.0.mca`), levels walk y63 … y119.\n")
    doc.append("**Naming.** Cells are named by *relative position inside their own stack* "
               "(bay = counting from the west, row = counting from the north) plus the "
               "*block* they are built from, then the world walk level — e.g. "
               "`Prismarine Station, bay 2.3 @y95 (prismarine floor, prismarine brick wall)`. "
               "World coordinates of the cell's north-west floor corner are in the table, so "
               "you can `/tp` there.\n")
    doc.append("**How a cell was measured** (read-only, from a copy of the region in "
               "`/home/naromil/Tools/worldedit/builds/othplein_design/src/`):\n")
    doc.append("- the floor plane is local y0, the free interior local y1..7, the ceiling "
               "local y8; walk level = local y1;\n"
               "- a *built* floor/ceiling = at least 40 of the 81 blocks at that plane are "
               "not terrain;\n"
               "- a *walled* side = the 7x3 block band at the walking level (local y1..3) is "
               "mostly filled; a *door N-wide* is the free run through it; *open* = the whole "
               "7-wide band is free (a bay of a hall, or a street cell);\n"
               "- *empty* = not one block in the 7x7x7 interior.\n")
    doc.append("Below, the table also lists what is behind every walled side, because that is "
               "what the room's purpose has to be guessed from.\n")

    # per level census
    lv = collections.Counter(r["walk"] for r in groups)
    doc.append("\n### Empty cells per level\n")
    doc.append("| walk level | empty cells | stacks they are in |")
    doc.append("|---|---|---|")
    for w in sorted(lv):
        where = sorted(s for s, (_t, gids) in enumerate(ORDER, 1)
                       if any(r["walk"] == w for g in gids for r in byg[g]))
        doc.append(f"| y{w} | {lv[w]} | {', '.join('§' + str(s) for s in where)} |")
    doc.append(f"| **total** | **{sum(lv.values())}** | |")
    doc.append("\n")

    doc.append("### My reading of the 143, before any design\n")
    doc.append("- **Indoor rooms to fit out (86 cells)** — §3 warehouse (15), §4 Prismarine "
               "Station (16), §5 west loggia (20), §6 garden block (26), §7 station annex (3), "
               "§8 pool-side row (3), §11 pool-side bay (1), §12 lava-feature room (1), §13 "
               "industrial bay (1).\n"
               "- **Open-air but worth furnishing (6 cells)** — §9 academy roof terrace.\n"
               "- **Circulation, landings and street (51 cells)** — §1 central paving stack "
               "(30), §2 lift landings (14), §10 south-west street column (6), §14 lava "
               "walkway bay (1). These are the ones I would leave alone or give street/"
               "landing furniture only (a bench, a sign, a planter, a kerb lamp).\n"
               "- **Enclosure, for reference:** of the 143, **7 are walled on all four "
               "sides and 9 on three**, 66 on two, and 61 on one or none \u2014 the ones with "
               "two walls have the other two sides fully open, which in this city's "
               "house style means the cell is a bay of a larger hall rather than a separate "
               "room (the partitions are simply omitted \u2014 normal here, per your own "
               "conventions). Anything fully open on three or four sides is a hall floor, "
               "not a room.\n")

    doc.append("### What I did *not* count as an empty room\n")
    doc.append("- cells with any furniture in them (the fitted-out rooms) — 395 distinct "
               "interior motifs were found among the furnished cells;\n"
               "- cells holding only the house shell decoration (`chiseled_stone_bricks` "
               "corners, `*_stairs` cornices, oak-trapdoor shutters, wall lamps) and nothing "
               "else — those are finished empty rooms by the builder's own hand;\n"
               "- stair bays (a cell whose interior is one flight — e.g. 39 "
               "`stone_brick_stairs` at x -112, z 320, walk 63/71);\n"
               "- cells without a built floor or without a ceiling (open-air cells — the "
               "roof level y127 terraces, and every uncovered street cell);\n"
               "- the underground White Palace (floors y%8==0, y -56..-8): different complex, "
               "out of scope for \"above ground\".\n")

    doc.append("### The calls I need you to confirm\n")
    doc.append("1. **Bay or room?** A cell walled on two sides with the other two fully open "
               "is a bay of a hall in this style. Do you want each bay furnished as its own "
               "room (the academy repeats one desk motif per bay), or each *hall* designed as "
               "one space?\n"
               "2. **Are §1 (30 paving cells) rooms in your book?** I read them as the "
               "city's central gallery/concourse over the rail yard and left them as "
               "circulation. If you want them fitted out, they become the biggest single "
               "piece of work here.\n"
               "3. **Lift landings (§2, 14 cells) and the south-west street column (§10, 6)**"
               " — circulation in my reading. Fit-out (a per-floor lobby) or leave?\n"
               "4. **Individual purposes.** My guesses are group level; several of these "
               "cells may already have a purpose in your head (e.g. the station's rooms, the "
               "warehouse's). Correct me per stack and I will design against the corrections.\n")
    doc.append("### Reachability check\n")
    doc.append("Per storey, poured through the walking-level openings: **every one of the 143 "
               "sits in a component that also contains fitted-out rooms**, so none is a sealed "
               "or unreachable pocket. Two cells (station bays at x -144, walk 87) are in a "
               "5-cell component with no street cell of its own \u2014 they are entered from "
               "the station's own stair, not off a road.\n")

    doc.append("### Check maps\n")
    doc.append("One PNG per walk level, the 143 cells highlighted on the QC lattice and "
               "labelled with the section number and the bay.row handle, so you can see at a "
               "glance where they are:\n")
    doc.append("`/home/naromil/Tools/worldedit/builds/othplein_checkmaps/checkmap_y63.png` … "
               "`checkmap_y119.png` (y63, y71, y79, y87, y95, y103, y111, y119; north at the "
               "top, x running right).\n")
    doc.append("---\n")
    for sec, (title, gids) in enumerate(ORDER, 1):
        info = G[title]
        rs = [r for g in gids for r in byg[g]]
        levels = sorted({r["y"] for r in rs})
        fmat = collections.Counter(base(r["fmat"]) for r in rs)
        paved = sum(1 for r in rs if any(p in base(r["fmat"] or "") for p in PAVING))
        doc.append(f"\n## {sec}. {info['name']}\n")
        doc.append(f"**Where:** {info['where']}\n")
        enc = collections.Counter(
            sum(1 for k2 in "NESW" if r["sides"][k2]["solids"] >= 8) for r in rs)
        doc.append(f"**Cells:** {len(rs)} — walk levels {', '.join('y' + str(y + 1) for y in levels)}"
                   f" · floor blocks {dict(fmat.most_common(3))}"
                   + (f" · paving-floor cells {paved}/{len(rs)}" if paved else "")
                   + f" · walled on 4/3/2/1/0 sides: "
                     + "/".join(str(enc.get(n, 0)) for n in (4, 3, 2, 1, 0)) + "\n")
        doc.append(f"**What is there now:** {info['is_what']}\n")
        doc.append(f"**Purpose guess:** {info['guess']}\n")
        doc.append(f"**Confidence:** {info['conf']}\n")
        doc.append("\n" + tbl(rs) + "\n")
    open(OUT, "w").write("\n".join(doc))
    print(OUT, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
