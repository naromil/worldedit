"""qcroads_system.py — a QC road system: the 7-wide negative space between buildings.

A QC cell is 9 wide on an 8 pitch and its boundary plane is one block thick. **That plane
belongs to the buildings, not to the road** — a building's wall stands on it. So the road is
what is left between two faces: the cell's 7-wide interior, and that is all a road piece
contains. This is the player's model, and it agrees with what they measured in their own world
("an interior street is 9 wide with the kerb ring on the cell edge lines and a 7-wide
carriageway"; "an outside road is the negative space the buildings leave — 7 wide when both
neighbours stop at the shared plane").

The contract, asserted block by block in `check_piece`:

  (1) the road is 7 wide, one lane, no more. Everything the road owns fits inside those 7 —
      the paving, the edge course, the lights, and any railing. The outer 1+1 blocks of the
      9-wide cell are the buildings' walls, and the road does not touch them.
  (2) nothing is written on a closed side's plane, and nothing at all at the four cell corners:
      those posts are the buildings' corners.
  (3) a piece is one block tall. The road is a surface; nothing stands on it, so nothing can
      narrow it.
  (4) along the direction of travel the floor continues across the shared plane and both
      neighbours write that plane identically, so a run is unbroken and still 7 wide.
  (5) a light stands on the axis of the QC wall perpendicular to the road — the transverse cell
      plane — in the road's outer lane, both ends, both sides (pitch 8; eight at a crossing).
      It is set INTO the surface, inlaid in the edge course, never standing: measured standing
      lamps on the paving across nine levels = 0.  A mid-face light is the wrong axis; the
      medallion's centre light is optional.
  (6) a junction keeps the arms' floor and nothing else: no kerb, no pier; each arm's edge
      course runs in and stops, and a 3x3 medallion with a light marks the crossing.

The nine roles, re-purposed: floor = the carriageway; row = the edge course (a floor band just
inside the 7, NOT a raised kerb — a raised kerb lives on the plane and is the building's);
light = an inlay in that course; column = nothing, since the pier on the plane is the building's;
wall / gate / outer wall / inner wall / inner column off.

    python3 builds/qcroads_system.py        # the spec, per-piece census, ASCII plans
"""
from __future__ import annotations

PITCH = 8           # a QC cell is 9 wide on an 8 pitch: neighbours share one plane
ANCHOR = (4, 1, 4)  # the design point that lands at the player's feet: the cell centre, walk level
ROAD_W = 7          # the road is 7 wide.  Never 9, and never two cells fused
ROAD_MAX_WIDTH = ROAD_W
ORDER = ("N", "E", "S", "W")
OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}
CORNERS = ((0, 0), (8, 0), (0, 8), (8, 8))

# --- measured block ids (the level's stone family; a district re-skins these per theme) ---
PAVING = "rechiseled:stone_path_connecting"        # 6915 in street floors: the house paving
EDGE = "minecraft:dark_prismarine"                 # the edge course, a floor band (measured 878)
LIGHT = "minecraft:sea_lantern"                    # inlaid in the edge course, floor level
MEDALLION = "rechiseled:stone_squares_connecting"  # the crossing inlay, 3x3

PALETTE = {
    "floor / carriageway": PAVING,
    "row / edge course": EDGE,
    "light (inlaid, floor level)": LIGHT,
    "junction medallion": MEDALLION,
}


# --- geometry ----------------------------------------------------------------

def plane(side):
    """All 9 positions on a side's plane — a building's line, or an arm's mouth."""
    if side == "N":
        return [(x, 0) for x in range(9)]
    if side == "S":
        return [(x, 8) for x in range(9)]
    if side == "W":
        return [(0, z) for z in range(9)]
    return [(8, z) for z in range(9)]


def inward(side, k=1):
    """The 7 positions k blocks in from a side — the lane inside that face."""
    if side == "N":
        return [(x, k) for x in range(1, 8)]
    if side == "S":
        return [(x, 8 - k) for x in range(1, 8)]
    if side == "W":
        return [(k, z) for z in range(1, 8)]
    return [(8 - k, z) for z in range(1, 8)]


def is_straight(arms):
    arms = tuple(arms)
    return len(arms) == 2 and OPPOSITE[arms[0]] == arms[1]


def is_node(arms):
    """A bend or a meeting carries the medallion; a mid-run street does not."""
    arms = frozenset(arms)
    return 2 <= len(arms) <= 4 and not is_straight(arms)


def piece_name(arms):
    arms = frozenset(arms)
    if len(arms) == 4:
        return "cross"
    if len(arms) == 3:
        return "tee"
    if len(arms) == 2:
        return "street" if is_straight(arms) else "corner"
    raise ValueError(f"{sorted(arms)} is not a road piece")


def area(arms):
    """The cells the road occupies.

    Its 7-wide interior plus the mouth of every arm it passes through (the shared plane the
    floor has to cross) — and nothing on a closed side's plane, which is the building's wall,
    nor at the four cell corners, which are the buildings' corner posts.
    """
    arms = frozenset(arms)
    keep = {(x, z) for x in range(9) for z in range(9)}
    for s in ORDER:
        if s not in arms:
            keep -= set(plane(s))
    keep -= set(CORNERS)
    return keep


def edge_cells(arms):
    """The outer lane: every road cell that touches a building face or a corner post."""
    a = area(arms)
    out = set()
    for (x, z) in a:
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, nz = x + dx, z + dz
            if 0 <= nx <= 8 and 0 <= nz <= 8 and (nx, nz) not in a:
                out.add((x, z))
                break
    return out


def lights(arms):
    """At every arm's mouth plane, in the road's two outer lanes.

    The light stands on the same axis as the QC wall that is perpendicular to the road — the
    transverse cell plane — which is what fixes the pitch at 8 blocks ("both ends, both sides")
    and gives a crossing its eight, two per quadrant.  It is inlaid in the edge course, so it
    costs no width.  A closed side is a building's face, parallel to the road: no light there.
    """
    arms = frozenset(arms)
    edge = edge_cells(arms)
    return {(x, z) for s in arms for (x, z) in plane(s) if (x, z) in edge}


# --- the block map -----------------------------------------------------------

class Cell:
    """A block map that counts writes, so an accidental double draw is visible."""

    def __init__(self):
        self.blocks = {}
        self.writes = {}

    def put(self, x, y, z, s):
        p = (x, y, z)
        self.writes[p] = self.writes.get(p, 0) + 1
        self.blocks[p] = s


def road_cell(arms, centre_light=True):
    """One road piece: 7 wide, one block tall, nothing outside the road's own cells.

    `centre_light` is the optional light in the middle of a junction medallion — good, not
    required (the player's own note).
    """
    arms = frozenset(arms)
    b = Cell()
    for (x, z) in area(arms):
        b.put(x, 0, z, PAVING)
    for (x, z) in edge_cells(arms):
        b.put(x, 0, z, EDGE)
    if is_node(arms):
        for x in range(3, 6):
            for z in range(3, 6):
                b.put(x, 0, z, MEDALLION)
        if centre_light:
            b.put(4, 0, 4, LIGHT)
    for (x, z) in lights(arms):
        b.put(x, 0, z, LIGHT)
    return b


# --- the kit ----------------------------------------------------------------

PIECES = {
    "street": dict(arms="NS"),
    "corner": dict(arms="NE"),
    "tee": dict(arms="NES"),
    "cross": dict(arms="NESW"),
}

# what a district is built from, by family — rotation is free, so a mask is enough
ROTATIONS = {
    "street": ["NS", "EW"],
    "corner": ["NE", "ES", "SW", "WN"],
    "tee": ["NES", "ESW", "SWN", "WNE"],
    "cross": ["NESW"],
}

# every rotation baked, so nothing has to be rotated in game
TILES = [
    ("qcs_street_ns", "NS"),
    ("qcs_street_ew", "EW"),
    ("qcs_corner_ne", "NE"),
    ("qcs_corner_es", "ES"),
    ("qcs_corner_sw", "SW"),
    ("qcs_corner_wn", "WN"),
    ("qcs_tee_nes", "NES"),
    ("qcs_tee_esw", "ESW"),
    ("qcs_tee_swn", "SWN"),
    ("qcs_tee_wne", "WNE"),
    ("qcs_cross", "NESW"),
]

# --- the demo district: 6x6 cells, a ring plus two middle streets --------------
# '.' = a building site.  The road system says nothing about buildings: the 1-block plane ring
# of every site stays empty, because that is where that building's walls will stand.
DISTRICT = [
    "ES  EW  EWS EW  EW  WS",
    "NS  .   NS  .   .   NS",
    "NES EW  NESW EW EW  NSW",
    "NS  .   NS  .   .   NS",
    "NS  .   NS  .   .   NS",
    "NE  EW  NEW EW  EW  NW",
]
DISTRICT_ROWS = [row.split() for row in DISTRICT]


def district():
    """-> (blocks, cells, clashes) for the demo district; cells maps (bx, bz) -> mask."""
    blocks, cells, clashes = {}, {}, []
    for bz, row in enumerate(DISTRICT_ROWS):
        for bx, mask in enumerate(row):
            if mask == ".":
                continue
            cells[(bx, bz)] = mask
            for (x, y, z), s in road_cell(mask).blocks.items():
                p = (bx * PITCH + x, y, bz * PITCH + z)
                if p in blocks and blocks[p] != s:
                    clashes.append((p, blocks[p], s))
                blocks[p] = s
    return blocks, cells, clashes


# --- checks -----------------------------------------------------------------

def check_piece(name, arms):
    """Assert the contract block by block.  Returns a list of violations."""
    arms = frozenset(arms)
    b = road_cell(arms)
    a = area(arms)
    bad = []

    def at(x, z):
        return b.blocks.get((x, 0, z))

    # (1)(2)(3): only road cells, nothing on a building plane or a corner post, only a surface
    for (x, y, z), s in b.blocks.items():
        if y != 0:
            bad.append(f"not a surface: {(x, y, z)} {s}")
        if (x, z) not in a:
            bad.append(f"road written outside the 7: {(x, z)} {s}")
    for (x, z) in a:
        if at(x, z) is None:
            bad.append(f"hole in the road at {(x, 0, z)}")
    for (x, z) in CORNERS:
        if at(x, z) is not None:
            bad.append(f"road on a corner post at {(x, z)} — that is the buildings'")

    # (1) width, measured: a straight cell is exactly 7 wide at every row across the run
    if is_straight(arms):
        across = ([[(x, z) for x in range(9)] for z in range(9)]
                  if set(arms) == {"N", "S"}
                  else [[(x, z) for z in range(9)] for x in range(9)])
        for cells_ in across:
            n = sum(1 for p in cells_ if p in a)
            if n != ROAD_W:
                bad.append(f"row {cells_[0]} is {n} wide — the road is {ROAD_W}")

    # (5) lights in the edge course, one per closed face, plus the medallion's at a node
    lit = {p for p, s in b.blocks.items() if s == LIGHT}
    want = {(x, 0, z) for (x, z) in lights(arms)}
    if is_node(arms):
        want.add((4, 0, 4))                     # the medallion's centre light (optional)
    if lit != want:
        bad.append(f"lights {sorted(lit)} != expected {sorted(want)}")
    for (x, y, z) in lit:
        if (x, z) not in edge_cells(arms) and (x, z) != (4, 4):
            bad.append(f"light outside the edge course at {(x, z)}")

    # (6) the node inlay
    if is_node(arms):
        for x in range(3, 6):
            for z in range(3, 6):
                want_s = LIGHT if (x, z) == (4, 4) else MEDALLION
                if at(x, z) != want_s:
                    bad.append(f"medallion wrong at {(x, 0, z)}: {at(x, z)}")

    # symmetry: a road cell mirrors onto itself under every symmetry its mask allows
    syms = [
        ("mirror x", lambda x, z: (8 - x, z), {"N": "N", "S": "S", "E": "W", "W": "E"}),
        ("mirror z", lambda x, z: (x, 8 - z), {"N": "S", "S": "N", "E": "E", "W": "W"}),
        ("rot180", lambda x, z: (8 - x, 8 - z), {"N": "S", "S": "N", "E": "W", "W": "E"}),
    ]
    for label, f, m in syms:
        if {m[s] for s in arms} != set(arms):
            continue                            # this piece is genuinely asymmetric
        for (x, y, z), s in b.blocks.items():
            fx, fz = f(x, z)
            if b.blocks.get((fx, y, fz)) != s:
                bad.append(f"not symmetric under {label} at {(x, y, z)}")
                break
    return bad


def check_district():
    """The district must tile: mouths agree, nothing on a building plane, 7 wide, connected."""
    blocks, cells, clashes = district()
    bad = [f"clash at {p}: {a} vs {c}" for p, a, c in clashes]

    # arms must face arms, never a building site or the district edge
    for (bx, bz), mask in cells.items():
        for s in mask:
            dx, dz = {"N": (0, -1), "S": (0, 1), "W": (-1, 0), "E": (1, 0)}[s]
            nb = (bx + dx, bz + dz)
            if nb not in cells:
                bad.append(f"cell {(bx, bz)} ({mask}) opens {s} into {nb}, which is not road")
            elif OPPOSITE[s] not in cells[nb]:
                bad.append(f"cell {(bx, bz)} ({mask}) opens {s} into {nb} "
                           f"({cells[nb]}), which does not open back")

    # nothing at a corner post, nothing above the surface, and every block owned by a road
    # cell whose own area may write it (so a road can never sit on a building's plane)
    for (x, y, z) in blocks:
        if x % PITCH == 0 and z % PITCH == 0:
            bad.append(f"road on a corner post at {(x, z)}")
        if y != 0:
            bad.append(f"district block above the surface at {(x, y, z)}")
        owners = [(bx, bz) for bx, bz in
                  ((x // PITCH + i, z // PITCH + j) for i in (-1, 0) for j in (-1, 0))
                  if (bx, bz) in cells
                  and (x - bx * PITCH, z - bz * PITCH) in area(cells[(bx, bz)])]
        if not owners:
            bad.append(f"road block at {(x, y, z)} is not owned by any road cell")

    # width, measured: every straight cell is 7 wide at every row across its carriageway
    for (bx, bz), mask in sorted(cells.items()):
        if not is_straight(mask):
            continue
        across = ([[(bx * PITCH + x, bz * PITCH + z) for x in range(9)] for z in range(9)]
                  if set(mask) == {"N", "S"}
                  else [[(bx * PITCH + x, bz * PITCH + z) for z in range(9)] for x in range(9)])
        for cells_ in across:
            n = sum(1 for p in cells_ if blocks.get((p[0], 0, p[1])) is not None)
            if n != ROAD_W:
                bad.append(f"street cell {(bx, bz)} is {n} wide at {cells_[0]}")

    # a building site is empty — the road writes nothing in its 9x9, plane ring included.
    # This is the check the drawing layer is built on: the site fill and the road cannot
    # overlap, because the road has no business in a cell that is not its own.
    for bz, row in enumerate(DISTRICT_ROWS):
        for bx, mask in enumerate(row):
            if mask != ".":
                continue
            hit = [(x, z) for x in range(bx * PITCH, bx * PITCH + 9)
                   for z in range(bz * PITCH, bz * PITCH + 9)
                   if blocks.get((x, 0, z)) is not None]
            if hit:
                bad.append(f"road inside building site {(bx, bz)}: {hit[:3]}")

    # one connected network: every road cell reachable from every other
    walk = {(x, z) for (x, y, z) in blocks}
    seen, todo = set(), [min(walk)]
    while todo:
        p = todo.pop()
        if p in seen or p not in walk:
            continue
        seen.add(p)
        x, z = p
        todo += [(x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)]
    if seen != walk:
        bad.append(f"road network split: {len(seen)} of {len(walk)} cells reachable")
    return bad, blocks, cells, len(walk)


def ascii_plan(b, w=9, h=9):
    """`.` paving, `-` edge course, `*` light, `o` medallion, ` ` not road (the buildings')."""
    glyph = {PAVING: ".", EDGE: "-", LIGHT: "*", MEDALLION: "o"}
    return ["".join(glyph.get(b.blocks.get((x, 0, z)), " ") for x in range(w))
            for z in range(h)]


def main():
    print(__doc__.strip().splitlines()[0])
    print()
    print("palette (measured ids; a district re-skins these per level theme)")
    for role, bid in PALETTE.items():
        print(f"  {role:<30} {bid}")
    print(f"\nthe road is {ROAD_W} wide; the cell is {ROAD_W + 2} wide on a {PITCH} pitch, and the "
          f"1 + 1 outside the road is the buildings'")
    print()
    for name, spec in PIECES.items():
        arms = spec["arms"]
        b = road_cell(arms)
        bad = check_piece(name, arms)
        print(f"{name:<8} arms {arms:<5}  {len(b.blocks):>3} road cells  "
              f"contract {'OK' if not bad else 'FAIL'}")
        for line_ in ascii_plan(b):
            print("    |" + line_ + "|")
        for v in bad[:4]:
            print("    !", v)
        print()

    bad, blocks, cells, nwalk = check_district()
    print(f"district: {len(cells)} road cells, {len(blocks)} road blocks, every row across every "
          f"street {ROAD_W} wide, tiling {'OK' if not bad else 'FAIL'}")
    for v in bad[:10]:
        print("  !", v)


if __name__ == "__main__":
    main()
