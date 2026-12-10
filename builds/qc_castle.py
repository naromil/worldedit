"""qc_castle.py — Quarterton's castle, from qckit templates (Shorts batch 8: round-7 vote
option A next to qc_walled_old_town, "a castle"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a whole fortress, not one tower.  The
signature move is the concentric climb: two rings of curtain wall round a keep, each ring
taller than the one outside it (outer wall two storeys, its towers four; inner wall three,
its towers six; the keep eight), so from any side the castle steps up to its centre like a
pyramid.  Inside the keep the great hall is one room three storeys high with no post in it
(qckit's `hollow`, T61), and both gates are gatehouses spanning the way in (`span`), one
behind the other on the axis.

    #################
    #TWWWWWWWWWWWWWT#     W  the outer curtain (two storeys)   T  its towers (four)
    #W~~~~~~~~~~~~~W#     ~  the outer bailey (grass and gravel)
    #W~RIIIIIIIIIR~W#     I  the inner curtain (three)   R  its towers (six)
    #W~IyyyyyyyyyI~W#     y  the inner ward
    #W~IyCCyyyAAyI~W#     C  the chapel (two)   A  the armoury (three)
    #W~IyCCyyyAAyI~W#
    #W~IyyyKKKyyyI~W#     K  the keep (eight): the great hall a hollow in its middle
    #W~IyyyKKKyyyI~W#
    #W~IyyyKKKyyyI~W#
    #W~IyBByyyGGyI~W#     B  the barracks (two)   G  the granary (two)
    #W~IyBByyyGGyI~W#
    #W~IyyyyyyyyyI~W#
    #W~RIIIIyIIIIR~W#     the inner gatehouse spans the gate (bottom middle)
    #W~~~~~~~~~~~~~W#
    #TWWWWWW#WWWWWWT#     the outer gatehouse spans the gate (bottom middle)
    #################

Every block was chosen for this castle (qckit has no defaults; the walled old town next door
is rough cobblestone and spruce, so the castle is dark, dressed and royal):

  walls      deepslate bricks weathered with cracked deepslate bricks, polished blackstone
             frames and quoins, a deepslate-brick-wall parapet, gilded blackstone dressings
  towers     the same stone; deepslate-tile caps on the outer ring, purpur caps (the
             castle's one colour) on the inner ring and the keep
  keep       polished blackstone bricks with gilded blackstone dressings, a purpur hip
  chapel     calcite with polished deepslate frames, lancets, a deepslate-tile gable
  armoury    deepslate tiles, louvred, a deepslate-tile hip
  barracks   deepslate bricks, a dark-oak gable; granary in the same with spruce
  bailey     grass and gravel inside, the ward polished deepslate and andesite setts,
             a dark-oak bridge plank under each gate

    python3 builds/qc_castle.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_castle.py   # render-only twin -> vision/out/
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

NAME = "qc_castle"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"W": "Outer curtain", "T": "Outer tower", "I": "Inner curtain", "R": "Inner tower",
         "K": "Keep", "C": "Chapel", "A": "Armoury", "B": "Barracks", "G": "Granary",
         "~": "Outer bailey", "y": "Inner ward", "#": "Approach"}
BUILD_ORDER = ["K", "R", "I", "T", "W", "C", "A", "B", "G"]

LAYOUT = """
    #################
    #TWWWWWWWWWWWWWT#
    #W~~~~~~~~~~~~~W#
    #W~RIIIIIIIIIR~W#
    #W~IyyyyyyyyyI~W#
    #W~IyCCyyyAAyI~W#
    #W~IyCCyyyAAyI~W#
    #W~IyyyKKKyyyI~W#
    #W~IyyyKKKyyyI~W#
    #W~IyyyKKKyyyI~W#
    #W~IyBByyyGGyI~W#
    #W~IyBByyyGGyI~W#
    #W~IyyyyyyyyyI~W#
    #W~RIIIIyIIIIR~W#
    #W~~~~~~~~~~~~~W#
    #TWWWWWW#WWWWWWT#
    #################
"""
HEIGHTS = """
    .................
    .422222222222224.
    .2.............2.
    .2.63333333336.2.
    .2.3.........3.2.
    .2.3.22...33.3.2.
    .2.3.22...33.3.2.
    .2.3...888...3.2.
    .2.3...888...3.2.
    .2.3...888...3.2.
    .2.3.22...22.3.2.
    .2.3.22...22.3.2.
    .2.3.........3.2.
    .2.63333.33336.2.
    .2.............2.
    .4222222.2222224.
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the great hall: the keep's middle cell has no unit for its first three storeys
HALL = {(8, 8): (0, 3)}
# the gatehouses: the curtains' upper storeys span both gates, one behind the other
OUTER_GATE = {(8, 15): (1, 2)}
INNER_GATE = {(8, 13): (1, 3)}

APPROACH = dict(
    floor={1: "minecraft:andesite", 2: "minecraft:polished_andesite",
           3: "minecraft:andesite", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:polished_deepslate", centre="minecraft:lantern")
BAILEY = dict(APPROACH, floor={1: "minecraft:gravel", 2: "minecraft:grass_block",
                               3: "minecraft:grass_block", 4: "minecraft:grass_block"},
              joint={1: "minecraft:lantern"},
              medallion="minecraft:gravel", centre="minecraft:grass_block")
WARD = dict(APPROACH, floor={1: "minecraft:polished_deepslate", 2: "minecraft:andesite",
                             3: "minecraft:polished_deepslate", 4: "minecraft:deepslate_tiles"},
            joint={1: "minecraft:soul_lantern"},
            medallion="minecraft:chiseled_deepslate", centre="minecraft:water")

WALL = dict(
    frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
    quoin="minecraft:polished_blackstone",
    floor="minecraft:dark_oak_planks", wall="minecraft:deepslate_bricks",
    wall_mix={"minecraft:cracked_deepslate_bricks": 0.2},
    glass="create:framed_glass",
    row="minecraft:deepslate_brick_stairs", coping="minecraft:deepslate_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:deepslate_brick_slab",
    capital="minecraft:gilded_blackstone", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:deepslate_brick_wall", flight="minecraft:deepslate_brick_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    deck="minecraft:deepslate_bricks", finial="minecraft:lantern",
    crown="minecraft:gilded_blackstone",
    accent="minecraft:gilded_blackstone", trim="minecraft:polished_blackstone_stairs",
    rail="minecraft:dark_oak_fence", balcony="minecraft:deepslate_brick_slab",
    shutter="minecraft:dark_oak_trapdoor", gable="minecraft:deepslate_bricks")
CAP = dict(WALL, roof="minecraft:purpur_stairs", roof_slab="minecraft:purpur_slab",
           roof_full="minecraft:purpur_block", finial="minecraft:soul_lantern")
KEEP = dict(CAP, wall="minecraft:polished_blackstone_bricks",
            wall_mix={"minecraft:cracked_polished_blackstone_bricks": 0.15},
            frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
            quoin="minecraft:polished_deepslate",
            row="minecraft:polished_blackstone_brick_stairs",
            coping="minecraft:polished_blackstone_brick_stairs",
            parapet="minecraft:polished_blackstone_brick_wall",
            gable="minecraft:polished_blackstone_bricks",
            floor="minecraft:spruce_planks", hang="minecraft:soul_lantern")
CHAPEL = dict(WALL, wall="minecraft:calcite", wall_mix={},
              frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
              quoin="minecraft:polished_deepslate", accent="minecraft:polished_deepslate",
              row="minecraft:polished_deepslate_stairs",
              coping="minecraft:polished_deepslate_stairs",
              trim="minecraft:polished_deepslate_stairs", gable="minecraft:calcite",
              sill="minecraft:polished_deepslate_slab", shutter=None)
ARMOURY = dict(WALL, wall="minecraft:deepslate_tiles",
               wall_mix={"minecraft:cracked_deepslate_tiles": 0.15}, shutter=None)
BARRACKS = dict(WALL, roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
                roof_full="minecraft:dark_oak_planks", gable="minecraft:dark_oak_planks")
GRANARY = dict(WALL, roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
               roof_full="minecraft:spruce_planks", gable="minecraft:spruce_planks",
               shutter="minecraft:spruce_trapdoor")

DECOR = dict(
    pot=["minecraft:potted_wither_rose", "minecraft:potted_fern",
         "minecraft:potted_allium"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:allium", "minecraft:lily_of_the_valley", "minecraft:grass"],
    seat="minecraft:dark_oak_stairs",
    goods=["minecraft:barrel", "minecraft:hay_block", "minecraft:barrel"],
    logs="minecraft:stripped_dark_oak_log",
    awning=["minecraft:purple_wool", "minecraft:black_wool"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:dark_oak_log", crown="minecraft:dark_oak_leaves",
    bush=["minecraft:azalea_leaves", "minecraft:dark_oak_leaves"],
    basin="minecraft:deepslate_brick_wall")

TOWER_FOOT = soften(cap="minecraft:polished_blackstone_stairs",
                    base="minecraft:polished_deepslate")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=APPROACH)
    p.road("~", blocks=BAILEY)
    p.road("y", blocks=WARD)
    p.building("W", "house", blocks=WALL, storeys=STOREYS, roof="flat", piers="dense",
               span=OUTER_GATE, doors=[(4, 15, "N"), (12, 15, "N"), (1, 8, "E"),
                                       (15, 8, "W"), (8, 1, "S")],
               facade_ground="diaper", facade="arched", facade_end="oculus")
    p.building("T", "tower", blocks=WALL, storeys=STOREYS, roof="mansard", roof_steep=9,
               piers="thick", doors=[(1, 1, "N"), (15, 1, "N"), (1, 15, "S"), (15, 15, "S")],
               facade_ground="framed", facade="lancet", facade_top="oculus",
               finish=TOWER_FOOT)
    p.building("I", "house", blocks=WALL, storeys=STOREYS, roof="flat", piers="dense",
               span=INNER_GATE, doors=[(8, 3, "S"), (3, 8, "E"), (13, 8, "W"),
                                       (6, 13, "N"), (10, 13, "N")],
               facade_ground="diaper", facade="lancet", facade_top="arched",
               facade_end="oculus")
    p.building("R", "tower", blocks=CAP, storeys=STOREYS, roof="mansard", roof_steep=9,
               piers="thick", doors=[(3, 3, "N"), (13, 3, "N"), (3, 13, "S"), (13, 13, "S")],
               facade_ground="framed", facade="lancet", facade_top="oculus",
               finish=TOWER_FOOT)
    p.building("K", "tower", blocks=KEEP, storeys=STOREYS, roof="hip", piers="2x2",
               hollow=HALL, doors=[(8, 9, "S"), (8, 7, "N")], door_width=3,
               facade_ground="arcade", facade=["lancet", "twin", "lancet"],
               facade_top="oculus", facade_end="arched", portal=True)
    p.building("C", "chapel", blocks=CHAPEL, storeys=STOREYS, roof="gable", roof_axis="z",
               roof_rise=10, doors=[(5, 6, "S")], facade_end="oculus")
    p.building("A", "warehouse", blocks=ARMOURY, storeys=STOREYS, roof="hip",
               doors=[(10, 6, "S")], door_width=3, facade_ground="arcade",
               facade="louvred", facade_end="framed")
    p.building("B", "cottage", blocks=BARRACKS, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(5, 10, "N")], facade_ground="framed", facade="twin")
    p.building("G", "workshop", blocks=GRANARY, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(11, 10, "N")], door_width=3)
    p.decor(DECOR, density=0.6, yards="~")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the well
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
