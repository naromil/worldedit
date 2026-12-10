"""qc_grand_library.py — a grand library round a reading court, from qckit templates (Shorts
batch 5 candidate: round-4 vote option A next to qc_college_quads, ghost 9 x 7 cells x 5
storeys).

The layout is the design: a Beaux-Arts library.  The main block runs the full width, four
storeys, an arcaded ground floor (the lending hall) under arched reading rooms and round
windows; a five-storey entrance pavilion stands forward of it in the middle of the front, and
two three-storey stack wings reach back round a reading court that opens onto the back
street.  Lawns flank the pavilion.  Slate mansard roofs over everything.

    ###########
    #SScccccSS#     S  stack wings (3 storeys)
    #SScccccSS#     c  the reading court (lawn, paths)
    #LLLLLLLLL#     L  the main block (4 storeys)
    #LLLLLLLLL#     P  the entrance pavilion (5 storeys), in front of and into the block
    #LLLPPPLLL#
    #gggPPPggg#     g  front lawns
    ###########     #  streets
    (S, L and P are one building, `L` on the map; storeys by cell)

Every block was chosen for this library (qckit has no defaults):

  walls    quartz bricks (a pale ashlar), smooth-quartz frames, quoins and cornices,
           polished-andesite dressings (a mid grey, so the arches, keystones and round
           windows read on the pale wall), chiseled-quartz capitals
  roofs    deepslate-tile mansards (slate), a lantern finial on each hip
  lights   glowstone set in the wall, lanterns hung inside
  court    grass with gravel paths edged in polished andesite, trees and benches
  streets  polished andesite and andesite, chiseled-stone-brick medallions

    python3 builds/qc_grand_library.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_grand_library.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_grand_library"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"L": "Grand library", "c": "Reading court", "g": "Lawn", "#": "Street"}
BUILD_ORDER = ["L"]

LAYOUT = """
    ###########
    #LLcccccLL#
    #LLcccccLL#
    #LLLLLLLLL#
    #LLLLLLLLL#
    #LLLLLLLLL#
    #gggLLLggg#
    ###########
"""
PAVILION = {(cx, cz) for cx in (4, 5, 6) for cz in (5, 6)}


def _storeys():
    out = {}
    for cz, row in enumerate(LAYOUT.strip("\n").splitlines()):
        for cx, ch in enumerate(row.strip()):
            if ch != "L":
                continue
            out[(cx, cz)] = 5 if (cx, cz) in PAVILION else (3 if cz <= 2 else 4)
    return out


STOREYS = _storeys()
# the pavilion's front: a round window over the door on the top storey, balconies below it
FACES = {}
for cx in (4, 5, 6):
    FACES[(cx, 6, 4, "S")] = "oculus"
    FACES[(cx, 6, 3, "S")] = "balcony"

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
           3: "minecraft:andesite", 4: "minecraft:andesite"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")

COURT = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:gravel", 4: "minecraft:grass_block"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:gravel", centre="minecraft:glowstone")

LAWN = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

BLOCKS = dict(
    frame="minecraft:smooth_quartz", beam="minecraft:smooth_quartz",
    quoin="minecraft:smooth_quartz",
    floor="minecraft:dark_oak_planks", wall="minecraft:quartz_bricks",
    glass="minecraft:glass_pane",
    row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:smooth_quartz_slab",
    capital="minecraft:chiseled_quartz_block", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:polished_andesite_stairs", flight="minecraft:dark_oak_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:lantern",
    accent="minecraft:polished_andesite", trim="minecraft:polished_andesite_stairs",
    rail="minecraft:andesite_wall", balcony="minecraft:smooth_quartz_slab",
    shutter=None)

DECOR = dict(
    pot=["minecraft:potted_white_tulip", "minecraft:potted_fern", "minecraft:potted_azure_bluet"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:white_tulip", "minecraft:azure_bluet", "minecraft:lily_of_the_valley",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:dark_oak_stairs",
    goods=["minecraft:bookshelf", "minecraft:barrel", "minecraft:chiseled_bookshelf"],
    logs="minecraft:dark_oak_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:andesite_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("c", blocks=COURT)
    p.road("g", blocks=LAWN)
    p.building("L", "library", blocks=BLOCKS, storeys=STOREYS, roof="mansard", roof_steep=3,
               doors=[(5, 6, "S"), (5, 3, "N"), (1, 4, "W"), (9, 4, "E")], door_width=3,
               facade_ground="arcade", facade=["arched", "pilastered"], facade_top="oculus",
               facade_end="twin", facade_at=FACES, portal=True)
    p.decor(DECOR, density=0.6, yards="cg", variety="order")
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
