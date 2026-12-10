"""qc_glass_arcade.py — Quarterton's glass arcade, from qckit templates (Shorts batch 8:
round-7 vote option A next to qc_opera_house, "a glass arcade"; pre-chosen, no audience
answers known).

Built at the batch 2-3 scale (user, 2026-11-22): a shopping quarter round one galleria, not
one passage.  The signature move is the cross: two glass-roofed streets cross inside one
7 x 7 block, four storeys high with no post in them (qckit's `hollow`, T61), shops opening
onto them on every floor behind iron railings, a tall entrance pavilion at each of the four
mouths, and over the crossing a two-storey lantern whose floors are open (`floorless`), so
from the crossing you look straight up through six storeys to its glass.

    #################
    #SSSS#GGGGGGG#TT#     G  the galleria: 7 x 7, four storeys; a cross of hollow streets,
    #SSSS#GGGGGGG#TT#        entrance pavilions of five at the four mouths, the lantern
    #SSSS#GGGGGGG####        over the crossing (six)
    ######GGGGGGG#QQ#     S  the department store (five storeys)
    #pppp#GGGGGGG#QQ#     T  the clock tower (nine storeys)
    #pppp#GGGGGGG#QQ#     Q  the café row (three storeys, a roof garden)
    #pppp#GGGGGGG#QQ#     p  the arcade piazza
    #################     #  streets

Every block was chosen for this quarter (qckit has no defaults; the opera house next door is
the grand stone one, so the arcade is lighter: cream stone, dark iron and glass):

  galleria   smooth sandstone walls, polished blackstone framework (cast iron) so the piers
             read against the cream, chiseled-sandstone capitals, cut red sandstone
             dressings, iron-bar railings round the streets, a framed-glass roof deck (the
             streets' ceiling), polished diorite floors
  store      smooth quartz with verdigris (waxed weathered copper) frames and mullions,
             shop arcades on the ground storey, a roof garden
  tower      sandstone with blackstone dressings, a clock oculus, a weathered copper hip
  café row   cut red sandstone and smooth sandstone, arcaded, balconies, a roof garden
  streets    smooth sandstone and polished diorite, lanterns on the joints
  piazza     polished diorite and calcite with a fountain

    python3 builds/qc_glass_arcade.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_glass_arcade.py   # render-only twin -> vision/out/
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

NAME = "qc_glass_arcade"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"G": "Galleria", "S": "Department store", "T": "Clock tower", "Q": "Café row",
         "p": "Arcade piazza", "#": "Street"}
BUILD_ORDER = ["G", "S", "T", "Q"]

LAYOUT = """
    #################
    #SSSS#GGGGGGG#TT#
    #SSSS#GGGGGGG#TT#
    #SSSS#GGGGGGG####
    ######GGGGGGG#QQ#
    #pppp#GGGGGGG#QQ#
    #pppp#GGGGGGG#QQ#
    #pppp#GGGGGGG#QQ#
    #################
"""
HEIGHTS = """
    .................
    .5555.4445444.99.
    .5555.4444444.99.
    .5555.4444444....
    ......5446445.33.
    ......4444444.33.
    ......4444444.33.
    ......4445444.33.
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the two glass streets: no unit at all for four storeys, open to the glass deck
STREETS = [(cx, 4) for cx in range(7, 12)] + [(9, cz) for cz in (2, 3, 5, 6)]
HOLLOW = {c: (0, 4) for c in STREETS}
# the lantern over the crossing: two storeys with no floors, open onto the streets below
LANTERN = {(9, 4): (4, 6)}
CLOCK = {(14 + dx, 1 + dz, s, side): "oculus" for dx in (0, 1) for dz in (0, 1)
         for s in (8,) for side in "NESW"}

STREET = dict(
    floor={1: "minecraft:smooth_sandstone", 2: "minecraft:polished_diorite",
           3: "minecraft:smooth_sandstone", 4: "minecraft:polished_diorite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_sandstone", centre="minecraft:lantern")
PIAZZA = dict(STREET, floor={1: "minecraft:smooth_sandstone", 2: "minecraft:polished_diorite",
                             3: "minecraft:calcite", 4: "minecraft:polished_diorite"},
              medallion="minecraft:calcite", centre="minecraft:water")

GLASS = "create:framed_glass"
GALLERIA = dict(
    frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
    quoin="minecraft:polished_blackstone",
    floor="minecraft:polished_diorite", deck=GLASS, wall="minecraft:smooth_sandstone",
    glass=GLASS,
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:polished_blackstone_stairs", roof_slab="minecraft:polished_blackstone_slab",
    roof_full="minecraft:polished_blackstone", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:polished_blackstone_wall", flight="minecraft:smooth_sandstone_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:chiseled_sandstone",
    accent="minecraft:cut_red_sandstone", trim="minecraft:smooth_sandstone_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:smooth_sandstone_slab", shutter=None)
STORE = dict(GALLERIA, wall="minecraft:smooth_quartz", frame="minecraft:waxed_weathered_copper",
             beam="minecraft:waxed_weathered_copper", quoin="minecraft:waxed_weathered_copper",
             accent="minecraft:waxed_weathered_cut_copper", deck="minecraft:smooth_stone",
             row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
             trim="minecraft:smooth_quartz_stairs", sill="minecraft:smooth_quartz_slab",
             capital="minecraft:chiseled_quartz_block", floor="minecraft:oak_planks",
             parapet="minecraft:iron_bars", bed="minecraft:moss_block",
             plant="minecraft:azalea")
TOWER = dict(GALLERIA, wall="minecraft:sandstone", accent="minecraft:polished_blackstone",
             roof="minecraft:waxed_weathered_cut_copper_stairs",
             roof_slab="minecraft:waxed_weathered_cut_copper_slab",
             roof_full="minecraft:waxed_weathered_cut_copper", deck="minecraft:smooth_stone",
             floor="minecraft:spruce_planks")
CAFE = dict(GALLERIA, wall="minecraft:cut_red_sandstone",
            wall_upper="minecraft:smooth_sandstone", accent="minecraft:red_sandstone",
            deck="minecraft:smooth_stone", floor="minecraft:spruce_planks",
            balcony="minecraft:red_sandstone_slab", rail="minecraft:dark_oak_fence",
            plant="minecraft:flowering_azalea")

DECOR = dict(
    pot=["minecraft:potted_azalea_bush", "minecraft:potted_fern", "minecraft:potted_red_tulip"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:red_tulip", "minecraft:white_tulip", "minecraft:grass"],
    seat="minecraft:dark_oak_stairs",
    goods=["minecraft:barrel", "minecraft:chest"],
    awning=["minecraft:red_wool", "minecraft:white_wool", "minecraft:green_wool"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves",
    basin="minecraft:sandstone_wall")

COLUMNS = {"T": soften(cap="minecraft:sandstone_stairs", base="minecraft:polished_blackstone")}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("p", blocks=PIAZZA)
    p.building("G", "shop", blocks=GALLERIA, storeys=STOREYS, roof="flat", piers="2x2",
               hollow=HOLLOW, hollow_top="roof", floorless=LANTERN,
               doors=[(6, 4, "W"), (12, 4, "E"), (9, 1, "N"), (9, 7, "S")], door_width=3,
               facade_ground="arcade", facade=["arched", "pilastered"],
               facade_top="oculus", facade_end="twin", portal=True)
    p.building("S", "office", blocks=STORE, storeys=STOREYS, roof="garden",
               doors=[(2, 3, "S"), (4, 2, "E")], door_width=3,
               facade_ground="arcade", facade="mullioned", facade_top="arched",
               facade_end="bay", portal=True)
    p.building("T", "tower", blocks=TOWER, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(14, 2, "S")], facade_ground="arched", facade="twin",
               facade_top="lancet", facade_at=CLOCK, finish=COLUMNS["T"])
    p.building("Q", "villa", blocks=CAFE, storeys=STOREYS, doors=[(14, 5, "W"), (15, 7, "S")],
               facade_ground="arcade", facade=["balcony", "arched"], facade_end="bay")
    p.decor(DECOR, density=0.7, yards="p")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the fountain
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
