"""qc_coaching_inn.py — Quarterton's coaching inn, from qckit templates (Shorts batch 8:
round-7 vote option A next to qc_brewery, "a coaching inn"; pre-chosen, no audience answers
known).

Built at the batch 2-3 scale (user, 2026-11-22): a posting inn with its yards, not one
tavern.  The signature move is the galleried yard: the coaches drive in under the front
range (qckit's `span`, the carriage arch three storeys of rooms over the gate) into a
cobbled yard closed on all four sides, and every upper floor round it opens onto it in a
balcony gallery (`facade_at` on each yard face), as the old galleried inns did.  The
stables close the yard at the back; the posting tower with its clock, the coach house and
the smithy stand round the side yard.

    ###############
    #KKKKKKKKKK#CC#     F  the front range: four storeys, the carriage arch over the gate
    #KKKKKKKKKK#CC#     G J  the west and east galleried ranges (three)
    #GGyyyyyyJJ####     K  the stables, a hayloft under a gambrel (two)
    #GGyyyyyyJJ#TT#     y  the inn yard
    #GGyyyyyyJJ#TT#     C  the coach house (two)   T  the posting tower (six, a clock)
    #FFFFF#FFFF####     B  the smithy (two)
    #FFFFF#FFFF#BB#     #  streets (the high street along the bottom)
    ###############

Every block was chosen for this inn (qckit has no defaults; the brewery next door is red brick
and calcite, so the inn is ochre limewash and red tile):

  ranges     red-brick ground storeys, ochre (yellow terracotta) infill between dark-oak
             timbers above, red brick-tile roofs, dark-oak galleries with fence rails
  stables    cobblestone with spruce framework, packed-mud loft walls, a spruce gambrel
  coach hse  bricks and dark oak, a brick-tile hip
  tower      bricks with stone-brick quoins, a clock oculus, a dark-oak hip with a lantern
  smithy     cobblestone, diapered, a brick-tile hip
  streets    cobblestone and andesite setts, lanterns on the joints; the yard cobbles and
             gravel

    python3 builds/qc_coaching_inn.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_coaching_inn.py   # render-only twin -> vision/out/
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

NAME = "qc_coaching_inn"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"F": "Front range", "G": "West gallery", "J": "East gallery", "K": "Stables",
         "C": "Coach house", "T": "Posting tower", "B": "Smithy", "y": "Inn yard",
         "#": "Street"}
BUILD_ORDER = ["F", "G", "J", "K", "C", "T", "B"]

LAYOUT = """
    ###############
    #KKKKKKKKKK#CC#
    #KKKKKKKKKK#CC#
    #GGyyyyyyJJ####
    #GGyyyyyyJJ#TT#
    #GGyyyyyyJJ#TT#
    #FFFFF#FFFF####
    #FFFFF#FFFF#BB#
    ###############
"""
HEIGHTS = """
    ...............
    .2222222222.22.
    .2222222222.22.
    .33......33....
    .33......33.66.
    .33......33.66.
    .44444.4444....
    .44444.4444.22.
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the carriage arch: the front range's storeys 1-3 over the gateway
ARCH = {(6, 6): (1, 4), (6, 7): (1, 4)}
# galleries: every upper storey's face onto the yard is a balcony
YARD = {(cx, cz) for cz in (3, 4, 5) for cx in range(3, 9)}


def galleries(cells, storeys):
    out = {}
    for (cx, cz) in cells:
        for side, (dx, dz) in (("N", (0, -1)), ("S", (0, 1)), ("E", (1, 0)), ("W", (-1, 0))):
            if (cx + dx, cz + dz) in YARD:
                for s in storeys:
                    out[(cx, cz, s, side)] = "balcony"
    return out


CLOCK = {(12 + dx, 4 + dz, 5, side): "oculus" for dx in (0, 1) for dz in (0, 1)
         for side in "NESW"}

STREET = dict(
    floor={1: "minecraft:cobblestone", 2: "minecraft:andesite",
           3: "minecraft:cobblestone", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:polished_andesite", centre="minecraft:lantern")
INNYARD = dict(STREET, floor={1: "minecraft:cobblestone", 2: "minecraft:mossy_cobblestone",
                              3: "minecraft:cobblestone", 4: "minecraft:gravel"},
               joint={1: "minecraft:lantern"},
               medallion="minecraft:cobblestone", centre="minecraft:water")

RANGE = dict(
    frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:dark_oak_log",
    floor="minecraft:oak_planks", wall="minecraft:bricks",
    wall_upper="minecraft:yellow_terracotta", glass="create:framed_glass",
    row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
    roof="minecraft:brick_stairs", roof_slab="minecraft:brick_slab",
    roof_full="minecraft:bricks", sill="minecraft:dark_oak_slab",
    capital="minecraft:stripped_dark_oak_wood", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:brick_wall", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:stripped_dark_oak_wood",
    accent="minecraft:stripped_dark_oak_log", trim="minecraft:dark_oak_stairs",
    rail="minecraft:dark_oak_fence", balcony="minecraft:dark_oak_slab",
    shutter="minecraft:dark_oak_trapdoor", gable="minecraft:yellow_terracotta")
STABLES = dict(RANGE, wall="minecraft:cobblestone", wall_upper="minecraft:packed_mud",
               frame="minecraft:spruce_log", beam="minecraft:spruce_log",
               quoin="minecraft:spruce_log", accent="minecraft:spruce_log",
               roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
               roof_full="minecraft:spruce_planks", gable="minecraft:packed_mud",
               row="minecraft:spruce_stairs", coping="minecraft:spruce_stairs",
               trim="minecraft:spruce_stairs", rail="minecraft:spruce_fence",
               door="minecraft:spruce_door", shutter="minecraft:spruce_trapdoor")
COACH = dict(RANGE, wall_upper="minecraft:bricks", gable="minecraft:bricks")
TOWER = dict(RANGE, wall="minecraft:bricks", wall_upper="minecraft:bricks",
             frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
             quoin="minecraft:stone_bricks", accent="minecraft:stone_bricks",
             row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
             trim="minecraft:stone_brick_stairs", sill="minecraft:stone_brick_slab",
             roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
             roof_full="minecraft:dark_oak_planks", crown="minecraft:chiseled_stone_bricks",
             shutter=None)
SMITHY = dict(RANGE, wall="minecraft:cobblestone", wall_upper="minecraft:cobblestone",
              frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
              quoin="minecraft:stone_bricks", accent="minecraft:mossy_cobblestone",
              row="minecraft:cobblestone_stairs", coping="minecraft:cobblestone_stairs",
              trim="minecraft:cobblestone_stairs", sill="minecraft:cobblestone_slab",
              shutter=None)

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_orange_tulip"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:red_tulip", "minecraft:orange_tulip", "minecraft:grass"],
    seat="minecraft:dark_oak_stairs",
    goods=["minecraft:barrel", "minecraft:hay_block"],
    logs="minecraft:stripped_oak_log",
    awning=["minecraft:red_wool", "minecraft:yellow_wool"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    basin="minecraft:cobblestone_wall")

COLUMNS = {"T": soften(cap="minecraft:stone_brick_stairs", base="minecraft:polished_andesite")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("y", blocks=INNYARD)
    front = [c for c in p.cells_of("F")]
    p.building("F", "townhouse", blocks=RANGE, storeys=STOREYS, roof="hip", span=ARCH,
               doors=[(3, 7, "S"), (9, 7, "S"), (8, 6, "N")],
               facade_ground="framed", facade=["timber", "bay"], facade_top="twin",
               facade_end="pilastered", facade_at=galleries(front, (1, 2, 3)), portal=True)
    west = p.cells_of("G")
    p.building("G", "cottage", blocks=RANGE, storeys=STOREYS, roof="hip",
               doors=[(2, 4, "E"), (1, 4, "W")],
               facade_ground="framed", facade="timber", facade_end="bay",
               facade_at=galleries(west, (1, 2)))
    east = p.cells_of("J")
    p.building("J", "cottage", blocks=RANGE, storeys=STOREYS, roof="hip",
               doors=[(9, 4, "W"), (10, 4, "E")],
               facade_ground="framed", facade="timber", facade_end="bay",
               facade_at=galleries(east, (1, 2)))
    stables = p.cells_of("K")
    p.building("K", "workshop", blocks=STABLES, storeys=STOREYS, roof="gambrel",
               roof_axis="x", roof_steep=4, roof_rise=12, doors=[(5, 2, "S"), (8, 1, "N")],
               door_width=3, facade_ground="arcade", facade="louvred", facade_end="oculus",
               facade_at=galleries(stables, (1,)))
    p.building("C", "warehouse", blocks=COACH, storeys=STOREYS, roof="hip",
               doors=[(12, 2, "S")], door_width=3)
    p.building("T", "tower", blocks=TOWER, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(12, 5, "W")], facade_ground="arched", facade="twin",
               facade_top="lancet", facade_at=CLOCK, finish=COLUMNS["T"])
    p.building("B", "workshop", blocks=SMITHY, storeys=STOREYS, roof="hip",
               doors=[(12, 7, "W")], facade_ground="framed", facade="diaper")
    p.decor(DECOR, density=0.7, yards="y")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the trough
        for q, s in list(b.blocks.items()):
            if s.startswith("minecraft:water"):
                b.blocks[q] = "minecraft:blue_ice"
    return b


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
