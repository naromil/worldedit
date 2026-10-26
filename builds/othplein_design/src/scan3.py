"""Room-like QC cells in above-ground Othplein: unique interior motifs, and the empty ones.

A cell is a *room* when the lattice cell at (i,j,k) has its own floor slab (>=40 of the
81 cells at local y 0) and a ceiling (>=40 at local y 8) and at least one wall plane
mostly built (>=20 of the 49 cells at local y 1..7).  A room is *empty* when its free
interior (local x,z 1..7, local y 1..7) holds no furniture.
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
lat = LAT
i0, i1 = (X0 - lat[0]) // 8, (X1 - lat[0]) // 8
k0, k1 = (Z0 - lat[2]) // 8, (Z1 - lat[2]) // 8
j0, j1 = (Y0 - lat[1]) // 8, (Y1 - lat[1]) // 8


def at(i, j, k, x, y, z):
    return blocks.get((lat[0] + 8 * i + x, lat[1] + 8 * j + y, lat[2] + 8 * k + z))


def cnt(i, j, k, xs, ys, zs):
    n = 0
    for x in xs:
        for y in ys:
            for z in zs:
                if at(i, j, k, x, y, z):
                    n += 1
    return n


def census(i, j, k, xs, ys, zs):
    c = collections.Counter()
    for x in xs:
        for y in ys:
            for z in zs:
                b = at(i, j, k, x, y, z)
                if b:
                    c[short(b)] += 1
    return c


def analyse(i, j, k):
    return {
        "floor": cnt(i, j, k, range(9), [0], range(9)),
        "ceil": cnt(i, j, k, range(9), [8], range(9)),
        "W": cnt(i, j, k, [0], range(1, 8), range(1, 8)),
        "E": cnt(i, j, k, [8], range(1, 8), range(1, 8)),
        "N": cnt(i, j, k, range(1, 8), range(1, 8), [0]),
        "S": cnt(i, j, k, range(1, 8), range(1, 8), [8]),
        "int": cnt(i, j, k, range(1, 8), range(1, 8), range(1, 8)),
    }


def is_room(a):
    return a["floor"] >= 40 and a["ceil"] >= 40 and max(a["W"], a["E"], a["N"], a["S"]) >= 20


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "motifs"
    A = {}
    for j in range(j0, j1 + 1):
        for i in range(i0, i1 + 1):
            for k in range(k0, k1 + 1):
                A[(i, j, k)] = analyse(i, j, k)

    rooms = {c: a for c, a in A.items() if is_room(a)}
    empty = sorted([c for c, a in rooms.items() if a["int"] == 0],
                   key=lambda c: (c[1], c[2], c[0]))
    print(f"# rooms: {len(rooms)}   empty (0 interior blocks): {len(empty)}")

    if mode == "motifs":
        sig = collections.defaultdict(list)
        for (i, j, k) in rooms:
            if rooms[(i, j, k)]["int"] == 0:
                continue
            c = census(i, j, k, range(1, 8), range(1, 8), range(1, 8))
            key = tuple(sorted(c.items(), key=lambda kv: -kv[1])[:5])
            sig[key].append((i, j, k))
        print(f"# distinct interior motifs among furnished rooms: {len(sig)}\n")
        for key, cells in sorted(sig.items(), key=lambda kv: -len(kv[1])):
            desc = "  ".join(f"{n}:{v}" for n, v in key)
            print(f"[{len(cells):3d} rooms] {desc}")
            print("        " + " ".join(f"j{j}(y{6+8*j})i{i}z{8*k}" for i, j, k in cells[:14])
                  + (" …" if len(cells) > 14 else ""))
    elif mode == "empty":
        for (i, j, k) in empty:
            a = rooms[(i, j, k)]
            wallm = census(i, j, k, [0, 8], range(1, 8), range(1, 8)) + \
                census(i, j, k, range(1, 8), range(1, 8), [0, 8])
            floorm = census(i, j, k, range(9), [0], range(9))
            ceil_enough = A.get((i, j + 1, k), {}).get("floor", 0) >= 40
            print(f"j{j:2d} y{6+8*j:4d} walk{7+8*j:4d} i{i:4d} k{k:3d} x{8*i:5d} z{8*k:5d} "
                  f"floor{a['floor']:3d} ceil{a['ceil']:3d} "
                  f"walls W{a['W']:2d}E{a['E']:2d}N{a['N']:2d}S{a['S']:2d} "
                  f"upper_floor={'yes' if ceil_enough else 'NO '} "
                  f"| wall {wallm.most_common(3)} | floor {floorm.most_common(3)}")


if __name__ == "__main__":
    main()
