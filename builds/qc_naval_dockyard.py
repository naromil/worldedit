"""qc_naval_dockyard.py — Quarterton's naval dockyard, from qckit templates (Shorts batch 7:
round-6 vote option A next to qc_sea_fort, "a naval dockyard"; pre-chosen, no audience answers
known).

Built at the batch 2-3 scale (user, 2026-11-22): a whole royal dockyard on the basin, not
one dock.  The signature move is the three covered slips: three tall gabled ship sheds side by
side, each open down its middle from the slipway to the ridge (qckit's `floorless` units, T61:
the framework stays and shows, galleries run along both sides), their arcaded mouths facing
the quay and the fitting-out basin.  A ropewalk a whole street long closes the yard behind
them, a five-storey storehouse stands at the end and a clock tower watches the basin.

    ################
    #RRRRRRRRRRRRRR#     R  the ropewalk: 14 cells long, two storeys
    ################     A B C  three covered slips: 3 x 5 cells, three storeys, the middle
    #AAA#BBB#CCC#HH#        bay floorless from the slipway to the roof
    #AAA#BBB#CCC#HH#     H  the storehouse (five storeys)
    #AAA#BBB#CCC#HH#     T  the clock tower (nine storeys)
    #AAA#BBB#CCC#HH#     q  the quay
    #AAA#BBB#CCC#HH#     ~  the fitting-out basin
    #qqqqqqqqqqqq#T#     #  dock roads
    #~~~~~~~~~~~~###
    #~~~~~~~~~~~~###
    ################

Every block was chosen for this dockyard (qckit has no defaults):

  slips      stripped-spruce weatherboarding over a stone-brick ground storey, dark-oak
             framework, a slate (deepslate tile) gable, spruce galleries and rails
  ropewalk   red brick with stone-brick dressings, a slate gable
  storehouse red brick, stone-brick frames and quoins, louvred upper floors, a slate hip
  tower      stone bricks with polished-andesite dressings, a clock oculus, a copper cap
  quay       stone bricks and polished andesite, sea lanterns on the joints
  basin      water with a stone-brick rim

    python3 builds/qc_naval_dockyard.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_naval_dockyard.py   # render-only twin -> vision/out/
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

NAME = "qc_naval_dockyard"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"A": "Slip shed one", "B": "Slip shed two", "C": "Slip shed three",
         "R": "Ropewalk", "H": "Storehouse", "T": "Clock tower", "q": "Quay",
         "~": "Basin", "#": "Dock road"}
BUILD_ORDER = ["A", "B", "C", "H", "R", "T"]

LAYOUT = """
    ################
    #RRRRRRRRRRRRRR#
    ################
    #AAA#BBB#CCC#HH#
    #AAA#BBB#CCC#HH#
    #AAA#BBB#CCC#HH#
    #AAA#BBB#CCC#HH#
    #AAA#BBB#CCC#HH#
    #qqqqqqqqqqqq#T#
    #~~~~~~~~~~~~###
    #~~~~~~~~~~~~###
    ################
"""
HEIGHTS = """
    ................
    .22222222222222.
    ................
    .333.333.333.55.
    .333.333.333.55.
    .333.333.333.55.
    .333.333.333.55.
    .333.333.333.55.
    ..............9.
    ................
    ................
    ................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)


def slip(cx):
    """The middle bay of a slip shed: no floor above the slipway, one room to the roof."""
    return {(cx, cz): (1, 3) for cz in range(3, 8)}


FACES = {(14, 8, s, side): "oculus" for s in (7, 8) for side in "NESW"}

ROAD = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:polished_andesite",
           3: "minecraft:stone_bricks", 4: "minecraft:andesite"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:sea_lantern")
QUAY = dict(ROAD, floor={1: "minecraft:stone_bricks", 2: "minecraft:polished_andesite",
                         3: "minecraft:spruce_planks", 4: "minecraft:spruce_planks"},
            medallion="minecraft:polished_andesite", centre="minecraft:sea_lantern")
BASIN = dict(ROAD, floor={1: "minecraft:stone_bricks", 2: "minecraft:water",
                          3: "minecraft:water", 4: "minecraft:water"},
             joint={1: "minecraft:stone_bricks"},
             medallion="minecraft:water", centre="minecraft:water")

SHED = dict(
    frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:dark_oak_log",
    floor="minecraft:spruce_planks", wall="minecraft:stone_bricks",
    wall_upper="minecraft:stripped_spruce_wood",
    glass="create:framed_glass",
    row="minecraft:spruce_stairs", coping="minecraft:spruce_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:spruce_slab",
    capital="minecraft:stripped_dark_oak_wood", light="minecraft:lantern",
    hang="minecraft:lantern", door=None,
    parapet="minecraft:stone_brick_wall", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    accent="minecraft:dark_oak_planks", trim="minecraft:spruce_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:spruce_slab",
    shutter=None, gable="minecraft:stripped_spruce_wood")
BRICK = dict(SHED, wall="minecraft:bricks", wall_upper="minecraft:bricks",
             frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
             quoin="minecraft:stone_bricks", accent="minecraft:polished_andesite",
             row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
             trim="minecraft:stone_brick_stairs", sill="minecraft:stone_brick_slab",
             capital="minecraft:chiseled_stone_bricks", door="minecraft:spruce_door",
             gable="minecraft:bricks", light="minecraft:lantern",
             shutter="minecraft:spruce_trapdoor")
TOWER = dict(BRICK, wall="minecraft:stone_bricks", wall_upper="minecraft:stone_bricks",
             quoin="minecraft:polished_andesite", frame="minecraft:polished_andesite",
             beam="minecraft:polished_andesite", accent="minecraft:polished_andesite",
             roof="minecraft:weathered_cut_copper_stairs",
             roof_slab="minecraft:weathered_cut_copper_slab",
             roof_full="minecraft:weathered_cut_copper", finial="minecraft:lantern",
             crown="minecraft:chiseled_stone_bricks", shutter=None)

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_dead_bush"],
    planter="minecraft:coarse_dirt", flower=["minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:chest", "minecraft:hay_block"],
    logs="minecraft:stripped_spruce_log",
    post="minecraft:spruce_fence", lamp="minecraft:lantern")

COLUMNS = {"T": soften(cap="minecraft:stone_brick_stairs", base="minecraft:polished_andesite")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=ROAD)
    p.road("q", blocks=QUAY)
    p.road("~", blocks=BASIN)
    for ch, cx in (("A", 2), ("B", 6), ("C", 10)):
        p.building(ch, "workshop", blocks=SHED, storeys=STOREYS, roof="gable", roof_axis="z",
                   roof_rise=12, floorless=slip(cx), doors=[(cx, 7, "S"), (cx, 3, "N")],
                   door_width=3, facade_ground="arcade", facade="louvred",
                   facade_end="arched", portal=True)
    p.building("R", "workshop", blocks=BRICK, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=6, doors=[(7, 1, "S"), (1, 1, "N")], door_width=1,
               facade_ground="framed", facade="louvred", facade_end="oculus")
    p.building("H", "warehouse", row=False, blocks=BRICK, storeys=STOREYS, roof="hip", piers="dense",
               doors=[(13, 7, "S")], door_width=3, facade_ground="arcade",
               facade=["framed", "louvred"], facade_top="oculus", portal=True)
    p.building("T", "tower", blocks=TOWER, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(14, 8, "E")], facade_ground="arched", facade="twin", facade_at=FACES,
               finish=COLUMNS["T"])
    p.decor(DECOR, density=0.6, variety="order")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the basin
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
