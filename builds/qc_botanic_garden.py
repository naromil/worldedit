"""qc_botanic_garden.py — a botanic garden round a great glasshouse, from qckit templates
(Shorts batch 4).

The layout is the design: a long glasshouse (a palm house) of white iron and glass lies across
the north of the garden, one storey at the wings, two in the middle and three at the
transept; a tree grows in every bay of it, seen through the glass walls and the glass roof.
Two smaller glasshouses flank it: the lily house (a glass mansard over an indoor lily pool)
and the alpine house (a glass gable).  In front: an axis walk south to the lake, four
box-hedge parterres either side of it, lawns with trees, the herbarium museum and the
orangery, and a gatehouse whose arch spans the walk at the south gate.

    ###################
    #~~~~~~~~~~~~~~~~~#     G  the palm house: wings 1 storey, middle 2, transept 3
    #VV~GGGGGGGGGGG~AA#     V  lily house (2, mansard)   A  alpine house (2, gable)
    #VV~GGGGGGGGGGG~AA#     ~  lawns (trees from the decor)
    #~~~GGGGGGGGGGG~~~#     f  parterres: box hedges round four flower beds a cell
    #~~~~~~~~#~~~~~~~~#     o  the lake, with lily pads; a mossy stone rim
    #~fff~~ooooo~~fff~#     H  herbarium museum (3)      O  orangery (2)
    #~fff~~ooooo~~fff~#     K  gate lodges (3) and the arch over the walk (storeys 1-2)
    #~fff~~ooooo~~fff~#     #  the walks
    #~~~~~~~~#~~~~~~~~#
    #HHHH~~~~#~~~~OOOO#
    #HHHH~~~~#~~~~OOOO#
    #~~~~~~~K#K~~~~~~~#
    #~~~~~~~~#~~~~~~~~#
    ###################

Parterres, lake and the planting under glass are laid after the template (`parterres()`,
`lake()`, `plant_house()`).

Every block was chosen for this quarter (qckit has no defaults):

  palm house  white-concrete ironwork (frames, beams, piers), framed-glass walls, floors and
              roof, quartz cornices, birch-fence railings on the roof; inside, podzol beds
              with a jungle, acacia, birch, dark-oak or azalea tree in every ground bay and
              ferns round it
  herbarium   polished granite with smooth-quartz dressings, a flat roof
  orangery    stone bricks with polished-diorite dressings, an arcade of glass to the
              garden, a deepslate-tile roof
  lily house, the palm house's iron and glass; quartz roofs (a mansard, a gable); the lily
  alpine h.   house's floor a pool with lily pads in a mossy rim, the alpine house planted
              like the palm house
  gatehouse   stone bricks with polished-diorite dressings like the orangery, a deepslate-
              tile gable
  garden      grass lawns; dirt-path walks with a mossy stone-brick edge; box hedges (oak
              leaves) and four colours of flowers in the parterres; water and lily pads

Facades (qckit facade pieces):
  palm house  glass over every storey (the curtain), round-headed portals at the doors
  herbarium   an arcade, arched reading-room windows, round windows on top
  glasshouses glass over every storey
  gatehouse   twin lights, an oculus over the arch
  orangery    a glazed arcade to the garden, framed windows round the back

    python3 builds/qc_botanic_garden.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_botanic_garden.py   # render-only twin -> vision/out/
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

NAME = "qc_botanic_garden"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"G": "Palm house", "H": "Herbarium", "O": "Orangery", "V": "Lily house",
         "A": "Alpine house", "K": "Gatehouse", "#": "Garden walk",
         "~": "Lawns", "f": "Parterre", "o": "Lake"}
BUILD_ORDER = ["G", "V", "A", "H", "O", "K"]

LAYOUT = """
    ###################
    #~~~~~~~~~~~~~~~~~#
    #VV~GGGGGGGGGGG~AA#
    #VV~GGGGGGGGGGG~AA#
    #~~~GGGGGGGGGGG~~~#
    #~~~~~~~~#~~~~~~~~#
    #~fff~~ooooo~~fff~#
    #~fff~~ooooo~~fff~#
    #~fff~~ooooo~~fff~#
    #~~~~~~~~#~~~~~~~~#
    #HHHH~~~~#~~~~OOOO#
    #HHHH~~~~#~~~~OOOO#
    #~~~~~~~K#K~~~~~~~#
    #~~~~~~~~#~~~~~~~~#
    ###################
"""

HEIGHTS = """
    ...................
    ...................
    .22.11122322111.22.
    .22.11223332211.22.
    ....11122322111....
    ...................
    ...................
    ...................
    ...................
    ...................
    .3333.........2222.
    .3333.........2222.
    ........3.3........
    ...................
    ...................
"""

WATER = "minecraft:water"
GLASS = "create:framed_glass"
HEDGE = "minecraft:oak_leaves[persistent=true]"
RIM = "minecraft:mossy_stone_bricks"
# the four beds of each parterre cell, by quadrant: NW, NE, SW, SE
BEDS = [["minecraft:red_tulip", "minecraft:poppy"], ["minecraft:cornflower", "minecraft:allium"],
        ["minecraft:oxeye_daisy", "minecraft:white_tulip"],
        ["minecraft:dandelion", "minecraft:orange_tulip"]]
TREES = [("minecraft:jungle_log", "minecraft:jungle_leaves"),
         ("minecraft:acacia_log", "minecraft:acacia_leaves"),
         ("minecraft:birch_log", "minecraft:birch_leaves"),
         ("minecraft:dark_oak_log", "minecraft:dark_oak_leaves"),
         ("minecraft:oak_log", "minecraft:flowering_azalea_leaves")]

WALK = dict(
    floor={1: "minecraft:mossy_stone_bricks", 2: "minecraft:dirt_path",
           3: "minecraft:dirt_path", 4: "minecraft:dirt_path"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:mossy_stone_bricks", centre="minecraft:shroomlight")

LAWN = dict(
    floor={1: "minecraft:mossy_stone_bricks", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: None}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

BED = dict(LAWN, floor={1: "minecraft:grass_block", 2: "minecraft:grass_block",
                        3: "minecraft:grass_block", 4: "minecraft:grass_block"})

PALM = dict(
    frame="minecraft:white_concrete", beam="minecraft:white_concrete",
    quoin="minecraft:white_concrete",
    floor=GLASS, deck=GLASS, wall="minecraft:white_concrete", glass=GLASS,
    row="minecraft:quartz_stairs", coping="minecraft:quartz_stairs",
    roof="minecraft:quartz_stairs", roof_slab="minecraft:quartz_slab",
    roof_full="minecraft:quartz_block", sill=None,
    capital="minecraft:chiseled_quartz_block", light="minecraft:sea_lantern",
    hang="minecraft:lantern", door="minecraft:birch_door",
    parapet="minecraft:birch_fence", flight="minecraft:quartz_stairs", plinth=None,
    bed="minecraft:moss_block", plant="minecraft:azalea", finial="minecraft:lantern",
    accent="minecraft:white_concrete", trim="minecraft:quartz_stairs")

HERBARIUM = dict(
    PALM, frame="minecraft:smooth_quartz", beam="minecraft:smooth_quartz",
    quoin="minecraft:smooth_quartz", floor="minecraft:spruce_planks",
    deck="minecraft:smooth_stone", wall="minecraft:polished_granite",
    row="minecraft:smooth_quartz_stairs", coping="minecraft:smooth_quartz_stairs",
    parapet="minecraft:granite_wall", door="minecraft:spruce_door",
    flight="minecraft:spruce_stairs", sill="minecraft:smooth_quartz_slab",
    accent="minecraft:smooth_quartz", trim="minecraft:smooth_quartz_stairs")

ORANGERY = dict(
    PALM, frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:polished_diorite", floor="minecraft:polished_diorite",
    wall="minecraft:stone_bricks", row="minecraft:polished_diorite_stairs",
    coping="minecraft:polished_diorite_stairs", roof="minecraft:deepslate_tile_stairs",
    roof_slab="minecraft:deepslate_tile_slab", roof_full="minecraft:deepslate_tiles",
    parapet="minecraft:stone_brick_wall", door="minecraft:spruce_door",
    flight="minecraft:stone_brick_stairs", sill="minecraft:polished_diorite_slab",
    accent="minecraft:polished_diorite", trim="minecraft:polished_diorite_stairs")

GATEHOUSE = dict(ORANGERY, door="minecraft:spruce_door")

DECOR = dict(
    pot=["minecraft:potted_fern", "minecraft:potted_azalea_bush", "minecraft:potted_blue_orchid",
         "minecraft:potted_lily_of_the_valley", "minecraft:potted_bamboo"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:lily_of_the_valley", "minecraft:blue_orchid", "minecraft:allium",
            "minecraft:azure_bluet", "minecraft:grass", "minecraft:fern"],
    seat="minecraft:spruce_stairs",
    bush=["minecraft:azalea_leaves", "minecraft:flowering_azalea_leaves",
          "minecraft:birch_leaves"],
    post="minecraft:birch_fence", lamp="minecraft:lantern",
    trunk=["minecraft:oak_log", "minecraft:birch_log", "minecraft:cherry_log"],
    crown=["minecraft:oak_leaves", "minecraft:birch_leaves", "minecraft:cherry_leaves"],
    basin="minecraft:mossy_stone_brick_wall")


def _road_floor(p, chars):
    """{(x, z): char} of the road's own floor blocks in cells of `chars`."""
    out = {}
    for (x, y, z), o in p.owner.items():
        if y == 0 and o == "road":
            ch = p.grid.get((x // 8, z // 8))
            if ch in chars:
                out[(x, z)] = ch
    return out


def _clear_props(p, cols):
    for q in [q for q in p.blocks if q[1] >= 1 and p.owner.get(q) == "road"
              and (q[0], q[2]) in cols]:
        del p.blocks[q]
        p.owner.pop(q, None)


def _put(p, q, s, who="road"):
    p.blocks[q] = s
    p.owner[q] = who


def parterres(p: Plan) -> dict:
    """Each parterre cell: a box hedge round its 7x7 (open on the axes), a cross path of
    dirt path on the axes, and four beds of flowers, a colour pair to each quadrant."""
    rng = random.Random(NAME + "beds")
    cols = _road_floor(p, "f")
    _clear_props(p, cols)
    n = {"hedge": 0, "flower": 0, "path": 0}
    for (x, z) in cols:
        lx, lz = x % 8, z % 8
        if lx == 0 or lz == 0:
            _put(p, (x, 0, z), "minecraft:dirt_path")      # the walks between the beds
            n["path"] += 1
            continue
        if lx == 4 or lz == 4:
            _put(p, (x, 0, z), "minecraft:dirt_path")      # the cross path
            n["path"] += 1
            continue
        _put(p, (x, 0, z), "minecraft:grass_block[snowy=false]")
        if lx in (1, 7) or lz in (1, 7):
            _put(p, (x, 1, z), HEDGE)
            n["hedge"] += 1
            continue
        quad = (lx > 4) + 2 * (lz > 4)
        _put(p, (x, 1, z), rng.choice(BEDS[quad]))
        n["flower"] += 1
    return n


def lake(p: Plan) -> dict:
    """Water over the 'o' cells, a mossy stone rim one in from where the lake meets
    anything else, lily pads on a fifth of the water."""
    rng = random.Random(NAME + "lake")
    cols = _road_floor(p, "o")
    _clear_props(p, cols)
    n = {"water": 0, "rim": 0, "lily": 0}
    for (x, z) in cols:
        edge = any(cols.get((x + dx, z + dz)) != "o" for dx in (-1, 0, 1) for dz in (-1, 0, 1))
        if edge:
            _put(p, (x, 0, z), RIM)
            n["rim"] += 1
            continue
        _put(p, (x, 0, z), WATER)
        n["water"] += 1
        if rng.random() < 0.2:
            _put(p, (x, 1, z), "minecraft:lily_pad")
            n["lily"] += 1
    return n


def plant_house(b):
    """finish= for the palm house: podzol beds on the ground floor of every bay and a tree
    in each, its crown under the glass ceiling, ferns round the trunk."""
    rng = random.Random(NAME + "trees")
    for u in sorted(b.units):
        cx, s, cz = u
        if s != 0:
            continue
        x0, z0 = cx * 8, cz * 8
        for lx in range(1, 8):
            for lz in range(1, 8):
                q = (x0 + lx, 0, z0 + lz)
                if b.b.get(q) == GLASS:
                    b.b[q] = "minecraft:podzol"
        trunk, crown = rng.choice(TREES)
        tx, tz = x0 + 4, z0 + 4
        for y in range(1, 5):
            b.put((tx, y, tz), f"{trunk}[axis=y]")
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                for y, r in ((5, 2), (6, 1)):
                    if max(abs(dx), abs(dz)) <= r and (dx, dz) != (0, 0) or (y == 6 and (dx, dz) == (0, 0)):
                        q = (tx + dx, y, tz + dz)
                        if q not in b.b:
                            b.put(q, f"{crown}[persistent=true]")
        for (dx, dz) in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)):
            q = (tx + dx, 1, tz + dz)
            if q not in b.b and rng.random() < 0.7:
                b.put(q, rng.choice(["minecraft:fern", "minecraft:fern", "minecraft:grass"]))


def lily_pool(b):
    """finish= for the lily house: the ground floor of every bay is a pool — water with
    lily pads in its middle 5x5, a mossy stone rim round it, and under the stair flight."""
    rng = random.Random(NAME + "lily")
    for u in sorted(b.units):
        cx, s, cz = u
        if s != 0:
            continue
        x0, z0 = cx * 8, cz * 8
        for lx in range(1, 8):
            for lz in range(1, 8):
                q = (x0 + lx, 0, z0 + lz)
                if b.b.get(q) != GLASS:
                    continue
                # the middle 5x5 of the bay, unless something stands on it (the stair flight)
                inner = 2 <= lx <= 6 and 2 <= lz <= 6 and (q[0], 1, q[2]) not in b.b
                if inner:
                    b.b[q] = WATER
                    if rng.random() < 0.3 and (q[0], 1, q[2]) not in b.b:
                        b.put((q[0], 1, q[2]), "minecraft:lily_pad")
                else:
                    b.b[q] = RIM


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=WALK)
    p.road("~", blocks=LAWN)
    p.road("f", blocks=BED)
    p.road("o", blocks=BED)
    p.building("G", "hall", blocks=PALM, storeys=HEIGHTS, piers="2x2", roof="flat",
               doors=[(9, 4, "S"), (9, 2, "N"), (4, 3, "W"), (14, 3, "E")], door_width=3,
               facade="curtain", facade_ground="curtain", facade_top="curtain", portal=True,
               lights="centre", sills=False, finish=plant_house)
    p.building("V", "hall", blocks=PALM, storeys=HEIGHTS, piers="2x2", roof="mansard",
               roof_steep=3, doors=[(2, 3, "E"), (1, 2, "W")], door_width=3,
               facade="curtain", facade_ground="curtain", facade_top="curtain", portal=True,
               lights="centre", sills=False, finish=lily_pool)
    p.building("A", "hall", blocks=PALM, storeys=HEIGHTS, piers="2x2", roof="gable",
               roof_axis="z", roof_rise=8, doors=[(16, 3, "W"), (17, 2, "E")], door_width=3,
               facade="curtain", facade_ground="curtain", facade_top="curtain", portal=True,
               lights="centre", sills=False, finish=plant_house)
    p.building("H", "library", blocks=HERBARIUM, storeys=HEIGHTS, piers="2x2",
               doors=[(4, 10, "E"), (2, 11, "S")])
    p.building("O", "villa", blocks=ORANGERY, storeys=HEIGHTS, piers="2x2", roof="hip",
               facade_ground="arcade", facade="arched", facade_top="arched",
               doors=[(14, 10, "W"), (16, 11, "S")])
    p.building("K", "manor", blocks=GATEHOUSE, storeys=HEIGHTS, span={(9, 12): (1, 3)},
               piers="2x2", roof="gable", roof_axis="x", roof_rise=7,
               facade_ground="framed", facade="twin", facade_top="twin",
               facade_at={(9, 12, 1, "S"): "oculus", (9, 12, 1, "N"): "oculus"},
               doors=[(8, 12, "W"), (10, 12, "E")], portal=True)
    p.decor(DECOR, density=0.55, yards="~",
            kinds=["pots", "planter", "bench", "bush", "lamp", "flowers", "tree", "fountain"], variety="order")
    p.build()
    p.parterres = parterres(p)
    p.lake = lake(p)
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
    print("  parterres:", p.parterres, " lake:", p.lake)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
