"""Refine the enclosure test: is a cell separated from its neighbour by a wall that is
solid at walking height (local y 1..3), or is the whole plane open (a hall bay)?

Prints, per cell, for each side: solids in the 7x3 walk band / 21, and the widest
free run at walk level (a door is 2-5 wide, an open bay is 7).
"""
from __future__ import annotations

import collections
import os
import sys

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126
blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)
I0, I1 = (X0 - LAT[0]) // 8, (X1 - LAT[0]) // 8
K0, K1 = (Z0 - LAT[2]) // 8, (Z1 - LAT[2]) // 8
J0, J1 = (Y0 - LAT[1]) // 8, (Y1 - LAT[1]) // 8
TERRAIN = {"dirt", "grass_block", "water", "farmland", "sand", "gravel", "snow", "stone",
           "andesite", "deepslate", "granite", "diorite", "tuff", "bedrock", "cobblestone",
           "deepslate", "moss_block", "podzol", "mycelium"}


def base(n):
    return short(n).split(":")[-1]


def at(i, j, k, x, y, z):
    return blocks.get((LAT[0] + 8 * i + x, LAT[1] + 8 * j + y, LAT[2] + 8 * k + z))


def cens(i, j, k, xs, ys, zs):
    c = collections.Counter()
    for x in xs:
        for y in ys:
            for z in zs:
                b = at(i, j, k, x, y, z)
                if b:
                    c[short(b)] += 1
    return c


SIDES = (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0))


def band(i, j, k, s):
    """(solid count in the 7x3 walk band, widest free run) for one side plane."""
    solids = free = 0
    best = run = 0
    for a in range(1, 8):
        col = 0
        for y in (1, 2, 3):
            if s == "W":
                b = at(i, j, k, 0, y, a)
            elif s == "E":
                b = at(i, j, k, 8, y, a)
            elif s == "N":
                b = at(i, j, k, a, y, 0)
            else:
                b = at(i, j, k, a, y, 8)
            if b:
                col += 1
        solids += col
        run = run + 1 if col == 0 else 0
        best = max(best, run)
    return solids, best


def main():
    rows = []
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                fc = cens(i, j, k, range(9), [0], range(9))
                cc = cens(i, j, k, range(9), [8], range(9))
                fb = sum(v for n, v in fc.items() if base(n) not in TERRAIN)
                cb = sum(v for n, v in cc.items() if base(n) not in TERRAIN)
                if fb < 40 or cb < 40:
                    continue
                ic = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))
                bd = {s: band(i, j, k, s) for s, _a, _b in SIDES}
                sealed = sum(1 for s, _a, _b in SIDES if bd[s][0] >= 8)
                rows.append((j, i, k, fb, cb, ic, bd, sealed))
    with_int = [r for r in rows if r[5]]
    print(f"# cells with built floor+ceiling: {len(rows)}  (of which interior non-empty: "
          f"{len(with_int)})")
    dist = collections.Counter(r[7] for r in rows)
    print("# sealed sides (walk-level wall) among floor+ceiling cells:",
          dict(sorted(dist.items())))
    for j, i, k, fb, cb, ic, bd, sealed in rows:
        if ic:
            continue
        print(f"y{6+8*j:4d} i{i:4d}k{k:3d} x{8*i:5d} z{8*k:5d} sealed={sealed} "
              + " ".join(f"{s}:{bd[s][0]:2d}/21 run{bd[s][1]}" for s, _a, _b in SIDES)
              + f"  int {sum(ic.values())}")


if __name__ == "__main__":
    main()
