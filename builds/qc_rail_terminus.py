"""qc_rail_terminus.py — a railway terminus, from qckit templates (Shorts batch 4).

The layout is the design: five tracks run in from the east edge of the map, across the yard,
through five arched doors into one long train shed, and end at buffer stops against the
station building. The station building closes the west end with a clock tower over the
booking hall; a grand hotel stands along the north street, a goods shed on the south one, and
a signal box and a water tower watch the throat of the yard.

    ####################
    #PP#HHHHHHH##BB#~T##     H  the hotel (5 storeys)          B  signal box (2)
    #PP#HHHHHHH##BB#~~##     T  water tower (4)                P  station square
    #PP#################     C  the station building (3), its clock tower 7
    #PPCCCSSSSSSS======#     S  the train shed: one tall storey, open inside, iron piers
    #PPCCCSSSSSSS======#     =  the yard: five tracks, one down the axis of each cell row
    #PPCCCSSSSSSS======#     W  goods shed (2)                 ~  station gardens
    #PPCCCSSSSSSS======#     #  streets
    #PPCCCSSSSSSS======#
    #PP#################
    #PP#WWWWW#~~~~~~~~~#
    #PP#WWWWW#~~~~~~~~~#
    ####################

The rails are laid after the template (`tracks()`): one line of rail per track row at local
z 4, from a buffer stop one block inside the shed's west wall, through the shed's 3-wide east
doors and the yard, across the edge street to the map's edge. Rails are road blocks.

Every block was chosen for this quarter (qckit has no defaults):

  station, hotel  red brick with polished-diorite dressings and cornices, polished-blackstone
                  frames, oxidized-copper roofs (a Victorian station's green copper)
  train shed      polished-blackstone piers and beams (cast iron), brick walls under a
                  weathered-copper roof, framed-glass arcades
  goods shed      the shed's iron and brick, a louvred loft, a diapered blind wall
  signal box      dark-oak frames and white-terracotta panels, glass all round on top
  water tower     brick, an oxidized-copper top
  yard            andesite ballast, a tuff bed under each rail, sea-lantern joints
  streets         polished andesite and stone bricks; the square in smooth stone with trees

Facades (qckit facade pieces):
  station         an arcade onto the square, arched windows, twin lights under the cornice,
                  a clock face (oculus) in each face of the tower top
  hotel           framed ground floor round portals, oriels and balconies above, arched top
  train shed      a glazed arcade along both streets; the track doors are 3-wide portals
  goods shed      framed, louvred above, diaper on blind faces
  signal box      framed below, mullioned glass above

    python3 builds/qc_rail_terminus.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_rail_terminus.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qckit.blocks import base, connect                          # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_rail_terminus"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"C": "Station", "S": "Train shed", "H": "Hotel", "B": "Signal box",
         "T": "Water tower", "W": "Goods shed", "=": "Tracks", "#": "Street",
         "P": "Station square", "~": "Gardens"}
BUILD_ORDER = ["C", "S", "H", "W", "B", "T"]

LAYOUT = """
    ####################
    #PP#HHHHHHH##BB#~T##
    #PP#HHHHHHH##BB#~~##
    #PP#################
    #PPCCCSSSSSSS======#
    #PPCCCSSSSSSS======#
    #PPCCCSSSSSSS======#
    #PPCCCSSSSSSS======#
    #PPCCCSSSSSSS======#
    #PP#################
    #PP#WWWWW#~~~~~~~~~#
    #PP#WWWWW#~~~~~~~~~#
    ####################
"""

HEIGHTS = """
    ....................
    ....5555555..22..4..
    ....5555555..22.....
    ....................
    ...333..............
    ...333..............
    ...373..............
    ...333..............
    ...333..............
    ....................
    ....22222...........
    ....22222...........
    ....................
"""

TRACK_ROWS = range(4, 9)            # cell rows of the shed and the yard
SHED_X0, SHED_X1 = 6, 13            # the shed's cell columns, x0 <= cx < x1
RAIL = "minecraft:rail[shape=east_west]"
BUFFER = "minecraft:polished_blackstone_wall"

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:polished_andesite", centre="minecraft:sea_lantern")

SQUARE = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:smooth_stone",
           3: "minecraft:smooth_stone", 4: "minecraft:smooth_stone"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:sea_lantern")

YARD = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
           3: "minecraft:andesite", 4: "minecraft:tuff"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:andesite", centre="minecraft:tuff")

GARDENS = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:sea_lantern")

BRICK = dict(
    frame="minecraft:polished_blackstone", beam="minecraft:polished_blackstone",
    quoin="minecraft:polished_diorite",
    floor="minecraft:polished_andesite", wall="minecraft:bricks",
    glass="create:framed_glass",
    row="minecraft:polished_diorite_stairs", coping="minecraft:polished_diorite_stairs",
    roof="minecraft:waxed_oxidized_cut_copper_stairs",
    roof_slab="minecraft:waxed_oxidized_cut_copper_slab",
    roof_full="minecraft:waxed_oxidized_cut_copper", sill="minecraft:polished_diorite_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:dark_oak_door",
    parapet="minecraft:diorite_wall", flight="minecraft:dark_oak_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:polished_diorite", trim="minecraft:polished_diorite_stairs",
    rail="minecraft:diorite_wall", balcony="minecraft:polished_diorite_slab",
    shutter=None)

HOTEL = dict(BRICK, floor="minecraft:dark_oak_planks")

SHED = dict(BRICK, quoin="minecraft:polished_blackstone",
            capital="minecraft:polished_blackstone_bricks",
            roof="minecraft:waxed_weathered_cut_copper_stairs",
            roof_slab="minecraft:waxed_weathered_cut_copper_slab",
            roof_full="minecraft:waxed_weathered_cut_copper", door=None,
            accent="minecraft:polished_blackstone", trim="minecraft:polished_blackstone_stairs")

GOODS = dict(SHED, floor="minecraft:spruce_planks", roof="minecraft:deepslate_tile_stairs",
             roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
             wall_mix={"minecraft:cracked_stone_bricks": 0.0, "minecraft:mud_bricks": 0.06})

SIGNAL = dict(BRICK, frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
              quoin="minecraft:dark_oak_log", wall_upper="minecraft:white_terracotta",
              floor="minecraft:spruce_planks", accent="minecraft:dark_oak_log",
              trim="minecraft:dark_oak_stairs", roof="minecraft:dark_oak_stairs",
              roof_slab="minecraft:dark_oak_slab", roof_full="minecraft:dark_oak_planks",
              door="minecraft:spruce_door")

COLUMNS = {
    "C": soften(cap="minecraft:polished_diorite_stairs", base="minecraft:polished_andesite"),
    "H": soften(cap="minecraft:polished_diorite_stairs", base="minecraft:polished_andesite"),
    "S": soften(cap="minecraft:polished_blackstone_stairs", base="minecraft:polished_blackstone"),
    "W": soften(cap="minecraft:polished_blackstone_stairs", base="minecraft:polished_andesite"),
}

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_azalea_bush",
         "minecraft:potted_white_tulip"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:poppy", "minecraft:red_tulip", "minecraft:oxeye_daisy",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:dark_oak_stairs",
    goods=["minecraft:barrel", "minecraft:barrel", "minecraft:hay_block",
           "minecraft:spruce_planks"],
    logs="minecraft:spruce_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    awning=["minecraft:red_wool", "minecraft:white_wool"],
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:stone_brick_wall")


def tracks(p: Plan) -> dict:
    """Lay one rail per track row from a buffer stop inside the shed to the map's east edge.
    Whatever stands in the line at y 1 on the road (a street prop) gives way; a building's
    block never does — the shed doors are 3 wide round local z 4.  -> counts."""
    xmax = max(c[0] for c in p.grid) * 8 + 8
    n = {"rail": 0, "buffer": 0, "blocked": 0, "props cleared": 0}
    # a working yard carries no street props: clear the decor off the yard's cells and off
    # the street cells the tracks cross (a fountain on a crossing would be cut by a rail)
    crossed = {(cx, cz) for cz in TRACK_ROWS for cx in range(SHED_X1, xmax // 8 + 1)}
    for q in [q for q in p.blocks if q[1] >= 1 and p.owner.get(q) == "road"]:
        if (q[0] // 8, q[2] // 8) in crossed or ((q[0] - 1) // 8, q[2] // 8) in crossed \
                or (q[0] // 8, (q[2] - 1) // 8) in crossed:
            del p.blocks[q]
            p.owner.pop(q, None)
            n["props cleared"] += 1
    for cz in TRACK_ROWS:
        z = cz * 8 + 4
        x0 = SHED_X0 * 8 + 1
        p.blocks[(x0, 1, z)] = BUFFER
        p.owner[(x0, 1, z)] = "S"
        n["buffer"] += 1
        for x in range(x0 + 1, xmax + 1):
            q = (x, 1, z)
            if (x, 0, z) not in p.blocks:
                continue
            if q in p.blocks and p.owner.get(q) != "road":
                n["blocked"] += 1
                continue
            p.blocks[q] = RAIL
            # the shed's east wall plane is the shed's, as every plane is its building's
            p.owner[q] = "S" if x <= SHED_X1 * 8 else "road"
            n["rail"] += 1
    connect(p.blocks)
    p.rblocks = {q: s for q, s in p.blocks.items() if p.owner.get(q) == "road"}
    p.problems = []
    p.check()
    return n


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("P", blocks=SQUARE)
    p.road("=", blocks=YARD)
    p.road("~", blocks=GARDENS)
    common = dict(storeys=HEIGHTS, piers="thick", portal=True)
    p.building("C", "library", blocks=BRICK, doors=[(3, 6, "W"), (3, 4, "W"), (3, 8, "W")],
               facade_ground="arcade", facade="arched", facade_top="twin",
               facade_at={(4, 6, 6, s): "oculus" for s in "NESW"},
               party={(4, 6, 2, "N"): "wall"},     # the tower stair climbs the north wall
               finish=COLUMNS["C"], **common)
    p.building("S", "hall", blocks=SHED, storeys=1, piers="thick", portal=True,
               doors=[(12, cz, "E") for cz in TRACK_ROWS] + [(9, 4, "N"), (9, 8, "S")],
               door_width=3, facade="arcade", facade_ground="arcade", roof_rise=10,
               lights="centre", finish=COLUMNS["S"])
    p.building("H", "townhouse", blocks=HOTEL, doors=[(7, 2, "S"), (7, 1, "N")],
               facade_top="arched", finish=COLUMNS["H"], **common)
    p.building("W", "workshop", blocks=GOODS, doors=[(6, 10, "N"), (8, 11, "E")],
               finish=COLUMNS["W"], **common)
    p.building("B", "cottage", blocks=SIGNAL, facade_ground="framed", facade="mullioned",
               storeys=HEIGHTS, piers="2x2", portal=True)
    p.building("T", "tower", blocks=BRICK, facade_ground="framed", facade="diaper",
               facade_top="oculus", **common)
    p.decor(DECOR, density=0.55, yards="P~", variety="order")
    p.build()
    p.tracks = tracks(p)
    return p


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates."""
    return plan().schem_build(render=os.environ.get("QC_RENDER") == "1")


def main():
    p = plan().report()
    print("  tracks:", p.tracks)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
