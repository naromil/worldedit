"""qc_covered_market.py — a covered market hall on a street block, from qckit templates
(Shorts batch 5 candidate: round-4 vote option B next to qc_hanging_gardens, ghost 10 x 7
cells x 3 storeys).

The layout is the design: a basilica-shaped market. A nave of 10 x 3 cells stands three storeys
tall with a clerestory and a slate gable roof along its length; an aisle of 10 x 2 cells runs
down each side two storeys tall under its own gable, with an arcade of round-headed openings
onto the street where the stalls spill out. Inside, each part is one open hall
(`partition="open"`). A street runs round the block.

    ############
    #AAAAAAAAAA#      N  the nave: 3 storeys, clerestory, gable along x
    #AAAAAAAAAA#      A  the aisles: 2 storeys, arcaded, gable along x
    #NNNNNNNNNN#      #  the street round it, with stalls and lamps from the decor
    #NNNNNNNNNN#
    #NNNNNNNNNN#
    #AAAAAAAAAA#
    #AAAAAAAAAA#
    ############

Every block was chosen for this market (qckit has no defaults):

  hall     red brick walls with stone-brick frames and dressings, polished-andesite accents,
           plain glass, deepslate-tile gable roofs (a slate roof over a Victorian market),
           glowstone lamps, spruce doors
  street   stone bricks with a polished-andesite edge course, lanterns at the joints,
           chiseled stone-brick medallions

    python3 builds/qc_covered_market.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_covered_market.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_covered_market"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"N": "Market nave", "A": "Market aisle", "#": "Street"}
BUILD_ORDER = ["A", "N"]

LAYOUT = """
    ############
    #AAAAAAAAAA#
    #AAAAAAAAAA#
    #NNNNNNNNNN#
    #NNNNNNNNNN#
    #NNNNNNNNNN#
    #AAAAAAAAAA#
    #AAAAAAAAAA#
    ############
"""

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")

HALL = dict(
    frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:stone_bricks",
    floor="minecraft:polished_andesite", wall="minecraft:bricks",
    glass="minecraft:glass_pane",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:spruce_door", parapet="minecraft:stone_brick_wall",
    flight="minecraft:stone_brick_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea",
    accent="minecraft:polished_andesite", trim="minecraft:stone_brick_stairs")

AISLE = dict(HALL)
NAVE = dict(HALL, gable="minecraft:bricks")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_spruce_sapling"],
    planter="minecraft:coarse_dirt",
    flower=["minecraft:red_tulip", "minecraft:white_tulip", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:pumpkin", "minecraft:melon", "minecraft:hay_block",
           "minecraft:composter"],
    bush=["minecraft:spruce_leaves", "minecraft:azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    awning=["minecraft:red_wool", "minecraft:white_wool", "minecraft:green_wool",
            "minecraft:yellow_wool"],
    trunk="minecraft:spruce_log", crown="minecraft:spruce_leaves",
    basin="minecraft:stone_brick_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.building("A", "hall", blocks=AISLE, storeys=2, partition="open", roof="gable",
               roof_axis="x", doors=[(5, 1, "N"), (6, 7, "S")], door_width=3,
               facade_ground="arcade", facade="arched", facade_end="pilastered", portal=True)
    p.building("N", "hall", blocks=NAVE, storeys=3, partition="open", roof="gable",
               roof_axis="x", doors=[(1, 4, "W"), (10, 4, "E")], door_width=3,
               facade_ground="arcade", facade="clerestory", facade_top="arched",
               facade_end="oculus", portal=True)
    p.decor(DECOR, density=0.7, weights={"A": {"stall": 3}}, variety="order")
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
