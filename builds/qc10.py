"""qc10.py — ten candidate buildings for one 9x9x9 QC cell, v2 after review.

The cell is fixed and nothing else is: **9x9x9**, floor at design y 0, walk level y 1,
ceiling y 8 (8-block storey pitch). Decoration grows outward; the interior void is
x/z 1..7, y 1..7.

What v2 changed, against the review of v1:

* **No outward corner columns.** The diagonal quoin at (-1,-1) and the L around it are
  gone. The corner cell is plain wall material, so the wall plane runs round the corner
  instead of ending in a fat post, and the roof's own corners are cut (chamfered), which
  is what makes the silhouette read round. Vertical piers are **in the wall plane** at
  the two bay lines of each face — dense in-plane piers are wanted, protruding ones are not.
* **Pavement couples the building to the ground.** The ring outside the footprint is
  built paving at floor level, not grass, with a threshold stair and a path off the door.
* **The roof is one block proud of the coping.** The coping is a stair course *in* the
  wall plane at y8; the roof's eave sits at y9 one block further out, so wall / coping /
  roof read as three planes instead of one thick edge.
* **Room height 3 + 1 + 3** where the storey is not used at its full 7 (design 8).

    QC_DESIGN=3 python3 vision/vision.py build --script builds/qc10.py
"""
from __future__ import annotations

import os

DESIGNS = {}


def design(fn):
    DESIGNS[fn.__name__] = fn
    return fn


# --- primitives -------------------------------------------------------------

def box(b, x0, x1, y0, y1, z0, z1, s):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                b[(x, y, z)] = s


def stair(mat, facing, half="bottom", shape="straight"):
    name = mat.split(":")[-1]
    return (f"minecraft:{name}_stairs[facing={facing},half={half},"
            f"shape={shape},waterlogged=false]")


def slab(mat, kind="bottom"):
    name = mat.split(":")[-1]
    return f"minecraft:{name}_slab[type={kind},waterlogged=false]"


def door(mat, facing, hinge="left"):
    name = mat.split(":")[-1]
    return (f"minecraft:{name}_door[facing={facing},half=lower,hinge={hinge},"
            f"open=false,powered=false]")


def door_top(mat, facing, hinge="left"):
    name = mat.split(":")[-1]
    return (f"minecraft:{name}_door[facing={facing},half=upper,hinge={hinge},"
            f"open=false,powered=false]")


# --- the plan ---------------------------------------------------------------

def ring(x0=0, x1=8, z0=0, z1=8):
    """The boundary-plane cells of a square plan."""
    return [(x, z) for x in range(x0, x1 + 1) for z in range(z0, z1 + 1)
            if x in (x0, x1) or z in (z0, z1)]


def shell(b, m, y0=1, y1=7, cells=None, s=None):
    for (x, z) in (cells if cells is not None else ring()):
        for y in range(y0, y1 + 1):
            b[(x, y, z)] = s or m["wall"]


def piers(b, m, y0=0, y1=8, bays=(2, 6), corners="normal"):
    """Vertical piers. `corners` picks the corner mass, `bays` the optional face piers.

    normal     four corner cells only, in the wall plane, nothing outside the cell.
    dense      the corner plus one block outward along each of its two edges — three
               cells per corner, no diagonal (the plan the review drew).
    dense2x2   dense plus the outward diagonal, so each corner reads as a solid 2x2.
               Only for a design that wants a heavy cubic frame.
    """
    cols = set()
    for i in bays:
        for z in (0, 8):
            cols.add((i, z))
        for x in (0, 8):
            cols.add((x, i))
    corner_sets = {
        "normal": {(0, 0), (0, 8), (8, 0), (8, 8)},
        "dense": {(-1, 0), (0, -1), (-1, 8), (0, 9), (9, 0), (8, -1), (9, 8), (8, 9)}
                 | {(0, 0), (0, 8), (8, 0), (8, 8)},
        "dense2x2": {(-1, 0), (0, -1), (-1, 8), (0, 9), (9, 0), (8, -1), (9, 8), (8, 9),
                     (-1, -1), (-1, 9), (9, -1), (9, 9)}
                    | {(0, 0), (0, 8), (8, 0), (8, 8)},
    }
    if corners:
        cols |= corner_sets[corners]
    for (x, z) in cols:
        # an extruded corner stops under the coping so it cannot poke through the eave
        top = y1 if (0 <= x <= 8 and 0 <= z <= 8) else y1 - 1
        for y in range(y0, top + 1):
            b[(x, y, z)] = m["pillar"]


def floor(b, m, y=0, s=None):
    box(b, 0, 8, y, y, 0, 8, s or m["floor"])


def ceiling(b, m, y=8, s=None):
    box(b, 0, 8, y, y, 0, 8, s or m["ceil"])


def coping(b, m, y=8, cells=None):
    """A stair course **in the wall plane**: the top of the body, not the roof."""
    for (x, z) in (cells if cells is not None else ring()):
        if z == 0:
            b[(x, y, z)] = stair(m["cornice"], "north")
        elif z == 8:
            b[(x, y, z)] = stair(m["cornice"], "south")
        elif x == 0:
            b[(x, y, z)] = stair(m["cornice"], "west")
        else:
            b[(x, y, z)] = stair(m["cornice"], "east")


def apron(b, m, paving, door_side="south", door_at=4, path=3, paving_stair=None):
    """Paving outside the footprint at floor level, plus a threshold and a path."""
    for (x, z) in ring(-1, 9, -1, 9):
        if 0 <= x <= 8 and 0 <= z <= 8:
            continue
        b[(x, 0, z)] = paving
        b[(x, -1, z)] = "minecraft:dirt"
    ps = paving_stair or paving
    if door_side == "south":
        b[(door_at, 0, 9)] = stair(ps, "north")
        for d in range(1, path + 1):
            for i in range(door_at - 1, door_at + 2):
                b[(i, 0, 9 + d)] = paving
    elif door_side == "north":
        b[(door_at, 0, -1)] = stair(ps, "south")
        for d in range(1, path + 1):
            for i in range(door_at - 1, door_at + 2):
                b[(i, 0, -1 - d)] = paving
    elif door_side == "west":
        b[(-1, 0, door_at)] = stair(ps, "east")
        for d in range(1, path + 1):
            for i in range(door_at - 1, door_at + 2):
                b[(-1 - d, 0, i)] = paving
    else:
        b[(9, 0, door_at)] = stair(ps, "west")
        for d in range(1, path + 1):
            for i in range(door_at - 1, door_at + 2):
                b[(9 + d, 0, i)] = paving


def doorway(b, m, side="south", at=4, y0=1, y1=2, mat=None, hang=False):
    """An entrance: a framed opening, with the door block left out by default.

    The offline renderer has no door textures (it paints them as a missing-texture
    checker), so the opening is cut and framed instead: jambs either side, nothing in
    the hole. Hang a real door with `hang=True` when the file is meant to carry one.
    """
    mat = mat or m["door"]

    def cell(a, y, s=None):
        if side == "south":
            (b.__setitem__((a, y, 8), s) if s else b.pop((a, y, 8), None))
        elif side == "north":
            (b.__setitem__((a, y, 0), s) if s else b.pop((a, y, 0), None))
        elif side == "west":
            (b.__setitem__((0, y, a), s) if s else b.pop((0, y, a), None))
        else:
            (b.__setitem__((8, y, a), s) if s else b.pop((8, y, a), None))

    for y in range(y0, y1 + 1):
        cell(at, y, None)                      # the opening itself
        jamb = m.get("jamb") or m["pillar"]
        cell(at - 1, y, jamb)                  # jambs either side
        cell(at + 1, y, jamb)
        if hang:
            cell(at, y, door(mat, side) if y == y0 else door_top(mat, side))


def glazing(b, m, side, y0, y1, spans, glass=None):
    g = glass or m["glass"]
    for (a, c) in spans:
        for i in range(a, c + 1):
            for y in range(y0, y1 + 1):
                if side == "north":
                    b[(i, y, 0)] = g
                elif side == "south":
                    b[(i, y, 8)] = g
                elif side == "west":
                    b[(0, y, i)] = g
                else:
                    b[(8, y, i)] = g


def sills(b, m, side, at, y, s=None):
    """A windowsill on the outward face, under a window run."""
    s = s or slab(m["sill"])
    for i in at:
        if side == "south":
            b[(i, y, 9)] = s
        elif side == "north":
            b[(i, y, -1)] = s
        elif side == "west":
            b[(-1, y, i)] = s
        else:
            b[(9, y, i)] = s


def hip(b, m, y=9, x0=-1, x1=9, z0=-1, z1=9, step=1, chamfer=True, fill=None):
    """Hipped roof sitting one block proud of the coping; corners cut so it reads round."""
    s_n, s_s = stair(m["roof"], "north"), stair(m["roof"], "south")
    s_w, s_e = stair(m["roof"], "west"), stair(m["roof"], "east")
    core = fill or slab(m["roof_slab"])
    i = 0
    while x0 + step * i <= x1 - step * i and z0 + step * i <= z1 - step * i:
        xa, xb, za, zb = x0 + step * i, x1 - step * i, z0 + step * i, z1 - step * i
        ya = y + i
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if (chamfer and xb - xa >= 2 and zb - za >= 2
                        and (x, z) in ((xa, za), (xa, zb), (xb, za), (xb, zb))):
                    continue
                if z == za:
                    b[(x, ya, z)] = s_s
                elif z == zb:
                    b[(x, ya, z)] = s_n
                elif x == xa:
                    b[(x, ya, z)] = s_e
                elif x == xb:
                    b[(x, ya, z)] = s_w
                else:
                    b[(x, ya, z)] = core
        i += 1
    return y + i - 1


def gable(b, m, y=9, x0=0, x1=8, z0=-1, z1=9, fill=None, step=1):
    """Pitched roof, ridge along x, gable ends in the wall material.

    `step` blocks of inset per block of rise, as in `hip`.
    """
    s_n, s_s = stair(m["roof"], "north"), stair(m["roof"], "south")
    core = fill or slab(m["roof_slab"])
    ends = m["roof_end"]
    i = 0
    while z0 + step * i <= z1 - step * i:
        zl, zr, yy = z0 + step * i, z1 - step * i, y + i
        for x in range(x0, x1 + 1):
            for z in range(zl, zr + 1):
                if x in (x0, x1):
                    b[(x, yy, z)] = ends
                elif z == zl:
                    b[(x, yy, z)] = s_s
                elif z == zr:
                    b[(x, yy, z)] = s_n
                else:
                    b[(x, yy, z)] = core
        i += 1
    return y + i - 1


def chimney(b, m, x, z, y, top, s="minecraft:bricks"):
    for yy in range(y, top + 1):
        b[(x, yy, z)] = s
    b[(x, top, z)] = "minecraft:campfire[lit=true,signal_fire=false,facing=north,waterlogged=false]"


def wall_lamp(b, m, y=7, at=4):
    b[(at, y, 7)] = m["light"]
    b[(at, y, 1)] = m["light"]
    b[(1, y, at)] = m["light"]
    b[(7, y, at)] = m["light"]


# --- 1. cottage (main type) -------------------------------------------------

@design
def cottage():
    """Deepslate + spruce: plain corners, in-plane frame, windowsills, hip roof."""
    m = dict(floor="minecraft:spruce_planks", ceil="minecraft:spruce_planks",
             wall="minecraft:deepslate_tiles", pillar="minecraft:spruce_log[axis=y]",
             cornice="minecraft:spruce", roof="minecraft:spruce",
             roof_slab="minecraft:spruce", roof_end="minecraft:deepslate_tiles",
             sill="minecraft:spruce", accent="minecraft:chiseled_deepslate",
             glass="create:framed_glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:spruce")
    b = {}
    apron(b, m, "minecraft:stone_bricks", "south", 4, paving_stair="minecraft:stone_brick")
    floor(b, m)
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, bays=(), corners="normal")
    for side in ("north", "east", "west"):
        glazing(b, m, side, 3, 5, ((3, 5),))
        sills(b, m, side, (3, 4, 5), 2)
    glazing(b, m, "south", 3, 5, ((3, 5),))
    sills(b, m, "south", (3, 5), 2)
    doorway(b, m, "south", 4, 1, 2)
    ceiling(b, m, 8)
    coping(b, m, 8)
    chimney(b, m, 6, 3, 9, 14)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    wall_lamp(b, m, 7)
    return b


# --- 2. quartz gallery (main type) -----------------------------------------

@design
def gallery():
    """Quartz piers and a glazed curtain wall, stair coping, pale hip roof."""
    m = dict(floor="minecraft:smooth_quartz", ceil="minecraft:smooth_quartz",
             wall="minecraft:quartz_bricks", pillar="minecraft:quartz_pillar[axis=y]",
             cornice="minecraft:quartz", roof="minecraft:smooth_quartz",
             roof_slab="minecraft:smooth_quartz", roof_end="minecraft:chiseled_quartz_block",
             sill="minecraft:quartz", accent="minecraft:chiseled_quartz_block",
             glass="create:framed_glass", light="minecraft:sea_lantern",
             door="minecraft:birch")
    b = {}
    apron(b, m, "minecraft:polished_andesite", "south", 4)
    floor(b, m)
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, bays=(), corners="dense")
    for side in ("north", "east", "west"):
        glazing(b, m, side, 1, 6, ((3, 5),))
    glazing(b, m, "south", 3, 6, ((3, 5),))
    doorway(b, m, "south", 4, 1, 2)
    ceiling(b, m, 8)
    box(b, 3, 5, 8, 8, 3, 5, m["light"])
    coping(b, m, 8)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    return b


# --- 3. timber watchtower (main type) --------------------------------------

@design
def watchtower():
    """White render in an oak frame, dense in-plane piers, dark-oak hip roof."""
    m = dict(floor="minecraft:oak_planks", ceil="minecraft:dark_oak_planks",
             wall="minecraft:white_terracotta", pillar="minecraft:oak_log[axis=y]",
             cornice="minecraft:dark_oak", roof="minecraft:dark_oak",
             roof_slab="minecraft:dark_oak", roof_end="minecraft:white_terracotta",
             sill="minecraft:dark_oak", accent="minecraft:polished_granite",
             glass="minecraft:glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:dark_oak")
    b = {}
    apron(b, m, "minecraft:andesite", "south", 4)
    floor(b, m, 0, "minecraft:stone_bricks")
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, bays=(), corners="dense")
    # a beam course carried across every face, between the two window bands
    for i in range(1, 8):
        b[(i, 4, 0)] = m["pillar"]
        b[(i, 4, 8)] = m["pillar"]
        b[(0, 4, i)] = m["pillar"]
        b[(8, 4, i)] = m["pillar"]
    for side in ("north", "east", "west"):
        glazing(b, m, side, 2, 3, ((3, 5),))
        glazing(b, m, side, 5, 6, ((3, 5),))
    glazing(b, m, "south", 2, 3, ((3, 5),))
    glazing(b, m, "south", 5, 6, ((3, 5),))
    doorway(b, m, "south", 4, 1, 2)
    ceiling(b, m, 8)
    wall_lamp(b, m, 7)
    b[(4, 7, 4)] = "minecraft:chain[axis=y,waterlogged=false]"
    b[(4, 6, 4)] = "minecraft:lantern[hanging=true,waterlogged=false]"
    coping(b, m, 8)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    return b


# --- 4. blackstone forge (main type) ---------------------------------------

@design
def forge():
    """Blackstone with gilded trim, glowing windows, hip roof, two stacks."""
    m = dict(floor="minecraft:polished_blackstone", ceil="minecraft:polished_blackstone",
             wall="minecraft:polished_blackstone_bricks",
             pillar="minecraft:basalt[axis=y]",
             cornice="minecraft:blackstone", roof="minecraft:blackstone",
             roof_slab="minecraft:blackstone", roof_end="minecraft:polished_blackstone_bricks",
             sill="minecraft:blackstone", accent="minecraft:gilded_blackstone",
             glass="minecraft:orange_stained_glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:crimson")
    b = {}
    apron(b, m, "minecraft:cobbled_deepslate", "south", 4)
    floor(b, m)
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, bays=(), corners="normal")
    for side in ("north", "east", "west"):
        glazing(b, m, side, 3, 5, ((3, 5),))
        sills(b, m, side, (3, 4, 5), 2)
    glazing(b, m, "south", 3, 5, ((3, 5),))
    sills(b, m, "south", (3, 5), 2)
    doorway(b, m, "south", 4, 1, 2)
    for i in (1, 2, 6, 7):                     # kept clear of the door path (x 3..5)
        b[(i, 0, 9)] = "minecraft:magma_block"
        b[(i, 0, 10)] = "minecraft:magma_block"
        b[(i, 0, -1)] = "minecraft:magma_block"
    ceiling(b, m, 8)
    box(b, 3, 5, 8, 8, 3, 5, "minecraft:shroomlight")
    coping(b, m, 8)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    chimney(b, m, 6, 2, 10, 13, "minecraft:polished_blackstone_bricks")
    chimney(b, m, 2, 6, 10, 13, "minecraft:bricks")
    wall_lamp(b, m, 7)
    return b


# --- 5. modern pavilion (unique roof) --------------------------------------

@design
def pavilion():
    """White concrete and glass under a floating slab; pool on the terrace."""
    m = dict(floor="minecraft:smooth_quartz", ceil="minecraft:white_concrete",
             wall="minecraft:white_concrete", pillar="minecraft:smooth_quartz",
             cornice="minecraft:white_concrete", roof="minecraft:white_concrete",
             roof_slab="minecraft:smooth_quartz", roof_end="minecraft:white_concrete",
             sill="minecraft:smooth_quartz", accent="minecraft:polished_diorite",
             glass="create:framed_glass", light="minecraft:sea_lantern",
             door="minecraft:oak")
    b = {}
    apron(b, m, "minecraft:smooth_stone", "south", 4, paving_stair="minecraft:stone")
    floor(b, m, 0, "minecraft:smooth_stone")
    shell(b, m, 1, 7)
    piers(b, m, 0, 8)
    for side in ("north", "east", "south", "west"):
        glazing(b, m, side, 1, 7, ((3, 5),))
        glazing(b, m, side, 1, 7, ((1, 1), (7, 7)))
    for y in range(1, 8):
        for i in range(0, 9):
            b[(0, y, i)] = m["pillar"]
    doorway(b, m, "south", 4, 1, 2)
    ceiling(b, m, 8)
    box(b, 3, 5, 8, 8, 3, 5, m["light"])
    # the unique part: a slab two blocks proud on every side, with a thin fascia
    box(b, -2, 10, 9, 9, -2, 10, m["roof"])
    for (x, z) in ring(-2, 10, -2, 10):
        b[(x, 10, z)] = m["accent"]
    box(b, 1, 7, 0, 0, 10, 12, "minecraft:polished_andesite")
    box(b, 2, 6, -1, -1, 11, 11, "minecraft:smooth_stone")
    box(b, 2, 6, 0, 0, 11, 11, "minecraft:water[level=0]")
    return b


# --- 6. sandstone academy (the strongest of round one) ---------------------

@design
def academy():
    """Cut sandstone, arched windows, deep coping, moss roof garden. Cubic, no chamfer."""
    m = dict(floor="minecraft:cut_sandstone", ceil="minecraft:smooth_sandstone",
             wall="minecraft:sandstone", pillar="minecraft:red_sandstone",
             cornice="minecraft:sandstone", roof="minecraft:sandstone",
             roof_slab="minecraft:smooth_sandstone", roof_end="minecraft:red_sandstone",
             sill="minecraft:cut_sandstone", accent="minecraft:red_sandstone",
             glass="minecraft:light_blue_stained_glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:dark_oak")
    b = {}
    apron(b, m, "minecraft:cut_sandstone", "south", 4, paving_stair="minecraft:sandstone")
    floor(b, m)
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, bays=(), corners="dense2x2")
    for side in ("north", "east", "west"):
        glazing(b, m, side, 3, 5, ((3, 5),))
        sills(b, m, side, (3, 4, 5), 2)
    glazing(b, m, "south", 3, 5, ((3, 5),))
    sills(b, m, "south", (3, 5), 2)
    doorway(b, m, "south", 4, 1, 2)
    ceiling(b, m, 8)
    coping(b, m, 8)
    box(b, -1, 9, 9, 9, -1, 9, "minecraft:smooth_sandstone")
    box(b, 1, 7, 9, 9, 1, 7, "minecraft:moss_block")
    for (x, z) in ((2, 2), (3, 3), (5, 5), (6, 2), (2, 6)):
        b[(x, 10, z)] = "minecraft:azalea_leaves[persistent=true,distance=7,waterlogged=false]"
    # a real parapet: solid course plus a slab coping (a wall ring reads as a picket of posts)
    for i in range(0, 9):
        for (x, z) in ((i, 0), (i, 8), (0, i), (8, i)):
            b[(x, 10, z)] = "minecraft:sandstone"
            b[(x, 11, z)] = slab("minecraft:sandstone")
    wall_lamp(b, m, 7)
    return b


# --- 7. prismarine lighthouse (unique) -------------------------------------

@design
def lighthouse():
    """Octagonal prismarine shaft with in-plane ribs, slit windows, lit crown, lantern room."""
    m = dict(floor="minecraft:dark_prismarine", ceil="minecraft:prismarine_bricks",
             wall="minecraft:prismarine_bricks", pillar="minecraft:dark_prismarine",
             cornice="minecraft:prismarine", roof="minecraft:dark_prismarine",
             roof_slab="minecraft:dark_prismarine", roof_end="minecraft:prismarine_bricks",
             sill="minecraft:prismarine", accent="minecraft:prismarine_bricks",
             glass="minecraft:light_blue_stained_glass", light="minecraft:sea_lantern",
             door="minecraft:iron")
    b = {}
    apron(b, m, "minecraft:prismarine_bricks", "south", 4,
          paving_stair="minecraft:prismarine_brick")
    floor(b, m, 0, "minecraft:dark_prismarine")
    oct9 = [(x, z) for (x, z) in ring() if (x, z) not in ((0, 0), (0, 8), (8, 0), (8, 8))]
    shell(b, m, 1, 7, oct9)
    # ribs on the eight vertices, in the wall plane: no bare-pillar tower
    for (x, z) in ((0, 1), (1, 0), (0, 7), (7, 0), (8, 1), (1, 8), (8, 7), (7, 8)):
        for y in range(0, 9):
            b[(x, y, z)] = m["pillar"]
    # one slit window centred on each face, and the lit crown under the coping
    for (x, z) in ((4, 0), (4, 8), (0, 4), (8, 4)):
        for y in (3, 4, 5):
            b[(x, y, z)] = m["glass"]
    for (x, z) in oct9:
        b[(x, 7, z)] = m["light"]
    doorway(b, m, "south", 4, 1, 2)
    # the roof plate follows the octagon, so no square deck round the lantern
    for (x, z) in oct9:
        b[(x, 8, z)] = m["cornice"]
    ceiling(b, m, 8)
    for (x, z) in ((0, 0), (0, 8), (8, 0), (8, 8)):
        b.pop((x, 8, z), None)
    coping(b, m, 8, oct9)
    # lantern room: 5x5 ring of glass with four posts, its own floor at y8
    for y in (9, 10):
        for x in range(2, 7):
            for z in range(2, 7):
                if x in (2, 6) or z in (2, 6):
                    b[(x, y, z)] = m["glass"]
    for (x, z) in ((2, 2), (2, 6), (6, 2), (6, 6)):
        for y in (9, 10):
            b[(x, y, z)] = m["pillar"]
    b[(4, 9, 4)] = m["light"]
    b[(4, 10, 4)] = "minecraft:lantern[hanging=true,waterlogged=false]"
    # the cap overhangs the lantern room by one block on every side
    box(b, 1, 7, 11, 11, 1, 7, m["roof"])
    hip(b, m, 12, 1, 7, 1, 7, step=2)
    return b


# --- 8. two-storey shop (3 + floor + 3) ------------------------------------

@design
def shop():
    """Two 3-high halves inside the one cell: mezzanine floor, ladder, shop front."""
    m = dict(floor="minecraft:oak_planks", ceil="minecraft:oak_planks",
             wall="minecraft:smooth_stone", pillar="minecraft:stripped_oak_log[axis=y]",
             cornice="minecraft:oak", roof="minecraft:oak",
             roof_slab="minecraft:oak", roof_end="minecraft:smooth_stone",
             sill="minecraft:oak", accent="minecraft:polished_granite",
             glass="create:framed_glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:oak")
    b = {}
    apron(b, m, "minecraft:stone_bricks", "south", 4, paving_stair="minecraft:stone_brick")
    floor(b, m)
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, corners="normal")
    # the split: lower half y1..3, mezzanine floor y4, upper half y5..7
    box(b, 0, 8, 4, 4, 0, 8, m["ceil"])
    lad = "minecraft:ladder[facing=north,waterlogged=false]"
    for y in (1, 2, 3, 4):
        b[(1, y, 1)] = lad          # climbs from the shop floor through the mezzanine
    for (x, z) in ((1, 1), (2, 1)):
        b.pop((x, 4, z), None)      # the landing opening beside the ladder head
    for side in ("north", "east", "west"):
        glazing(b, m, side, 3, 4, ((3, 5),))
        glazing(b, m, side, 5, 6, ((3, 5),))
        sills(b, m, side, (3, 4, 5), 2)
    glazing(b, m, "south", 3, 4, ((3, 5),))
    glazing(b, m, "south", 5, 6, ((3, 5),))
    sills(b, m, "south", (3, 5), 2)
    doorway(b, m, "south", 4, 1, 2)
    ceiling(b, m, 8)
    wall_lamp(b, m, 6)
    coping(b, m, 8)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    return b


# --- 9. brick townhouse (main type) ----------------------------------------

@design
def townhouse():
    """Brick with granite banding, copper hip roof, glazed bay, chimney."""
    m = dict(floor="minecraft:dark_oak_planks", ceil="minecraft:dark_oak_planks",
             wall="minecraft:bricks", pillar="minecraft:polished_granite",
             cornice="minecraft:brick", roof="minecraft:oxidized_cut_copper",
             roof_slab="minecraft:oxidized_cut_copper", roof_end="minecraft:bricks",
             sill="minecraft:polished_granite", accent="minecraft:polished_diorite",
             glass="minecraft:glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:dark_oak")
    b = {}
    apron(b, m, "minecraft:stone_bricks", "south", 4, paving_stair="minecraft:stone_brick")
    floor(b, m)
    shell(b, m, 1, 7)
    piers(b, m, 0, 8, bays=(), corners="normal")
    for i in range(1, 8):
        b[(i, 4, 0)] = m["accent"]
        b[(i, 4, 8)] = m["accent"]
        b[(0, 4, i)] = m["accent"]
        b[(8, 4, i)] = m["accent"]
    for side in ("north", "east", "west"):
        glazing(b, m, side, 2, 3, ((3, 5),))
        glazing(b, m, side, 5, 7, ((3, 5),))
        sills(b, m, side, (3, 4, 5), 1)
    glazing(b, m, "south", 5, 7, ((3, 5),))
    doorway(b, m, "south", 4, 1, 2)
    # bay window: a glazed box growing two blocks out of the east face, clear of the door
    box(b, 9, 10, 1, 4, 3, 5, "create:framed_glass")
    box(b, 9, 10, 5, 5, 3, 5, m["accent"])
    box(b, 9, 10, 0, 0, 2, 6, m["accent"])
    b[(10, 0, 3)] = m["pillar"]
    b[(10, 0, 5)] = m["pillar"]
    ceiling(b, m, 8)
    coping(b, m, 8)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    chimney(b, m, 4, 3, 11, 15)
    wall_lamp(b, m, 6)
    return b


# --- 10. greenhouse / orangery (unique) ------------------------------------

@design
def greenhouse():
    """Stone base, glazed walls, glazed gable roof in a stone-brick frame."""
    m = dict(floor="minecraft:stone_bricks", ceil="create:framed_glass",
             wall="minecraft:stone_bricks", pillar="minecraft:polished_andesite",
             cornice="minecraft:stone_brick", roof="minecraft:stone_brick",
             roof_slab="minecraft:stone_brick", roof_end="minecraft:stone_bricks",
             sill="minecraft:stone_brick", accent="minecraft:polished_andesite",
             glass="create:framed_glass", light="minecraft:sea_lantern",
             door="minecraft:oak")
    b = {}
    apron(b, m, "minecraft:stone_bricks", "south", 4, paving_stair="minecraft:stone_brick")
    floor(b, m)
    shell(b, m, 1, 3)
    for x in range(9):
        for z in range(9):
            if x in (0, 8) or z in (0, 8):
                for y in range(4, 8):
                    b[(x, y, z)] = m["glass"]
    for (x, z) in ((0, 0), (0, 8), (8, 0), (8, 8),
                   (2, 0), (6, 0), (2, 8), (6, 8), (0, 2), (8, 2), (0, 6), (8, 6)):
        for y in range(4, 8):
            b[(x, y, z)] = m["accent"]
    # the roof: a real gable, stone-brick stairs on the slope, glass in the field
    box(b, -1, 9, 8, 8, -1, 9, m["glass"])
    gable(b, m, 9, -1, 9, -1, 9, fill="create:framed_glass", step=2)
    for x in range(-1, 10):
        b[(x, 11, 4)] = m["roof_end"]         # a stone ridge instead of a glass slot
    # beds: farmland, water trough down the middle, crops
    box(b, 1, 7, 0, 0, 2, 2, "minecraft:farmland[moisture=7]")
    box(b, 1, 7, 0, 0, 6, 6, "minecraft:farmland[moisture=7]")
    box(b, 1, 7, 0, 0, 4, 4, "minecraft:water[level=0]")
    for x in range(1, 8):
        b[(x, 1, 2)] = "minecraft:wheat[age=7]"
        b[(x, 1, 6)] = "minecraft:carrots[age=7]"
    box(b, 4, 4, 0, 0, 3, 3, "minecraft:stone_bricks")
    b[(4, 1, 3)] = m["light"]
    for (x, z) in ((1, 1), (7, 1), (1, 7), (7, 7)):
        b[(x, 1, z)] = "minecraft:azalea_leaves[persistent=true,distance=7,waterlogged=false]"
        b[(x, 2, z)] = "minecraft:azalea_leaves[persistent=true,distance=7,waterlogged=false]"
    b[(4, 0, 4)] = "minecraft:water[level=0]"
    doorway(b, m, "south", 4, 1, 2)            # framed opening, jambed like the rest
    box(b, 3, 5, 8, 8, 3, 5, m["light"])
    return b


# --- CLI hook ---------------------------------------------------------------

def _chosen():
    n = os.environ.get("QC_DESIGN", "1")
    names = list(DESIGNS)
    if n.isdigit():
        return names[int(n) - 1]
    return n


class _Build:
    def __init__(self, blocks):
        self.blocks = blocks


def build():
    blocks = DESIGNS[_chosen()]()
    xs = [c[0] for c in blocks]
    ys = [c[1] for c in blocks]
    zs = [c[2] for c in blocks]
    print(f"design: {_chosen():<12} blocks {len(blocks):>5}  "
          f"x {min(xs)}..{max(xs)}  y {min(ys)}..{max(ys)}  z {min(zs)}..{max(zs)}")
    return _Build(blocks)


if __name__ == "__main__":
    for i, name in enumerate(DESIGNS, 1):
        os.environ["QC_DESIGN"] = str(i)
        build()
