"""qc_stone_bridge.py — a fortified stone bridge over a river, from qckit templates (Shorts
batch 5 candidate: round-4 vote option B next to qc_windmill_farm, ghost 12 x 3 cells x 3
storeys).

The layout is the design: a river six cells wide runs north-south through the lot.  A stone
bridge twelve cells long crosses it: a three-storey gatehouse block on each bank, and between
them a two-storey span that stands on five river piers with cutwaters, vaulted between the
piers, so the water runs under six arches.  The span's lower storey is an open arcade over
the water, its top is a battlemented deck at the gatehouses' height.

    ####~~~~~~####
    #ggg~~~~~~ggg#     B  the bridge: gatehouses on the banks (3 storeys), and its span
    #BBB~~~~~~BBB#        over the river cells (storeys 2-3) on piers
    #BBB~~~~~~BBB#     ~  the river: 2 blocks of water on a gravel bed, towpaths on both
    #BBB~~~~~~BBB#        banks
    #ggg~~~~~~ggg#     g  river meadows
    ####~~~~~~####     #  streets

The river and the piers are laid after the template (`river()`): water at design y 0 and -1
between the towpaths, a gravel bed under it and a stone kerb where it meets the map's ends;
a pier on every inner cell plane of the river, three blocks thick under the whole width of
the span, from the bed to the span's floor, with a pointed cutwater at both ends; and in
every bay a barrel vault (springers at y 5, haunches at y 6, the crown at y 7) under the
span's floor.  The piers' blocks at street level are the river's (road), the rest the bridge's.

Every block was chosen for this bridge (qckit has no defaults):

  bridge   stone bricks with moss and cracks, polished-deepslate frames, quoins and
           dressings, deepslate-tile cornices, a stone-brick deck behind a stone-brick-wall
           parapet, glass panes, glowstone lamps, spruce doors
  piers    stone bricks, cutwaters capped with stone-brick slabs
  river    water on gravel, stone-brick towpaths with a polished-andesite edge
  meadows  grass, with oak trees and flowers
  streets  stone bricks with a polished-andesite edge course, glowstone joints

    python3 builds/qc_stone_bridge.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_stone_bridge.py   # render-only twin -> vision/out/
                                                    # (water drawn as blue ice: vision has no
                                                    #  water faces; the .schem carries water)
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

NAME = "qc_stone_bridge"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"B": "Stone bridge", "~": "River", "g": "Meadow", "#": "Street"}
BUILD_ORDER = ["B"]

LAYOUT = """
    ####~~~~~~####
    #ggg~~~~~~ggg#
    #BBB~~~~~~BBB#
    #BBB~~~~~~BBB#
    #BBB~~~~~~BBB#
    #ggg~~~~~~ggg#
    ####~~~~~~####
"""
RIVER_X = range(4, 10)               # the river's cell columns
SPAN_Z = range(2, 5)                 # the bridge's cell rows
SPAN = {(cx, cz): (1, 3) for cx in RIVER_X for cz in SPAN_Z}     # storeys 2-3 over the water
                                     # (0-based 1..2: its floor at y 8, on the vaults)

WATER = "minecraft:water"
BED = "minecraft:gravel"
STONE = "minecraft:stone_bricks"
CAP = "minecraft:stone_brick_slab[type=bottom,waterlogged=false]"   # full state: a bare id is unresolved
EDGE = 3                             # water starts this far in from the river's bank planes

STREET = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:chiseled_stone_bricks", centre="minecraft:glowstone")

TOWPATH = dict(                      # the river cells are paved first; river() cuts the water
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:stone_bricks", centre="minecraft:stone_bricks")

MEADOW = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: "minecraft:glowstone"}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:glowstone")

BRIDGE = dict(
    frame="minecraft:polished_deepslate", beam="minecraft:polished_deepslate",
    quoin="minecraft:polished_deepslate",
    floor="minecraft:polished_andesite", deck="minecraft:stone_bricks",
    wall=STONE,
    wall_mix={"minecraft:mossy_stone_bricks": 0.10, "minecraft:cracked_stone_bricks": 0.06},
    glass="minecraft:glass_pane",
    row="minecraft:deepslate_tile_stairs", coping="minecraft:deepslate_tile_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:stone_brick_slab",
    capital="minecraft:chiseled_stone_bricks", light="minecraft:glowstone",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:stone_brick_wall", flight="minecraft:stone_brick_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:polished_deepslate", trim="minecraft:polished_deepslate_stairs",
    rail="minecraft:stone_brick_wall", balcony="minecraft:stone_brick_slab", shutter=None)

COLUMNS = soften(cap="minecraft:deepslate_tile_stairs", base="minecraft:polished_andesite")

DECOR = dict(
    pot=["minecraft:potted_poppy", "minecraft:potted_fern", "minecraft:potted_azure_bluet"],
    planter="minecraft:coarse_dirt",
    flower=["minecraft:poppy", "minecraft:oxeye_daisy", "minecraft:cornflower",
            "minecraft:grass", "minecraft:fern", "minecraft:dandelion"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:barrel", "minecraft:spruce_planks"],
    logs="minecraft:spruce_log",
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    awning=["minecraft:blue_wool", "minecraft:white_wool"],
    trunk="minecraft:oak_log", crown="minecraft:oak_leaves",
    basin="minecraft:stone_brick_wall")


def river(p: Plan) -> dict:
    """Cut the river into the paved river cells, two deep, and raise the piers and vaults.
    -> counts."""
    x0, x1 = 8 * RIVER_X[0] + EDGE, 8 * (RIVER_X[-1] + 1) - EDGE
    zmax = max(c[1] for c in p.grid) * 8 + 8
    road = {q for q, o in p.owner.items() if o == "road"}
    n = {"water": 0, "pier": 0, "vault": 0, "props cleared": 0}

    def lay(q, s, who):
        p.blocks[q] = s
        p.owner[q] = who

    def free(q):
        return q not in p.blocks or p.owner.get(q) == "road"

    for x in range(x0 - 1, x1 + 2):
        for z in range(0, zmax + 1):
            if (x, 0, z) not in road:
                continue
            for y in range(1, 12):                  # street props give way to the water
                if (x, y, z) in road:
                    p.blocks.pop((x, y, z), None)
                    p.owner.pop((x, y, z), None)
                    n["props cleared"] += 1
            bank = x in (x0 - 1, x1 + 1) or z in (0, zmax)
            if bank:                                # kerb round the water, 2 deep
                lay((x, -1, z), STONE, "road")
                lay((x, -2, z), STONE, "road")
                if z in (0, zmax):
                    lay((x, 0, z), STONE, "road")
                continue
            lay((x, 0, z), WATER, "road")
            lay((x, -1, z), WATER, "road")
            lay((x, -2, z), BED, "road")
            n["water"] += 1

    zs0, zs1 = 8 * SPAN_Z[0], 8 * (SPAN_Z[-1] + 1)          # the span's outer planes
    # piers: every inner plane of the river, 3 thick, bed to the span's floor (y 7)
    for cx in RIVER_X[1:]:
        xp = 8 * cx
        for x in (xp - 1, xp, xp + 1):
            for z in range(zs0, zs1 + 1):
                for y in range(-2, 8):
                    q = (x, y, z)
                    if free(q):
                        lay(q, STONE, "road" if y == 0 else "B")
                        n["pier"] += 1
        # cutwaters: a pointed nose both ends, up to y 2, capped by slabs at y 3
        for zc, step in ((zs0 - 1, -1), (zs1 + 1, 1)):
            for xs, zz in (((xp - 1, xp, xp + 1), zc), ((xp,), zc + step)):
                for x in xs:
                    for y in range(-2, 3):
                        if free((x, y, zz)):
                            lay((x, y, zz), STONE, "road" if y == 0 else "B")
                            n["pier"] += 1
                    if free((x, 3, zz)):
                        lay((x, 3, zz), CAP, "B")
    # vaults: in every bay between piers (and between a bank and its pier), under the floor
    for cx in RIVER_X:
        a, b = 8 * cx + 2, 8 * cx + 6
        rows = {5: (a, b), 6: (a, a + 1, b - 1, b), 7: tuple(range(a, b + 1))}
        for y, xs in rows.items():
            for x in xs:
                for z in range(zs0, zs1 + 1):
                    if free((x, y, z)):
                        lay((x, y, z), STONE, "B")
                        n["vault"] += 1
    connect(p.blocks)
    p.rblocks = {q: p.blocks[q] for q, o in p.owner.items() if o == "road" and q in p.blocks}
    p.problems = []
    p.check()
    return n


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=TOWPATH)
    p.road("g", blocks=MEADOW)
    # gatehouses: framed ground floors with gates to the streets; over the water an open
    # arcade; arched windows on top; a battlemented deck over everything
    p.building("B", "hall", blocks=BRIDGE, storeys=3, span=SPAN, piers="thick", portal=True,
               doors=[(1, 3, "W"), (12, 3, "E"), (2, 2, "N"), (11, 4, "S")], door_width=3,
               facade_ground="framed", facade="arcade", facade_top="arched",
               facade_end="pilastered", roof="flat", finish=COLUMNS)
    p.decor(DECOR, density=0.55, yards="g", variety="order")
    p.build()
    p.river = river(p)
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
    print("  river:", p.river)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
