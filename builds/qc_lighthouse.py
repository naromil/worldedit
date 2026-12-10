"""qc_lighthouse.py — a lighthouse on a grassy headland, from qckit templates (Shorts batch 5
candidate: round-4 vote option A next to qc_rail_terminus, ghost 3 x 3 cells x 10 storeys).

The layout is the design: one cell rises ten storeys out of a two-storey base of 3 x 3 cells
(the keeper's rooms and the oil store round the foot of the tower). The tower is banded white
and red a storey at a time, has a balcony gallery all round at storey 9 and a glazed lantern
room at storey 10 with its lamp in the middle, under a copper cap. A grass ring and a street
close the site.

    #######
    #~~~~~#      L  one building: the middle cell rises 10 storeys (gallery at 9, lantern
    #~LLL~#         room at 10), the 8 cells round it 2 storeys (the base); one hip roof, so
    #~LLL~#         the base gets a pent roof round the tower
    #~LLL~#      ~  the headland grass
    #~~~~~#      #  the street
    #######

Every block was chosen for this site (qckit has no defaults):

  tower    calcite (a soft white render) banded with red terracotta every other storey,
           polished-andesite frames, andesite cornices and sills, red-terracotta dressings,
           a sea-lantern lamp in a glass lantern room, a waxed exposed-copper cap
  base     the same white render and frames, the copper as its pent roof
  grass    grass with a polished-andesite edge course, oak trees and flowers from the decor
  street   stone bricks with a polished-andesite edge, sea-lantern joints

    python3 builds/qc_lighthouse.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_lighthouse.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qckit.blocks import base                                   # noqa: E402

NAME = "qc_lighthouse"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"L": "Lighthouse", "#": "Street", "~": "Headland"}
BUILD_ORDER = ["L"]

LAYOUT = """
    #######
    #~~~~~#
    #~LLL~#
    #~LLL~#
    #~LLL~#
    #~~~~~#
    #######
"""
TOWER = (3, 3)
TOWER_STOREYS = 10
GALLERY = TOWER_STOREYS - 2        # 0-based storey of the balcony gallery
LANTERN = TOWER_STOREYS - 1        # 0-based storey of the lantern room

STOREYS = {(cx, cz): (TOWER_STOREYS if (cx, cz) == TOWER else 2)
           for cx in range(2, 5) for cz in range(2, 5)}
FACES = {}
for s in "NESW":
    FACES[(TOWER[0], TOWER[1], GALLERY, s)] = "balcony"
    FACES[(TOWER[0], TOWER[1], LANTERN, s)] = "mullioned"

# the base's top storey is one open room round the tower cell: give the flight up into the
# tower a wall to climb along (the tower cell's north plane on that storey)
CLIMB = {(TOWER[0], TOWER[1], 1, "N"): "wall"}

WHITE = "minecraft:calcite"
RED = "minecraft:red_terracotta"
LAMP = "minecraft:sea_lantern"

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:sea_lantern")

GRASS = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:sea_lantern")

BLOCKS = dict(
    frame="minecraft:polished_andesite", beam="minecraft:polished_andesite",
    quoin="minecraft:polished_andesite",
    floor="minecraft:spruce_planks", deck="minecraft:moss_block",
    wall=WHITE, glass="minecraft:glass_pane",
    row="minecraft:polished_andesite_stairs", coping="minecraft:polished_andesite_stairs",
    roof="minecraft:waxed_exposed_cut_copper_stairs",
    roof_slab="minecraft:waxed_exposed_cut_copper_slab",
    roof_full="minecraft:waxed_exposed_cut_copper",
    sill="minecraft:polished_andesite_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door", parapet="minecraft:andesite_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea",
    accent=RED, trim="minecraft:polished_andesite_stairs",
    rail="minecraft:andesite_wall", balcony="minecraft:polished_andesite_slab",
    shutter=None, finial="minecraft:lantern", crown="minecraft:polished_andesite")

DECOR = dict(
    pot=["minecraft:potted_poppy", "minecraft:potted_fern", "minecraft:potted_azure_bluet"],
    planter="minecraft:coarse_dirt",
    flower=["minecraft:poppy", "minecraft:oxeye_daisy", "minecraft:cornflower",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:barrel", "minecraft:spruce_planks"],
    logs="minecraft:spruce_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:stone_brick_wall")


def bands(b):
    """Paint the tower red every other storey above the base, its red dressings white (storeys 3, 5, 7: 0-based 2, 4,
    6), and set the lamp in the middle of the lantern room."""
    x0, z0 = TOWER[0] * 8, TOWER[1] * 8
    for q, s in list(b.b.items()):
        x, y, z = q
        if not (x0 - 2 <= x <= x0 + 10 and z0 - 2 <= z <= z0 + 10):
            continue
        storey = (y - 1) // 8 if y >= 1 else 0
        if storey in (2, 4, 6) and base(s) in (WHITE, RED):
            b.b[q] = RED if base(s) == WHITE else WHITE    # the dressings swap, so they show
    for y in range(LANTERN * 8 + 1, LANTERN * 8 + 4):
        q = (x0 + 4, y, z0 + 4)
        if q not in b.b:
            b.b[q] = LAMP


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=GRASS)
    p.building("L", "tower", blocks=BLOCKS, storeys=STOREYS, piers="2x2", roof="hip",
               doors=[(3, 4, "S"), (3, 2, "N")], door_width=3,
               facade_ground="arched", facade="oculus", facade_top="arched",
               facade_at=FACES, portal=True, party=CLIMB, finish=bands)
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
