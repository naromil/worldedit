"""qc_racecourse_grandstand.py — Quarterton's racecourse grandstand, from qckit templates (Shorts
batch 9: round-8 vote option A next to qc_royal_stables, "a racecourse grandstand"; pre-chosen,
no audience answer for this lot).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time"): the stand's top storey doesn't stop at its front wall.  It runs on as a
canopy two cells (sixteen blocks) out over the track, fifteen cells long, standing on nothing
(qckit spans over road cells), with the royal box's tower rising through its middle; from the
canopy a footbridge crosses the rest of the track to the judges' tower on the infield.  The
track itself is a two-lane ring round the lawn.

    ###################      S  the stand (row 1: 6 storeys, row 2: 5) and its canopy on
    #SSSSSSRRRSSSSSS#W#         storey 4 over track rows 3-4 (spans)
    #SSSSSSRRRSSSSSS#W#      R  royal box tower (9)   W  number board tower (7)
    ttttttttttttttttttt      J  judges' tower (5), its bridge on storey 4 to the canopy
    ttttttttttttttttttt      t  the track   ~  the infield lawn
    tt~~~~~~~~~~~~~~~tt      P  weighing room   B  stable block   y  saddling paddock
    tt~~~~~~~J~~~~~~~tt
    tt~~~~~~~~~~~~~~~tt
    ttttttttttttttttttt
    ttttttttttttttttttt
    #PPPP#yyyyyy#BBBBB#
    #PPPP#yyyyyy#BBBBB#
    ###################

Blocks: the stand in smooth quartz (white-painted) on dark-oak frames with red-nether-brick
dressings and deepslate-tile roofs; the royal box with a copper roof and a gold crown; the
stables in stripped-birch with dark-oak frames; the track in dirt path and coarse dirt with a
white birch rail.

    python3 builds/qc_racecourse_grandstand.py
    QC_RENDER=1 python3 builds/qc_racecourse_grandstand.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan, soften                                  # noqa: E402

NAME = "qc_racecourse_grandstand"
NAMES = {"S": "Grandstand", "R": "Royal box", "W": "Number board", "J": "Judges' tower",
         "P": "Weighing room", "B": "Stable block", "t": "Track", "~": "Infield",
         "y": "Saddling paddock", "#": "Course road"}
BUILD_ORDER = ["S", "R", "W", "J", "P", "B"]

LAYOUT = """
    ###################
    #SSSSSSRRRSSSSSS#W#
    #SSSSSSRRRSSSSSS#W#
    ttttttttttttttttttt
    ttttttttttttttttttt
    tt~~~~~~~~~~~~~~~tt
    tt~~~~~~~J~~~~~~~tt
    tt~~~~~~~~~~~~~~~tt
    ttttttttttttttttttt
    ttttttttttttttttttt
    #PPPP#yyyyyy#BBBBB#
    #PPPP#yyyyyy#BBBBB#
    ###################
"""
ROWS = [r.strip() for r in LAYOUT.strip("\n").splitlines()]
STOREYS = {}
for z, row in enumerate(ROWS):
    for x, ch in enumerate(row):
        n = {"S": 6 if z == 1 else 5, "R": 9, "W": 7, "J": 5, "P": 2, "B": 2}.get(ch)
        if n:
            STOREYS[(x, z)] = n
CANOPY = {(x, z): (4, 5) for x in range(1, 16) for z in (3, 4)}
BRIDGE = {(9, 5): (4, 5)}

TRACK = dict(
    floor={1: "minecraft:coarse_dirt", 2: "minecraft:dirt_path",
           3: "minecraft:dirt_path", 4: "minecraft:coarse_dirt"},
    joint={1: "minecraft:birch_fence"}, over=None, post=None,
    medallion="minecraft:coarse_dirt", centre="minecraft:coarse_dirt")
LAWN = dict(TRACK, floor={1: "minecraft:birch_planks", 2: "minecraft:grass_block",
                          3: "minecraft:grass_block", 4: "minecraft:moss_block"},
            joint={1: "minecraft:birch_fence"},
            medallion="minecraft:grass_block", centre="minecraft:grass_block")
ROAD = dict(TRACK, floor={1: "minecraft:smooth_stone", 2: "minecraft:polished_andesite",
                          3: "minecraft:smooth_stone", 4: "minecraft:polished_andesite"},
            joint={1: "minecraft:lantern"}, medallion="minecraft:red_nether_bricks",
            centre="minecraft:lantern")
PADDOCK = dict(TRACK, floor={1: "minecraft:gravel", 2: "minecraft:grass_block",
                             3: "minecraft:grass_block", 4: "minecraft:grass_block"},
               joint={1: "minecraft:dark_oak_fence"},
               medallion="minecraft:gravel", centre="minecraft:grass_block")

STAND = dict(
    frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:dark_oak_log",
    floor="minecraft:dark_oak_planks", wall="minecraft:smooth_quartz",
    glass="create:framed_glass",
    row="minecraft:red_nether_brick_stairs", coping="minecraft:red_nether_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:red_nether_brick_slab",
    capital="minecraft:chiseled_quartz_block", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:dark_oak_fence", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:rose_bush",
    finial="minecraft:lantern", crown="minecraft:chiseled_quartz_block",
    accent="minecraft:red_nether_bricks", trim="minecraft:red_nether_brick_stairs",
    rail="minecraft:dark_oak_fence", balcony="minecraft:red_nether_brick_slab",
    shutter=None, deck="minecraft:dark_oak_planks")
ROYAL = dict(STAND, roof="minecraft:waxed_cut_copper_stairs",
             roof_slab="minecraft:waxed_cut_copper_slab", roof_full="minecraft:waxed_cut_copper",
             crown="minecraft:gold_block", capital="minecraft:gold_block")
STABLE = dict(STAND, wall="minecraft:stripped_birch_wood", accent="minecraft:dark_oak_planks",
              row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
              trim="minecraft:dark_oak_stairs", sill="minecraft:dark_oak_slab",
              shutter="minecraft:dark_oak_trapdoor", gable="minecraft:stripped_birch_wood")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern"],
    planter="minecraft:moss_block", flower=["minecraft:red_tulip", "minecraft:white_tulip"],
    seat="minecraft:dark_oak_stairs", goods=["minecraft:hay_block", "minecraft:barrel"],
    awning=["minecraft:red_wool", "minecraft:white_wool"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("t", blocks=TRACK)
    p.road("~", blocks=LAWN)
    p.road("y", blocks=PADDOCK)
    p.building("S", "hall", blocks=STAND, storeys=STOREYS, roof="flat", span=CANOPY,
               doors=[(3, 2, "S"), (12, 2, "S")], door_width=3,
               facade_ground="arcade", facade=["balcony", "french"], facade_top="arched",
               facade_end="pilastered", portal=True)
    p.building("R", "tower", blocks=ROYAL, storeys=STOREYS, roof="mansard", roof_steep=6,
               piers="thick", doors=[(8, 1, "N")], facade_ground="arched",
               facade=["balcony", "twin"], facade_top="oculus",
               finish=soften(cap="minecraft:red_nether_brick_stairs",
                             base="minecraft:red_nether_bricks"))
    p.building("W", "tower", blocks=STAND, storeys=STOREYS, roof="hip",
               doors=[(17, 2, "S")], facade_ground="framed", facade="oculus")
    p.building("J", "tower", blocks=ROYAL, storeys=STOREYS, roof="hip", span=BRIDGE,
               doors=[(9, 6, "S")], facade_ground="arched", facade="twin",
               facade_top="lancet")
    p.building("P", "manor", blocks=STAND, storeys=STOREYS, roof="hip",
               doors=[(2, 10, "N")], door_width=3)
    p.building("B", "workshop", blocks=STABLE, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=8, doors=[(15, 10, "N")], door_width=3)
    p.decor(DECOR, density=0.6, yards="~y")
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
