"""qc_brewery.py — Quarterton's brewery, from qckit templates (Shorts batch 7: round-6 vote
option B next to qc_granary, "a brewery"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a brewery estate, not one brewhouse.  The
signature move is the pair of malt kilns: two square towers under steep pyramid caps, the
oast-house silhouette, beside a seven-storey tower brewhouse.  Across the yard the beer hall
is one room with no post in it (qckit's `hollow`, T61), two storeys high and open straight up
into its timber gable (`hollow_top="roof"`), a gallery round three sides.

    ################
    #BBB#MMMMMMM#KK#     B  the tower brewhouse (seven storeys)
    #BBB#MMMMMMM#KK#     M  the maltings: 7 x 2, three storeys, a gambrel
    #BBB#########LL#     K L  two malt kilns: 2 x 2, three storeys, steep pyramid caps
    #BBB#yyyyyyy#LL#     H  the beer hall: 5 x 3, its middle row hollow, open to the gable
    #####yyyyyyy####     C  the cooperage
    #HHHHH#yyyyy#CC#     y  the brewery yard
    #HHHHH#yyyyy#CC#     h  the hop garden
    #HHHHH#hhhhh#CC#     #  lanes
    ################

Every block was chosen for this estate (qckit has no defaults):

  brewhouse  red brick on a granite base course, stone-brick dressings, a copper hip with
             lantern finials
  maltings   red brick, oak framework, louvred floors, a dark-oak gambrel
  kilns      brick with white (calcite) upper walls, spruce caps, a lantern on top
  beer hall  calcite and dark-oak timbering over a brick ground storey, a spruce gable,
             spruce galleries
  cooperage  cobblestone and timber, a spruce hip
  lanes      bricks and granite setts, lanterns on the joints
  yard       granite setts with oak trees; the hop garden moss and grass

    python3 builds/qc_brewery.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_brewery.py   # render-only twin -> vision/out/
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

NAME = "qc_brewery"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"B": "Brewhouse", "M": "Maltings", "K": "Malt kiln", "L": "Malt kiln",
         "H": "Beer hall", "C": "Cooperage", "y": "Brewery yard", "h": "Hop garden",
         "#": "Lane"}
BUILD_ORDER = ["B", "M", "K", "L", "H", "C"]

LAYOUT = """
    ################
    #BBB#MMMMMMM#KK#
    #BBB#MMMMMMM#KK#
    #BBB#########LL#
    #BBB#yyyyyyy#LL#
    #####yyyyyyy####
    #HHHHH#yyyyy#CC#
    #HHHHH#yyyyy#CC#
    #HHHHH#hhhhh#CC#
    ################
"""
HEIGHTS = """
    ................
    .777.3333333.33.
    .777.3333333.33.
    .777.........33.
    .777.........33.
    ................
    .22222.......22.
    .22222.......22.
    .22222.......22.
    ................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the beer hall: its middle row has no unit at all, one room open to the gable
BEER_HALL = {(cx, 7): (0, 2) for cx in (2, 3, 4)}

LANE = dict(
    floor={1: "minecraft:bricks", 2: "minecraft:polished_granite",
           3: "minecraft:granite", 4: "minecraft:polished_granite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:lantern")
YARD = dict(LANE, floor={1: "minecraft:bricks", 2: "minecraft:polished_granite",
                         3: "minecraft:granite", 4: "minecraft:coarse_dirt"},
            medallion="minecraft:polished_granite", centre="minecraft:water")
HOPS = dict(LANE, floor={1: "minecraft:bricks", 2: "minecraft:coarse_dirt",
                         3: "minecraft:grass_block", 4: "minecraft:moss_block"},
            over={2: "minecraft:spruce_fence"},
            medallion="minecraft:coarse_dirt", centre="minecraft:water")

BREW = dict(
    frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:stone_bricks",
    floor="minecraft:spruce_planks", wall="minecraft:bricks",
    glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:waxed_exposed_cut_copper_stairs",
    roof_slab="minecraft:waxed_exposed_cut_copper_slab",
    roof_full="minecraft:waxed_exposed_cut_copper", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:brick_wall", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_stone_bricks",
    accent="minecraft:polished_granite", trim="minecraft:stone_brick_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:spruce_slab",
    shutter="minecraft:spruce_trapdoor")
MALT = dict(BREW, frame="minecraft:stripped_oak_log", beam="minecraft:stripped_oak_log",
            quoin="minecraft:stripped_oak_log", accent="minecraft:oak_planks",
            roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
            roof_full="minecraft:dark_oak_planks", gable="minecraft:bricks")
KILN = dict(BREW, wall="minecraft:bricks", wall_upper="minecraft:calcite",
            accent="minecraft:bricks", roof="minecraft:spruce_stairs",
            roof_slab="minecraft:spruce_slab", roof_full="minecraft:spruce_planks",
            frame="minecraft:bricks", beam="minecraft:bricks", quoin="minecraft:bricks",
            row="minecraft:brick_stairs", coping="minecraft:brick_stairs",
            trim="minecraft:brick_stairs", shutter=None)
HALL = dict(BREW, wall="minecraft:bricks", wall_upper="minecraft:calcite",
            frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
            quoin="minecraft:dark_oak_log", accent="minecraft:stripped_dark_oak_log",
            roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
            roof_full="minecraft:spruce_planks", gable="minecraft:calcite",
            floor="minecraft:oak_planks", door="minecraft:dark_oak_door")
COOP = dict(HALL, wall="minecraft:cobblestone", wall_upper="minecraft:stripped_spruce_wood",
            frame="minecraft:spruce_log", beam="minecraft:spruce_log",
            quoin="minecraft:spruce_log", accent="minecraft:spruce_log",
            gable="minecraft:stripped_spruce_wood")

DECOR = dict(
    pot=["minecraft:potted_oak_sapling", "minecraft:potted_fern", "minecraft:potted_poppy"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:poppy", "minecraft:dandelion", "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:hay_block"],
    logs="minecraft:stripped_oak_log",
    bush=["minecraft:oak_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:brick_wall")

COLUMNS = {"B": soften(cap="minecraft:stone_brick_stairs", base="minecraft:polished_granite")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=LANE)
    p.road("y", blocks=YARD)
    p.road("h", blocks=HOPS)
    p.building("B", "tower", blocks=BREW, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(2, 4, "S")], door_width=3, facade_ground="arcade",
               facade=["arched", "louvred"], facade_top="oculus", portal=True,
               finish=COLUMNS["B"])
    p.building("M", "workshop", blocks=MALT, storeys=STOREYS, roof="gambrel", roof_steep=4,
               roof_rise=12, roof_axis="x", doors=[(8, 2, "S")],
               facade_ground="framed", facade="louvred", facade_end="oculus")
    for ch, cz in (("K", 1), ("L", 3)):
        p.building(ch, "tower", blocks=KILN, storeys=STOREYS, roof="mansard", roof_steep=9,
                   piers="dense", doors=[(13, cz + (0 if ch == "K" else 1),
                                          "N" if ch == "K" else "S")],
                   facade_ground="framed", facade="louvred", facade_top="oculus")
    p.building("H", "cottage", blocks=HALL, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=10, partition="open", hollow=BEER_HALL, hollow_top="roof",
               doors=[(3, 8, "S"), (3, 6, "N")], door_width=3,
               facade_ground="arcade", facade="timber", facade_end="oculus", portal=True)
    p.building("C", "cottage", blocks=COOP, storeys=STOREYS, roof="hip",
               doors=[(13, 8, "S")], facade_ground="framed", facade="timber")
    p.decor(DECOR, density=0.7, yards="yh", variety="order")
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
