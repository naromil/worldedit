"""qc_tram_depot.py — a tram depot with its yard, from qckit templates (Shorts batch 5
candidate: round-4 vote option B next to qc_rail_terminus, ghost 11 x 6 cells x 3 storeys).

The layout is the design: four tram tracks run in from the east edge of the map, across a
short yard and through four 3-wide arched doors into a long open running shed, where they end
at buffer stops against the depot office. The shed is one tall storey under a gable roof along
the tracks; the office closes its west end three storeys tall, with the street door onto the
west street.

    ################
    #OOODDDDDDDD===#     O  the depot office (3 storeys)
    #OOODDDDDDDD===#     D  the running shed: one tall storey, open inside, thick piers,
    #OOODDDDDDDD===#        a gable along the tracks
    #OOODDDDDDDD===#     =  the yard: one track down the middle of each of the four cell rows
    ################     #  streets

The rails are laid after the template (`tracks()`, as in qc_rail_terminus): one line of rail
per track row at local z 4, from a buffer stop one block inside the shed's west wall, through
the east doors and the yard, across the edge street to the map's edge. Rails are road blocks.

Every block was chosen for this depot (qckit has no defaults):

  depot    buff mud-brick walls with red-brick dressings (polychrome, an Edwardian depot),
           polished-deepslate frames and piers (iron), stone-brick cornices and sills,
           framed-glass arcades, a polished-blackstone-brick roof (slate), glowstone lights
  office   the same, spruce floors and doors
  yard     andesite ballast with a tuff bed under each rail
  streets  stone bricks with a polished-andesite edge course, glowstone joints

    python3 builds/qc_tram_depot.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_tram_depot.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qckit.blocks import connect                                # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_tram_depot"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"O": "Depot office", "D": "Tram shed", "=": "Tram yard", "#": "Street"}
BUILD_ORDER = ["D", "O"]

LAYOUT = """
    ################
    #OOODDDDDDDD===#
    #OOODDDDDDDD===#
    #OOODDDDDDDD===#
    #OOODDDDDDDD===#
    ################
"""

TRACK_ROWS = range(1, 5)            # cell rows of the shed and the yard
SHED_X0, SHED_X1 = 4, 12            # the shed's cell columns, x0 <= cx < x1
RAIL = "minecraft:rail[shape=east_west]"
BUFFER = "minecraft:polished_deepslate_wall"

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")

YARD = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:andesite",
           3: "minecraft:andesite", 4: "minecraft:tuff"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:andesite", centre="minecraft:tuff")

DEPOT = dict(
    frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
    quoin="minecraft:polished_deepslate",
    floor="minecraft:polished_andesite", wall="minecraft:mud_bricks",
    glass="create:framed_glass",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:polished_blackstone_brick_stairs",
    roof_slab="minecraft:polished_blackstone_brick_slab",
    roof_full="minecraft:polished_blackstone_bricks", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:glowstone",
    hang="minecraft:lantern", door=None, parapet="minecraft:stone_brick_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:bricks", trim="minecraft:brick_stairs",
    rail="minecraft:stone_brick_wall", balcony="minecraft:stone_brick_slab", shutter=None)

SHED = dict(DEPOT, gable="minecraft:mud_bricks")
OFFICE = dict(DEPOT, floor="minecraft:spruce_planks", door="minecraft:spruce_door")

COLUMNS = {
    "D": soften(cap="minecraft:polished_deepslate_stairs", base="minecraft:polished_andesite"),
    "O": soften(cap="minecraft:stone_brick_stairs", base="minecraft:polished_andesite"),
}

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_azalea_bush"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:poppy", "minecraft:red_tulip", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:barrel", "minecraft:chest", "minecraft:spruce_planks"],
    logs="minecraft:spruce_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:dark_oak_fence", lamp="minecraft:lantern",
    awning=["minecraft:green_wool", "minecraft:white_wool"],
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:stone_brick_wall")


def tracks(p: Plan) -> dict:
    """Lay one rail per track row from a buffer stop inside the shed to the map's east edge.
    Whatever stands in the line at y 1 on the road (a street prop) gives way; a building's
    block never does — the shed doors are 3 wide round local z 4.  -> counts."""
    xmax = max(c[0] for c in p.grid) * 8 + 8
    n = {"rail": 0, "buffer": 0, "blocked": 0, "props cleared": 0}
    # a working yard carries no street props: clear the decor off the yard's cells and off
    # the street cells the tracks cross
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
        p.owner[(x0, 1, z)] = "D"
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
            p.owner[q] = "D" if x <= SHED_X1 * 8 else "road"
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
    p.road("=", blocks=YARD)
    p.building("D", "hall", blocks=SHED, storeys=1, piers="thick", portal=True,
               doors=[(SHED_X1 - 1, cz, "E") for cz in TRACK_ROWS] + [(7, 1, "N"), (8, 4, "S")],
               door_width=3, facade="arcade", facade_ground="arcade", roof="gable",
               roof_axis="x", roof_rise=10, lights="centre", finish=COLUMNS["D"])
    p.building("O", "office", blocks=OFFICE, storeys=3, piers="thick", portal=True,
               doors=[(1, 2, "W"), (2, 1, "N")], facade_ground="framed",
               facade="arched", facade_top="twin", facade_end="pilastered", roof="hip",
               finish=COLUMNS["O"])
    p.decor(DECOR, density=0.55, variety="order")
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
