"""qc_clock_tower.py — a town clock tower on a square, from qckit templates (Shorts batch 5
candidate: round-4 vote option A next to qc_hanging_gardens, ghost 4 x 4 cells x 9 storeys).

The layout is the design: a square shaft of 2 x 2 cells rises nine storeys out of a two-storey
arcaded base (the ring of 12 cells round it), with a round clock face on every side near the
top, an open belfry above it and a copper hip roof. The base is a market loggia with a roof
terrace; a garden ring and a street close the square.

    ##########
    #~~~~~~~~#      T  one building: the inner 2 x 2 cells rise 9 storeys (clock faces at
    #~~TTTT~~#         storey 8, belfry at 9), the ring of 12 round them 2 storeys (the loggia);
    #~~TTTT~~#         one hip roof, so the loggia gets a pent roof round the shaft
    #~~TTTT~~#      ~  the garden ring
    #~~TTTT~~#      #  the street

Every block was chosen for this square (qckit has no defaults):

  shaft    terracotta (a warm baked brick) on cut-sandstone frames, chiseled-sandstone
           capitals, white-concrete clock dials (oculus accent) on the terracotta, copper hip
           roof (waxed oxidized cut copper) so it reads green against the sandstone town
  loggia   the same brick and frames, smooth-sandstone cornices, the copper roof as a pent
           roof round the shaft
  garden   grass with a cut-sandstone edge course, oak trees and flowers from the decor
  street   smooth sandstone, cut-sandstone edge, lanterns at the joints, copper medallions

    python3 builds/qc_clock_tower.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_clock_tower.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_clock_tower"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"T": "Clock tower", "#": "Street", "~": "Garden"}
BUILD_ORDER = ["T"]

LAYOUT = """
    ##########
    #~~~~~~~~#
    #~~~~~~~~#
    #~~TTTT~~#
    #~~TTTT~~#
    #~~TTTT~~#
    #~~TTTT~~#
    #~~~~~~~~#
    #~~~~~~~~#
    ##########
"""
SHAFT = {(4, 4), (5, 4), (4, 5), (5, 5)}
TOWER_STOREYS = 9
CLOCK = TOWER_STOREYS - 2          # 0-based storey of the clock faces, the belfry above it

# the clock faces: one oculus on every outward face of the shaft, at the clock storey
CLOCK_FACES = {}
for (cx, cz) in SHAFT:
    CLOCK_FACES[(cx, cz, CLOCK, "N" if cz == 4 else "S")] = "oculus"
    CLOCK_FACES[(cx, cz, CLOCK, "W" if cx == 4 else "E")] = "oculus"

# one building: the loggia ring 2 storeys, the shaft 9
STOREYS = {(cx, cz): (TOWER_STOREYS if (cx, cz) in SHAFT else 2)
           for cx in range(3, 7) for cz in range(3, 7)}
# the shaft's units are open to each other, so give each storey's flight a wall to climb along:
# a party wall on the shaft's middle plane (between its west and east halves, north side)
CLIMB = {(4, 4, s, "E"): "wall" for s in range(1, TOWER_STOREYS - 1)}

STREET = dict(
    floor={1: "minecraft:cut_sandstone", 2: "minecraft:smooth_sandstone",
           3: "minecraft:smooth_sandstone", 4: "minecraft:smooth_sandstone"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:waxed_oxidized_cut_copper", centre="minecraft:shroomlight")

GARDEN = dict(
    floor={1: "minecraft:cut_sandstone", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:shroomlight")

BRICK = dict(
    frame="minecraft:cut_sandstone", beam="minecraft:cut_sandstone",
    quoin="minecraft:cut_sandstone",
    floor="minecraft:smooth_sandstone", deck="minecraft:moss_block",
    wall="minecraft:terracotta", glass="minecraft:orange_stained_glass_pane",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:waxed_oxidized_cut_copper_stairs",
    roof_slab="minecraft:waxed_oxidized_cut_copper_slab",
    roof_full="minecraft:waxed_oxidized_cut_copper",
    sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:shroomlight",
    hang="minecraft:lantern", door=None, parapet="minecraft:sandstone_wall",
    flight="minecraft:smooth_sandstone_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:flowering_azalea",
    accent="minecraft:white_concrete", trim="minecraft:smooth_sandstone_stairs")

TOWER = dict(BRICK, finial="minecraft:lantern", crown="minecraft:chiseled_sandstone")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_azure_bluet",
         "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:poppy", "minecraft:oxeye_daisy", "minecraft:azure_bluet",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:smooth_sandstone_stairs",
    goods=["minecraft:barrel", "minecraft:pumpkin", "minecraft:hay_block"],
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    awning=["minecraft:orange_wool", "minecraft:white_wool"],
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:sandstone_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=GARDEN)
    p.building("T", "tower", blocks=TOWER, storeys=STOREYS, piers="2x2", roof="hip",
               doors=[(4, 6, "S"), (5, 3, "N"), (3, 5, "W"), (6, 4, "E")], door_width=3,
               facade_ground="arcade", facade=["arched", "lancet"], facade_top="arched",
               facade_at=CLOCK_FACES, portal=True, party=CLIMB)
    p.decor(DECOR, density=0.6, yards="~", variety="order")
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
