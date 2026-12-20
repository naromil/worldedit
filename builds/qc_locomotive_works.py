"""qc_locomotive_works.py — Quarterton's locomotive works, from qckit templates (Shorts batch 9:
round-8 vote option A next to qc_steelworks, "a locomotive works"; pre-chosen, no audience answer
for this lot).

Unconventional massing (user, 2026-12-20: "make the overall shape of the building complex less
predictable this time"): the erecting shop doesn't stand on the ground.  It is a glass-and-iron
hall 15 cells long carried three storeys up on ten brick legs, straight over a three-track rail
yard (qckit spans over road cells), so the engines run under the building that makes them; its
middle bay rises one storey higher as a clerestory.  Below it the roundhouse is a ring of engine
stalls round a hollow three-by-three turning hall that opens straight into a tall pyramid roof.

    #################
    rLrrrLrrrLrrrLrLr      L  brick legs (6 storeys); the hall E spans every r cell of
    rrrrrrrrrrrrrrrrr         rows 1-3 between x 1 and 15 from storey 3 (row 2: to 7)
    rLrrrLrrrLrrrLrLr      r  the rail yard
    #################
    #HHHHH#OOOO#WW#K#      H  roundhouse (ring of 2, hollow 3x3 open to a pyramid roof)
    #HHHHH#OOOO#WW#K#      O  drawing office   W  water tower (8)   K  coaling tower (6)
    #HHHHH###########      B  boiler shop       c  chimney (11)     S  sand house
    #HHHHH#BBBBBc#SS#
    #HHHHH#BBBBB##SS#
    #################

Blocks: the hall in deepslate bricks with waxed exposed-copper mullions and a copper roof (an
iron shed gone green-brown); legs and roundhouse in red brick with polished-andesite dressings
and deepslate-tile roofs; the yard in gravel and andesite with spruce sleepers on the joints.

    python3 builds/qc_locomotive_works.py
    QC_RENDER=1 python3 builds/qc_locomotive_works.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan, soften                                  # noqa: E402

NAME = "qc_locomotive_works"
NAMES = {"E": "Erecting shop", "H": "Roundhouse", "O": "Drawing office", "W": "Water tower",
         "K": "Coaling tower", "B": "Boiler shop", "c": "Chimney", "S": "Sand house",
         "r": "Rail yard", "#": "Works road"}
BUILD_ORDER = ["E", "H", "W", "K", "O", "B", "c", "S"]

LAYOUT = """
    #################
    rErrrErrrErrrErEr
    rrrrrrrrrrrrrrrrr
    rErrrErrrErrrErEr
    #################
    #HHHHH#OOOO#WW#K#
    #HHHHH#OOOO#WW#K#
    #HHHHH###########
    #HHHHH#BBBBBc#SS#
    #HHHHH#BBBBB##SS#
    #################
"""
ROWS = [r.strip() for r in LAYOUT.strip("\n").splitlines()]
STOREYS = {(x, 1): 6 for x in range(17) if ROWS[1][x] == "E"}
STOREYS.update({(x, 3): 6 for x in range(17) if ROWS[3][x] == "E"})
HALL = {}
for x in range(1, 16):
    for z, hi in ((1, 6), (2, 7), (3, 6)):
        if ROWS[z][x] != "E":
            HALL[(x, z)] = (3, hi)
for z in range(5, 10):
    for x in range(1, 6):
        STOREYS[(x, z)] = 2
for c in [(x, z) for z in (5, 6) for x in range(7, 11)]:
    STOREYS[c] = 3
STOREYS.update({(12, 5): 8, (13, 5): 8, (12, 6): 8, (13, 6): 8, (15, 5): 6, (15, 6): 6})
STOREYS.update({(x, z): 2 for z in (8, 9) for x in range(7, 12)})
STOREYS.update({(12, 8): 11, (14, 8): 2, (15, 8): 2, (14, 9): 2, (15, 9): 2})
TURNING = {(x, z): (0, 2) for x in (2, 3, 4) for z in (6, 7, 8)}

RAIL = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:gravel",
           3: "minecraft:andesite", 4: "minecraft:gravel"},
    joint={1: "minecraft:lantern", 2: "minecraft:stripped_spruce_wood",
           3: "minecraft:stripped_spruce_wood", 4: "minecraft:stripped_spruce_wood"},
    over=None, post=None, medallion="minecraft:gravel", centre="minecraft:gravel")
ROAD = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:andesite",
           3: "minecraft:polished_andesite", 4: "minecraft:andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:lantern")

SHED = dict(
    frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
    quoin="minecraft:polished_blackstone",
    floor="minecraft:spruce_planks", wall="minecraft:deepslate_bricks",
    glass="create:framed_glass",
    row="minecraft:deepslate_brick_stairs", coping="minecraft:deepslate_brick_stairs",
    roof="minecraft:waxed_exposed_cut_copper_stairs",
    roof_slab="minecraft:waxed_exposed_cut_copper_slab",
    roof_full="minecraft:waxed_exposed_cut_copper", sill="minecraft:deepslate_brick_slab",
    capital="minecraft:chiseled_deepslate", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:iron_door",
    parapet="minecraft:iron_bars", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:coarse_dirt", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_deepslate",
    accent="minecraft:waxed_exposed_copper", trim="minecraft:deepslate_brick_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:deepslate_brick_slab", shutter=None,
    deck="minecraft:polished_deepslate")
BRICK = dict(SHED, wall="minecraft:bricks", frame="minecraft:polished_andesite",
             beam="minecraft:polished_andesite", quoin="minecraft:polished_andesite",
             accent="minecraft:polished_andesite", row="minecraft:andesite_stairs",
             coping="minecraft:andesite_stairs", trim="minecraft:andesite_stairs",
             sill="minecraft:andesite_slab", capital="minecraft:polished_andesite",
             roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
             roof_full="minecraft:deepslate_tiles", door="minecraft:spruce_door",
             crown="minecraft:polished_andesite")
OFFICE = dict(BRICK, wall="minecraft:mud_bricks", frame="minecraft:dark_oak_log",
              beam="minecraft:dark_oak_log", quoin="minecraft:dark_oak_log",
              accent="minecraft:bricks", door="minecraft:dark_oak_door",
              shutter="minecraft:dark_oak_trapdoor")
TANK = dict(BRICK, roof="minecraft:waxed_exposed_cut_copper_stairs",
            roof_slab="minecraft:waxed_exposed_cut_copper_slab",
            roof_full="minecraft:waxed_exposed_cut_copper")

DECOR = dict(
    pot=["minecraft:potted_fern"], planter="minecraft:coarse_dirt",
    flower=["minecraft:grass"], seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:coal_block", "minecraft:chest"],
    logs="minecraft:stripped_spruce_log", post="minecraft:spruce_fence",
    lamp="minecraft:lantern")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("r", blocks=RAIL)
    legs = sorted(c for c in STOREYS if ROWS[c[1]][c[0]] == "E")
    p.building("E", "warehouse", blocks=SHED, storeys=STOREYS, roof="gable", roof_axis="x",
               span=HALL, doors=[(x, z, "N" if z == 1 else "S") for x, z in legs],
               facade="mullioned", facade_ground="arched", facade_end="oculus",
               facade_top="louvred")
    p.building("H", "hall", blocks=BRICK, storeys=STOREYS, roof="hip", roof_rise=18,
               hollow=TURNING, hollow_top="roof",
               doors=[(3, 9, "S"), (5, 7, "E"), (3, 5, "N")], door_width=3,
               facade_ground="arcade", facade="arched", portal=True)
    p.building("O", "manor", blocks=OFFICE, storeys=STOREYS, roof="hip",
               doors=[(8, 6, "S")], door_width=3)
    p.building("W", "tower", blocks=TANK, storeys=STOREYS, roof="mansard", roof_steep=6,
               piers="thick", doors=[(12, 6, "S")], facade_ground="arched",
               facade="diaper", facade_top="louvred",
               finish=soften(cap="minecraft:andesite_stairs", base="minecraft:polished_andesite"))
    p.building("K", "tower", blocks=SHED, storeys=STOREYS, roof="flat", piers="2x2",
               doors=[(15, 6, "S")], facade="louvred", facade_ground="framed")
    p.building("B", "workshop", blocks=BRICK, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=8, doors=[(9, 8, "N")], door_width=3)
    p.building("c", "tower", blocks=BRICK, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(12, 8, "N")], facade="diaper", facade_ground="framed",
               finish=soften(cap="minecraft:brick_stairs", base="minecraft:polished_andesite"))
    p.building("S", "warehouse", blocks=BRICK, storeys=STOREYS, roof="hip",
               doors=[(14, 8, "N")])
    p.decor(DECOR, density=0.6)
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
