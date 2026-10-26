"""Othplein above ground: the empty QC rooms, fully measured.

For every lattice cell (i, j, k) with floor y = 6 + 8j (walk = floor + 1) in the
above-ground section (floors 62..126), measure:

  floor / ceiling slabs, the four wall planes and their materials and doorways,
  windows, light fixtures, and the free interior census.

Then report, per cell:
  * EMPTY room  - floor slab, ceiling slab, at least one wall plane, no furniture
  * OPEN cell   - walled but no ceiling (a courtyard / open-top space)
  * part of a furnished room (not reported)

Grouped into buildings (cells sharing a footprint / material family).
"""
from __future__ import annotations

import collections
import json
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

SHELLISH = ("wall", "fence", "bars", "pane", "railing", "girder", "catwalk", "track",
            "guard_rail", "chain", "carpet", "slab", "stairs")
FURN = ("bed", "chest", "barrel", "lectern", "bookshelf", "cabinet", "drawer", "crate",
        "table", "chair", "stool", "bench", "desk", "shelf", "sofa", "counter", "stove",
        "oven", "sink", "furnace", "anvil", "cauldron", "hopper", "basin", "press",
        "mixer", "saw", "drill", "deployer", "fan", "statue", "sign", "frame", "pot",
        "plant", "sapling", "flower", "leaves", "crop", "bush", "vine", "berries",
        "book", "painting", "candle", "lantern", "torch", "froglight", "glowstone",
        "lamp", "amulet", "crystal", "sconce", "illuminator", "copper_bulb", "shaft",
        "cogwheel", "belt", "chute", "tank", "valve", "pump", "pipe", "gauge", "crusher",
        "blaze_burner", "fluid_pipe", "spout", "plough", "harvester", "cart", "drill",
        "sail", "bearing", "piston", "elevator", "contraption")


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


def cnt(*a):
    return sum(cens(*a).values())


def side_cens(i, j, k, side):
    if side == "W":
        return cens(i, j, k, [0], range(1, 8), range(1, 8))
    if side == "E":
        return cens(i, j, k, [8], range(1, 8), range(1, 8))
    if side == "N":
        return cens(i, j, k, range(1, 8), range(1, 8), [0])
    return cens(i, j, k, range(1, 8), range(1, 8), [8])


SIDES = (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0))


class Cell:
    def __init__(self, i, j, k):
        self.i, self.j, self.k = i, j, k
        self.floor_c = cens(i, j, k, range(9), [0], range(9))
        self.ceil_c = cens(i, j, k, range(9), [8], range(9))
        self.floor_n = sum(self.floor_c.values())
        self.ceil_n = sum(self.ceil_c.values())
        self.side_n, self.side_c, self.door = {}, {}, {}
        for s, _di, _dk in SIDES:
            c = side_cens(i, j, k, s)
            self.side_n[s] = sum(c.values())
            self.side_c[s] = c
            # doorway: a run of >=2 columns free at local y 1..3
            run = best = 0
            for a in range(1, 8):
                if s in ("N", "S"):
                    free = all(not at(i, j, k, a, yy, 0 if s == "N" else 8) for yy in (1, 2, 3))
                else:
                    free = all(not at(i, j, k, 0 if s == "W" else 8, yy, a) for yy in (1, 2, 3))
                run = run + 1 if free else 0
                best = max(best, run)
            self.door[s] = best
        self.int_c = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))
        self.int_n = sum(self.int_c.values())
        self.light_c = collections.Counter(n for n in self.int_c if is_light(n))
        self.light_n = sum(self.light_c.values())
        self.glass_n = sum(v for n, v in self.int_c.items() if is_glass(n))
        self.furn_n = sum(v for n, v in self.int_c.items()
                          if any(k2 in n for k2 in FURN))

    @property
    def y(self):
        return LAT[1] + 8 * self.j

    def walled(self, s):
        return self.side_n[s] >= 8

    def wallcount(self):
        return sum(1 for s, _a, _b in SIDES if self.walled(s))

    def wall_material(self, s):
        c = collections.Counter({n: v for n, v in self.side_c[s].items()
                                 if not any(x in n for x in ("glass", "pane"))})
        return c.most_common(1)[0][0] if c else None

    def floor_material(self):
        return self.floor_c.most_common(1)[0][0] if self.floor_c else None

    def describe(self):
        d = dict(i=self.i, j=self.j, k=self.k, y=self.y, walk=self.y + 1,
                 x=8 * self.i, z=8 * self.k, floor_n=self.floor_n, ceil_n=self.ceil_n,
                 sides={s: self.side_n[s] for s, _a, _b in SIDES},
                 doors={s: self.door[s] for s, _a, _b in SIDES},
                 wall_mats={s: self.wall_material(s) for s, _a, _b in SIDES},
                 floor_mat=self.floor_material(),
                 ceil_mat=self.ceil_c.most_common(1)[0][0] if self.ceil_c else None,
                 int_n=self.int_n, furn_n=self.furn_n,
                 interior=self.int_c.most_common(6), lights=self.light_n, glass=self.glass_n)
        return d


def is_empty(c: Cell) -> bool:
    """A room with a floor, a ceiling, at least one wall, and no furniture inside."""
    return (c.floor_n >= 40 and c.ceil_n >= 40 and c.wallcount() >= 1
            and c.furn_n == 0)


def main():
    C = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.floor_n >= 20 or c.ceil_n >= 20 or max(c.side_n.values()) >= 20 or c.int_n:
                    C[(i, j, k)] = c

    empty = [c for c in C.values() if is_empty(c)]
    print(f"# cells with structure: {len(C)}   empty rooms: {len(empty)}")
    by_level = collections.Counter(c.j for c in empty)
    print("# per floor:", {f"y{6+8*j}": n for j, n in sorted(by_level.items())})

    # stray interior blocks in the empty rooms
    for c in sorted(empty, key=lambda c: (c.j, c.k, c.i)):
        d = c.describe()
        print(f"\nroom y{d['y']} walk{d['walk']} cell i{d['i']}k{d['k']} "
              f"x{d['x']}..{d['x']+8} z{d['z']}..{d['z']+8}")
        print(f"   floor {d['floor_mat']} ({d['floor_n']}/81)  ceiling {d['ceil_mat']} "
              f"({d['ceil_n']}/81)")
        print("   sides: " + "  ".join(
            f"{s}{d['sides'][s]:2d}/{d['side_n_max'] if False else 49}"
            f"{' door' + str(d['doors'][s]) if d['doors'][s] >= 2 else ''}"
            f" [{d['wall_mats'][s]}]" for s, _a, _b in SIDES))
        print(f"   interior {d['int_n']} blocks {d['interior']}  lights {d['lights']} "
              f"glass {d['glass']}")
    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/empty_cells.json"), "w") as fh:
        json.dump([c.describe() for c in sorted(empty, key=lambda c: (c.j, c.k, c.i))], fh,
                  indent=1)

    # open-top walled cells with nothing inside (courtyards), reported separately
    openc = [c for c in C.values()
             if c.floor_n >= 40 and c.ceil_n < 40 and c.wallcount() >= 2 and c.furn_n == 0]
    print(f"\n# walled cells with no ceiling and nothing inside: {len(openc)}")
    for c in sorted(openc, key=lambda c: (c.j, c.k, c.i))[:60]:
        print(f"   y{c.y} walk{c.y+1} i{c.i}k{c.k} x{8*c.i} z{8*c.k} "
              f"sides {[c.side_n[s] for s, _a, _b in SIDES]} "
              f"floor {c.floor_material()} int {c.int_c.most_common(3)}")


if __name__ == "__main__":
    main()
