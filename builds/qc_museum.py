"""qc_museum.py — Quarterton's museum of natural history, from qckit templates (Shorts batch
6: round-5 vote option A next to qc_grand_library, "a museum"; pre-chosen, no audience answers
known).

Built at the batch 2-3 scale (user, 2026-11-22): a museum precinct, not one hall.  The
signature move is the cathedral front: a 13-cell terracotta facade with two eight-storey
towers and a six-storey entrance bay between them, like a Romanesque natural-history museum.

    ###############
    #NNNNNNNNNNNNN#     N  the museum, one building: the back galleries (two storeys),
    #NNNNNNNNNNNNN#        the central hall (three storeys) between two light courts,
    #~~~#NNNNN#~~~#        the front range (four storeys), its twin towers (eight) and
    #~~~#NNNNN#~~~#        the entrance bay (six)
    #NNNNNNNNNNNNN#     ~  the light courts (fossil gardens)
    #NNNNNNNNNNNNN#     g  the front lawns
    #ggggggggggggg#     #  streets
    ###############

Every block was chosen for this museum (qckit has no defaults):

  walls     white (buff) terracotta in bands of cyan (blue-grey) terracotta for the
            dressings, cut-sandstone frames, smooth-sandstone cornices, a slate hip
  towers    the same, lancet windows, lantern finials on the crowns
  courts    moss and coarse dirt with bone-block "fossils" on the medallions
  streets   smooth sandstone and polished andesite, glowstone joints

    python3 builds/qc_museum.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_museum.py   # render-only twin -> vision/out/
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

NAME = "qc_museum"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"N": "Natural history museum", "~": "Fossil garden", "g": "Lawn", "#": "Street"}
BUILD_ORDER = ["N"]

LAYOUT = """
    ###############
    #NNNNNNNNNNNNN#
    #NNNNNNNNNNNNN#
    #~~~#NNNNN#~~~#
    #~~~#NNNNN#~~~#
    #NNNNNNNNNNNNN#
    #NNNNNNNNNNNNN#
    #ggggggggggggg#
    ###############
"""
HEIGHTS = """
    ...............
    .2222222222222.
    .2222222222222.
    .....33333.....
    .....33333.....
    .4488446448844.
    .4488446448844.
    ...............
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)
FACES = {(7, 6, 6, "S"): "oculus", (7, 6, 5, "S"): "balcony"}
for cx in (3, 4, 10, 11):
    for cz in (5, 6):
        FACES[(cx, cz, 8)] = "oculus"
        FACES[(cx, cz, 7)] = "lancet"
        FACES[(cx, cz, 6)] = "lancet"

STREET = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:polished_andesite",
           3: "minecraft:smooth_sandstone", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_sandstone", centre="minecraft:glowstone")
COURT = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:moss_block",
           3: "minecraft:coarse_dirt", 4: "minecraft:moss_block"},
    joint={1: "minecraft:glowstone"}, over={2: "minecraft:fern"}, post=None,
    medallion="minecraft:bone_block", centre="minecraft:bone_block")
LAWN = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:smooth_sandstone"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

MUSEUM = dict(
    frame="minecraft:cut_sandstone", beam="minecraft:cut_sandstone",
    quoin="minecraft:cyan_terracotta",
    floor="minecraft:oak_planks", wall="minecraft:white_terracotta",
    glass="create:framed_glass",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:oak_door",
    parapet="minecraft:sandstone_wall", flight="minecraft:oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern",
    accent="minecraft:cyan_terracotta", trim="minecraft:smooth_sandstone_stairs",
    rail="minecraft:sandstone_wall", balcony="minecraft:smooth_sandstone_slab",
    shutter=None, crown="minecraft:cut_sandstone")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_azure_bluet"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:azure_bluet", "minecraft:oxeye_daisy", "minecraft:grass",
            "minecraft:fern"],
    seat="minecraft:oak_stairs",
    goods=["minecraft:bookshelf", "minecraft:barrel"],
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:sandstone_wall", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:sandstone_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=COURT)
    p.road("g", blocks=LAWN)
    p.building("N", "hall", blocks=MUSEUM, storeys=STOREYS, roof="hip", piers="thick",
               partition="rooms",
               doors=[(7, 6, "S"), (7, 1, "N"), (1, 5, "W"), (13, 5, "E")], door_width=3,
               facade_ground="arcade", facade=["arched", "twin", "arched"],
               facade_top="oculus", facade_end="pilastered", facade_at=FACES, portal=True,
               finish=soften(cap="minecraft:smooth_sandstone_stairs",
                             base="minecraft:cut_sandstone"))
    p.decor(DECOR, density=0.6, yards="~g", variety="order")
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
