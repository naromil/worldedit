"""qc_watermill.py — a watermill on its mill race, from qckit templates (Shorts batch 5
candidate: round-4 vote option A next to qc_windmill_farm, ghost 7 x 6 cells x 4 storeys).

The layout is the design: a long four-storey mill stands with its south face on the mill
race, where two undershot waterwheels turn against the wall; the miller's timber-framed house
faces it across the lane, beside a kitchen garden, and a cart yard closes the mill's east end.

    ###########
    #ggg#HHHHH#     H  the miller's house (2 storeys, timber framed, gable)
    #ggg#HHHHH#     g  kitchen garden
    ###########
    #MMMMMMMyy#     M  the mill: 4 storeys, gable along the race, cart doors
    #MMMMMMMyy#     y  the cart yard
    #MMMMMMMyy#
    #~~~~~~~~~#     ~  the mill race: 2 blocks of water, a stone bed and stone sides,
    #~~~~~~~~~#        towpath on both banks; two waterwheels on the mill's face
    ###########     #  lanes

The race and the wheels are laid after the template (`race()`, as qc_canal_harbour's canal
but two deep): water at design y 0 and -1, 3 blocks in from the race cells' outer planes,
a stone bed under it, and stone sides at y -1 round it.  A wheel is a 9-block rim on spokes
with eight paddles, two blocks thick, set 4 blocks out from the mill's wall on an axle that
runs into the wall; its paddles dip into the water.  The wheels are the mill's blocks.

Every block was chosen for this mill (qckit has no defaults):

  mill     cobblestone with moss and cracks near the water, stripped-oak frames and
           dressings, oak beams, a spruce-shingle roof, glass panes behind spruce shutters,
           shroomlight lamps
  house    white-terracotta plaster in dark-oak timber framing, a dark-oak roof
  wheels   spruce planks rim, stripped-spruce-log spokes and hub, spruce-slab paddles,
           a spruce-log axle
  race     stone-brick towpath with a polished-andesite edge, water, a gravel bed
  lanes    cobblestone with a polished-andesite edge course, shroomlight joints

    python3 builds/qc_watermill.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_watermill.py   # render-only twin -> vision/out/
                                                 # (water drawn as blue ice: vision has no
                                                 #  water faces; the .schem carries water)
"""
from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qckit.blocks import connect                                # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_watermill"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"M": "Watermill", "H": "Miller's house", "g": "Kitchen garden", "y": "Cart yard",
         "~": "Mill race", "#": "Lane"}
BUILD_ORDER = ["M", "H"]

LAYOUT = """
    ###########
    #ggg#HHHHH#
    #ggg#HHHHH#
    ###########
    #MMMMMMMyy#
    #MMMMMMMyy#
    #MMMMMMMyy#
    #~~~~~~~~~#
    #~~~~~~~~~#
    ###########
"""

WATER = "minecraft:water"
BED = "minecraft:gravel"
SIDE = "minecraft:stone_bricks"
EDGE = 3                       # water starts this far in from the race cells' outer planes
MILL_FACE_Z = 7 * 8            # the mill's south wall plane (cell row 6's far side)
WHEELS = (2, 5)                # the cell columns whose centres the wheels turn on
WHEEL_Z = (MILL_FACE_Z + 4, MILL_FACE_Z + 5)
WHEEL_Y = 4                    # hub height; rim radius 4, paddles at 5 dip to y -1
RIM = "minecraft:spruce_planks"
SPOKE = "minecraft:stripped_spruce_log[axis=z]"
PADDLE = "minecraft:spruce_slab[type=bottom,waterlogged=false]"   # full state; race() waterlogs
                               # the ones that dip into the water
AXLE = "minecraft:spruce_log[axis=z]"

LANE = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:cobblestone",
           3: "minecraft:cobblestone", 4: "minecraft:cobblestone"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:mossy_cobblestone", centre="minecraft:shroomlight")

TOWPATH = dict(                # the race cells are paved first; race() cuts the water
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:stone_bricks", centre="minecraft:stone_bricks")

GARDEN = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:shroomlight")

YARD = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:coarse_dirt",
           3: "minecraft:packed_mud", 4: "minecraft:coarse_dirt"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:packed_mud", centre="minecraft:shroomlight")

MILL = dict(
    frame="minecraft:stripped_oak_log", beam="minecraft:oak_log",
    quoin="minecraft:stripped_oak_log",
    floor="minecraft:spruce_planks", wall="minecraft:cobblestone",
    wall_mix={"minecraft:mossy_cobblestone": 0.12, "minecraft:cracked_stone_bricks": 0.03},
    glass="minecraft:glass_pane",
    row="minecraft:oak_stairs", coping="minecraft:oak_stairs",
    roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
    roof_full="minecraft:spruce_planks", sill="minecraft:oak_slab",
    capital="minecraft:oak_planks", light="minecraft:shroomlight",
    hang="minecraft:lantern", door="minecraft:spruce_door", parapet="minecraft:cobblestone_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:stripped_oak_log", trim="minecraft:oak_stairs",
    rail="minecraft:oak_fence", balcony="minecraft:oak_slab",
    shutter="minecraft:spruce_trapdoor")

HOUSE = dict(
    MILL, frame="minecraft:stripped_dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:stripped_dark_oak_log", wall="minecraft:white_terracotta", wall_mix=None,
    floor="minecraft:oak_planks", roof="minecraft:dark_oak_stairs",
    roof_slab="minecraft:dark_oak_slab", roof_full="minecraft:dark_oak_planks",
    row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
    accent="minecraft:stripped_dark_oak_log", trim="minecraft:dark_oak_stairs",
    door="minecraft:dark_oak_door", sill="minecraft:dark_oak_slab",
    capital="minecraft:dark_oak_planks", shutter="minecraft:dark_oak_trapdoor",
    rail="minecraft:dark_oak_fence", balcony="minecraft:dark_oak_slab")
if HOUSE["wall_mix"] is None:
    del HOUSE["wall_mix"]

COLUMNS = {
    "M": soften(cap="minecraft:oak_stairs", base="minecraft:mossy_cobblestone"),
    "H": soften(cap="minecraft:dark_oak_stairs", base="minecraft:cobblestone"),
}

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_oxeye_daisy"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:poppy", "minecraft:oxeye_daisy", "minecraft:cornflower",
            "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:barrel", "minecraft:hay_block",
           "minecraft:spruce_planks", "minecraft:composter"],
    logs="minecraft:oak_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    awning=["minecraft:brown_wool", "minecraft:white_wool"],
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:cobblestone_wall")


def wheel(cx: int) -> dict:
    """One waterwheel in the x-y plane, centred on cell column cx, 2 thick (WHEEL_Z).
    -> {(x, y, z): block}."""
    xc = cx * 8 + 4
    out = {}
    for dx in range(-5, 6):
        for dy in range(-5, 6):
            d = math.hypot(dx, dy)
            if 3.5 <= d < 4.5:
                s = RIM
            elif d < 3.5 and (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
                s = SPOKE
            else:
                continue
            for z in WHEEL_Z:
                out[(xc + dx, WHEEL_Y + dy, z)] = s
    # eight paddles, a pinwheel: four on the axes, four a step round from the diagonals so
    # each one stands on the rim by a face (a true diagonal touches it only by an edge)
    for dx, dy in ((5, 0), (0, 5), (-5, 0), (0, -5), (4, 3), (-3, 4), (-4, -3), (3, -4)):
        for z in WHEEL_Z:
            out[(xc + dx, WHEEL_Y + dy, z)] = PADDLE
    for z in range(MILL_FACE_Z + 1, WHEEL_Z[-1] + 2):    # the axle, into the wall, out past the hub
        if z not in WHEEL_Z:
            out[(xc, WHEEL_Y, z)] = AXLE
    return out


def race(p: Plan) -> dict:
    """Cut the mill race into the paved race cells, two blocks deep, and hang the wheels.
    Only road blocks are touched by the water; a wheel block gives way to nothing but a
    building block, which it leaves alone.  -> counts."""
    cells = [c for c, v in p.grid.items() if v == "~"]
    cx0, cx1 = min(c[0] for c in cells), max(c[0] for c in cells)
    cz0, cz1 = min(c[1] for c in cells), max(c[1] for c in cells)
    x0, x1 = 8 * cx0 + EDGE, 8 * (cx1 + 1) - EDGE
    z0, z1 = 8 * cz0 + EDGE, 8 * (cz1 + 1) - EDGE
    road = {q for q, o in p.owner.items() if o == "road"}
    n = {"water": 0, "side": 0, "wheel": 0, "kept": 0, "props cleared": 0}

    def lay(q, s, who="road"):
        p.blocks[q] = s
        p.owner[q] = who

    for x in range(x0 - 1, x1 + 2):
        for z in range(z0 - 1, z1 + 2):
            inside = x0 <= x <= x1 and z0 <= z <= z1
            if not inside:                             # the race's stone sides; under a
                who = "road" if (x, 0, z) in road else "M"   # thick column, its footing
                lay((x, -1, z), SIDE, who)
                lay((x, -2, z), SIDE, who)
                n["side"] += 1
                continue
            for y in range(1, 12):                     # street props give way to the water
                if (x, y, z) in road:
                    p.blocks.pop((x, y, z), None)
                    p.owner.pop((x, y, z), None)
                    n["props cleared"] += 1
            q = (x, 0, z)
            if q not in road:
                n["kept"] += 1                         # a thick column standing in the race
                continue
            lay(q, WATER)
            lay((x, -1, z), WATER)
            lay((x, -2, z), BED)
            n["water"] += 1
    for cx in WHEELS:
        for q, s in wheel(cx).items():
            if q in p.blocks and p.owner.get(q) != "road":
                continue
            if s == PADDLE and p.blocks.get(q) == WATER:   # a dry slab would cut a dry
                s = PADDLE.replace("waterlogged=false", "waterlogged=true")   # pocket in the race
            lay(q, s, "M")
            n["wheel"] += 1
    connect(p.blocks)
    p.rblocks = {q: p.blocks[q] for q, o in p.owner.items() if o == "road" and q in p.blocks}
    p.problems = []
    p.check()
    return n


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=LANE)
    p.road("~", blocks=TOWPATH)
    p.road("g", blocks=GARDEN)
    p.road("y", blocks=YARD)
    # the mill: a shuttered ground floor of cart doors, louvred lofts, paired lights on top
    p.building("M", "warehouse", row=False, blocks=MILL, storeys=4, piers="thick", portal=True,
               doors=[(4, 4, "N"), (7, 5, "E")], door_width=3,
               facade_ground="framed", facade=["louvred", "punched"], facade_top="twin",
               facade_end="pilastered", roof="gable", roof_axis="x", roof_rise=12,
               finish=COLUMNS["M"])
    # the miller's house: timber framing over a framed ground floor
    p.building("H", "house", blocks=HOUSE, storeys=2, piers="thick", portal=True,
               doors=[(7, 2, "S"), (5, 1, "W")], facade_ground="framed", facade="timber",
               roof="gable", roof_axis="x", finish=COLUMNS["H"])
    p.decor(DECOR, density=0.6, yards="gy", variety="order")
    p.build()
    p.race = race(p)
    return p


def build():
    """check_build.py / vision entry point: a schemgen.Build in world coordinates.
    Rendering (QC_RENDER=1) draws the water as blue ice: vision gives water no faces."""
    render = os.environ.get("QC_RENDER") == "1"
    p = plan()
    if render:
        p.blocks = {q: ("minecraft:blue_ice" if s == WATER else s) for q, s in p.blocks.items()}
    return p.schem_build(render=render)


def main():
    p = plan().report()
    print("  race:", p.race)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
