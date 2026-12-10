"""qc_steelworks.py — Quarterton's steelworks, from qckit templates (Shorts batch 8: round-7
vote option A next to qc_gasworks, "a steelworks"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): an iron and steel works, not one furnace.
The signature move is the charging bridge: six storeys up it leaves the skip tower, crosses
the rail line and runs on between the two blast furnaces (qckit's `span`), so ore goes in at
the top of the works while the trains pass underneath.  Below the furnaces the rolling mill
runs the whole width of the site, its middle bay one hall from the floor to the roof with
its framework showing (`floorless`), and a water tower stands over the quench sheds.

    #######r#########
    #OOO#KKrFF#FF#PP#     F  two blast furnaces: 2 x 2, nine storeys, the bridge between
    #OOO#KKrFF#FF#PP#        them and back across the rail to the skip tower (storeys 6-7)
    rrrrrrrrrrrrrrrrr     K  the skip tower (eight storeys)
    #MMMMMMMMMMMMMMM#     O  ore stockhouse (four)    P  blowing house (three)
    #MMMMMMMMMMMMMMM#     M  the rolling mill: 15 x 3, two storeys, the middle row floorless
    #MMMMMMMMMMMMMMM#     W  works offices (three)     Q  quench sheds (two)
    #################     H  water tower (six, a steep cap)
    #WWWWW#QQQQQ#HH##     r  the rail line and its siding   #  works roads
    #WWWWW#QQQQQ#HH##
    #################

Every block was chosen for this works (qckit has no defaults; the gasworks next door is
copper drums and blackstone, so the steelworks is darker and hotter):

  furnaces   deepslate bricks with waxed cut-copper quoins and dressings (the orange of hot
             metal against the dark), diapered, a blackstone cap
  skip tower deepslate tiles with the same copper, louvred
  mill       mud bricks over a deepslate-brick ground storey, polished-deepslate framework,
             louvred clerestories, a deepslate-tile gable
  stockhouse cobbled deepslate and deepslate bricks, a slate hip
  offices    bricks and calcite, framed and twin windows, a slate hip
  water twr  bricks with polished-deepslate quoins, a steep copper cap
  roads      andesite and polished andesite; the rail line gravel between andesite

    python3 builds/qc_steelworks.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_steelworks.py   # render-only twin -> vision/out/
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

NAME = "qc_steelworks"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"F": "Blast furnaces", "K": "Skip tower", "O": "Ore stockhouse",
         "P": "Blowing house", "M": "Rolling mill", "W": "Works offices",
         "Q": "Quench sheds", "H": "Water tower", "r": "Rail line", "#": "Works road"}
BUILD_ORDER = ["F", "K", "O", "P", "M", "Q", "H", "W"]

LAYOUT = """
    #######r#########
    #OOO#KKrFF#FF#PP#
    #OOO#KKrFF#FF#PP#
    rrrrrrrrrrrrrrrrr
    #MMMMMMMMMMMMMMM#
    #MMMMMMMMMMMMMMM#
    #MMMMMMMMMMMMMMM#
    #################
    #WWWWW#QQQQQ#HH##
    #WWWWW#QQQQQ#HH##
    #################
"""
HEIGHTS = """
    .................
    .444.88.99.99.33.
    .444.88.99.99.33.
    .................
    .222222222222222.
    .222222222222222.
    .222222222222222.
    .................
    .33333.22222.66..
    .33333.22222.66..
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the charging bridge: storeys 6-7 over the rail (landing on the skip tower) and between
# the two furnaces
BRIDGE = {(cx, cz): (6, 8) for cx in (7, 10) for cz in (1, 2)}
# the rolling mill's middle row: no floor on storey 1, one hall up to the roof
MILL = {(cx, 5): (1, 2) for cx in range(2, 15)}

ROAD = dict(
    floor={1: "minecraft:andesite", 2: "minecraft:polished_andesite",
           3: "minecraft:andesite", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:polished_deepslate", centre="minecraft:lantern")
RAIL = dict(ROAD, floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
                         3: "minecraft:gravel", 4: "minecraft:gravel"},
            joint={1: "minecraft:lantern", 3: "minecraft:stripped_spruce_wood"},
            medallion="minecraft:gravel", centre="minecraft:gravel")

COPPER = "minecraft:waxed_cut_copper"
FURNACE = dict(
    frame=COPPER, beam=COPPER, quoin=COPPER,
    floor="minecraft:polished_deepslate", wall="minecraft:deepslate_bricks",
    glass="create:framed_glass",
    row="minecraft:deepslate_brick_stairs", coping="minecraft:deepslate_brick_stairs",
    roof="minecraft:polished_blackstone_stairs", roof_slab="minecraft:polished_blackstone_slab",
    roof_full="minecraft:polished_blackstone", sill="minecraft:deepslate_brick_slab",
    capital="minecraft:chiseled_deepslate", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:iron_door",
    parapet="minecraft:deepslate_brick_wall", flight="minecraft:deepslate_brick_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_deepslate",
    accent=COPPER, trim="minecraft:waxed_cut_copper_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:deepslate_brick_slab", shutter=None,
    deck="minecraft:polished_deepslate")
SKIP = dict(FURNACE, wall="minecraft:deepslate_tiles", row="minecraft:deepslate_tile_stairs",
            coping="minecraft:deepslate_tile_stairs", sill="minecraft:deepslate_tile_slab",
            roof="minecraft:waxed_cut_copper_stairs", roof_slab="minecraft:waxed_cut_copper_slab",
            roof_full=COPPER, frame="minecraft:polished_deepslate",
            beam="minecraft:polished_deepslate", quoin=COPPER)
MILLB = dict(FURNACE, wall="minecraft:deepslate_bricks", wall_upper="minecraft:mud_bricks",
             frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
             quoin="minecraft:polished_deepslate", accent="minecraft:packed_mud",
             row="minecraft:mud_brick_stairs", coping="minecraft:mud_brick_stairs",
             trim="minecraft:mud_brick_stairs", sill="minecraft:mud_brick_slab",
             roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
             roof_full="minecraft:deepslate_tiles", gable="minecraft:mud_bricks",
             floor="minecraft:spruce_planks", door="minecraft:spruce_door")
STOCK = dict(FURNACE, wall="minecraft:cobbled_deepslate", frame="minecraft:deepslate_bricks",
             beam="minecraft:deepslate_bricks", quoin="minecraft:deepslate_bricks",
             accent="minecraft:polished_deepslate", roof="minecraft:deepslate_tile_stairs",
             roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
             door="minecraft:spruce_door", floor="minecraft:spruce_planks")
BLOW = dict(STOCK, wall="minecraft:mud_bricks", frame="minecraft:polished_deepslate",
            beam="minecraft:polished_deepslate", quoin="minecraft:polished_deepslate",
            accent="minecraft:deepslate_bricks", row="minecraft:mud_brick_stairs",
            coping="minecraft:mud_brick_stairs", trim="minecraft:mud_brick_stairs",
            sill="minecraft:mud_brick_slab")
OFFICE = dict(STOCK, wall="minecraft:bricks", wall_upper="minecraft:calcite",
              frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
              quoin="minecraft:stone_bricks", accent="minecraft:polished_andesite",
              row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
              trim="minecraft:stone_brick_stairs", sill="minecraft:stone_brick_slab",
              door="minecraft:dark_oak_door", shutter="minecraft:spruce_trapdoor")
QUENCH = dict(MILLB, wall="minecraft:mud_bricks", wall_upper="minecraft:mud_bricks")
WATER = dict(OFFICE, wall="minecraft:bricks", wall_upper="minecraft:bricks",
             frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
             quoin="minecraft:polished_deepslate", accent="minecraft:polished_deepslate",
             roof="minecraft:waxed_cut_copper_stairs", roof_slab="minecraft:waxed_cut_copper_slab",
             roof_full=COPPER, shutter=None)

DECOR = dict(
    pot=["minecraft:potted_dead_bush", "minecraft:potted_fern"],
    planter="minecraft:coarse_dirt", flower=["minecraft:grass", "minecraft:dead_bush"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:chest", "minecraft:coal_block"],
    logs="minecraft:stripped_dark_oak_log",
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern")

COLUMNS = {"H": soften(cap="minecraft:brick_stairs", base="minecraft:polished_deepslate")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("r", blocks=RAIL)
    p.building("F", "tower", blocks=FURNACE, storeys=STOREYS, roof="mansard", roof_steep=6,
               piers="2x2", span=BRIDGE, doors=[(8, 2, "S"), (12, 2, "S")], door_width=1,
               facade_ground="arched", facade="diaper", facade_top="oculus",
               facade_end="louvred")
    p.building("K", "tower", blocks=SKIP, storeys=STOREYS, roof="hip", piers="2x2",
               doors=[(5, 2, "S")], facade_ground="framed", facade="louvred",
               facade_top="twin")
    p.building("O", "warehouse", blocks=STOCK, storeys=STOREYS, roof="hip",
               doors=[(2, 2, "S")], facade_ground="arcade", facade=["framed", "louvred"],
               facade_top="oculus")
    p.building("P", "workshop", blocks=BLOW, storeys=STOREYS, roof="hip",
               doors=[(14, 2, "S")], facade_ground="arched", facade="louvred",
               facade_top="oculus")
    p.building("M", "workshop", blocks=MILLB, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=10, floorless=MILL, doors=[(8, 4, "N"), (8, 6, "S"), (1, 5, "W")],
               door_width=3, facade_ground="arcade", facade="louvred",
               facade_end="oculus", portal=True)
    p.building("W", "manor", blocks=OFFICE, storeys=STOREYS, roof="hip",
               doors=[(3, 8, "N")], door_width=3)
    p.building("Q", "workshop", blocks=QUENCH, storeys=STOREYS, roof="gable", roof_axis="z",
               roof_rise=8, doors=[(9, 8, "N")], door_width=3)
    p.building("H", "tower", blocks=WATER, storeys=STOREYS, roof="mansard", roof_steep=8,
               piers="thick", doors=[(13, 9, "S")], facade_ground="framed",
               facade="arched", facade_top="oculus", finish=COLUMNS["H"])
    p.decor(DECOR, density=0.55)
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
