"""qc_canal_harbour.py — a grand-canal quarter, built from qckit templates (Shorts batch 2).

The layout is the design: a canal two cells wide runs the length of the quarter, crossed by
two stone bridges where the side streets meet it and, in the middle, by the fish market
itself — a two-storey covered market bridge (a Rialto) that spans the whole canal.

    #############
    #AAA#MMM#TTT#     A  canal houses     M  fish market     T  signal tower
    #AAA#MMM#TTT#
    #~~~|~=~|~~~#     ~  the grand canal: 11 blocks of open water between two towpaths
    #~~~|~=~|~~~#     |  stone bridges on the side streets' line, railed both sides
    #BBB#WWW#CCC#     =  the market bridge: the fish market's span over both canal cells,
    #BBB#WWW#CCC#        storeys 1-2, landing on the warehouse across the water
    #############     B  merchant row     W  warehouse     C  canal houses

(Bridges and the market bridge are drawn as canal on the map: `canal()` cuts the water and
lays the bridges after the template; the market bridge is a span.)

Every block was chosen for this quarter (qckit has no defaults):

  canal houses    calcite on stripped spruce, polished-diorite cornices, deepslate-tile hips,
                  sea-lantern lamps set into the wall
  merchant row    the same houses under dark oak, so the banks are told apart
  fish market     an open hall of stripped birch and diorite under a dark-oak hip, and its
                  market bridge glazed in the same band windows
  warehouse       stone bricks and spruce, a clerestory under deepslate tiles
  signal tower    calcite with polished-deepslate quoins, a sea-lantern finial on its crown
  canal           polished-andesite edge course and stone-brick towpath, a spruce-fence rail
                  on the water's edge (open at every door), water; stone-brick bridge decks
                  with a sea lantern at each end, railed in spruce
  quay streets    polished-andesite edge course, stone bricks, a smooth-stone axis

The canal water is ordinary source water at street level (design y 0), 3 blocks in from every
edge of the canal's cells, so it is held by towpath on all four sides and by the bridge decks.

Facades (qckit facade pieces; polished-diorite dressings, as Istrian stone):
  canal houses    arcaded water floors, balconies with diorite balustrades between arched
                  windows, twin lights under the eaves (across the water: shuttered, the
                  rhythm the other way round, round windows on top)
  fish market     a quay arcade, arched windows on the market bridge, birch jambs
  merchant row    arcaded shops, twin lights, lancet triplets on top
  warehouse       mossy and cracked stone bricks, a louvred loft, a diapered blind wall
  signal tower    lancets up the shaft, an oculus light at the top

Every building wears QCSimple's thick column (piers="thick"), its ends softened per building
(`soften` from qc_brickworks: a plinth course and a stepped cap).

    python3 builds/qc_canal_harbour.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_canal_harbour.py   # render-only twin -> vision/out/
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
from qckit.blocks import base, connect                          # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_canal_harbour"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"A": "Canal houses", "M": "Fish market", "T": "Signal tower", "B": "Merchant row",
         "W": "Warehouse", "C": "Canal houses", "#": "Quay", "~": "Grand canal"}

LAYOUT = """
    #############
    #AAA#MMM#TTT#
    #AAA#MMM#TTT#
    #~~~~~~~~~~~#
    #~~~~~~~~~~~#
    #BBB#WWW#CCC#
    #BBB#WWW#CCC#
    #############
"""

HEIGHTS = """
    .............
    .232.222.474.
    .222.222.444.
    .............
    .............
    .232.222.222.
    .222.222.232.
    .............
"""

MARKET_BRIDGE = {(6, 3): (1, 3), (6, 4): (1, 3)}     # both canal cells, storeys 1-2

WATER = "minecraft:water"
RAIL = "minecraft:spruce_fence"
DECK = "minecraft:stone_bricks"
DECK_LAMP = "minecraft:sea_lantern"
EDGE = 3                       # water starts this far in from the canal cells' outer planes
BRIDGE = (2, 6)                # a bridge deck spans local x 2..6 of a side street's cell

QUAY = dict(
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:smooth_stone"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:stone_bricks", centre="minecraft:sea_lantern")

TOWPATH = dict(                # the canal cells are paved first; canal() cuts the water
    floor={1: "minecraft:polished_andesite", 2: "minecraft:stone_bricks",
           3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"},
    joint={1: "minecraft:sea_lantern"}, over=None, post=None,
    medallion="minecraft:stone_bricks", centre="minecraft:stone_bricks")

HOUSE = dict(
    frame="minecraft:stripped_spruce_log", beam="minecraft:spruce_log",
    floor="minecraft:spruce_planks", wall="minecraft:calcite", glass="create:framed_glass",
    row="minecraft:polished_diorite_stairs", coping="minecraft:polished_diorite_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:spruce_slab",
    capital="minecraft:spruce_planks", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:spruce_door", parapet="minecraft:diorite_wall",
    flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea",
    # facade pieces: diorite dressings on the calcite, as Istrian stone on a palazzo;
    # diorite balustrades on the canal balconies, spruce shutters
    accent="minecraft:polished_diorite", trim="minecraft:polished_diorite_stairs",
    rail="minecraft:diorite_wall", balcony="minecraft:polished_diorite_slab",
    shutter="minecraft:spruce_trapdoor")

MERCHANT = dict(HOUSE, roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
                roof_full="minecraft:dark_oak_planks")

MARKET = dict(
    HOUSE, frame="minecraft:stripped_birch_log", beam="minecraft:birch_log",
    floor="minecraft:polished_diorite", wall="minecraft:polished_diorite",
    capital="minecraft:birch_planks", sill="minecraft:birch_slab",
    roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
    roof_full="minecraft:dark_oak_planks", door=None, flight="minecraft:birch_stairs",
    finial="minecraft:lantern", accent="minecraft:stripped_birch_log",
    trim="minecraft:birch_stairs")

WAREHOUSE = dict(
    HOUSE, wall="minecraft:stone_bricks", quoin="minecraft:spruce_planks",
    floor="minecraft:spruce_planks", coping="minecraft:stone_brick_stairs",
    parapet="minecraft:stone_brick_wall", door=None,
    accent="minecraft:stripped_spruce_log", trim="minecraft:spruce_stairs",
    # damp at the water's edge
    wall_mix={"minecraft:mossy_stone_bricks": 0.10, "minecraft:cracked_stone_bricks": 0.05})

TOWER = dict(HOUSE, quoin="minecraft:polished_deepslate", finial="minecraft:sea_lantern",
             accent="minecraft:polished_deepslate", trim="minecraft:polished_deepslate_stairs")

HOUSES = soften(cap="minecraft:spruce_stairs", base="minecraft:stone_bricks")
COLUMNS = {
    "A": HOUSES, "B": HOUSES, "C": HOUSES,
    "M": soften(cap="minecraft:birch_stairs", base="minecraft:polished_andesite"),
    "W": soften(cap="minecraft:stone_brick_stairs", base="minecraft:polished_andesite"),
    "T": soften(cap="minecraft:polished_deepslate_stairs"),
}


def canal(p: Plan) -> dict:
    """Cut the grand canal into the paved canal cells and lay its bridges.  -> counts.

    The canal is the box of '~' cells; its water is that box less EDGE blocks on every side
    (the towpath, and the canal's ends).  A side street that meets the canal from both banks
    crosses it on a bridge: local x BRIDGE of that street's column stays deck, its two outer
    columns carry a rail, a lamp at each end of the deck.  A rail runs along the towpath on
    the water's edge and round the ends, open in front of every door and at the bridges.
    Only road blocks are touched; fence connections are spelled out again afterwards."""
    cells = [c for c, v in p.grid.items() if v == "~"]
    cx0, cx1 = min(c[0] for c in cells), max(c[0] for c in cells)
    cz0, cz1 = min(c[1] for c in cells), max(c[1] for c in cells)
    x0, x1 = 8 * cx0 + EDGE, 8 * (cx1 + 1) - EDGE
    z0, z1 = 8 * cz0 + EDGE, 8 * (cz1 + 1) - EDGE
    streets = [cx for cx in range(cx0, cx1 + 1)
               if p.grid.get((cx, cz0 - 1)) == "#" and p.grid.get((cx, cz1 + 1)) == "#"]
    deck = {x for cx in streets for x in range(8 * cx + BRIDGE[0], 8 * cx + BRIDGE[1] + 1)}
    rails_x = {x for cx in streets for x in (8 * cx + BRIDGE[0], 8 * cx + BRIDGE[1])}
    openings = set().union(*(b.openings for b in p.made.values()))
    road = {q for q, o in p.owner.items() if o == "road"}

    def lay(q, s):
        p.blocks[q] = s
        p.owner[q] = "road"

    def clear(q):
        if q in road and q in p.blocks:
            del p.blocks[q]
            p.owner.pop(q, None)

    n = {"water": 0, "deck": 0, "rail": 0}
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            q = (x, 0, z)
            if q not in road:
                continue                       # a thick column standing in the canal: keep
            clear((x, 1, z))
            if x in deck:
                lay(q, DECK)
                n["deck"] += 1
                if x in rails_x:
                    lay((x, 1, z), RAIL)
                    n["rail"] += 1
            else:
                lay(q, WATER)
                n["water"] += 1
    for x in streets:                          # a lamp in the deck at both bank ends
        for z in (z0 - 1, z1 + 1):
            if (8 * x + 4, 0, z) in road:
                lay((8 * x + 4, 0, z), DECK_LAMP)
    ring = [(x, z) for x in range(x0 - 1, x1 + 2) for z in (z0 - 1, z1 + 1)] + \
           [(x, z) for x in (x0 - 1, x1 + 1) for z in range(z0, z1 + 1)]
    for (x, z) in ring:
        if x in deck or (x, z) in openings or (x, 0, z) not in road:
            continue
        if (x, 1, z) in p.blocks and (x, 1, z) not in road:
            continue
        lay((x, 1, z), RAIL)
        n["rail"] += 1
    for q, s in list(p.blocks.items()):        # re-spell every rail's connections
        if base(s) == RAIL:
            p.blocks[q] = RAIL
    connect(p.blocks)
    p.rblocks = {q: p.blocks[q] for q, o in p.owner.items() if o == "road" and q in p.blocks}
    p.problems = []
    p.check()
    return n


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=QUAY)
    p.road("~", blocks=TOWPATH)
    common = dict(storeys=HEIGHTS, piers="thick")
    # canal houses: arcaded water floors, balconies between round-headed windows,
    # paired lights under the eaves
    p.building("A", "house", blocks=HOUSE, facade_ground="arcade",
               facade=["balcony", "arched"], facade_top="twin", portal=True,
               finish=COLUMNS["A"], **common)
    # fish market and its bridge: an arcade on the quay, round-headed windows over the water
    p.building("M", "hall", blocks=MARKET, span=MARKET_BRIDGE, door_sides=("N",),
               facade_ground="arcade", facade="arched", portal=True,
               finish=COLUMNS["M"], **common)
    # signal tower: lancets up the shaft, a round light at the top
    p.building("T", "tower", blocks=TOWER, facade_ground="framed", facade="lancet",
               facade_top="oculus", portal=True, finish=COLUMNS["T"], **common)
    # merchant row: arcaded shops, paired lights, gothic triplets on top
    p.building("B", "shop", blocks=MERCHANT, facade_ground="arcade", facade="twin",
               facade_top="lancet", portal=True, finish=COLUMNS["B"], **common)
    # warehouse: mossy stone, a louvred loft, a diapered blind wall
    p.building("W", "warehouse", row=False, blocks=WAREHOUSE, facade_ground="framed",
               facade="louvred", facade_blind="diaper", portal=True,
               finish=COLUMNS["W"], **common)
    # canal houses across the water: shuttered, balconies the other way round, round
    # windows on top
    p.building("C", "house", blocks=HOUSE, facade_ground="framed",
               facade=["arched", "balcony"], facade_top="oculus", portal=True,
               finish=COLUMNS["C"], **common)
    p.build()
    p.canal = canal(p)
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
    print("  canal:", p.canal)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
