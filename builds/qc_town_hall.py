"""qc_town_hall.py — Quarterton's town hall and civic square, from qckit templates (Shorts
batch 6: round-5 vote option A next to qc_clock_tower, "a town hall"; pre-chosen, no audience
answers known).

Built at the batch 2-3 scale (user, 2026-11-22): not a lone hall but a civic quarter.  The
signature move is the belfry: a ten-storey clock tower rising out of the middle of the town
hall's front range, clock faces on all four sides at the top.

    ###############
    #HH~~~~~HH#AAA#     H  the town hall: a U of three-storey wings round the mayor's
    #HH~~~~~HH#AAA#        garden, a four-storey front range with five-storey corner
    #HH~~~~~HH#####        pavilions, and the belfry (6 / 10 storeys) in its middle
    #HHHHHHHHH#LLL#     ~  the mayor's garden, open to the north street
    #HHHHHHHHH#LLL#     A  the archive (two storeys, garden roof)
    #HHHHHHHHH#####     L  the law courts (three storeys, pilastered)
    #ppppppppp#MMM#     p  the civic square (paved, fountains)
    #ppppppppp#MMM#     M  the guild houses (townhouses, three storeys)
    ###############     #  streets

Every block was chosen for this quarter (qckit has no defaults):

  town hall    red brick walls with pale calcite dressings (Victorian civic), stone-brick
               frames and chiseled quoins, slate (deepslate tile) roofs, lantern finials
  archive      the same brick with a moss roof garden behind andesite parapets
  law courts   smooth stone with polished-andesite pilasters and a slate hip
  guild houses brick ground floors, spruce oriels and balconies, slate hips
  streets      stone bricks with a polished-andesite axis, lantern joints
  square       smooth stone and polished andesite, a fountain on each node

    python3 builds/qc_town_hall.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_town_hall.py   # render-only twin -> vision/out/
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

NAME = "qc_town_hall"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"H": "Town hall", "A": "Archive", "L": "Law courts", "M": "Guild houses",
         "~": "Mayor's garden", "p": "Civic square", "#": "Street"}
BUILD_ORDER = ["H", "L", "A", "M"]

LAYOUT = """
    ###############
    #HH~~~~~HH#AAA#
    #HH~~~~~HH#AAA#
    #HH~~~~~HH#####
    #HHHHHHHHH#LLL#
    #HHHHHHHHH#LLL#
    #HHHHHHHHH#####
    #ppppppppp#MMM#
    #ppppppppp#MMM#
    ###############
"""
HEIGHTS = """
    ...............
    .33.....33.222.
    .33.....33.222.
    .33.....33.....
    .554444455.333.
    .554444455.333.
    .5544A4455.....
    ...........333.
    ...........333.
    ...............
"""
STOREYS = {}
for cz, row in enumerate(HEIGHTS.strip("\n").splitlines()):
    for cx, ch in enumerate(row.strip()):
        if ch != ".":
            STOREYS[(cx, cz)] = int(ch, 16)
STOREYS[(4, 6)] = STOREYS[(6, 6)] = 6          # the belfry's shoulders

# the belfry: clock faces (oculus) on all four sides of its top storey, twin lights below
FACES = {}
for side in "NESW":
    FACES[(5, 6, 10, side)] = "oculus"
    FACES[(5, 6, 9, side)] = "twin"
FACES[(5, 6, 4, "S")] = "balcony"               # the mayor's balcony over the square

STREET = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:stone_bricks",
           3: "minecraft:andesite", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")
SQUARE = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:smooth_stone",
           3: "minecraft:smooth_stone", 4: "minecraft:polished_andesite"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")
GARDEN = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:grass_block",
           3: "minecraft:gravel", 4: "minecraft:grass_block"},
    joint={1: "minecraft:glowstone"}, over={2: "minecraft:oak_leaves"}, post=None,
    medallion="minecraft:gravel", centre="minecraft:water")

HALL = dict(
    frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:chiseled_stone_bricks",
    floor="minecraft:spruce_planks", wall="minecraft:bricks",
    glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:smooth_stone_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:stone_brick_wall", flight="minecraft:spruce_stairs",
    plinth=None, bed="minecraft:moss_block", plant="minecraft:azalea",
    finial="minecraft:lantern",
    accent="minecraft:calcite", trim="minecraft:stone_brick_stairs",
    rail="minecraft:stone_brick_wall", balcony="minecraft:smooth_stone_slab",
    shutter=None, crown="minecraft:chiseled_stone_bricks")
ARCHIVE = dict(HALL, parapet="minecraft:andesite_wall", accent="minecraft:polished_andesite")
COURTS = dict(HALL, wall="minecraft:smooth_stone", accent="minecraft:polished_andesite",
              quoin="minecraft:polished_andesite", crown="minecraft:polished_andesite",
              row="minecraft:smooth_stone_slab", trim="minecraft:andesite_stairs",
              coping="minecraft:andesite_stairs", sill="minecraft:andesite_slab")
GUILD = dict(HALL, wall_upper="minecraft:stripped_spruce_wood", frame="minecraft:spruce_log",
             beam="minecraft:spruce_log", accent="minecraft:dark_oak_log",
             trim="minecraft:spruce_stairs", rail="minecraft:spruce_fence",
             balcony="minecraft:spruce_slab", shutter="minecraft:spruce_trapdoor")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_azure_bluet"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:red_tulip", "minecraft:poppy", "minecraft:azure_bluet",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:bookshelf"],
    logs="minecraft:spruce_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:stone_brick_wall")

COLUMNS = {
    "H": soften(cap="minecraft:stone_brick_stairs", base="minecraft:stone_bricks"),
    "A": soften(cap="minecraft:stone_brick_stairs", base="minecraft:stone_bricks"),
    "L": soften(cap="minecraft:andesite_stairs", base="minecraft:polished_andesite"),
}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("p", blocks=SQUARE)
    p.road("~", blocks=GARDEN)
    p.building("H", "hall", blocks=HALL, storeys=STOREYS, roof="hip", piers="thick",
               doors=[(5, 6, "S"), (2, 6, "S"), (8, 6, "S"), (5, 4, "N")], door_width=3,
               partition="rooms",
               facade_ground="arcade", facade=["arched", "pilastered", "arched"],
               facade_top="oculus", facade_end="twin", facade_at=FACES, portal=True,
               finish=COLUMNS["H"])
    p.building("A", "academy", blocks=ARCHIVE, storeys=STOREYS, piers="thick",
               facade="framed", facade_top="arched", finish=COLUMNS["A"])
    p.building("L", "manor", blocks=COURTS, storeys=STOREYS, piers="thick", roof="hip",
               facade_ground="pilastered", facade="pilastered", portal=True,
               finish=COLUMNS["L"])
    p.building("M", "townhouse", blocks=GUILD, storeys=STOREYS, roof="hip")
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
