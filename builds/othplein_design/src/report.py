"""Two views of above-ground Othplein: a per-storey material map, and, for each
empty-ish space, the neighbourhood that tells you what the room is for.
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
blocks = read_box(REGION, X0, X1, Z0, Z1, Y0, Y1)
I0, I1 = (X0 - LAT[0]) // 8, (X1 - LAT[0]) // 8
K0, K1 = (Z0 - LAT[2]) // 8, (Z1 - LAT[2]) // 8
J0, J1 = (Y0 - LAT[1]) // 8, (Y1 - LAT[1]) // 8

# material family -> letter
FAMILY = [
    ("prismarine", "P"), ("sandstone", "S"), ("deepslate", "D"), ("granite", "G"),
    ("diorite", "I"), ("limestone", "L"), ("blackstone", "B"), ("dark_oak", "K"),
    ("concrete", "C"), ("quartz", "Q"), ("iron", "R"), ("glass", "g"), ("sheet_metal", "M"),
    ("cobblestone", "O"), ("brick", "b"), ("andesite", "A"), ("spruce", "p"), ("oak", "o"),
    ("water", "w"), ("grass", "v"), ("dirt", "d"), ("stone", "s"),
]


def fam(name):
    s = short(name)
    for k, l in FAMILY:
        if k in s:
            return l
    return "?"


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


def cell_parts(i, j, k):
    floor = cens(i, j, k, range(9), [0], range(9))
    ceil = cens(i, j, k, range(9), [8], range(9))
    wall = collections.Counter()
    for s in ("N", "E", "S", "W"):
        if s in ("N", "S"):
            wall.update(cens(i, j, k, range(1, 8), range(1, 8), [0 if s == "N" else 8]))
        else:
            wall.update(cens(i, j, k, [0 if s == "W" else 8], range(1, 8), range(1, 8)))
    interior = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))
    return floor, ceil, wall, interior


def label(i, j, k):
    floor, ceil, wall, interior = cell_parts(i, j, k)
    if sum(floor.values()) < 20 and sum(ceil.values()) < 20 and sum(wall.values()) < 20:
        return None
    pool = wall + floor
    if not pool:
        return "."
    return fam(pool.most_common(1)[0][0])


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "map"
    if mode == "map":
        for j in range(J1, J0 - 1, -1):
            print(f"\nj{j} floor y{6+8*j} walk y{7+8*j}   (cols i {I0}..{I1} = x {8*I0}..{8*I1},"
                  f" rows k {K0}..{K1} = z {8*K0}..{8*K1})")
            head = "".join(str(abs(8 * i) // 8 % 10) for i in range(I0, I1 + 1))
            print(f"        {head}   (i)")
            for k in range(K0, K1 + 1):
                row = "".join(label(i, j, k) or "." for i in range(I0, I1 + 1))
                print(f"  k{k:3d} z{8*k:5d}  {row}")
        return

    # neighbourhood report for empty-ish spaces
    BODY = {"carpet", "bed", "chest", "barrel", "lectern", "bookshelf", "desk"}
    IS_FURN = ("carpet", "bed", "chest", "barrel", "lectern", "bookshelf", "cabinet", "table",
               "chair", "seat", "stool", "desk", "crate", "shelf", "sofa", "counter", "stove",
               "oven", "sink", "pot", "pot_", "sign", "frame", "statue", "lantern", "torch",
               "candle", "froglight", "glowstone", "track", "furnace", "anvil", "cauldron",
               "hopper", "basin", "press", "mixer", "saw", "drill", "deployer", "fan")

    def furniture(c):
        n = 0
        for name, v in c.items():
            s = short(name)
            if any(k in s for k in IS_FURN):
                n += v
        return n

    def detail(i, j, k):
        floor, ceil, wall, interior = cell_parts(i, j, k)
        if not (floor or ceil or wall or interior):
            return None
        f = furniture(interior)
        top = "  ".join(f"{n}:{v}" for n, v in interior.most_common(3))
        wtop = wall.most_common(1)[0][0] if wall else "-"
        ftop = floor.most_common(1)[0][0] if floor else "-"
        return dict(cells=len(interior), furniture=f, wall=wtop, floor=ftop,
                    interior=interior, wtop=wtop, ftop=ftop)

    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                d = detail(i, j, k)
                if d is None or not d["cells"]:
                    continue
                # a candidate: has a floor and ceiling (enclosed) and holds <=4 furniture
                floor, ceil, wall, interior = cell_parts(i, j, k)
                if sum(floor.values()) < 40 or sum(ceil.values()) < 40:
                    continue
                if d["furniture"] > 4:
                    continue
                print(f"\n=== j{j} y{6+8*j} walk {7+8*j}  cell i{i} k{k}  x{8*i} z{8*k}"
                      f"  floor {ftop_str(floor)}  wall {d['wtop']}"
                      f"  interior {d['cells']} blocks, furniture {d['furniture']}"
                      f"  [{d['interior'].most_common(5)}]")
                for s, (di, dk) in (("N", (0, -1)), ("E", (1, 0)), ("S", (0, 1)), ("W", (-1, 0))):
                    nb = (i + di, j, k + dk)
                    nd = detail(*nb)
                    if nd is None:
                        print(f"    {s}: nothing built")
                    else:
                        print(f"    {s}: {nd['furniture']:4d} furniture, interior "
                              f"{nd['interior'].most_common(3)}, wall {nd['wtop']}, "
                              f"floor {nd['ftop']}")
                for dj, nm in ((-1, "below"), (1, "above")):
                    nd = detail(i, j + dj, k)
                    if nd is None:
                        print(f"    {nm}: nothing built")
                    else:
                        print(f"    {nm}: {nd['furniture']:4d} furniture, interior "
                              f"{nd['interior'].most_common(3)}, floor {nd['ftop']}")


def ftop_str(floor):
    return floor.most_common(1)[0][0] if floor else "-"


if __name__ == "__main__":
    main()
