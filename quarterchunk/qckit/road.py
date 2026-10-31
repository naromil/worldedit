"""road.py — the QC road template: the 7-wide negative space between buildings.

A road cell is a lattice cell with every wall component switched off.  It owns its 7-wide
interior plus the *mouth* of each arm — the shared plane the floor crosses to reach the next
road cell — and nothing else: a closed side's plane is a building's wall line, and the four
corner posts are the buildings' corners.  That is the contract of `builds/qcroads_system.py`
(and QCSYSTEM.md), unchanged; this module generalises its look into lanes so any measured
cross-section (its chosen blocks, styles.py roles) drops onto any network.

Coordinates are plan-local: cell (cx, cz) spans x 8cx..8cx+8, z 8cz..8cz+8, and y 0 is the
floor plane the road is laid in.  The road is a surface at y 0; furniture stands at y >= 1
and only inside the 7.
"""
from __future__ import annotations

from .blocks import DIRS, OPP, SIDES, leaves, oriented

PITCH = 8
CORNERS = ((0, 0), (8, 0), (0, 8), (8, 8))


def arms_of(cell, cells) -> frozenset:
    cx, cz = cell
    return frozenset(s for s, (dx, dz) in DIRS.items() if (cx + dx, cz + dz) in cells)


def is_node(arms) -> bool:
    """A bend, a tee or a crossing carries the medallion; a straight run and an end do not."""
    arms = frozenset(arms)
    straight = len(arms) == 2 and OPP[next(iter(arms))] in arms
    return len(arms) >= 2 and not straight


def piece(arms) -> str:
    arms = frozenset(arms)
    return {0: "island", 1: "end", 3: "tee", 4: "cross"}.get(
        len(arms), "corner" if is_node(arms) else "street")


def cell_area(arms):
    """Local (x, z) the road owns in one cell: interior + arm mouths, never a closed plane or
    a corner post."""
    keep = {(x, z) for x in range(9) for z in range(9)}
    for s in SIDES:
        if s in arms:
            continue
        keep -= {"N": {(x, 0) for x in range(9)}, "S": {(x, 8) for x in range(9)},
                 "W": {(0, z) for z in range(9)}, "E": {(8, z) for z in range(9)}}[s]
    return keep - set(CORNERS)


def network_area(cells):
    """-> {(x, z): (cx, cz)} every road column of the network, with the cell that owns it.
    A mouth column is shared by two cells that write it identically; the first keeps it."""
    out = {}
    for c in sorted(cells):
        arms = arms_of(c, cells)
        for (x, z) in cell_area(arms):
            out.setdefault((c[0] * PITCH + x, c[1] * PITCH + z), c)
    # a lattice post with road on all four sides is nobody's corner: pave it (a plaza)
    for (cx, cz) in cells:
        if {(cx + 1, cz), (cx, cz + 1), (cx + 1, cz + 1)} <= set(cells):
            out.setdefault(((cx + 1) * PITCH, (cz + 1) * PITCH), (cx, cz))
    return out


def lanes(area) -> dict:
    """(x, z) -> lane 1..4: Chebyshev distance to the nearest non-road column, capped at 4."""
    out = {}
    for (x, z) in area:
        lane = 4
        for r in (1, 2, 3):
            if any((x + dx, z + dz) not in area
                   for dx in range(-r, r + 1) for dz in range(-r, r + 1)
                   if max(abs(dx), abs(dz)) == r):
                lane = r
                break
        out[(x, z)] = lane
    return out


def is_joint(x, z) -> bool:
    """On a transverse cell plane: the light/joint line every 8 blocks."""
    return x % PITCH == 0 or z % PITCH == 0


def build(cells: dict, openings=frozenset(), columns=frozenset()):
    """cells: {(cx, cz): road style dict}.  openings: plan (x, z) columns kept free of
    furniture (door approaches).  columns: plan (x, z) a building's thick column stands on;
    the road writes nothing there (paving, joint lamps and furniture all give way).  -> (blocks {(x, y, z): state}, area {(x, z): cell},
    lane map)."""
    area = network_area(cells)
    lane = lanes(area)
    blocks = {}
    for (x, z), c in area.items():
        if (x, z) in columns:
            continue
        st = cells[c]
        ln = lane[(x, z)]
        joint = is_joint(x, z)
        s = (st.get("joint") or {}).get(ln) if joint else None
        blocks[(x, 0, z)] = oriented(s or st["floor"][ln])
        if (x, z) in openings:
            continue
        post = (st.get("post") or {}).get(ln) if joint else None
        if post:
            for i, p in enumerate(post, 1):
                blocks[(x, i, z)] = oriented(p)
            continue
        over = (st.get("over") or {}).get(ln)
        if over and not (joint and ln in (st.get("post") or {})):
            blocks[(x, 1, z)] = leaves(over)
    # medallions at bends, tees and crossings
    for c, st in cells.items():
        if not is_node(arms_of(c, cells)) or not st.get("medallion"):
            continue
        ox, oz = c[0] * PITCH, c[1] * PITCH
        for x in range(3, 6):
            for z in range(3, 6):
                if (ox + x, oz + z) not in columns:
                    blocks[(ox + x, 0, oz + z)] = oriented(st["medallion"])
        if st.get("centre") and (ox + 4, oz + 4) not in columns:
            blocks[(ox + 4, 0, oz + 4)] = oriented(st["centre"])
    return blocks, area, lane


def check(cells: dict, blocks, area, building_cols=frozenset()):
    """The road contract, per block.  -> list of problems (empty = OK).

    * every straight street row is exactly 7 road columns wide, edge to edge;
    * no road block sits on a corner post or on a closed plane (a building's line);
    * no road block stands outside the road's own columns;
    * nothing on the road's floor columns belongs to a building below head height.
    """
    bad = []
    for c in cells:
        arms = arms_of(c, cells)
        if piece(arms) != "street":
            continue
        ox, oz = c[0] * PITCH, c[1] * PITCH
        ns = "N" in arms
        for t in range(9):
            row = [(ox + i, oz + t) if ns else (ox + t, oz + i) for i in range(9)]
            w = sum(1 for p in row if p in area)
            if w != 7:
                bad.append(f"road cell {c}: row {t} is {w} wide, not 7")
    for (x, y, z) in blocks:
        if (x, z) not in area:
            bad.append(f"road block {(x, y, z)} is outside the road")
        elif (x, z) in building_cols:
            bad.append(f"road block {(x, y, z)} is on a building's column")
    return bad
