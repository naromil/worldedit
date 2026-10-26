"""qcanalyse.py — the conventions extractor: read a QC complex and report the patterns
the user's buildings are consistently built from.

Subcommands (all read-only; `ax ay az` are the lattice residues mod 8):

  storeys  x0 x1 z0 z1 y0 y1 ax ay az     level-by-level cell occupancy
  edges    x0 x1 z0 z1 y0 y1 ax ay az     per cell side: wall / gate-door / open,
                                          its thickness, material and doorway size
  lights   x0 x1 z0 z1 y0 y1 ax ay az     light blocks by type and cell offset, and
                                          whether they sit in a wall, floor, ceiling
                                          or the open room
  windows  x0 x1 z0 z1 y0 y1 ax ay az     glass by cell offset and storey height
  skin     x0 x1 z0 z1 y0 y1 ax ay az     the ring outside the built cells: material
                                          and thickness of the exterior decoration
  roads    x0 x1 z0 z1 y0 y1 ax ay az     paved cells with no walls: paving, kerbs,
                                          width in cells, light spacing
  cells    x0 x1 z0 z1 y0 y1 ax ay az     per-cell contents census (furniture)
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qcsurvey import read_box, short, is_light, is_glass  # noqa: E402

LIGHT_TAIL = ("lantern", "torch", "candle", "glowstone", "sea_lantern", "shroomlight",
              "lamp", "light", "froglight", "end_rod", "campfire", "fire", "crystal",
              "amulet", "magma")
KERB = ("slab", "stairs", "wall", "fence", "kerb", "curb", "brick_wall")
PAVE = ("path", "paving", "tile", "brick", "stone", "asphalt", "road", "concrete",
        "gravel", "dirt_path", "cobble")


class Site:
    def __init__(self, region_dir, box, lat):
        self.blocks = read_box(region_dir, *box)
        self.lat = lat
        x0, x1, z0, z1, y0, y1 = box
        self.i0, self.i1 = (x0 - lat[0]) // 8, (x1 - lat[0]) // 8
        self.k0, self.k1 = (z0 - lat[2]) // 8, (z1 - lat[2]) // 8
        self.j0, self.j1 = (y0 - lat[1]) // 8, (y1 - lat[1]) // 8

    def at(self, i, j, k, x, y, z):
        return self.blocks.get((self.lat[0] + 8 * i + x, self.lat[1] + 8 * j + y,
                                self.lat[2] + 8 * k + z))

    def count(self, i, j, k, x0, x1, y0, y1, z0, z1):
        n = 0
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    if self.at(i, j, k, x, y, z):
                        n += 1
        return n

    # --- classification --------------------------------------------------------
    def kind(self, i, j, k):
        floor = self.count(i, j, k, 0, 8, 0, 0, 0, 8)
        ceil = self.count(i, j, k, 0, 8, 8, 8, 0, 8)
        sides = (self.count(i, j, k, 0, 8, 1, 7, 0, 0) + self.count(i, j, k, 0, 8, 1, 7, 8, 8)
                 + self.count(i, j, k, 0, 0, 1, 7, 1, 7) + self.count(i, j, k, 8, 8, 1, 7, 1, 7))
        if floor == 0 and ceil == 0 and sides == 0:
            return "empty"
        if sides >= 6:
            return "room"
        if floor >= 20:
            return "floor"
        return "shell"

    def edge(self, i, j, k, side):
        """Classify the plane this cell shares with its neighbour in `side`.

        -> (kind, material, thickness, opening_width) where kind is "open",
        "wall", "gate" (a walk-through in an internal wall) or "entry" (a
        walk-through to the outside).  `thickness` counts the solid layers of the
        wall (0 = a one-block partition, 2 = straddling +-1 as the QC inner wall
        does), `material` is the block that dominates the plane.
        """
        if side == "east":
            axis, plane, outward = "x", 8, 1
        elif side == "west":
            axis, plane, outward = "x", 0, -1
        elif side == "south":
            axis, plane, outward = "z", 8, 1
        else:
            axis, plane, outward = "z", 0, -1

        def block(offset, a, y):
            """offset 0 = the plane, +1/+2 = into this cell, -1/-2 = into the neighbour."""
            p = plane if offset == 0 else (plane + offset * (1 if plane == 8 else -1))
            if axis == "x":
                return self.at(i, j, k, p, y, a)
            return self.at(i, j, k, a, y, p)

        span = range(1, 8)
        levels = range(1, 8)
        mats = collections.Counter()
        solid = 0
        for a in span:
            for y in levels:
                got = [o for o in (-1, 0, 1) if block(o, a, y)]
                if got:
                    solid += 1
                    mats[short(block(got[0], a, y))] += 1
        if solid < 49 * 0.15:
            return "open", None, 0, 0

        # a walk-through: a column free at floor level, y 1..3 (a window cannot
        # count, its glass is a block in the slab)
        free = {}
        for a in span:
            free[a] = all(not any(block(o, a, y) for o in (-1, 0, 1)) for y in (1, 2, 3))
        run = best = 0
        for a in span:
            run = run + 1 if free[a] else 0
            best = max(best, run)

        # thickness: consecutive layers that are mostly solid, starting at the plane
        thickness = 0
        for o in (0, 1, 2, -1, -2):
            filled = sum(1 for a in span for y in levels if block(o, a, y))
            if filled > 49 * 0.5:
                thickness += 1
            elif o in (0, -1, 1):
                pass
        # measure the run from the plane, in whichever direction is thicker
        depth = collections.Counter()
        for direction in (1, -1):
            d = 0
            for o in (0, direction, 2 * direction):
                filled = sum(1 for a in span for y in levels if block(o, a, y))
                if filled > 49 * 0.5:
                    d += 1
                else:
                    break
            depth[direction] = d

        nb = {(i, j, k): None}
        di, dk = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}[side]
        inside = self.kind(i + di, j, k + dk) == "room"
        if best >= 2:
            kind = "gate" if inside else "entry"
        else:
            kind = "wall"
        return kind, mats.most_common(1)[0][0], depth[1] + depth[-1], best


def iter_rooms(site):
    for j in range(site.j0, site.j1 + 1):
        for i in range(site.i0, site.i1 + 1):
            for k in range(site.k0, site.k1 + 1):
                if site.kind(i, j, k) == "room":
                    yield i, j, k


def cmd_layout(site):
    """One level as a map of cells: how many of a cell's four sides are walled, and
    whether it carries a gate.  Streets show up as runs of 0/1, buildings as 3/4."""
    for j in range(site.j1, site.j0 - 1, -1):
        rows = []
        for k in range(site.k0, site.k1 + 1):
            row = ""
            for i in range(site.i0, site.i1 + 1):
                kind = site.kind(i, j, k)
                if kind == "empty":
                    row += "."
                    continue
                if kind == "floor":
                    row += "_"
                    continue
                walls = gates = 0
                for side in ("north", "east", "south", "west"):
                    kd, _mat, _th, _w = site.edge(i, j, k, side)
                    if kd in ("wall", "gate"):
                        walls += 1
                    if kd == "gate":
                        gates += 1
                row += str(walls) if gates == 0 else "g"
            rows.append((k, row))
        if any(set(r) - {"."} for _, r in rows):
            print(f"\nj={j} (world y {site.lat[1]+8*j}, walk {site.lat[1]+8*j+1})  "
                  "0-4 = walled sides, g = has a gate, _ = paved only, . = nothing")
            head = "".join(str(abs(site.lat[0]+8*i)//8 % 10) for i in range(site.i0, site.i1 + 1))
            print(f"    i0={site.i0} (x {site.lat[0]+8*site.i0:5d})  {head}")
            for k, row in rows:
                print(f"    k={k:4d} z {site.lat[2]+8*k:5d}  {row}")


def cmd_storeys(site):
    for j in range(site.j1, site.j0 - 1, -1):
        row_k = []
        for k in range(site.k0, site.k1 + 1):
            row = "".join({"room": "R", "floor": "#", "shell": "o", "empty": "."}[site.kind(i, j, k)]
                          for i in range(site.i0, site.i1 + 1))
            row_k.append((k, row))
        if any(set(r) - {"."} for _, r in row_k):
            print(f"j={j:4d} (world y {site.lat[1]+8*j:5d}, walk {site.lat[1]+8*j+1:5d})")
            for k, row in row_k:
                print(f"    k={k:4d} z {site.lat[2]+8*k:5d}  {row}")


def cmd_edges(site):
    agg = collections.Counter()
    dooragg = collections.Counter()
    for (i, j, k) in iter_rooms(site):
        for side in ("north", "east", "south", "west"):
            kind, mat, depth, door = site.edge(i, j, k, side)
            agg[(side, kind, mat, depth)] += 1
            if kind == "gate":
                dooragg[door] += 1
    print("cell sides, by (side, kind, top material, solid layers):")
    for (side, kind, mat, depth), n in agg.most_common(40):
        print(f"  {n:5d}  {side:5s} {kind:5s} depth={depth}  {mat}")
    if dooragg:
        print("  doorway heights:", dict(sorted(dooragg.items())))


def cmd_lights(site):
    bytype = collections.defaultdict(collections.Counter)
    allpos = collections.Counter()
    for (i, j, k) in iter_rooms(site):
        for x in range(-2, 11):
            for y in range(-1, 10):
                for z in range(-2, 11):
                    n = site.at(i, j, k, x, y, z)
                    if n and is_light(n):
                        bytype[short(n)][(y, x, z)] += 1
                        allpos[(y, x, z)] += 1
    print("lights per cell, by block:")
    for t, c in sorted(bytype.items(), key=lambda kv: -sum(kv[1].values())):
        print(f"\n  {t}: {sum(c.values())} placements, {len(c)} distinct (dy,dx,dz) offsets")
        where = collections.Counter()
        for (y, x, z), n in c.items():
            if x in (0, 8) or z in (0, 8):
                where["in a wall plane"] += n
            elif y in (0, 8):
                where["in the floor/ceiling plane"] += n
            elif x in (-1, -2, 9, 10) or z in (-1, -2, 9, 10):
                where["outside the cell"] += n
            else:
                where["inside the room"] += n
        print("    where:", dict(where))
        for (y, x, z), n in c.most_common(14):
            print(f"      dy={y} (walk+{y-1:2d})  (dx={x:2d}, dz={z:2d})  x{n}")


def cmd_windows(site):
    per = collections.Counter()
    for (i, j, k) in iter_rooms(site):
        for y in range(-1, 10):
            for x in range(-2, 11):
                for z in range(-2, 11):
                    n = site.at(i, j, k, x, y, z)
                    if n and is_glass(n):
                        loc = ("wall" if (x in (0, 8) or z in (0, 8)) else
                               "outside" if (x in (-1, -2, 9, 10) or z in (-1, -2, 9, 10))
                               else "room")
                        per[(loc, y, x, z, short(n))] += 1
    print(f"glass: {sum(per.values())} placements")
    where = collections.Counter()
    dy = collections.Counter()
    mat = collections.Counter()
    for (loc, y, x, z, m), n in per.items():
        where[loc] += n
        dy[y] += n
        mat[m] += n
    print("  where:", dict(where))
    print("  by material:", dict(mat.most_common(8)))
    print("  by dy (from the floor plane):", dict(sorted(dy.items())))
    print("  common (loc, dy, dx, dz, block):")
    for (loc, y, x, z, m), n in per.most_common(20):
        print(f"    {n:5d}  {loc:7s} dy={y} (walk+{y-1:2d}) dx={x:2d} dz={z:2d}  {m}")


def cmd_skin(site):
    """The ring outside the built cells: how thick, and of what."""
    rooms = set((i, j, k) for (i, j, k) in iter_rooms(site))
    occupied = set()
    for (i, j, k) in rooms:
        for di in (-1, 0, 1):
            for dk in (-1, 0, 1):
                occupied.add((i + di, j, k + dk))
    prof = collections.defaultdict(collections.Counter)
    for (i, j, k) in rooms:
        for side, dr in (("north", (0, 0, -1)), ("south", (0, 0, 1)),
                         ("west", (-1, 0, 0)), ("east", (1, 0, 0))):
            if (i + dr[0], j, k + dr[2]) in rooms:
                continue                      # not exposed
            for dist in (1, 2, 3):
                for a in range(1, 8):
                    for y in range(1, 8):
                        if dr[2]:
                            b = site.at(i, j, k, a + (0 if dr[2] else 0), y,
                                        (8 + dist) if dr[2] > 0 else (-dist))
                        else:
                            b = site.at(i, j, k, (8 + dist) if dr[0] > 0 else (-dist), y, a)
                        if b:
                            prof[(side, dist)][short(b)] += 1
    print("exterior skin, per layer outward from the cell (only exposed cells):")
    for (side, dist) in sorted(prof, key=lambda sd: (sd[0], sd[1])):
        c = prof[(side, dist)]
        tot = sum(c.values())
        print(f"  {side:5s} +{dist}: {tot:6d} blocks  " +
              "  ".join(f"{n}:{v}" for n, v in c.most_common(6)))


def cmd_roads(site):
    paved = {}
    for j in range(site.j0, site.j1 + 1):
        for i in range(site.i0, site.i1 + 1):
            for k in range(site.k0, site.k1 + 1):
                if site.kind(i, j, k) != "floor":
                    continue
                c = collections.Counter()
                for x in range(9):
                    for z in range(9):
                        b = site.at(i, j, k, x, 0, z)
                        if b:
                            c[short(b)] += 1
                paved[(i, j, k)] = c
    print(f"paved cells with no walls: {len(paved)}")
    agg = collections.Counter()
    for key, c in paved.items():
        for n, v in c.items():
            agg[n] += v
    print("  paving blocks:", dict(agg.most_common(12)))
    # the kerb: the outermost ring of the paved cell
    kerb = collections.Counter()
    for (i, j, k), c in paved.items():
        for x in range(9):
            for z in range(9):
                if x in (0, 8) or z in (0, 8):
                    b = site.at(i, j, k, x, 0, z)
                    if b:
                        kerb[short(b)] += 1
    print("  cell-edge ring:", dict(kerb.most_common(8)))
    # light posts on the paving
    posts = collections.Counter()
    for (i, j, k) in paved:
        for y in range(1, 5):
            for x in range(9):
                for z in range(9):
                    b = site.at(i, j, k, x, y, z)
                    if b and is_light(b):
                        posts[(j, x, z, short(b))] += 1
    print(f"  lights standing on the paving: {sum(posts.values())}")
    for (j, x, z, t), n in posts.most_common(12):
        print(f"    j={j} (y {site.lat[1]+8*j}) (dx={x}, dz={z}) {t} x{n}")


def cmd_slice(site):
    """Block-resolution cross-sections of a level, plus the measured wall depth and
    free interior per cell.  This is how you settle "how thick is a wall" and "how
    wide is the free space" by looking, not by assuming."""
    legend = {}
    for j in range(site.j1, site.j0 - 1, -1):
        cells = [(i, k) for k in range(site.k0, site.k1 + 1) for i in range(site.i0, site.i1 + 1)
                 if site.kind(i, j, k) != "empty"]
        if not cells:
            continue
        print(f"\n===== j={j}  floor y {site.lat[1]+8*j}, walk y {site.lat[1]+8*j+1}")
        for ly in (1, 4):
            print(f"-- local y={ly} (world y {site.lat[1]+8*j+ly})")
            for k in range(site.k1, site.k0 - 1, -1):
                row = ""
                for i in range(site.i0, site.i1 + 1):
                    for x in range(9):
                        b = site.at(i, j, k, x, ly, 4)
                        if b is None:
                            row += "."
                        else:
                            s = short(b)
                            ch = ("G" if is_glass(b) else "L" if is_light(b) else
                                  "~" if s.endswith(("water", "lava")) else
                                  "x" if s.endswith(("stairs", "slab", "fence", "wall", "_pane",
                                                     "_bar", "rod", "trapdoor", "door", "carpet"))
                                  else "T" if s.endswith(("_log", "_pillar", "_wood", "_stem"))
                                  else "#")
                            row += ch
                            legend.setdefault(ch, collections.Counter())[s] += 1
                print(f"   z {site.lat[2]+8*k:5d} |{row}|")
    # aggregate over room cells: the wall's layers on/inside the plane, and the free width
    freerun = collections.Counter()
    layers = collections.Counter()
    beyond = collections.Counter()
    for (i, j, k) in iter_rooms(site):
        for axis in ("x", "z"):
            for a in (2, 6):          # off the centre line: doors and windows sit at 4
                def col(c):
                    return bool(site.at(i, j, k, c if axis == "x" else a, 1,
                                         c if axis == "z" else a))
                cols = [col(c) for c in range(-1, 10)]
                vals = cols[1:10]                      # columns 0..8
                d0 = 0
                while d0 < 9 and vals[d0]:
                    d0 += 1
                d1 = 0
                while d1 < 9 and vals[8 - d1]:
                    d1 += 1
                layers[(d0, d1)] += 1
                if cols[0]:
                    beyond["west/north of the plane"] += 1
                if cols[9]:
                    beyond["east/south of the plane"] += 1
                best = cur = 0
                for c in range(1, 8):
                    cur = cur + 1 if not vals[c] else 0
                    best = max(best, cur)
                freerun[best] += 1
    print("\nwall layers from the plane inward (columns 0..8), all room cells x 4 faces:")
    for (d0, d1), n in layers.most_common(10):
        print(f"   {d0} from 0 / {d1} from 8   x{n}")
    print("   blocks just outside the plane:", dict(beyond.most_common(4)) or "none")
    print("free width inside local 1..7 (off the door line):")
    for w, n in sorted(freerun.items(), reverse=True):
        print(f"   {w} free  x{n}")


def cmd_section(site):
    """Vertical cross-sections through the cells (local x -3..11, y -2..10) at a fixed
    k — the facade in profile: wall thickness, floor/ceiling slab, decoration depth."""
    for j in range(site.j1, site.j0 - 1, -1):
        for k in range(site.k0, site.k1 + 1):
            if all(site.kind(i, j, k) == "empty" for i in range(site.i0, site.i1 + 1)):
                continue
            print(f"\n===== j={j} k={k}  (floor y {site.lat[1]+8*j}, z {site.lat[2]+8*k}), "
                  "local x -3..11 across the cells, local y 10 down to -2")
            for y in range(10, -3, -1):
                row = ""
                for i in range(site.i0, site.i1 + 1):
                    for x in range(-3, 12):
                        b = site.at(i, j, k, x, y, 4)
                        if b is None:
                            row += "."
                        else:
                            s = short(b)
                            row += ("G" if is_glass(b) else "L" if is_light(b) else
                                    "~" if s.endswith(("water", "lava")) else
                                    "x" if s.endswith(("stairs", "slab", "fence", "wall", "_pane",
                                                       "_bar", "rod", "trapdoor", "door", "carpet",
                                                       "bars", "girder"))
                                    else "T" if s.endswith(("_log", "_pillar", "_wood", "_stem"))
                                    else "#")
                print(f"   y {site.lat[1]+8*j+y:5d} |{row}|")


def cmd_cells(site):
    for (i, j, k) in iter_rooms(site):
        c = collections.Counter()
        for x in range(9):
            for y in range(1, 8):
                for z in range(9):
                    b = site.at(i, j, k, x, y, z)
                    if b and not (x in (0, 8) or z in (0, 8)):
                        c[short(b)] += 1
        if not c:
            continue
        print(f"  cell i={i} j={j} k={k} (world x {site.lat[0]+8*i}, y {site.lat[1]+8*j}, "
              f"z {site.lat[2]+8*k}): " + "  ".join(f"{n}:{v}" for n, v in c.most_common(8)))


def main() -> int:
    mode = sys.argv[1]
    region_dir = sys.argv[2]
    x0, x1, z0, z1, y0, y1, ax, ay, az = (int(a) for a in sys.argv[3:12])
    lat = (ax, ay, az)
    site = Site(region_dir, (x0, x1, z0, z1, y0, y1), lat)
    print(f"# {mode}: {len(site.blocks)} blocks, box x {x0}..{x1} y {y0}..{y1} z {z0}..{z1}, "
          f"lattice {lat}")
    {"storeys": cmd_storeys, "layout": cmd_layout, "edges": cmd_edges, "lights": cmd_lights,
     "windows": cmd_windows, "skin": cmd_skin, "roads": cmd_roads,
     "slice": cmd_slice, "section": cmd_section, "cells": cmd_cells}[mode](site)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
