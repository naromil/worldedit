"""Diagnostic: per-storey cell map showing floor slab / ceiling slab / wall fill."""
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
lat = LAT
i0, i1 = (X0 - lat[0]) // 8, (X1 - lat[0]) // 8
k0, k1 = (Z0 - lat[2]) // 8, (Z1 - lat[2]) // 8
j0, j1 = (Y0 - lat[1]) // 8, (Y1 - lat[1]) // 8


def at(i, j, k, x, y, z):
    return blocks.get((lat[0] + 8 * i + x, lat[1] + 8 * j + y, lat[2] + 8 * k + z))


def count(i, j, k, xs, ys, zs):
    n = 0
    for x in xs:
        for y in ys:
            for z in zs:
                if at(i, j, k, x, y, z):
                    n += 1
    return n


def code(i, j, k):
    floor = count(i, j, k, range(9), [0], range(9))
    ceil = count(i, j, k, range(9), [8], range(9))
    walls = [count(i, j, k, [0], range(1, 8), range(1, 8)),
             count(i, j, k, [8], range(1, 8), range(1, 8)),
             count(i, j, k, range(1, 8), range(1, 8), [0]),
             count(i, j, k, range(1, 8), range(1, 8), [8])]
    nint = count(i, j, k, range(1, 8), range(1, 8), range(1, 8))
    if floor == 0 and ceil == 0 and max(walls) == 0 and nint == 0:
        return "."
    if floor >= 40 and ceil >= 40:
        return "R" if max(walls) >= 20 else "O"     # walled vs open-sided
    if floor >= 40:
        return "f"
    if ceil >= 40:
        return "c"
    if max(walls) >= 20:
        return "w"
    return "?"


for j in range(j1, j0 - 1, -1):
    rows = []
    for k in range(k0, k1 + 1):
        rows.append((k, "".join(code(i, j, k) for i in range(i0, i1 + 1))))
    if all(set(r) <= {"."} for _, r in rows):
        continue
    print(f"j={j:3d} world y {lat[1]+8*j:4d}   (cols i {i0}..{i1} = x {lat[0]+8*i0}..{lat[0]+8*i1},"
          f" rows k {k0}..{k1} = z {lat[2]+8*k0}..{lat[2]+8*k1})")
    print("     " + " " * 6 + "".join(str(abs(lat[0] + 8 * i) // 8 % 10) for i in range(i0, i1 + 1)))
    for k, row in rows:
        print(f"  k={k:4d} z {lat[2]+8*k:5d}  {row}")
    print()
