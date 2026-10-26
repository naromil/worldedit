"""Above-ground Othplein: group QC cells into open *spaces* and report which are empty.

A space is a set of cells on one storey connected through sides that carry no wall
(a wall is >=15% solid on the shared plane, as in qcanalyse.edge).  A space is empty
when its free interior (local x,z 1..7, local y 1..7 of each of its cells) holds no
blocks at all.

Usage:
    python3 spaces.py summary   # one line per space
    python3 spaces.py empty     # only the empty ones, in detail
    python3 spaces.py contents  # per-space interior census (furnished spaces)
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short, is_light, is_glass  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126
I0, I1 = (X0 - LAT[0]) // 8, (X1 - LAT[0]) // 8
K0, K1 = (Z0 - LAT[2]) // 8, (Z1 - LAT[2]) // 8
J0, J1 = (Y0 - LAT[1]) // 8, (Y1 - LAT[1]) // 8

blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)


def at(i, j, k, x, y, z):
    return blocks.get((LAT[0] + 8 * i + x, LAT[1] + 8 * j + y, LAT[2] + 8 * k + z))


def cnt(i, j, k, xs, ys, zs):
    n = 0
    for x in xs:
        for y in ys:
            for z in zs:
                if at(i, j, k, x, y, z):
                    n += 1
    return n


def plane(i, j, k, side):
    """(solid count, materials) on the shared plane with the neighbour in `side`."""
    c = collections.Counter()
    if side == "W":
        rng = ((0, y, z) for y in range(1, 8) for z in range(1, 8))
    elif side == "E":
        rng = ((8, y, z) for y in range(1, 8) for z in range(1, 8))
    elif side == "N":
        rng = ((x, y, 0) for y in range(1, 8) for x in range(1, 8))
    else:
        rng = ((x, y, 8) for y in range(1, 8) for x in range(1, 8))
    n = 0
    for x, y, z in rng:
        b = at(i, j, k, x, y, z)
        if b:
            n += 1
            c[short(b)] += 1
    return n, c


class Cell:
    __slots__ = ("floor", "ceil", "walls", "wmat", "int", "intmat", "door", "flooring")

    def __init__(self, i, j, k):
        self.floor = cnt(i, j, k, range(9), [0], range(9))
        self.ceil = cnt(i, j, k, range(9), [8], range(9))
        self.walls, self.wmat, self.door = {}, collections.Counter(), {}
        for s in ("N", "E", "S", "W"):
            n, c = plane(i, j, k, s)
            self.walls[s] = n
            if n >= 49 * 0.15:
                self.wmat.update(c)
                # a walk-through: a column free at local y 1..3
                free = 0
                if s in ("W", "E"):
                    xx = 0 if s == "W" else 8
                    for z in range(1, 8):
                        if all(not at(i, j, k, xx, yy, z) for yy in (1, 2, 3)):
                            free += 1
                else:
                    zz = 0 if s == "N" else 8
                    for x in range(1, 8):
                        if all(not at(i, j, k, x, yy, zz) for yy in (1, 2, 3)):
                            free += 1
                self.door[s] = free >= 2 and n > 0
            else:
                self.door[s] = False
        self.int = 0
        self.intmat = collections.Counter()
        self.flooring = collections.Counter()
        # interior furniture: free void only (x,z 1..7, y 1..7)
        for x in range(1, 8):
            for y in range(1, 8):
                for z in range(1, 8):
                    b = at(i, j, k, x, y, z)
                    if b:
                        self.int += 1
                        self.intmat[short(b)] += 1
        for x in range(9):
            for z in range(9):
                b = at(i, j, k, x, 0, z)
                if b:
                    self.flooring[short(b)] += 1


def build():
    C = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.floor >= 40 or c.ceil >= 40 or max(c.walls.values()) >= 20 or c.int:
                    C[(i, j, k)] = c
    return C


def group(C):
    """Flood-fill cells on one storey through sides with no wall."""
    seen = set()
    spaces = []
    for start in sorted(C):
        if start in seen:
            continue
        i, j, k = start
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            ci, cj, ck = cur
            for s, (di, dk) in (("E", (1, 0)), ("W", (-1, 0)), ("S", (0, 1)), ("N", (0, -1))):
                nb = (ci + di, cj, ck + dk)
                if nb in seen or nb not in C:
                    continue
                if C[cur].walls[s] >= 49 * 0.15:
                    continue                       # a wall between them: separate spaces
                seen.add(nb)
                stack.append(nb)
        spaces.append(comp)
    return spaces


def describe(comp, C):
    j = comp[0][1]
    furn = sum(C[c].int for c in comp)
    walls = collections.Counter()
    flooring = collections.Counter()
    for c in comp:
        walls.update(C[c].wmat)
        flooring.update(C[c].flooring)
    sides = collections.Counter()
    for (i, jj, k) in comp:
        for s in ("N", "E", "S", "W"):
            if C[(i, jj, k)].walls[s] >= 49 * 0.15:
                sides[s] += 1
    doors = sum(1 for c in comp for s in ("N", "E", "S", "W")
                if C[c].walls[s] >= 7 and C[c].door[s])
    xs = [8 * i for (i, _j, _k) in comp]
    zs = [8 * k for (_i, _j, k) in comp]
    return {
        "j": j, "cells": comp, "furn": furn,
        "wall": walls, "flooring": flooring, "sides": sides, "doors": doors,
        "x": (min(xs), max(xs) + 8), "z": (min(zs), max(zs) + 8),
    }


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "summary"
    C = build()
    spaces = [describe(comp, C) for comp in group(C)]
    spaces.sort(key=lambda s: (s["j"], s["z"], s["x"]))
    empty = [s for s in spaces if s["furn"] == 0]
    print(f"# cells with structure: {len(C)}   spaces: {len(spaces)}   "
          f"empty spaces: {len(empty)}   empty cells: {sum(len(s['cells']) for s in empty)}")
    if mode == "summary":
        for s in spaces:
            print(f"j{s['j']:2d} y{6+8*s['j']:4d} x{s['x'][0]:5d}..{s['x'][1]:5d} z{s['z'][0]:5d}..{s['z'][1]:5d} "
                  f"{len(s['cells']):3d} cells  furn {s['furn']:4d}  doors {s['doors']:2d}  "
                  f"walls {dict(s['sides'])}  floor {s['flooring'].most_common(2)}")
    elif mode == "empty":
        for s in empty:
            cells = " ".join(f"(i{i},k{k})" for (i, _j, k) in sorted(s["cells"]))
            print(f"\nj{s['j']} floor y{6+8*s['j']} walk y{7+8*s['j']}  x{s['x'][0]}..{s['x'][1]} "
                  f"z{s['z'][0]}..{s['z'][1]}  {len(s['cells'])} cells  doors {s['doors']}")
            print(f"   cells: {cells}")
            print(f"   walls on {dict(s['sides'])} sides | wall blocks {s['wall'].most_common(4)}")
            print(f"   floor {s['flooring'].most_common(4)}")
    elif mode == "contents":
        for s in spaces:
            if s["furn"] == 0:
                continue
            c = collections.Counter()
            for cell in s["cells"]:
                c.update(C[cell].intmat)
            print(f"j{s['j']:2d} y{6+8*s['j']:4d} x{s['x'][0]:5d}..{s['x'][1]:5d} "
                  f"z{s['z'][0]:5d}..{s['z'][1]:5d} {len(s['cells']):3d} cells furn {s['furn']:4d} | "
                  + "  ".join(f"{n}:{v}" for n, v in c.most_common(10)))


if __name__ == "__main__":
    main()
