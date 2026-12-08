"""qcroads_interior.py — ten candidate QC road cells for one 9x9x9 cell, to be rated.

A QC road is the *negative space* of the city: a cell on the same 8-block lattice
whose job is to be empty.  Measured from the user's Othplein world (9 above-ground
storeys, y 62..126) the grammar is:

  * carriageway = the cell's 7-wide free interior at the floor plane (y 0 here);
  * the cell-edge *lines* carry the kerb course, one block up (walk level, y 1),
    7 blocks of kerb per cell separated by a contrasting 1-block pier at the cell
    corner — read straight off the 15-wide crushed-stone street at floor y 102:
    `smooth_stone` pier 1, `rechiseled:stone_small_bricks` x7, pier, x7 ...
  * lights are *set into the fabric*: inlaid in the kerb line / gutter (y0 ring:
    pearlescent_froglight x204, glowstone_small_tiles x430) or high in the wall
    plane (glowstone / sea_lantern at local y6-7).  Zero standing lamp posts.
  * paving families, dominant first: stone_path_connecting, smooth_stone,
    stone_crushed_connecting, white_concrete, stone_squares_connecting,
    gray_concrete, prismarine / dark_prismarine, stone_small_bricks,
    stone_bricks, sheet_metal_block (rail beds), glowstone_small_tiles.
  * a road carries no walls and no ceiling of its own; in this stacked city the
    ceiling is the storey above, so the road cell ends at y7.

Design 1 is the house default; 2-10 vary one axis of it each (cross-section,
surface, structure, lighting) so the review can rank the ideas, not the palette.

    QC_DESIGN=1 QC_FRONTAGE=1 python3 vision/vision.py build --script builds/qcroads.py \
        --yaw SE --ss 2 --paint material --out out/qcroads/01.png
"""
from __future__ import annotations

import os

DESIGNS = {}
NOTES = {}


def design(fn):
    DESIGNS[fn.__name__] = fn
    return fn


# --- measured block ids ------------------------------------------------------
PATH = "rechiseled:stone_path_connecting"
CRUSH = "rechiseled:stone_crushed_connecting"
SMALL = "rechiseled:stone_small_bricks"
SQUARES = "rechiseled:stone_squares_connecting"
WAVES = "rechiseled:stone_waves_connecting"
COBBLE = "rechiseled:cobblestone_brick_paving"
GLOWTILE = "rechiseled:glowstone_small_tiles_connecting"
DARK = "minecraft:dark_prismarine"
PBRICK = "minecraft:prismarine_bricks"
SS = "minecraft:smooth_stone"
SBRICK = "minecraft:stone_bricks"
SBSLAB = "minecraft:stone_brick_slab[type=bottom,waterlogged=false]"
WHITE = "minecraft:white_concrete"
GRAY = "minecraft:gray_concrete"
# the pale kerb light: Othplein sets pearlescent froglight into the kerb ring, but
# that blockstate does not resolve in the offline renderer, and sea_lantern is the
# other light the same kerb rings use — so sea lantern is what both wire and render.
FROG = "minecraft:sea_lantern"
SEA = "minecraft:sea_lantern"
GLOW = "minecraft:glowstone"
SHEET = "architects_palette:sheet_metal_block"
CATWALK = "createdeco:industrial_iron_catwalk[bottom=false,waterlogged=false]"
TRACK = "create:track[shape=xo,turn=false,waterlogged=false]"
WALL_X = "minecraft:stone_brick_wall[up=true,east=low,north=none,south=none,west=low,waterlogged=false]"
CATRAIL = "createdeco:andesite_catwalk_railing[east=true,north=false,south=false,waterlogged=false,west=true]"
LANTERN = "minecraft:lantern[hanging=false,waterlogged=false]"
RAIL_EW = "car:guard_rail[east=true,north=false,south=false,waterlogged=false,west=true]"
ASPHALT = "car:asphalt"
BARS = "create:andesite_bars"
GIRDER_X = "create:metal_girder[axis=x,bottom=false,top=false,waterlogged=false,x=true,z=false]"
PILLAR_Y = "create:limestone_pillar[axis=y,east=false,north=false,south=false,west=false]"
LIMESTONE = "create:polished_cut_limestone"
GRASS = "minecraft:grass_block[snowy=false]"
MOSS = "minecraft:moss_block"
AZALEA = "minecraft:azalea_leaves[persistent=true,distance=7,waterlogged=false]"
OAKLEAF = "minecraft:oak_leaves[persistent=true,distance=7,waterlogged=false]"
ALLIUM = "minecraft:allium"
BLUET = "minecraft:azure_bluet"


def stair(mat, facing):
    return f"minecraft:{mat}_stairs[facing={facing},half=bottom,shape=straight,waterlogged=false]"


def lantern(facing):
    return ("amendments:wall_lantern[attachment=block,facing=" + facing
            + ",light_level=15,lit=true,waterlogged=false]")


# --- primitives --------------------------------------------------------------

class B:
    """A block map that refuses to draw the same cell twice (journaled writes)."""

    def __init__(self):
        self.blocks = {}
        self.twice = []

    def put(self, x, y, z, s, allow=False):
        p = (x, y, z)
        if p in self.blocks and not allow:
            self.twice.append((p, self.blocks[p], s))
        self.blocks[p] = s

    def rect(self, x0, x1, z0, z1, y, s):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                self.put(x, y, z, s)


def floor(b, fn):
    """The floor plane, one material per cell, drawn exactly once."""
    for x in range(9):
        for z in range(9):
            b.put(x, 0, z, fn(x, z))


def kerb_line(b, z, mat=SMALL, pier=SS, light=SEA, light_x=(4,), posts=()):
    """The measured kerb course: pier / 7 kerb / pier, one block up on the line."""
    for x in range(9):
        if x in posts:
            continue
        if x in (0, 8):
            b.put(x, 1, z, pier)
        elif x in light_x:
            b.put(x, 1, z, light)
        else:
            b.put(x, 1, z, mat)
    for x in posts:
        b.put(x, 1, z, pier)


def kerb_line_z(b, x, mat=SMALL, pier=SS, light=SEA, light_z=(4,), posts=()):
    for z in range(9):
        if z in posts:
            continue
        if z in (0, 8):
            b.put(x, 1, z, pier)
        elif z in light_z:
            b.put(x, 1, z, light)
        else:
            b.put(x, 1, z, mat)
    for z in posts:
        b.put(x, 1, z, pier)


def gutter(b, lines, mat=DARK):
    """The dark gutter course one block in from the kerb, in the floor plane."""
    for z in lines:
        for x in range(1, 8):
            b.put(x, 0, z, mat, allow=True)


# --- 1. the house default ----------------------------------------------------

@design
def path_street():
    """7-wide stone-path carriageway, kerb course + corner piers, lights in the kerb."""
    b = B()
    floor(b, lambda x, z: PATH if z not in (0, 8) else PATH)
    gutter(b, (1, 7))
    kerb_line(b, 0, light=FROG)
    kerb_line(b, 8, light=FROG)
    return b


# --- 2. kerb, walk, drive, walk, kerb ---------------------------------------

@design
def sidewalk_street():
    """1-wide raised walk behind the kerb; 5-wide drive.  Lights in the kerb line."""
    b = B()
    floor(b, lambda x, z: SS if z in (0, 8) else PATH)
    kerb_line(b, 0, light=SEA)
    kerb_line(b, 8, light=SEA)
    for z in (1, 7):
        for x in range(1, 8):
            if x in (3, 4, 5):   # a dropped kerb: the crossing point off the walk
                b.put(x, 1, z, stair("stone_brick", "south" if z == 1 else "north"))
            else:
                b.put(x, 1, z, COBBLE)
    return b


# --- 3. median avenue -------------------------------------------------------

@design
def median_avenue():
    """Raised central median with sea lanterns, capped in slab, dual carriageway."""
    b = B()
    floor(b, lambda x, z: SS if z == 4 else PATH)
    gutter(b, (1, 7))
    for x in range(9):
        b.put(x, 1, 4, SS if x in (0, 8) else SMALL)
    for x in range(1, 8):
        b.put(x, 2, 4, SEA if x in (2, 4, 6) else SBSLAB)
    kerb_line(b, 0, light_x=(4,))
    kerb_line(b, 8, light_x=(4,))
    return b


# --- 4. civic plaza ---------------------------------------------------------

@design
def plaza():
    """Flat civic paving: concrete field, dark border, a 3x3 inlay with a light well."""
    b = B()

    def mat(x, z):
        if x in (0, 8) or z in (0, 8):
            return GRAY
        if 3 <= x <= 5 and 3 <= z <= 5:
            return SEA if (x, z) == (4, 4) else SQUARES
        return WHITE

    floor(b, mat)
    for x in (0, 8):
        for z in (0, 8):
            b.put(x, 1, z, PBRICK)
    for (x, z) in ((4, 0), (4, 8), (0, 4), (8, 4)):
        b.put(x, 0, z, SEA, allow=True)
    return b


# --- 5. junction ------------------------------------------------------------

@design
def junction():
    """A crossroads cell: kerb returns break at the four openings, bollards, medallion."""
    b = B()

    def mat(x, z):
        # the gutter of each arm runs into the crossing and stops at the carriageway
        if z in (1, 7) and (1 <= x <= 2 or 6 <= x <= 7):
            return DARK
        if x in (1, 7) and (1 <= z <= 2 or 6 <= z <= 7):
            return DARK
        if 3 <= x <= 5 and 3 <= z <= 5:
            return SQUARES
        return PATH

    floor(b, mat)
    b.put(4, 0, 4, SEA, allow=True)
    for x in range(9):
        for z in range(9):
            if not (x in (0, 8) or z in (0, 8)):
                continue
            corner = x in (0, 8) and z in (0, 8)
            opening = (z in (0, 8) and 3 <= x <= 5) or (x in (0, 8) and 3 <= z <= 5)
            bollard = False      # the corners are the only posts a crossing keeps
            if opening:
                continue
            if corner or bollard:
                b.put(x, 1, z, SS)
    return b


# --- 6. bridge deck --------------------------------------------------------

@design
def bridge():
    """Catwalk deck over a void: girders on the edges, bar railings, corner posts."""
    b = B()
    b.rect(0, 8, 0, 8, 0, CATWALK)
    for z in (0, 8):
        for x in range(9):
            b.put(x, 0, z, GIRDER_X, allow=True)
            b.put(x, 1, z, BARS)
            b.put(x, 2, z, BARS)
    for x in (0, 4, 8):
        for z in (0, 8):
            for y in (1, 2, 3):
                b.put(x, y, z, WALL_X if y == 1 else "minecraft:stone_brick_wall"
                      "[up=true,east=none,north=none,south=none,west=none,waterlogged=false]",
                      allow=True)
    for x in (2, 6):
        for z in (0, 8):
            b.put(x, 1, z, FROG, allow=True)
    return b


# --- 7. rail street --------------------------------------------------------

@design
def rail_street():
    """Industrial bed: sheet metal with a track pair set into it, catwalk edges."""
    b = B()
    floor(b, lambda x, z: CATWALK if z in (0, 8) else SHEET)
    for z in (3, 5):
        for x in range(9):
            b.put(x, 1, z, TRACK)
    for x in (0, 8):
        for z in (0, 8):
            b.put(x, 1, z, SS)
    for z in (0, 8):
        for x in (4,):
            b.put(x, 1, z, FROG)
    for x in (0, 8):
        for z in (2, 6):
            b.put(x, 1, z, FROG)
    return b


# --- 8. asphalt lane -------------------------------------------------------

@design
def asphalt_lane():
    """Vehicle lane: asphalt field, guard rails on both edges, dashed centre line."""
    b = B()

    def mat(x, z):
        if z == 4 and x in (1, 2, 3, 4, 5, 6, 7):
            return WHITE
        return ASPHALT

    floor(b, mat)
    for z in (0, 8):
        for x in range(1, 8):
            b.put(x, 1, z, SEA if x == 4 else RAIL_EW)
        for x in (0, 8):
            b.put(x, 1, z, SS)
    return b


# --- 9. colonnade ----------------------------------------------------------

@design
def colonnade():
    """Open arcade: limestone pillars on both kerb lines, beam at y7 with glowstone inlay."""
    b = B()
    floor(b, lambda x, z: PATH)
    gutter(b, (1, 7), mat=WAVES)
    for z in (0, 8):
        for x in (1, 2, 3, 5, 6, 7):
            b.put(x, 1, z, SMALL)
        for x in (0, 4, 8):
            b.put(x, 1, z, SS)
        for x in (0, 4, 8):
            for y in range(2, 7):
                b.put(x, y, z, PILLAR_Y)
        for x in range(0, 9):
            b.put(x, 7, z, LIMESTONE)
        for x in (2, 6):
            b.put(x, 7, z, GLOW, allow=True)
    return b


# --- 10. garden boulevard --------------------------------------------------

@design
def garden_boulevard():
    """Planted median: grass + clipped hedge + flowers down the middle, walks either side."""
    b = B()

    def mat(x, z):
        if z in (0, 8):
            return SS
        if z in (3, 4, 5):
            return GRASS if (x + z) % 3 else MOSS
        return PATH

    floor(b, mat)
    kerb_line(b, 0, light_x=(2, 6))
    kerb_line(b, 8, light_x=(2, 6))
    # sparse planting, the garden level's own rule: one slab of green, a single
    # flowering plant where it stands clear, the lights set into the bed
    for x in (1, 3, 5, 7):
        b.put(x, 1, 4, ALLIUM if x % 4 == 1 else BLUET)
    for x in (0, 8):                     # the cell-boundary piers
        for z in (3, 4, 5):
            b.put(x, 1, z, SS, allow=True)
        b.put(x, 1, 4, OAKLEAF, allow=True)
    for x in (2, 6):
        b.put(x, 0, 4, SEA, allow=True)
    return b


# --- render-time frontage (never part of the schematic) --------------------

def frontage(b):
    """Two building faces either side, so the render shows a street, not a slab."""
    for z0, z1, face in ((-2, -1, "south"), (9, 10, "north")):
        for x in range(-1, 10):
            for z in range(z0, z1 + 1):
                b.put(x, 0, z, SS, allow=True)
                for y in range(1, 8):
                    b.put(x, y, z, "minecraft:stone_bricks", allow=True)
        for x in (1, 5):
            b.put(x, 6, z1 if z1 > 8 else z0, LANTERN, allow=True)


# --- render-only substitution -------------------------------------------------
# The pack's main paving family is Rechiseled's *connecting* variant, which is drawn
# by the `fusion:connecting` model loader — an added model loader the offline
# renderer cannot evaluate, so it draws a labelled stand-in instead of a surface.
# The schematic keeps the real id; QC_RENDER=1 swaps in a renderable block of the
# same family so the picture shows the design, not a placeholder box.
SUB = {
    # Rechiseled draws *every* variant through its own model layer, and offline that
    # resolves to a slab-like sliver per block (measured: all six paving candidates at
    # 1:1 came out as venetian blinds), so the whole family is substituted in pictures.
    # The schematic keeps the real ids; the picture needs three clearly different
    # textures for carriageway / kerb / pier, all light stone.
    PATH: "minecraft:polished_andesite",
    SMALL: "minecraft:stone_bricks",
    CRUSH: "minecraft:cobblestone",
    SQUARES: "minecraft:stone_bricks",
    WAVES: "minecraft:cobblestone",
    COBBLE: "minecraft:cobblestone",
    GLOWTILE: "minecraft:glowstone",
    # Create's track model is built from element-level rotations, which the renderer
    # declares it does not apply — the rails come out as a scatter of ties. A vanilla
    # rail is flat and reads as a rail, so the picture uses it; the .schem keeps
    # create:track[shape=xo], which is what the world actually lays.
    TRACK: "minecraft:rail[shape=east_west,waterlogged=false]",
}


def substitute(blocks):
    return {p: SUB.get(s, s) for p, s in blocks.items()}


_CLI = None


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
    name = _chosen()
    b = DESIGNS[name]()
    if os.environ.get("QC_FRONTAGE") == "1":
        frontage(b)
    if os.environ.get("QC_RENDER") == "1":
        b.blocks = substitute(b.blocks)
    if b.twice:
        raise SystemExit(f"{name}: {len(b.twice)} cells drawn twice, first {b.twice[0]}")
    ymax = max(y for _, y, _ in b.blocks)
    print(f"design: {name:<18} blocks {len(b.blocks):>5}  "
          f"x {min(x for x,_,_ in b.blocks)}..{max(x for x,_,_ in b.blocks)}  "
          f"y 0..{ymax}  z {min(z for _,_,z in b.blocks)}..{max(z for _,_,z in b.blocks)}")
    return _Build(b.blocks)


if __name__ == "__main__":
    for i, name in enumerate(DESIGNS, 1):
        os.environ["QC_DESIGN"] = str(i)
        try:
            build()
        except SystemExit as e:
            print(i, name, "FAILED:", e)
