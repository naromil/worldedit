"""qcroads_ext.py — ten EXTERIOR road cells, sized the way Othplein actually builds them.

The interior set (`qcroads_interior.py`) treats a road as a cell: 9 wide, its own kerb
ring, a 7-wide carriageway. An *outside* road is not that. It is the negative space the
buildings leave, and it is measured on floor y 126 (the top level, open to the sky, where
the network is visible):

* 52 of 306 cell centres are paved and open; of those, **3 blocks wide is the standard
  (16-18 cases)**, 7 wide happens (6), 5 wide happens (2-3), and the centre material is
  `rechiseled:stone_squares_connecting` (39 of 52), then `dark_oak_planks`, `white_concrete`,
  `stone_crushed_connecting`.
* **What is beside the paving** (every paved walkable block, three blocks out): by far the
  most common neighbour is **air at the floor and `quark:framed_glass_pane` one block up**
  (73/70/42/40 cases) — a glazed balustrade over a drop. Then `create:andesite_encased_shaft`
  (a service post at the edge, 45/28/23), `rechiseled:glowstone_small_tiles_connecting` and
  `pearlescent_froglight` set into the paving edge (28+), and `quark:framed_glass_pane` +
  stained glass as a lit screen.
* So the road's own vocabulary is tiny: **paving, a light set into the paving edge, and a
  glass balustrade at the edge where the ground falls away**. Everything else at the edge is
  the building's, and the road has to fit beside it — that is the concession. A 3-wide road
  has no room for any edge course of its own; a 7-wide one does.

Widths are therefore 7 / 5 / 3 (the cell's 7-wide interior minus 0, 1 or 2 blocks conceded
per side), and the flanks are drawn as context, never saved into the schematic:

    QC_DESIGN=1 QC_CONTEXT=1 QC_RENDER=1 python3 vision/vision.py build \
        --script builds/qcroads_ext.py --yaw SE --ss 2 --px-per-block 68 \
        --paint material --out out/qcroads_x/01.png
"""
from __future__ import annotations

import os

DESIGNS = {}
NOTES = {}

PAV = "rechiseled:stone_squares_connecting"
CRUSH = "rechiseled:stone_crushed_connecting"
SMALL = "rechiseled:stone_small_bricks"
PLANK = "minecraft:dark_oak_planks"          # the top level's promenade decking
SMOOTH = "minecraft:smooth_stone"
DARK = "minecraft:dark_prismarine"
GLOWT = "rechiseled:glowstone_small_tiles_connecting"
FROG = "minecraft:sea_lantern"   # froglight does not resolve offline; sea lantern is the other kerb light
SEA = "minecraft:sea_lantern"
GRASS = "minecraft:grass_block[snowy=false]"
MOSS = "minecraft:moss_block"
FLOWER = "minecraft:azure_bluet"
LEAF = "minecraft:oak_leaves[persistent=true,distance=7,waterlogged=false]"
SBSLAB = "minecraft:stone_brick_slab[type=bottom,waterlogged=false]"
LANTERN = "minecraft:lantern[hanging=false,waterlogged=false]"   # measured street lamp head
PLINTH = "minecraft:smooth_stone"                               # ... on a smooth_stone post
FENCE = "minecraft:dark_oak_fence[east=true,north=false,south=false,waterlogged=false,west=true]"
POST_TOP = "minecraft:dark_oak_fence[east=false,north=false,south=false,waterlogged=false,west=false]"
PANE = "quark:framed_glass_pane[east=true,north=false,south=false,waterlogged=false,west=true]"
PANE_END = "quark:framed_glass_pane[east=false,north=false,south=false,waterlogged=false,west=false]"

# render substitutions (see the note in qcroads_interior.py: Rechiseled draws as slivers)
SUB = {
    PAV: "minecraft:andesite",
    CRUSH: "minecraft:stone_bricks",
    SMALL: "minecraft:cobblestone",
    GLOWT: "minecraft:glowstone",
}


def design(fn):
    DESIGNS[fn.__name__] = fn
    return fn


class B:
    def __init__(self):
        self.blocks = {}
        self.twice = []

    def put(self, x, y, z, s, allow=False):
        p = (x, y, z)
        if p in self.blocks and not allow:
            self.twice.append((p, self.blocks[p], s))
        self.blocks[p] = s

    def put_if_empty(self, x, y, z, s):
        """Context must never cover the road: skip any cell the design already owns."""
        if (x, y, z) not in self.blocks:
            self.blocks[(x, y, z)] = s

    def row(self, z, y, s, x0=0, x1=8):
        for x in range(x0, x1 + 1):
            self.put(x, y, z, s)


# --- the shared plan ---------------------------------------------------------
# z runs across the road: paving sits at z = z0..z1, the strips z<z0 and z>z1 are the
# concession (the buildings' skin, drawn as context), and the road may own one block
# of edge course immediately outside the paving.

def widths(w):
    z0 = 4 - (w - 1) // 2
    return z0, z0 + w - 1


def paved(b, w, mat=PAV):
    z0, z1 = widths(w)
    for z in range(z0, z1 + 1):
        b.row(z, 0, mat)
    return z0, z1


PLANES = (0, 8)          # the cell planes: lights align to the walls perpendicular to the road
JOINTS = (0, 4, 8)       # rail joints recur at half the light interval, without lights


def lamp(b, z, x, light=LANTERN, base=PLINTH):
    """The measured street light: floor y0, plinth y1, light y2 — standing on a solid
    block, in the road's outer lane, on a cell plane so it lines up with the walls of the
    street crossing it. Both planes, both sides: the run is symmetrical and the light
    repeats every eight blocks."""
    b.put(x, 1, z, base, allow=True)
    b.put(x, 2, z, light, allow=True)


def lamps(b, zs):
    for z in zs:
        for x in PLANES:
            lamp(b, z, x)


def rail_joint(b, z, x):
    """A plain rail joint: no light, so joints can recur at smaller intervals."""
    b.put(x, 1, z, PLINTH, allow=True)


def rail_lamp(b, z, x):
    """A rail joint that carries the light."""
    b.put(x, 1, z, PLINTH, allow=True)
    b.put(x, 2, z, LANTERN, allow=True)


def inlay(b, w, s=GLOWT, xs=(4,), which="both"):
    """A light set into the paving's edge — the measured top-level detail."""
    z0, z1 = widths(w)
    zs = {"north": [z0], "south": [z1], "both": [z0, z1]}[which]
    for x in xs:
        for z in zs:
            b.put(x, 0, z, s, allow=True)


def edge(b, w, s, y=1, which="both", xs=None):
    """The road's own edge course, one block outside the paving."""
    z0, z1 = widths(w)
    zs = {"north": [z0 - 1], "south": [z1 + 1], "both": [z0 - 1, z1 + 1]}[which]
    for z in zs:
        for x in (xs if xs is not None else range(9)):
            b.put(x, y, z, s, allow=True)


def balustrade(b, w, which="both", y=1):
    """A glazed balustrade on the paving's outer row: the measured floor-126 street rail.

    Measured in the world the panes sit one block *outside* the paving, over the drop —
    structurally that is a floating pane, so here the rail stands on the paving's own edge
    course instead. The rail costs one walkable block per side; that is the point of the
    survey (at 3 wide a railed edge leaves 2 to walk).
    """
    z0, z1 = widths(w)
    zs = {"north": [z0], "south": [z1], "both": [z0, z1]}[which]
    for z in zs:
        for x in range(9):
            b.put(x, y, z, PANE_END if x in (0, 8) else PANE, allow=True)


# --- context: what the road concedes to (never saved) ------------------------

CTX_TOP = 4          # context faces are drawn 4 tall: the road is the subject
WALL = "minecraft:stone_bricks"
WALL_GLASS = "create:framed_glass"
PIER = "minecraft:polished_andesite"
CORNICE = "minecraft:stone_brick_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]"
SCONCE = "minecraft:lantern[hanging=false,waterlogged=false]"


def flank(b, w, side, kind="wall", depth_at=None):
    """Draw the neighbour the road has to fit beside.

    depth = how many blocks of this cell the building takes on that side (the concession):
    1 block for a 7-wide road, 2 for a 5, 3 for a 3.  `kind` is "wall" (a decorated face
    filling that depth) or "void" (nothing — a drop; the balustrade belongs to the road).
    `depth_at(x)` profiles that depth along the cell, for a road that jogs around a pier.
    """
    z0, z1 = widths(w)
    depth = z0 if side == "north" else 8 - z1
    if depth <= 0 or kind == "void":
        return
    plane = 0 if side == "north" else 8
    faces = []
    for x in range(9):
        d = max(1, depth_at(x) if depth_at is not None else depth)
        faces.append(plane + d - 1 if side == "north" else plane - d + 1)
        for i in range(d):
            z = plane + i if side == "north" else plane - i
            b.put_if_empty(x, 0, z, WALL)
            for y in range(1, CTX_TOP + 1):     # the face, cut at 4 for the view
                b.put_if_empty(x, y, z, WALL)
    # a glazed band on the face, and piers at the bay lines (0, 4, 8)
    for x in range(9):
        b.put_if_empty(x, 2, faces[x], WALL_GLASS)
        b.put_if_empty(x, 3, faces[x], WALL_GLASS)
    for x in (0, 4, 8):
        for y in range(1, CTX_TOP + 1):
            b.put_if_empty(x, y, faces[x], PIER)


# --- 1. the measured top-level promenade ------------------------------------

@design
def x7_parapet():
    """7 wide, a glass balustrade at both edges over a drop, lights set into the paving."""
    b = B()
    z0, z1 = paved(b, 7)
    balustrade(b, 7, "both")
    for z in (z0, z1):
        for x in JOINTS:
            (rail_lamp if x in PLANES else rail_joint)(b, z, x)
    return b


# --- 2. 7 wide against the buildings ---------------------------------------

@design
def x7_wall():
    """7 wide, walls hard against both edges, sconces on the walls, inlaid edge lights."""
    b = B()
    z0, z1 = paved(b, 7)
    lamps(b, (z0, z1))
    return b


# --- 3. 7 wide, building one side, drop the other --------------------------

@design
def x7_building_edge():
    """7 wide: wall on the north, balustrade over the drop on the south, centre drain."""
    b = B()
    z0, z1 = paved(b, 7)
    for x in range(9):                     # a drain line down the middle
        b.put(x, 0, 4, DARK, allow=True)
    balustrade(b, 7, "south")
    for x in JOINTS:
        (rail_lamp if x in PLANES else rail_joint)(b, z1, x)
    for x in PLANES:                        # the wall side gets lights too: symmetrical run
        lamp(b, z0, x)
    return b


# --- 4. 5 wide with a walk ------------------------------------------------

@design
def x5_walk():
    """5 wide: a 1-block raised walk each side, kerb course at the paving edge."""
    b = B()
    z0, z1 = paved(b, 5)
    for z in (z0 - 1, z1 + 1):
        b.row(z, 0, SMOOTH)                # the walk's own floor, flush with the paving
        b.row(z, 1, SMALL)                 # ... raised one course at its outer line
        for x in range(9):
            b.put(x, 1, z, SMOOTH if x in (0, 8) else SMALL, allow=True)
    lamps(b, (z0 - 1, z1 + 1))             # on the walk course, on the planes
    return b


# --- 5. 5 wide with gutters ----------------------------------------------

@design
def x5_gutter():
    """5 wide between two gutters, kerb piers at the cell ends, lights in the gutter line."""
    b = B()
    z0, z1 = paved(b, 5)
    for z in (z0 - 1, z1 + 1):
        b.row(z, 0, DARK)
        for x in (0, 8):
            b.put(x, 1, z, SMOOTH)
    lamps(b, (z0, z1))
    return b


# --- 6. 5 wide with planted verges ---------------------------------------

@design
def x5_verge():
    """5 wide with a planted strip each side: moss, grass, one flowering plant per bay.
    The planting is keyed on `min(x, 8-x)` so the cell mirrors onto itself."""
    b = B()
    z0, z1 = paved(b, 5)
    for z in (z0 - 1, z1 + 1):
        for x in range(9):
            m = min(x, 8 - x)
            b.put(x, 0, z, GRASS if (m + z) % 3 else MOSS)
        for x in (2, 6):
            b.put(x, 1, z, FLOWER)
        for x in (1, 7):
            b.put(x, 1, z, LEAF)
    lamps(b, (z0 - 1, z1 + 1))             # stands in the verge, on the planes
    return b


# --- 7. the 3-wide standard ----------------------------------------------

@design
def x3_plain():
    """3 wide between two walls. Two lamps in the outer lanes would leave one block to walk,
    so the light is set into the **centre axis at floor level**, on the cell planes."""
    b = B()
    z0, z1 = paved(b, 3)
    for x in PLANES:
        b.put(x, 0, (z0 + z1) // 2, GLOWT, allow=True)
    return b


# --- 8. 3 wide that jogs around a pier ----------------------------------

@design
def x3_jog():
    """3 wide, widening to 4 where the building's pier stops — the concession made visible."""
    b = B()
    z0, z1 = widths(3)
    for x in range(9):
        lo = z0 - 1 if x >= 5 else z0      # the pier holds the road at 3 until here
        for z in range(lo, z1 + 1):
            b.put(x, 0, z, PAV)
    for x in PLANES:                       # centre axis at floor level: no lane is lost
        b.put(x, 0, (z0 + z1) // 2, GLOWT, allow=True)
    return b


# --- 9. 3 wide with a balustrade ---------------------------------------

@design
def x3_balustrade():
    """3 wide: wall on the north, glass balustrade over the drop on the south."""
    b = B()
    z0, z1 = paved(b, 3)
    balustrade(b, 3, "south")
    for x in JOINTS:                       # the rail already owns this row, so the joint
        (rail_lamp if x in PLANES else rail_joint)(b, z1, x)   # light costs no extra lane
    return b


# --- 10. two 3-wide walkways crossing -----------------------------------

@design
def x3_cross():
    """Two 3-wide walkways crossing. Eight lights, two per quadrant, each on a cell plane
    in the outer lane of the arm it serves — the crossing of the two roads' light lines.
    """
    b = B()
    z0, z1 = widths(3)
    for x in range(9):
        for z in range(z0, z1 + 1):
            b.put(x, 0, z, PAV)
    for z in range(9):
        for x in range(z0, z1 + 1):
            b.put(x, 0, z, PAV, allow=True)
    # each light stands on its own kerb stone, because the corners are not carriageway
    for (x, z) in ((2, 0), (6, 0), (2, 8), (6, 8), (0, 2), (8, 2), (0, 6), (8, 6)):
        b.put(x, 0, z, SMOOTH)
        lamp(b, z, x)
    return b


# --- CLI hook ---------------------------------------------------------------

def _chosen():
    n = os.environ.get("QC_DESIGN", "1")
    names = list(DESIGNS)
    return names[int(n) - 1] if n.isdigit() else n


class _Build:
    def __init__(self, blocks):
        self.blocks = blocks


def build():
    name = _chosen()
    b = DESIGNS[name]()
    if os.environ.get("QC_CONTEXT", "1") == "1":
        w = {"x7_parapet": 7, "x7_wall": 7, "x7_building_edge": 7, "x5_walk": 5,
             "x5_gutter": 5, "x5_verge": 5, "x3_plain": 3, "x3_jog": 3,
             "x3_balustrade": 3, "x3_cross": 3}[name]
        north = "void" if name in ("x7_parapet", "x3_cross") else "wall"
        south = "void" if name in ("x7_parapet", "x7_building_edge", "x3_balustrade") else "wall"
        if name == "x3_jog":              # the pier that squeezes this road stops at x=5
            flank(b, w, "north", "wall", depth_at=lambda x: 3 if x < 5 else 2)
        else:
            flank(b, w, "north", north)
        # the near flank is a cutaway by default: standing 4 tall between the camera and
        # the road it hides the very thing being reviewed. The sections draw both.
        if os.environ.get("QC_SOUTH", "0") == "1":
            flank(b, w, "south", south)
    if os.environ.get("QC_RENDER") == "1":
        b.blocks = {p: SUB.get(s, s) for p, s in b.blocks.items()}
    if b.twice:
        raise SystemExit(f"{name}: {len(b.twice)} cells drawn twice, first {b.twice[0]}")
    print(f"design: {name:<18} blocks {len(b.blocks):>5}  "
          f"z {min(z for _,_,z in b.blocks)}..{max(z for _,_,z in b.blocks)}")
    return _Build(b.blocks)


if __name__ == "__main__":
    for i, k in enumerate(DESIGNS, 1):
        os.environ["QC_CONTEXT"] = "0"
        os.environ["QC_DESIGN"] = str(i)
        print(i, k, end="  ")
        try:
            build()
        except SystemExit as e:
            print("FAILED:", e)
