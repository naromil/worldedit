"""qc_deepslate_foundry.py — an iron-working quarter, built from qckit templates (Shorts batch 2).

The layout is the design: a works laid out like a rail yard — long sheds either side of an
open yard, crossed high up by the gantries that carry the castings over it.

    #############
    #FFFFFFFFFFF#     F  the casting hall: 11 bays long, three storeys, a clerestory on each
    #FFFFFFFFFFF#        storey and a deepslate-tile hip down its whole length
    #############     == the yard: two cells deep, the full width of the works
    #F=#######F=#     =  two gantries, owned by the casting hall: each runs from its third
    #PPPP#CC#WWW#        storey across both yard cells and lands on the shop beyond it
    #PPPP#CC#WWW#     P  the pattern shop, under weathered copper
    #############     C  the boiler house and its chimney: one cell rising nine storeys
    #HHHHHHHHHHH#     W  the forge, cobbled deepslate
    #############     H  the workers' terrace, one cell deep and eleven long

(The two gantry rows on the map are drawn as yard: the gantries are spans over it.)

Every block was chosen for this quarter (qckit has no defaults):

  casting hall    polished deepslate on stripped dark oak, deepslate-tile hip, glowstone lamps
  gantries        the casting hall's blocks, glazed in its clerestory band
  pattern shop    the same walls under a weathered-copper (waxed, so it stays) hip
  chimney         deepslate bricks, polished-blackstone quoins, a flat top with a lantern
                  finial on each crown
  forge           cobbled deepslate, blind, a clerestory roof light
  workers' row    deepslate bricks below, timbered upper storeys (dark oak on packed mud)
                  with an oriel every third house, a tile hip,
                  shroomlight lamps
  works street    smooth-stone edge course, deepslate bricks / cobbled deepslate lanes, a
                  deepslate-tile axis, glowstone joints, polished deepslate medallions

Facades (qckit facade pieces; polished-andesite dressings on the dark walls):
  casting hall    arcade glazing on the yard floor, arched windows above, a louvred
                  clerestory under the hip, pilastered end bays, a dressed archway
  pattern shop    copper-dressed twin / arched rhythm under the copper hip
  chimney         lancet triplets up the shaft, oculus vents at the top
  forge           a nether-brick diaper on cobbled deepslate, a louvred vent band
  workers' row    shuttered brick ground floor, timbering (dark oak on packed mud) with an
                  oriel every third house

Every building wears QCSimple's thick column (piers="thick"), its ends softened per building
(`soften` from qc_brickworks: a plinth course and a stepped cap).

    python3 builds/qc_deepslate_foundry.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_deepslate_foundry.py   # render-only twin -> vision/out/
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

NAME = "qc_deepslate_foundry"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"F": "Casting hall", "P": "Pattern shop", "C": "Boiler house", "W": "Forge",
         "H": "Workers' terrace", "#": "Works street"}

LAYOUT = """
    #############
    #FFFFFFFFFFF#
    #FFFFFFFFFFF#
    #############
    #############
    #PPPP#CC#WWW#
    #PPPP#CC#WWW#
    #############
    #HHHHHHHHHHH#
    #############
"""

HEIGHTS = """
    .............
    .33333333333.
    .33333333333.
    .............
    .............
    .3333.92.333.
    .3333.22.333.
    .............
    .22333333322.
    .............
"""

GANTRIES = {(2, 3): (2, 3), (2, 4): (2, 3), (10, 3): (2, 3), (10, 4): (2, 3)}

STREET = dict(
    floor={1: "minecraft:smooth_stone", 2: "minecraft:deepslate_bricks",
           3: "minecraft:cobbled_deepslate", 4: "minecraft:deepslate_tiles"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:polished_deepslate", centre="minecraft:glowstone")

CASTING = dict(
    frame="minecraft:stripped_dark_oak_log", beam="minecraft:dark_oak_log",
    floor="minecraft:smooth_stone", wall="minecraft:polished_deepslate",
    glass="create:framed_glass",
    row="minecraft:deepslate_brick_stairs", coping="minecraft:polished_deepslate_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill=None,
    capital="minecraft:polished_deepslate", light="minecraft:glowstone",
    hang="minecraft:lantern", door=None, parapet="minecraft:polished_deepslate_wall",
    flight="minecraft:polished_deepslate_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea",
    # facade pieces: pale andesite dressings on the dark walls, as stone on Victorian
    # engineering brick; the deepslate weathered with brick and cracked patches
    accent="minecraft:polished_andesite", trim="minecraft:polished_andesite_stairs",
    wall_mix={"minecraft:deepslate_bricks": 0.10, "minecraft:cracked_deepslate_bricks": 0.05})

PATTERN = dict(
    CASTING, roof="minecraft:waxed_weathered_cut_copper_stairs",
    roof_slab="minecraft:waxed_weathered_cut_copper_slab",
    roof_full="minecraft:waxed_weathered_cut_copper",
    # the pattern shop dresses its windows in the roof's copper
    accent="minecraft:waxed_weathered_cut_copper",
    trim="minecraft:waxed_weathered_cut_copper_stairs",
    sill="minecraft:waxed_weathered_cut_copper_slab")

CHIMNEY = dict(
    CASTING, wall="minecraft:deepslate_bricks", quoin="minecraft:polished_blackstone_bricks",
    floor="minecraft:dark_oak_planks", sill="minecraft:polished_deepslate_slab",
    door="minecraft:dark_oak_door", flight="minecraft:dark_oak_stairs",
    parapet="minecraft:polished_blackstone_brick_wall", deck="minecraft:polished_blackstone",
    finial="minecraft:lantern", wall_mix={"minecraft:cracked_deepslate_bricks": 0.08})

FORGE = dict(CASTING, wall="minecraft:cobbled_deepslate", quoin="minecraft:polished_deepslate",
             row=None, coping="minecraft:cobbled_deepslate_stairs",
             parapet="minecraft:cobbled_deepslate_wall",
             # the forge's walls carry a diaper of nether brick: the heat shows through
             accent="minecraft:nether_bricks", trim="minecraft:nether_brick_stairs",
             wall_mix={"minecraft:deepslate": 0.12})

HOUSES = dict(
    CASTING, frame="minecraft:stripped_spruce_log", beam="minecraft:spruce_log",
    floor="minecraft:spruce_planks", wall="minecraft:deepslate_bricks",
    wall_upper="minecraft:packed_mud", party="minecraft:deepslate_bricks",
    quoin="minecraft:deepslate_bricks",
    row="minecraft:deepslate_brick_stairs", coping="minecraft:deepslate_brick_stairs",
    sill="minecraft:spruce_slab", capital="minecraft:spruce_planks",
    light="minecraft:shroomlight", door="minecraft:spruce_door",
    parapet="minecraft:deepslate_brick_wall", flight="minecraft:spruce_stairs",
    # timbered upper storeys: dark oak framing on packed-mud infill, spruce shutters
    accent="minecraft:dark_oak_log", trim="minecraft:spruce_stairs",
    shutter="minecraft:spruce_trapdoor",
    wall_mix={"minecraft:cracked_deepslate_bricks": 0.08})

COLUMNS = {
    "F": soften(cap="minecraft:deepslate_brick_stairs", base="minecraft:polished_blackstone"),
    "P": soften(cap="minecraft:deepslate_brick_stairs", base="minecraft:polished_blackstone"),
    "C": soften(cap="minecraft:polished_blackstone_brick_stairs"),
    "W": soften(cap="minecraft:cobbled_deepslate_stairs", base="minecraft:polished_deepslate"),
    "H": soften(cap="minecraft:spruce_stairs", base="minecraft:deepslate_bricks"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    common = dict(storeys=HEIGHTS, piers="thick")
    # casting hall: tall arched glazing on the yard floor, round-headed windows above,
    # a louvred clerestory under the hip, pilastered end bays, a dressed archway
    p.building("F", "warehouse", row=False, blocks=CASTING, span=GANTRIES, door_sides=("N",),
               facade_ground="arcade", facade="arched", facade_top="louvred",
               facade_end="pilastered", facade_blind="diaper", portal=True,
               finish=COLUMNS["F"], **common)
    # pattern shop: copper-dressed paired lights between round-headed windows
    p.building("P", "warehouse", row=False, blocks=PATTERN, facade_ground="framed",
               facade=["twin", "arched"], facade_top=["arched", "twin"],
               facade_blind="diaper", portal=True, finish=COLUMNS["P"], **common)
    # boiler house and chimney: lancet triplets up the shaft, round vents at the top
    p.building("C", "tower", blocks=CHIMNEY, roof="flat", facade_ground="framed",
               facade="lancet", facade_top="oculus", portal=True,
               finish=COLUMNS["C"], **common)
    # forge: blind walls in a nether-brick diaper, a louvred vent band on top
    p.building("W", "warehouse", row=False, blocks=FORGE, facade="diaper", facade_top="louvred",
               facade_blind="diaper", portal=True, finish=COLUMNS["W"], **common)
    # workers' terrace: shuttered brick ground floor, timbered storeys with an oriel
    # every third house
    p.building("H", "house", blocks=HOUSES, facade_ground="framed",
               facade=["timber", "bay", "timber"], facade_top=["timber", "bay", "timber"],
               portal=True, finish=COLUMNS["H"], **common)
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
