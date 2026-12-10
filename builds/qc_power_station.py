"""qc_power_station.py — Quarterton's power station, from qckit templates (Shorts batch 6:
round-5 vote option A next to qc_tram_depot, "a power station"; pre-chosen, no audience
answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a works compound, not one shed.  The
signature move is the four white chimneys, eleven storeys tall, standing at the corners of a
brick-cathedral turbine hall (Battersea's silhouette, built from QC cells).

    ###############
    #SSS#CPPPPPC#X#     P  the turbine hall: 7 x 8 cells, four storeys, a five-storey
    #SSS#PPPPPPP#X#        boiler-house spine down its middle, arcaded and louvred
    #####PPPPPPP###     C  the four chimneys (eleven storeys, one cell each)
    #yyy#PPPPPPP#X#     S  the switch house (offices, three storeys)
    #yyy#PPPPPPP#X#     X  the transformer houses (two storeys)
    #####PPPPPPP###     W  the workshops (two storeys)
    #WWW#PPPPPPP#X#     y  the coal yard (coal and gravel, under conveyor-less sky)
    #WWW#CPPPPPC#X#     #  works roads
    ###############

Every block was chosen for this station (qckit has no defaults):

  turbine hall   bricks with a mud-brick upper wall, terracotta-orange accents round the
                 arches (granite), stone-brick frames, a flat roof behind brick parapets
  chimneys       white concrete with smooth-quartz frames and quoins, quartz crowns
  switch house   polished andesite and glass, iron-bar balconies
  transformers   andesite with iron bars in the clerestory
  workshops      deepslate bricks under a dark-oak timber upper storey
  roads          andesite and stone with an iron-block axis, lamps on the joints
  coal yard      coal blocks and gravel between stone kerbs

    python3 builds/qc_power_station.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_power_station.py   # render-only twin -> vision/out/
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

NAME = "qc_power_station"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"P": "Turbine hall", "C": "Chimney", "S": "Switch house", "X": "Transformer house",
         "W": "Workshops", "y": "Coal yard", "#": "Works road"}
BUILD_ORDER = ["P", "C", "S", "X", "W"]

LAYOUT = """
    ###############
    #SSS#CPPPPPC#X#
    #SSS#PPPPPPP#X#
    #####PPPPPPP###
    #yyy#PPPPPPP#X#
    #yyy#PPPPPPP#X#
    #####PPPPPPP###
    #WWW#PPPPPPP#X#
    #WWW#CPPPPPC#X#
    ###############
"""
HEIGHTS = """
    ...............
    .333.B44444B.2.
    .333.4444444.2.
    .....4445444...
    .222.4445444.2.
    .222.4445444.2.
    .....4445444...
    .222.4444444.2.
    .222.B44444B.2.
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the boiler-house spine is open hall on every side, so its flight gets a wall to climb
SPINE_FLIGHT = {(8, 3, 3, "N"): "wall"}

ROAD = dict(
    floor={1: "minecraft:stone", 2: "minecraft:andesite",
           3: "minecraft:andesite", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:redstone_lamp"}, over=None, post=None,
    medallion="minecraft:iron_block", centre="minecraft:redstone_lamp")
COAL_YARD = dict(
    floor={1: "minecraft:stone", 2: "minecraft:coal_block",
           3: "minecraft:gravel", 4: "minecraft:coal_block"},
    joint={1: "minecraft:redstone_lamp"}, over=None, post=None,
    medallion="minecraft:coal_block", centre="minecraft:coal_block")

HALL = dict(
    frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:bricks",
    floor="minecraft:polished_andesite", wall="minecraft:bricks",
    wall_upper="minecraft:mud_bricks",
    glass="create:framed_glass",
    row="minecraft:brick_stairs", coping="minecraft:brick_stairs",
    roof="minecraft:brick_stairs", roof_slab="minecraft:brick_slab",
    roof_full="minecraft:bricks", sill="minecraft:stone_brick_slab",
    capital="minecraft:stone_bricks", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:iron_door",
    parapet="minecraft:brick_wall", flight="minecraft:stone_brick_stairs",
    deck="minecraft:smooth_stone",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    accent="minecraft:polished_granite", trim="minecraft:granite_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:stone_brick_slab",
    shutter=None, crown="minecraft:stone_bricks")
CHIMNEY = dict(HALL, wall="minecraft:white_concrete", wall_upper="minecraft:white_concrete",
               frame="minecraft:smooth_quartz", beam="minecraft:smooth_quartz",
               quoin="minecraft:smooth_quartz", crown="minecraft:quartz_block",
               row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
               accent="minecraft:light_gray_concrete", trim="minecraft:smooth_quartz_stairs",
               parapet="minecraft:diorite_wall", deck="minecraft:smooth_quartz",
               finial="minecraft:lantern")
SWITCH = dict(HALL, wall="minecraft:polished_andesite", wall_upper="minecraft:polished_andesite",
              quoin="minecraft:andesite", accent="minecraft:stone_bricks",
              crown="minecraft:andesite", trim="minecraft:andesite_stairs",
              row="minecraft:andesite_stairs", coping="minecraft:andesite_stairs",
              parapet="minecraft:andesite_wall")
TRANSFORMER = dict(HALL, wall="minecraft:andesite", wall_upper="minecraft:andesite",
                   quoin="minecraft:stone", glass="minecraft:iron_bars",
                   accent="minecraft:stone_bricks", trim="minecraft:andesite_stairs",
                   row="minecraft:andesite_stairs", coping="minecraft:andesite_stairs",
                   roof="minecraft:cobbled_deepslate_stairs",
                   roof_slab="minecraft:cobbled_deepslate_slab",
                   roof_full="minecraft:cobbled_deepslate")
WORKSHOP = dict(HALL, wall="minecraft:deepslate_bricks", wall_upper="minecraft:packed_mud",
                frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
                quoin="minecraft:deepslate_bricks", accent="minecraft:dark_oak_log",
                trim="minecraft:dark_oak_stairs",
                roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
                roof_full="minecraft:deepslate_tiles", door="minecraft:dark_oak_door")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_dead_bush"],
    planter="minecraft:coarse_dirt",
    flower=["minecraft:grass", "minecraft:fern"],
    seat="minecraft:stone_brick_stairs",
    goods=["minecraft:barrel", "minecraft:coal_block", "minecraft:iron_block"],
    logs="minecraft:spruce_log",
    bush=["minecraft:spruce_leaves"],
    post="minecraft:iron_bars", lamp="minecraft:lantern")

COLUMNS = {
    "P": soften(cap="minecraft:brick_stairs", base="minecraft:stone_bricks"),
    "C": soften(cap="minecraft:smooth_quartz_stairs", base="minecraft:stone_bricks"),
    "S": soften(cap="minecraft:andesite_stairs", base="minecraft:stone"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("y", blocks=COAL_YARD)
    p.building("P", "hall", blocks=HALL, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(8, 1, "N"), (8, 8, "S"), (5, 4, "W"), (11, 4, "E")], door_width=3,
               facade_ground="arcade", facade=["arched", "louvred", "arched"],
               facade_top="louvred", facade_end="diaper", portal=True,
               party=SPINE_FLIGHT, finish=COLUMNS["P"])
    p.building("C", "tower", blocks=CHIMNEY, storeys=STOREYS, roof="flat", piers="thick",
               doors=[(5, 1, "W"), (11, 1, "E"), (5, 8, "W"), (11, 8, "E")],
               facade="blind", facade_top="oculus", finish=COLUMNS["C"])
    p.building("S", "office", blocks=SWITCH, storeys=STOREYS, piers="thick",
               facade_ground="framed", facade=["mullioned", "balcony"],
               finish=COLUMNS["S"])
    p.building("X", "warehouse", row=False, blocks=TRANSFORMER, storeys=STOREYS, facade="louvred",
               doors=[(13, 1, "N"), (13, 4, "E"), (13, 8, "S")])
    p.building("W", "workshop", blocks=WORKSHOP, storeys=STOREYS, roof="gable")
    p.decor(DECOR, density=0.5, kinds=["crates", "woodpile", "lamp", "pots", "bench"], variety="order")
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
