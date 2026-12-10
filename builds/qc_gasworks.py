"""qc_gasworks.py — Quarterton's gasworks, from qckit templates (Shorts batch 7: round-6 vote
option A next to qc_power_station, "a gasworks"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a whole gasworks, not one holder.  The
signature move is the row of three gasholders: 3 x 3 rings of units five storeys high, each
round a hollow core with no floor or post in it (qckit's `hollow`, T61) that opens straight up
into its tall hip (`hollow_top="roof"`), so each reads as a drum under a cone.  Behind them
the retort house's middle bay is one room three storeys high with its framework showing
(`floorless`), and a twelve-storey chimney stands at the end of the row.

    ################
    #XXX#YYY#ZZZ#T##     X Y Z  three gasholders: 3 x 3 rings, five storeys, a hollow core
    #XXX#YYY#ZZZ####     T  the chimney (twelve storeys)
    #XXX#YYY#ZZZ#OO#     O  the works office
    ################     R  the retort house: 11 x 3, three storeys, the middle row floorless
    #RRRRRRRRRRR#PP#     P  the purifier house
    #RRRRRRRRRRR#PP#     y  the coal yard
    #RRRRRRRRRRR#PP#     #  works roads
    ################
    #yyyyyyyyyyyyyy#
    ################

Every block was chosen for this works (qckit has no defaults):

  holders    weathered-copper drums on polished-blackstone frames and quoins, blackstone-
             brick cornices and hips, iron-bar rails round the galleries
  retorts    yellow-grey (smooth stone and andesite) over a red-brick ground storey,
             blackstone frames, louvred clerestories, a deepslate-tile gable
  chimney    bricks with polished-blackstone dressings, a blackstone cap
  office     bricks and calcite, a slate hip
  roads      andesite and polished andesite, lanterns on the joints
  coal yard  gravel, coarse dirt and basalt stockpiles

    python3 builds/qc_gasworks.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_gasworks.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_gasworks"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"X": "Gasholder one", "Y": "Gasholder two", "Z": "Gasholder three",
         "T": "Chimney", "O": "Works office", "R": "Retort house", "P": "Purifier house",
         "y": "Coal yard", "#": "Works road"}
BUILD_ORDER = ["R", "X", "Y", "Z", "T", "P", "O"]

LAYOUT = """
    ################
    #XXX#YYY#ZZZ#T##
    #XXX#YYY#ZZZ####
    #XXX#YYY#ZZZ#OO#
    ################
    #RRRRRRRRRRR#PP#
    #RRRRRRRRRRR#PP#
    #RRRRRRRRRRR#PP#
    ################
    #yyyyyyyyyyyyyy#
    ################
"""
HEIGHTS = """
    ................
    .555.555.555.c..
    .555.555.555....
    .555.555.555.22.
    ................
    .33333333333.22.
    .33333333333.22.
    .33333333333.22.
    ................
    ................
    ................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the retort house: its middle row is one room from the floor to the roof
RETORTS = {(cx, 6): (1, 3) for cx in range(2, 11)}

ROAD = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
           3: "minecraft:polished_andesite", 4: "minecraft:andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:polished_basalt", centre="minecraft:lantern")
YARD = dict(ROAD, floor={1: "minecraft:polished_andesite", 2: "minecraft:gravel",
                         3: "minecraft:coarse_dirt", 4: "minecraft:gravel"},
            joint={1: "minecraft:polished_andesite"},
            medallion="minecraft:smooth_basalt", centre="minecraft:smooth_basalt")

HOLDER = dict(
    frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
    quoin="minecraft:polished_blackstone",
    floor="minecraft:spruce_planks", wall="minecraft:weathered_copper",
    glass="create:framed_glass",
    row="minecraft:polished_blackstone_brick_stairs",
    coping="minecraft:polished_blackstone_brick_stairs",
    roof="minecraft:polished_blackstone_brick_stairs",
    roof_slab="minecraft:polished_blackstone_brick_slab",
    roof_full="minecraft:polished_blackstone_bricks",
    sill="minecraft:polished_blackstone_slab",
    capital="minecraft:chiseled_polished_blackstone", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:iron_door",
    parapet="minecraft:polished_blackstone_wall", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    accent="minecraft:cut_copper", trim="minecraft:polished_blackstone_brick_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:polished_blackstone_slab",
    shutter=None, finial="minecraft:lantern")
RETORT = dict(HOLDER, wall="minecraft:bricks", wall_upper="minecraft:smooth_stone",
              accent="minecraft:andesite", row="minecraft:stone_brick_stairs",
              coping="minecraft:stone_brick_stairs", trim="minecraft:stone_brick_stairs",
              roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
              roof_full="minecraft:deepslate_tiles", gable="minecraft:smooth_stone",
              sill="minecraft:stone_brick_slab", door=None)
CHIMNEY = dict(RETORT, wall="minecraft:bricks", wall_upper="minecraft:bricks",
               accent="minecraft:polished_blackstone", crown="minecraft:polished_blackstone_bricks",
               roof="minecraft:polished_blackstone_brick_stairs",
               roof_slab="minecraft:polished_blackstone_brick_slab",
               roof_full="minecraft:polished_blackstone_bricks",
               door="minecraft:iron_door")
OFFICE = dict(RETORT, wall="minecraft:bricks", wall_upper="minecraft:calcite",
              frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
              quoin="minecraft:stone_bricks", accent="minecraft:bricks",
              door="minecraft:spruce_door", shutter="minecraft:spruce_trapdoor")

DECOR = dict(
    pot=["minecraft:potted_dead_bush", "minecraft:potted_fern"],
    planter="minecraft:coarse_dirt", flower=["minecraft:grass", "minecraft:dead_bush"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:chest"],
    logs="minecraft:stripped_spruce_log",
    post="minecraft:polished_blackstone_wall", lamp="minecraft:lantern")

COLUMNS = {"T": soften(cap="minecraft:polished_blackstone_brick_stairs",
                       base="minecraft:polished_blackstone")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("y", blocks=YARD)
    for ch, cx in (("X", 2), ("Y", 6), ("Z", 10)):
        p.building(ch, "warehouse", row=False, blocks=HOLDER, storeys=STOREYS, roof="hip", roof_rise=12,
                   piers="dense", hollow={(cx, 2): (0, 5)}, hollow_top="roof",
                   doors=[(cx, 3, "S")], door_width=1, facade_ground="arched",
                   facade="louvred", facade_top="oculus")
    p.building("T", "tower", blocks=CHIMNEY, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(13, 1, "N")], facade_ground="arched", facade="diaper",
               facade_top="oculus", finish=COLUMNS["T"])
    p.building("O", "house", blocks=OFFICE, storeys=STOREYS, roof="hip",
               doors=[(13, 3, "S")], facade_ground="framed", facade="twin")
    p.building("R", "workshop", blocks=RETORT, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=10, floorless=RETORTS, doors=[(6, 7, "S"), (6, 5, "N")],
               door_width=3, facade_ground="arcade", facade="louvred", facade_end="oculus",
               portal=True)
    p.building("P", "workshop", blocks=RETORT, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(13, 7, "S")], facade_ground="framed", facade="louvred")
    p.decor(DECOR, density=0.6, yards="y", variety="order")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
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
