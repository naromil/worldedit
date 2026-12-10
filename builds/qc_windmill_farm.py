"""qc_windmill_farm.py — a farm hamlet in a patchwork of fields, from qckit templates
(Shorts batch 4).

A working farm and the village that lives off it.  North of the back lane, the farmstead
shuts round its yard: a big gambrel-roofed barn, the farmhouse, the stables, the dairy and
two granary towers; beside it the windmill stands in an orchard, sails to the south.  South
of the lane, the village street: an inn under a mansard, two cottage terraces, the smithy,
a whitewashed chapel with a saddleback tower, a hay barn, and a duck pond on the green.
Fields fill everything else — wheat, pumpkins, sunflowers, carrots, beetroot — each a
block of cells ploughed in its own direction, so from above the farm is a quilt.

    #######################
    #wwww#BBBBBG#~~~~~#sss#    B barn (2, gambrel)        G granaries (5, 4)
    #wwww#BBBBBG#~~~~~#sss#    S stables (1, gable)       C dairy (1, gable)
    #wwww#SddddC#~~M~~#sss#    F farmhouse (2, gable)     M windmill (6) with sails
    #wwww#SddddC#~~~~~#sss#    d farmyard                 ~ orchard
    #wwww#SddddC#ppppp#sss#
    #wwww#SFFFdC#ppppp#sss#
    #wwww#SFFFd##ppppp#sss#
    #######################    # farm lanes
    #gggg#cccccc#ggggg#bbb#    I inn (3, mansard)         K, L cottage terraces (2, gable)
    #IIgg#cccccc#ggggg#bbb#    X smithy (1, gable)        P chapel (2, tower 5, gable)
    #IIgg#KKKKXX#PPPPg#bbb#    H hay barn (2, gambrel)    g gardens, churchyard, green
    =======================    = the village street       o duck pond
    #LLLL#ggoogg#HHHgg#www#
    #gggg#ggoogg#HHHgg#www#    fields: w wheat  p pumpkins  s sunflowers  c carrots
    #ssss#gggggg#ggggg#www#            b beetroot
    #######################

Fields, pond, sails and chimneys are laid after the template (`fields()`, `pond()`,
`sails()`, `chimney()`): a field is a road cell whose floor is turned into farmland in
furrows, a water channel every 8 blocks (on the axis of each cell row, so every block is
within 4 of water), a dirt-path border where the field meets a lane, a building or another
crop, and the crop on top.

Roofs use qckit's pitched kinds: gable (farmhouse, stables, dairy, terraces, smithy,
chapel), gambrel (barn, hay barn), mansard (inn), hip (granaries, windmill).

Every block was chosen for this hamlet (qckit has no defaults):

  farmhouse   mossy cobblestone ground storey, whitewashed calcite upper storey half-timbered
              in dark oak, a deepslate-tile roof, spruce shutters, cobblestone chimneys
  barn,       mangrove planks (a barn red) on white stripped-birch frames and trim, dark-oak
  stables,    roofs
  dairy
  hay barn    oak planks on dark-oak frames, a dark-oak gambrel
  granaries   stone bricks with a little moss, tall spruce caps
  windmill    calcite (whitewashed) on dark oak, a dark-oak cap; white-wool sails on
              stripped-spruce stocks
  inn         bricks on spruce, a spruce mansard
  terraces    mud bricks on oak under spruce (north); birch clapboard on stripped spruce
              under dark oak (south)
  smithy      cobblestone and stone bricks, a cobblestone roof, a forge chimney
  chapel      calcite on stone-brick frames, a deepslate-tile roof
  lanes       coarse dirt and path between grass verges; the street cobbles with an
              andesite crown; the farmyard packed mud
  fields      farmland, water channels, dirt-path borders; wheat, carrots and beetroot ripe,
              pumpkins on their stems, sunflowers on grass

Facades (qckit facade pieces):
  farmhouse   framed windows with shutters below, half-timbering above
  barn        louvred hay loft over framed doors, diaper at the ends
  stables,    framed windows with shutters
  dairy
  hay barn    louvred
  granaries   blind, a round window under the cap
  windmill    framed windows up the tower
  inn         framed below, bays and balconies above, twin lights at the top
  terraces    timber over framed (north), framed over french (south)
  smithy      arched
  chapel      lancets, an oculus at the ends and up the tower

    python3 builds/qc_windmill_farm.py               # build, check, report, write .schem + .nbt
    QC_RENDER=1 python3 builds/qc_windmill_farm.py   # render-only twin -> vision/out/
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

NAME = "qc_windmill_farm"
# what the audience reads for each map character (qcshorts labels, blender/qcsemantic.py)
NAMES = {"F": "Farmhouse", "B": "Barn", "S": "Stables", "G": "Granary", "M": "Windmill",
         "C": "Dairy", "I": "Village inn", "K": "Cottages", "L": "Cottages", "X": "Smithy",
         "P": "Chapel", "H": "Hay barn",
         "d": "Farmyard", "#": "Farm lane", "=": "Village street", "~": "Orchard",
         "g": "Village green", "o": "Duck pond",
         "w": "Wheat field", "p": "Pumpkin field", "s": "Sunflower field",
         "c": "Carrot field", "b": "Beetroot field"}
BUILD_ORDER = ["F", "B", "S", "C", "G", "M", "I", "K", "X", "P", "L", "H"]
MILL_CELL = (15, 3)

LAYOUT = """
    #######################
    #wwww#BBBBBG#~~~~~#sss#
    #wwww#BBBBBG#~~~~~#sss#
    #wwww#SddddC#~~M~~#sss#
    #wwww#SddddC#~~~~~#sss#
    #wwww#SddddC#ppppp#sss#
    #wwww#SFFFdC#ppppp#sss#
    #wwww#SFFFd##ppppp#sss#
    #######################
    #gggg#cccccc#ggggg#bbb#
    #IIgg#cccccc#ggggg#bbb#
    #IIgg#KKKKXX#PPPPg#bbb#
    =======================
    #LLLL#ggoogg#HHHgg#www#
    #gggg#ggoogg#HHHgg#www#
    #ssss#gggggg#ggggg#www#
    #######################
"""

HEIGHTS = """
    .......................
    ......222225...........
    ......222224...........
    ......1....1...6.......
    ......1....1...........
    ......1....1...........
    ......1222.1...........
    ......1222.............
    .......................
    .......................
    .33....................
    .33...222211.5222......
    .......................
    .2222........222.......
    .............222.......
    .......................
    .......................
"""

FARMLAND = "minecraft:farmland[moisture=7]"
WATER = "minecraft:water"
PATH = "minecraft:dirt_path"
# crop: (what grows, furrow axis: rows run along x or z)
FIELDS = {
    "w": ("wheat", "z"), "p": ("pumpkin", "x"), "s": ("sunflower", "z"),
    "c": ("carrots", "x"), "b": ("beetroots", "z"),
}

LANE = dict(
    floor={1: "minecraft:grass_block", 2: "minecraft:coarse_dirt",
           3: "minecraft:dirt_path", 4: "minecraft:coarse_dirt"},
    joint={1: None}, over=None, post=None,
    medallion="minecraft:coarse_dirt", centre="minecraft:coarse_dirt")

FIELD = dict(                  # ploughed by fields() after the template
    floor={1: "minecraft:dirt_path", 2: "minecraft:coarse_dirt",
           3: "minecraft:coarse_dirt", 4: "minecraft:coarse_dirt"},
    joint={1: None}, over=None, post=None,
    medallion="minecraft:coarse_dirt", centre="minecraft:coarse_dirt")

ORCHARD = dict(
    floor={1: "minecraft:grass_block", 2: "minecraft:grass_block",
           3: "minecraft:grass_block", 4: "minecraft:grass_block"},
    joint={1: None}, over=None, post=None,
    medallion="minecraft:grass_block", centre="minecraft:grass_block")

YARD = dict(
    floor={1: "minecraft:packed_mud", 2: "minecraft:packed_mud",
           3: "minecraft:coarse_dirt", 4: "minecraft:packed_mud"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:packed_mud", centre="minecraft:shroomlight")

STREET = dict(
    floor={1: "minecraft:mossy_cobblestone", 2: "minecraft:cobblestone",
           3: "minecraft:cobblestone", 4: "minecraft:andesite"},
    joint={1: "minecraft:shroomlight"}, over=None, post=None,
    medallion="minecraft:cobblestone", centre="minecraft:shroomlight")

# the farmhouse: a stone ground storey, a whitewashed half-timbered one above, a slate roof
FARMHOUSE = dict(
    frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:dark_oak_log",
    floor="minecraft:spruce_planks", wall="minecraft:cobblestone",
    wall_mix={"minecraft:mossy_cobblestone": 0.25}, wall_upper="minecraft:calcite",
    glass="create:framed_glass",
    row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
    roof="minecraft:deepslate_tile_stairs", roof_slab="minecraft:deepslate_tile_slab",
    roof_full="minecraft:deepslate_tiles", sill="minecraft:spruce_slab",
    capital="minecraft:spruce_planks", light="minecraft:shroomlight",
    hang="minecraft:lantern", door="minecraft:spruce_door",
    parapet="minecraft:spruce_fence", flight="minecraft:spruce_stairs",
    plinth="minecraft:mossy_cobblestone", bed="minecraft:moss_block", plant="minecraft:azalea",
    accent="minecraft:dark_oak_log", trim="minecraft:dark_oak_stairs",
    shutter="minecraft:spruce_trapdoor")

BARN = dict(
    FARMHOUSE, frame="minecraft:stripped_birch_log", beam="minecraft:stripped_birch_log",
    quoin="minecraft:stripped_birch_log", wall="minecraft:mangrove_planks",
    wall_mix=None, wall_upper="minecraft:mangrove_planks",
    floor="minecraft:spruce_planks", row="minecraft:birch_stairs",
    coping="minecraft:birch_stairs", roof="minecraft:dark_oak_stairs",
    roof_slab="minecraft:dark_oak_slab", roof_full="minecraft:dark_oak_planks",
    sill="minecraft:birch_slab", door=None, accent="minecraft:stripped_birch_log",
    trim="minecraft:birch_stairs", shutter="minecraft:birch_trapdoor", plinth=None)

STABLES = dict(BARN, door="minecraft:dark_oak_door")

HAY_BARN = dict(
    BARN, frame="minecraft:dark_oak_log", beam="minecraft:dark_oak_log",
    quoin="minecraft:dark_oak_log", wall="minecraft:oak_planks",
    wall_upper="minecraft:oak_planks", row="minecraft:dark_oak_stairs",
    coping="minecraft:dark_oak_stairs", accent="minecraft:dark_oak_log",
    trim="minecraft:dark_oak_stairs", sill="minecraft:dark_oak_slab",
    shutter=None)

GRANARY = dict(
    FARMHOUSE, frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:stone_bricks", wall="minecraft:stone_bricks",
    wall_upper="minecraft:stone_bricks",
    wall_mix={"minecraft:mossy_stone_bricks": 0.12},
    wall_upper_mix={"minecraft:mossy_stone_bricks": 0.12},
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:spruce_stairs", roof_slab="minecraft:spruce_slab",
    roof_full="minecraft:spruce_planks",
    accent="minecraft:spruce_planks", trim="minecraft:spruce_stairs", plinth=None,
    door="minecraft:spruce_door", finial="minecraft:lantern")

MILL = dict(
    FARMHOUSE, wall="minecraft:calcite", wall_mix=None,
    row="minecraft:dark_oak_stairs", coping="minecraft:dark_oak_stairs",
    roof="minecraft:dark_oak_stairs", roof_slab="minecraft:dark_oak_slab",
    roof_full="minecraft:dark_oak_planks", sill="minecraft:dark_oak_slab",
    accent="minecraft:dark_oak_log", trim="minecraft:dark_oak_stairs",
    door="minecraft:dark_oak_door", shutter=None, plinth="minecraft:cobblestone")

INN = dict(
    FARMHOUSE, frame="minecraft:spruce_log", beam="minecraft:spruce_log",
    quoin="minecraft:stripped_spruce_log", wall="minecraft:bricks", wall_mix=None,
    wall_upper="minecraft:bricks", row="minecraft:spruce_stairs",
    coping="minecraft:spruce_stairs", roof="minecraft:spruce_stairs",
    roof_slab="minecraft:spruce_slab", roof_full="minecraft:spruce_planks",
    accent="minecraft:stripped_spruce_log", trim="minecraft:spruce_stairs",
    rail="minecraft:spruce_fence", balcony="minecraft:spruce_slab",
    shutter=None, plinth="minecraft:stone_bricks")

TERRACE_N = dict(
    FARMHOUSE, frame="minecraft:oak_log", beam="minecraft:oak_log",
    quoin="minecraft:stripped_oak_log", wall="minecraft:mud_bricks", wall_mix=None,
    wall_upper="minecraft:mud_bricks", row="minecraft:oak_stairs",
    coping="minecraft:oak_stairs", roof="minecraft:spruce_stairs",
    roof_slab="minecraft:spruce_slab", roof_full="minecraft:spruce_planks",
    accent="minecraft:oak_log", trim="minecraft:oak_stairs", sill="minecraft:oak_slab",
    door="minecraft:oak_door", shutter="minecraft:oak_trapdoor",
    plinth="minecraft:packed_mud")

TERRACE_S = dict(
    FARMHOUSE, frame="minecraft:stripped_spruce_log", beam="minecraft:stripped_spruce_log",
    quoin="minecraft:stripped_spruce_log", wall="minecraft:birch_planks", wall_mix=None,
    wall_upper="minecraft:birch_planks", row="minecraft:spruce_stairs",
    coping="minecraft:spruce_stairs", roof="minecraft:dark_oak_stairs",
    roof_slab="minecraft:dark_oak_slab", roof_full="minecraft:dark_oak_planks",
    accent="minecraft:stripped_spruce_log", trim="minecraft:spruce_stairs",
    door="minecraft:spruce_door", shutter="minecraft:spruce_trapdoor",
    plinth="minecraft:cobblestone")

SMITHY = dict(
    FARMHOUSE, frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:stone_bricks", wall="minecraft:cobblestone",
    wall_mix={"minecraft:mossy_cobblestone": 0.1}, wall_upper="minecraft:cobblestone",
    row="minecraft:stone_brick_stairs", coping="minecraft:stone_brick_stairs",
    roof="minecraft:cobblestone_stairs", roof_slab="minecraft:cobblestone_slab",
    roof_full="minecraft:cobblestone", accent="minecraft:stone_bricks",
    trim="minecraft:stone_brick_stairs", sill="minecraft:stone_brick_slab",
    door="minecraft:spruce_door", shutter=None, plinth=None)

CHAPEL = dict(
    FARMHOUSE, frame="minecraft:stone_bricks", beam="minecraft:stone_bricks",
    quoin="minecraft:stone_bricks", wall="minecraft:calcite", wall_mix=None,
    wall_upper="minecraft:calcite", row="minecraft:stone_brick_stairs",
    coping="minecraft:stone_brick_stairs", accent="minecraft:stone_bricks",
    trim="minecraft:stone_brick_stairs", sill="minecraft:stone_brick_slab",
    door="minecraft:dark_oak_door", shutter=None, plinth="minecraft:stone_bricks",
    finial="minecraft:lantern")

DECOR = dict(
    pot=["minecraft:potted_red_tulip", "minecraft:potted_oxeye_daisy",
         "minecraft:potted_cornflower", "minecraft:potted_fern"],
    planter="minecraft:rooted_dirt",
    flower=["minecraft:dandelion", "minecraft:poppy", "minecraft:oxeye_daisy",
            "minecraft:cornflower", "minecraft:grass", "minecraft:grass"],
    seat="minecraft:spruce_stairs",
    goods=["minecraft:hay_block", "minecraft:hay_block", "minecraft:barrel",
           "minecraft:composter", "minecraft:pumpkin"],
    logs="minecraft:oak_log",
    bush=["minecraft:oak_leaves", "minecraft:flowering_azalea_leaves"],
    post="minecraft:spruce_fence", lamp="minecraft:lantern",
    awning=["minecraft:red_wool", "minecraft:white_wool"],
    trunk="minecraft:oak_log", crown=["minecraft:oak_leaves", "minecraft:flowering_azalea_leaves"],
    basin="minecraft:cobblestone_wall")


def fields(p: Plan) -> dict:
    """Plough every field cell: farmland in furrows along the field's axis, a water channel
    on each cell row's axis, a dirt-path border where the field meets anything else, and
    the crop on top.  Only road blocks are touched; props standing in a field go."""
    rng = random.Random(NAME)
    cell = {}
    for (x, y, z), o in p.owner.items():
        if y == 0 and o == "road":
            ch = p.grid.get((x // 8, z // 8))
            if ch in FIELDS:
                cell[(x, z)] = ch
    for q in [q for q in p.blocks if q[1] >= 1 and p.owner.get(q) == "road"
              and (q[0], q[2]) in cell]:
        del p.blocks[q]
        p.owner.pop(q, None)

    def put(q, s, who="road"):
        p.blocks[q] = s
        p.owner[q] = who

    n = {"farmland": 0, "water": 0, "path": 0, "crop": 0}
    for (x, z), ch in cell.items():
        crop, axis = FIELDS[ch]
        border = any(cell.get((x + dx, z + dz)) != ch
                     for dx in (-1, 0, 1) for dz in (-1, 0, 1))
        if border:
            put((x, 0, z), PATH)
            n["path"] += 1
            continue
        across = z if axis == "x" else x          # furrows run along `axis`
        along = x if axis == "x" else z
        if across % 8 == 4 and crop != "sunflower":
            put((x, 0, z), WATER)
            n["water"] += 1
            continue
        if crop == "sunflower":
            put((x, 0, z), "minecraft:grass_block[snowy=false]")
            if across % 2 == 0:
                put((x, 1, z), "minecraft:sunflower[half=lower]")
                put((x, 2, z), "minecraft:sunflower[half=upper]")
                n["crop"] += 1
            continue
        put((x, 0, z), FARMLAND)
        n["farmland"] += 1
        if crop == "pumpkin":
            if across % 2:
                continue                           # a bare furrow between the vines
            if along % 3 == 0:
                face = "east" if axis == "x" else "south"
                put((x, 1, z), f"minecraft:attached_pumpkin_stem[facing={face}]")
            elif along % 3 == 1:
                put((x, 0, z), "minecraft:coarse_dirt")
                put((x, 1, z), "minecraft:pumpkin")
            n["crop"] += 1
        else:
            age = 3 if crop == "beetroots" else 7
            if rng.random() < 0.08:
                age -= 1                           # a few not quite ripe
            put((x, 1, z), f"minecraft:{crop}[age={age}]")
            n["crop"] += 1
    return n


def pond(p: Plan) -> dict:
    """The duck pond: water over the 'o' cells, two blocks in from any other ground and
    running across the plane between two pond cells, lily pads on some of it, sugar cane
    at two outer corners."""
    rng = random.Random(NAME + "pond")
    n = {"water": 0, "lily": 0, "cane": 0}
    cells = set(p.cells_of("o"))
    cols = set()
    for (cx, cz) in cells:
        lo_x = 0 if (cx - 1, cz) in cells else 2
        hi_x = 8 if (cx + 1, cz) in cells else 6
        lo_z = 0 if (cx, cz - 1) in cells else 2
        hi_z = 8 if (cx, cz + 1) in cells else 6
        cols |= {(cx * 8 + dx, cz * 8 + dz) for dx in range(lo_x, hi_x + 1)
                 for dz in range(lo_z, hi_z + 1)}
    xs = [x for x, _ in cols]
    zs = [z for _, z in cols]
    canes = {(min(xs), min(zs)), (max(xs), max(zs))}
    for (x, z) in sorted(cols):
        for y in range(1, 7):
            if p.owner.get((x, y, z)) == "road":
                p.blocks.pop((x, y, z), None)
                p.owner.pop((x, y, z), None)
        if (x, z) in canes:
            p.blocks[(x, 0, z)] = "minecraft:grass_block[snowy=false]"
            for y in (1, 2):
                p.blocks[(x, y, z)] = "minecraft:sugar_cane"
                p.owner[(x, y, z)] = "road"
            n["cane"] += 1
            continue
        p.blocks[(x, 0, z)] = WATER
        n["water"] += 1
        if rng.random() < 0.2:
            p.blocks[(x, 1, z)] = "minecraft:lily_pad"
            p.owner[(x, 1, z)] = "road"
            n["lily"] += 1
    return n


CAMPFIRE = "minecraft:campfire[facing=north,lit=true,signal_fire=false,waterlogged=false]"


def chimney(*stacks):
    """finish= : a chimney stack in each gable wall at the ridge, three above the roof's
    top, a lit campfire in the pot.  stacks: (x, z, ridge_y, block) in plan coordinates."""
    def run(b):
        for (x, z, top, blk) in stacks:
            y0 = max(u[1] for u in b.units) * 8 + 1
            for y in range(y0, top + 3):
                b.put((x, y, z), blk)
            b.put((x, top + 3, z), CAMPFIRE)
    return run


def sails(b):
    """finish= for the windmill: four sails in an X on the south face of the top storey —
    a stripped-spruce stock on each diagonal, white wool cloth either side of it."""
    cx, cz = MILL_CELL
    top = max(u[1] for u in b.units)
    hx, hy, zf = cx * 8 + 4, top * 8 + 4, cz * 8 + 8
    hub = "minecraft:stripped_spruce_log[axis=z]"
    for d in (1, 2):
        b.put((hx, hy, zf + d), hub)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):     # the stocks' boss round the hub
        b.put((hx + dx, hy + dy, zf + 2), "minecraft:stripped_spruce_log[axis=z]")
    for sx in (-1, 1):
        for sy in (-1, 1):
            for t in range(1, 11):
                b.put((hx + sx * t, hy + sy * t, zf + 2), "minecraft:stripped_spruce_log[axis=z]")
                if t >= 2:
                    b.put((hx + sx * t, hy + sy * (t - 1), zf + 2), "minecraft:white_wool")
                    b.put((hx + sx * (t - 1), hy + sy * t, zf + 2), "minecraft:white_wool")


def plan() -> Plan:
    p = Plan(NAME, origin=(0, 62, 0), pieces=False)  # floor y % 8 == 6; one facade per template (pre-#150)
    p.map(LAYOUT)
    p.road("#", blocks=LANE)
    p.road("=", blocks=STREET)
    p.road("d", blocks=YARD)
    p.road("~", blocks=ORCHARD)
    p.road("g", blocks=ORCHARD)
    p.road("o", blocks=ORCHARD)
    for ch in FIELDS:
        p.road(ch, blocks=FIELD)
    common = dict(storeys=HEIGHTS, portal=True)
    # the farmstead
    p.building("F", "cottage", blocks=FARMHOUSE, doors=[(8, 7, "S"), (8, 6, "N")],
               facade_ground="framed", facade="timber", facade_top="timber",
               piers="dense", roof="gable", roof_rise=8,
               finish=chimney((7 * 8, 56, 16 + 8, "minecraft:cobblestone"),
                              (10 * 8, 56, 16 + 8, "minecraft:cobblestone")), **common)
    p.building("B", "workshop", blocks=BARN, doors=[(8, 2, "S"), (8, 1, "N")], door_width=3,
               facade_ground="framed", facade="louvred", facade_end="diaper",
               facade_blind="diaper", piers="dense", roof="gambrel", roof_steep=5,
               roof_rise=14, **common)
    p.building("S", "cottage", blocks=STABLES, doors=[(6, 4, "W"), (6, 6, "W"), (6, 5, "E")],
               facade_ground="framed", piers="dense", roof="gable", roof_rise=6, **common)
    p.building("C", "cottage", blocks=STABLES, doors=[(11, 4, "W"), (11, 5, "E")],
               facade_ground="framed", piers="dense", roof="gable", roof_rise=6, **common)
    p.building("G", "tower", blocks=GRANARY, doors=[(11, 1, "E"), (11, 2, "E")],
               facade_ground="blind", facade="blind", facade_top="oculus", roof_rise=8,
               piers="2x2", **common)
    p.building("M", "tower", blocks=MILL, doors=[(*MILL_CELL, "S")], facade_ground="framed",
               facade="framed", facade_top="framed", roof_rise=6, piers="2x2",
               finish=sails, **common)
    # the village
    p.building("I", "townhouse", blocks=INN, doors=[(1, 11, "S")],
               facade_ground="framed", facade=["bay", "balcony"], facade_top="twin",
               roof="mansard", roof_steep=3, **common)
    p.building("K", "cottage", blocks=TERRACE_N, doors=[(6, 11, "S"), (8, 11, "S")],
               facade_ground="framed", facade="timber", facade_top="timber",
               piers="dense", roof="gable", roof_rise=6, **common)
    p.building("X", "workshop", blocks=SMITHY, doors=[(10, 11, "S")], door_width=3,
               facade_ground="arched", facade="arched", facade_top="arched", piers="dense",
               roof="gable", roof_rise=5,
               finish=chimney((12 * 8, 92, 8 + 5, "minecraft:cobblestone")), **common)
    p.building("P", "chapel", blocks=CHAPEL, doors=[(15, 11, "S")],
               facade_end="oculus", facade_at={(13, 11, 3): "oculus", (13, 11, 4): "oculus"},
               roof="gable", roof_rise=8, **common)
    p.building("L", "cottage", blocks=TERRACE_S, doors=[(2, 13, "N"), (4, 13, "N")],
               facade_ground="french", facade="framed", facade_top="framed",
               piers="dense", roof="gable", roof_rise=6, **common)
    p.building("H", "workshop", blocks=HAY_BARN, doors=[(14, 13, "N")], door_width=3,
               facade_ground="framed", facade="louvred", facade_top="louvred",
               piers="dense", roof="gambrel", roof_steep=4, roof_rise=12, **common)
    p.decor(DECOR, density=0.6, yards="~g",     # a farm: no fountains, no market stalls
            kinds=["pots", "planter", "bench", "crates", "woodpile", "bush", "lamp", "flowers",
                   "tree"], variety="order")
    p.build()
    p.fields = fields(p)
    p.pond = pond(p)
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
    print("  fields:", p.fields, " pond:", p.pond)
    if p.problems:
        return 1
    if os.environ.get("QC_RENDER") == "1":
        print("render twin:", p.render_twin())
        return 0
    p.save()
    return 0 if p.decode_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
