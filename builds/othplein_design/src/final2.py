"""Othplein, above ground: the empty QC rooms — measured, grouped, and given context.

Definition used (stated in the report):
  * a cell sits on the above-ground lattice: floor y = 6 + 8j, walk = floor + 1,
    cell origin x = 8i, z = 8k, interior void local 1..7 in x and z, y 1..7;
  * it is a ROOM when it has a built floor slab (>=40 of the 81 floor-plane cells are
    non-terrain), a built ceiling plane (>=40 of 81) and at least one built wall plane
    (>=20 of the 49 cells of that plane);
  * it is EMPTY when nothing but shell (walls, fences, bars, girders, panes, glass,
    lights, slabs, stairs, track, carpet) stands in the free interior.

Reports three groups:
  A. enclosed + empty    (walls on >= 3 sides)  - the primary list
  B. semi-open + empty   (walls on 1-2 sides)   - corners/edges of an open hall
  C. no ceiling, empty   (walled open-top cells) - courtyards
plus, per room, what stands in the cells around it, so the purpose can be read off.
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

TERRAIN = ("dirt", "grass_block", "coarse_dirt", "rooted_dirt", "water", "farmland", "sand",
           "gravel", "clay", "snow", "podzol", "mycelium", "moss_block", "stone$",
           "andesite$", "deepslate$", "granite$", "diorite$", "tuff$", "bedrock", "cobblestone$",
           "cave_air", "air")
SHELLISH = ("wall$", "_wall", "fence", "bars", "railing", "girder", "catwalk", "guard_rail",
            "_pane", "glass", "chain", "track", "fake_track", "_slab", "_stairs", "carpet",
            "ladder", "trapdoor", "_door", "pane", "pipe", "shaft", "cogwheel")
DECOR = ("lantern", "torch", "candle", "froglight", "glowstone", "_light", "lamp", "sconce",
         "illuminator", "amulet", "crystal", "sea_lantern", "shroomlight", "end_rod",
         "copper_bulb", "campfire", "fire", "magma")


def is_terrain(n):
    s = short(n)
    base = s.split(":")[-1]
    if base.endswith(("_ore", "_log", "_wood", "_stem", "_leaves")):
        return False
    for t in TERRAIN:
        if t.endswith("$"):
            if base == t[:-1]:
                return True
        elif base == t or base.startswith(t + "_"):
            return True
    return False


def is_shellish(n):
    s = short(n).split(":")[-1]
    if any(s.endswith(x.lstrip("_")) or x.lstrip("_") in s for x in SHELLISH):
        return True
    return False


def is_decor(n):
    s = short(n).split(":")[-1]
    return any(d in s for d in DECOR)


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


class Cell:
    def __init__(self, i, j, k):
        self.i, self.j, self.k = i, j, k
        self.fc = cens(i, j, k, range(9), [0], range(9))
        self.cc = cens(i, j, k, range(9), [8], range(9))
        self.sc, self.door = {}, {}
        for s, _a, _b in SIDES:
            if s == "W":
                c = cens(i, j, k, [0], range(1, 8), range(1, 8))
            elif s == "E":
                c = cens(i, j, k, [8], range(1, 8), range(1, 8))
            elif s == "N":
                c = cens(i, j, k, range(1, 8), range(1, 8), [0])
            else:
                c = cens(i, j, k, range(1, 8), range(1, 8), [8])
            self.sc[s] = c
            run = best = 0
            for a in range(1, 8):
                if s in ("N", "S"):
                    free = all(not at(i, j, k, a, yy, 0 if s == "N" else 8) for yy in (1, 2, 3))
                else:
                    free = all(not at(i, j, k, 0 if s == "W" else 8, yy, a) for yy in (1, 2, 3))
                run = run + 1 if free else 0
                best = max(best, run)
            self.door[s] = best
        self.ic = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))

    # --- measures -------------------------------------------------------------
    def built(self, c):
        return collections.Counter({n: v for n, v in c.items() if not is_terrain(n)})

    @property
    def floor_built(self):
        return sum(self.built(self.fc).values())

    @property
    def ceil_built(self):
        return sum(self.built(self.cc).values())

    def wall_built(self, s):
        return sum(self.built(self.sc[s]).values())

    def wallcount(self):
        return sum(1 for s, _a, _b in SIDES if self.wall_built(s) >= 20)

    @property
    def furniture(self):
        return collections.Counter({n: v for n, v in self.ic.items()
                                    if not is_shellish(n) and not is_decor(n)})

    @property
    def furn_n(self):
        return sum(self.furniture.values())

    def wall_mat(self, s):
        c = collections.Counter({n: v for n, v in self.sc[s].items()
                                 if not is_terrain(n) and not is_glass(n)})
        return c.most_common(1)[0][0] if c else None

    @property
    def y(self):
        return 6 + 8 * self.j

    def summary(self):
        return dict(i=self.i, j=self.j, k=self.k, x=8 * self.i, z=8 * self.k, y=self.y,
                    walk=self.y + 1, floor_n=self.floor_built, ceil_n=self.ceil_built,
                    sides={s: self.wall_built(s) for s, _a, _b in SIDES},
                    doors={s: self.door[s] for s, _a, _b in SIDES},
                    wall_mats={s: self.wall_mat(s) for s, _a, _b in SIDES},
                    floor_mat=(self.built(self.fc).most_common(1) or [(None, 0)])[0][0],
                    ceil_mat=(self.built(self.cc).most_common(1) or [(None, 0)])[0][0],
                    interior=dict(self.ic), furniture=dict(self.furniture))

    def context(self):
        out = []
        for s, di, dk in SIDES:
            if self.wall_built(s) < 20:
                continue                       # open to the neighbour: same space
            n = (self.i + di, self.j, self.k + dk)
            out.append((s, n))
        return out


def main():
    C = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if (c.floor_built >= 20 or c.ceil_built >= 20
                        or max(c.wall_built(s) for s, _a, _b in SIDES) >= 20 or c.ic):
                    C[(i, j, k)] = c

    A, B, CC = [], [], []
    for c in C.values():
        if c.furn_n:
            continue
        if c.floor_built >= 40 and c.ceil_built >= 40:
            (A if c.wallcount() >= 3 else B).append(c)
        elif c.floor_built >= 40 and c.wallcount() >= 2:
            CC.append(c)
    for lst in (A, B, CC):
        lst.sort(key=lambda c: (c.j, c.k, c.i))

    print(f"# cells with structure {len(C)}")
    print(f"# A enclosed+empty {len(A)}   B semi-open+empty {len(B)}   C open-top+empty {len(CC)}")

    def line(c, tag):
        s = c.summary()
        doors = " ".join(f"{sd}{s['doors'][sd]}" for sd, _a, _b in SIDES if s["doors"][sd] >= 2)
        nb = []
        for sd, (i2, j2, k2) in c.context():
            o = C.get((i2, j2, k2))
            if o is None:
                nb.append(f"{sd}=nothing")
                continue
            top = o.furniture.most_common(3)
            shell = [n for n in o.ic if is_shellish(n) or is_decor(n)]
            nb.append(f"{sd}=({o.furn_n}f" + (f" {','.join(f'{n}:{v}' for n, v in top)}"
                                             if top else "") +
                      (f" |shell {len(shell)}" if shell else "") + ")")
        print(f"\n{tag} y{s['y']} walk{s['walk']} i{s['i']}k{s['k']} x{s['x']}..{s['x']+8} "
              f"z{s['z']}..{s['z']+8} walls {s['sides']} doors {doors or '-'} "
              f"floor {s['floor_mat']} ceil {s['ceil_mat']} "
              f"int={c.ic.most_common(4) if c.ic else 'none'}")
        print(f"      around: " + "  ".join(nb))

    for c in A:
        line(c, "A")
    for c in B:
        line(c, "B")
    for c in CC:
        line(c, "C")

    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/empty_final.json"), "w") as fh:
        json.dump(dict(A=[c.summary() for c in A], B=[c.summary() for c in B],
                       C=[c.summary() for c in CC]), fh, indent=1)


if __name__ == "__main__":
    main()
