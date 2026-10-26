"""Inventory of the empty cells in above-ground Othplein + the context needed to guess
what each one is for.

An EMPTY CELL is a lattice cell (floor y = 6+8j, origin x = 8i, z = 8k, free interior
local 1..7 in x/z and y 1..7) that has
  * a built floor slab  >= 40 of the 81 floor-plane cells,
  * a built ceiling     >= 40 of the 81 ceiling-plane cells,
  * nothing in the free interior at all.
It is printed with the walk-band reading of each side (solids of 21 at local y 1..3 and
the widest free run: run 3 = a standard 3-wide QC gate, run 7 = the side is fully open),
the materials, the building it belongs to, and the four neighbours + the cells above and
below (their furniture census), which is what tells you what the room is for.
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
TERRAIN = {"dirt", "grass_block", "water", "farmland", "sand", "gravel", "snow", "stone",
           "andesite", "deepslate", "granite", "diorite", "tuff", "bedrock", "cobblestone",
           "moss_block", "podzol", "mycelium", "clay", "grass", "snow_block"}
SHELLY = ("_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail", "pane",
          "glass", "chain", "track", "ladder", "carpet", "_slab", "_stairs", "_trapdoor",
          "_door", "_window", "sconce", "shaft")
LIGHTY = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp",
          "illuminator", "sea_lantern", "magma", "fire")
SIDES = (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0))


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


class C:
    def __init__(self, i, j, k):
        self.i, self.j, self.k = i, j, k
        self.fc = cens(i, j, k, range(9), [0], range(9))
        self.cc = cens(i, j, k, range(9), [8], range(9))
        self.ic = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))
        self.band = {}
        for s, _a, _b in SIDES:
            solids = 0
            best = run = 0
            for a in range(1, 8):
                col = 0
                for y in (1, 2, 3):
                    zz = None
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
            self.band[s] = (solids, best)

    @property
    def y(self):
        return 6 + 8 * self.j

    @property
    def x(self):
        return 8 * self.i

    @property
    def z(self):
        return 8 * self.k

    def nm(self, c):
        return collections.Counter({n: v for n, v in c.items() if base(n) not in TERRAIN})

    @property
    def floor_b(self):
        return self.nm(self.fc)

    @property
    def ceil_b(self):
        return self.nm(self.cc)

    @property
    def fmat(self):
        return self.floor_b.most_common(1)[0][0] if self.floor_b else None

    @property
    def cmat(self):
        return self.ceil_b.most_common(1)[0][0] if self.ceil_b else None

    def wmat(self, s):
        if s == "W":
            c = cens(self.i, self.j, self.k, [0], range(1, 8), range(1, 8))
        elif s == "E":
            c = cens(self.i, self.j, self.k, [8], range(1, 8), range(1, 8))
        elif s == "N":
            c = cens(self.i, self.j, self.k, range(1, 8), range(1, 8), [0])
        else:
            c = cens(self.i, self.j, self.k, range(1, 8), range(1, 8), [8])
        c = collections.Counter({n: v for n, v in c.items()
                                 if base(n) not in TERRAIN and not is_glass(n)})
        return c.most_common(1)[0][0] if c else None

    @property
    def furniture(self):
        return collections.Counter({n: v for n, v in self.ic.items()
                                    if not any(x in base(n) for x in SHELLY + LIGHTY)})

    @property
    def decor(self):
        return collections.Counter({n: v for n, v in self.ic.items()
                                    if any(x in base(n) for x in SHELLY)})

    @property
    def lights(self):
        return collections.Counter(n for n in self.ic if is_light(n))

    @property
    def key(self):
        """Material signature: the wall+floor family, for grouping into buildings."""
        parts = []
        f = self.fmat or "?"
        c = self.cmat or "?"
        w = collections.Counter()
        for s, _a, _b in SIDES:
            m = self.wmat(s)
            if m and self.band[s][0] >= 8:
                w[m] += 1
        parts.append(f)
        parts.append(c)
        parts += [n for n, _v in w.most_common(2)]
        return "|".join(parts)


def main():
    cells = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = C(i, j, k)
                if sum(c.floor_b.values()) or sum(c.ceil_b.values()) or c.ic:
                    cells[(i, j, k)] = c

    empty = [c for c in cells.values()
             if sum(c.floor_b.values()) >= 40 and sum(c.ceil_b.values()) >= 40 and not c.ic]
    empty.sort(key=lambda c: (c.j, c.k, c.i))
    print(f"# EMPTY CELLS: {len(empty)}")

    def desc(c):
        if c is None:
            return "nothing"
        f = c.furniture.most_common(2)
        txt = f"{sum(c.furniture.values())}f"
        if f:
            txt += " " + ",".join(f"{n}:{v}" for n, v in f)
        if c.decor:
            txt += " |shell " + ",".join(f"{n}:{v}" for n, v in c.decor.most_common(2))
        return txt

    out = []
    for c in empty:
        sides = " ".join(
            f"{s}{'W' if c.band[s][0] >= 8 else 'o'}({c.band[s][0]}/21 run{c.band[s][1]}"
            f"{',' + base(c.wmat(s)) if c.wmat(s) and c.band[s][0] >= 8 else ''})"
            for s, _a, _b in SIDES)
        above = cells.get((c.i, c.j + 1, c.k))
        below = cells.get((c.i, c.j - 1, c.k))
        print(f"\nE y{c.y} walk{c.y+1} i{c.i}k{c.k} x{c.x}..{c.x+8} z{c.z}..{c.z+8} "
              f"key={c.key}")
        print(f"   floor {base(c.fmat) if c.fmat else '-'}  ceiling "
              f"{base(c.cmat) if c.cmat else '-'}  {sides}")
        print(f"   N[{desc(cells.get((c.i, c.j, c.k-1)))}] E[{desc(cells.get((c.i+1, c.j, c.k)))}]"
              f" S[{desc(cells.get((c.i, c.j, c.k+1)))}] W[{desc(cells.get((c.i-1, c.j, c.k)))}]")
        print(f"   above[{desc(above)}] below[{desc(below)}]")
        out.append(dict(y=c.y, walk=c.y + 1, i=c.i, j=c.j, k=c.k, x=c.x, z=c.z,
                        fmat=c.fmat, cmat=c.cmat, key=c.key,
                        sides={s: dict(solids=c.band[s][0], run=c.band[s][1],
                                       mat=c.wmat(s)) for s, _a, _b in SIDES}))
    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/inventory.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
