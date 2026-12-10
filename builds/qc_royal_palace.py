"""qc_royal_palace.py — Quarterton's royal palace, from qckit templates (Shorts batch 7: round-6
vote option A next to qc_museum, "a royal palace"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a palace round its court of honour with the
parterres behind, not one block.  The signature move is the throne hall in the middle: a 5 x
5-cell ring of state rooms, four storeys, round a pillar-free hall (qckit's `hollow`, T61)
that opens straight up into a tall slate pyramid (`hollow_top="roof"`), the dome of the whole
composition.  Brick-and-stone logis wings run out either side of it and two long wings with
taller end pavilions frame the court.

    #################
    #ggggggggggggggg#     D  the throne hall: a ring of state rooms (four storeys) round a
    #ggggggggggggggg#        hollow 3 x 3, open to its pyramid
    ######DDDDD######     L  the logis: two blocks either side (four storeys, mansards)
    #CCLLLDDDDDLLLEE#     C E  the court wings: 2 x 8, three storeys, four-storey end
    #CCLLLDDDDDLLLEE#        pavilions
    #CC###DDDDD###EE#     c  the court of honour
    #CC#ccDDDDDcc#EE#     g  the parterres
    #CC#cc#####cc#EE#     #  avenues
    #CC#ccccccccc#EE#
    #CC#ccccccccc#EE#
    #CC#ccccccccc#EE#
    #################

Every block was chosen for this palace (qckit has no defaults; the museum next door is buff
terracotta, so the palace is brick and white stone, the Cour de Marbre's colours):

  palace     red brick with smooth-quartz frames and quoins, quartz-pillar dressings,
             smooth-quartz cornices, a deepslate-tile (slate) mansard and pyramid,
             end-rod finials on the crowns, glowstone set in the walls
  court      polished diorite and smooth quartz with quartz-brick medallions and fountains
  parterres  grass and moss with quartz paths, azalea hedges and birch
  avenues    polished diorite and smooth stone, sea lanterns on the joints

    python3 builds/qc_royal_palace.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_royal_palace.py   # render-only twin -> vision/out/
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

NAME = "qc_royal_palace"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"D": "Throne hall", "L": "Logis", "C": "West wing", "E": "East wing",
         "c": "Court of honour", "g": "Parterre", "#": "Avenue"}
BUILD_ORDER = ["D", "L", "C", "E"]

LAYOUT = """
    #################
    #ggggggggggggggg#
    #ggggggggggggggg#
    ######DDDDD######
    #CCLLLDDDDDLLLEE#
    #CCLLLDDDDDLLLEE#
    #CC###DDDDD###EE#
    #CC#ccDDDDDcc#EE#
    #CC#cc#####cc#EE#
    #CC#ccccccccc#EE#
    #CC#ccccccccc#EE#
    #CC#ccccccccc#EE#
    #################
"""
HEIGHTS = """
    .................
    .................
    .................
    ......44444......
    .444444444444444.
    .444444444444444.
    .33...44444...33.
    .33...44444...33.
    .33...........33.
    .33...........33.
    .44...........44.
    .44...........44.
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the throne hall: no unit in the middle 3 x 3, one room from the floor to the pyramid
THRONE = {(cx, cz): (0, 4) for cx in (7, 8, 9) for cz in (4, 5, 6)}

AVENUE = dict(
    floor={1: "minecraft:smooth_stone", 2: "minecraft:polished_diorite",
           3: "minecraft:smooth_stone", 4: "minecraft:polished_diorite"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:quartz_bricks", centre="minecraft:sea_lantern")
COURT = dict(AVENUE, floor={1: "minecraft:polished_diorite", 2: "minecraft:smooth_quartz",
                           3: "minecraft:polished_diorite", 4: "minecraft:smooth_quartz"},
             medallion="minecraft:quartz_bricks", centre="minecraft:water")
PARTERRE = dict(AVENUE, floor={1: "minecraft:smooth_quartz", 2: "minecraft:quartz_bricks",
                               3: "minecraft:moss_block", 4: "minecraft:grass_block"},
                over={2: "minecraft:azalea_leaves"},
                medallion="minecraft:quartz_bricks", centre="minecraft:water")

PALACE = dict(
    frame="minecraft:smooth_quartz", beam="minecraft:smooth_quartz",
    quoin="minecraft:smooth_quartz",
    floor="minecraft:dark_oak_planks", wall="minecraft:bricks",
    glass="create:framed_glass",
    row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:smooth_quartz_slab",
    capital="minecraft:chiseled_quartz_block", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:diorite_wall", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:end_rod", crown="minecraft:chiseled_quartz_block",
    accent="minecraft:quartz_pillar", trim="minecraft:smooth_quartz_stairs",
    rail="minecraft:diorite_wall", balcony="minecraft:smooth_quartz_slab",
    shutter=None)
LOGIS = dict(PALACE, floor="minecraft:spruce_planks")

DECOR = dict(
    pot=["minecraft:potted_white_tulip", "minecraft:potted_azalea_bush",
         "minecraft:potted_red_tulip"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:white_tulip", "minecraft:red_tulip", "minecraft:lily_of_the_valley",
            "minecraft:grass"],
    seat="minecraft:dark_oak_stairs",
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves"],
    post="minecraft:diorite_wall", lamp="minecraft:sea_lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves",
    basin="minecraft:diorite_wall")

COLUMNS = {"D": soften(cap="minecraft:smooth_quartz_stairs", base="minecraft:quartz_bricks")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=AVENUE)
    p.road("c", blocks=COURT)
    p.road("g", blocks=PARTERRE)
    p.building("D", "hall", blocks=PALACE, storeys=STOREYS, roof="hip", roof_rise=20,
               piers="thick", partition="rooms", hollow=THRONE, hollow_top="roof",
               doors=[(8, 7, "S"), (8, 3, "N")], door_width=3,
               facade_ground="arcade", facade=["arched", "pilastered"], facade_top="oculus",
               portal=True, finish=COLUMNS["D"])
    p.building("L", "manor", blocks=LOGIS, storeys=STOREYS, roof="mansard", roof_steep=2,
               doors=[(4, 5, "S"), (12, 5, "S")], facade_ground="arcade")
    for ch, cx in (("C", 1), ("E", 14)):
        p.building(ch, "manor", blocks=LOGIS, storeys=STOREYS, roof="mansard", roof_steep=2,
                   doors=[(cx + (1 if ch == "C" else 0), 11, "S"),
                          (cx + (1 if ch == "C" else 0), 7, "E" if ch == "C" else "W")],
                   facade_ground="arcade", facade_end="bay")
    p.decor(DECOR, density=0.6, yards="g", variety="order")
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
