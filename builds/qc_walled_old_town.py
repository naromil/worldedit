"""qc_walled_old_town.py — Quarterton's walled old town, from qckit templates (Shorts batch 7:
round-6 vote option A next to qc_gatehouse, "a walled old town"; pre-chosen, no audience
answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a whole town inside its walls, not one gate.
The signature move is the ring: a crenellated curtain wall round the town with a round of
four steep-capped corner towers and a gatehouse spanning the town gate, and inside it a
market square under a church whose nave is one room three storeys high with its framework
showing (qckit's `floorless`, T61), its bell tower standing over the square.

    #################
    #TWWWWWWWWWWWWWT#     W  the curtain wall: two storeys, crenellated, a gatehouse
    #W#############W#        spanning the town gate (bottom middle)
    #W#HH#CCCCC#II#W#     T  four corner towers (four storeys, steep caps)
    #W#HH#CCCCC#II#W#     C  the church: 5 x 3, its nave floorless to the roof
    #W#HH#CCCCC#II#W#     K  the bell tower (eight storeys)
    #W#####K#######W#     H I J L N  burgher houses round the square
    #W#mmmmmmmmmmm#W#     m  the market square
    #W#mmmmmmmmmmm#W#     #  lanes
    #W#############W#
    #W#JJJ#LLL#NNN#W#
    #W#JJJ#LLL#NNN#W#
    #W#############W#
    #TWWWWWW#WWWWWWT#
    #################

Every block was chosen for this town (qckit has no defaults; the gatehouse next door is
stone brick, so the town is older and rougher):

  walls      cobblestone weathered with mossy cobblestone, andesite frames, a
             cobblestone-wall parapet
  towers     the same stone, steep spruce caps with lantern finials
  church     calcite with andesite dressings and frames, lancet windows, a deepslate gable
  houses     timber-framed: dark-oak and spruce frames over calcite, white-terracotta and
             packed-mud infill on cobblestone ground storeys, spruce and dark-oak roofs
  lanes      cobblestone and andesite setts, lanterns on the joints
  square     andesite and cobblestone with a fountain

    python3 builds/qc_walled_old_town.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_walled_old_town.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_walled_old_town"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"W": "Town wall", "T": "Wall tower", "C": "Church", "K": "Bell tower",
         "H": "Weaver's house", "I": "Mercer's house", "J": "Baker's row",
         "L": "Guild hall", "N": "Tanner's row", "m": "Market square", "#": "Lane"}
BUILD_ORDER = ["W", "T", "C", "K", "L", "H", "I", "J", "N"]

LAYOUT = """
    #################
    #TWWWWWWWWWWWWWT#
    #W#############W#
    #W#HH#CCCCC#II#W#
    #W#HH#CCCCC#II#W#
    #W#HH#CCCCC#II#W#
    #W#####K#######W#
    #W#mmmmmmmmmmm#W#
    #W#mmmmmmmmmmm#W#
    #W#############W#
    #W#JJJ#LLL#NNN#W#
    #W#JJJ#LLL#NNN#W#
    #W#############W#
    #TWWWWWW#WWWWWWT#
    #################
"""
HEIGHTS = """
    .................
    .422222222222224.
    .2.............2.
    .2.33.33333.44.2.
    .2.33.33333.44.2.
    .2.33.33333.44.2.
    .2.....8.......2.
    .2.............2.
    .2.............2.
    .2.............2.
    .2.334.444.433.2.
    .2.334.444.433.2.
    .2.............2.
    .4222222.2222224.
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the church: its middle row is one nave from the floor to the roof
NAVE = {(cx, 4): (1, 3) for cx in (7, 8, 9)}
# the gatehouse: the wall's upper storey spans the town gate
GATE = {(8, 13): (1, 2)}

LANE = dict(
    floor={1: "minecraft:cobblestone", 2: "minecraft:andesite",
           3: "minecraft:cobblestone", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:polished_andesite", centre="minecraft:lantern")
SQUARE = dict(LANE, floor={1: "minecraft:cobblestone", 2: "minecraft:andesite",
                           3: "minecraft:polished_andesite", 4: "minecraft:andesite"},
              medallion="minecraft:mossy_cobblestone", centre="minecraft:water")

WALL = dict(
    frame="minecraft:andesite", beam="minecraft:andesite", quoin="minecraft:andesite",
    floor="minecraft:spruce_planks", wall="minecraft:cobblestone",
    wall_mix={"minecraft:mossy_cobblestone": 0.25},
    glass="create:framed_glass",
    row="minecraft:cobblestone_stairs", coping="minecraft:cobblestone_stairs",
    roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
    roof_full="minecraft:spruce_planks", sill="minecraft:cobblestone_slab",
    capital="minecraft:polished_andesite", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:cobblestone_wall", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    deck="minecraft:cobblestone", finial="minecraft:lantern",
    accent="minecraft:andesite", trim="minecraft:cobblestone_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:spruce_slab",
    shutter="minecraft:spruce_trapdoor")
CHURCH = dict(WALL, wall="minecraft:calcite", wall_mix={}, frame="minecraft:polished_andesite",
              beam="minecraft:polished_andesite", quoin="minecraft:polished_andesite",
              accent="minecraft:polished_andesite", row="minecraft:andesite_stairs",
              coping="minecraft:andesite_stairs", trim="minecraft:andesite_stairs",
              roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
              roof_full="minecraft:deepslate_tiles", gable="minecraft:calcite",
              sill="minecraft:andesite_slab", door="minecraft:dark_oak_door", shutter=None)
HOUSE_A = dict(WALL, wall="minecraft:cobblestone", wall_upper="minecraft:calcite", wall_mix={},
               frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
               quoin="minecraft:dark_oak_log", accent="minecraft:dark_oak_log",
               roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
               roof_full="minecraft:dark_oak_planks", gable="minecraft:calcite")
HOUSE_B = dict(HOUSE_A, wall_upper="minecraft:packed_mud", frame="minecraft:spruce_log",
               beam="minecraft:spruce_log", quoin="minecraft:spruce_log",
               accent="minecraft:spruce_log", roof="minecraft:spruce_stairs",
               roof_slab="minecraft:spruce_slab", roof_full="minecraft:spruce_planks",
               gable="minecraft:packed_mud")
HOUSE_C = dict(HOUSE_A, wall_upper="minecraft:white_terracotta",
               roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
               roof_full="minecraft:deepslate_tiles", gable="minecraft:white_terracotta")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_dandelion"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:red_tulip", "minecraft:dandelion", "minecraft:grass"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:hay_block", "minecraft:pumpkin"],
    logs="minecraft:stripped_spruce_log",
    awning=["minecraft:red_wool", "minecraft:white_wool"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    basin="minecraft:cobblestone_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=LANE)
    p.road("m", blocks=SQUARE)
    p.building("W", "house", blocks=WALL, storeys=STOREYS, roof="flat", piers="dense",
               span=GATE,
               doors=[(8, 1, "S"), (1, 7, "E"), (15, 7, "W"), (4, 13, "N"), (12, 13, "N")],
               facade_ground="diaper", facade="arched", facade_end="oculus")
    p.building("T", "tower", blocks=WALL, storeys=STOREYS, roof="mansard", roof_steep=9,
               piers="2x2", doors=[(1, 1, "N"), (15, 1, "N"), (1, 13, "S"), (15, 13, "S")],
               facade_ground="framed", facade="arched", facade_top="oculus")
    p.building("C", "chapel", blocks=CHURCH, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=12, floorless=NAVE, doors=[(8, 3, "N"), (6, 5, "S")],
               facade_end="oculus")
    p.building("K", "tower", blocks=CHURCH, storeys=STOREYS, roof="mansard", roof_steep=9,
               doors=[(7, 6, "S")], facade="lancet", facade_top="oculus")
    p.building("H", "cottage", blocks=HOUSE_A, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(3, 5, "S")], facade="timber")
    p.building("I", "townhouse", blocks=HOUSE_B, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(12, 5, "S")])
    p.building("J", "cottage", blocks=HOUSE_B, storeys=STOREYS, roof="gable", roof_axis="x",
               doors=[(4, 10, "N")], facade="timber", facade_ground="framed")
    p.building("L", "manor", blocks=HOUSE_C, storeys=STOREYS, roof="hip",
               doors=[(8, 10, "N")], door_width=3)
    p.building("N", "townhouse", blocks=HOUSE_A, storeys=STOREYS, roof="gable", roof_axis="x",
               doors=[(12, 10, "N")])
    p.decor(DECOR, density=0.7, variety="order")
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
