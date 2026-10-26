"""qc10.py — ten candidate buildings for one 9x9x9 QC cell, rendered side by side.

The one fixed rule is the cell: **9x9x9**, floor at design y 0, walk level y 1, ceiling
y 8 (8-block storey pitch, so a neighbour's floor is this one's ceiling). Everything
else here — wall thickness, where the decoration grows, roofs, overhangs, glazing —
is free, because the nine components are house style, not geometry.

Design frame: the cell is x 0..8, y 0..8, z 0..8. Decoration grows *outward*; the
interior void is x/z 1..7, y 1..7.

    QC_DESIGN=3 python3 vision/vision.py build --script builds/qc10.py
"""
from __future__ import annotations

import os

DESIGNS = {}


def design(fn):
    DESIGNS[fn.__name__] = fn
    return fn


# --- primitives -------------------------------------------------------------

def put(b, x, y, z, s):
    b[(x, y, z)] = s


def box(b, x0, x1, y0, y1, z0, z1, s):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                b[(x, y, z)] = s


def clear(b, x0, x1, y0, y1, z0, z1):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                b.pop((x, y, z), None)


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


def pad(b, top="minecraft:grass_block[snowy=false]", under="minecraft:dirt"):
    """An 11x11 ground pad so the cell reads as standing on something."""
    box(b, -1, 9, -1, -1, -1, 9, under)
    box(b, -1, 9, 0, 0, -1, 9, top)


def shell(b, m, y0=1, y1=7, ring=None):
    """The one-block wall on the boundary plane (x0/x8 or z0/z8), y0..y1."""
    for x in range(9):
        for z in range(9):
            if x in (0, 8) or z in (0, 8):
                if ring and (x, z) not in ring:
                    continue
                for y in range(y0, y1 + 1):
                    b[(x, y, z)] = m["wall"]


def floor(b, m, y=0, s=None, x0=0, x1=8, z0=0, z1=8):
    box(b, x0, x1, y, y, z0, z1, s or m["floor"])


def ceiling(b, m, y=8, s=None, x0=0, x1=8, z0=0, z1=8):
    box(b, x0, x1, y, y, z0, z1, s or m["ceil"])


def corners(b, m, y0=0, y1=8):
    for (x, z) in ((0, 0), (0, 8), (8, 0), (8, 8)):
        for y in range(y0, y1 + 1):
            b[(x, y, z)] = m["pillar"]


def quoins(b, m, y0=0, y1=7, out=1):
    """The corner grows outward as an L-quoin (both edges plus the diagonal cube).

    The diagonal alone is a block that touches nothing on a face — it reads as a
    detached post in the render and would float in the game.
    """
    for (x, z, dx, dz) in ((0, 0, -1, -1), (0, 8, -1, 1), (8, 0, 1, -1), (8, 8, 1, 1)):
        for (cx, cz) in ((x + dx, z), (x, z + dz), (x + dx, z + dz)):
            for y in range(y0, y1 + 1):
                b[(cx, y, cz)] = m["pillar"]


def cornice(b, m, y=8, out=1, corners_as="accent"):
    """A stair lip riding one block outward at the ceiling plane, all four sides."""
    s_n = stair(m["cornice"], "north")
    s_s = stair(m["cornice"], "south")
    s_w = stair(m["cornice"], "west")
    s_e = stair(m["cornice"], "east")
    for i in range(9):
        b[(i, y, -out)] = s_n
        b[(i, y, 8 + out)] = s_s
        b[(-out, y, i)] = s_w
        b[(8 + out, y, i)] = s_e
    for (x, z) in ((-out, -out), (-out, 8 + out), (8 + out, -out), (8 + out, 8 + out)):
        b[(x, y, z)] = m[corners_as]


def windows(b, m, sides=("north", "east", "south", "west"), y0=3, y1=6,
            span=((3, 5),), glass=None):
    """Punch glazing into the wall plane: `span` is a list of (a, b) runs."""
    g = glass or m["glass"]
    for side in sides:
        for (a, bb) in span:
            for i in range(a, bb + 1):
                for y in range(y0, y1 + 1):
                    if side == "north":
                        b[(i, y, 0)] = g
                    elif side == "south":
                        b[(i, y, 8)] = g
                    elif side == "west":
                        b[(0, y, i)] = g
                    else:
                        b[(8, y, i)] = g


def mullions(b, m, y0=3, y1=6, sides=("north", "east", "south", "west")):
    """Thin frame posts in the glazing, on the wall plane."""
    for side in sides:
        for i in (2, 6):
            for y in range(y0, y1 + 1):
                if side == "north":
                    b[(i, y, 0)] = m["accent"]
                elif side == "south":
                    b[(i, y, 8)] = m["accent"]
                elif side == "west":
                    b[(0, y, i)] = m["accent"]
                else:
                    b[(8, y, i)] = m["accent"]


def doorway(b, m, side="south", x0=4, x1=4, y0=1, y1=2, mat=None):
    mat = mat or m["door"]
    face = {"south": "south", "north": "north", "east": "east", "west": "west"}[side]
    for i in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if side == "south":
                b[(i, y, 8)] = door(mat, face) if y == y0 else door_top(mat, face)
            elif side == "north":
                b[(i, y, 0)] = door(mat, face) if y == y0 else door_top(mat, face)
            elif side == "west":
                b[(0, y, i)] = door(mat, face) if y == y0 else door_top(mat, face)
            else:
                b[(8, y, i)] = door(mat, face) if y == y0 else door_top(mat, face)
    # a step outside a south door so it reads as an entrance
    if side == "south":
        box(b, x0, x1, 0, 0, 9, 9, m["accent"])


def hip(b, m, y=9, x0=-1, x1=9, z0=-1, z1=9, step=1):
    """Hipped roof: courses inset on all four sides, so every corner shows a slope.

    `step` blocks of inset per block of rise: 1 is a 45-degree pitch, 2 a shallow one.
    """
    s_n, s_s = stair(m["roof"], "north"), stair(m["roof"], "south")
    s_w, s_e = stair(m["roof"], "west"), stair(m["roof"], "east")
    sl = slab(m["roof_slab"])
    i = 0
    while x0 + step * i <= x1 - step * i and z0 + step * i <= z1 - step * i:
        xa, xb, za, zb = x0 + step * i, x1 - step * i, z0 + step * i, z1 - step * i
        ya = y + i
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if z == za:
                    b[(x, ya, z)] = s_s
                elif z == zb:
                    b[(x, ya, z)] = s_n
                elif x == xa:
                    b[(x, ya, z)] = s_e
                elif x == xb:
                    b[(x, ya, z)] = s_w
                else:
                    b[(x, ya, z)] = sl
        i += 1
    return y + i - 1


def pyramid(b, m, y=8, x0=-1, x1=9, z0=-1, z1=9):
    """Square pyramid roof, four stair slopes, slab core."""
    s_n, s_s = stair(m["roof"], "north"), stair(m["roof"], "south")
    s_w, s_e = stair(m["roof"], "west"), stair(m["roof"], "east")
    sl = slab(m["roof_slab"])
    i = 0
    while x0 + i <= x1 - i and z0 + i <= z1 - i:
        xa, xb, za, zb = x0 + i, x1 - i, z0 + i, z1 - i
        ya = y + i
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if z == za:
                    b[(x, ya, z)] = s_s
                elif z == zb:
                    b[(x, ya, z)] = s_n
                elif x == xa:
                    b[(x, ya, z)] = s_e
                elif x == xb:
                    b[(x, ya, z)] = s_w
                else:
                    b[(x, ya, z)] = sl
        i += 1
    return y + i - 1


def chimney(b, m, x=6, z=2, y=9, top=13, s="minecraft:bricks"):
    for y in range(y, top + 1):
        b[(x, y, z)] = s
    b[(x, top, z)] = "minecraft:campfire[lit=true,signal_fire=false,facing=north,waterlogged=false]"


def planters(b, m, y=1, sides=("south",)):  # oak-trapdoor shutters under a window
    td = "minecraft:oak_trapdoor[facing={f},half=top,open=false,powered=false,waterlogged=false]"
    for side in sides:
        for i in (2, 3, 4, 5, 6):
            if side == "south":
                b[(i, y, 9)] = td.format(f="north")
                if i in (3, 4, 5):
                    b[(i, y + 1, 9)] = "minecraft:poppy"
            elif side == "north":
                b[(i, y, -1)] = td.format(f="south")
            elif side == "west":
                b[(-1, y, i)] = td.format(f="east")
            else:
                b[(9, y, i)] = td.format(f="west")


def wall_lamp(b, m, y=7, sides=("north", "east", "south", "west")):
    """One light per wall face, one block under the ceiling, centred."""
    for side in sides:
        if side == "south":
            b[(4, y, 7)] = m["light"]
        elif side == "north":
            b[(4, y, 1)] = m["light"]
        elif side == "west":
            b[(1, y, 4)] = m["light"]
        else:
            b[(7, y, 4)] = m["light"]


# --- 1. the house-style cottage --------------------------------------------

@design
def cottage():
    """Deepslate + spruce, pitched spruce roof, chimney, trapdoor window boxes."""
    m = dict(floor="minecraft:spruce_planks", ceil="minecraft:spruce_planks",
             wall="minecraft:deepslate_tiles", pillar="minecraft:spruce_log[axis=y]",
             cornice="minecraft:spruce", roof="minecraft:spruce",
             roof_slab="minecraft:spruce", accent="minecraft:chiseled_deepslate",
             glass="create:framed_glass", light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:spruce")
    b = {}
    pad(b)
    floor(b, m)
    shell(b, m, 1, 7)
    corners(b, m)
    quoins(b, m, 0, 7)
    windows(b, m, ("north", "east", "west"), 3, 6, ((2, 6),))
    windows(b, m, ("south",), 3, 6, ((1, 2), (6, 7)))
    doorway(b, m, "south", 4, 4, 1, 2)
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    # window boxes under the two south windows only: the door stays clear
    td = "minecraft:oak_trapdoor[facing=north,half=top,open=false,powered=false,waterlogged=false]"
    for i in (1, 2, 6, 7):
        b[(i, 1, 9)] = td
    for i in (1, 2, 6, 7):
        b[(i, 2, 9)] = "minecraft:poppy"
    chimney(b, m, 6, 2, 9, 12)
    hip(b, m, 9, -1, 9, -1, 9, step=1)
    wall_lamp(b, m, 7)
    return b


# --- 2. pale quartz gallery -------------------------------------------------

@design
def gallery():
    """Quartz and jacaranda: a full-storey glazed curtain wall, flat roof, stair cornice."""
    m = dict(floor="minecraft:smooth_quartz", ceil="minecraft:smooth_quartz",
             wall="minecraft:quartz_block", pillar="minecraft:quartz_pillar[axis=y]",
             cornice="minecraft:quartz", roof="minecraft:quartz",
             roof_slab="minecraft:quartz", accent="minecraft:chiseled_quartz_block",
             glass="create:framed_glass", light="minecraft:sea_lantern",
             door="minecraft:birch")
    b = {}
    pad(b, "minecraft:grass_block[snowy=false]", "minecraft:dirt")
    floor(b, m)
    shell(b, m, 1, 7)
    corners(b, m)
    quoins(b, m, 0, 7, 1)
    windows(b, m, ("north", "east", "south", "west"), 1, 7, ((2, 6),))
    mullions(b, m, 1, 7, ("north", "east", "south", "west"))
    doorway(b, m, "south", 4, 4, 1, 2)
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    # parapet + flat roof, one course of glass under the lip
    box(b, -1, 9, 9, 9, -1, 9, "minecraft:smooth_quartz")
    for x in (0, 8):
        for z in range(0, 9):
            b[(x, 10, z)] = m["accent"]
    for z in (0, 8):
        for x in range(0, 9):
            b[(x, 10, z)] = m["accent"]
    for (x, z) in ((0, 0), (0, 8), (8, 0), (8, 8)):
        b[(x, 10, z)] = m["pillar"]
    # jacaranda railing along the roof edge
    rail = "minecraft:dark_oak_fence[east=false,north=false,south=false,west=false,waterlogged=false]"
    for i in range(1, 8):
        b[(i, 11, 0)] = rail
        b[(i, 11, 8)] = rail
        b[(0, 11, i)] = rail
        b[(8, 11, i)] = rail
    # sea lantern set into the ceiling centre
    box(b, 3, 5, 8, 8, 3, 5, m["light"])
    wall_lamp(b, m, 5)
    return b


# --- 3. timber watchtower ---------------------------------------------------

@design
def watchtower():
    """White-render and oak frame, tall slotted windows, pyramid roof, hanging lamp."""
    m = dict(floor="minecraft:oak_planks", ceil="minecraft:dark_oak_planks",
             wall="minecraft:white_terracotta", pillar="minecraft:oak_log[axis=y]",
             cornice="minecraft:dark_oak", roof="minecraft:dark_oak",
             roof_slab="minecraft:dark_oak", accent="minecraft:polished_granite",
             glass="minecraft:glass", light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:dark_oak")
    b = {}
    pad(b)
    # stone footing, then the timber frame running the full storey
    box(b, 0, 8, 0, 0, 0, 8, "minecraft:stone_bricks")
    shell(b, m, 1, 7)
    corners(b, m, 0, 8)
    # exposed frame beams on every face, mid-height and at the top
    for i in range(1, 8):
        b[(i, 4, 0)] = m["pillar"]
        b[(i, 4, 8)] = m["pillar"]
        b[(0, 4, i)] = m["pillar"]
        b[(8, 4, i)] = m["pillar"]
    quoins(b, m, 0, 7, 1)
    # slotted windows: two tall slots per face
    for side in ("north", "east", "south", "west"):
        for a in ((2, 3), (5, 6)):
            windows(b, m, (side,), 2, 7, (a,), glass="minecraft:glass")
    doorway(b, m, "south", 4, 4, 1, 2)
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    hip(b, m, 9, -1, 9, -1, 9, step=2)
    # hanging lamp under the roof, seen from outside through the top slots
    b[(4, 7, 4)] = "minecraft:chain[axis=y,waterlogged=false]"
    b[(4, 6, 4)] = "minecraft:lantern[hanging=true,waterlogged=false]"
    return b


# --- 4. blackstone forge ----------------------------------------------------

@design
def forge():
    """Blackstone, gilded trim, glowing windows, a brick stack with a live campfire."""
    m = dict(floor="minecraft:polished_blackstone", ceil="minecraft:polished_blackstone",
             wall="minecraft:polished_blackstone_bricks", pillar="minecraft:polished_blackstone[axis=y]",
             cornice="minecraft:blackstone", roof="minecraft:blackstone",
             roof_slab="minecraft:blackstone", accent="minecraft:gilded_blackstone",
             glass="minecraft:orange_stained_glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:crimson")
    b = {}
    pad(b, "minecraft:coarse_dirt", "minecraft:stone")
    floor(b, m)
    shell(b, m, 1, 7)
    corners(b, m)
    quoins(b, m, 0, 7, 1)
    # every window glows: the forge is lit from inside
    windows(b, m, ("north", "east", "west"), 3, 5, ((2, 3), (5, 6)))
    windows(b, m, ("south",), 3, 5, ((1, 2), (6, 7)))
    doorway(b, m, "south", 4, 4, 1, 2)
    # ember course: magma blocks set into the base ring, outside the wall
    for i in (2, 3, 5, 6):
        b[(i, 0, 9)] = "minecraft:magma_block"
        b[(i, 0, -1)] = "minecraft:magma_block"
        b[(9, 0, i)] = "minecraft:magma_block"
        b[(-1, 0, i)] = "minecraft:magma_block"
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    box(b, -1, 9, 9, 9, -1, 9, "minecraft:smooth_basalt")
    box(b, 0, 8, 10, 10, 0, 8, m["accent"])
    box(b, 1, 7, 11, 11, 1, 7, "minecraft:polished_blackstone")
    chimney(b, m, 6, 2, 12, 14, "minecraft:polished_blackstone_bricks")
    chimney(b, m, 2, 7, 12, 13, "minecraft:bricks")
    # shroomlight set into the ceiling as the heat glow
    box(b, 3, 5, 8, 8, 3, 5, "minecraft:shroomlight")
    wall_lamp(b, m, 6)
    return b


# --- 5. modern pavilion -----------------------------------------------------

@design
def pavilion():
    """White concrete and glass, a floating flat slab, a reflecting pool out front."""
    m = dict(floor="minecraft:smooth_quartz", ceil="minecraft:white_concrete",
             wall="minecraft:white_concrete", pillar="minecraft:smooth_quartz",
             cornice="minecraft:white_concrete", roof="minecraft:white_concrete",
             roof_slab="minecraft:white_concrete", accent="minecraft:polished_diorite",
             glass="create:framed_glass", light="minecraft:sea_lantern",
             door="minecraft:oak")
    b = {}
    pad(b, "minecraft:grass_block[snowy=false]", "minecraft:dirt")
    floor(b, m, 0, "minecraft:smooth_stone")
    shell(b, m, 1, 7)
    corners(b, m)
    windows(b, m, ("north", "east", "south", "west"), 1, 7, ((1, 7),))
    for side in ("north", "east", "south", "west"):
        mullions(b, m, 1, 7, (side,))
    # a solid end wall, so the glass box has one heavy plane
    for y in range(1, 8):
        for i in range(0, 9):
            b[(0, y, i)] = m["pillar"]
    doorway(b, m, "south", 4, 4, 1, 2)
    # the roof slab overhangs two blocks on every side
    box(b, -2, 10, 8, 8, -2, 10, m["roof"])
    box(b, -2, 10, 9, 9, -2, 10, slab("minecraft:smooth_quartz"))
    box(b, 3, 5, 8, 8, 3, 5, m["light"])
    # reflecting pool on the south terrace
    box(b, 1, 7, 0, 0, 10, 12, "minecraft:smooth_stone")
    box(b, 2, 6, 0, 0, 11, 11, "minecraft:water[level=0]")
    return b


# --- 6. sandstone academy ---------------------------------------------------

@design
def academy():
    """Cut sandstone, arched windows, a deep stair cornice, flat roof garden."""
    m = dict(floor="minecraft:cut_sandstone", ceil="minecraft:smooth_sandstone",
             wall="minecraft:sandstone", pillar="minecraft:chiseled_sandstone",
             cornice="minecraft:sandstone", roof="minecraft:sandstone",
             roof_slab="minecraft:smooth_sandstone", accent="minecraft:red_sandstone",
             glass="minecraft:light_blue_stained_glass",
             light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:dark_oak")
    b = {}
    pad(b, "minecraft:sand", "minecraft:sandstone")
    floor(b, m)
    shell(b, m, 1, 7)
    corners(b, m)
    quoins(b, m, 0, 7, 1)
    # three arched windows per face: 3 wide, arched top from stairs
    for side in ("north", "east", "south", "west"):
        windows(b, m, (side,), 2, 5, ((2, 3), (5, 6)))
        for a in (2, 3, 5, 6):
            if side == "north":
                b[(a, 6, 1)] = m["accent"]
            elif side == "south":
                b[(a, 6, 7)] = m["accent"]
            elif side == "west":
                b[(1, 6, a)] = m["accent"]
            else:
                b[(7, 6, a)] = m["accent"]
    doorway(b, m, "south", 4, 4, 1, 2)
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    box(b, -1, 9, 9, 9, -1, 9, m["roof_slab"].split("[")[0])
    # roof garden: soil, moss and a railing
    box(b, 1, 7, 9, 9, 1, 7, "minecraft:moss_block")
    for (x, z) in ((2, 2), (3, 3), (5, 5), (6, 2), (2, 6)):
        b[(x, 10, z)] = "minecraft:azalea_leaves[persistent=true,distance=7,waterlogged=false]"
    rail = "minecraft:sandstone_wall[east=none,north=none,south=none,west=none,up=true,waterlogged=false]"
    for i in range(0, 9):
        b[(i, 10, 0)] = rail
        b[(i, 10, 8)] = rail
        b[(0, 10, i)] = rail
        b[(8, 10, i)] = rail
    wall_lamp(b, m, 7)
    return b


# --- 7. prismarine lighthouse ----------------------------------------------

@design
def lighthouse():
    """Octagonal prismarine shaft, a lit band, a small glazed lamp room and a cap."""
    m = dict(floor="minecraft:dark_prismarine", ceil="minecraft:prismarine_bricks",
             wall="minecraft:prismarine_bricks", pillar="minecraft:dark_prismarine",
             cornice="minecraft:prismarine", roof="minecraft:dark_prismarine",
             roof_slab="minecraft:dark_prismarine", accent="minecraft:prismarine_bricks",
             glass="minecraft:light_blue_stained_glass", light="minecraft:sea_lantern",
             door="minecraft:iron")
    b = {}
    pad(b, "minecraft:sand", "minecraft:sandstone")
    floor(b, m, 0, "minecraft:dark_prismarine")
    ring9 = {(x, z) for x in range(9) for z in range(9)
             if (x in (0, 8) or z in (0, 8)) and not (x in (0, 8) and z in (0, 8))}
    shell(b, m, 1, 7, ring9)
    # the stripe: a lit course round the whole shaft at walk+2
    for (x, z) in ring9:
        b[(x, 3, z)] = m["light"]
    # slit windows above it
    for (x, z) in ring9:
        if z == 0 or z == 8 or x == 0 or x == 8:
            for y in (5, 6):
                if (x, z) in ((2, 0), (6, 0), (2, 8), (6, 8), (0, 4), (8, 4)):
                    b[(x, y, z)] = m["glass"]
    doorway(b, m, "south", 4, 4, 1, 2)
    # deck, lamp room, cap
    box(b, 0, 8, 8, 8, 0, 8, m["pillar"])
    for (x, z) in ((2, 2), (2, 6), (6, 2), (6, 6)):
        for y in (9, 10):
            b[(x, y, z)] = m["pillar"]
    for x in range(3, 6):
        for z in range(3, 6):
            if x in (3, 5) or z in (3, 5):
                for y in (9, 10):
                    b[(x, y, z)] = "minecraft:light_blue_stained_glass"
    b[(4, 9, 4)] = m["light"]
    b[(4, 10, 4)] = "minecraft:lantern[hanging=true,waterlogged=false]"
    box(b, 1, 7, 11, 11, 1, 7, m["roof"])
    hip(b, m, 12, 1, 7, 1, 7, step=1)
    return b


# --- 8. stilt hut -----------------------------------------------------------

@design
def stilt_hut():
    """Six posts, a deck two blocks up, a small cabin, a south balcony and a shallow roof."""
    m = dict(floor="minecraft:spruce_planks", ceil="minecraft:spruce_planks",
             wall="minecraft:spruce_planks", pillar="minecraft:stripped_spruce_log[axis=y]",
             cornice="minecraft:dark_oak", roof="minecraft:dark_oak",
             roof_slab="minecraft:dark_oak", accent="minecraft:stripped_spruce_log[axis=x]",
             glass="minecraft:glass", light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:spruce")
    b = {}
    pad(b)
    for (x, z) in ((1, 1), (1, 7), (7, 1), (7, 7), (4, 1), (4, 7)):
        b[(x, 1, z)] = "minecraft:stone_bricks"
        for y in range(2, 4):
            b[(x, y, z)] = m["pillar"]
    # the deck sits at walk level, and it is proud on two sides so the posts show
    box(b, 0, 8, 3, 3, 0, 8, m["floor"])
    box(b, 0, 8, 3, 3, 9, 10, m["floor"])
    box(b, -1, 0, 3, 3, 0, 8, m["floor"])
    box(b, -1, 0, 3, 3, 9, 10, m["floor"])
    # the cabin: four courses of wall only, so the posts below stay visible
    for x in range(9):
        for z in range(9):
            if x in (0, 8) or z in (0, 8):
                for y in range(4, 8):
                    b[(x, y, z)] = m["wall"]
    corners(b, m, 4, 8)
    for i in range(1, 8):
        b[(i, 6, 0)] = m["accent"]
        b[(i, 6, 8)] = m["accent"]
        b[(0, 6, i)] = m["accent"]
        b[(8, 6, i)] = m["accent"]
    windows(b, m, ("north", "east", "west"), 5, 6, ((2, 3), (5, 6)))
    windows(b, m, ("south",), 5, 6, ((1, 2),), glass="minecraft:glass")
    for y in (4, 5):
        b[(4, y, 8)] = door(m["door"], "south") if y == 4 else door_top(m["door"], "south")
    rail = "minecraft:spruce_fence[east=false,north=false,south=false,west=false,waterlogged=false]"
    for i in range(0, 9):
        b[(i, 4, 10)] = rail
        b[(-1, 4, i)] = rail
        b[(-2, 4, i)] = rail
    b[(-2, 4, 9)] = rail
    b[(-2, 4, 10)] = rail
    lad = "minecraft:ladder[facing=south,waterlogged=false]"
    for y in (1, 2):
        b[(4, y, 10)] = lad
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    hip(b, m, 9, -1, 9, -1, 9, step=2)
    wall_lamp(b, m, 7)
    b[(4, 7, 4)] = "minecraft:chain[axis=y,waterlogged=false]"
    b[(4, 6, 4)] = "minecraft:lantern[hanging=true,waterlogged=false]"
    return b


# --- 9. brick townhouse -----------------------------------------------------

@design
def townhouse():
    """Red brick, granite banding, oxidised copper roof, a bay window and chimney."""
    m = dict(floor="minecraft:dark_oak_planks", ceil="minecraft:dark_oak_planks",
             wall="minecraft:bricks", pillar="minecraft:polished_granite",
             cornice="minecraft:brick", roof="minecraft:oxidized_cut_copper",
             roof_slab="minecraft:oxidized_cut_copper", accent="minecraft:polished_diorite",
             glass="minecraft:glass", light="minecraft:lantern[hanging=false,waterlogged=false]",
             door="minecraft:dark_oak")
    b = {}
    pad(b, "minecraft:dirt_path", "minecraft:dirt")
    floor(b, m)
    shell(b, m, 1, 7)
    corners(b, m)
    quoins(b, m, 0, 7, 1)
    # granite string course at walk+4
    for i in range(1, 8):
        b[(i, 4, 0)] = m["accent"]
        b[(i, 4, 8)] = m["accent"]
        b[(0, 4, i)] = m["accent"]
        b[(8, 4, i)] = m["accent"]
    windows(b, m, ("north", "east", "west"), 1, 3, ((2, 3), (5, 6)))
    windows(b, m, ("north", "east", "west"), 5, 7, ((2, 3), (5, 6)))
    windows(b, m, ("south",), 5, 7, ((1, 2), (6, 7)))
    doorway(b, m, "south", 4, 4, 1, 2)
    # bay window: a glass box growing two blocks out of the south face
    box(b, 3, 5, 1, 4, 9, 10, "create:framed_glass")
    box(b, 3, 5, 5, 5, 9, 10, m["accent"])
    box(b, 2, 6, 0, 0, 9, 10, m["accent"])
    b[(3, 0, 10)] = m["pillar"]
    b[(5, 0, 10)] = m["pillar"]
    ceiling(b, m, 8)
    cornice(b, m, 8, 1)
    hip(b, m, 9, -1, 9, -1, 9, step=2)
    chimney(b, m, 2, 3, 11, 13)
    wall_lamp(b, m, 6)
    return b


# --- 10. greenhouse / farm cell --------------------------------------------

@design
def greenhouse():
    """Stone knee wall, clear glazing to the eaves, glazed ridge roof, four crop beds."""
    m = dict(floor="minecraft:stone_bricks", ceil="create:framed_glass",
             wall="minecraft:stone_bricks", pillar="minecraft:polished_andesite",
             cornice="minecraft:stone_brick", roof="create:framed_glass",
             roof_slab="minecraft:stone_brick", accent="minecraft:polished_andesite",
             glass="create:framed_glass", light="minecraft:sea_lantern",
             door="minecraft:oak")
    b = {}
    pad(b, "minecraft:grass_block[snowy=false]", "minecraft:dirt")
    floor(b, m)
    # a solid stone base, then a glazed clerestory band under the eaves
    shell(b, m, 1, 4)
    for x in range(9):
        for z in range(9):
            if x in (0, 8) or z in (0, 8):
                for y in range(5, 8):
                    b[(x, y, z)] = m["glass"]
    corners(b, m, 0, 8)
    for i in range(1, 8):
        for y in range(5, 8):
            if i in (2, 6):
                b[(i, y, 0)] = m["accent"]
                b[(i, y, 8)] = m["accent"]
                b[(0, y, i)] = m["accent"]
                b[(8, y, i)] = m["accent"]
    # glazed roof with an andesite ridge: a lantern, not a lid
    box(b, -1, 9, 8, 8, -1, 9, m["glass"])
    for (x, z) in ((-1, -1), (-1, 9), (9, -1), (9, 9)):
        b[(x, 8, z)] = m["accent"]
    box(b, 1, 7, 9, 9, 3, 5, m["glass"])
    box(b, 1, 7, 10, 10, 4, 4, m["accent"])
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
    for y in (1, 2):
        b[(4, y, 8)] = door(m["door"], "south") if y == 1 else door_top(m["door"], "south")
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
