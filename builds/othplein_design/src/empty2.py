"""Above-ground Othplein: report the *empty* spaces, with what a designer needs.

A space = cells on one storey joined through sides with no wall.  Columns:
  level, extent, cells, "in" = cells with a ceiling slab (indoor), "sky" = cells whose
  ceiling plane is absent (open to the storey above), doors, then the materials of the
  floor, the walls and the ceiling, and the interior census.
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

TERRAIN = ("dirt", "grass_block", "water", "farmland", "sand", "gravel", "stone$",
           "andesite$", "deepslate$", "podzol", "moss_block", "mycelium", "clay", "snow",
           "cobblestone$")


def is_terrain(n: str) -> bool:
    s = short(n).rstrip("$")
    if s.endswith(("_ore",)):
        return True
    base = s.split(":")[-1]
    return base in ("dirt", "grass_block", "water", "farmland", "sand", "gravel", "stone",
                    "andesite", "deepslate", "podzol", "moss_block", "mycelium", "clay",
                    "snow", "cobblestone", "stone_bricks" if False else "zzz")


def at(i, j, k, x, y, z):
    return blocks.get((LAT[0] + 8 * i + x, LAT[1] + 8 * j + y, LAT[2] + 8 * k + z))


def cnt(i, j, k, xs, ys, zs):
    return sum(1 for x in xs for y in ys for z in zs if at(i, j, k, x, y, z))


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
        self.floor = cnt(i, j, k, range(9), [0], range(9))
        self.ceil = cnt(i, j, k, range(9), [8], range(9))
        self.walls = {}
        for s in ("N", "E", "S", "W"):
            self.walls[s] = ([0, 8], range(1, 8), range(1, 8)) if False else None
        self.wall_c = collections.Counter()
        self.wall_n = {}
        for s in ("N", "E", "S", "W"):
            if s == "W":
                n = cnt(i, j, k, [0], range(1, 8), range(1, 8))
                c = cens(i, j, k, [0], range(1, 8), range(1, 8))
            elif s == "E":
                n = cnt(i, j, k, [8], range(1, 8), range(1, 8))
                c = cens(i, j, k, [8], range(1, 8), range(1, 8))
            elif s == "N":
                n = cnt(i, j, k, range(1, 8), range(1, 8), [0])
                c = cens(i, j, k, range(1, 8), range(1, 8), [0])
            else:
                n = cnt(i, j, k, range(1, 8), range(1, 8), [8])
                c = cens(i, j, k, range(1, 8), range(1, 8), [8])
            self.wall_n[s] = n
            if n >= 8:
                self.wall_c.update(c)
        self.int_c = cens(i, j, k, range(1, 8), range(1, 8), range(1, 8))
        self.int = sum(self.int_c.values())
        self.floor_c = cens(i, j, k, range(9), [0], range(9))
        self.ceil_c = cens(i, j, k, range(9), [8], range(9))


def build():
    C = {}
    for j in range(J0, J1 + 1):
        for i in range(I0, I1 + 1):
            for k in range(K0, K1 + 1):
                c = Cell(i, j, k)
                if c.floor >= 40 or c.ceil >= 40 or max(c.wall_n.values()) >= 20 or c.int:
                    C[(i, j, k)] = c
    return C


def group(C):
    seen, spaces = set(), []
    for start in sorted(C):
        if start in seen:
            continue
        i, j, k = start
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            cur = stack.pop()
            comp.append(cur)
            ci, cj, ck = cur
            for s, (di, dk) in (("E", (1, 0)), ("W", (-1, 0)), ("S", (0, 1)), ("N", (0, -1))):
                nb = (ci + di, cj, ck + dk)
                if nb in seen or nb not in C or C[cur].wall_n[s] >= 8:
                    continue
                seen.add(nb)
                stack.append(nb)
        spaces.append(comp)
    return spaces


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "empty"
    C = build()
    spaces = group(C)
    rows = []
    for comp in spaces:
        j = comp[0][1]
        furn = sum(C[c].int for c in comp)
        fc, wc, cc = collections.Counter(), collections.Counter(), collections.Counter()
        for c in comp:
            fc.update(C[c].floor_c)
            wc.update(C[c].wall_c)
            cc.update(C[c].ceil_c)
        inl = sum(1 for c in comp if C[c].ceil >= 40)
        sky = sum(1 for c in comp if C[c].ceil < 40)
        xs = [8 * i for (i, _j, _k) in comp]
        zs = [8 * k for (_i, _j, k) in comp]
        built_floor = sum(v for n, v in fc.items() if not is_terrain(n))
        top = sum(1 for (i, jj, k) in comp
                  if (i, jj + 1, k) not in C or C[(i, jj + 1, k)].floor < 40) == 0
        rows.append(dict(j=j, x=(min(xs), max(xs) + 8), z=(min(zs), max(zs) + 8),
                         n=len(comp), comp=comp, furn=furn, inl=inl, sky=sky,
                         floor=fc, wall=wc, ceil=cc, built_floor=built_floor,
                         topped=top))
    sel = [r for r in rows if r["furn"] == 0]
    print(f"# empty spaces: {len(sel)}  (of {len(rows)} spaces; "
          f"empty cells {sum(r['n'] for r in sel)})")
    for r in sorted(sel, key=lambda r: (r["j"], r["z"], r["x"])):
        cells = " ".join(f"i{i}k{k}" for (i, _j, k) in sorted(r["comp"]))
        print(f"\nj{r['j']} floor y{6+8*r['j']} walk y{7+8*r['j']} "
              f"x{r['x'][0]}..{r['x'][1]} z{r['z'][0]}..{r['z'][1]}  {r['n']} cells "
              f"| indoor {r['inl']}/{r['n']} ceilinged, no-ceiling {r['sky']} "
              f"| floor built {r['built_floor']}/{sum(r['floor'].values())} "
              f"| roofed-above {'yes' if r['topped'] else 'no'}")
        print(f"   {cells}")
        print(f"   floor {r['floor'].most_common(4)}")
        print(f"   wall  {r['wall'].most_common(4)}")


if __name__ == "__main__":
    main()
