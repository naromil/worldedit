"""qc_college_quads.py — an old university college of two quadrangles on a river, from qckit
templates (Shorts batch 4).

The layout is the design: no streets inside, only courts. Ranges one cell deep close round two
lawns — a small front quad entered under a gate tower, and the great court beyond it entered
under a lower gate — and the great hall stands between the two, shared by both. The chapel
closes the north of the great court, the library its east. In front, a lawn down to the river,
crossed on the axis of the front gate by a bridge, and the meadow on the far bank.

    ###############
    #~~~~~~~~~~~~~#      F  front quad ranges (3), the gate tower over the gate (6)
    #~FFFFHCCCCCL~#      H  the great hall (2 tall storeys, a lantern storey on the middle)
    #~F:::H:::::L~#      C  the chapel (3), its tower at the west end (5)
    #~F:::H:::::L~#      L  the library (3)        G  great-court range (3), its gate (4)
    #~F:::H:::::L~#      :  the quad lawns (the great court with a fountain)
    #~FF#FHGG#GGL~#      #  gates and street       ~  the college lawns and the meadow
    #~~~~~~~~~~~~~#      =  the river, crossed by the bridge (|)
    #==|==========#
    #==|==========#
    #~~~~~~~~~~~~~#
    ###############

Every block was chosen for this quarter (qckit has no defaults):

  ranges      dripstone (a honey-coloured limestone) on cut-sandstone frames and dressings,
              deepslate-brick roofs, spruce windows and doors, shroomlight lamps
  hall, chapel  the same stone, smooth-sandstone cornices, lantern finials
  library     the same stone, polished-diorite dressings (a paler ashlar)
  quads       clipped grass with a cut-sandstone edge; a fountain in the great court
  river       water with a mossy stone-brick bank; the bridge in stone bricks
  lawns       grass and trees; the walks gravel-coloured (andesite) with a stone edge

Facades (qckit facade pieces):
  front quad  framed windows with shutters below, twin lights in the attic storey
  gate tower  pilastered, a clock face (oculus) high on both faces
  hall        tall arched windows, an oculus over the dais end
  chapel      lancet triplets, an oculus in each face of the tower top
  library     an arcade (a cloister) to the court, arched reading-room windows
  great court  pilastered below, framed above, twin lights on top

    python3 builds/qc_college_quads.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_college_quads.py   # render-only twin -> vision/out/
"""
from __future__ import annotations

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "quarterchunk"))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

from qckit import Plan                                          # noqa: E402
from qckit.blocks import connect                                # noqa: E402
from qc_brickworks import soften                                # noqa: E402

NAME = "qc_college_quads"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"F": "Front quad", "H": "Great hall", "C": "Chapel", "L": "Library",
         "G": "Great court", "#": "Gate", ":": "Quad lawn", "~": "College lawns",
         "=": "River", "|": "Bridge"}
BUILD_ORDER = ["F", "H", "C", "L", "G"]

LAYOUT = """
    ###############
    #~~~~~~~~~~~~~#
    #~FFFFHCCCCCL~#
    #~F:::H:::::L~#
    #~F:::H:::::L~#
    #~F:::H:::::L~#
    #~FF#FHGG#GGL~#
    #~~~~~~~~~~~~~#
    #==|==========#
    #==|==========#
    #~~~~~~~~~~~~~#
    ###############
"""

HEIGHTS = """
    ...............
    ...............
    ..33332533333..
    ..3...3.....3..
    ..3...3.....3..
    ..3...3.....3..
    ..33.33333333..
    ...............
"""

FRONT_GATE = {(4, 6): (1, 6)}        # the gate tower: storeys 1-5 over the front gate
COURT_GATE = {(9, 6): (1, 4)}        # the great-court gate: storeys 1-3
LANTERN = {(6, 4): 3}                # the hall's lantern storey over its middle bay
FOUNTAIN = (9, 4)                    # the great court's middle cell

WATER = "minecraft:water"
BANK = "minecraft:mossy_stone_bricks"

STREET = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:andesite",
           3: "minecraft:andesite", 4: "minecraft:andesite"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:stone_bricks", centre="minecraft:shroomlight")

LAWN = dict(
    floor={1: "minecraft:stone_bricks", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: None}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

QUAD = dict(LAWN, floor={1: "minecraft:cut_sandstone", 2: "minecraft:grass_block",
                         3: "minecraft:grass_block", 4: "minecraft:grass_block"},
            joint={1: "minecraft:shroomlight"})

BRIDGE = dict(STREET, floor={1: "minecraft:stone_bricks", 2: "minecraft:stone_bricks",
                             3: "minecraft:stone_bricks", 4: "minecraft:stone_bricks"})

STONE = dict(
    frame="minecraft:cut_sandstone", beam="minecraft:cut_sandstone",
    quoin="minecraft:cut_sandstone",
    floor="minecraft:spruce_planks", wall="minecraft:dripstone_block",
    glass="create:framed_glass",
    row="minecraft:smooth_sandstone_stairs", coping="minecraft:smooth_sandstone_stairs",
    roof="minecraft:deepslate_brick_stairs", roof_slab="minecraft:deepslate_brick_slab",
    roof_full="minecraft:deepslate_bricks", sill="minecraft:smooth_sandstone_slab",
    capital="minecraft:chiseled_sandstone", light="minecraft:shroomlight",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:sandstone_wall", flight="minecraft:spruce_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:cut_sandstone", trim="minecraft:smooth_sandstone_stairs",
    shutter="minecraft:spruce_trapdoor")

LIBRARY = dict(STONE, quoin="minecraft:polished_diorite", accent="minecraft:polished_diorite",
               trim="minecraft:polished_diorite_stairs", row="minecraft:polished_diorite_stairs",
               coping="minecraft:polished_diorite_stairs", shutter=None)

CHAPEL = dict(STONE, glass="minecraft:light_blue_stained_glass", shutter=None,
              floor="minecraft:polished_andesite")

COLUMNS = soften(cap="minecraft:smooth_sandstone_stairs", base="minecraft:stone_bricks")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_fern", "minecraft:potted_azalea_bush",
         "minecraft:potted_lily_of_the_valley"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:oxeye_daisy", "minecraft:poppy", "minecraft:dandelion",
            "minecraft:azure_bluet", "minecraft:grass", "minecraft:grass"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:barrel", "minecraft:bookshelf"],
    bush=["minecraft:oak_leaves", "minecraft:azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    trunk=["minecraft:oak_log", "minecraft:birch_log"],
    crown=["minecraft:oak_leaves", "minecraft:birch_leaves"],
    basin="minecraft:stone_brick_wall")


def _floor(p, chars):
    out = {}
    for (x, y, z), o in p.owner.items():
        if y == 0 and o == "road":
            ch = p.grid.get((x // 8, z // 8))
            if ch in chars:
                out[(x, z)] = ch
    return out


def _clear(p, cols):
    for q in [q for q in p.blocks if q[1] >= 1 and p.owner.get(q) == "road"
              and (q[0], q[2]) in cols]:
        del p.blocks[q]
        p.owner.pop(q, None)


def _put(p, q, s):
    p.blocks[q] = s
    p.owner[q] = "road"


def river(p: Plan) -> dict:
    """Water over the '=' cells, a mossy stone bank where the river meets anything but
    itself (its two ends stop against the edge street's floor), the bridge railed in
    stone walls on its two outer lanes."""
    rng = random.Random(NAME + "river")
    cols = _floor(p, "=")
    bridge = _floor(p, "|")
    _clear(p, set(cols) | set(bridge))
    xs = [x for (x, z) in cols]
    x0, x1 = min(xs), max(xs)
    n = {"water": 0, "bank": 0, "lily": 0, "rail": 0}
    for (x, z) in cols:
        near = [cols.get((x + dx, z + dz)) for dx in (-1, 0, 1) for dz in (-1, 0, 1)
                if x0 <= x + dx <= x1]
        if any(c != "=" for c in near):
            _put(p, (x, 0, z), BANK)
            n["bank"] += 1
            continue
        _put(p, (x, 0, z), WATER)
        n["water"] += 1
        if rng.random() < 0.06:
            _put(p, (x, 1, z), "minecraft:lily_pad")
            n["lily"] += 1
    for (x, z) in bridge:                     # parapets on the deck's two outer lanes
        if x % 8 in (1, 7):
            _put(p, (x, 1, z), "minecraft:stone_brick_wall")
            n["rail"] += 1
    return n


def quads(p: Plan) -> dict:
    """The quad lawns are kept clear (no props, no trees); a fountain in the great court:
    a 5x5 basin of stone-brick wall round water, a column with a lantern in the middle."""
    cols = _floor(p, ":")
    _clear(p, cols)
    cx, cz = FOUNTAIN
    x0, z0 = cx * 8 + 4, cz * 8 + 4
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            q = (x0 + dx, 0, z0 + dz)
            if max(abs(dx), abs(dz)) == 2:
                _put(p, (x0 + dx, 1, z0 + dz), "minecraft:stone_brick_wall")
            elif (dx, dz) == (0, 0):
                _put(p, q, "minecraft:chiseled_stone_bricks")
                _put(p, (x0, 1, z0), "minecraft:chiseled_stone_bricks")
                _put(p, (x0, 2, z0), "minecraft:stone_brick_wall")
                _put(p, (x0, 3, z0), "minecraft:lantern[hanging=false,waterlogged=false]")
            else:
                _put(p, q, WATER)
    return {"lawn": len(cols), "fountain": 1}


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=STREET)
    p.road("~", blocks=LAWN)
    p.road(":", blocks=QUAD)
    p.road("=", blocks=LAWN)
    p.road("|", blocks=BRIDGE)
    common = dict(storeys=HEIGHTS, piers="thick", portal=True, finish=COLUMNS)
    p.building("F", "cottage", blocks=STONE, span=FRONT_GATE,
               doors=[(3, 6, "N"), (2, 4, "E"), (4, 2, "S"), (5, 6, "N")],
               facade_ground="framed", facade="framed", facade_top="twin",
               facade_at={(4, 6, 5, "S"): "oculus", (4, 6, 5, "N"): "oculus",
                          (4, 6, 4, "S"): "pilastered", (4, 6, 4, "N"): "pilastered"},
               **common)
    hall = {c: 2 for c in p.cells_of("H")}
    hall.update(LANTERN)
    p.building("H", "hall", blocks=STONE, doors=[(6, 4, "W"), (6, 4, "E")],
               facade="arched", facade_ground="arched", facade_top="oculus",
               shutter=None, **dict(common, storeys=hall))
    p.building("C", "chapel", blocks=CHAPEL, doors=[(9, 2, "S")],
               facade_at={(7, 2, 4, "N"): "oculus", (7, 2, 4, "S"): "oculus",
                          (7, 2, 4, "W"): "oculus"},
               **common)
    p.building("L", "library", blocks=LIBRARY, doors=[(12, 4, "W")], roof="hip",
               facade_ground="arcade", facade="arched", facade_top="arched", **common)
    p.building("G", "manor", blocks=STONE, span=COURT_GATE,
               doors=[(8, 6, "N"), (10, 6, "N")], **common)
    p.decor(DECOR, density=0.5, yards="~",
            kinds=["pots", "planter", "bench", "bush", "lamp", "flowers", "tree"], variety="order")
    p.build()
    p.quads = quads(p)
    p.river = river(p)
    connect(p.blocks)
    p.rblocks = {q: s for q, s in p.blocks.items() if p.owner.get(q) == "road"}
    p.problems = []
    p.check()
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
    print("  quads:", p.quads, " river:", p.river)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
