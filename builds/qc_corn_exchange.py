"""qc_corn_exchange.py — Quarterton's corn exchange, from qckit templates (Shorts batch 9:
round-8 vote option A next to qc_coaching_inn, "a corn exchange"; pre-chosen, no audience
answer for this lot).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time"): the exchange is a cross, not a block.  Its crossing is a five-by-five
tower of trading floors round a hollow three-by-three hall that rises five storeys straight into
a steep copper pyramid; four lower arms reach out to the market on every side.  From two
opposite corners a staircase of granaries climbs diagonally away from it, one cell a step and
one storey a step, from two storeys to seven, so the whole plan turns like a pinwheel.

    #################
    #TT####NNN###G###      X  crossing (5 storeys, hollow 3x3 open to the pyramid)
    #TT####NNN###GG##      N  north/south arms (3, gables along z)
    #######NNN####GG#      W  west/east arms (3, gables along x)
    ######XXXXX####G#      G  granary staircases (2 -> 7 storeys, diagonal)
    ###WWWXXXXXWWW###      T  clock tower (10)   K  coffee house (3)
    ###WWWXXXXXWWW###      #  the market square
    ###WWWXXXXXWWW###
    #G####XXXXX######
    #GG####SSS####KK#
    ##GG###SSS####KK#
    ###G###SSS#######
    #################

Blocks: the exchange in calcite (a Portland-stone look) on polished-andesite frames with
stone-brick dressings, deepslate-tile gables and a waxed oxidized-copper pyramid; the granaries
in mud brick on dark-oak frames with bricks for dressings; the clock tower calcite and copper;
the square in smooth stone and polished andesite with chiseled-stone medallions.

    python3 builds/qc_corn_exchange.py
    QC_RENDER=1 python3 builds/qc_corn_exchange.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan, soften                                  # noqa: E402

NAME = "qc_corn_exchange"
NAMES = {"X": "Exchange hall", "N": "North and south arms", "W": "West and east arms",
         "S": "North and south arms", "G": "Granaries", "T": "Clock tower",
         "K": "Coffee house", "#": "Market square"}
BUILD_ORDER = ["X", "N", "S", "W", "G", "T", "K"]

W_, H_ = 17, 13
grid = [["#"] * W_ for _ in range(H_)]
STOREYS = {}


def put(ch, cells, n):
    for x, z in cells:
        grid[z][x] = ch
        STOREYS[(x, z)] = n


put("X", [(x, z) for x in range(6, 11) for z in range(4, 9)], 5)
put("N", [(x, z) for x in range(7, 10) for z in range(1, 4)], 3)
put("S", [(x, z) for x in range(7, 10) for z in range(9, 12)], 3)
put("W", [(x, z) for z in range(5, 8) for x in list(range(3, 6)) + list(range(11, 14))], 3)
STAIR_NE = [(13, 1), (13, 2), (14, 2), (14, 3), (15, 3), (15, 4)]
STAIR_SW = [(3, 11), (3, 10), (2, 10), (2, 9), (1, 9), (1, 8)]
for i, (a, b) in enumerate(zip(STAIR_NE, STAIR_SW)):
    put("G", [a, b], 2 + i)
put("T", [(1, 1), (2, 1), (1, 2), (2, 2)], 10)
put("K", [(14, 9), (15, 9), (14, 10), (15, 10)], 3)
LAYOUT = "\n".join("".join(r) for r in grid)
HALL = {(x, z): (0, 5) for x in (7, 8, 9) for z in (5, 6, 7)}

SQUARE = dict(
    floor={1: "minecraft:smooth_stone", 2: "minecraft:polished_andesite",
           3: "minecraft:smooth_stone", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:lantern")

EXCH = dict(
    frame="minecraft:polished_andesite", beam="minecraft:polished_andesite",
    quoin="minecraft:polished_andesite",
    floor="minecraft:oak_planks", wall="minecraft:calcite", glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:stone_brick_wall", flight="minecraft:oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_stone_bricks",
    accent="minecraft:stone_bricks", trim="minecraft:stone_brick_stairs",
    rail="minecraft:dark_oak_fence", balcony="minecraft:stone_brick_slab", shutter=None,
    gable="minecraft:calcite", deck="minecraft:smooth_stone")
DOME = dict(EXCH, roof="minecraft:waxed_oxidized_cut_copper_stairs",
            roof_slab="minecraft:waxed_oxidized_cut_copper_slab",
            roof_full="minecraft:waxed_oxidized_cut_copper")
GRAIN = dict(EXCH, wall="minecraft:mud_bricks", frame="minecraft:dark_oak_log",
             beam="minecraft:dark_oak_log", quoin="minecraft:dark_oak_log",
             accent="minecraft:bricks", row="minecraft:brick_stairs",
             coping="minecraft:brick_stairs", trim="minecraft:brick_stairs",
             sill="minecraft:brick_slab", capital="minecraft:bricks",
             floor="minecraft:spruce_planks", door="minecraft:spruce_door",
             shutter="minecraft:spruce_trapdoor", gable="minecraft:mud_bricks")
TOWER = dict(DOME, crown="minecraft:waxed_oxidized_cut_copper")
CAFE = dict(GRAIN, wall="minecraft:bricks", accent="minecraft:calcite",
            row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
            trim="minecraft:stone_brick_stairs", sill="minecraft:stone_brick_slab",
            capital="minecraft:calcite", gable="minecraft:bricks")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_poppy"],
    planter="minecraft:rooted_dirt", flower=["minecraft:poppy", "minecraft:grass"],
    seat="minecraft:oak_stairs",
    goods=["minecraft:hay_block", "minecraft:barrel", "minecraft:composter"],
    awning=["minecraft:yellow_wool", "minecraft:white_wool"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=SQUARE)
    p.building("X", "hall", blocks=DOME, storeys=STOREYS, roof="hip", roof_rise=22,
               hollow=HALL, hollow_top="roof",
               doors=[(6, 4, "N"), (10, 8, "S")], door_width=1,
               facade_ground="arcade", facade=["pilastered", "arched"], facade_top="oculus")
    p.building("N", "library", blocks=EXCH, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(8, 1, "N")], door_width=3, portal=True)
    p.building("S", "library", blocks=EXCH, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(8, 11, "S")], door_width=3, portal=True)
    p.building("W", "library", blocks=EXCH, storeys=STOREYS, roof="gable", roof_axis="x",
               doors=[(3, 6, "W"), (13, 6, "E")], door_width=3, portal=True)
    p.building("G", "warehouse", blocks=GRAIN, storeys=STOREYS, roof="hip",
               doors=[(13, 1, "W"), (3, 11, "E")],
               facade_ground="framed", facade=["louvred", "framed"], facade_top="oculus")
    p.building("T", "tower", blocks=TOWER, storeys=STOREYS, roof="mansard", roof_steep=6,
               piers="thick", doors=[(2, 2, "S")], facade_ground="arched", facade="twin",
               facade_top="lancet",
               facade_at={(cx, cz, 9, s): "oculus" for cx in (1, 2) for cz in (1, 2)
                          for s in "NESW"},
               finish=soften(cap="minecraft:stone_brick_stairs",
                             base="minecraft:polished_andesite"))
    p.building("K", "villa", blocks=CAFE, storeys=STOREYS, roof="hip",
               doors=[(14, 9, "N")], facade_ground="arcade", facade=["balcony", "arched"])
    p.decor(DECOR, density=0.65)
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
