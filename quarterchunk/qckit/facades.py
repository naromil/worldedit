"""facades.py — outer-wall pieces: the exterior face of one QC unit, designed as a piece.

The original facades (building.FACADES) are flat masks — glass or wall per block of the 7x7
face.  A *piece* designs the face in depth: the wall plane (d = 0) plus up to two layers of
relief outside it (d = 1, 2) — hood moulds, arches with keystones, mullions, jambs, shutters,
oriel bays, balconies, timber framing, pilasters, canopied portals.

Face coordinates: `a` 1..7 along the face (a = 4 is the centre; +a is east on a north/south
face, south on a west/east face), `y` 1..7 up the storey (1 = walk level), `d` outward.
The corner posts (a = 0 / 8) and the storey planes (y = 0 / 8) belong to the framework, the
row and the piers, so a piece never writes them in the wall plane.

Relief is *outward decoration*: the planner drops it where it would land on a road below
y 4 or inside a neighbour.  Relief is registered element by element (a sill, a hood, a pair
of shutters, a pilaster pair, a bay, a balcony), and the planner drops an element whole — a
pilaster is never cut off half way up, a balcony never keeps a railing without its floor,
and a sill over the road does not take the hood above it along.  Ground-floor relief below
y 4 over a road is gone by design (the road owns those 7 blocks); the wall plane always
stays complete.

Roles (blocks chosen per build, like every other role — styles.py):
    accent   jambs, keystones, mullions, timber, pilasters        default quoin
    trim     stairs: hoods, arch corners, canopies, corbels       default row (stairs) / coping
    shutter  a trapdoor id: open shutters beside framed windows   optional, unset = none
    rail     a fence / wall / bars id: balcony railing            needed by "balcony"
    balcony  a slab id: the balcony floor                          default sill
    wall_mix {block: share}: weathered blocks scattered through the wall (e.g. cracked and
             mossy bricks), deterministic per position            optional, unset = none
    wall_upper_mix  the same for a wall_upper that differs from wall      optional

Pieces (`PIECES`), and where they read best:
    framed      3x3 window, sill, hood mould, jambs (or open shutters)    houses, any storey
    arched      round-headed window: stair shoulders, keystone           upper storeys, halls
    twin        two lights and a mullion under one hood                  manors, towers
    lancet      three lights, the middle one tallest, capped             chapels, halls
    oculus      a round window in a diamond of accent                    top storeys, ends
    bay         an oriel: a glazed box one out, apron and little roof    upper storeys
    balcony     French window onto a railed balcony two deep             upper storeys
    french      French window under a hood (balcony's ground form)       any
    timber      half-timbering: posts, rails, two windows                cottages, upper storeys
    arcade      a wide arched shopfront to the floor                      ground storey
    mullioned   curtain glass on an accent cross                          offices, lofts
    pilastered  framed window between two full-height pilasters          civic, manors
    louvred     clerestory band with slats under a hood                  works, warehouses
    diaper      blind wall in a diamond lattice of accent                blind faces, works
and the door bay's dress, applied after the doors are cut (`portal=True`):
    portal      jambs, lintel and transom round a door, a canopy over it; a round head on
                a 3-wide archway
"""
from __future__ import annotations

import zlib

from .blocks import DIRS, FACING, OPP, oriented, slab, stair

ALONG = {"N": "E", "S": "E", "W": "S", "E": "S"}       # the compass side of +a


class Face:
    """Writes one exterior face of unit `u` on `side` of building `b`."""

    def __init__(self, b, u, side, kind):
        self.b, self.u, self.side, self.kind = b, u, side, kind
        self.m = b.m
        self.wall_id = self.m["wall"] if u[1] == 0 else self.m["wall_upper"]
        self.group = set()

    # -- positions / directions -------------------------------------------------------------
    def pos(self, a, y, d=0):
        return self.b.out(self.u, self.side, a, y, d) if d else self.b.face(self.u, self.side, a, y)

    def word(self, w):
        """'out' | 'in' | '+a' | '-a' -> a side letter."""
        return {"out": self.side, "in": OPP[self.side], "+a": ALONG[self.side],
                "-a": OPP[ALONG[self.side]]}[w]

    @property
    def axis_a(self):
        return "x" if self.side in ("N", "S") else "z"

    # -- writing ------------------------------------------------------------------------------
    def put(self, a, y, s, d=0):
        p = self.pos(a, y, d)
        if d > 0:
            if p in self.b.b:               # relief never overwrites (a neighbour's pier, a row)
                return
            self.group.add(p)
        self.b.put(p, s)

    def wall(self, a, y):
        s = self.wall_id
        # wall_mix weathers `wall` (and `wall_upper` only when it is the same block);
        # wall_upper_mix weathers a different upper wall
        if self.wall_id == self.m["wall"]:
            mix = self.m["wall_mix"] if "wall_mix" in self.m else None
        else:
            mix = self.m["wall_upper_mix"] if "wall_upper_mix" in self.m else None
        if mix:
            p = self.pos(a, y)
            h = (zlib.crc32(repr(p).encode()) % 10000) / 10000.0
            acc = 0.0
            for blk, share in sorted(mix.items()):
                acc += share
                if h < acc:
                    s = blk
                    break
        self.b.put(self.pos(a, y), s)

    def glass(self, a, y, d=0):
        self.put(a, y, self.m["glass"], d)

    def accent(self, a, y, d=0, axis="y"):
        self.put(a, y, oriented(self.m["accent"], self.axis_a if axis == "a" else axis), d)

    def stair(self, a, y, back, half="bottom", d=0, role="trim", shape="straight"):
        """A stair whose tall back is toward `back` ('out' / 'in' / '+a' / '-a')."""
        self.put(a, y, stair(self.m[role], self.word(back), half, shape), d)

    def hood(self, a0, a1, y, d=1):
        """An upside-down stair run one out, back to the wall: a hood mould / corbel table."""
        self.close()
        for a in range(a0, a1 + 1):
            self.stair(a, y, "in", "top", d)
        self.close()

    def sill(self, a0, a1, y):
        if self.m.get("sill"):
            self.close()
            for a in range(a0, a1 + 1):
                self.put(a, y, slab(self.m["sill"], "top"), 1)
            self.close()

    def shutters(self, a0, a1, y0, y1):
        """Open trapdoor shutters one out, flat against the wall either side of a window
        (a0 - 1 and a1 + 1); an open trapdoor lies on the edge opposite its facing."""
        sid = self.m["shutter"] if "shutter" in self.m else None
        if not sid:
            return False
        self.close()
        for a in (a0 - 1, a1 + 1):
            for y in range(y0, y1 + 1):
                self.put(a, y, f"{sid}[facing={FACING[self.side]},half=bottom,open=true,"
                               "powered=false,waterlogged=false]", 1)
        self.close()
        return True

    def close(self):
        """End the current relief element: the planner keeps or drops each one whole."""
        if self.group:
            self.b.relief.append(set(self.group))
            self.group = set()


# --- the pieces --------------------------------------------------------------------------------

def framed(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in (3, 4, 5):
        for y in (2, 3, 4):
            F.glass(a, y)
    if not F.shutters(3, 5, 2, 4):
        for y in (2, 3, 4):
            F.accent(2, y)
            F.accent(6, y)
    F.accent(4, 5)
    F.sill(3, 5, 1)
    F.hood(2, 6, 5)


def arched(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in (3, 4, 5):
        for y in (2, 3, 4):
            F.glass(a, y)
    F.glass(4, 5)
    F.stair(3, 5, "-a", "top")
    F.stair(5, 5, "+a", "top")
    F.accent(4, 6)
    for y in (2, 3, 4):
        F.accent(2, y)
        F.accent(6, y)
    F.sill(3, 5, 1)


def twin(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in (2, 3, 5, 6):
        for y in (2, 3, 4, 5):
            F.glass(a, y)
    for y in (2, 3, 4, 5):
        F.accent(4, y)
    F.sill(2, 3, 1)
    F.sill(5, 6, 1)
    F.hood(1, 7, 6)


def lancet(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a, top in ((2, 4), (4, 5), (6, 4)):
        for y in range(2, top + 1):
            F.glass(a, y)
        F.accent(a, top + 1)
    F.sill(2, 6, 1)


def oculus(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for (a, y) in ((4, 3), (3, 4), (4, 4), (5, 4), (4, 5)):
        F.glass(a, y)
    for (a, y) in ((4, 2), (3, 3), (5, 3), (2, 4), (6, 4), (3, 5), (5, 5), (4, 6)):
        F.accent(a, y)


def bay(F):
    if F.u[1] == 0 and F.kind == "road":
        return framed(F)
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in (3, 4, 5):
        for y in (2, 3, 4, 5):
            F.glass(a, y)
            F.glass(a, y, 1)
    for y in (1, 2, 3, 4, 5):
        F.accent(2, y, 1)
        F.accent(6, y, 1)
    for a in (3, 4, 5):
        F.accent(a, 1, 1, axis="a")
    for a in range(2, 7):
        F.stair(a, 6, "in", "bottom", 1)
    F.accent(4, 6)


def french(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in (3, 4, 5):
        for y in (1, 2, 3, 4):
            F.glass(a, y)
    F.accent(4, 5)
    for y in (1, 2, 3, 4):
        F.accent(2, y)
        F.accent(6, y)
    F.hood(2, 6, 5)


def balcony(F):
    french(F)
    if F.u[1] == 0:
        return
    bal = F.m["balcony"]
    for a in range(2, 7):
        for d in (1, 2):
            F.put(a, 0, slab(bal, "top"), d)
        F.put(a, 1, F.m["rail"], 2)
    F.put(2, 1, F.m["rail"], 1)
    F.put(6, 1, F.m["rail"], 1)
    for a in (2, 6):
        F.stair(a, -1, "in", "top", 1)


def timber(F):
    """Close-studded half-timbering: a centre post, a mid rail, short studs below it and
    two windows above — about half plaster, so the frame reads as lines on the wall (the
    corner posts are the framework's own; the piece never doubles them)."""
    rows = ["WWWAWWW",          # y7
            "WGGAGGW",          # y6
            "WGGAGGW",          # y5
            "AAAAAAA",          # y4  mid rail
            "WAWAWAW",          # y3  studs
            "WAWAWAW",          # y2
            "WWWAWWW"]          # y1
    for i, row in enumerate(rows):
        y = 7 - i
        for a, ch in enumerate(row, start=1):
            if ch == "G":
                F.glass(a, y)
            elif ch == "W":
                F.wall(a, y)
            else:
                F.accent(a, y, axis="a" if y == 4 else "y")
    F.sill(2, 3, 4)
    F.sill(5, 6, 4)


def arcade(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in range(2, 7):
        for y in range(1, 5):
            F.glass(a, y)
    for a in (3, 4, 5):
        F.glass(a, 5)
    F.glass(4, 6)
    F.stair(2, 5, "-a", "top")
    F.stair(6, 5, "+a", "top")
    F.stair(3, 6, "-a", "top")
    F.stair(5, 6, "+a", "top")
    F.accent(4, 7)


def mullioned(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.glass(a, y)
    for y in range(1, 8):
        F.accent(4, y)
    for a in range(1, 8):
        if a != 4:
            F.accent(a, 5, axis="a")


def pilastered(F):
    framed(F)
    for y in range(1, 7):
        F.accent(1, y, 1)
        F.accent(7, y, 1)
    F.stair(1, 7, "in", "top", 1)
    F.stair(7, 7, "in", "top", 1)


def louvred(F):
    for a in range(1, 8):
        for y in range(1, 8):
            F.wall(a, y)
    for a in range(2, 7):
        for y in (5, 6):
            if a in (3, 5):
                F.accent(a, y)
            else:
                F.glass(a, y)
    for a in range(1, 8):
        F.accent(a, 4, axis="a")
    F.hood(1, 7, 7)


def diaper(F):
    for a in range(1, 8):
        for y in range(1, 8):
            if (a + y) % 4 == 0 or (a - y) % 4 == 0:
                F.accent(a, y)
            else:
                F.wall(a, y)


PIECES = {"framed": framed, "arched": arched, "twin": twin, "lancet": lancet,
          "oculus": oculus, "bay": bay, "balcony": balcony, "french": french,
          "timber": timber, "arcade": arcade, "mullioned": mullioned,
          "pilastered": pilastered, "louvred": louvred, "diaper": diaper}


def place(b, u, side, kind, name):
    F = Face(b, u, side, kind)
    PIECES[name](F)
    F.close()


def portal(b, u, side, width):
    """Dress a door bay after the door is cut: jambs, lintel, transom, canopy (1-wide), or
    a round head and a keystone round a 3-wide archway."""
    F = Face(b, u, side, "road")
    if width == 1:
        for y in (1, 2, 3):
            F.accent(3, y)
            F.accent(5, y)
        F.glass(4, 3)
        for a in (3, 4, 5):
            F.accent(a, 4, axis="a")
        for a in (3, 4, 5):
            F.stair(a, 5, "in", "bottom", 1)
    else:
        for y in (1, 2, 3, 4):
            F.accent(2, y)
            F.accent(6, y)
        F.stair(3, 3, "-a", "top")
        F.stair(5, 3, "+a", "top")
        for a in (3, 5):
            F.accent(a, 4, axis="a")
        F.accent(4, 4)
        for a in range(2, 7):
            F.stair(a, 5, "in", "bottom", 1)
    F.close()


def run_position(b, u, side):
    """-> (i, n): u's place along the run of units sharing this exterior face (same
    storey, same face kind) — for rhythms (A B A …) and end bays."""
    dx, dz = DIRS[ALONG[side]]
    k = b.face_kind(u, side)

    def same(v):
        return v in b.units and b.face_kind(v, side) == k

    i, v = 0, (u[0] - dx, u[1], u[2] - dz)
    while same(v):
        i += 1
        v = (v[0] - dx, v[1], v[2] - dz)
    n, v = i + 1, (u[0] + dx, u[1], u[2] + dz)
    while same(v):
        n += 1
        v = (v[0] + dx, v[1], v[2] + dz)
    return i, n
