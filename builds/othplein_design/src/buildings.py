"""Group the empty cells into buildings and name each cell by position and block.

A BUILDING = a maximal set of empty cells that share a material family and are
4-connected in plan (x/z), considering cells at any level (so a stack of empty rooms in
one building is one building).  Within a building each cell is named by
  * the block family it is built from (floor / wall / ceiling),
  * its bay (position along x, counting from the building's west edge) and row (along z
    from its north edge),
  * its floor index inside the building (1 = the building's lowest empty floor) and the
    world walk level.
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
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_diagonal", "small_tiles",
          "cobblestone_brick", "cobblestone_small", "connecting", "asphalt", "paving",
          "stone_small_bricks", "stone_waves")
SHELLY = ("_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail", "pane",
          "glass", "chain", "track", "ladder", "carpet", "_slab", "_stairs", "_trapdoor",
          "_door", "_window", "sconce", "shaft", "_sign")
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


class Cell:
    def __init__(self, i, j, k):
        self.i, self.j, self.k = i, j, k
        self.fc = cens(i, j, k, range(9), [0], range(9))
        self.cc = cens(i, j, k, range(9), [8], range(9))
        self.ic = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))
        self.sc = {}
        for s, _a, _b in SIDES:
            if s == "W":
                self.sc[s] = cens(i, j, k, [0], range(1, 8), range(1, 8))
            elif s == "E":
                self.sc[s] = cens(i, j, k, [8], range(1, 8), range(1, 8))
            elif s == "N":
                self.sc[s] = cens(i, j, k, range(1, 8), range(1, 8), [0])
            else:
                self.sc[s] = cens(i, j, k, range(1, 8), range(1, 8), [8])
        self.band = {}
        for s, _a, _b in SIDES:
            solids = 0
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
            self.band[s] = (solids, best)

    @property
    def y(self):
        return 6 + 8 * self.j

    def nm(self, c):
        return collections.Counter({n: v for n, v in c.items() if base(n) not in TERRAIN})

    @property
    def fb(self):
        return sum(self.nm(self.fc).values())

    @property
    def cb(self):
        return sum(self.nm(self.cc).values())

    @property
    def fmat(self):
        c = self.nm(self.fc)
        return c.most_common(1)[0][0] if c else None

    @property
    def cmat(self):
        c = self.nm(self.cc)
        return c.most_common(1)[0][0] if c else None

    def wmat(self, s):
        c = collections.Counter({n: v for n, v in self.sc[s].items()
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
    def paved(self):
        f = self.fmat
        return bool(f and any(p in base(f) for p in PAVING))

    @property
    def fams(self):
        """The sorted material family this cell is built from."""
        out = []
        for m in (self.fmat, self.cmat):
            if m:
                out.append(base(m))
        for s, _a, _b in SIDES:
            if self.band[s][0] >= 8 and self.wmat(s):
                out.append(base(self.wmat(s)))
        return sorted(set(out))


def main():
    cells = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.fb or c.cb or c.ic:
                    cells[(i, j, k)] = c
    empty = [c for c in cells.values() if c.fb >= 40 and c.cb >= 40 and not c.ic]
    emptyset = {(c.i, c.j, c.k) for c in empty}

    # buildings: 4-connected in plan across levels, same material family overlap
    seen, buildings = set(), []
    for c in sorted(empty, key=lambda c: (c.j, c.k, c.i)):
        if (c.i, c.j, c.k) in seen:
            continue
        comp, stack = [], [(c.i, c.j, c.k)]
        seen.add((c.i, c.j, c.k))
        while stack:
            cur = stack.pop()
            comp.append(cur)
            ci, cj, ck = cur
            for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for dj in (-2, -1, 0, 1, 2):
                    nb = (ci + di, cj + dj, ck + dk)
                    if nb in emptyset and nb not in seen:
                        a = cells[cur].fams
                        b = cells[nb].fams
                        if set(a) & set(b):
                            seen.add(nb)
                            stack.append(nb)
        buildings.append(sorted(comp))
    print(f"# empty cells {len(empty)}   buildings {len(buildings)}\n")
    out = []
    for n, comp in enumerate(buildings, 1):
        cs = [cells[t] for t in comp]
        iss = [c.i for c in cs]
        kks = [c.k for c in cs]
        jjs = sorted({c.j for c in cs})
        isets = sorted({c.i for c in cs})
        ksets = sorted({c.k for c in cs})
        fmat = collections.Counter(base(c.fmat) for c in cs if c.fmat)
        wmat = collections.Counter(base(c.wmat(s)) for c in cs for s, _a, _b in SIDES
                                   if c.band[s][0] >= 8 and c.wmat(s))
        paved = sum(1 for c in cs if c.paved)
        print(f"### building {n}: {len(cs)} cells | x {8*min(iss)}..{8*max(iss)+8} "
              f"z {8*min(kks)}..{8*max(kks)+8} | floors y "
              f"{', '.join(str(6+8*j) for j in jjs)} | bays x:{len(isets)} rows z:{len(ksets)}"
              f" | floor mats {dict(fmat.most_common(3))}")
        print(f"    wall mats {dict(wmat.most_common(4))} | paved-floor cells {paved}")
        for c in sorted(cs, key=lambda c: (c.j, c.k, c.i)):
            bay = isets.index(c.i) + 1
            row = ksets.index(c.k) + 1
            sides = " ".join(
                ("W" if c.band[s][0] >= 8 else "o") +
                (f"{c.band[s][1]}" if c.band[s][1] else "") for s, _a, _b in SIDES)
            print(f"    y{c.y:4d} walk{c.y+1:4d} bay{bay} row{row} i{c.i}k{c.k} "
                  f"x{8*c.i:5d} z{8*c.k:5d} [{sides}] "
                  f"{base(c.fmat)}/{base(c.cmat)} "
                  f"decor={dict(c.decor or {})} lights={dict(c.lights or {})}")
            out.append(dict(building=n, y=c.y, walk=c.y + 1, i=c.i, j=c.j, k=c.k,
                            bay=bay, row=row, x=8 * c.i, z=8 * c.k, fmat=c.fmat,
                            cmat=c.cmat, paved=c.paved,
                            sides={s: (c.band[s][0], c.band[s][1], c.wmat(s))
                                   for s, _a, _b in SIDES}))
        print()
    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/buildings.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
