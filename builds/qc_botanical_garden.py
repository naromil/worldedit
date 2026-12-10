"""qc_botanical_garden.py — Quarterton's botanical garden, from qckit templates (Shorts batch 8:
round-7 vote option A next to qc_aquarium, "a botanical garden"; pre-chosen, no audience
answers known).  Not the batch 4 botanic garden (`qc_botanic_garden`, a white palm house on
an axis): this one is green ironwork round a mountain.

Built at the batch 2-3 scale (user, 2026-11-22): a garden with its houses, not one
glasshouse.  The signature move is the cloud forest: a 5 x 5 glasshouse five storeys high
whose inside is one room with no post in it (qckit's `hollow`, T61) wrapped round a mossy
stone mountain that stands in its middle and rises two storeys out through the glass roof.
The mountain is hollow too: one cave seven storeys tall (`floorless`), entered from the
forest floor.
A seed library, a nine-storey pagoda, a fern house, an alpine house and two lily lakes stand
round it in the lawns.

    #################
    #HHH#~CCCCC~#~~~#     C  the cloud forest: a 5 x 5 ring of glass five storeys high
    #HHH#~CCCCC~#~P~#        round a hollow, under a glass deck
    #HHH#~CCCCC~#~~~#     the mountain in its middle: the centre cell, seven storeys,
                             restyled in mossy stone after the template (`mountain()`)
    #####~CCCCC~#####     H  the seed library (three)   P  the pagoda (nine)
    #~~~~~CCCCC~~~~~#     A  alpine house  V  fern house (two, glass)
    #~~~~~~~#~~~~~~~#     w  lily lakes   ~  lawns   #  paths
    #www~~~~#~~~~www#
    #www~AAA#VVV~www#
    #################

Every block was chosen for this garden (qckit has no defaults; the aquarium next door is
prismarine and glass, so the garden is verdigris iron and moss):

  glasshouse framed glass walls and roof deck on waxed oxidized-copper (verdigris) frames,
             mullions and cornices, moss floors on every gallery, iron-bar rails
  mountain   mossy stone bricks weathered with moss and mossy cobblestone, moss dressings,
             a mossy stone-brick hip
  library    calcite with verdigris frames and polished-diorite dressings, arched reading
             rooms, a copper hip
  pagoda     white terracotta with red-terracotta frames, a verdigris hip
  houses     the glasshouse's iron and glass; a gable and a mansard
  lawns      stone-brick margins round every building, grass and moss beyond
  paths      stone bricks, gravel and dirt path; the lakes water in mossy stone

    python3 builds/qc_botanical_garden.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_botanical_garden.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402

NAME = "qc_botanical_garden"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"C": "Cloud forest", "H": "Seed library", "P": "Pagoda",
         "A": "Alpine house", "V": "Fern house", "w": "Lily lake", "~": "Lawn",
         "#": "Path"}
BUILD_ORDER = ["C", "H", "P", "A", "V"]

LAYOUT = """
    #################
    #HHH#~CCCCC~#~~~#
    #HHH#~CCCCC~#~P~#
    #HHH#~CCCCC~#~~~#
    #####~CCCCC~#####
    #~~~~~CCCCC~~~~~#
    #~~~~~~~#~~~~~~~#
    #www~~~~#~~~~www#
    #www~AAA#VVV~www#
    #################
"""
HEIGHTS = """
    .................
    .333..55555......
    .333..55555...9..
    .333..55755......
    ......55555......
    ......55555......
    .................
    .................
    .....222.222.....
    .................
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)

# the cloud forest: the eight cells round the mountain have no unit for five storeys
# the mountain is one cave seven storeys tall: its upper storeys have no floor, so the
# forest floor walks straight into it (a stair could not stand in a cell open on all sides)
PEAK = (8, 3)
FOREST = {(cx, cz): (0, 5) for cx in (7, 8, 9) for cz in (2, 3, 4) if (cx, cz) != PEAK}

PATH = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:gravel",
           3: "minecraft:dirt_path", 4: "minecraft:gravel"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:mossy_stone_bricks", centre="minecraft:lantern")
LAWN = dict(PATH, floor={1: "minecraft:stone_bricks", 2: "minecraft:grass_block",
                         3: "minecraft:grass_block", 4: "minecraft:moss_block"},
            joint={1: "minecraft:lantern"},
            medallion="minecraft:moss_block", centre="minecraft:grass_block")
LAKE = dict(PATH, floor={1: "minecraft:mossy_stone_bricks", 2: "minecraft:water",
                         3: "minecraft:water", 4: "minecraft:water"},
            joint={1: "minecraft:mossy_stone_bricks"},
            medallion="minecraft:water", centre="minecraft:water")

GLASS = "create:framed_glass"
IRON = "minecraft:waxed_oxidized_copper"
GLASSHOUSE = dict(
    frame=IRON, beam=IRON, quoin=IRON,
    floor="minecraft:moss_block", deck=GLASS, wall=GLASS, glass=GLASS,
    row="minecraft:waxed_oxidized_cut_copper_stairs",
    coping="minecraft:waxed_oxidized_cut_copper_stairs",
    roof="minecraft:waxed_oxidized_cut_copper_stairs",
    roof_slab="minecraft:waxed_oxidized_cut_copper_slab",
    roof_full="minecraft:waxed_oxidized_cut_copper",
    sill="minecraft:waxed_oxidized_cut_copper_slab",
    capital="minecraft:waxed_oxidized_cut_copper", light="minecraft:lantern",
    hang="minecraft:lantern", door="minecraft:birch_door",
    parapet="minecraft:iron_bars", flight="minecraft:waxed_oxidized_cut_copper_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:fern",
    finial="minecraft:lantern", crown="minecraft:waxed_oxidized_cut_copper",
    accent="minecraft:waxed_oxidized_cut_copper",
    trim="minecraft:waxed_oxidized_cut_copper_stairs",
    rail="minecraft:iron_bars", balcony="minecraft:waxed_oxidized_cut_copper_slab",
    shutter=None, gable=GLASS)
MOUNTAIN = dict(GLASSHOUSE, wall="minecraft:mossy_stone_bricks",
                wall_mix={"minecraft:moss_block": 0.25, "minecraft:mossy_cobblestone": 0.2},
                frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
                quoin="minecraft:stone_bricks", accent="minecraft:moss_block",
                floor="minecraft:moss_block", deck="minecraft:moss_block",
                row="minecraft:mossy_stone_brick_stairs",
                coping="minecraft:mossy_stone_brick_stairs",
                trim="minecraft:mossy_stone_brick_stairs",
                sill="minecraft:mossy_stone_brick_slab",
                capital="minecraft:mossy_stone_bricks",
                roof="minecraft:mossy_stone_brick_stairs",
                roof_slab="minecraft:mossy_stone_brick_slab",
                roof_full="minecraft:moss_block", parapet="minecraft:mossy_stone_brick_wall",
                flight="minecraft:mossy_stone_brick_stairs", door="minecraft:spruce_door",
                rail="minecraft:spruce_fence", balcony="minecraft:mossy_stone_brick_slab",
                plant="minecraft:azalea", crown="minecraft:mossy_stone_bricks",
                gable="minecraft:mossy_stone_bricks")
LIBRARY = dict(GLASSHOUSE, wall="minecraft:calcite", accent="minecraft:polished_diorite",
               floor="minecraft:spruce_planks", deck="minecraft:smooth_stone",
               door="minecraft:spruce_door", gable="minecraft:calcite",
               parapet="minecraft:polished_diorite_wall")
PAGODA = dict(GLASSHOUSE, wall="minecraft:white_terracotta",
              frame="minecraft:red_terracotta", beam="minecraft:red_terracotta",
              quoin="minecraft:red_terracotta", accent="minecraft:red_terracotta",
              floor="minecraft:spruce_planks", deck="minecraft:smooth_stone",
              door="minecraft:spruce_door", rail="minecraft:spruce_fence",
              crown="minecraft:red_terracotta", gable="minecraft:white_terracotta",
              parapet="minecraft:red_terracotta")

def mountain(b):
    """The cloud forest's centre cell is the mountain: every block the template put on and
    round it (its walls, frames, cornices, its own top) swapped to MOUNTAIN's choice for the
    same role.  A hollow needs the glasshouse's own units round it, so the mountain cannot be
    a building of its own."""
    swap = {}
    for role, block in GLASSHOUSE.items():
        if block and MOUNTAIN.get(role) and MOUNTAIN[role] != block:
            swap.setdefault(block, MOUNTAIN[role])
    swap[GLASS] = "minecraft:mossy_stone_bricks"             # wall, deck, gable
    swap["minecraft:lantern"] = "minecraft:lantern"
    x0, z0 = PEAK[0] * 8, PEAK[1] * 8
    for (x, y, z), st in list(b.b.items()):
        if y >= 1 and x0 - 1 <= x <= x0 + 9 and z0 - 1 <= z <= z0 + 9:
            bid, _, props = st.partition("[")
            if bid in swap:
                b.b[(x, y, z)] = swap[bid] + ("[" + props if props else "")


DECOR = dict(
    pot=["minecraft:potted_azalea_bush", "minecraft:potted_flowering_azalea_bush",
         "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:allium", "minecraft:blue_orchid", "minecraft:oxeye_daisy",
            "minecraft:lily_of_the_valley", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk="minecraft:birch_log", crown="minecraft:birch_leaves",
    basin="minecraft:mossy_stone_brick_wall")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0))   # floor y % 8 == 6
    p.map(LAYOUT)
    p.road("#", blocks=PATH)
    p.road("~", blocks=LAWN)
    p.road("w", blocks=LAKE)
    p.building("C", "hall", blocks=GLASSHOUSE, storeys=STOREYS, roof="flat", piers="2x2",
               hollow=FOREST, hollow_top="roof", floorless={PEAK: (1, 7)}, doors=[(8, 5, "S"), (8, 1, "N")],
               door_width=3, facade_ground="arcade", facade="mullioned",
               facade_top="arched", facade_end="oculus", portal=True,
               facade_at={(8, 3, s, side): "diaper" for s in range(7) for side in "NESW"},
               finish=mountain)
    p.building("H", "library", blocks=LIBRARY, storeys=STOREYS, roof="hip",
               doors=[(2, 3, "S"), (3, 2, "E")])
    p.building("P", "tower", blocks=PAGODA, storeys=STOREYS, roof="hip", piers="2x2",
               doors=[(14, 2, "S")], facade_ground="arched", facade=["twin", "balcony"],
               facade_top="lancet")
    p.building("A", "hall", blocks=GLASSHOUSE, storeys=STOREYS, roof="gable", roof_axis="x",
               roof_rise=8, doors=[(6, 8, "N")], door_width=3, facade_ground="arcade",
               facade="mullioned", facade_end="oculus")
    p.building("V", "hall", blocks=GLASSHOUSE, storeys=STOREYS, roof="mansard", roof_steep=3,
               doors=[(10, 8, "N")], door_width=3, facade_ground="arcade",
               facade="mullioned", facade_end="arched")
    p.decor(DECOR, density=0.75, yards="~")
    return p.build()


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    b = plan().schem_build(render=os.environ.get("QC_RENDER") == "1")
    if os.environ.get("QC_RENDER") == "1":       # water draws faceless: show the lakes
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
