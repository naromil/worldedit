"""qc_royal_stables.py — Quarterton's royal stables, from qckit templates (Shorts batch 8:
round-7 vote option A next to qc_royal_palace, "royal stables"; pre-chosen, no audience
answers known).

Built at the batch 2-3 scale (user, 2026-11-22): the palace's whole mews, not one stable.
The signature move is the riding house: a hall thirteen bays long with no post in it (qckit's
`hollow`, T61), open straight up into its gable roof, where the horses are schooled under
cover; two end pavilions close it.  South of it the mews court is framed by two stable ranges
and a front range whose clock tower stands over the carriage arch (`span`), with the
paddocks on both flanks.

    #################
    #HHHHHHHHHHHHHHH#     H  the riding house: two storeys under one gable, its middle
    #HHHHHHHHHHHHHHH#        row a hollow thirteen bays long; end pavilions of three
    #HHHHHHHHHHHHHHH#
    #################
    #pp#WWyyyyyEE#pp#     W E  the west and east stable ranges (two, haylofts above)
    #pp#WWyyyyyEE#pp#     y  the mews court
    #pp#WWyyyyyEE#pp#     p  paddocks
    #pp#WWyyyyyEE#pp#
    #pp#FFFFyFFFF#pp#     F  the front range: carriage houses (two), a clock tower of four
    #pp#FFFFyFFFF#pp#        either side of the arch and over it
    #################

Every block was chosen for this mews (qckit has no defaults; the palace next door is red
brick and white quartz, so the mews is warm stone and wine-dark timber):

  ranges     smooth sandstone with stripped crimson frames and quoins, cut-sandstone sills,
             crimson-plank roofs, crimson trapdoor shutters and stable doors
  riding hse the same, its long sides arcaded, oculi in the gables
  clock      chiseled sandstone dressings, an oculus clock face on every side
  court      sandstone and smooth sandstone setts, a trough in the middle
  paddocks   grass and coarse dirt round a gravel track, hay and oak trees
  streets    smooth sandstone and polished granite, lanterns on the joints

    python3 builds/qc_royal_stables.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_royal_stables.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_royal_stables"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"H": "Riding house", "W": "West stables", "E": "East stables", "F": "Clock range",
         "y": "Mews court", "p": "Paddock", "#": "Street"}
BUILD_ORDER = ["H", "F", "W", "E"]

LAYOUT = """
    #################
    #HHHHHHHHHHHHHHH#
    #HHHHHHHHHHHHHHH#
    #HHHHHHHHHHHHHHH#
    #################
    #pp#WWyyyyyEE#pp#
    #pp#WWyyyyyEE#pp#
    #pp#WWyyyyyEE#pp#
    #pp#WWyyyyyEE#pp#
    #pp#FFFFyFFFF#pp#
    #pp#FFFFyFFFF#pp#
    #################
"""
HEIGHTS = """
    .................
    .322222222222223.
    .322222222222223.
    .322222222222223.
    .................
    ....22.....22....
    ....22.....22....
    ....22.....22....
    ....22.....22....
    ....2224.4222....
    ....2224.4222....
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the riding house: its middle row has no unit at all between the end pavilions
SCHOOL = {(cx, 2): (0, 2) for cx in range(2, 15)}
# the clock tower: storeys 1-3 over the carriage arch, between the tower cells
ARCH = {(8, 9): (1, 4), (8, 10): (1, 4)}
CLOCK = {(cx, cz, 3, side): "oculus" for cx in (7, 8, 9) for cz in (9, 10)
         for side in "NESW"}

STREET = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:polished_granite",
           3: "minecraft:smooth_sandstone", 4: "minecraft:polished_granite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_sandstone", centre="minecraft:lantern")
COURT = dict(STREET, floor={1: "minecraft:sandstone", 2: "minecraft:smooth_sandstone",
                            3: "minecraft:sandstone", 4: "minecraft:cut_sandstone"},
             medallion="minecraft:chiseled_sandstone", centre="minecraft:water")
PADDOCK = dict(STREET, floor={1: "minecraft:gravel", 2: "minecraft:coarse_dirt",
                              3: "minecraft:grass_block", 4: "minecraft:grass_block"},
               joint={1: "minecraft:oak_fence"},
               medallion="minecraft:gravel", centre="minecraft:grass_block")

MEWS = dict(
    frame="minecraft:stripped_crimson_stem", beam="minecraft:stripped_crimson_stem",
    quoin="minecraft:stripped_crimson_stem",
    floor="minecraft:spruce_planks", wall="minecraft:smooth_sandstone",
    wall_upper="minecraft:smooth_sandstone", glass="create:framed_glass",
    row="minecraft:crimson_stairs", coping="minecraft:crimson_stairs",
    roof="minecraft:crimson_stairs", roof_slab="minecraft:crimson_slab",
    roof_full="minecraft:crimson_planks", sill="minecraft:cut_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:crimson_door",
    parapet="minecraft:sandstone_wall", flight="minecraft:crimson_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    deck="minecraft:smooth_sandstone", finial="minecraft:lantern",
    crown="minecraft:chiseled_sandstone",
    accent="minecraft:stripped_crimson_hyphae", trim="minecraft:crimson_stairs",
    rail="minecraft:crimson_fence", balcony="minecraft:crimson_slab",
    shutter="minecraft:crimson_trapdoor", gable="minecraft:smooth_sandstone")
CLOCKTOWER = dict(MEWS, accent="minecraft:chiseled_sandstone",
                  crown="minecraft:chiseled_sandstone", finial="minecraft:lantern")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern",
         "minecraft:potted_crimson_roots"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:red_tulip", "minecraft:poppy", "minecraft:grass"],
    seat="minecraft:crimson_stairs",
    goods=["minecraft:hay_block", "minecraft:barrel", "minecraft:hay_block"],
    logs="minecraft:stripped_oak_log",
    awning=["minecraft:red_wool", "minecraft:white_wool"],
    post="minecraft:crimson_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    basin="minecraft:sandstone_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("y", blocks=COURT)
    p.road("p", blocks=PADDOCK)
    p.building("H", "hall", blocks=MEWS, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=10, hollow=SCHOOL, hollow_top="roof",
               doors=[(8, 3, "S"), (8, 1, "N"), (1, 2, "W"), (15, 2, "E")], door_width=3,
               facade_ground="arcade", facade="arched", facade_end="oculus")
    p.building("W", "workshop", blocks=MEWS, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(5, 6, "E"), (4, 7, "W")], door_width=3,
               facade_ground="arcade", facade="louvred", facade_end="oculus")
    p.building("E", "workshop", blocks=MEWS, storeys=STOREYS, roof="gable", roof_axis="z",
               doors=[(11, 6, "W"), (12, 7, "E")], door_width=3,
               facade_ground="arcade", facade="louvred", facade_end="oculus")
    p.building("F", "townhouse", blocks=CLOCKTOWER, storeys=STOREYS, roof="hip", span=ARCH,
               doors=[(5, 10, "S"), (11, 10, "S"), (7, 9, "N"), (9, 9, "N")],
               facade_ground="arcade", facade="twin", facade_top="lancet",
               facade_end="pilastered", facade_at=CLOCK, portal=True)
    p.decor(DECOR, density=0.65, yards="p")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the trough
        for q, s in list(b.blocks.items()):
            if s.startswith("minecraft:water"):
                b.blocks[q] = "minecraft:blue_ice"
    return b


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
