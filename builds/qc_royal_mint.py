"""qc_royal_mint.py — Quarterton's royal mint, from qckit templates (Shorts batch 9: round-8 vote
option A next to qc_castle, "a royal mint"; pre-chosen, no audience answer for this lot).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time"): the mint is a diamond set on the square grid.  Its coining halls form a
two-cell band stepped along the diagonals (every cell where |dx| + |dz| is 5 or 6 from the
centre), so the ring's walls run in saw-teeth rather than straight lines; a gate arch pierces
each point of the diamond.  In the middle the strongroom keep, windowless and latticed in gold,
rises eight storeys, and four bridges leave it on storeys 3-4 and fly over the court to the
ring above each gate.  A melting-house chimney stands in each corner left over by the diamond.

    ###############        C  coining halls (5 storeys, a stepped diamond band)
    #c#####C#####c#        K  strongroom keep (8) with four bridges (spans, storeys 3-4)
    ######CC.CC####           over the court to the ring
    ...  (see LAYOUT)      c  melting-house chimneys (9)
                           y  the mint court   #  the approach

Blocks: the keep in polished-blackstone bricks with a gold-block diamond lattice (diaper) and a
gold crown, a blackstone hip; the halls in quartz bricks on polished-blackstone frames with
smooth-stone dressings and deepslate-tile hips; the chimneys in deepslate bricks; the court in
polished blackstone and calcite.

    python3 builds/qc_royal_mint.py
    QC_RENDER=1 python3 builds/qc_royal_mint.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan, soften                                  # noqa: E402

NAME = "qc_royal_mint"
NAMES = {"C": "Coining halls", "K": "Strongroom", "c": "Melting chimneys", "y": "Mint court",
         "#": "Approach"}
BUILD_ORDER = ["K", "C", "c"]

N, M = 15, 7
grid = [["#"] * N for _ in range(N)]
STOREYS, RING_SPAN, BRIDGES = {}, {}, {}
for z in range(N):
    for x in range(N):
        dx, dz = x - M, z - M
        m = abs(dx) + abs(dz)
        axis = dx == 0 or dz == 0
        if max(abs(dx), abs(dz)) <= 1:
            grid[z][x] = "K"
            STOREYS[(x, z)] = 8
        elif m in (5, 6) and axis:
            grid[z][x] = "y" if m == 5 else "#"
            RING_SPAN[(x, z)] = (1, 5)                  # the gate arch
        elif m in (5, 6):
            grid[z][x] = "C"
            STOREYS[(x, z)] = 5
        elif m < 5:
            grid[z][x] = "y"
            if axis:
                BRIDGES[(x, z)] = (3, 5)                # keep to ring, over the court
for x, z in ((1, 1), (N - 2, 1), (1, N - 2), (N - 2, N - 2)):
    grid[z][x] = "c"
    STOREYS[(x, z)] = 9
LAYOUT = "\n".join("".join(r) for r in grid)

APPROACH = dict(
    floor={1: "minecraft:polished_blackstone_bricks", 2: "minecraft:calcite",
           3: "minecraft:polished_blackstone", 4: "minecraft:calcite"},
    joint={1: "minecraft:soul_lantern"}, over=None, post=None,
    medallion="minecraft:gilded_blackstone", centre="minecraft:soul_lantern")
COURT = dict(APPROACH, floor={1: "minecraft:calcite", 2: "minecraft:polished_blackstone",
                              3: "minecraft:calcite", 4: "minecraft:smooth_quartz"},
             medallion="minecraft:gold_block", centre="minecraft:lantern")

KEEP = dict(
    frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
    quoin="minecraft:polished_blackstone",
    floor="minecraft:dark_oak_planks", wall="minecraft:polished_blackstone_bricks",
    glass="create:framed_glass",
    row="minecraft:polished_blackstone_brick_stairs",
    coping="minecraft:polished_blackstone_brick_stairs",
    roof="minecraft:polished_blackstone_stairs", roof_slab="minecraft:polished_blackstone_slab",
    roof_full="minecraft:polished_blackstone", sill="minecraft:polished_blackstone_brick_slab",
    capital="minecraft:gold_block", light="minecraft:soul_lantern",
    hang="minecraft:soul_lantern", door="minecraft:iron_door",
    parapet="minecraft:polished_blackstone_wall", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:gold_block",
    accent="minecraft:gold_block", trim="minecraft:polished_blackstone_brick_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:polished_blackstone_brick_slab",
    shutter=None, deck="minecraft:polished_blackstone")
HALLS = dict(KEEP, wall="minecraft:quartz_bricks", accent="minecraft:smooth_stone",
             row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
             trim="minecraft:smooth_quartz_stairs", sill="minecraft:smooth_quartz_slab",
             capital="minecraft:chiseled_quartz_block", crown="minecraft:chiseled_quartz_block",
             roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
             roof_full="minecraft:deepslate_tiles", light="minecraft:lantern",
             hang="minecraft:lantern", door="minecraft:dark_oak_door", deck="minecraft:smooth_stone")
FLUE = dict(HALLS, wall="minecraft:deepslate_bricks", accent="minecraft:quartz_bricks",
            row="minecraft:deepslate_brick_stairs", coping="minecraft:deepslate_brick_stairs",
            trim="minecraft:deepslate_brick_stairs", crown="minecraft:gold_block")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_white_tulip"],
    planter="minecraft:moss_block", flower=["minecraft:white_tulip", "minecraft:grass"],
    seat="minecraft:dark_oak_stairs", goods=["minecraft:barrel", "minecraft:chest"],
    post="minecraft:polished_blackstone_wall", lamp="minecraft:soul_lantern")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=APPROACH)
    p.road("y", blocks=COURT)
    p.building("K", "tower", blocks=KEEP, storeys=STOREYS, roof="hip", roof_rise=12,
               piers="thick", span=BRIDGES,
               doors=[(M, M - 1, "N"), (M, M + 1, "S"), (M - 1, M, "W"), (M + 1, M, "E")],
               facade="diaper", facade_ground="framed", facade_top="oculus",
               finish=soften(cap="minecraft:polished_blackstone_brick_stairs",
                             base="minecraft:gilded_blackstone"))
    halls = sorted(c for c in STOREYS if grid[c[1]][c[0]] == "C")
    doors, quads = [], set()
    for x, z in halls:                    # one door per quarter of the diamond, onto the court
        q = (x > M, z > M)
        if q in quads or abs(x - M) + abs(z - M) != 5:
            continue
        for side, (dx, dz) in (("N", (0, -1)), ("S", (0, 1)), ("W", (-1, 0)), ("E", (1, 0))):
            if grid[z + dz][x + dx] == "y":
                doors.append((x, z, side))
                quads.add(q)
                break
    p.building("C", "workshop", blocks=HALLS, storeys=STOREYS, roof="hip", span=RING_SPAN,
               doors=doors, facade_ground="arcade", facade=["arched", "framed"],
               facade_top="oculus", portal=True)
    p.building("c", "tower", blocks=FLUE, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(1, 1, "S"), (N - 2, 1, "S"), (1, N - 2, "N"), (N - 2, N - 2, "N")],
               facade="diaper", facade_ground="framed",
               finish=soften(cap="minecraft:deepslate_brick_stairs",
                             base="minecraft:polished_blackstone"))
    p.decor(DECOR, density=0.55)
    return p.build()


def build():
    return plan().schem_build(render=os.environ.get("QC_RENDER") == "1")


def main():
    p = plan().report()
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
