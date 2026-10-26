"""Othplein above ground: EMPTY ROOM identification, v3.

A cell is an *empty room* when all of these hold:
  1. it has a built floor slab  (>=40 of the 81 cells at local y 0, materials not terrain)
  2. it has a built ceiling     (>=40 of 81 at local y 8)
  3. it has walls on >= 2 of its 4 sides (>=20 of the 49 cells of a side plane)
  4. its floor is NOT the city's street paving family (path / squares / crushed / small
     bricks / connecting / asphalt) - that is a road, an arcade or a bridge deck
  5. no furniture stands in the free interior (shell: walls, rails, girders, fences,
     glass, lights, slabs & seats are not furniture; a stair *flight* - stairs at 3+
     levels - marks a stair bay, reported separately)
Report includes: materials, doorways, lights already fitted, and what the neighbouring
cells hold, so the purpose can be inferred.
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

TERRAIN = {"dirt", "grass_block", "coarse_dirt", "rooted_dirt", "water", "farmland", "sand",
           "gravel", "clay", "snow", "podzol", "mycelium", "moss_block", "stone", "andesite",
           "deepslate", "granite", "diorite", "tuff", "bedrock", "cobblestone", "cave_air",
           "air", "grass", "short_grass", "tall_grass", "fern", "dirt_path"}
PAVING = ("stone_path", "stone_squares", "stone_crushed", "stone_small_bricks", "paving",
          "small_tiles", "cobblestone_brick", "cobblestone_small", "asphalt", "connecting",
          "kerb", "curb", "road", "tarmac")
SEAT_STAIR = ("_stairs",)
SHELL_TAIL = ("_wall", "_fence", "_bars", "railing", "girder", "catwalk", "guard_rail", "_pane",
              "_slab", "_stairs", "_trapdoor", "_door", "chain", "track", "ladder", "carpet",
              "glass", "pane", "sconce")


def base(n):
    return short(n).split(":")[-1]


def is_terrain(n):
    return base(n) in TERRAIN


def is_paving(n):
    return any(p in base(n) for p in PAVING)


def is_shell(n):
    s = base(n)
    return any(s.endswith(t) or t in s for t in SHELL_TAIL)


def is_decor(n):
    return any(d in base(n) for d in ("lantern", "torch", "candle", "froglight", "glowstone",
                                      "_light", "lamp", "illuminator", "amulet", "crystal",
                                      "sea_lantern", "shroomlight", "magma", "fire"))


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
        self.sc = {}
        self.door = {}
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
        self.stair_levels = set()
        for y in range(1, 8):
            for x in range(1, 8):
                for z in range(1, 8):
                    b = at(i, j, k, x, y, z)
                    if b and base(b).endswith("_stairs"):
                        self.stair_levels.add(y)

    @property
    def y(self):
        return 6 + 8 * self.j

    def n_terrainless(self, c):
        return sum(v for n, v in c.items() if not is_terrain(n))

    @property
    def floor_n(self):
        return self.n_terrainless(self.fc)

    @property
    def ceil_n(self):
        return self.n_terrainless(self.cc)

    def wall_n(self, s):
        return self.n_terrainless(self.sc[s])

    def wallcount(self):
        return sum(1 for s, _a, _b in SIDES if self.wall_n(s) >= 20)

    @property
    def furniture(self):
        return collections.Counter({n: v for n, v in self.ic.items()
                                    if not is_shell(n) and not is_decor(n)})

    @property
    def furn_n(self):
        return sum(self.furniture.values())

    @property
    def floor_mat(self):
        c = collections.Counter({n: v for n, v in self.fc.items() if not is_terrain(n)})
        return c.most_common(1)[0][0] if c else None

    @property
    def ceil_mat(self):
        c = collections.Counter({n: v for n, v in self.cc.items() if not is_terrain(n)})
        return c.most_common(1)[0][0] if c else None

    def wall_mat(self, s):
        c = collections.Counter({n: v for n, v in self.sc[s].items()
                                 if not is_terrain(n) and not is_glass(n)})
        return c.most_common(1)[0][0] if c else None

    def lights(self):
        return collections.Counter(n for n in self.ic if is_light(n))

    @property
    def is_stair_bay(self):
        return len(self.stair_levels) >= 3

    @property
    def paved(self):
        return bool(self.floor_mat and is_paving(self.floor_mat))


def main():
    C = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if (c.floor_n >= 20 or c.ceil_n >= 20
                        or max(c.wall_n(s) for s, _a, _b in SIDES) >= 20 or c.ic):
                    C[(i, j, k)] = c

    rooms, paved_rooms, stairs, openc, hallbays = [], [], [], [], []
    for c in C.values():
        if c.furn_n:
            continue
        if c.ceil_n >= 40 and c.floor_n >= 40:
            if c.is_stair_bay:
                stairs.append(c)
            elif c.wallcount() >= 3:
                (paved_rooms if c.paved else rooms).append(c)
            elif c.wallcount() == 2 and not c.paved:
                (rooms if not c.is_stair_bay else stairs).append(c)
            elif c.wallcount() == 2:
                paved_rooms.append(c)
            else:
                hallbays.append(c)
        elif c.floor_n >= 40 and c.wallcount() >= 2:
            openc.append(c)

    for lst in (rooms, paved_rooms, stairs, openc, hallbays):
        lst.sort(key=lambda c: (c.j, c.k, c.i))
    print(f"# cells with structure {len(C)}")
    print(f"# rooms (empty, indoors, >=2 walls, built floor): {len(rooms)}")
    print(f"# paved-floor enclosed cells (street/arcade/bridge): {len(paved_rooms)}")
    print(f"# stair bays (empty): {len(stairs)}")
    print(f"# open-top walled cells (no ceiling): {len(openc)}")
    print(f"# other empty indoor bays (0-1 walls, part of a hall): {len(hallbays)}")
    print("# rooms by floor:", dict(sorted(collections.Counter(c.j for c in rooms).items())))

    def show(c, tag):
        doors = " ".join(f"{s}{c.door[s]}" for s, _a, _b in SIDES if c.door[s] >= 2)
        nb = []
        for s, di, dk in SIDES:
            if c.wall_n(s) < 20:
                nb.append(f"{s}:open")
                continue
            o = C.get((c.i + di, c.j, c.k + dk))
            if o is None:
                nb.append(f"{s}:[nothing]")
            else:
                f = o.furniture.most_common(3)
                nb.append(f"{s}:[{o.furn_n}f " + ",".join(f"{n}:{v}" for n, v in f) +
                          (f" wall {o.wall_mat(s)}" if o.wall_mat(s) else "") + "]")
        print(f"{tag} y{c.y} walk{c.y+1} cell i{c.i} k{c.k} x{8*c.i}..{8*c.i+8} z{8*c.k}..{8*c.k+8}"
              f" | walls{N(c)} {[c.wall_mat(s) for s, _a, _b in SIDES if c.wall_n(s) >= 20]}"
              f" | floor {c.floor_mat} ceil {c.ceil_mat}"
              f" | doors {doors or '-'} | lights {dict(c.lights()) or '-'}"
              f" | int {c.ic.most_common(3) if c.ic else 'none'}")
        print(f"      N/E/S/W -> " + "  ".join(nb))
        ups = []
        for dj in (1, -1):
            o = C.get((c.i, c.j + dj, c.k))
            ups.append(f"{'above' if dj > 0 else 'below'}:[" +
                       (f"{o.furn_n}f " + ",".join(f'{n}:{v}' for n, v in o.furniture.most_common(2))
                        if o else "nothing") + "]")
        print("      " + "  ".join(ups))

    def N(c):
        return c.wallcount()

    print("\n===== ROOMS =====")
    for c in rooms:
        show(c, "R")
    print("\n===== PAVED-FLOOR ENCLOSED (street-like) =====")
    for c in paved_rooms:
        show(c, "P")
    print("\n===== OPEN-TOP =====")
    for c in openc:
        show(c, "C")
    print("\n===== STAIR BAYS =====")
    for c in stairs:
        show(c, "S")

    with open(os.path.expanduser("/home/naromil/Tools/worldedit/builds/othplein_design/src/rooms3.json"), "w") as fh:
        json.dump({k: [dict(i=c.i, j=c.j, k=c.k, y=c.y, x=8 * c.i, z=8 * c.k,
                            floor_mat=c.floor_mat, ceil_mat=c.ceil_mat,
                            walls={s: c.wall_n(s) for s, _a, _b in SIDES},
                            wall_mats={s: c.wall_mat(s) for s, _a, _b in SIDES},
                            doors={s: c.door[s] for s, _a, _b in SIDES},
                            interior=dict(c.ic), lights=dict(c.lights()))
                      for c in lst]
                  for k, lst in (("rooms", rooms), ("paved", paved_rooms),
                                 ("stairs", stairs), ("open_top", openc))}, fh, indent=1)


if __name__ == "__main__":
    main()
