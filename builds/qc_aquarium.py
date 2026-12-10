"""qc_aquarium.py — Quarterton's aquarium, from qckit templates (Shorts batch 7: round-6 vote
option A next to qc_planetarium, "an aquarium"; pre-chosen, no audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): an aquarium park on its own lagoons, not one
tank house.  The signature move is the ocean hall: a 5 x 5-cell ring of galleries round a
pillar-free room four storeys high (qckit's `hollow`, T61) that opens straight up into a
tall prismarine pyramid (`hollow_top="roof"`), standing in a U of lagoons, with glass
pavilions either side and a long reef gallery across the water in front.

    ###############
    #EEE#AAAAA#WWW#     A  the ocean hall: a ring of galleries round a hollow 3 x 3,
    #EEE#AAAAA#WWW#        four storeys, open to its pyramid
    #EEE#AAAAA#WWW#     E W  the kelp and coral pavilions (four storeys, glass)
    #####AAAAA#####     S  the reef gallery (three storeys, a roof garden)
    #~~~#AAAAA#~~~#     ~  the lagoons
    #~~~#######~~~#     #  promenades
    #~~~#SSSSS#~~~#
    #~~~#SSSSS#~~~#
    #~~~~~~~~~~~~~#
    ###############

Every block was chosen for this park (qckit has no defaults):

  ocean hall white terracotta with dark-prismarine frames and prismarine-brick dressings,
             a prismarine-brick pyramid, sea lanterns set in the walls
  pavilions  curtain glass on dark-prismarine mullions over a white-terracotta base, a
             roof garden
  gallery    the same, arcaded to the water
  promenade  polished diorite and white terracotta, sea lanterns on the joints
  lagoons    water with a prismarine-brick rim

    python3 builds/qc_aquarium.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_aquarium.py   # render-only twin -> vision/out/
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

NAME = "qc_aquarium"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"A": "Ocean hall", "E": "Kelp pavilion", "W": "Coral pavilion",
         "S": "Reef gallery", "~": "Lagoon", "#": "Promenade"}
BUILD_ORDER = ["A", "E", "W", "S"]

LAYOUT = """
    ###############
    #EEE#AAAAA#WWW#
    #EEE#AAAAA#WWW#
    #EEE#AAAAA#WWW#
    #####AAAAA#####
    #~~~#AAAAA#~~~#
    #~~~#######~~~#
    #~~~#SSSSS#~~~#
    #~~~#SSSSS#~~~#
    #~~~~~~~~~~~~~#
    ###############
"""
HEIGHTS = """
    ...............
    .444.44444.444.
    .444.44444.444.
    .444.44444.444.
    .....44444.....
    .....44444.....
    ...............
    .....33333.....
    .....33333.....
    ...............
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the ocean hall: no unit in the middle 3 x 3, one room from the floor to the pyramid
OCEAN = {(cx, cz): (0, 4) for cx in (6, 7, 8) for cz in (2, 3, 4)}

PROMENADE = dict(
    floor={1: "minecraft:white_terracotta", 2: "minecraft:polished_diorite",
           3: "minecraft:white_terracotta", 4: "minecraft:polished_diorite"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:prismarine_bricks", centre="minecraft:sea_lantern")
LAGOON = dict(PROMENADE, floor={1: "minecraft:prismarine_bricks", 2: "minecraft:water",
                                3: "minecraft:water", 4: "minecraft:water"},
              joint={1: "minecraft:prismarine_bricks"},
              medallion="minecraft:water", centre="minecraft:water")

HALL = dict(
    frame="minecraft:dark_prismarine", beam="minecraft:dark_prismarine",
    quoin="minecraft:dark_prismarine",
    floor="minecraft:polished_diorite", wall="minecraft:white_terracotta",
    glass="create:framed_glass",
    row="minecraft:prismarine_brick_stairs", coping="minecraft:prismarine_brick_stairs",
    roof="minecraft:prismarine_brick_stairs", roof_slab="minecraft:prismarine_brick_slab",
    roof_full="minecraft:prismarine_bricks", sill="minecraft:prismarine_brick_slab",
    capital="minecraft:prismarine_bricks", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:birch_door",
    parapet="minecraft:prismarine_wall", flight="minecraft:birch_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:sea_lantern", crown="minecraft:dark_prismarine",
    accent="minecraft:prismarine_bricks", trim="minecraft:prismarine_brick_stairs",
    rail="minecraft:prismarine_wall", balcony="minecraft:prismarine_brick_slab",
    shutter=None)
PAVILION = dict(HALL, deck="minecraft:white_terracotta")

DECOR = dict(
    pot=["minecraft:potted_blue_orchid", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:blue_orchid", "minecraft:cornflower", "minecraft:grass"],
    seat="minecraft:birch_stairs",
    bush=["minecraft:azalea_leaves"],
    post="minecraft:prismarine_wall", lamp="minecraft:sea_lantern")

COLUMNS = {"A": soften(cap="minecraft:prismarine_brick_stairs", base="minecraft:prismarine_bricks")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=PROMENADE)
    p.road("~", blocks=LAGOON)
    p.building("A", "hall", blocks=HALL, storeys=STOREYS, roof="hip", roof_rise=18,
               piers="thick", partition="rooms", hollow=OCEAN, hollow_top="roof",
               doors=[(7, 1, "N"), (7, 5, "S")], door_width=3,
               facade_ground="arcade", facade="arched", facade_top="oculus", portal=True,
               finish=COLUMNS["A"])
    for ch, cx in (("E", 2), ("W", 12)):
        p.building(ch, "loft", blocks=PAVILION, storeys=STOREYS, roof="garden",
                   doors=[(cx, 3, "S"), (cx, 1, "N")], door_width=3,
                   facade_ground="arcade", facade="mullioned", portal=True)
    p.building("S", "library", blocks=PAVILION, storeys=STOREYS, roof="garden",
               doors=[(7, 7, "N")], door_width=3,
               facade_ground="arcade", facade="mullioned", facade_end="oculus", portal=True)
    p.decor(DECOR, density=0.6, variety="order")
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
