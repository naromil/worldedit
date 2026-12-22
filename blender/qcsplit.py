"""qcsplit.py — cut a finished QC build back into the units it is made of, in build order.

A .schem carries no unit boundaries, so they are recovered from geometry:

  lattice    the residue (a, b, c) per axis on which the boundary planes sit (units pitch 8).
  floor      >= 40 of the 81 blocks of the plane AND >= 5 of its central 3x3. The centre test is
             what separates a floor from decoration: in a one-cell gap between two buildings the
             cornices growing in from both sides easily make 40 blocks, but they stop 2 out.
  enclosed   a cell whose QC framework stands: >= 97% of the blocks on its 12 edges (the 4
             vertical posts and the 8 beams at its storey planes). These are the QC units
             proper. The framework, not the floor, says it: a stairwell cuts the middle of a
             floor, and a unit may have no floor at all (a hall two storeys high).
  road       a cell that is not enclosed but owns a floor no enclosed cell owns.
  shell      decoration outside a unit (columns, cornice, plinth, 2 blocks out) belongs to the
             nearest enclosed unit, so it appears with the face it decorates.
  misc       what is left (roof cells, yards, walls with no ceiling), one unit per lattice cell;
             a group smaller than `min_unit` blocks is merged into the nearest unit.
  room       (given, not found: `rooms=`) the floor and the ceiling of a qckit hollow, a big
             room with no unit inside it. Each plane cell is its own step (kind misc), keyed
             on the room's own cell (a ceiling on the top storey under it), and goes down right
             after the ring units round it (and, for a floor, under it), whatever the order.

Every block ends up in exactly one unit. A boundary plane shared by two units belongs to the
earlier one, which is how the game places it: the second unit finds the plane already there.
"""
from __future__ import annotations

import collections
from dataclasses import dataclass, field

PITCH = 8
FLOOR_MIN = 40                # of the 81 blocks of a cell's floor plane
CENTRE_MIN = 5                # of the 9 at local x,z 3..5, which decoration never reaches
FRAME_MIN = 0.97              # of a cell's 92 edge blocks: rooms measure 1.0, streets <= ~0.9
SHELL = 2                     # the QC shell: how far decoration grows outward
YAW_SIGNS = {"SE": (1, 1), "NE": (1, -1), "SW": (-1, 1), "NW": (-1, -1)}


@dataclass
class Unit:
    cell: tuple                       # (i, j, k) lattice indices
    kind: str                         # enclosed | road | misc
    blocks: list = field(default_factory=list)
    storey: int = 0                   # 1-based over the build's lowest cell
    index: int = 0                    # build order, 0-based
    cells: tuple = ()                 # every cell, when pair_steps made one step of several units


@dataclass
class Split:
    lattice: tuple
    plane_share: tuple                # per axis, the share of blocks on the winning residue
    units: list
    rooms: dict = field(default_factory=dict)   # cell -> "floor" | "ceiling" | "floor and ceiling"

    def counts(self):
        return dict(collections.Counter(u.kind for u in self.units))


def detect_lattice(cells) -> tuple:
    """-> (residues, shares): per axis the coordinate residue mod 8 holding the most blocks.

    Walls, frames and floors all sit on boundary planes, so the plane residue wins on each axis.
    """
    residues, shares = [], []
    n = max(1, len(cells))
    for axis in range(3):
        hist = collections.Counter(c[axis] % PITCH for c in cells)
        r, count = max(sorted(hist.items()), key=lambda kv: kv[1])
        residues.append(r)
        shares.append(round(count / n, 3))
    return tuple(residues), tuple(shares)


def _axis_cells(v, r):
    """The lattice indices whose 9-wide span contains coordinate v on this axis."""
    q = (v - r) // PITCH
    return (q, q - 1) if (v - r) % PITCH == 0 else (q,)


def _home(p, lat):
    return tuple((p[i] - lat[i]) // PITCH for i in range(3))


def _box_distance(p, cell, lat):
    """Chebyshev distance from block p to the cell's 9x9x9 box (0 inside)."""
    d = 0
    for i in range(3):
        lo = lat[i] + cell[i] * PITCH
        d = max(d, lo - p[i], p[i] - (lo + PITCH))
    return d


def _snake(cells, yaw):
    """Far row first, so a unit placed later is never hidden by one placed earlier."""
    sx, sz = YAW_SIGNS[yaw]
    rows = collections.defaultdict(list)
    for c in cells:
        rows[c[2]].append(c)
    out = []
    for n, k in enumerate(sorted(rows, key=lambda z: sz * z)):
        row = sorted(rows[k], key=lambda c: sx * c[0])
        out += row[::-1] if n % 2 else row
    return out


def _components(cells):
    cells = set(cells)
    seen, comps = set(), []
    for start in sorted(cells):
        if start in seen:
            continue
        stack, comp = [start], []
        seen.add(start)
        while stack:
            c = stack.pop()
            comp.append(c)
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                n = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
                if n in cells and n not in seen:
                    seen.add(n)
                    stack.append(n)
        comps.append(comp)
    return comps


def _by_storey(cells, yaw):
    storeys = collections.defaultdict(list)
    for c in cells:
        storeys[c[1]].append(c)
    out = []
    for j in sorted(storeys):
        out += _snake(storeys[j], yaw)
    return out


def _order(enclosed, roads, misc, order, yaw):
    if callable(order):                      # e.g. qcsemantic.semantic_order: knows what cells are
        seq = list(order(enclosed, roads, misc, yaw))
        if sorted(seq) != sorted(set(enclosed) | set(roads) | set(misc)):
            raise AssertionError("the order callable must return every cell exactly once")
        return seq
    sx, sz = YAW_SIGNS[yaw]
    if order == "storey":
        out = []
        storeys = collections.defaultdict(lambda: ([], []))
        for c in roads:
            storeys[c[1]][0].append(c)
        for c in set(enclosed) | set(misc):
            storeys[c[1]][1].append(c)
        for j in sorted(storeys):
            r, b = storeys[j]
            out += _snake(r, yaw) + _snake(b, yaw)
        return out
    if order not in ("building", "weave"):
        raise ValueError(f"unknown order {order!r}: use building, weave or storey")
    comps = _components(set(enclosed) | set(misc))
    # lowest first, so a detached piece up on a roof never floats before what carries it; then far
    # building first, by the mean of its plan position along the view
    comps.sort(key=lambda comp: (min(c[1] for c in comp),
                                 sum(sx * c[0] + sz * c[2] for c in comp) / len(comp)))
    if order == "weave" and comps:
        # each road cell goes down just before the first unit it touches in plan (the nearest,
        # if it touches none), so rooms rise in the first seconds and the street grows around
        # them instead of every road going first; still one cell a step
        body = [c for comp in comps for c in _by_storey(comp, yaw)]
        served = collections.defaultdict(list)
        for r in roads:
            n = min(range(len(body)), key=lambda b: (
                max(1, max(abs(r[0] - body[b][0]), abs(r[2] - body[b][2]))), b))
            served[n].append(r)
        out = []
        for n, c in enumerate(body):
            out += _snake(served[n], yaw) + [c]
        return out
    out = _by_storey(roads, yaw)
    for comp in comps:
        out += _by_storey(comp, yaw)
    return out


def _place_rooms(sequence, rooms, enclosed, yaw):
    """Each hollow's floor / ceiling cells, one connected plane at a time, right after the
    last of the ring units round it (a floor: also the units under it)."""
    rank = {c: n for n, c in enumerate(sequence)}
    by_plane = collections.defaultdict(set)
    for c, role in rooms.items():
        by_plane[(c[1], role)].add(c)
    after = collections.defaultdict(list)            # rank of the unit -> planes after it
    for (j, role), cs in sorted(by_plane.items()):
        for comp in _components(cs):
            levels = {j} | ({j - 1} if "floor" in role else set())
            ring = [rank[e] for e in enclosed if e[1] in levels and e in rank and any(
                max(abs(e[0] - c[0]), abs(e[2] - c[2])) <= 1 for c in comp)]
            after[max(ring) if ring else -1].append(_snake(comp, yaw))
    out = [c for cs in after.get(-1, []) for c in cs]
    for n, c in enumerate(sequence):
        out.append(c)
        out += [q for cs in after.get(n, []) for q in cs]
    return out


def split(cells, lattice=None, order="building", yaw="SE", min_unit=12, rooms=None) -> Split:
    """Partition an iterable of non-air block positions into ordered QC units.

    order: building | weave | storey, or callable(enclosed, roads, misc, yaw) -> every cell once,
    in build order (qcsemantic.semantic_order).
    rooms: [(point, "floor" | "ceiling")], one point in each plane cell of a qckit hollow's
    floor or ceiling (qcsemantic.plan_owners gives them); those cells become their own steps."""
    cells = list(cells)
    if not cells:
        raise ValueError("nothing to split: the build has no blocks")
    if yaw not in YAW_SIGNS:
        raise ValueError(f"unknown yaw {yaw!r}: use one of {sorted(YAW_SIGNS)}")
    shares = None
    if lattice is None:
        lattice, shares = detect_lattice(cells)
    else:
        lattice = tuple(v % PITCH for v in lattice)
        shares = tuple(round(sum(1 for c in cells if c[i] % PITCH == lattice[i]) / len(cells), 3)
                       for i in range(3))
    ax, ay, az = lattice

    def floors_of(points):
        """The cells whose plane at y0 holds a real floor among these points."""
        total, centre = collections.Counter(), collections.Counter()
        for x, y, z in points:
            if (y - ay) % PITCH == 0:
                j = (y - ay) // PITCH
                for i in _axis_cells(x, ax):
                    for k in _axis_cells(z, az):
                        total[(i, j, k)] += 1
                        if 3 <= x - ax - i * PITCH <= 5 and 3 <= z - az - k * PITCH <= 5:
                            centre[(i, j, k)] += 1
        return {c for c, n in total.items() if n >= FLOOR_MIN and centre[c] >= CENTRE_MIN}

    occupied = set(cells)

    def framed(c):
        """The share of the cell's 12 framework edges that are built."""
        x0, y0, z0 = ax + c[0] * PITCH, ay + c[1] * PITCH, az + c[2] * PITCH
        hit = n = 0
        for x in (x0, x0 + PITCH):
            for z in (z0, z0 + PITCH):
                for y in range(y0, y0 + PITCH + 1):
                    n += 1
                    hit += (x, y, z) in occupied
        for y in (y0, y0 + PITCH):
            for a in range(1, PITCH):
                for e in (0, PITCH):
                    n += 2
                    hit += ((x0 + a, y, z0 + e) in occupied) + ((x0 + e, y, z0 + a) in occupied)
        return hit / n

    touched = {(i, j, k) for p in cells for i in _axis_cells(p[0], ax)
               for j in _axis_cells(p[1], ay) for k in _axis_cells(p[2], az)}
    enclosed = {c for c in touched if framed(c) >= FRAME_MIN}

    def cells_of(p):
        return [(i, j, k) for i in _axis_cells(p[0], ax) for j in _axis_cells(p[1], ay)
                for k in _axis_cells(p[2], az)]

    inside, rest = [], []
    for p in cells:
        (inside if any(c in enclosed for c in cells_of(p)) else rest).append(p)

    # a hollow's floor and ceiling: the plane cell (as a floor is found) -> its step's cell
    plane_key, room_role = {}, {}
    for (x, y, z), role in rooms or ():
        c = ((x - ax) // PITCH, (y - ay) // PITCH, (z - az) // PITCH)
        key = c if role == "floor" else (c[0], c[1] - 1, c[2])
        if key in enclosed:
            continue
        plane_key[c] = key
        room_role[key] = role if room_role.get(key) in (None, role) else "floor and ceiling"
    room_pts = collections.defaultdict(list)
    if plane_key:
        kept = []
        for p in rest:
            keys = [] if (p[1] - ay) % PITCH else [
                plane_key[(i, (p[1] - ay) // PITCH, k)] for i in _axis_cells(p[0], ax)
                for k in _axis_cells(p[2], az) if (i, (p[1] - ay) // PITCH, k) in plane_key]
            if keys:
                room_pts[tuple(sorted(keys))].append(p)
            else:
                kept.append(p)
        rest = kept

    # roads: a floor no enclosed cell owns
    roads = floors_of(rest)

    owner = {}
    leftover = []
    road_floor = []
    for p in rest:
        if (p[1] - ay) % PITCH == 0 and any(
                (i, (p[1] - ay) // PITCH, k) in roads
                for i in _axis_cells(p[0], ax) for k in _axis_cells(p[2], az)):
            road_floor.append(p)
        else:
            leftover.append(p)

    # the shell: decoration within 2 blocks of an enclosed cell comes with that cell
    remainder = []
    for p in leftover:
        h = _home(p, lattice)
        best = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    c = (h[0] + dx, h[1] + dy, h[2] + dz)
                    if c in enclosed:
                        key = (_box_distance(p, c, lattice), c[1], c)
                        if best is None or key < best:
                            best = key
        if best is not None and best[0] <= SHELL:
            owner[p] = best[2]
        else:
            remainder.append(p)

    groups = collections.defaultdict(list)
    for p in remainder:
        groups[_home(p, lattice)].append(p)
    room_cells = set(room_role)
    # a road cell's own lamps and hedges stay with the road: a cell is one step, never two
    misc = {c for c, g in groups.items() if len(g) >= min_unit and c not in roads
            and c not in room_cells}
    if not (enclosed or roads or misc or room_cells):  # a sliver of a build: keep every group
        misc = set(groups)
    if roads & enclosed or roads & misc or enclosed & misc or room_cells & (roads | misc):
        raise AssertionError("a cell was classified twice")

    sequence = _order(enclosed, roads, misc, order, yaw)
    if room_cells:
        sequence = _place_rooms(sequence, room_role, enclosed, yaw)
    rank = {c: n for n, c in enumerate(sequence)}
    for keys, pts in room_pts.items():            # a joint between two cells: the earlier one
        k = min(keys, key=rank.__getitem__)
        for p in pts:
            owner[p] = k

    # a shared plane belongs to the earliest unit containing it
    for p in inside:
        owner[p] = min((c for c in cells_of(p) if c in enclosed), key=rank.__getitem__)
    for p in road_floor:
        j = (p[1] - ay) // PITCH
        owner[p] = min(((i, j, k) for i in _axis_cells(p[0], ax) for k in _axis_cells(p[2], az)
                        if (i, j, k) in roads), key=rank.__getitem__)
    for c, g in groups.items():
        if c in misc or c in roads or c in room_cells:
            for p in g:
                owner[p] = c
        else:                                # too small to be a step: join the nearest unit
            for p in g:
                owner[p] = min(sequence, key=lambda u: (_box_distance(p, u, lattice), rank[u]))

    j0 = min(c[1] for c in sequence)
    units = {c: Unit(c, "enclosed" if c in enclosed else "road" if c in roads else "misc",
                     storey=c[1] - j0 + 1, index=rank[c]) for c in sequence}
    for p in cells:
        units[owner[p]].blocks.append(p)
    # a cell whose blocks all went to its neighbours is not a step of the build
    kept = [units[c] for c in sequence if units[c].blocks]
    for n, u in enumerate(kept):
        u.index = n
    return Split(lattice, shares, kept, {c: r for c, r in room_role.items() if units[c].blocks})
