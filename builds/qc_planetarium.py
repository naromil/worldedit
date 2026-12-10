"""qc_planetarium.py — Quarterton's planetarium and science park, from qckit templates (Shorts
batch 6: round-5 vote option A next to qc_observatory, "a planetarium"; pre-chosen, no
audience answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a science park, not one dome.  The signature
move is the stepped dome: the 5 x 5-cell star hall rises in rings, two, three, four storeys to
a six-storey crown, and the hip roofs on every ring read as one dome from the air.

    ###############
    #AAA#DDDDD#AAA#     D  the star hall: the stepped dome (2 / 3 / 4 / 6 storeys)
    #AAA#DDDDD#AAA#     A  two museum wings (three storeys, arcaded)
    #AAA#DDDDD#AAA#     T  two telescope towers (eight storeys)
    #####DDDDD#####     g  the orrery gardens
    #TgggDDDDDgggT#     c  the forecourt
    #####ccccc#####     S  the science gallery (two storeys, a long arcade)
    #SSSSSSSSSSSSS#     #  avenues
    ###############

Every block was chosen for this park (qckit has no defaults):

  star hall   white concrete rings with smooth-quartz frames and light-blue terracotta
              dressings, a copper (oxidised cut copper) hip on every ring, end-rod finials
  wings       calcite with polished-diorite dressings and quartz frames, slate hips
  towers      smooth quartz, oculus windows at the top, copper caps
  gallery     calcite arcade, a garden roof
  avenues     smooth stone and polished diorite, sea lanterns on the joints
  gardens     moss and grass with a quartz path, a fountain on each node

    python3 builds/qc_planetarium.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_planetarium.py   # render-only twin -> vision/out/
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

NAME = "qc_planetarium"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"D": "Star hall", "A": "Museum wing", "T": "Telescope tower", "S": "Science gallery",
         "g": "Orrery garden", "c": "Forecourt", "#": "Avenue"}
BUILD_ORDER = ["D", "A", "T", "S"]

LAYOUT = """
    ###############
    #AAA#DDDDD#AAA#
    #AAA#DDDDD#AAA#
    #AAA#DDDDD#AAA#
    #####DDDDD#####
    #TgggDDDDDgggT#
    #####ccccc#####
    #SSSSSSSSSSSSS#
    ###############
"""
HEIGHTS = """
    ...............
    .333.23332.333.
    .333.34443.333.
    .333.34643.333.
    .....34443.....
    .8...23332...8.
    ...............
    .2222222222222.
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)
# the dome's rings are rooms on every side, so each flight up gets a wall to climb
DOME_FLIGHTS = {(7, 2, 2, "N"): "wall", (7, 3, 3, "N"): "wall"}
FACES = {}
for side in "NESW":
    FACES[(1, 5, 8, side)] = "oculus"
    FACES[(13, 5, 8, side)] = "oculus"
    FACES[(7, 3, 6, side)] = "oculus"

AVENUE = dict(
    floor={1: "minecraft:smooth_stone", 2: "minecraft:polished_diorite",
           3: "minecraft:smooth_stone", 4: "minecraft:polished_diorite"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_quartz_block", centre="minecraft:sea_lantern")
GARDEN = dict(
    floor={1: "minecraft:smooth_stone", 2: "minecraft:moss_block",
           3: "minecraft:grass_block", 4: "minecraft:quartz_bricks"},
    joint={1: "minecraft:sea_lantern"}, over={2: "minecraft:azalea_leaves"}, post=None,
    medallion="minecraft:quartz_bricks", centre="minecraft:water")
FORECOURT = dict(AVENUE, floor={1: "minecraft:polished_diorite", 2: "minecraft:quartz_bricks",
                                3: "minecraft:smooth_quartz", 4: "minecraft:quartz_bricks"})

DOME = dict(
    frame="minecraft:smooth_quartz", beam="minecraft:smooth_quartz",
    quoin="minecraft:quartz_pillar",
    floor="minecraft:polished_deepslate", wall="minecraft:white_concrete",
    glass="create:framed_glass",
    row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
    roof="minecraft:oxidized_cut_copper_stairs", roof_slab="minecraft:oxidized_cut_copper_slab",
    roof_full="minecraft:oxidized_cut_copper", sill="minecraft:smooth_quartz_slab",
    capital="minecraft:chiseled_quartz_block", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:birch_door",
    parapet="minecraft:diorite_wall", flight="minecraft:quartz_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:end_rod",
    accent="minecraft:light_blue_terracotta", trim="minecraft:smooth_quartz_stairs",
    rail="minecraft:diorite_wall", balcony="minecraft:smooth_quartz_slab",
    shutter=None, crown="minecraft:quartz_block")
WING = dict(DOME, wall="minecraft:calcite", accent="minecraft:polished_diorite",
            roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
            roof_full="minecraft:deepslate_tiles", finial="minecraft:lantern",
            floor="minecraft:birch_planks")
TOWER = dict(DOME, wall="minecraft:smooth_quartz", accent="minecraft:light_blue_terracotta")
GALLERY = dict(WING, deck="minecraft:smooth_quartz")

DECOR = dict(
    pot=["minecraft:potted_blue_orchid", "minecraft:potted_azure_bluet", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:blue_orchid", "minecraft:azure_bluet", "minecraft:cornflower",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:birch_stairs",
    goods=["minecraft:bookshelf", "minecraft:barrel"],
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves"],
    post="minecraft:diorite_wall", lamp="minecraft:sea_lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves",
    basin="minecraft:diorite_wall")

COLUMNS = {
    "D": soften(cap="minecraft:smooth_quartz_stairs", base="minecraft:quartz_bricks"),
    "A": soften(cap="minecraft:smooth_quartz_stairs", base="minecraft:polished_diorite"),
    "T": soften(cap="minecraft:smooth_quartz_stairs", base="minecraft:quartz_bricks"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=AVENUE)
    p.road("g", blocks=GARDEN)
    p.road("c", blocks=FORECOURT)
    p.building("D", "hall", blocks=DOME, storeys=STOREYS, roof="hip", piers="thick",
               partition="rooms",
               doors=[(7, 5, "S"), (7, 1, "N"), (5, 3, "W"), (9, 3, "E")], door_width=3,
               facade_ground="arcade", facade="lancet", facade_top="oculus",
               facade_at=FACES, party=DOME_FLIGHTS, portal=True, finish=COLUMNS["D"])
    p.building("A", "library", blocks=WING, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(2, 3, "S"), (12, 3, "S")],
               facade_ground="arcade", facade=["arched", "pilastered"], portal=True,
               finish=COLUMNS["A"])
    p.building("T", "tower", blocks=TOWER, storeys=STOREYS, piers="thick",
               doors=[(1, 5, "N"), (13, 5, "N")],
               facade="twin", facade_ground="arched", facade_at=FACES, finish=COLUMNS["T"])
    p.building("S", "library", blocks=GALLERY, storeys=STOREYS, roof="garden",
               doors=[(7, 7, "N"), (1, 7, "S"), (13, 7, "S")],
               facade_ground="arcade", facade="arched")
    p.decor(DECOR, density=0.6, yards="g", variety="order")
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
