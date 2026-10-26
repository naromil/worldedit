"""Prototype: find QC cells that are rooms, and whether their interior is furnished.

Reads a box out of the region file, walks the lattice cells, and for every cell
measures floor / ceiling / the four wall planes / the free interior. Prints a
per-storey map of interior fill so the empty rooms are visible.
"""
from __future__ import annotations

import collections
import sys
import os

sys.path.insert(0, "/home/naromil/Tools/worldedit")
sys.path.insert(0, "/home/naromil/Tools/worldedit/quarterchunk")
from qcsurvey import read_box, short, is_light, is_glass  # noqa

REGION = os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src")
LAT = (0, 6, 0)
X0, X1, Z0, Z1, Y0, Y1 = -204, -76, 244, 372, 62, 126


def main():
    blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)
    print(f"# {len(blocks)} blocks")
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

    def analyse(i, j, k):
        floor = count(i, j, k, range(9), [0], range(9))
        ceil = count(i, j, k, range(9), [8], range(9))
        walls = {
            "W": count(i, j, k, [0], range(1, 8), range(1, 8)),
            "E": count(i, j, k, [8], range(1, 8), range(1, 8)),
            "N": count(i, j, k, range(1, 8), range(1, 8), [0]),
            "S": count(i, j, k, range(1, 8), range(1, 8), [8]),
        }
        interior = collections.Counter()
        nint = 0
        for x in range(1, 8):
            for y in range(1, 8):
                for z in range(1, 8):
                    b = at(i, j, k, x, y, z)
                    if b:
                        nint += 1
                        interior[short(b)] += 1
        return floor, ceil, walls, nint, interior

    hist = collections.Counter()
    rows = []
    for j in range(j1, j0 - 1, -1):
        for k in range(k0, k1 + 1):
            for i in range(i0, i1 + 1):
                floor, ceil, walls, nint, interior = analyse(i, j, k)
                isroom = floor >= 40 and ceil >= 40 and max(walls.values()) >= 20
                if not isroom:
                    continue
                hist[nint] += 1
                rows.append((j, k, i, floor, ceil, walls, nint, interior))

    print("cells that look like enclosed rooms, by interior block count:")
    for n in sorted(hist):
        print(f"   {n:4d} interior blocks: {hist[n]:4d} cells")
    total = sum(hist.values())
    print(f"   total room-like cells: {total}, empty (<=2): "
          f"{sum(v for n, v in hist.items() if n <= 2)}")


if __name__ == "__main__":
    main()
